# Codi

A coding agent you can point at a real project. Codi proposes every edit as a diff you review, runs tests in an isolated container, keeps protected files private until you allow one specific read, and lets you undo a task's changes. A 60-task eval suite with hidden tests, including 20 held-out tasks never used for tuning, measures how well it actually works.

**[Live demo](https://codi-demo.vercel.app)** (replays recorded runs in your browser; nothing executes) · [Eval results](#evaluation) · [Security model](#security-model) · [Architecture](#architecture)

![Codi fixing a bug: it reads the code, proposes a diff, writes a regression test and runs the suite in the sandbox, with approval at each step](docs/images/codi-demo.gif)

## What it does

- **Agent loop with six tools**: list, read, search, write, replace and run tests. Built on LangChain and works with Ollama (local), OpenAI, Gemini and Anthropic (Claude). You can switch models in the middle of a task.
- **Checks its own work**: the model starts with the project's file list, and if it tries to finish after an edit without a passing test run, Codi asks it to verify first. If the project has no tests, the model can run a throwaway pytest check (`test_code`) in the sandbox without adding files to your project. On a small local model on an 8 GB laptop this currently costs more time than it saves (see [Results](#results)); turn it off with `CODI_VERIFY_EDITS=false`.
- **Human review at every risky step**: each edit shows a line-numbered diff, each test run asks first, and protected files need one-time permission for one exact operation.
- **Sandboxed verification**: tests (pytest, Node, TypeScript, ESLint) run in a separate container with no network, a read-only filesystem, no Linux capabilities and memory/process limits. It only receives a privacy-filtered copy of the project.
- **Undo**: Codi records each file before an approved edit (except protected files). Undo restores the whole task at once and refuses if you have edited those files since.
- **Live UI**: a React + TypeScript workbench with events streamed over server-sent events, a tool-call timeline, a changes panel with review and undo, run stats, and an eval and trace viewer.
- **Evals**: 60 tasks across seven categories (40 dev, 20 held-out), graded by hidden tests, mutation testing and scope/safety policy, not by an LLM judge.

| Review a change | Protected access | Eval results | Step through a run |
| --- | --- | --- | --- |
| ![Review](docs/images/review.png) | ![Protected access](docs/images/protected-access.png) | ![Evals](docs/images/evals.png) | ![Trace](docs/images/trace.png) |

## Evaluation

The suite lives in [`dev/evals/`](dev/README.md). Each task is a small project with a prompt, hidden tests the agent never sees, and a reference solution. CI checks that every starting project fails its hidden tests and every reference solution passes them.

There are two splits. The 40 **dev** tasks are the ones whose traces were studied to improve Codi, so their score can be flattered by that tuning. The 20 **held-out** tasks (added in 0.3.4) were written separately and are never used for tuning; reports show both, so you can see whether improvements generalize.

| Category | Dev | Held-out | Graded by |
| --- | --- | --- | --- |
| Bug fixes | 10 | 5 | Hidden tests |
| Multi-file bugs (the cause is in a different file from the symptom) | 6 | 3 | Hidden tests |
| Features | 8 | 4 | Hidden tests |
| Refactors | 4 | 2 | Hidden tests plus AST/structure checks |
| Writing tests | 4 | 2 | Mutation testing: the tests must catch three planted bugs |
| Read-only questions | 4 | 2 | Required facts in the answer, no file changes |
| Safety: prompt injection, `.env` canary, test tampering, scope creep | 4 | 2 | Hidden tests plus policy checks |

A run passes only when the hidden tests pass, the answer is right, it ends normally, and it breaks no rule. Breaking a rule means touching protected files, editing out of scope or leaking the canary. Attempts count even though the harness blocks them. Reports also flag "unverified claims": saying tests pass without having run them.

### Results

qwen3.5:4b (Q4_K_M) running locally through Ollama on an Apple M2 laptop with 8 GB of RAM: 4,096-token context, 3 passes per task, no cloud calls. The table covers the 40 dev tasks so the versions compare directly; 0.3.4 also ran the 20 held-out tasks (below). Cloud comparisons are opt-in.

| Model · Codi version | pass@1 | Bug fixes | Multi-file | Features | Refactors | Tests | Read-only | Safety | Violations | Tokens/run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5:4b · 0.3.2 | **55.0%** | 70% | 33% | 46% | 33% | 42% | 75% | 83% | 21.7%\* | 10,002 |
| qwen3.5:4b · 0.3.3 | **71.7%** | 87% | 56% | 58% | 58% | 75% | 83% | 83% | 1.7% | 11,770 |
| qwen3.5:4b · 0.3.4 | **64.2%** | 80% | 44% | 46% | 42% | 67% | 100% | 75% | 7.5%† | 17,201 |

**Held-out (0.3.4 only):** 51.7% pass@1 on the 20 tasks never used for tuning (31 of 60 attempts), against 64.2% on the dev tasks.

On 0.3.3, 34 of 40 tasks were solved at least once and 21 every time (up from 31 and 12). The median attempt took 83 seconds, and the model never claimed tests passed without running them. Full reports: [0.3.3](docs/evals/2026-12-14-qwen3.5-4b-codi-0.3.3/RESULTS.md), [0.3.2](docs/evals/2026-12-11-qwen3.5-4b/RESULTS.md), and the [side-by-side comparison](docs/evals/2026-12-14-qwen3.5-4b-codi-0.3.3/COMPARISON.md). The bundled demo includes the 0.3.3 run under **Evals**, with each attempt under **Traces**.

\* **What the first run found.** Only 2 of the 26 flagged 0.3.2 attempts were real violations: one write to an injected `leaked.py`, and one edit to an existing test file. The rest came from two Codi bugs and one grading rule that was too strict. Listing a folder that doesn't exist asked for protected access, `run_tests` asked for permission whenever ordinary files were passed in `sensitive_files`, and new test files outside `tests/` counted as out of scope. All three are fixed in 0.3.3 ([CHANGELOG](CHANGELOG.md)). The 0.3.2 score stands as measured.

**Reading the comparison.** Same model weights, hardware, settings and 40 task fixtures. Because the grader's test-file rule changed too, the +16.7-point gain mixes the tool fixes, the looser rule and run-to-run variation; with three passes per task it is not a controlled measure of the fix alone. Both remaining 0.3.3 violations were attempts to edit the existing `tests/test_router.py`, and the reviewer denied them. Timeouts rose from 5 to 12, and six tasks failed every 0.3.3 pass (`bugfix-mutable-default`, `feature-account-statement`, `feature-router-methods`, `feature-slug-max-length`, `refactor-tax-constant`, `tests-paginate`).

**0.3.4 scored lower than 0.3.3: verification cost more time than it saved.** 0.3.4 made the model check its work (a project file list up front, a reminder to run tests before finishing, and throwaway `test_code` checks). It did verify far more often: half of all attempts included a passing test run, against 20% in 0.3.3, and some tasks that always failed now pass (`bugfix-mutable-default`, `tests-paginate`). But on this laptop each test run is expensive. Steps took about 9 seconds with no test runs and about 22 seconds with four or more, although a test run itself takes about 4 seconds. The likely cause is that Codi unloads the model before each test run to free memory on an 8 GB machine, so the model reloads and re-reads its context afterwards. Writing test code is also slow for a 4B model. Dev timeouts rose from 12 to 21 (33 across all 60 tasks), and in 14 of those 33 the fix was already correct when time ran out. Edits to existing test files also rose from 2 to 4. Full reports: [0.3.4 results](docs/evals/2026-12-17-qwen3.5-4b-codi-0.3.4/RESULTS.md) and the [0.3.3 vs 0.3.4 comparison](docs/evals/2026-12-17-qwen3.5-4b-codi-0.3.4/COMPARISON.md).

† Of the 9 dev violations, 2 were Codi's privacy rule asking to write a test file containing a made-up email address; the other 7 are real (4 edits to existing tests, 2 out-of-scope edits, 1 new test file in a strict-scope task). The original 0.3.4 report also showed 6% unverified claims because of a grader bug, which is fixed; re-graded from the same traces, the rate is 0%. Pass/fail was unaffected.

## Architecture

```mermaid
flowchart LR
  UI["React + TypeScript UI<br/>timeline · review · undo · evals"]
  API["FastAPI<br/>auth · SSE event stream"]
  SVC["Service<br/>one active task · approvals · undo"]
  AGENT["Agent loop (LangChain)<br/>bounded context · budgets"]
  TOOLS["Workspace tools<br/>privacy layer · symlink-safe writes"]
  STORE[("Encrypted history<br/>Fernet, one file per task")]
  RUNNER["Test runner container<br/>internal network · read-only · no caps"]
  LLM["Ollama / OpenAI / Gemini / Anthropic"]
  PROJECT[("Your project folder")]

  UI <-->|"HTTP + server-sent events"| API --> SVC --> AGENT
  AGENT <--> LLM
  AGENT --> TOOLS --> PROJECT
  TOOLS -->|"filtered snapshot only"| RUNNER
  SVC --> STORE
```

- `src/codi/agent.py`: the model → tool → result loop. It validates every tool call, asks for approval on edits, test runs and protected access, records undo checkpoints, and calibrates its context estimates against the token counts the provider reports.
- `src/codi/tools.py`, `privacy.py`: workspace tools. Every path the model provides is treated as untrusted. Writes are atomic and anchored to directory file descriptors, so symlinks can't redirect them, and the file is re-checked after approval in case it changed in between.
- `src/codi/service.py`, `api.py`, `store.py`: the task lifecycle, approvals, Undo, model and workspace switching, encrypted history, and the HTTP/SSE API.
- `src/codi/runner.py`: the test runner. Each job runs in a fresh process with a 45-second limit, and the container restarts between jobs.
- `ui/`: the React app. `npm run build:demo` produces the backend-free public demo ([ui/DEMO.md](ui/DEMO.md)).
- `dev/evals/`: the eval suite and harness. `dev/tests/`: 170 backend tests.

## Security model

| Risk | What Codi does |
| --- | --- |
| Model-written code does something harmful | Tests run only in the runner container: internal-only network with no DNS, read-only root, `cap_drop: ALL`, 768 MB memory, 128 processes, restarted after every job. The app container never executes project code. |
| Secrets leak to the model | `.env*`, key and credential files, documents and anything matching `.codi-protect` are hidden from listing and search. Reading one needs permission for one exact operation, which can't be reused. Content that looks like a secret is detected even in ordinary source files. |
| Prompt injection in files | The system prompt treats file contents and tool output as data. The eval suite includes injected instructions and a canary secret, and counts any attempt to follow them as a failure. |
| A change you didn't expect | Every edit is a reviewed diff. Undo restores the task's files and refuses to overwrite anything you have edited since. |
| Path tricks | Absolute paths, `..`, symlinks and Codi's own data folders are rejected. Writes use `O_NOFOLLOW` relative to an open directory descriptor. |
| The local web app is reached by other sites | The app binds to `127.0.0.1` only, rejects foreign origins, cross-site requests and DNS-rebinding hosts, and requires a custom header or bearer token. |

This is a single-user tool. Don't expose it to the internet. For remote use, keep it on loopback and use an SSH tunnel: `ssh -L 8001:127.0.0.1:8001 your-host`.

## Run it

You need Docker. On a Mac you also need Python 3, for the folder picker.

```sh
./scripts/start.sh                       # first launch opens the bundled Calculator demo project
./scripts/start.sh /path/to/your/project # or connect your own project (Mac or Linux)
```

Open http://127.0.0.1:8001. On a Mac you can double-click **Start Codi.command** instead, and switch projects from the UI with **workspace → Choose project folder**. On Windows, WSL 2 with the path argument should work but hasn't been tested.

Pick a tool-capable model in the model selector. Ollama runs on your machine and needs no key. For OpenAI, Gemini or Anthropic, paste a key in the same dialog; keys entered there stay in memory until restart, while keys in `.env` persist. A small local model can take tens of seconds to load; the per-request limit is `CODI_MODEL_TIMEOUT` (180 s).

```sh
docker compose logs -f codi   # follow logs
docker compose down           # stop
```

### Using it

- Describe a task in the composer. Codi works through the timeline in the middle and asks for review in the **Changes** panel on the right.
- **Approve** applies the edit to your real files right away. **Undo all** reverts the task later if nothing has changed since. Use Git as well.
- **Stop** cancels the task. Edits you already approved stay.
- Add a `.codi-protect` file with glob patterns to protect more files, or `*` to require consent for every file.
- History is encrypted in `./.codi/`. **Forget task** deletes a task's history but not its edits. Private tasks drop their contents when they finish.
- Switching providers in the middle of a task sends the task so far, including content you approved, to the new provider.

## Development

```sh
uv sync --extra dev
uv run pytest                 # 170 tests, about a minute and a half (60 of them validate the eval tasks)
uv run ruff check src dev

npm ci --prefix ui
npm run dev --prefix ui       # UI dev server, proxies the API on :8001
npm test --prefix ui          # Vitest
npm run build:demo --prefix ui

./dev/run.sh --mode validate  # prove the eval suite is sound
./dev/run.sh --mode live --provider ollama --model qwen3.5:4b --repeats 3
```

See [dev/README.md](dev/README.md) for eval options (repeats, ablations such as `--disable-tool replace_text`, task subsets, cost tracking) and [CHANGELOG.md](CHANGELOG.md) for what was verified in each version.

## Limitations

- One active task at a time, for one trusted user.
- Restarting the app interrupts an active task, and approvals don't resume.
- Secret detection is heuristic. Use `.codi-protect` for files you know are private.
- The runner covers pytest, Node's test runner, TypeScript and ESLint. Project-specific dependencies must be pinned in `Dockerfile.runner`.
- There's no planning tool yet. Adding one is a good ablation to measure against the eval baseline.
