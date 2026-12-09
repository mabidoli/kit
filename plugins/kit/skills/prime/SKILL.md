---
name: prime
description: Get oriented in a repo before touching anything, and optionally prime context for one feature. Maps stack, entry points, commands, conventions and risks with parallel read-only Explore agents, reports a briefing, and with a feature name also writes ai-tasks/<feature>/prime-report.md for planning. Use at session start, on an inherited or unfamiliar repo, or before planning a feature.
argument-hint: "[feature-name or focus area, e.g. checkout-refunds or \"auth\"]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Agent, Bash(git status *), Bash(git log *), Bash(git branch *), Bash(git ls-files *), Bash(ls *), Bash(kit-recall *), Write(ai-tasks/**)
---
# Prime

Focus: `$ARGUMENTS` (blank = whole repo, briefing only).

Read-only, except for the prime report. Goal: a briefing accurate enough to plan against, built without filling the main context with file dumps.

## 1. Cheap facts first (do these yourself)
- Read `CLAUDE.md` (and `AGENTS.md` if present). List `.claude/rules/` — names and `paths:` globs only. Rules named `precedent-*` are kept by the precedent plugin: they are agreed decisions, treat them as binding.
- `git status -sb`, `git log --oneline -10`, `git branch --show-current`.
- List `plans/` and `ai-tasks/` (unfinished plans = work in flight).
- Detect the stack from the manifests present: `*.sln`/`*.csproj`, `package.json`, `angular.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `Dockerfile`, `compose*.y*ml`.
- If the project ships language agents in `.claude/agents/` (e.g. `python-pro.md`, `angular-architect.md`), read the ones matching the detected stack.
- If the repo has its own code index or code-search tool (CodeGraph, Serena, a `scripts/*index*`), query it for the focus before fanning out.
- Optional: `kit-recall <focus words> --limit 3` to see whether an earlier session already worked on this.

## 2. Fan out Explore agents — in ONE message, in parallel
Launch 2–3 `Agent` calls with `subagent_type: "Explore"` (thoroughness "medium"; "very thorough" only for a large repo or when the focus asks). Split by lane so they never overlap:
- **Backend/runtime** — entry points, routing/endpoints, data layer, config, how it is built and tested.
- **Frontend/client** — app shell, routing, state/data access, component layout, how it is built and tested.
- **Infra** — Docker/compose, CI, env vars, ports, health checks, scripts.
Add a lane for the focus if given; drop a lane the repo doesn't have. Every prompt asks for *file:line pointers, the conventions actually used (not assumed), the exact build/test/run commands, and anything fragile or surprising* — findings, not file contents.

## 3. Briefing (max ~25 lines)
1. **What it is** — one sentence.
2. **Stack & how to run it** — exact commands, ports.
3. **Map** — where things live, with `path:line` pointers.
4. **Conventions in force** — and whether `.claude/rules/` already covers them.
5. **State of play** — branch, uncommitted work, open plans, failing/missing tests.
6. **Risks & unknowns** — what you could not verify (say so).
7. **Gaps in Claude's setup** — placeholder `CLAUDE.md` or folders with no rules → suggest `/kit:rulesmith`.

## 4. Feature report (only when a feature name was given)
Write `ai-tasks/<feature>/prime-report.md`: the briefing above narrowed to the feature — overview, languages and agent context loaded, architecture around the feature, the files it will likely touch (`path:line`), conventions and tests that apply, current state, concerns. `/kit:blueprint` reads it.

End with "Primed." Do not start implementing.
