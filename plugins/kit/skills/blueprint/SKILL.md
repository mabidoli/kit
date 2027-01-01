---
name: blueprint
description: Design an implementation using Claude Code's plan mode — explore with Explore agents, design with a Plan agent, get the user's approval, then save the approved plan to plans/<slug>.md. Every plan states numbered acceptance criteria; when the request does not say enough to write them, it asks instead of guessing. Run by an agent, which cannot use plan mode, it saves a DRAFT plan for the person to approve or for /kit:vet to review. Use before any non-trivial change.
argument-hint: <feature, bug or task>
allowed-tools: Read, Glob, Grep, Agent, EnterPlanMode, ExitPlanMode, Write(plans/*), Bash(kit-plancheck *)
---
# Blueprint

Task: $ARGUMENTS

The value of this skill is that **nothing gets built until the user has approved a plan**. Use the harness's plan mode so that is enforced, not promised.

1. Call `EnterPlanMode`. From here until approval you may not edit source files.
   **No plan mode available** (you are a subagent, or the run is headless, so `EnterPlanMode` cannot be called or the person cannot be asked): the approval still belongs to the person. Follow steps 2–5 without plan mode and edit no source files. Write the plan to `plans/<kebab-slug>.md` with `Status: DRAFT — not approved` as its first line, then return the path, a 3-line summary and any open question to whoever called you, and name `/kit:vet <path>` as the next step. Do not build from it. Only the person's approval, or a passing `/kit:vet` review, changes the DRAFT line — never you, and never the context that wrote the plan.
2. **Explore** — if `/kit:prime` has not run this session (if `ai-tasks/<feature>/prime-report.md` exists, read it instead), launch 1–3 parallel `Agent` calls (`subagent_type: "Explore"`) scoped to the files this task touches. Reuse existing patterns; note `path:line`.
3. **Acceptance criteria, or a question** — before designing, write the acceptance criteria: numbered `AC1`, `AC2`, …, each one a result someone outside this session could observe and mark pass or fail ("a logged-out visitor who opens /account lands on /login", not "auth works"). Draw them from the request and the spec.
   If you cannot write them — the request does not say what done looks like, two readings would give different criteria, or a criterion would rest on your guess about what the person wants — that is a gap in the request, not something to assume. Ask the person, naming exactly what is missing and the readings you see; keep it to the questions that change the criteria. Where nobody can be asked (subagent or headless), list each gap under **Open questions** and leave the plan a DRAFT: an open question blocks the build.
   Assumptions are for details that do not change what done means (a default, a name, a layout). Record those as numbered assumptions and carry on.
4. **Design** — launch one `Agent` with `subagent_type: "Plan"`, giving it the task, the exploration findings and the constraints from `CLAUDE.md` + matching `.claude/rules/`. Challenge its output: is there a smaller change that meets the goal?
5. **Present** with `ExitPlanMode`. A plan without acceptance criteria and a complete test plan is not ready to present — fix it first. Use these `##` headings, spelled this way, so `kit-plancheck <plan>` can check the plan's shape (run it before presenting; in plan mode an open question is the one failure you may present, as a question). The plan must contain:
   - **Request** — what was asked, in the person's own words, quoted. `/kit:vet` traces every criterion back to it.
   - **Goal** — user-visible outcome, one or two sentences, and the goal behind it: what this outcome is for. If the request names only an activity ("add X", "fix Y"), state the outcome you infer as a numbered assumption.
   - **Acceptance criteria** — the numbered `AC` list from step 3. Done means every one of them passes.
   - **Approach & why** — the choice made and the main alternative rejected.
   - **Steps** — ordered, small, each listing files touched, as `- [ ]` checkboxes. Mark steps that touch disjoint files as *parallelizable*.
   - **PRD coverage** — when there is a written spec, a table mapping every numbered requirement in it to the acceptance criteria and test IDs that prove it. A detail the spec leaves open becomes an explicit, numbered **assumption**; a gap in what done means is an open question (step 3).
   - **Behavior matrix** — every user action × {success, validation failure (400), not found (404), conflict (409), server error (500)/network down, double-submit, slow or out-of-order response}. For UI work this is the UI's failure-mode spec; each non-trivial cell must map to a test ID or be marked out of scope with a reason. Statuses and bodies follow the project's HTTP status contract and API-response handling rules in `.claude/rules/`, if they exist; if not, state the contract as numbered assumptions.
   - **What the fakes can't prove** — if tests use a fake (in-memory DB, mocked HTTP), list the behavior the fake cannot show (constraints, column limits, migrations) and assign a real-stack check in **Proof** for each.
   - **Test plan** — the contract the rest of the loop is judged against. A table: **ID (`T1`, `T2`, …) · layer (unit/integration/component/e2e) · file · test name · behavior asserted · covers (AC ids and steps)**. Rules: every acceptance criterion and every step maps to at least one test ID; include the failure/edge cases, not just the happy path; a bug fix lists the reproducing test first; choose the lowest layer that can prove the behavior. If a criterion or step genuinely cannot be tested, say why and give the manual check under **Proof**, naming the `AC` it covers.
   - **Proof** — the judge is something outside this session (a test that fails if the claim is false, a measured number, the real page), never Claude's reading of its own work. Exact commands to run the whole suite and the planned tests specifically (e.g. a `--filter`/`-t` expression), plus the stack smoke checks for `/kit:prove`. If the change touches the UI, Proof includes a browser check of the real page covering the behavior matrix's failure cells.
   - **Out of scope** and **Risks**.
   - **Open questions** — what only the person can answer. `None` when there are none; anything else blocks `/kit:construct`.
6. After approval, write it verbatim to `plans/<kebab-slug>.md` and reply with the path and a 3-line summary. If the user rejects it, revise in plan mode — do not exit until approved.
