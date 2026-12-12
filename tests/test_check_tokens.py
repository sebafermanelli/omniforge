"""Tests for skills/design-tokens-first/scripts/check_tokens.py"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "design-tokens-first" / "scripts"))
import check_tokens as c  # noqa: E402

GOOD = """
:root {
  --color-bg: #ffffff; --color-surface: #f5f5f4; --color-text: #1c1917; --color-text-muted: #57534e;
  --color-accent: #1d4ed8; --color-on-accent: #ffffff; --color-border: #8a8580; --color-danger: #b91c1c;
  --color-focus: #1d4ed8;
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem; --space-4: 1rem; --space-5: 1.5rem; --space-6: 2rem;
  --font-body: system-ui, sans-serif; --font-heading: system-ui, sans-serif;
  --text-sm: 0.875rem; --text-base: 1rem; --text-lg: 1.25rem; --text-xl: 1.75rem; --leading: 1.5;
  --radius-sm: 4px; --radius-md: 8px;
  --duration-fast: 120ms; --duration-base: 200ms; --ease-out: cubic-bezier(0.2, 0, 0, 1);
}
@media (prefers-reduced-motion: reduce) { :root { --duration-fast: 0.01ms; --duration-base: 0.01ms; } }
"""


class ContrastTest(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(c.contrast("#000000", "#ffffff"), 21.0, places=1)

    def test_known_grey(self):
        self.assertAlmostEqual(c.contrast("#767676", "#ffffff"), 4.54, places=2)

    def test_short_hex(self):
        self.assertAlmostEqual(c.contrast("#fff", "#000"), 21.0, places=1)


class CheckTest(unittest.TestCase):
    def problems(self, css):
        return c.check(css)

    def has(self, problems, fragment):
        self.assertTrue(any(fragment in p for p in problems), f"{fragment!r} not in {problems}")

    def test_good_file_has_no_problems(self):
        self.assertEqual(self.problems(GOOD), [])

    def test_missing_token(self):
        self.has(self.problems(GOOD.replace("--radius-md: 8px;", "")), "missing token: --radius-md")

    def test_low_text_contrast(self):
        self.has(self.problems(GOOD.replace("--color-text-muted: #57534e", "--color-text-muted: #a8a29e")), "--color-text-muted on --color-bg")

    def test_low_on_accent_contrast(self):
        self.has(self.problems(GOOD.replace("--color-accent: #1d4ed8", "--color-accent: #93c5fd")), "--color-on-accent on --color-accent")

    def test_focus_needs_three_to_one(self):
        self.has(self.problems(GOOD.replace("--color-focus: #1d4ed8", "--color-focus: #e7e5e4")), "--color-focus")

    def test_spacing_must_grow(self):
        self.has(self.problems(GOOD.replace("--space-3: 0.75rem", "--space-3: 0.5rem")), "spacing scale")

    def test_base_text_at_least_16px(self):
        self.has(self.problems(GOOD.replace("--text-base: 1rem", "--text-base: 0.8rem")), "--text-base")

    def test_px_base_text(self):
        self.assertEqual(self.problems(GOOD.replace("--text-base: 1rem", "--text-base: 16px")), [])

    def test_duration_too_long(self):
        self.has(self.problems(GOOD.replace("--duration-base: 200ms", "--duration-base: 1.2s")), "--duration-base")

    def test_reduced_motion_required(self):
        self.has(self.problems(GOOD.split("@media")[0]), "prefers-reduced-motion")

    def test_unreadable_colour_is_reported(self):
        self.has(self.problems(GOOD.replace("--color-bg: #ffffff", "--color-bg: papayawhip")), "cannot read")


class PresetsTest(unittest.TestCase):
    def test_every_shipped_preset_is_valid(self):
        presets = sorted((ROOT / "skills" / "design-tokens-first" / "assets" / "presets").glob("*.css"))
        self.assertGreaterEqual(len(presets), 4)
        for preset in presets:
            with self.subTest(preset=preset.name):
                self.assertEqual(c.check(preset.read_text(encoding="utf-8")), [])


class MainTest(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.css"; good.write_text(GOOD, encoding="utf-8")
            bad = Path(tmp) / "bad.css"; bad.write_text(GOOD.replace("--color-text: #1c1917", "--color-text: #d6d3d1"), encoding="utf-8")
            self.assertEqual(c.main([str(good)]), 0)
            self.assertEqual(c.main([str(bad)]), 1)
            self.assertEqual(c.main([str(Path(tmp) / "nope.css")]), 2)


if __name__ == "__main__":
    unittest.main()
