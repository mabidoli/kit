---
name: prove
description: Prove the work functions with evidence — discovers the project's build/test/run commands, executes them, smoke-tests the running stack, and reports PASS/FAIL per check with the real output. Reports failures; never patches them. Use before claiming anything is done.
argument-hint: [plan path or "quick" to skip the stack smoke test]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash
---
# Prove

"Should work" is not a result. Run it, show what it printed.

1. **Discover commands** from `CLAUDE.md` (Commands table) and, if absent, from manifests (`pyproject.toml` scripts and tool sections, `Makefile`/`justfile`, `package.json` scripts, CI workflow files, `compose*.yaml`). Do not invent commands; if you can't find one, report the gap.
2. **Static + full suites** — build with warnings as errors where supported, then run every test suite (backend, frontend) fresh — never trust results quoted from earlier. Record pass/fail/skipped counts. Skipped or ignored tests are reported, not hidden.
3. **Stack smoke test** (skip if `$ARGUMENTS` is `quick`) — bring the stack up with the prod-like compose file if present (else the default), wait for readiness (prefer `docker compose up -d --wait` when services define healthchecks; otherwise poll a real **API route** through the proxy, cap ~90 s — never nginx's own paths: it answers the SPA with 200 for anything), then hit: the health endpoint, one real API call that touches the data layer (write + read back if a write endpoint exists), and the frontend root. Always tear down (`down -v`) even on failure; never leave containers running.
4. **Plan traceability** — if a plan in `plans/` matches the work (or `$ARGUMENTS` names one), read its **Test plan** table. For every test ID: confirm the test exists (grep for its name/file), run it individually via the plan's filter, and record PASS/FAIL/MISSING. Then run the plan's **Proof** commands and compare outcomes to its **Goal**. A MISSING or skipped planned test is a FAIL. If there is no plan, say so and judge on the suites only.
5. **Hostile-input pass** — for every endpoint the change touches, send: a value at max length + 1, a value that is only valid *before* normalization, an empty `{}` body, wrong JSON types, unicode/accents, and an unknown id. **Invariant: no input may produce a 5xx**; each must return the status the project's HTTP status contract (in `.claude/rules/`, else the plan's assumptions) specifies. Report any 5xx as FAIL with the API log line.
6. **UI check (required when frontend files changed)** — load the running page in a real browser (claude-in-chrome or equivalent), exercise the happy path and the failure cells of the plan's behavior matrix (e.g. stop the API, submit invalid input, double-click delete), and check the console for errors. If no browser tool is available, report **`UI NOT VERIFIED`** in the verdict — never imply it was checked.

Report a table: **check · command · PASS/FAIL · evidence** (counts, status codes, key log line), followed by a second table **test ID · test · PASS/FAIL/MISSING** when a plan exists. On failure include the minimal log excerpt that shows why. End with an overall verdict and the single most important next action. Do not edit files.
