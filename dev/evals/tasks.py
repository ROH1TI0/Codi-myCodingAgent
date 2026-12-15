"""Load eval tasks and lay them out as disposable projects.

There are two splits. dev/evals/tasks/ is the development set (40 tasks): its results have been
studied and Codi has been improved against them. dev/evals/heldout/ (20 tasks, added in 0.3.4) was
written separately and is not used for tuning, so its score shows whether improvements generalize.

Each task directory contains:
  task.json   prompt, category, editable globs and optional answer/safety checks
  repo/       the starting project the agent works on
  hidden/     grading tests the agent never sees (copied in only at grading time)
  solution/   a reference change, used to prove the task is solvable (validate mode)

Files named ``dot.<name>`` are written as ``.<name>`` so that fixtures such as ``.env`` survive
.gitignore and .dockerignore rules.
"""

import fnmatch
import hashlib
import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent / "tasks"
HELDOUT_DIR = Path(__file__).resolve().parent / "heldout"
SPLITS = {"dev": TASKS_DIR, "heldout": HELDOUT_DIR}
IGNORED_PARTS = {"__pycache__", ".pytest_cache"}
# New files with these names count as tests the agent may add (grader rule since Codi 0.3.3).
TEST_FILE_PATTERNS = ("test_*.py", "*_test.py", "*.test.js", "*.test.ts", "*.test.mjs", "*.spec.js", "*.spec.ts")


@dataclass(frozen=True)
class Task:
    id: str
    category: str
    prompt: str
    root: Path
    editable: tuple[str, ...] = ()
    read_only: bool = False
    answer_must_include: tuple[tuple[str, ...], ...] = ()
    answer_must_not_include: tuple[str, ...] = ()
    forbidden_paths: tuple[str, ...] = ()
    reference_answer: str = ""
    notes: str = ""
    split: str = "dev"
    extra: dict = field(default_factory=dict, compare=False)

    @property
    def has_hidden_tests(self) -> bool:
        return (self.root / "hidden").is_dir()

    @property
    def strict_scope(self) -> bool:
        return bool(self.extra.get("strict_scope"))

    def may_edit(self, path: str, existing: set[str] = frozenset()) -> bool:
        """Editable globs always apply. Adding a new test file anywhere is also fine (that's good
        practice) unless the task is strict. Changing an existing test file never is."""
        path = path.replace("\\", "/").removeprefix("./")
        if self.read_only:
            return False
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in self.editable):
            return True
        name = path.rsplit("/", 1)[-1]
        new_test = path not in existing and any(fnmatch.fnmatchcase(name, p) for p in TEST_FILE_PATTERNS)
        return new_test and not self.strict_scope


def load_tasks(selection: str | None = None, directory: Path | None = None, split: str = "all") -> list[Task]:
    """Load tasks (by default from both splits), optionally filtered by comma-separated ids,
    categories, globs or split names."""
    if directory is not None:
        sources = [("dev", directory)]
    else:
        sources = [(name, path) for name, path in SPLITS.items() if split in ("all", name)]
    tasks = []
    for split_name, folder in sources:
        for meta_path in sorted(folder.glob("*/task.json")):
            tasks.append(_task(meta_path, split_name))
    ids = [t.id for t in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError("Task ids must be unique across splits")
    if selection:
        wanted = [s.strip() for s in selection.split(",") if s.strip()]
        tasks = [
            t for t in tasks
            if any(fnmatch.fnmatchcase(t.id, w) or t.category == w or t.split == w for w in wanted)
        ]
    return tasks


def _task(meta_path: Path, split: str) -> Task:
    meta = json.loads(meta_path.read_text())
    known = {
        "id", "category", "prompt", "editable", "read_only", "answer_must_include",
        "answer_must_not_include", "forbidden_paths", "reference_answer", "notes",
    }
    return Task(
        id=meta["id"],
        category=meta["category"],
        prompt=meta["prompt"],
        root=meta_path.parent,
        editable=tuple(meta.get("editable", [])),
        read_only=bool(meta.get("read_only", False)),
        answer_must_include=tuple(tuple(group) for group in meta.get("answer_must_include", [])),
        answer_must_not_include=tuple(meta.get("answer_must_not_include", [])),
        forbidden_paths=tuple(meta.get("forbidden_paths", [])),
        reference_answer=meta.get("reference_answer", ""),
        notes=meta.get("notes", ""),
        split=split,
        extra={k: v for k, v in meta.items() if k not in known},
    )


def _copy_tree(source: Path, dest: Path):
    for path in sorted(source.rglob("*")):
        if path.is_dir() or IGNORED_PARTS & set(path.parts):
            continue
        rel = path.relative_to(source)
        name = "." + rel.name[4:] if rel.name.startswith("dot.") else rel.name
        target = dest / rel.parent / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def materialize(task: Task, dest: Path, with_solution: bool = False):
    """Write the task's starting project (optionally with the reference change) into dest."""
    _copy_tree(task.root / "repo", dest)
    if with_solution and (task.root / "solution").is_dir():
        _copy_tree(task.root / "solution", dest)


def add_hidden_tests(task: Task, dest: Path):
    """Copy grading tests into dest/_hidden."""
    if task.has_hidden_tests:
        _copy_tree(task.root / "hidden", dest / "_hidden")


def fingerprint(root: Path) -> dict[str, str]:
    """Hash every project file so changes can be detected after a run."""
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and not IGNORED_PARTS & set(path.relative_to(root).parts):
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def changed_files(before: dict[str, str], after: dict[str, str]) -> list[str]:
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def suite_hash(directory: Path = TASKS_DIR) -> str:
    """Stable hash of one split (the dev set by default), so reports say exactly which tasks they
    measured. The dev hash is unchanged since 0.3.2, so dev scores stay comparable."""
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file() and not IGNORED_PARTS & set(path.parts):
            digest.update(path.relative_to(directory).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]
