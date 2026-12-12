#!/usr/bin/env python3
"""Check a CSS design-token file against the minimum every interface needs. Standard library only.

Usage: python3 check_tokens.py <tokens.css>
Exit codes: 0 = valid, 1 = problems found, 2 = cannot read the file.

It checks: the required tokens exist; text and control colours have enough contrast (WCAG 2 AA);
the spacing scale grows; body text is at least 16px; durations are short; reduced motion is honoured.
It does not judge taste.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = [
    "--color-bg", "--color-surface", "--color-text", "--color-text-muted", "--color-accent",
    "--color-on-accent", "--color-border", "--color-danger", "--color-focus",
    "--space-1", "--space-2", "--space-3", "--space-4", "--space-5", "--space-6",
    "--font-body", "--font-heading", "--text-sm", "--text-base", "--text-lg", "--text-xl", "--leading",
    "--radius-sm", "--radius-md", "--duration-fast", "--duration-base", "--ease-out",
]
# (foreground, background, minimum ratio, why)
PAIRS = [
    ("--color-text", "--color-bg", 4.5, "body text"),
    ("--color-text", "--color-surface", 4.5, "text on cards"),
    ("--color-text-muted", "--color-bg", 4.5, "secondary text"),
    ("--color-text-muted", "--color-surface", 4.5, "secondary text on cards"),
    ("--color-on-accent", "--color-accent", 4.5, "button label"),
    ("--color-accent", "--color-bg", 4.5, "links"),
    ("--color-danger", "--color-bg", 4.5, "error text"),
    ("--color-focus", "--color-bg", 3.0, "focus ring"),
    ("--color-border", "--color-bg", 3.0, "input borders"),
]
MAX_DURATION_MS = 500


def _rgb(value: str) -> tuple[float, float, float] | None:
    value = value.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        value = "#" + "".join(ch * 2 for ch in value[1:])
    if re.fullmatch(r"#[0-9a-f]{6}", value):
        return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    m = re.fullmatch(r"rgb\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)\s*\)", value)
    return tuple(float(g) for g in m.groups()) if m else None


def _luminance(rgb: tuple[float, float, float]) -> float:
    parts = [v / 255 for v in rgb]
    parts = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a: str, b: str) -> float:
    """WCAG 2 contrast ratio between two opaque colours (#rgb, #rrggbb or rgb())."""
    hi, lo = sorted((_luminance(_rgb(a)), _luminance(_rgb(b))), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _length_px(value: str) -> float | None:
    m = re.fullmatch(r"([\d.]+)(rem|em|px)", value.strip())
    return None if not m else float(m.group(1)) * (16 if m.group(2) in ("rem", "em") else 1)


def _duration_ms(value: str) -> float | None:
    m = re.fullmatch(r"([\d.]+)(ms|s)", value.strip())
    return None if not m else float(m.group(1)) * (1000 if m.group(2) == "s" else 1)


def check(css: str) -> list[str]:
    """Return the problems found in a token file (empty when it meets the minimum)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    base = re.split(r"@media", css)[0]          # the default theme; overrides are not scored
    tokens = {name: value.strip() for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", base)}
    problems = [f"missing token: {name}" for name in REQUIRED if name not in tokens]

    for fg, bg, minimum, why in PAIRS:
        if fg not in tokens or bg not in tokens:
            continue
        if _rgb(tokens[fg]) is None or _rgb(tokens[bg]) is None:
            bad = fg if _rgb(tokens[fg]) is None else bg
            problems.append(f"cannot read {bad}: {tokens[bad]} (use #rrggbb or rgb())")
            continue
        ratio = contrast(tokens[fg], tokens[bg])
        if ratio < minimum:
            problems.append(f"{fg} on {bg} is {ratio:.2f}:1, needs {minimum}:1 ({why})")

    steps = [_length_px(tokens[f"--space-{i}"]) for i in range(1, 7) if f"--space-{i}" in tokens]
    if None in steps:
        problems.append("spacing scale: use rem or px lengths")
    elif any(b <= a for a, b in zip(steps, steps[1:])):
        problems.append("spacing scale must grow from --space-1 to --space-6")

    if "--text-base" in tokens:
        size = _length_px(tokens["--text-base"])
        if size is None or size < 16:
            problems.append(f"--text-base is {tokens['--text-base']}, needs at least 1rem (16px)")

    for name in ("--duration-fast", "--duration-base"):
        if name in tokens:
            ms = _duration_ms(tokens[name])
            if ms is None or ms > MAX_DURATION_MS:
                problems.append(f"{name} is {tokens[name]}, needs a time of {MAX_DURATION_MS}ms or less")

    if "prefers-reduced-motion" not in css:
        problems.append("no prefers-reduced-motion block: shorten the durations there")
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not Path(args[0]).is_file():
        print(__doc__, file=sys.stderr)
        return 2
    problems = check(Path(args[0]).read_text(encoding="utf-8"))
    for problem in problems:
        print(f"- {problem}")
    print(f"{args[0]}: {'valid' if not problems else f'{len(problems)} problem(s)'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
