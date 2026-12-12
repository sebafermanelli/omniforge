#!/usr/bin/env python3
"""Validate every skill under a skills directory. Standard library only.

Two layers of rules:
- Agent Skills specification (https://agentskills.io/specification): frontmatter fields and limits,
  `name` matches the directory, SKILL.md under 500 lines, relative links that resolve.
- omniforge house rules: the description starts with "Use when", the skill has a
  "When not to use" section, and it ships evals/scenarios.md (no skill without a tested scenario).

Usage: python3 scripts/validate_skills.py [skills_dir]   (default: ./skills)
Exit codes: 0 = all valid, 1 = at least one error, 2 = usage error.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_DESCRIPTION = 500
HOUSE_LINES = 120
TIERS = {"measured", "reference"}
ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"^(```|~~~).*?^\1\s*$", re.M | re.S)
MAX_LINES = 500


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Return (fields, body). Reads the small YAML subset skills use: `key: value` at column zero,
    with indented continuation lines (folded/literal scalars, nested maps) joined into the value."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, text
    fields: dict[str, str] = {}
    key = None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).strip()
            fields[key] = "" if value in (">", "|", ">-", "|-") else value.strip("\"'")
        elif key and line.startswith((" ", "\t")) and line.strip():
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields, "\n".join(lines[end + 1:])


def validate_skill(skill_dir: Path) -> list[str]:
    """Return the list of problems found in one skill directory (empty when valid)."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return ["SKILL.md is missing"]
    text = skill_md.read_text(encoding="utf-8")
    errors: list[str] = []
    fields, body = parse_frontmatter(text)
    if fields is None:
        return ["SKILL.md must start with YAML frontmatter between --- lines"]

    for field in sorted(set(fields) - ALLOWED_FIELDS):
        errors.append(f"unknown frontmatter field: {field}")

    name = fields.get("name", "")
    if not name:
        errors.append("name is required")
    else:
        if len(name) > 64 or not NAME_RE.match(name):
            errors.append("name must be 1-64 chars of a-z, 0-9 and single hyphens, "
                          "not starting or ending with a hyphen")
        if name != skill_dir.name:
            errors.append(f"name '{name}' must match the directory '{skill_dir.name}'")

    description = fields.get("description", "")
    raw = re.search(r"^description:[ \t]*(.*)$", text.split("\n---", 1)[0], re.M)
    if raw and raw.group(1)[:1] not in ("\"", "'", ">", "|") and re.search(r": | #|:$", raw.group(1)):
        errors.append('description is not valid YAML as written: it contains ": " or " #". Reword it or '
                      "quote it; a strict parser (`npx skills add`) skips the skill")
    if not description:
        errors.append("description is required")
    else:
        if len(description) > 1024:
            errors.append(f"description is {len(description)} chars; the limit is 1024")
        if not description.startswith("Use when"):
            errors.append('description must start with "Use when" (say when to activate, '
                          "not what the skill does)")

        if len(description) > MAX_DESCRIPTION:
            errors.append(f"description is {len(description)} chars; the house budget is {MAX_DESCRIPTION} "
                          "(every installed description is always in the agent's context)")

    tier = re.search(r"\btier:\s*([\w-]+)", fields.get("metadata", ""))
    if not tier or tier.group(1) not in TIERS:
        errors.append("metadata must declare tier: measured (a model failed without the skill) "
                      "or tier: reference (verified against a source, no failure measured)")
    elif tier.group(1) == "reference" and not (skill_dir / "references" / "sources.md").is_file():
        errors.append("a reference skill needs references/sources.md with the source of each practice")

    if len(fields.get("compatibility", "")) > 500:
        errors.append("compatibility must be at most 500 chars")

    if len(text.rstrip("\n").split("\n")) > HOUSE_LINES:
        errors.append(f"SKILL.md is over the house budget of {HOUSE_LINES} lines; move detail to references/")
    if len(text.split("\n")) > MAX_LINES:
        errors.append(f"SKILL.md must stay under {MAX_LINES} lines; move detail to references/")

    if not re.search(r"^##+\s+When not to use\b", body, re.M | re.I):
        errors.append('missing a "When not to use" section')

    root = skill_dir.resolve()
    for target in LINK_RE.findall(FENCE_RE.sub("", body)):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
            continue
        path = (skill_dir / target.split("#")[0]).resolve()
        if root != path and root not in path.parents:
            errors.append(f"link points outside the skill: {target}")
        elif not path.exists():
            errors.append(f"broken link: {target}")

    if not (skill_dir / "evals" / "scenarios.md").is_file():
        errors.append("evals/scenarios.md is missing (every skill ships its tested scenarios)")
    return errors


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print(__doc__)
        return 2
    skills_dir = Path(args[0] if args else "skills")
    if not skills_dir.is_dir():
        print(f"error: {skills_dir} is not a directory", file=sys.stderr)
        return 2
    failed = 0
    skills = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    for skill in skills:
        errors = validate_skill(skill)
        if errors:
            failed += 1
            print(f"FAIL {skill.name}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"ok   {skill.name}")
    print(f"{len(skills) - failed}/{len(skills)} skills valid")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
