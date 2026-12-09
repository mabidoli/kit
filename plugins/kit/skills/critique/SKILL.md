---
name: critique
description: Runs the test suites, then an independent review by fresh-context reviewer agents (correctness, security, conventions + test quality) in parallel, synthesized into verified, ranked findings; re-runs the tests before closing. Doesn't modify source. Use after /kit:prove, before committing.
argument-hint: [branch | path | blank for the working-tree diff]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Agent, Bash(git diff *), Bash(git status *), Bash(git log *), Bash(git show *)
---
# Critique

Target: $ARGUMENTS (default: `git diff HEAD` plus untracked files from `git status`).

Why subagents: the session that wrote the code is anchored on its own reasoning. Reviewers start cold and see only the diff and the rules.

0. **Run the tests first** — run every suite fresh (commands from `CLAUDE.md`). If anything fails, stop and report the failure as a BLOCKER before reviewing; a red suite is not reviewable work.
1. Collect the diff and the list of changed files. If a matching plan exists in `plans/`, read its **Test plan** table and include it in every reviewer's brief. Identify which `.claude/rules/*.md` match them (by `paths:` globs, plus rules with no `paths:`).
2. Launch **three `Agent` calls in one message** (general-purpose, `model: "sonnet"`, read-only). Give each the diff, the changed paths, the matching rules, and exactly one lens:
   - **Correctness** — logic errors, edge cases, async/concurrency, error handling, backend↔frontend contract breaks, migrations vs model drift.
   - **Security** — input validation, secrets, injection, authn/z, CORS, unsafe defaults, container/compose exposure.
   - **Conventions & tests** — violations of the matching rules, needless complexity, dead code, and test quality: is every planned test ID implemented, does each assert the behavior it names (not just that code ran), are failure/edge cases covered, would the test fail if the code were broken, any skipped/weakened/deleted tests.
   Each must return findings as `SEVERITY path:line — problem — fix` with a one-line *evidence quote from the code*, and must not report anything it can't point to.
3. **Verify before reporting** — for every BLOCKER/MAJOR, open the cited lines yourself; drop what doesn't hold up, and say how many were dropped. Merge duplicates across lenses.
4. **Closing gate** — re-run the suites once more after the review (nothing may have changed, but prove it) and include the final counts. A missing planned test, a failing suite, or a test that wouldn't catch a regression of its own behavior is at least MAJOR and blocks "approve".
5. Output grouped by BLOCKER / MAJOR / MINOR, then *what's good* (1–3 lines), the test results (suite counts + planned-test coverage `n/n`), and a verdict: approve · approve with nits · changes requested. Do not modify source files.

## Rule candidates
After the verdict, for every confirmed BLOCKER/MAJOR, add one line: the rule that would have prevented it, and whether an existing `.claude/rules/` file already covers it. Hand the uncovered ones to `/kit:rulesmith from-critique`. A finding that is really a team decision (not a code convention) goes to `precedent add` instead.
