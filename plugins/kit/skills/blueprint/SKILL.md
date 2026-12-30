---
name: blueprint
description: Design an implementation using Claude Code's plan mode — explore with Explore agents, design with a Plan agent, get the user's approval, then save the approved plan to plans/<slug>.md. Run by an agent, which cannot use plan mode, it saves a DRAFT plan for the person to approve. Use before any non-trivial change.
argument-hint: <feature, bug or task>
allowed-tools: Read, Glob, Grep, Agent, EnterPlanMode, ExitPlanMode, Write(plans/*)
---
# Blueprint

Task: $ARGUMENTS

The value of this skill is that **nothing gets built until the user has approved a plan**. Use the harness's plan mode so that is enforced, not promised.

1. Call `EnterPlanMode`. From here until approval you may not edit source files.
   **No plan mode available** (you are a subagent, or the run is headless, so `EnterPlanMode` cannot be called or the person cannot be asked): the approval still belongs to the person. Follow steps 2–5 without plan mode and edit no source files. Write the plan to `plans/<kebab-slug>.md` with `Status: DRAFT — not approved` as its first line, then return the path, a 3-line summary and any open question to whoever called you. Do not build from it. Only the person's approval removes the DRAFT line.
2. **Explore** — if `/kit:prime` has not run this session (if `ai-tasks/<feature>/prime-report.md` exists, read it instead), launch 1–3 parallel `Agent` calls (`subagent_type: "Explore"`) scoped to the files this task touches. Reuse existing patterns; note `path:line`.
3. **Clarify only what blocks** — one short question to the user if a decision changes the design; otherwise record an explicit assumption.
4. **Design** — launch one `Agent` with `subagent_type: "Plan"`, giving it the task, the exploration findings and the constraints from `CLAUDE.md` + matching `.claude/rules/`. Challenge its output: is there a smaller change that meets the goal?
5. **Present** with `ExitPlanMode`. A plan without a complete test plan is not ready to present — fix it first. The plan must contain:
   - **Goal** — user-visible outcome, one or two sentences, and the goal behind it: what this outcome is for. If the request names only an activity ("add X", "fix Y"), state the outcome you infer as a numbered assumption.
   - **Approach & why** — the choice made and the main alternative rejected.
   - **Steps** — ordered, small, each listing files touched, as `- [ ]` checkboxes. Mark steps that touch disjoint files as *parallelizable*.
   - **PRD coverage** — a table mapping every numbered requirement in the spec to the test IDs that prove it. Anything the spec leaves open becomes an explicit, numbered **assumption**.
   - **Behavior matrix** — every user action × {success, validation failure (400), not found (404), conflict (409), server error (500)/network down, double-submit, slow or out-of-order response}. For UI work this is the UI's failure-mode spec; each non-trivial cell must map to a test ID or be marked out of scope with a reason. Statuses and bodies follow the project's HTTP status contract and API-response handling rules in `.claude/rules/`, if they exist; if not, state the contract as numbered assumptions.
   - **What the fakes can't prove** — if tests use a fake (in-memory DB, mocked HTTP), list the behavior the fake cannot show (constraints, column limits, migrations) and assign a real-stack check in **Proof** for each.
   - **Test plan** — the contract the rest of the loop is judged against. A table: **ID · layer (unit/integration/component/e2e) · file · test name · behavior asserted · covers step(s)**. Rules: every step maps to at least one test ID; include the failure/edge cases, not just the happy path; a bug fix lists the reproducing test first; choose the lowest layer that can prove the behavior. If a step genuinely cannot be tested, say why and give the manual check instead.
   - **Proof** — the judge is something outside this session (a test that fails if the claim is false, a measured number, the real page), never Claude's reading of its own work. Exact commands to run the whole suite and the planned tests specifically (e.g. a `--filter`/`-t` expression), plus the stack smoke checks for `/kit:prove`. If the change touches the UI, Proof includes a browser check of the real page covering the behavior matrix's failure cells.
   - **Out of scope** and **Risks**.
6. After approval, write it verbatim to `plans/<kebab-slug>.md` and reply with the path and a 3-line summary. If the user rejects it, revise in plan mode — do not exit until approved.
