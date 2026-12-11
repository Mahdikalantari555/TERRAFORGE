#!/usr/bin/env python3
"""Validate portable Agent Skills metadata using only the Python standard library."""
from __future__ import annotations
import re
import sys
from pathlib import Path

NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    skills_root = root / ".agents" / "skills"
    if not skills_root.is_dir():
        return ["missing .agents/skills directory"]
    seen: set[str] = set()
    for skill_file in sorted(skills_root.glob("*/SKILL.md")):
        text = skill_file.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append(f"{skill_file}: missing YAML frontmatter")
            continue
        parts = text.split("---", 2)
        if len(parts) != 3:
            errors.append(f"{skill_file}: malformed frontmatter")
            continue
        fields = {}
        for line in parts[1].splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip().strip('"').strip("'")
        name, description = fields.get("name", ""), fields.get("description", "")
        if not NAME.fullmatch(name) or len(name) > 64:
            errors.append(f"{skill_file}: invalid skill name {name!r}")
        if name in seen:
            errors.append(f"{skill_file}: duplicate skill name {name!r}")
        seen.add(name)
        if not description or len(description) > 1024:
            errors.append(f"{skill_file}: description must contain 1-1024 characters")
        if skill_file.parent.name != name:
            errors.append(f"{skill_file}: directory name must match frontmatter name")
        if len(text.splitlines()) > 500:
            errors.append(f"{skill_file}: keep the entrypoint under 500 lines; move details to references")
    if not seen:
        errors.append("no skills found")
    return errors


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parents[1]
    errors = validate(root)
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors), file=sys.stderr)
        return 1
    print(f"OK: validated {len(list((root / '.agents/skills').glob('*/SKILL.md')))} Agent Skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
