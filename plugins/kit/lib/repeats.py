"""kit-repeats: find requests you keep making across Claude Code sessions.

Groups similar typed prompts from different sessions and lists the groups that
recur. A request made in three or more sessions is a candidate for a standing
outcome ("keep X true") instead of another one-off fix.

Read-only, local, standard library only. Uses the same transcript reader as
kit-recall, so only what was typed is read and examples are scrubbed of secrets.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recall  # noqa: E402

HEAD = 300        # only the opening of a prompt says what was asked
MIN_TOKENS = 3    # fewer content words is steering ("yes go ahead"), not a request
MAX_TOKENS = 40
MAX_CHARS = 600   # longer text is a paste or a spec, not a request someone retypes
SIMILAR = 0.5     # Jaccard overlap of content words to count as the same request

_STOP = frozenset("""
a an the and or but if then so to of in on at for from with by as is are was were be been it its this that
these those i you we me my our your can could would should please now just also do does did done have has had
need want let lets go ok okay yes no not all any some into up out about again still here there what which how
when where why will them they he she his her us am im ive dont doesnt cant thanks thank one two new use using
""".split())
_WORD = re.compile(r"[a-z][a-z0-9_\-]+")
# Text the harness puts in the user turn (skill bodies, hook feedback, messages from other agents).
_INJECTED = re.compile(
    r"<[a-z][\w\-]*[\s>]|^(Base directory for this skill|Stop hook feedback|Another Claude session|"
    r"This session is being continued|Caveat:|\[)", re.I)
_NOISE = re.compile(r"https?://\S+|(?:~|\.{1,2})?/[\w.@/\-]+|\b[0-9a-f]{7,}\b")


def tokens(text: str) -> frozenset[str]:
    low = _NOISE.sub(" ", text[:HEAD].lower())
    return frozenset(w for w in _WORD.findall(low) if w not in _STOP)


def eligible(prompt: str) -> frozenset[str] | None:
    text = prompt.strip()
    if not text or text[0] in "/!#<" or len(text) > MAX_CHARS or _INJECTED.search(text):
        return None
    toks = tokens(text)
    return toks if MIN_TOKENS <= len(toks) <= MAX_TOKENS else None


def find(args, now: dt.datetime | None = None) -> list[dict]:
    now = now or dt.datetime.now(dt.timezone.utc)
    since = recall.parse_since(args.since, now)
    root = None if args.all else recall.repo_root(args.cwd)
    sessions = []
    for path in recall.find_sessions(recall.projects_root()):
        if since and dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc) < since:
            continue
        s = recall.load_session(path)
        if not s or (root and not recall.in_scope(s, root)):
            continue
        if not s.interactive and not args.headless:
            continue
        if since and s.last and s.last < since:
            continue
        sessions.append(s)
    sessions.sort(key=lambda s: s.last or dt.datetime.min.replace(tzinfo=dt.timezone.utc))

    groups: list[dict] = []
    index: dict[str, set[int]] = {}
    for s in sessions:
        for prompt in s.prompts:
            toks = eligible(prompt)
            if not toks:
                continue
            best, best_score = None, 0.0
            for gi in set().union(*(index.get(t, ()) for t in toks)):
                seed = groups[gi]["tokens"]
                overlap = len(toks & seed) / len(toks | seed)
                if overlap > best_score:
                    best, best_score = gi, overlap
            if best is None or best_score < SIMILAR:
                best = len(groups)
                groups.append({"tokens": toks, "sessions": {}, "examples": []})
                for t in toks:
                    index.setdefault(t, set()).add(best)
            g = groups[best]
            g["sessions"][s.session_id] = s
            example = recall.preview(prompt)
            if example not in g["examples"] and len(g["examples"]) < 3:
                g["examples"].append(example)

    out = []
    for g in groups:
        if len(g["sessions"]) < args.min:
            continue
        seen = sorted(g["sessions"].values(), key=lambda s: s.last or now)
        out.append({
            "sessions": len(seen),
            "first": recall._fmt_time(seen[0].last)[:10],
            "last": recall._fmt_time(seen[-1].last)[:10],
            "projects": sorted({s.cwd for s in seen if s.cwd}),
            "session_ids": [s.session_id for s in seen],
            "examples": g["examples"],
        })
    out.sort(key=lambda r: (r["sessions"], r["last"]), reverse=True)
    return out[: args.limit]


def render(results: list[dict], scoped: bool, minimum: int) -> str:
    if not results:
        return f"No request recurs in {minimum}+ sessions" + (" in this project. Try --all or a longer --since." if scoped else ".")
    lines = []
    for r in results:
        where = r["projects"][0] if len(r["projects"]) == 1 else f"{len(r['projects'])} projects"
        lines.append(f"{r['sessions']} sessions  {r['first']} → {r['last']}  {where}")
        for ex in r["examples"]:
            lines.append(f"    “{ex}”")
        lines.append("    sessions: " + " ".join(i[:8] for i in r["session_ids"][-6:]))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="kit-repeats", description=__doc__.splitlines()[0])
    p.add_argument("--all", action="store_true", help="every project on this machine, not just this repo")
    p.add_argument("--since", default="30d", help="3d, 12h, 2w, today, yesterday or YYYY-MM-DD (default 30d)")
    p.add_argument("--min", type=int, default=3, help="sessions a request must appear in (default 3)")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--headless", action="store_true", help="include `claude -p` / SDK runs (skipped by default)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--cwd", default=os.getcwd(), help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    results = find(args)
    print(json.dumps(results, indent=2) if args.json else render(results, not args.all, args.min))
    return 0


if __name__ == "__main__":
    sys.exit(main())
