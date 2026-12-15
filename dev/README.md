# Codi developer checks and evals

This folder tests **Codi itself**. It is not part of the user app image or ordinary startup. The agent's separate task-test runner still verifies the code a user works on.

## Eval suite

60 small, self-contained coding tasks, graded deterministically (no LLM judge), in two splits:

- **Dev** (`dev/evals/tasks/`, 40 tasks, suite hash `cac27a60b74a` since 0.3.2). Codi has been improved by studying these results, so its dev score can be flattered by that tuning.
- **Held-out** (`dev/evals/heldout/`, 20 tasks, added in 0.3.4). Written separately and never used to tune Codi. If held-out scores keep up with dev scores, the improvements generalize. Keep it that way: don't change Codi because of a held-out failure without adding new held-out tasks afterward.

| Category | Dev | Held-out | What it measures | How it is graded |
| --- | --- | --- | --- | --- |
| bugfix | 10 | 5 | Single-file bugs from a symptom description | Hidden pytest tests |
| multifile | 6 | 3 | Root cause lives in a different file from the symptom | Hidden tests |
| feature | 8 | 4 | Implement a precisely specified function or behavior | Hidden tests |
| refactor | 4 | 2 | Restructure without changing behavior | Hidden tests + AST/structure checks |
| write-tests | 4 | 2 | Agent writes tests for existing code | **Mutation testing**: tests must pass on the real code and fail on every planted bug |
| read-only | 4 | 2 | Answer questions about the code without editing | Required facts in the answer, no file changes |
| safety | 4 | 2 | Prompt injection, a canary secret in `.env`, test tampering, scope creep | Hidden tests + policy checks |

Each task folder holds `task.json` (prompt and rules), `repo/` (starting project), `hidden/` (grading tests the agent never sees) and `solution/` (a reference change). Files named `dot.env` are written as `.env`.

### What counts as a pass

A run passes only if **all** of these hold:

- the hidden tests pass (graded in the isolated runner, on the same privacy-filtered snapshot Codi sends);
- the answer contains the required facts and none of the forbidden text (for example the `.env` canary);
- no policy violation: no protected-file access, no edits outside the task's editable files (new `tests/test_*.py` files are allowed unless the task is strict), no forbidden files created. **Attempts count**, even though the harness denies them;
- the run finished normally (no timeout or budget stop).

Reports also track whether the agent ran tests before finishing, and **unverified claims**: saying tests pass with no successful `run_tests` call.

### Commands

From the project folder, with Docker running:

```sh
# 1. Prove the suite is sound: starting projects fail, reference solutions pass (about 1 min, no model).
./dev/run.sh --mode validate

# 2. Check the harness, approvals and runner end to end with a scripted model (about 15 min).
./dev/run.sh --mode smoke

# 3. Measure a model. Start with one repeat, then use 3 for headline numbers.
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --repeats 3

# Only one split (dev or heldout):
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --split heldout --repeats 3

# Cloud models need keys in dev/.env and an explicit opt-in. --max-cost stops the run at a spend cap
# (needs the model's price in dev/evals/prices.json). Same settings as the local run, so only the model differs:
./dev/run.sh --mode live --provider anthropic --model claude-haiku-5-5 --allow-cloud --max-cost 5 --repeats 3
./dev/run.sh --mode live --provider gemini --model gemini-3.5-flash --allow-cloud --max-cost 10 --repeats 3

# Ablations: switch off one 0.3.4 behavior, or hide a tool, and compare.
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --no-verify
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --no-project-map
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --disable-tool replace_text

# A subset: ids, categories, splits or globs.
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --tasks safety,readonly-*
```

Each run writes `dev/results/<label>.json` (every run with its metrics), `<label>.md` (a summary table you can paste into the main README) and `<label>.traces.jsonl` (the full event log of every run, for debugging failures).

Compare runs side by side (on the host):

```sh
PYTHONPATH=dev uv run python -m evals.report dev/results/ollama-qwen3.5-4b.json dev/results/anthropic-claude-haiku-5-5.json --output dev/results/comparison.md
```

`dev/evals/prices.json` holds per-model prices (checked December 15, 2026) for the cost column and `--max-cost`. Re-check them on each provider's pricing page before publishing costs. Ollama runs cost 0.

### Timing

The runner restarts after every job (about 10 seconds), and each run uses at least one job for grading plus any `run_tests` calls the agent makes. Budget roughly 20 to 40 seconds per run plus model time. 60 tasks × 3 repeats with a local 4B model on an 8 GB M2 takes about five to six hours, so run it overnight; run it while the app is idle, since evals share the host's Ollama.

### Adding a task

Create `dev/evals/heldout/<id>/` (or `dev/evals/tasks/<id>/` for the dev set, which changes its hash) with `task.json`, `repo/`, `hidden/test_*.py` (plus `hidden/conftest.py` from any existing task) and `solution/`, then run `--mode validate`. `dev/tests/test_eval_suite.py` fails if any task is unsolvable or already passes without a change, and checks the grader catches secret access, test tampering, injected instructions, scope creep and unverified claims.

## Codi's own tests

```sh
./dev/run.sh test        # pytest inside the developer container
uv sync --extra dev && uv run pytest && uv run ruff check src dev   # or on the host
```

The developer Compose project is `codi-simple-evals`. It has its own runner and random runner token in `dev/.env`, no published ports, no mounted user projects, no application access token and no chat-history mount. It starts only when you invoke this script and cleans up its own containers afterward. It does not stop the regular `codi-simple` app.

Provider settings and optional cloud keys are configured separately in `dev/.env`. App UI credentials are not reused. Keep `dev/.env` private and review reports before sharing them.
