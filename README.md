# kit

A Claude Code marketplace with two plugins: **kit**, a working kit of skills, and **precedent**, project memory. Install both on any machine in two commands.

```bash
/plugin marketplace add mabidoli/kit
/plugin install kit@kit
/plugin install precedent@kit
```

Then run `kit-check` in a Claude session (or `! kit-check`) to see what the machine has and lacks.

Needs `python3` 3.9+ and `git`. Optional: [`rtk`](https://github.com/rtk-ai/rtk) for compressed command output, `gh` for CI state in sitreps, CodeGraph/Serena for code search.

## Skills

| Skill | What it does |
|---|---|
| `/kit:prime [feature]` | Orient in a repo: parallel read-only Explore agents map stack, commands, conventions and risks into a short briefing. With a feature name it also writes `ai-tasks/<feature>/prime-report.md`. |
| `/kit:rulesmith [generate\|audit\|from-critique]` | Generate or audit `.claude/rules/` from the real code: path-scoped rule files plus a rules map in `CLAUDE.md`, verified so every glob matches files and every folder is covered. |
| `/kit:blueprint <task>` | Plan in plan mode, with a test plan, behavior matrix and proof commands, saved to `plans/` only after approval. |
| `/kit:construct [plan]` | Build an approved plan with strict red → green, parallel agents only on disjoint files. |
| `/kit:prove [plan\|quick]` | Run builds, suites, a stack smoke test and hostile inputs; report PASS/FAIL with real output. Never patches. |
| `/kit:critique [target]` | Fresh-context reviewers (correctness, security, conventions + tests) in parallel; verified, ranked findings. |
| `/kit:rootcause <bug>` | Reproduce with a failing test, trace the causal chain with evidence, write `plans/rca-*.md`. Never fixes. |
| `/kit:mend [rca]` | Fix from the RCA, red → green, with its prevention item done. |
| `/kit:deepen <task>` | Rewrite a task into a deeper version before any work starts: what a top professional would add, the raw material, the methods, and the outside check that proves the result. Runs only after you approve the rewritten prompt. |
| `repeats` | Find requests you keep making across sessions (`kit-repeats`) and propose a standing outcome for each, with a check and a mechanism. Claude uses it when you ask "what do I keep asking for". Proposes only. |
| `sitrep` | Goal / state / next for one scope, with every state claim re-verified. Claude uses it when you ask "where are we". |
| `recall` | Find earlier sessions on this machine by topic or date (`kit-recall`). Claude uses it when you ask "what did we do about…". |

**Who can run them.** You can start any skill by typing it. Claude and its subagents can also invoke every skill through the Skill tool, except `/kit:deepen`, which waits for your approval and so only runs when you type it. `/kit:blueprint` needs plan mode, which subagents do not have: run by an agent it saves the plan as `Status: DRAFT — not approved`, and `/kit:construct` refuses a DRAFT plan until you approve it.

The build skills form a loop: **prime → rulesmith → blueprint → construct → prove → critique**, and for bugs **rootcause → mend**. Critique's rule candidates feed back into `rulesmith from-critique`.

## Memory: two kinds

- **precedent** keeps what was *agreed* — decisions, preferences, corrections, failure lessons — as plain markdown in the project (`CLAUDE.md`, `.claude/rules/precedent-*.md`), with who, why, where and until when. See [mabidoli/precedent](https://github.com/mabidoli/precedent).
- **recall** finds what was *done* — earlier sessions in Claude Code's own transcripts on this machine. It searches only what you typed and what Claude answered, never tool output, and scrubs anything that looks like a secret. `kit-recall <words> [--since 3d] [--all]`, `kit-recall --session <id>`.

Rulesmith and precedent share `.claude/rules/`: rulesmith owns the rule files it writes, precedent owns `precedent-*.md`, and neither edits the other's.

## Hooks

| Event | What | Off switch |
|---|---|---|
| `PreToolUse` (Bash) | If `rtk` is installed, rewrites the command through `rtk hook claude` so long output comes back compressed. Without rtk, does nothing. | `KIT_RTK=0` |
| `UserPromptSubmit` | When a session opens with a short task-level request that names no outcome, adds one line asking Claude to state the outcome it assumes and the outside check that would prove it, then carry on. Silent for questions, slash commands, steering words and every prompt after the first. Never blocks or rewrites a prompt. | `KIT_ALTITUDE=0` |
| `SessionStart` | If CodeGraph or Serena is installed or configured as an MCP server, adds three lines of routing guidance (CodeGraph for structure, Serena for exact symbols). Otherwise adds nothing. | uninstall the tool |

All three fail open: a missing tool or an error never blocks a command, a prompt or a session.

## No network, no model calls

The plugin's own code makes no network or model calls. `kit-recall` and `kit-repeats` read local files only.

## Develop

```bash
python3 -m unittest discover -s tests -t .
claude plugin validate . && claude plugin validate plugins/kit
./try-kit ~/some-project      # run Claude with this checkout loaded, without installing
```

## Credits

`/kit:deepen`, `repeats`, the opening-prompt hook and the Goal/Proof wording in `/kit:blueprint` apply ideas from Felix Rieseberg's ["How to be more ambitious"](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/): ask for the outcome, go deeper instead of bigger, and let something outside the conversation judge the result.

The CodeGraph/Serena routing guidance and the rtk hook pattern are adapted from [agentmesh](https://github.com/sasanchezcorrea/agent-mesh) (MIT).
