---
name: deepen
description: Rewrite a task into a deeper version of itself before any work starts — what a top professional would do that wasn't asked for, the raw material they would start from, the methods and tools they would use, and the outside check that would prove the result. Shows the rewritten prompt and waits for approval. Use on analysis, research, review and investigation work.
argument-hint: <the task as you would normally ask it>
disable-model-invocation: true
---
# Deepen

Task as asked: $ARGUMENTS

The aim is a **deeper** version of this task, not a bigger one: the same question, answered the way the best person in the field would answer it. Do no work on the task itself until the rewritten prompt is approved.

1. **Answer four questions**, two or three lines each, specific to this task and to what is reachable from here (the repo, the data, the tools and connectors in this session):
   - **Unasked** — what would a top professional in this field do that the request did not ask for?
   - **Raw material** — what primary sources would they start from, instead of summaries or what either of us already believes? Name the files, tables, logs, transcripts or documents.
   - **Methods and tools** — which instruments would they use (a query, a script, a statistical test, a reproduction, a benchmark), where a casual answer would use prose and a table?
   - **Outside judge** — what, outside this conversation, would show the result is right or wrong? A test that fails if the claim is false, a number measured before and after, a second reviewer with fresh context. Claude's own opinion of its output does not count.
2. **State the outcome** in one sentence: what should be true afterwards and what that is for. If the request names only an activity, name the outcome you infer and mark it as an assumption.
3. **Rewrite the prompt** to ask for that. Describe the work with verbs (measure, reproduce, compare, attack), not with nouns (a report, an analysis). Name methods a role would use; do not ask Claude to play the role. Keep it to what can actually be done here; anything that needs access you lack goes in a short "would need" list, not in the prompt.
4. **Show** the four answers, the outcome and the rewritten prompt, then ask once: run it as written, or change something? Wait for the answer.
5. **On approval, run the rewritten prompt**, and report against the outside judge from step 1: what it showed, with the real output.

Rules:
- Deeper is not longer. If the rewritten prompt only adds sections to the deliverable, it failed; start again from the raw material.
- If the task is small or mechanical and the four answers come back thin, say so and offer to just do it.
- Never invent a source or a tool. If nothing outside the conversation can judge the result, say that plainly; it is the most useful finding.
