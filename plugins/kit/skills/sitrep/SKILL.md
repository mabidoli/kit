---
name: sitrep
description: Situation report on demand for one scope — the current goal, the current state re-verified by running checks (never quoted from a stale doc), and the next concrete step. Detects scope from the current directory or a named target and reads whatever that scope uses to track state (goals/roadmap file, state/resume file, plans/, task queue, git + CI + tests). Use for "sitrep", "status", "where are we", "what's next", "recap". Not for recalling past sessions (use kit recall) or a multi-project daily review.
argument-hint: "[target — blank for the current directory]"
---
# SitRep

Answer three questions about **one** scope, in order: what is the goal, what is actually true now, what moves state toward goal next. Built from re-checked facts, not remembered ones.

## 1. Resolve scope
- **Target named** (`$ARGUMENTS`): resolve it. If `CLAUDE.md` or a projects/alias file maps names to paths, check that first. If nothing resolves, ask — don't pick the nearest-sounding thing.
- **No target**: walk up from the current directory to the first marker of a tracked scope — a goals/roadmap file, a state/resume file, `ISA.md`, a task-queue config, `plans/`, a `.git` root. Nearest wins.
- **Nothing found**: say no scope resolved and ask what to report on. Never default to "everything".
State the resolved scope in one line before continuing.

## 2. Find what this scope tracks (use what exists, invent nothing)
1. Goals/roadmap file — priority order, ideally "done means X" per item. Source for GOAL.
2. State/resume file, newest `plans/*.md` (unticked checkboxes, Red/Green log), `ai-tasks/*/` — source for STATE, to be verified.
3. Decision log / open questions — items blocked on a person are blockers, not next steps. Kept decisions (`.claude/rules/precedent-*.md`, CLAUDE.md precedent block) count as constraints.
4. A task queue (issues, beads, a board) — often the best NEXT source.
5. Git + CI — branch, ahead/behind, dirty tree, last commit, latest CI run (`gh run list -L 3` when it's a GitHub repo).
6. The test suite or build, when cheap enough for a status check.

## 3. Re-verify, don't transcribe
For every claim about current state: if a command can confirm it, run it and report what came back. If no command exists, mark the claim **UNVERIFIED**. A fresh number beats a quoted number every time they might disagree.

## 4. Report — this shape, every time
```
GOAL   <current priority, one or two lines, with what "done" means>
STATE  <what is true now; each claim marked verified-now, fresh-source (CI, queue), or UNVERIFIED>
NEXT   <the smallest one or two actions that move state toward goal; name the blocker if blocked>
```
Supporting detail goes after these three lines, never before.

## 5. End with a question, not a guess, when
- scope resolution found more than one candidate (name them, say which you picked), or
- the next step needs a decision only the reader can make (tradeoff, money, irreversible) — report it as a decision pending.

Next steps are the next one or two moves, not a plan dump.
