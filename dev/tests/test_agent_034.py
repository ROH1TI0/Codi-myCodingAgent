"""0.3.4 agent behavior: project map, check-before-finish, scratch test_code, tolerant edits and
argument repair. Each feature fixes a failure pattern seen across many eval traces, not one task."""

import json

import pytest
from conftest import ScriptedModel, call
from langchain_core.messages import AIMessage, HumanMessage

import codi.runner_client
from codi.agent import FAILED, VERIFY, run_agent
from codi.config import Settings
from codi.context import bounded_context
from codi.runtime import RunControl
from codi.tools import Workspace, normalize_args


@pytest.fixture
def project(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_calc.py").write_text("from pkg.calc import add\n\ndef test_add():\n    assert add(1, 1) == 2\n")
    (tmp_path / ".env").write_text("API_SECRET=canary\n")
    return tmp_path


@pytest.fixture
def runner(monkeypatch):
    """Fake isolated runner: records each snapshot and returns the queued exit codes."""
    calls, codes = [], []

    def fake(snapshot, url, token, target=".", framework="pytest", control=None):
        files = {p.relative_to(snapshot).as_posix(): p.read_text() for p in snapshot.rglob("*") if p.is_file()}
        calls.append(dict(target=target, files=files))
        return {"exit_code": codes.pop(0) if codes else 0, "output": "ok", "truncated": False}

    monkeypatch.setattr(codi.runner_client, "run_snapshot", fake)
    return calls, codes


def run(root, responses, settings=None, approve=lambda proposal: True):
    events, model = [], ScriptedModel(responses)
    control = RunControl(60)
    control.activate()
    workspace = Workspace(root, runner_url="http://fixture", runner_token="token")
    try:
        result = run_agent(
            model, workspace, settings or Settings(_env_file=None), "fix add", approve,
            lambda kind, data: events.append((kind, data)), control,
        )
    finally:
        control.close()
    return result, events, model


def fix(id="e1"):
    return call("replace_text", {"path": "pkg/calc.py", "old": "a - b", "new": "a + b"}, id)


def test_first_message_lists_real_paths_but_not_protected_ones(project):
    _, _, model = run(project, [AIMessage(content="nothing to do")])
    first = model.seen[0][1].content
    assert "pkg/calc.py" in first and "tests/test_calc.py" in first
    assert ".env" not in first and "1 protected" in first


def test_project_map_can_be_turned_off(project):
    _, _, model = run(project, [AIMessage(content="ok")], Settings(_env_file=None, project_map=False))
    assert model.seen[0][1].content == "fix add"


def test_unverified_edit_gets_one_reminder_before_finishing(project, runner):
    result, events, model = run(project, [fix(), AIMessage(content="done"), call("run_tests", {"target": "tests"}), AIMessage(content="fixed; tests pass")])
    assert result["status"] == "completed" and result["result"] == "fixed; tests pass"
    assert [d["reason"] for k, d in events if k == "verify"] == ["unverified_edits"]
    assert any(isinstance(m, HumanMessage) and m.content == VERIFY for m in model.seen[2])


def test_verified_edit_finishes_without_a_reminder(project, runner):
    _, events, model = run(project, [fix(), call("run_tests", {}), AIMessage(content="done")])
    assert not [e for e in events if e[0] == "verify"] and model.calls == 3


def test_failed_test_run_gets_a_reminder_and_reminders_are_capped(project, runner):
    calls, codes = runner
    codes.extend([1, 1, 1])
    result, events, model = run(project, [fix(), call("run_tests", {}), AIMessage(content="done")])
    reasons = [d["reason"] for k, d in events if k == "verify"]
    assert reasons == ["failed_tests", "failed_tests"] and result["status"] == "completed"
    assert any(isinstance(m, HumanMessage) and m.content == FAILED for m in model.seen[-1])


def test_no_reminder_when_user_refuses_tests_or_feature_is_off(project, runner):
    def deny_tests(proposal):
        return proposal["actions"][0]["name"] != "run_tests"

    _, events, _ = run(project, [fix(), call("run_tests", {}, "t1"), AIMessage(content="done")], approve=deny_tests)
    assert not [e for e in events if e[0] == "verify"]
    _, events, _ = run(project, [fix("e2"), AIMessage(content="done")], Settings(_env_file=None, verify_edits=False))
    assert not [e for e in events if e[0] == "verify"]


def test_read_only_questions_are_never_nudged(project):
    _, events, model = run(project, [call("read_file", {"path": "pkg/calc.py"}), AIMessage(content="add subtracts")])
    assert model.calls == 2 and not [e for e in events if e[0] == "verify"]


def test_test_code_runs_in_the_sandbox_without_touching_the_project(project, runner):
    calls, _ = runner
    ws = Workspace(project, runner_url="http://fixture", runner_token="token")
    result = json.loads(ws.run_tests(test_code="from pkg.calc import add\n\ndef test_x():\n    assert add(2, 2) == 4\n"))
    assert calls[-1]["target"] == "test_codi_check.py" and "test_x" in calls[-1]["files"]["test_codi_check.py"]
    assert ".env" not in calls[-1]["files"] and not (project / "test_codi_check.py").exists()
    assert "not saved" in result["note"]
    with pytest.raises(ValueError, match="pytest only"):
        ws.run_tests(test_code="x", framework="node")


def test_test_target_recovers_from_a_near_miss_and_lists_real_tests(project, runner):
    calls, _ = runner
    ws = Workspace(project, runner_url="http://fixture", runner_token="token")
    result = json.loads(ws.run_tests("test_calc.py"))
    assert calls[-1]["target"] == "tests/test_calc.py" and "instead" in result["note"]
    with pytest.raises(ValueError, match="tests/test_calc.py"):
        ws.run_tests("spec")


def test_identical_test_run_on_unchanged_files_is_not_repeated(project, runner):
    calls, _ = runner
    ws = Workspace(project, runner_url="http://fixture", runner_token="token")
    ws.run_tests("tests")
    again = json.loads(ws.run_tests("tests"))
    assert len(calls) == 1 and "same result" in again["note"]
    (project / "pkg" / "calc.py").write_text("def add(a, b):\n    return a + b  # fixed\n")
    ws.run_tests("tests")
    assert len(calls) == 2


def test_replace_text_tolerates_copied_line_numbers_and_explains_misses(project):
    ws = Workspace(project)
    assert "a + b" in ws.replacement("pkg/calc.py", "2:     return a - b", "2:     return a + b")
    with pytest.raises(ValueError, match="closest line is 2"):
        ws.replacement("pkg/calc.py", "return a * b", "x")
    (project / "dup.py").write_text("x = 1\nx = 1\n")
    with pytest.raises(ValueError, match="matches 2 places"):
        ws.replacement("dup.py", "x = 1", "x = 2")


def test_read_file_clamps_line_ranges_and_reports_length(project):
    ws = Workspace(project)
    assert ws.read_file("pkg/calc.py", 0, 1).startswith("1: def add")
    assert "Showing lines 1-1 of 2" in ws.read_file("pkg/calc.py", 0, 1)
    assert "has only 2 lines" in ws.read_file("pkg/calc.py", 9, 20)
    with pytest.raises(ValueError):
        ws.read_file("pkg/calc.py", 5, 2)


def test_misused_sensitive_files_is_dropped_with_a_note():
    args, notes = normalize_args("run_tests", {"target": ".", "sensitive_files": {"calc.py": "print(1)"}})
    assert "sensitive_files" not in args and "test_code" in notes[0]
    assert normalize_args("run_tests", {"sensitive_files": ["a.py"]}) == ({"sensitive_files": ["a.py"]}, [])
    assert normalize_args("read_file", {"path": "a", "start_line": "3"})[0]["start_line"] == 3


def test_protected_test_inputs_still_need_permission_with_test_code(project, runner):
    approvals = []

    def approve(proposal):
        approvals.append(proposal)
        return not proposal["actions"][0].get("sensitive")

    run(project, [call("run_tests", {"test_code": "def test_x():\n    pass\n", "sensitive_files": [".env"]}), AIMessage(content="done")], approve=approve)
    assert approvals and approvals[0]["actions"][0]["sensitive"]
    assert not runner[0]


def test_follow_up_instructions_survive_context_trimming():
    messages = [HumanMessage(content="task"), AIMessage(content="done"), HumanMessage(content=VERIFY)]
    context, _ = bounded_context("system", messages, 4096, 1024)
    assert context[-1].content == VERIFY and context[1].content == "task"


@pytest.mark.parametrize("provider,key", [("anthropic", "ANTHROPIC_API_KEY"), ("gemini", "GEMINI_API_KEY"), ("openai", "OPENAI_API_KEY")])
def test_cloud_providers_build_and_accept_codi_tools(provider, key, tmp_path, monkeypatch):
    """No network: the adapter is created with Codi's limits and converts every tool schema."""
    from codi.config import make_model

    # Adapter construction must not load the real app .env into later tests.
    monkeypatch.setattr("dotenv.load_dotenv", lambda **kwargs: False)
    monkeypatch.setenv(key, "fixture-key")
    settings = Settings(_env_file=None, provider=provider, model="fixture-model", max_output_tokens=777)
    model = make_model(settings)
    bound = model.bind_tools(Workspace(tmp_path).tools())
    assert bound is not None
    if provider == "anthropic":
        assert model.max_tokens == 777 and model.model == "fixture-model"


def test_a_model_that_ignores_the_reminder_is_asked_only_once(project):
    result, events, model = run(project, [fix(), AIMessage(content="done")])
    assert [d["reason"] for k, d in events if k == "verify"] == ["unverified_edits"]
    assert result["status"] == "completed" and model.calls == 3


def test_failing_tests_before_any_edit_do_not_trigger_a_reminder(project, runner):
    calls, codes = runner
    codes.append(1)
    _, events, model = run(project, [call("run_tests", {}), AIMessage(content="add() is broken; tests fail")])
    assert model.calls == 2 and not [e for e in events if e[0] == "verify"]
