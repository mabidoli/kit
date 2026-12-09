---
name: rulesmith
description: Generate or audit the project's .claude/rules/ — scans the codebase for its real folders, languages and conventions, proposes which rule activates for which paths, and writes path-scoped rule files plus a rules map in CLAUDE.md. Use on a new or inherited repo, to check that rules still match the code, or to turn /kit:critique findings into rules.
argument-hint: "[generate (default) | audit | from-critique]"
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Agent, Write(.claude/rules/*), Edit(.claude/rules/*), Edit(CLAUDE.md), Bash(ls *), Bash(git ls-files *), Bash(mkdir -p .claude/rules)
---
# Rulesmith

Mode: `$ARGUMENTS` (default `generate`). Rules are the project's always-correct memory: each loads **only** when Claude touches files matching its `paths:` globs, so context stays small and guidance sits next to the code it governs.

**Two writers share `.claude/rules/`.** Files named `precedent-*.md` belong to the precedent plugin (decisions agreed in conversation). Read them, count them as coverage, never edit or delete them — if one conflicts with the code, report it and suggest `precedent retire <id>` or `precedent add --supersedes`. Rulesmith owns every other rule file.

## Scan
1. `git ls-files` (or `ls`) for the real tree. Read `CLAUDE.md` and every `.claude/rules/*.md`.
2. Launch 2–3 parallel `Agent` calls (`subagent_type: "Explore"`), one per top-level area (e.g. backend, frontend, infra/tests). Ask each for: languages and frameworks, folder purposes, the conventions the code *actually follows* (naming, layering, error handling, API status codes, test style) with 2–3 `path:line` examples each, and the exact build/test commands. Findings only, no file dumps.

## Audit mode — stop here and report
For each existing rule: list its `paths:` globs and **count the files each glob matches** (`git ls-files` + glob). Report a table: rule · owner (rulesmith/precedent) · globs · files matched · verdict. Flag (a) globs matching zero files, (b) folders with source files no rule covers, (c) rules whose guidance contradicts what the scan found. Propose fixes; change nothing.

## Generate mode
1. Propose a **rule map** first, as a table — *rule file · activates on (globs) · what it enforces* — plus any always-on rules (no `paths:`). One rule per concern/area, not per file; target 4–8 rules, each under ~25 lines of concrete, checkable directives drawn from the scan (not generic best-practice filler). Include a `testing.md` rule and, for an HTTP API, the status-code contract (which status for validation failure, not found, conflict) — `/kit:blueprint`, `/kit:prove` and `/kit:rootcause` look for both.
2. Ask the user to confirm or adjust the map (one question). Do not write before they answer.
3. Write each `.claude/rules/<name>.md` with frontmatter:
   ```
   ---
   paths:
     - "glob/**/*.ext"
   ---
   ```
   Never overwrite an existing rule: if the file exists, show a diff-style summary and ask. Prefer extending over replacing.
4. Update `CLAUDE.md`: add/refresh a **Rules map** section (same table as step 1) between `<!-- rules:start -->` and `<!-- rules:end -->` markers, creating them if needed. Leave precedent's `<!-- precedent:start -->` block untouched.
5. **Verify** — re-run the audit logic on what you wrote: every glob matches ≥1 file, every source folder is covered. Report the counts. Fix misses before finishing.

## from-critique mode
Input: the *Rule candidates* from the latest `/kit:critique` (or the *Prevention* items from recent `plans/rca-*.md`). For each, decide: extend an existing rule, create a new rule, or reject as too specific. Show the proposed wording and target file (with its `paths:` globs), confirm once, then write and re-run the verification step above. A candidate that is really a decision someone made ("we agreed to…") goes to precedent instead (`precedent add`), not to a rule file.
