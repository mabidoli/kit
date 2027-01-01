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


if __name__ == "__main__":
    unittest.main()
