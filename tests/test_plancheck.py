import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "kit" / "lib"))
import plancheck  # noqa: E402

GOOD = """Status: DRAFT — not approved
# Plan: login redirect

## Request
> "send logged-out visitors on /account to /login"

## Goal
Visitors who are not signed in cannot see account pages.

## Acceptance criteria
- AC1 — a logged-out visitor who opens /account lands on /login
- AC2 — a signed-in visitor who opens /account sees the page

## Steps
- [ ] 1. Add the guard (`src/guard.py`)

## Test plan
| ID | layer | file | test name | behavior | covers |
|---|---|---|---|---|---|
| T1 | unit | tests/test_guard.py | redirects_anonymous | 302 to /login | AC1, step 1 |
| T2 | unit | tests/test_guard.py | lets_user_through | 200 | AC2, step 1 |

## Proof
`python -m unittest tests/test_guard.py`

## Out of scope
Password reset.

## Open questions
None
"""

REVIEW = """
## Review
Verdict: PASS
Auto-build: yes
Reviewed: today; 6 claims, 6 true, 0 false, 0 unverifiable
"""


class PlanCheckTest(unittest.TestCase):
    def test_complete_plan_passes(self):
        self.assertEqual(plancheck.check(GOOD), [])

    def test_missing_section_is_reported(self):
        problems = plancheck.check(GOOD.replace("## Acceptance criteria", "## Notes"))
        self.assertEqual(problems, ["missing section: ## Acceptance criteria"])

    def test_uncovered_criterion_is_reported(self):
        problems = plancheck.check(GOOD.replace("| AC2, step 1 |", "| step 1 |"))
        self.assertEqual(len(problems), 1)
        self.assertIn("AC2 is not covered", problems[0])

    def test_manual_check_in_proof_covers_a_criterion(self):
        plan = GOOD.replace("| AC2, step 1 |", "| step 1 |").replace(
            "## Out of scope", "Manual: open /account signed in and see the page (AC2).\n\n## Out of scope")
        self.assertEqual(plancheck.check(plan), [])

    def test_test_plan_may_not_cite_an_unknown_criterion(self):
        problems = plancheck.check(GOOD.replace("| AC1, step 1 |", "| AC1, AC9, step 1 |"))
        self.assertEqual(len(problems), 1)
        self.assertIn("AC9", problems[0])

    def test_open_question_blocks(self):
        problems = plancheck.check(GOOD.replace("## Open questions\nNone", "## Open questions\n- Which roles count as signed in?"))
        self.assertEqual(len(problems), 1)
        self.assertIn("open questions", problems[0])

    def test_no_criteria_and_no_checkboxes_are_reported(self):
        plan = GOOD.replace("- AC1 — ", "- ").replace("- AC2 — ", "- ").replace("- [ ] 1.", "1.")
        text = " ".join(plancheck.check(plan))
        self.assertIn("no acceptance criteria", text)
        self.assertIn("checkboxes", text)

    def test_heading_inside_a_code_fence_is_not_a_section(self):
        plan = GOOD.replace("`python -m unittest tests/test_guard.py`",
                            "```\n## Open questions\nis this real?\n```")
        self.assertEqual(plancheck.check(plan), [])

    def test_auto_needs_reviewed_status_and_a_passing_review(self):
        self.assertEqual(len(plancheck.check(GOOD, auto=True)), 3)
        self.assertEqual(len(plancheck.check(GOOD + REVIEW, auto=True)), 1)  # still DRAFT
        reviewed = GOOD.replace("Status: DRAFT — not approved", "Status: REVIEWED — auto-build")
        self.assertEqual(plancheck.check(reviewed + REVIEW, auto=True), [])
        self.assertEqual(len(plancheck.check(reviewed + REVIEW.replace("Verdict: PASS", "Verdict: FAIL"), auto=True)), 1)
        self.assertEqual(len(plancheck.check(reviewed + REVIEW.replace("Auto-build: yes", "Auto-build: no — adds a dependency"), auto=True)), 1)

    def test_cli_exit_codes(self):
        script = ROOT / "plugins" / "kit" / "bin" / "kit-plancheck"
        with tempfile.TemporaryDirectory() as d:
            good, bad = Path(d) / "good.md", Path(d) / "bad.md"
            good.write_text(GOOD, encoding="utf-8")
            bad.write_text(GOOD.replace("None\n", "- who?\n"), encoding="utf-8")
            self.assertEqual(subprocess.run(["sh", str(script), str(good)], capture_output=True).returncode, 0)
            r = subprocess.run(["sh", str(script), str(bad)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("open questions", r.stdout)
            self.assertEqual(subprocess.run(["sh", str(script), str(good), "--auto"], capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(["sh", str(script), str(Path(d) / "nope.md")], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
