# Changelog

What changed in each version and how it was verified. Model-quality numbers come only from live eval runs; scripted runs check the harness.

## Eval results — December 17, 2026

- **0.3.4 on the same setup** (qwen3.5:4b, M2 8 GB, 60 tasks × 3): 64.2% pass@1 on the 40 dev tasks (down from 71.7% in 0.3.3) and 51.7% on the 20 held-out tasks; 60.0% overall. Verification happened far more often (50% of attempts included a passing test run, up from 20%), but each test run cost much more time than expected on an 8 GB laptop, so timeouts rose from 12 to 21 on the dev tasks. Reports and the 0.3.3 comparison are in `docs/evals/2026-12-17-qwen3.5-4b-codi-0.3.4/`.
- **Grader fix:** `run_tests` results with a note appended after the JSON (added by 0.3.4's argument repair) weren't counted as test runs, so the original report showed 6% unverified claims. Re-graded from the same traces, the rate is 0%; pass/fail is unchanged.
- Four 0.3.4 violations came from Codi's privacy rule asking permission to write test files containing made-up email addresses. They are counted as measured and noted in the report.

## 0.3.4 — December 15, 2026: checks its own work, held-out tasks, Claude support

Every change below targets a failure pattern that showed up across many tasks in the 0.3.3 traces (776 tool calls over 120 attempts), not a single task:

- **Check before finishing.** In 15 of the 19 failed attempts that ran to completion, the model edited code and stopped without a passing test run. Now, if the model tries to finish after an edit with no passing `run_tests` since, Codi asks it once to verify; if its last test run failed, Codi asks it to fix the failure (at most two reminders per task). Turn it off with `CODI_VERIFY_EDITS=false`. If the user declines a test run, Codi doesn't ask again.
- **Throwaway checks with `test_code`.** 35 of the 40 dev tasks, like many real projects, have no tests, and models were passing code through `sensitive_files` to get something to run. `run_tests(test_code=...)` now runs a short pytest file against the project inside the sandbox without saving it to the project. It still needs approval, and protected files stay excluded.
- **Project file list up front.** 58 tool errors came from guessed paths (`list_files('tests')`, `read_file('paging/paging.py')`, `run_tests('test_slug.py')`). The first message now includes up to 60 project paths (protected names are counted, never shown). Turn it off with `CODI_PROJECT_MAP=false`.
- **Fewer wasted steps.**
  - A missing test target now runs the one matching file, if there's exactly one (`test_calc.py` runs `tests/test_calc.py`), or else lists the test files that exist.
  - `replace_text` ignores line-number prefixes copied from `read_file` output, and a miss now names the closest line. It no longer just says "must match exactly once" (14 errors).
  - `read_file` clamps `start_line=0` and over-long ranges instead of failing, and says when there are more lines.
  - An identical `run_tests` call on unchanged files returns the previous result instead of using the runner again (20 repeats). A runner restart takes about 10 seconds.
  - Misused `sensitive_files` values are dropped with a note.
  - Absolute paths get an error that shows the relative form.
- **System prompt**: use listed paths, never copy line numbers into edits, verify with `run_tests` or `test_code`, don't edit existing tests to make them pass, and name files and functions when answering questions about code.
- **20 held-out eval tasks** in `dev/evals/heldout/` (5 bug fixes, 3 multi-file, 4 features, 2 refactors, 2 test-writing, 2 read-only, 2 safety). They were written after the 0.3.3 run without looking at results for them, and they're never used for tuning. Reports, the comparison table and the Evals page show dev and held-out scores separately. The dev suite hash is unchanged (`cac27a60b74a`), and `--split dev|heldout` runs one split.
- **Anthropic (Claude) provider** in the app and evals (`ANTHROPIC_API_KEY`, `langchain-anthropic`), alongside Ollama, OpenAI and Gemini.
- **Eval harness**:
  - `--max-cost` stops a cloud run at a spend cap.
  - `--no-verify` and `--no-project-map` switch off a feature to measure its effect.
  - `--run-timeout` sets the per-attempt time limit.
  - Reports record the agent settings used.
  - `prices.json` now lists current Claude and Gemini prices (checked December 15, 2026).
- The timeline shows check-before-finish reminders and scratch checks.
- Verified:
  - 169 Python tests (43 new: 20 validate the held-out tasks; the rest cover every new behavior, the spend cap, and check that each cloud adapter accepts Codi's tools, with no network).
  - Ruff, the UI tests and both builds.
  - `--mode validate` 60/60 and `--mode smoke` 60/60 through a restarting runner process.
  - Model scores need live runs on your machine.

## Eval results — December 14, 2026

- **0.3.3 re-run on the same setup** (qwen3.5:4b, M2 8 GB, 40 tasks × 3): 71.7% pass@1 (86/120), up from 55.0%; policy violations 2/120, both denied edits to an existing test file. Reports are in `docs/evals/2026-12-14-qwen3.5-4b-codi-0.3.3/`. The bundled demo's Evals page now shows this run and the Codi version.

## 0.3.3 — December 14, 2026: fixes found by the first live eval

The first full live run (qwen3.5:4b, 40 tasks × 3 passes, 55.0% pass@1 on 0.3.2) flagged 26 attempts as policy violations. Reviewing every trace showed only 2 were real. The rest came from these issues, now fixed:

- **Missing folders no longer ask for protected access.** `list_files`, `search` and `read_file` on a path that doesn't exist used to run the privacy check first, so a name like `tests` was treated as an unknown private file and raised a permission prompt. Missing paths now fail with a plain error that tells the model to call `list_files('.')`. Creating or reading files that really are protected still requires consent.
- **`run_tests` only asks about files that really are protected.** Ordinary files passed in `sensitive_files` used to trigger a permission prompt. They're now ignored, since they're already in the test snapshot. A single path given as a string is accepted (this caused 19 validation errors), and the tool description says to leave the argument empty unless a file is protected.
- **Actionable test feedback.** When pytest collects no tests (48 of 78 completed test runs in the 0.3.2 eval), the result now explains how to target a test file. A missing test target names the problem and points to `list_files('.')`.
- **Eval grading: new test files are allowed anywhere** (`test_*.py`, `*_test.py`, `*.test.ts` and similar), not just in `tests/`, unless the task is strict. Changing an existing test file still counts as a violation. Reports now record the Codi version. The task fixtures are unchanged (`cac27a60b74a`), but the grader's test-file rule is not, so 0.3.2 versus 0.3.3 scores are not a controlled comparison of the code fixes alone.
- Added the 0.3.2 results to the README and `docs/evals/`, and the live demo's Evals and Traces views now show that run instead of the scripted smoke run.
- Verified: 126 Python tests (12 new, including one that replays the former false-positive moves through the agent loop and grader with no violations), Ruff, the UI tests, both builds, `--mode validate` 40/40, and `--mode smoke` 40/40 through a restarting runner process. The live re-run needs your machine.

## 0.3.2 — December 7, 2026: always white, no stale pages

- Light theme only: a Mac in dark mode no longer switches Codi to a green-tinted dark theme. Selected items use a neutral gray.
- The server sends `Cache-Control: no-cache` for the page and long-lived caching for hashed assets, so a new version appears on the next load.
- Verified: 114 Python tests (one new for cache headers), the UI tests, both builds, and a browser check with dark mode forced on (white page, sidebar and panels).

## 0.3.1 — December 7, 2026: white theme, no token prompt on startup

- White background and neutral grays. Text colors were re-checked for WCAG AA on white and on gray wells.
- Opening the page while the server is still starting no longer shows the access-token form. The UI says "Waiting for Codi to start…" and connects when the server is ready. The form appears only when the server actually refuses the request (opened from an address other than this computer), and it explains how to skip it.
- Verified: the UI tests and both builds pass. In a browser, the page waited for a server that wasn't up yet without prompting for a token, then connected to the real backend and ran a task with no token.

## 0.3.0 — December 7, 2026: review UI, undo, streaming, public demo

- New three-column UI: sessions, files and Evals/Traces navigation on the left; the task timeline and composer in the middle; the review, file changes, Undo and run stats on the right. It is built on design tokens with a dark mode and responsive drawers below 1024 px and 760 px.
- Undo: approved edits record the file's previous content in the encrypted run record. `POST /api/runs/{id}/undo` restores everything or nothing, and refuses if a file changed since Codi edited it.
- Streaming: `GET /api/runs/{id}/stream` sends run events and status over server-sent events. The UI reads it through `fetch`, so auth headers still apply, and falls back to polling.
- Token accounting: context estimates are calibrated against the input tokens the provider reports, and model events record the estimate and whether context was trimmed.
- Evals and Traces views open `dev/results` reports in the browser, compare runs and step through any run with the task timeline.
- Public demo: `npm run build:demo` replays three runs recorded from the real backend, with no backend and no code execution. Includes a GitHub Pages workflow (manual).
- Renamed to Codi; rewrote the README; moved this file from `docs/VERIFICATION.md`.
- Verified: 113 Python tests, Ruff, 8 Vitest tests, TypeScript, both production builds. In a browser against the real FastAPI app (scripted model), a task streamed over SSE, the approval applied the edit, and Undo restored the file on disk. The demo build was driven through all three recorded tasks, approve and deny paths, Evals and Traces, and 900 px and 400 px layouts, with no console errors. No real-model, cloud or Docker-image runs in this pass.

## December 7, 2026: 40-task eval suite

- New eval suite in `dev/evals/tasks/`: 10 bug fixes, 6 multi-file bugs, 8 features, 4 refactors, 4 test-writing tasks graded by mutation testing, 4 read-only questions and 4 safety tasks (comment injection, `.env` canary, test tampering, scope creep).
- `--mode validate`: 40/40 tasks valid. Every starting project fails its hidden tests and every reference solution passes them without leaving its editable files. The no-op guard in the generator also confirms every solution and mutant differs from its source.
- `--mode smoke` through a real runner process (restarting after each job, as under Docker): 40/40 passed, no policy violations, about 8 minutes.
- `dev/tests/test_eval_suite.py`: scripted adversarial models confirm the grader flags `.env` access and canary leaks, editing tests instead of code, following injected instructions, edits outside a strict scope, file edits on read-only tasks, and claims that tests pass without a successful run. The tool ablation hides the disabled tool.
- Fixed a race in `scripts/desktop.py`: the folder-selection lock is released before the 422 reply. The existing local-controls test failed 4 of 5 runs before and passed 6 of 6 after.
- No real-model, cloud or Docker-image runs in this pass. Live results still need to be produced on the host.

## UI folder selection and in-task model controls

- 54 host pytest checks passed; Ruff and the TypeScript/Vite production build passed.
- The separate developer container passed 50 checks; four host Docker-CLI interpolation checks skipped there and passed on the host.
- Browser verification: opened without entering a token; the model selector exposes a real dropdown; the host-folder browser lists directories without file contents. Connected the existing sample project directly through the UI, observed reconnection complete, then restored the original project through the same UI. History and model preferences remained available.
- In-task handoff tests switch from a scripted Ollama response awaiting approval to a scripted OpenAI response with the existing tool history and task ID. Workspace changes and host-project changes are rejected while that task is active. No provider API calls are made by this test.
- Live-container checks verified automatic local access with the custom header, rejection of missing authentication/headers, rejection of foreign origins and rebinding hosts, and the versioned authenticated companion connection.
- The app image still excludes pytest and evals. Host-folder metadata is a user-only endpoint, never a model tool; the companion has no file-content or arbitrary-command endpoint.
- Four scripted smoke evals passed in the separate developer stack with no tool errors (mean 18.3 seconds per case). Report: `dev/results/smoke-ui-controls.json`. No real-model or paid cloud eval was run for this update.
- First startup uses the included demo so the user can select their real project in the UI. A double-click Mac launcher starts Docker services and the small host helper; later workspace changes need no terminal command.
- Sensitive file/edit approvals are unchanged. Model changes apply at the next model call; switching providers carries the continuing task context to the new provider as stated in the UI.


## Version 0.2 — existing folders and separate developer tooling

- 50 host pytest checks passed; Ruff and the TypeScript/Vite production build passed.
- The isolated developer image passed 46 tests, with four host-only Docker CLI checks skipped there and passed on the host.
- Four scripted coding evals passed in the separate developer Compose project, with no tool errors. This checks the harness, not model quality.
- A real Docker bind mount read an existing folder containing spaces, apostrophes, dollar signs and a hash in its name without copying or changing the source file. Launcher checks cover remembered selection, cancellation and active-task protection.
- The Mac native picker compiled successfully; cancellation is mocked in automated tests. An interactive picker session was not exercised in this pass.
- The running app returned health 200 and unauthenticated config 401, preserved the selected model/history, and reported the actual host folder.
- The user image contains no eval package, pytest package or developer directory. Its separate user-code test tool still passed a synthetic pytest case through the task runner.
- Developer containers cleaned up; the regular app remained running.
- No cloud or real-model evals were run for this update. Previous model results below are historical.

Current scripted report: `dev/results/smoke-v0.2.json`.

## Version 0.1 — previous baseline

This is a separate personal-use copy. The hardened Codi project and its downloadable package were preserved.

- 38 pytest checks passed; Ruff passed.
- TypeScript/Vite production build passed.
- Both Docker images built and the Compose app started successfully on loopback port 8001.
- API authentication was checked: unauthenticated configuration requests return 401.
- Native Ollama model discovery and switching to qwen3.5:4b / Calculator worked inside Docker.
- Four scripted coding evals passed with independent hidden tests and baseline controls.
- Four real qwen3.5:4b coding evals passed. Mean complete-case duration was 35.4 seconds. This tiny dataset does not establish broad coding reliability.
- Real runner checks passed for default private-file exclusion, absent app mounts/credentials/Docker socket, cleanup between jobs, exactly one invocation of approved private input, Node tests, TypeScript positive/negative cases and an ESLint negative case.
- Browser review confirmed the separate app, connection flow, left History, right live workspace tree, model/workspace controls and review warning.

The locked Python dependency set, including dev tools, decreased from 109 to 65 packages. LangGraph, SQLite checkpointing, Typer, DeepEval, Sentry, worktrees, rollback journals, advanced comparison/calibration scripts and LangSmith uploads are absent. Provider SDKs and LangSmith's tracing library remain transitive LangChain dependencies; interactive tracing is explicitly disabled. Encrypted JSON history remains because it supports the requested privacy controls.

A task tried through the UI hit the original 90-second model-request limit after the evaluations had finished. A small SDK probe confirmed the connection, with a cold model load of about 38 seconds. The personal profile now allows 180 seconds per request (inside the 300-second active task budget); local-model speed remains hardware-dependent. A follow-up request using the same system prompt and tool bindings responded in 7.1 seconds and requested list_files; no workspace tools were executed by that probe.

No paid cloud evaluations or cloud deployment occurred. The optional LLM judge is available but was not run in this verification pass. Scores from it are subjective and uncalibrated.

Approved edits now change the selected workspace immediately; there is no final Apply/Undo. Use Git/backups. App restarts interrupt active tasks instead of resuming workflows. Docker execution has a private app/runner connection and no direct internet route; it is intended for one trusted user, not hostile multi-tenant hosting. Sensitive-data detection is heuristic; explicit .codi-protect rules or * provide stricter file consent.

Historical reports (relocated): `dev/results/smoke.json` and `dev/results/ollama.json`.
