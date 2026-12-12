"""Tests for scripts/validate_skills.py. Standard library only: python3 -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import validate_skills as v  # noqa: E402

GOOD = """---
name: {name}
description: Use when a request is ambiguous and the answer changes what gets built.
metadata:
  tier: measured
---

# Title

## When not to use

- Never.

See [the guide](references/guide.md).
"""


def make_skill(root: Path, name="sample-skill", text=None, evals=True, reference=True) -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text((text or GOOD).replace("{name}", name), encoding="utf-8")
    if reference:
        (d / "references").mkdir()
        (d / "references" / "guide.md").write_text("guide\n", encoding="utf-8")
    if evals:
        (d / "evals").mkdir()
        (d / "evals" / "scenarios.md").write_text("# Scenarios\n", encoding="utf-8")
    return d


class ValidateSkillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self, **kw):
        return v.validate_skill(make_skill(self.root, **kw))

    def assertHasError(self, errors, fragment):
        self.assertTrue(any(fragment in e for e in errors), f"{fragment!r} not in {errors}")

    def test_valid_skill_has_no_errors(self):
        self.assertEqual(self.errors(), [])

    def test_missing_skill_md(self):
        d = self.root / "empty"
        d.mkdir()
        self.assertHasError(v.validate_skill(d), "SKILL.md is missing")

    def test_missing_frontmatter(self):
        self.assertHasError(self.errors(text="# No frontmatter\n"), "frontmatter")

    def test_name_must_match_directory(self):
        text = GOOD.replace("{name}", "other-name")
        self.assertHasError(self.errors(text=text), "must match the directory")

    def test_name_rejects_bad_characters(self):
        for bad in ("Bad-Name", "-lead", "trail-", "two--hyphens", "a" * 65):
            with self.subTest(bad=bad):
                d = make_skill(self.root / bad.replace("-", "_")[:20], name=bad)
                self.assertHasError(v.validate_skill(d), "name")

    def test_description_required(self):
        text = GOOD.replace("description: Use when a request is ambiguous and the answer changes what gets built.\n", "")
        self.assertHasError(self.errors(text=text), "description is required")

    def test_description_max_1024(self):
        text = GOOD.replace("ambiguous", "a" * 1100)
        self.assertHasError(self.errors(text=text), "1024")

    def test_description_must_start_with_use_when(self):
        text = GOOD.replace("Use when a request", "Helps when a request")
        self.assertHasError(self.errors(text=text), "Use when")

    def test_plain_description_must_be_valid_yaml(self):
        # a strict YAML parser (the one `npx skills add` uses) rejects these and skips the skill
        for name, bad in (("with-colon", "is ambiguous: the answer changes"), ("with-hash", "is ambiguous #and the answer changes")):
            with self.subTest(bad=bad):
                self.assertHasError(self.errors(name=name, text=GOOD.replace("is ambiguous and the answer changes", bad)), "YAML")
        quoted = GOOD.replace("description: Use when a request is ambiguous and the answer changes what gets built.",
                              'description: "Use when a request is ambiguous: the answer changes what gets built."')
        self.assertEqual(self.errors(name="quoted", text=quoted), [])

    def test_folded_description_is_read(self):
        text = GOOD.replace(
            "description: Use when a request is ambiguous and the answer changes what gets built.",
            "description: >\n  Use when a request is ambiguous\n  and the answer changes what gets built.")
        self.assertEqual(self.errors(text=text), [])

    def test_unknown_frontmatter_field(self):
        text = GOOD.replace("name: {name}", "name: {name}\ncolor: blue")
        self.assertHasError(self.errors(text=text), "unknown frontmatter field: color")

    def test_known_optional_fields_pass(self):
        text = GOOD.replace("name: {name}", "name: {name}\nlicense: MIT\nmetadata:\n  author: someone")
        self.assertEqual(self.errors(text=text), [])

    def test_compatibility_max_500(self):
        text = GOOD.replace("name: {name}", "name: {name}\ncompatibility: " + "c" * 501)
        self.assertHasError(self.errors(text=text), "compatibility")

    def test_body_under_500_lines(self):
        text = GOOD + "line\n" * 500
        self.assertHasError(self.errors(text=text), "500 lines")

    def test_when_not_to_use_section_required(self):
        text = GOOD.replace("## When not to use", "## Other")
        self.assertHasError(self.errors(text=text), "When not to use")

    def test_broken_relative_link(self):
        self.assertHasError(self.errors(reference=False), "references/guide.md")

    def test_external_and_anchor_links_are_ignored(self):
        text = GOOD + "\n[site](https://example.com) [top](#title) [mail](mailto:a@b.c)\n"
        self.assertEqual(self.errors(text=text), [])

    def test_link_must_stay_inside_the_skill(self):
        text = GOOD + "\n[up](../other/SKILL.md)\n"
        self.assertHasError(self.errors(text=text), "outside the skill")

    def test_links_in_code_blocks_are_ignored(self):
        text = GOOD + "\n```md\n[x](missing.md)\n```\n"
        self.assertEqual(self.errors(text=text), [])

    def test_evals_scenarios_required(self):
        self.assertHasError(self.errors(evals=False), "evals/scenarios.md")


class MainTest(unittest.TestCase):
    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root, name="good-one")
            self.assertEqual(v.main([str(root)]), 0)
            make_skill(root, name="bad-one", evals=False)
            self.assertEqual(v.main([str(root)]), 1)

    def test_main_empty_directory_is_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(v.main([tmp]), 0)

    def test_main_missing_directory_is_usage_error(self):
        self.assertEqual(v.main(["/nonexistent/omniforge-skills"]), 2)


class TierAndBudgetTest(unittest.TestCase):
    def check(self, text, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            d = make_skill(Path(tmp), text=text, **kw)
            return d, v.validate_skill(d)

    def test_tier_is_required(self):
        _, errors = self.check(GOOD.replace("metadata:\n  tier: measured\n", ""))
        self.assertTrue(any("tier" in e for e in errors), errors)

    def test_unknown_tier_is_rejected(self):
        _, errors = self.check(GOOD.replace("tier: measured", "tier: guessed"))
        self.assertTrue(any("tier" in e for e in errors), errors)

    def test_reference_tier_needs_sources(self):
        _, errors = self.check(GOOD.replace("tier: measured", "tier: reference"))
        self.assertTrue(any("references/sources.md" in e for e in errors), errors)

    def test_reference_tier_with_sources_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = make_skill(Path(tmp), text=GOOD.replace("tier: measured", "tier: reference"))
            (d / "references" / "sources.md").write_text("# Sources\n", encoding="utf-8")
            self.assertEqual(v.validate_skill(d), [])

    def test_description_budget(self):
        long = "Use when " + "x" * 500
        _, errors = self.check(GOOD.replace("Use when a request is ambiguous and the answer changes what gets built.", long))
        self.assertTrue(any("500" in e for e in errors), errors)

    def test_body_budget(self):
        _, errors = self.check(GOOD + "\nline" * 130)
        self.assertTrue(any("120 lines" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
