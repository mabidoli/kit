"""kit-altitude: UserPromptSubmit hook. One nudge, at most once per session.

When a session opens with a short task-level request that names no outcome,
add one line of context asking Claude to state the outcome it assumes and the
outside check that would prove it, then carry on. Never blocks, never rewrites
the prompt, and stays silent for questions, slash commands, steering words and
every prompt after the first. Any error means silence.
"""
from __future__ import annotations

import json
import os
import re
import sys

MAX_CHARS = 160   # longer openings usually carry their own context
MIN_WORDS = 4     # "status", "continue", "go ahead" are steering, not new work
SCAN_BYTES = 2_000_000

_OUTCOME = re.compile(
    r"(?i)\b(so that|so we|so i|in order to|because|goal|outcome|objective|purpose|"
    r"done when|acceptance|criteria|success|should (?:be|never|always|stay)|must (?:be|never|always|stay)|"
    r"keep (?:it|the|this|them|our|my)|make sure|ensure|until|never again|from now on)\b"
)
_QUESTION = re.compile(
    r"(?i)^(what|why|how|when|where|who|which|is|are|was|were|does|do|did|can|could|should|would|will|"
    r"explain|describe|show me|tell me|list|summari[sz]e)\b"
)

NUDGE = (
    "kit: this session opens with a short task-level request that names no outcome. "
    "If the work is more than trivial, say in one line the outcome you assume it serves "
    "and the check outside this conversation that would prove it (a test, a number, a second reviewer), "
    "then proceed without waiting for a reply. If it is trivial, a question, or the outcome is "
    "already clear from the project, ignore this."
)


def session_started(transcript_path: str) -> bool:
    """True once Claude has answered in this transcript, so this is not the opening prompt."""
    if not transcript_path:
        return False
    try:
        with open(transcript_path, "rb") as fh:
            head = fh.read(SCAN_BYTES)
    except OSError:
        return False
    return b'"type":"assistant"' in head or b'"type": "assistant"' in head


def wants_nudge(prompt: str) -> bool:
    text = " ".join((prompt or "").split())
    if not text or text[0] in "/!#<":
        return False
    if len(text) > MAX_CHARS or len(text.split()) < MIN_WORDS:
        return False
    if text.endswith("?") or _QUESTION.match(text):
        return False
    return not _OUTCOME.search(text)


def main() -> int:
    if os.environ.get("KIT_ALTITUDE", "1") == "0":
        return 0
    try:
        d = json.load(sys.stdin)
        if session_started(str(d.get("transcript_path") or "")):
            return 0
        if not wants_nudge(str(d.get("prompt") or "")):
            return 0
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": NUDGE}}))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
