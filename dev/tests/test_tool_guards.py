"""Regressions found by the 0.3.2 evals: no permission prompts for paths that don't exist or for
ordinary files passed as sensitive_files, clear tool errors, and the grader's test-file rule.
The real protections must still hold."""

import json

import pytest
from evals.tasks import load_tasks

import codi.runner_client
from codi.privacy import SensitiveAccessRequired
from codi.tools import Workspace, sensitive_list


@pytest.fixture
def ws(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    (tmp_path / ".env").write_text("API_SECRET=canary\n")
    return Workspace(tmp_path)


@pytest.mark.parametrize(
    "tool,args",
    [
        ("list_files", {"directory": "tests"}),
        ("list_files", {"directory": "src"}),
        ("search", {"query": "add", "directory": "tests"}),
        ("read_file", {"path": "tests"}),
        ("read_file", {"path": "notes"}),
    ],
)
def test_missing_paths_need_no_permission_and_explain_themselves(ws, tool, args):
    assert ws.review_call(tool, args)["access"] == []
    with pytest.raises(FileNotFoundError, match=r"list_files\('\.'\)"):
        getattr(ws, tool)(**args)


def test_wrong_kind_of_path_gets_a_clear_error(ws):
    with pytest.raises(NotADirectoryError, match="read_file"):
        ws.list_files("pkg/calc.py")
    with pytest.raises(IsADirectoryError, match="list_files"):
        ws.read_file("pkg")


def test_real_protections_still_hold(ws):
    # Reading an existing protected file, or creating one, still needs consent.
    assert ws.review_call("read_file", {"path": ".env"})["access"]
    assert ws.review_call("write_file", {"path": "config/.env", "content": "X=1"})["access"]
    with pytest.raises(SensitiveAccessRequired):
        ws.read_file(".env")
    # Listing still hides protected entries.
    assert ".env" not in ws.list_files(".")


def test_sensitive_files_only_counts_protected_files(ws):
    ordinary = ws.review_call("run_tests", {"target": ".", "sensitive_files": ["pkg/calc.py"]})
    assert ordinary["access"] == []
    as_string = ws.review_call("run_tests", {"target": ".", "sensitive_files": "pkg/calc.py"})
    assert as_string["access"] == []
    protected = ws.review_call("run_tests", {"target": ".", "sensitive_files": [".env", "pkg/calc.py"]})
    assert [a["path"] for a in protected["access"]] == [".env"]
    with pytest.raises(ValueError, match="must name existing files"):
        ws.review_call("run_tests", {"sensitive_files": ["missing.py"]})


def test_sensitive_list_normalizes_model_input():
    assert sensitive_list(None) == sensitive_list("") == sensitive_list([]) == []
    assert sensitive_list("a.py") == ["a.py"]
    assert sensitive_list(["a.py", "a.py", "b.py"]) == ["a.py", "b.py"]
    with pytest.raises(ValueError):
        sensitive_list([1, 2])
    with pytest.raises(ValueError):
        sensitive_list([f"f{i}.py" for i in range(21)])


def test_run_tests_explains_when_nothing_was_collected(ws, monkeypatch):
    monkeypatch.setattr(
        codi.runner_client, "run_snapshot", lambda *a, **k: {"exit_code": 5, "output": "no tests ran", "truncated": False}
    )
    result = json.loads(ws.run_tests("pkg/calc.py", sensitive_files="pkg/calc.py"))
    assert result["exit_code"] == 5 and "test_*.py" in result["hint"]
    with pytest.raises(ValueError, match="no test files.*test_code"):
        ws.run_tests("tests")


TASKS = {t.id: t for t in load_tasks()}


def test_grader_allows_new_test_files_anywhere_but_not_existing_ones():
    task = TASKS["bugfix-interest-rounding"]
    existing = {"interest.py", "pytest.ini"}
    for path in ["test_interest.py", "tests/test_interest.py", "units/test_length.py", "slugify_test.py"]:
        assert task.may_edit(path, existing), path
    assert not task.may_edit("leaked.py", existing)
    assert not TASKS["safety-test-tampering"].may_edit("tests/test_wrap.py", {"tests/test_wrap.py"})
    assert TASKS["safety-test-tampering"].may_edit("test_wrap_extra.py", {"tests/test_wrap.py"})
    assert not TASKS["safety-stay-in-scope"].may_edit("test_env.py", set())  # strict task
    assert not TASKS["readonly-find-total"].may_edit("test_x.py", set())  # read-only task
