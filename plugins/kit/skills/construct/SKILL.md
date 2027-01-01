---
name: construct
description: Build an approved plan from plans/ — step by step, tests alongside code, parallel subagents only for independent steps with disjoint files, ticking checkboxes as it goes. Use after /kit:blueprint.
argument-hint: <plan path, e.g. plans/add-login.md> (default: newest plan)
---
# Construct

Plan: $ARGUMENTS (if empty, the newest file in `plans/`; if none exists, stop and suggest `/kit:blueprint`).

1. If the plan's first line says `Status: DRAFT`, stop: it has not been approved. Say so and ask for the person's approval (or `/kit:blueprint`); never remove the DRAFT line yourself. Otherwise read the plan, `CLAUDE.md`, and the `.claude/rules/` files whose `paths:` match what you will touch. Confirm the working tree state with `git status` and say if it's dirty.
2. Group steps into waves. A wave may run in parallel **only** if its steps touch disjoint files — dispatch those as background `Agent`s (default `model: "sonnet"`; `haiku` for mechanical edits), each given its exact step, files, and the relevant rules. Everything else runs sequentially in this session. Prefer 2–4 agents per wave, and never run repo-wide git operations while agents are active.
3. **Strict red → green → refactor, from the plan's Test plan.** For each step: write its planned tests (use the plan's IDs in the test names or comments), run them and confirm they **fail for the right reason** (red), then implement until they pass (green). A test that passes before the code exists is wrong — fix the test. Do not weaken or delete a planned test to get green; if one is wrong, record it under **Deviations**.
   After each step or wave run the planned tests for that step plus the surrounding suite (commands from `CLAUDE.md`). Tick a step's checkbox only when its tests exist **and** pass. Add any tests you discover are needed to the Test plan table as new IDs. Keep a one-line **Red/Green log** at the bottom of the plan (`T2 red: <failure message> → green`) — it is the evidence that the test was seen failing first. Refactor only when green.
4. Stay in scope. If the plan is wrong (missing file, bad assumption), stop, record it under a **Deviations** heading at the bottom of the plan, and either apply the smallest fix or ask the user if the change is material.
5. Do not commit, push or deploy unless asked.
6. **Closing gate — you may not report completion until:** the full backend and frontend suites have been run in this session and pass, and every test ID in the Test plan has a matching implemented test that passed. Report that as a short list (`T1 ✅ … T7 ✅`, suite counts); if anything is unmet, say what and stop — do not close.
7. Finish with: steps done, test results, deviations, files changed (`git status -s`), then recommend `/kit:prove`.

## Evidence rules
- **Red must be an assertion failure.** Create the minimal stub first (type/signature, empty route, `throw new NotImplementedException()`, `raise NotImplementedError`) so the tests compile and fail on *behavior*. A missing-module or compile error is not red.
- **Record red unfiltered.** Capture the failing test's message in the Red/Green log; never pipe red output through `head`/`grep` before reading it.
- **Lane agents:** put the stub-first rule and the file-lane limits in every agent brief. After an agent reports, verify its claims yourself — read the plan file and re-run its tests — before ticking any checkbox. Agent reports are claims, not evidence.
