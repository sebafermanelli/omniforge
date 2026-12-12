"""The entry skill must name every other skill, and nothing that does not exist."""
import pathlib, re, unittest

SKILLS = pathlib.Path(__file__).resolve().parent.parent / "skills"


class EntryMapTest(unittest.TestCase):
    def test_map_matches_the_skills_folder(self):
        text = (SKILLS / "omniforge" / "SKILL.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`([a-z]+(?:-[a-z]+)+)`", text))
        existing = {p.parent.name for p in SKILLS.glob("*/SKILL.md")} - {"omniforge"}
        self.assertEqual(existing - named, set(), "skills missing from the map")
        self.assertEqual(named - existing, set(), "the map names skills that do not exist")


if __name__ == "__main__":
    unittest.main()
