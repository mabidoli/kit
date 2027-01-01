---
name: vet
description: Review a plan from plans/ before it is built — a fresh-context reviewer extracts every claim the plan makes and checks each against the code with evidence, then decides whether the plan may be built without the person's approval. Reports; never rewrites the plan. Use after /kit:blueprint, before /kit:construct, above all for a DRAFT plan written by an agent.
argument-hint: <plan path, e.g. plans/add-login.md> (default: newest plan)
allowed-tools: Read, Glob, Grep, Agent, Bash(kit-plancheck *), Bash(git status *), Bash(git log *), Bash(git ls-files *), Edit(plans/*)
---
# Vet

Plan: $ARGUMENTS (if empty, the newest file in `plans/`; if none exists, stop and suggest `/kit:blueprint`).

A plan is a list of claims: about the code, about how the work will be proven, and about what the person wants. The first two can be checked. The third cannot — only the person knows what they want — so this skill never approves a guess about intent. It ends in one of two states: the plan may be built without asking, or the person has to look first.

1. **Shape first.** Run `kit-plancheck <plan>`. If it fails, stop: reply with its problems and write nothing into the plan — except that a plan whose first line is `Status: REVIEWED — auto-build` goes back to `Status: DRAFT — not approved`, because it no longer holds up. A plan with a missing section, an uncovered acceptance criterion or an open question is not reviewable.
2. **Review in a fresh context.** Launch one `Agent` (general-purpose, `model: "sonnet"`, read-only) and give it only the plan's path and the repo — not this conversation, and not your opinion of the plan. The session that wrote a plan is anchored on it, so never review a plan in the context that wrote it. If you cannot launch an agent, stop; the plan keeps (or, if it was REVIEWED, returns to) its DRAFT line. Note `git status` before launching. Brief it to find what is false, not to confirm the plan, and to return one row per claim:
   `ID · kind · claim · TRUE / FALSE / UNVERIFIABLE · evidence (path:line or the command it ran and what came back)`
   It extracts every claim of these kinds:
   - **Code** — each file, function, type, route, command, config key or existing test the plan names exists and behaves as the plan says. A file the plan creates must not already exist.
   - **Proof** — each command under Proof can run here (the script, test runner and paths exist), and each planned test would fail if its acceptance criterion were broken. A test that can pass against wrong code is FALSE.
   - **Coverage** — every acceptance criterion is proven by the tests that claim it, not merely mentioned by them; and the criteria together deliver the **Goal** — name any part of the Goal that no criterion reaches.
   - **Scope** — every step serves an acceptance criterion; name any step that does not.
   - **Intent** — every acceptance criterion and numbered assumption traces to words in the plan's **Request**. One that rests on inference is UNVERIFIABLE, never TRUE.
   No evidence means UNVERIFIABLE. It edits nothing.
3. **Check the check.** Confirm with `git status` that the reviewer changed nothing; if it did, discard its review and stop. Open the evidence for every FALSE and for a sample of the TRUE rows yourself. Drop findings that do not hold up, and recount: the totals you report are your own, after dropping, not the reviewer's.
4. **Class the plan.** It needs the person, however clean the review, if any step:
   - deploys, or changes what deploys (release config, infrastructure, CI that publishes);
   - spends money or changes billing;
   - sends anything to other people (messages, emails, posts, invitations);
   - deletes or migrates data, or changes a schema;
   - changes an interface others depend on (public API, CLI flags, file or wire formats);
   - adds or upgrades a dependency;
   - touches authentication, permissions, secrets or security settings — including any code that decides who may see or reach something, such as a login redirect or an access guard;
   - writes outside this repository.
5. **Write the review into the plan** as a `## Review` section at the end (replace an earlier one), changing nothing else in the plan's body:
   ```
   ## Review
   Verdict: PASS | FAIL
   Auto-build: yes | no — <reason>
   Reviewed: <date> by a fresh-context reviewer; <n> claims, <n> true, <n> false, <n> unverifiable; <n> reviewer findings dropped on checking
   <the claim table, FALSE and UNVERIFIABLE rows first>
   For the person: <what they should read — always the Goal and Proof, plus each UNVERIFIABLE intent row>
   ```
   `Verdict: PASS` needs zero FALSE rows. `Auto-build: yes` needs a PASS, zero UNVERIFIABLE rows of any kind, and no class from step 4. When in doubt about either, the answer is no.
6. **Set the status — only this way:**
   - `Auto-build: yes` and the first line is `Status: DRAFT — not approved` → replace that line with `Status: REVIEWED — auto-build`. `/kit:construct` will build it on a branch without asking.
   - `Auto-build: no` and the first line is `Status: REVIEWED — auto-build` (an earlier review cleared it; this one does not) → put `Status: DRAFT — not approved` back.
   - `Auto-build: no` otherwise → leave the first line as it is. A DRAFT stays a DRAFT.
   - A plan with no status line was approved by the person in plan mode: add the review, never a status.
7. Reply with the verdict, the auto-build decision and its reason, the FALSE and UNVERIFIABLE rows, and what the person should read. Do not fix the plan: a FAIL goes back to `/kit:blueprint`.
