---
name: rootcause
description: Root-cause analysis for one specific bug — reproduce it with a failing test, trace the causal chain to the actual defect with evidence, and write an RCA plus a test plan to plans/rca-<slug>.md. Diagnoses only; never fixes. Hand the result to /kit:mend.
argument-hint: <bug description, error message, or failing scenario>
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Agent, Write(plans/*), Write(**/tests/**), Write(**/test_*.py), Write(**/*_test.py), Write(**/*.test.*), Write(**/*.spec.*), Bash(git log *), Bash(git diff *), Bash(git blame *), Bash(docker compose ps), Bash(docker compose logs *)
---
# Root cause

Bug: $ARGUMENTS

A fix without a proven cause is a guess. Goal: a falsifiable explanation, a reproducing test that fails *because of that cause*, and a fix plan someone else can execute. **Do not edit source code** — the only files you may write are the RCA document and the reproducing test.

1. **Pin the symptom** — expected vs actual, exact error/output, where it was observed. If the report is vague, ask one question; otherwise state the assumption.
2. **Reproduce** — find the smallest input that triggers it (an API call, a component state, a DB row). If it can't be reproduced, say so and list what's missing; do not theorize past that point.
3. **Localize** — launch 1–2 parallel `Agent` calls (`subagent_type: "Explore"`) on the suspect lanes (e.g. endpoint → data layer; component → service). Ask for the call path with `path:line`, recent changes (`git log`/`git blame` on those lines), and anything that handles the failing case differently. Findings only, no file dumps.
4. **Causal chain (Five Whys)** — from symptom, ask "why?" until you reach a cause that is a *code or design defect you can point to*, not a symptom or a person. Every link needs evidence (a `path:line`, a log line, a test result). Mark each link **confirmed** or **hypothesis**.
5. **Competing hypotheses** — list at least two plausible causes and the observation that would rule each out. Run the cheapest discriminating check (read code, run a query, run the repro). Eliminate until one remains. Note what you ruled out and why.
6. **Failing test (red)** — write the minimal test that reproduces the bug at the lowest sensible layer, following the project's testing rule in `.claude/rules/` if one exists and tagging it with its ID (e.g. `# T1`). Run it. It must **fail for the stated reason** (assert the right message/value, not a compile error). Leave it failing.
7. **Write `plans/rca-<kebab-slug>.md`:**
   - **Symptom** · **Impact** · **Reproduction** (exact steps/command)
   - **Root cause** — one paragraph + `path:line`
   - **Causal chain** — numbered, each *confirmed*/*hypothesis*, with evidence
   - **Ruled out** — hypotheses eliminated and how
   - **Why it wasn't caught** — the test or check that was missing
   - **Fix plan** — minimal change, files touched, and what *not* to change
   - **Test plan** — table **ID · layer · file · test name · behavior · covers**, starting with the red repro test, plus regression tests for neighboring cases
   - **Proof** — commands for `/kit:prove`
   - **Prevention** — one systemic improvement (a rule, a check, a test class), not a reminder to be careful
8. Reply with the RCA path, the root cause in one sentence, and the failing-test output proving it. Recommend `/kit:mend plans/rca-<slug>.md`.
