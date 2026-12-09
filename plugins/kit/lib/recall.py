"""kit-recall: find earlier Claude Code sessions on this machine by topic or date.

Reads the transcripts Claude Code already keeps under ~/.claude/projects (or
$CLAUDE_CONFIG_DIR/projects). Read-only, local, standard library only.

Only what the person typed and what Claude wrote back are searched and shown.
Tool output (file contents, command output) is never read into results, and
snippets pass through a secret scrubber, so a recall cannot leak a key that
once scrolled past in a terminal.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

SNIPPET = 180
PROMPT_PREVIEW = 140

_SECRET_PATTERNS = [
    re.compile(r"(?i)\b(bearer|token|api[_-]?key|secret|password|passwd|pwd)\b(\s*[:=]\s*|\s+)['\"]?[^\s'\"]{6,}"),
    re.compile(r"\b(sk|pk|rk|ghp|gho|ghs|github_pat|xox[abpr]|AKIA|AIza)[A-Za-z0-9_\-]{10,}"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}"),
    re.compile(r"://[^/\s:@]+:[^/\s@]+@"),
    re.compile(r"\b[A-Za-z0-9+/_\-]{40,}={0,2}"),
]


def scrub(text: str) -> str:
    for pat in _SECRET_PATTERNS:
        text = pat.sub("[redacted]", text)
    return text


def projects_root() -> Path:
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return Path(base) / "projects"


def repo_root(cwd: str) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            return os.path.realpath(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return os.path.realpath(cwd)


def parse_since(value: str | None, now: dt.datetime) -> dt.datetime | None:
    if not value:
        return None
    v = value.strip().lower()
    m = re.fullmatch(r"(\d+)\s*([hdw])", v)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        delta = {"h": dt.timedelta(hours=n), "d": dt.timedelta(days=n), "w": dt.timedelta(weeks=n)}[unit]
        return now - delta
    if v == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if v == "yesterday":
        return (now - dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        d = dt.datetime.strptime(v, "%Y-%m-%d")
        return d.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        raise SystemExit(f"kit-recall: --since takes 3d, 12h, 2w, today, yesterday or YYYY-MM-DD, not {value!r}")


def _ts(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _user_text(msg: dict) -> str:
    """What the person typed. Tool results and injected harness text are skipped."""
    content = msg.get("content")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        text = "\n".join(
            b.get("text", "") for b in content
            if isinstance(b, dict) and b.get("type") == "text"
        )
    else:
        return ""
    text = text.strip()
    if not text or text.startswith("<") or text.startswith("Caveat:"):
        return ""
    return text


def _assistant_text(msg: dict) -> str:
    content = msg.get("content")
    if not isinstance(content, list):
        return ""
    return "\n".join(
        b.get("text", "") for b in content
        if isinstance(b, dict) and b.get("type") == "text"
    ).strip()


@dataclass
class Session:
    path: Path
    session_id: str = ""
    cwd: str = ""
    branch: str = ""
    interactive: bool = False
    first: dt.datetime | None = None
    last: dt.datetime | None = None
    prompts: list[str] = field(default_factory=list)
    replies: list[str] = field(default_factory=list)


def load_session(path: Path) -> Session | None:
    s = Session(path=path, session_id=path.stem)
    try:
        fh = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return None
    with fh:
        for line in fh:
            if '"type":"user"' not in line and '"type":"assistant"' not in line \
                    and '"type": "user"' not in line and '"type": "assistant"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isSidechain"):
                continue
            kind = d.get("type")
            if kind not in ("user", "assistant"):
                continue
            ts = _ts(d.get("timestamp"))
            if ts:
                s.first = s.first or ts
                s.last = ts
            s.cwd = s.cwd or d.get("cwd", "")
            if not str(d.get("entrypoint", "cli")).startswith("sdk"):
                s.interactive = True
            s.branch = d.get("gitBranch") or s.branch
            msg = d.get("message") or {}
            if kind == "user":
                t = _user_text(msg)
                if t:
                    s.prompts.append(t)
            else:
                t = _assistant_text(msg)
                if t:
                    s.replies.append(t)
    if not s.prompts:
        return None
    return s


def in_scope(s: Session, root: str) -> bool:
    if not s.cwd:
        return False
    cwd = os.path.realpath(s.cwd)
    return cwd == root or cwd.startswith(root.rstrip(os.sep) + os.sep)


def _snippets(texts: list[str], terms: list[str], who: str, limit: int) -> list[str]:
    out = []
    for t in texts:
        low = t.lower()
        for term in terms:
            i = low.find(term)
            if i < 0:
                continue
            start = max(0, i - SNIPPET // 3)
            piece = " ".join(t[start:start + SNIPPET].split())
            out.append(f"{who}: …{scrub(piece)}…")
            break
        if len(out) >= limit:
            break
    return out


def score(s: Session, terms: list[str]) -> tuple[int, int]:
    """(terms matched, total hits) over what was typed and written, not tool output."""
    blob = ("\n".join(s.prompts) + "\n" + "\n".join(s.replies)).lower()
    matched = sum(1 for t in terms if t in blob)
    hits = sum(blob.count(t) for t in terms)
    return matched, hits


def _fmt_time(ts: dt.datetime | None) -> str:
    if not ts:
        return "?"
    return ts.astimezone().strftime("%Y-%m-%d %H:%M")


def preview(text: str, n: int = PROMPT_PREVIEW) -> str:
    one = " ".join(text.split())
    return scrub(one if len(one) <= n else one[: n - 1] + "…")


def find_sessions(root_dir: Path) -> list[Path]:
    if not root_dir.is_dir():
        return []
    return sorted(root_dir.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)


def search(args, now: dt.datetime | None = None) -> list[dict]:
    now = now or dt.datetime.now(dt.timezone.utc)
    since = parse_since(args.since, now)
    terms = [t.lower() for t in args.query if t.strip()]
    root = None if args.all else repo_root(args.cwd)
    results = []
    for path in find_sessions(projects_root()):
        if since and dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc) < since:
            continue
        if terms:
            try:
                raw = path.read_bytes().lower()
            except OSError:
                continue
            if not all(t.encode() in raw for t in terms[:1]):
                continue
        s = load_session(path)
        if not s:
            continue
        if root and not in_scope(s, root):
            continue
        if not s.interactive and not args.headless:
            continue
        if since and s.last and s.last < since:
            continue
        matched, hits = score(s, terms) if terms else (0, 0)
        if terms and matched == 0:
            continue
        results.append({
            "session": s.session_id,
            "when": _fmt_time(s.last),
            "_last": s.last or dt.datetime.min.replace(tzinfo=dt.timezone.utc),
            "cwd": s.cwd,
            "branch": s.branch,
            "prompts": len(s.prompts),
            "first_prompt": preview(s.prompts[0]),
            "matched": matched,
            "hits": hits,
            "snippets": (_snippets(s.prompts, terms, "you", 2) + _snippets(s.replies, terms, "claude", 2)) if terms else [],
        })
    results.sort(key=lambda r: (r["matched"], r["hits"], r["_last"]), reverse=True)
    for r in results:
        del r["_last"]
    return results[: args.limit]


def outline(session_id: str) -> dict | None:
    for path in projects_root().glob(f"*/{session_id}*.jsonl"):
        s = load_session(path)
        if not s:
            continue
        return {
            "session": s.session_id,
            "cwd": s.cwd,
            "branch": s.branch,
            "started": _fmt_time(s.first),
            "ended": _fmt_time(s.last),
            "prompts": [preview(p, 300) for p in s.prompts],
            "last_reply": preview(s.replies[-1], 1200) if s.replies else "",
            "resume": f"claude --resume {s.session_id}",
        }
    return None


def render(results: list[dict], scoped: bool) -> str:
    if not results:
        return "No matching sessions" + (" in this project. Try --all." if scoped else ".")
    lines = []
    for r in results:
        lines.append(f"{r['when']}  {r['session'][:8]}  [{r['branch'] or '-'}]  {r['cwd']}")
        lines.append(f"    started with: {r['first_prompt']}")
        for snip in r["snippets"]:
            lines.append(f"    {snip}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="kit-recall", description=__doc__.splitlines()[0])
    p.add_argument("query", nargs="*", help="words to look for (all ranked; the first must appear)")
    p.add_argument("--all", action="store_true", help="every project on this machine, not just this repo")
    p.add_argument("--since", help="3d, 12h, 2w, today, yesterday or YYYY-MM-DD")
    p.add_argument("--limit", type=int, default=8)
    p.add_argument("--session", help="show one session's outline (an id or its first 8 characters)")
    p.add_argument("--headless", action="store_true", help="include `claude -p` / SDK runs (skipped by default)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--cwd", default=os.getcwd(), help=argparse.SUPPRESS)
    args = p.parse_args(argv)

    if args.session:
        o = outline(args.session)
        if not o:
            print(f"kit-recall: no session {args.session!r}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(o, indent=2))
        else:
            print(f"{o['started']} → {o['ended']}  [{o['branch'] or '-'}]  {o['cwd']}")
            for i, pr in enumerate(o["prompts"], 1):
                print(f"  {i:>2}. {pr}")
            if o["last_reply"]:
                print(f"\n  last reply: {o['last_reply']}")
            print(f"\n  resume: {o['resume']}")
        return 0

    results = search(args)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(render(results, scoped=not args.all))
    return 0


if __name__ == "__main__":
    sys.exit(main())
