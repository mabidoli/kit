---
name: mend
description: Fix a bug from an RCA in plans/ using strict red-green — confirm the reproducing test fails, apply the smallest fix for the proven root cause, watch it go green, then run the whole suite. Use after /kit:rootcause.
argument-hint: <RCA path, e.g. plans/rca-duplicate-links.md> (default: newest rca-* file)
disable-model-invocation: true
---
# Mend

RCA: $ARGUMENTS (default: newest `plans/rca-*.md`; if none exists, stop and suggest `/kit:rootcause`).

1. Read the RCA, `CLAUDE.md`, and the `.claude/rules/` matching the files in the **Fix plan**. Check `git status`.
2. **RED** — run the reproducing test(s) from the Test plan. Confirm each **fails for the reason the RCA states**. If it passes, or fails differently, the RCA is wrong or stale: stop, say so, and send the user back to `/kit:rootcause`. Do not "fix" anyway.
3. **GREEN** — make the smallest change that removes the root cause named in the RCA, in the files the Fix plan lists. Not the symptom, not neighbouring cleanup. Re-run the repro test and show it pass.
4. **Regression tests** — add the remaining Test plan rows (neighbouring cases), each watched failing first when it can fail, passing after.
5. **Refactor only if red→green exposed duplication**, and only with the suite green before and after.
6. **Closing gate** — run the full backend and frontend suites fresh. Every test ID in the RCA must exist and pass. Record a one-line **Red/Green log** at the bottom of the RCA (`T1 red: <failure msg> → green`). If anything is unmet, report it and don't close.
7. Do not commit unless asked. Finish with: root cause, the diff summary (`git diff --stat`), test results, then recommend `/kit:prove` and `/kit:critique`.

## Prevention gate
The RCA's **Prevention** item must be done before closing: implemented (a rule in `.claude/rules/` via `/kit:rulesmith from-critique`, a `precedent add` with a `--match` matcher, a check, or a test class) or explicitly deferred in the RCA with a reason. A fix without its prevention is half a fix.
