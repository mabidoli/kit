#!/usr/bin/env python3
"""kit-plancheck: structural check of a plan written by /kit:blueprint.

Answers one question without a model: is this plan complete enough to build from?
It checks shape only (sections, ids, coverage, open questions, status). Whether the
plan's claims about the code are true is /kit:vet's job, not this script's.

Exit 0 = passes, 1 = problems found, 2 = the plan could not be read.
"""
import argparse
import json
import re
import sys

REQUIRED = ["request", "goal", "acceptance criteria", "steps", "test plan", "proof", "open questions"]
EMPTY = re.compile(r"^[\s\-*_.]*(none|n/?a|nothing)?[\s\-*_.]*$", re.I)
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
AC = re.compile(r"\bAC\d+\b")
TEST = re.compile(r"\bT\d+\b")


def sections(text):
    """Map lower-cased heading text to the body under it (up to the next heading)."""
    out, name, buf, fenced = {}, None, [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else HEADING.match(line)
        if m:
            if name is not None:
                out.setdefault(name, "\n".join(buf))
            name, buf = re.sub(r"[*_`:]", "", m.group(1)).strip().lower(), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        out.setdefault(name, "\n".join(buf))
    return out


def status(text):
    for line in text.splitlines():
        if line.strip():
            m = re.match(r"\s*Status:\s*(\w+)", line)
            return m.group(1).upper() if m else None
    return None


def check(text, auto=False):
    problems = []
    secs = sections(text)
    for name in REQUIRED:
        if name not in secs:
            problems.append(f"missing section: ## {name.capitalize()}")
    if problems:
        return problems

    for name in ("request", "goal", "proof"):
        if not secs[name].strip():
            problems.append(f"section is empty: ## {name.capitalize()}")

    criteria = []
    for line in secs["acceptance criteria"].splitlines():
        m = AC.search(line)
        if m and m.group(0) not in criteria:
            criteria.append(m.group(0))
    if not criteria:
        problems.append("no acceptance criteria: expected lines with ids AC1, AC2, …")

    tests = set(TEST.findall(secs["test plan"]))
    if not tests:
        problems.append("test plan has no test ids: expected T1, T2, …")

    covered = set()
    for line in secs["test plan"].splitlines():
        if TEST.search(line):
            covered.update(AC.findall(line))
    for line in secs["proof"].splitlines():  # a manual check named in Proof also covers a criterion
        covered.update(AC.findall(line))
    for ac in criteria:
        if ac not in covered:
            problems.append(f"{ac} is not covered by any test in the Test plan or check in Proof")
    defined = set(criteria)
    for ref in sorted(set(AC.findall(secs["test plan"])) - defined):
        problems.append(f"Test plan refers to {ref}, which is not an acceptance criterion")

    if not re.search(r"^\s*[-*]\s+\[[ xX]\]", secs["steps"], re.M):
        problems.append("steps has no `- [ ]` checkboxes")

    if not EMPTY.match(secs["open questions"]):
        problems.append("open questions are not empty: the person has to answer them first")

    st = status(text)
    if auto:
        if st != "REVIEWED":
            problems.append("status is not `Status: REVIEWED`: the plan has not passed /kit:vet")
        review = secs.get("review", "")
        if not re.search(r"^\s*Verdict:\s*PASS\b", review, re.M):
            problems.append("no `Verdict: PASS` line under ## Review")
        if not re.search(r"^\s*Auto-build:\s*yes\b", review, re.M | re.I):
            problems.append("no `Auto-build: yes` line under ## Review")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog="kit-plancheck", description=__doc__.splitlines()[0])
    ap.add_argument("plan", help="path to the plan, e.g. plans/add-login.md")
    ap.add_argument("--auto", action="store_true",
                    help="also require the reviewed status and a passing ## Review (what /kit:construct needs to build without approval)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        with open(args.plan, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        print(f"kit-plancheck: cannot read {args.plan}: {e.strerror}", file=sys.stderr)
        return 2
    problems = check(text, auto=args.auto)
    if args.json:
        print(json.dumps({"plan": args.plan, "status": status(text), "ok": not problems, "problems": problems}))
    elif problems:
        print(f"FAIL {args.plan}")
        for p in problems:
            print(f"  - {p}")
    else:
        print(f"OK {args.plan}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
