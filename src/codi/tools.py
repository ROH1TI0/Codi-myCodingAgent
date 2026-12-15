"""Bounded workspace tools. Model-provided paths are always treated as untrusted."""

import difflib
import hashlib
import json
import os
import re
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

from langchain_core.tools import StructuredTool

from .privacy import Privacy, SensitiveAccessRequired, operation_id


def sensitive_list(value) -> list[str]:
    """Accept the forms small models actually send: None, '', one path, or a list of paths."""
    if value in (None, "", []):
        return []
    items = [value] if isinstance(value, str) else value
    if not isinstance(items, list) or len(items) > 20 or not all(isinstance(p, str) and p for p in items):
        raise ValueError("sensitive_files takes up to 20 exact file paths; leave it empty unless a file is protected")
    return list(dict.fromkeys(items))


def normalize_args(name, args):
    """Repair argument shapes small models commonly send, so a call isn't wasted on a schema error.
    Returns (args, notes); notes are added to the tool result so the model learns the right form."""
    args, notes = dict(args), []
    if name == "run_tests":
        value = args.get("sensitive_files")
        if value is not None and not isinstance(value, (str, list)):
            args.pop("sensitive_files")
            notes.append(
                "sensitive_files was ignored: it only takes a list of protected file paths. "
                "To run your own check, pass a pytest test as test_code."
            )
    if name == "read_file":
        for key in ("start_line", "end_line"):
            if isinstance(args.get(key), str) and args[key].strip().isdigit():
                args[key] = int(args[key])
    return args, notes


LINE_PREFIX = re.compile(r"^\s*\d+: ?", re.M)
TEST_NAMES = re.compile(r"(^test_.*\.py$|_test\.py$|\.(test|spec)\.(js|ts|mjs)$)")

BLOCKED = {".git", ".venv", "node_modules", ".codi", ".ssh", ".aws"}
LIMIT = 24000
MAP_FILES = 60


class Workspace:
    def __init__(
        self,
        root: Path,
        protected_roots=(),
        control=None,
        runner_url="",
        runner_token="",
    ):
        self.root = root.resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("Workspace must be a directory")
        self.control = control
        self.runner_url, self.runner_token = runner_url, runner_token
        self.before_tests = None
        self.search_index = {}
        self.privacy = Privacy(self.root, protected_roots)
        self.consumed_reviews = set()
        self.last_test = None  # (arguments, workspace signature, result) for repeat detection

    def preview_content(self, path):
        return self.privacy.read(path).decode()

    def path(self, name: str) -> Path:
        return self.privacy.check(name)

    def _existing(self, name: str, kind: str) -> Path:
        """Fail fast, with a hint, for paths that don't exist. Missing paths need no permission:
        there is nothing to protect, and asking would only confuse the user and the model."""
        resolved = self.privacy.resolve(name)
        if not resolved.exists():
            raise FileNotFoundError(
                f"No {kind} named '{name}'. Call list_files('.') to see the project layout instead of guessing paths."
            )
        if kind == "folder" and not resolved.is_dir():
            raise NotADirectoryError(f"'{name}' is a file, not a folder. Use read_file('{name}') to open it.")
        if kind == "file" and resolved.is_dir():
            raise IsADirectoryError(f"'{name}' is a folder, not a file. Use list_files('{name}') to see inside it.")
        return resolved

    def fingerprint(self, name):
        return self.privacy.inspect(name)["fingerprint"]

    def _visible_files(self, limit=10000):
        """Relative paths of files the model may know about (protected names are counted, not shown)."""
        files, hidden = [], 0
        for current, folders, names in os.walk(self.root, followlinks=False):
            parent = Path(current)
            kept = []
            for folder in sorted(folders):
                rel = str((parent / folder).relative_to(self.root))
                if folder in BLOCKED or folder in {"__pycache__", ".pytest_cache"}:
                    continue
                try:
                    self.privacy.resolve(rel)
                    if self.privacy.name_reason(rel, directory=True):
                        hidden += 1
                        continue
                    kept.append(folder)
                except (ValueError, OSError):
                    hidden += 1
            folders[:] = kept
            for name in sorted(names):
                rel = str((parent / name).relative_to(self.root))
                try:
                    self.privacy.resolve(rel)
                    if self.privacy.name_reason(rel):
                        hidden += 1
                        continue
                except (ValueError, OSError):
                    hidden += 1
                    continue
                files.append(rel)
                if len(files) >= limit:
                    return files, hidden
        return files, hidden

    def project_map(self, limit=MAP_FILES):
        """Compact file list for the first prompt, so the model uses real paths instead of guessing."""
        files, hidden = self._visible_files(limit + 1)
        lines = files[:limit]
        if len(files) > limit:
            lines.append("[More files not shown; use list_files to explore.]")
        if hidden:
            lines.append(f"[{hidden} protected entries omitted.]")
        return "\n".join(lines) or "[The project folder is empty.]"

    def signature(self):
        """Cheap change detector over safe files (paths, sizes and modification times)."""
        digest = hashlib.sha256()
        files, hidden = self._visible_files()
        for rel in files:
            stat = (self.root / rel).stat()
            digest.update(f"{rel}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())
        digest.update(str(hidden).encode())
        return digest.hexdigest()

    def replacement(self, path, old, new):
        """Return the file content after replacing old with new exactly once.

        Tolerates the line-number prefixes read_file adds when a model copies them into old/new;
        otherwise explains precisely why the text didn't match."""
        content = self.preview_content(path)
        if not old:
            raise ValueError("old must be the exact text to replace; use write_file to create a file")
        count = content.count(old)
        if count == 0 and LINE_PREFIX.search(old):
            stripped_old, stripped_new = LINE_PREFIX.sub("", old), LINE_PREFIX.sub("", new)
            if stripped_old and content.count(stripped_old) == 1:
                old, new, count = stripped_old, stripped_new, 1
        if count == 1:
            return content.replace(old, new, 1)
        if count > 1:
            raise ValueError(
                f"old matches {count} places in {path}. Include a few surrounding lines so it matches exactly once."
            )
        first = next((line.strip() for line in old.splitlines() if line.strip()), "")
        lines = content.splitlines()
        best = max(
            range(len(lines)),
            key=lambda i: difflib.SequenceMatcher(None, first, lines[i].strip()).ratio(),
            default=None,
        )
        hint = f" The closest line is {best + 1}: {lines[best].strip()[:120]!r}." if best is not None else ""
        raise ValueError(
            f"old was not found in {path}. Copy it exactly from read_file output (without line numbers), "
            f"including indentation.{hint}"
        )

    def review_call(self, name, args):
        """Prepare only metadata. Never preview protected file contents before consent."""
        records = []
        if name == "read_file" and not self.privacy.resolve(args["path"]).exists():
            pass  # Nothing to protect; the tool reports the missing file.
        elif name in {"read_file", "write_file", "replace_text"}:
            record = self.privacy.inspect(
                args["path"], args.get("content") if name == "write_file" else args.get("new")
            )
            if record["reason"]:
                records.append(record)
        elif name in {"list_files", "search"}:
            directory = args.get("directory", ".")
            if self.privacy.resolve(directory).exists():
                record = self.privacy.inspect(directory)
                if record["reason"]:
                    records.append(record)
        elif name == "run_tests":
            requested = sensitive_list(args.get("sensitive_files"))
            target = args.get("target", ".")
            target_record = self.privacy.inspect(target)
            if target_record["reason"] and self.privacy.resolve(target).is_file():
                records.append(target_record)
            for filename in requested:
                path = self.privacy.resolve(filename)
                if not path.is_file():
                    raise ValueError(
                        f"sensitive_files must name existing files: '{filename}' is not one. Leave it empty unless a file is protected."
                    )
                record = self.privacy.inspect(filename)
                # Ordinary files are already in the test snapshot; only protected ones need consent.
                if record["reason"]:
                    records.append(record)
        unique = {record["path"]: record for record in records}
        return {
            "review_id": uuid.uuid4().hex,
            "operation_id": operation_id(name, args),
            "access": list(unique.values()),
        }

    @contextmanager
    def operation(self, name, args, review, approved):
        if review["operation_id"] != operation_id(name, args):
            raise ValueError("Permission does not match this exact operation")
        review_id = review.get("review_id")
        if not review_id or review_id in self.consumed_reviews:
            raise ValueError("Permission was already consumed or is invalid")
        self.consumed_reviews.add(review_id)
        with self.privacy.operation(review, approved):
            yield

    def list_files(self, directory: str = ".") -> str:
        """List source files and folders. Protected entries are omitted without reading their contents."""
        result = []
        omitted = 0
        self._existing(directory, "folder")
        for p in sorted(self.path(directory).iterdir()):
            rel = str(p.relative_to(self.root))
            try:
                self.path(rel)
            except (ValueError, OSError):
                omitted += 1
                continue
            result.append(p.name + ("/" if p.is_dir() else ""))
            if len(result) == 200:
                break
        if omitted:
            result.append("[Protected entries omitted. Request a specific file only if required.]")
        return "\n".join(result)

    def read_file(self, path: str, start_line: int = 1, end_line: int = 200) -> str:
        """Read numbered UTF-8 lines (the "12: " prefixes are for reference only, not file content).
        Sensitive content requires one-time user permission."""
        start_line = max(1, int(start_line))
        end_line = int(end_line)
        if end_line < start_line:
            raise ValueError(f"end_line ({end_line}) must not be before start_line ({start_line})")
        end_line = min(end_line, start_line + 500)
        self._existing(path, "file")
        data = self.privacy.read(path).decode("utf-8")
        lines = data.splitlines(keepends=True)
        text = "".join(f"{i}: {line}" for i, line in enumerate(lines, 1) if start_line <= i <= end_line)[:LIMIT]
        if not lines:
            return "[Empty file]"
        if start_line > len(lines):
            return f"[{path} has only {len(lines)} lines]"
        if end_line < len(lines):
            text += f"\n[Showing lines {start_line}-{end_line} of {len(lines)}. Use start_line={end_line + 1} to read on.]"
        return text

    def write_file(self, path: str, content: str) -> str:
        """Create/replace UTF-8 source. Edits require approval; sensitive files need one-time access."""
        if len(content.encode()) > 100000:
            raise ValueError("File exceeds 100KB limit")
        self.privacy.check(path, content)
        existing = self.privacy.resolve(path)
        mode = (existing.stat().st_mode & 0o777) if existing.exists() else 0o644
        # Open every parent relative to an anchored directory descriptor; no symlink traversal.
        with self.privacy.parent(path, create=True) as (parent, leaf):
            temporary = ".codi-write-" + uuid.uuid4().hex
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=parent)
            try:
                with os.fdopen(fd, "w") as f:
                    f.write(content)
                os.replace(temporary, leaf, src_dir_fd=parent, dst_dir_fd=parent)
            finally:
                try:
                    os.unlink(temporary, dir_fd=parent)
                except FileNotFoundError:
                    pass
        return f"Wrote {path}"

    def delete_file(self, path: str) -> str:
        """Remove a file Codi created. Used only by Undo, never offered to the model."""
        self.privacy.check(path)
        with self.privacy.parent(path) as (parent, leaf):
            os.unlink(leaf, dir_fd=parent)
        return f"Deleted {path}"

    def replace_text(self, path: str, old: str, new: str) -> str:
        """Replace exactly one occurrence. Sensitive access is scoped to this single operation."""
        content = self.replacement(path, old, new)
        if len(content.encode()) > 100000:
            raise ValueError("File exceeds 100KB limit")
        return self.write_file(path, content)

    def search(self, query: str, directory: str = ".") -> str:
        """Search safe source; excluded directories are pruned and unchanged files use a private in-memory index."""
        if not query or len(query) > 500:
            raise ValueError("Query must have 1–500 characters")
        self._existing(directory, "folder")
        hits, count = [], 0
        for current, folders, files in os.walk(self.path(directory), followlinks=False):
            safe = []
            for folder in folders:
                rel = str((Path(current) / folder).relative_to(self.root))
                try:
                    self.privacy.resolve(rel)
                    if not self.privacy.name_reason(rel, directory=True):
                        safe.append(folder)
                except (ValueError, OSError):
                    pass
            folders[:] = safe
            for filename in files:
                if self.control:
                    self.control.check()
                count += 1
                if count > 10000:
                    return "\n".join(hits) + "\n[Search scan limit reached]"
                rel = str((Path(current) / filename).relative_to(self.root))
                try:
                    p = self.privacy.resolve(rel)
                    if self.privacy.name_reason(rel) or not p.is_file():
                        continue
                    stamp = self.privacy.signature(p.stat())
                    cached = self.search_index.get(rel)
                    if cached and cached[0] == stamp:
                        lines = cached[1]
                    else:
                        lines = self.privacy.read(rel).decode("utf-8").splitlines()
                        if len(self.search_index) >= 256:
                            self.search_index.clear()
                        self.search_index[rel] = (stamp, lines)
                    for number, line in enumerate(lines, 1):
                        if query in line:
                            hits.append(f"{rel}:{number}:{line[:300]}")
                        if len(hits) >= 50:
                            return "\n".join(hits)
                except (ValueError, OSError, UnicodeError):
                    continue
        return "\n".join(hits)

    @contextmanager
    def execution_snapshot(self):
        """Never mount the original workspace. Copy only files permitted for this operation."""
        with tempfile.TemporaryDirectory(prefix="codi-safe-tests-") as directory:
            snapshot = Path(directory)
            count, size = 0, 0
            self.excluded_entries = 0
            for current, directories, files in os.walk(self.root, followlinks=False):
                if self.control:
                    self.control.check()
                parent = Path(current)
                # Prune inaccessible/system directories; sensitive directories may contain exact approved files.
                kept = []
                for folder in directories:
                    rel = str((parent / folder).relative_to(self.root))
                    try:
                        self.privacy.resolve(rel)
                        grants = self.privacy.grants or {}
                        if self.privacy.name_reason(rel, directory=True) and not any(
                            name.startswith(rel + "/") for name in grants
                        ):
                            self.excluded_entries += 1
                            continue
                        kept.append(folder)
                    except (ValueError, OSError):
                        self.excluded_entries += 1
                directories[:] = kept
                for filename in files:
                    if self.control:
                        self.control.check()
                    count += 1
                    if count > 10000:
                        raise ValueError("Workspace exceeds the 10,000-file sandbox scan limit")
                    rel = str((parent / filename).relative_to(self.root))
                    try:
                        data = self.privacy.read(rel)
                    except (ValueError, OSError):
                        self.excluded_entries += 1
                        continue
                    size += len(data)
                    if size > 32_000_000:
                        raise ValueError("Sandbox source snapshot exceeds 32MB")
                    dest = snapshot / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
            yield snapshot

    def _test_target(self, snapshot, target):
        """Resolve a test target inside the snapshot, recovering from near-miss paths."""
        rel = str(self.privacy.resolve(target).relative_to(self.root))
        if rel.startswith("-"):
            raise ValueError("Invalid target")
        if (snapshot / rel).exists():
            return rel, None
        name = Path(target.rstrip("/")).name
        matches = sorted(p.relative_to(snapshot).as_posix() for p in snapshot.rglob(name)) if name else []
        if len(matches) == 1:
            return matches[0], f"'{target}' doesn't exist; ran '{matches[0]}' instead."
        tests = sorted(
            p.relative_to(snapshot).as_posix() for p in snapshot.rglob("*") if p.is_file() and TEST_NAMES.search(p.name)
        )
        if tests:
            raise ValueError(
                f"Test target '{target}' doesn't exist. Test files in this project: {', '.join(tests[:10])}. "
                "Use one of these, or '.' to run everything."
            )
        raise ValueError(
            f"Test target '{target}' doesn't exist and this project has no test files. "
            "Pass a short pytest test as test_code to check your change."
        )

    def run_tests(
        self,
        target: str = ".",
        sensitive_files: list[str] | str | None = None,
        framework: str = "pytest",
        test_code: str | None = None,
    ) -> str:
        """Run tests with pytest, Node tests, TypeScript or ESLint in the separate Docker runner.
        target is a test file or folder ('.' runs everything). If the project has no suitable tests,
        pass test_code: the source of a short pytest file (e.g. "from calc import add\n\ndef test_add():
        assert add(2, 2) == 4"). It runs against the current project in the sandbox and is not saved.
        Leave sensitive_files empty unless a test needs a file that list_files marked as protected."""
        from .runner_client import run_snapshot

        if framework not in {"pytest", "node", "typescript", "eslint"}:
            raise ValueError("Unsupported framework")
        if test_code is not None:
            if framework != "pytest":
                raise ValueError("test_code runs with pytest only")
            if not test_code.strip() or len(test_code) > 20000:
                raise ValueError("test_code must be 1-20,000 characters of pytest source")
        for filename in sensitive_list(sensitive_files):
            if not self.privacy.resolve(filename).is_file():
                raise ValueError(f"sensitive_files must name existing files: '{filename}' is not one")
            record = self.privacy.inspect(filename)
            if record["reason"] and not self.privacy.authorized(record):
                raise SensitiveAccessRequired("Test input requires one-operation permission")
        arguments = json.dumps([target, sensitive_list(sensitive_files), framework, test_code])
        state = self.signature()
        if self.last_test and self.last_test[:2] == (arguments, state):
            result = dict(self.last_test[2])
            result["note"] = "No files changed since the last identical run, so this is the same result."
            return json.dumps(result)
        if self.before_tests:
            self.before_tests()
        with self.execution_snapshot() as snapshot:
            note = None
            if test_code is not None:
                rel = "test_codi_check.py"
                while (snapshot / rel).exists():
                    rel = f"test_codi_check_{uuid.uuid4().hex[:6]}.py"
                (snapshot / rel).write_text(test_code)
                note = "Ran your test_code as a temporary file in the sandbox; it was not saved to the project."
            else:
                rel, note = self._test_target(snapshot, target)
            result = run_snapshot(snapshot, self.runner_url, self.runner_token, rel, framework, self.control)
            result["privacy_notice"] = (
                "Verification covered a filtered copy. Protected files were omitted except exact inputs approved for this operation."
            )
            if note:
                result["note"] = note
            if framework == "pytest" and result.get("exit_code") == 5:
                result["hint"] = (
                    f"No tests were collected from '{target}'. Point target at a test file (test_*.py) or a "
                    "folder containing tests, or use '.' for the whole project. If there are no tests, pass a "
                    "short pytest test as test_code."
                )
            self.last_test = (arguments, state, result)
            return json.dumps(result)

    def diff(self, path: str, content: str) -> str:
        p = self.path(path)
        before = self.privacy.read(path).decode() if p.exists() else ""
        return "".join(
            difflib.unified_diff(
                before.splitlines(True), content.splitlines(True), fromfile=path, tofile=path
            )
        )[:LIMIT]

    def tree(self, directory=".", offset=0, limit=200):
        """Authenticated user-only metadata. Never a model tool; never returns file contents."""
        root = self.privacy.resolve(directory, metadata=True)
        if not root.is_dir():
            raise ValueError("Folder is unavailable")
        children = []
        with os.scandir(root) as listing:
            for entry in listing:
                path = str((root / entry.name).relative_to(self.root))
                kind = (
                    "symlink"
                    if entry.is_symlink()
                    else ("directory" if entry.is_dir(follow_symlinks=False) else "file")
                )
                reason = "Linked items cannot be accessed" if kind == "symlink" else None
                try:
                    self.privacy.resolve(path)
                except (ValueError, OSError) as error:
                    reason = str(error)
                reason = reason or self.privacy.name_reason(path, directory=kind == "directory")
                children.append(
                    {
                        "name": entry.name,
                        "path": path,
                        "kind": kind,
                        "protected": bool(reason),
                        "reason": reason or "Source is scanned before access",
                    }
                )
        children.sort(key=lambda entry: (entry["kind"] != "directory", entry["name"].casefold()))
        return {
            "directory": directory,
            "entries": children[offset : offset + limit],
            "total": len(children),
            "has_more": offset + limit < len(children),
        }

    def tools(self):
        return [
            StructuredTool.from_function(f)
            for f in [
                self.list_files,
                self.read_file,
                self.search,
                self.write_file,
                self.replace_text,
                self.run_tests,
            ]
        ]
