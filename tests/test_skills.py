import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "kit" / "skills"
MANUAL_ONLY = {"deepen"}  # waits for the person's approval, so an agent cannot run it


def frontmatter(path):
    text = path.read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, f"{path} has no frontmatter"
    return m.group(1), text[m.end():]


class SkillsTest(unittest.TestCase):
    def test_every_skill_has_name_and_description(self):
        for d in sorted(SKILLS.iterdir()):
            fm, _ = frontmatter(d / "SKILL.md")
            self.assertRegex(fm, rf"(?m)^name: {d.name}$")
            self.assertRegex(fm, r"(?m)^description: \S")

    def test_only_manual_skills_block_model_invocation(self):
        blocked = {d.name for d in SKILLS.iterdir()
                   if "disable-model-invocation: true" in frontmatter(d / "SKILL.md")[0]}
        self.assertEqual(blocked, MANUAL_ONLY)

    def test_agent_made_plans_stay_unapproved(self):
        _, blueprint = frontmatter(SKILLS / "blueprint" / "SKILL.md")
        _, construct = frontmatter(SKILLS / "construct" / "SKILL.md")
        self.assertIn("Status: DRAFT", blueprint)
        self.assertIn("Status: DRAFT", construct)

    def test_plans_carry_acceptance_criteria_or_a_question(self):
        _, blueprint = frontmatter(SKILLS / "blueprint" / "SKILL.md")
        for needle in ("**Acceptance criteria**", "`AC1`", "**Open questions**", "**Request**", "Ask the person"):
            self.assertIn(needle, blueprint)

    def test_only_vet_clears_a_draft_and_construct_rechecks_it(self):
        _, vet = frontmatter(SKILLS / "vet" / "SKILL.md")
        _, construct = frontmatter(SKILLS / "construct" / "SKILL.md")
        self.assertIn("Status: REVIEWED — auto-build", vet)
        self.assertIn("Status: REVIEWED — auto-build", construct)
        self.assertIn("kit-plancheck --auto", construct)
        self.assertIn("never review a plan in the context that wrote it", vet)
        self.assertIn("zero UNVERIFIABLE rows of any kind", vet)
        self.assertRegex(vet, r"REVIEWED — auto-build` \(an earlier review cleared it; this one does not\) → put `Status: DRAFT")
        self.assertNotIn("Status: REVIEWED", frontmatter(SKILLS / "blueprint" / "SKILL.md")[1])


if __name__ == "__main__":
    unittest.main()
