#!/usr/bin/env python3
"""Validate a TERRAFORGE AI work-item JSON file using only the standard library."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED_STRINGS = ("id", "title", "status", "priority", "risk", "owner_role", "goal")
ALLOWED_STATUS = {"planned", "ready", "in_progress", "blocked", "review", "accepted", "deferred"}
ALLOWED_PRIORITY = {"P0", "P1", "P2", "P3"}
ALLOWED_RISK = {"R0", "R1", "R2", "R3"}
REQUIRED_LISTS = ("dependencies", "scope", "non_goals", "acceptance_criteria", "verification", "deliverables", "escalation", "evidence")


def validate(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["work item must be a JSON object"]
    for key in REQUIRED_STRINGS:
        if not isinstance(data.get(key), str) or not data[key].strip():
            errors.append(f"{key}: required non-empty string")
    if data.get("status") not in ALLOWED_STATUS:
        errors.append(f"status: expected one of {sorted(ALLOWED_STATUS)}")
    if data.get("priority") not in ALLOWED_PRIORITY:
        errors.append(f"priority: expected one of {sorted(ALLOWED_PRIORITY)}")
    if data.get("risk") not in ALLOWED_RISK:
        errors.append(f"risk: expected one of {sorted(ALLOWED_RISK)}")
    for key in REQUIRED_LISTS:
        value = data.get(key)
        if not isinstance(value, list):
            errors.append(f"{key}: required array")
        elif any(not isinstance(item, str) or not item.strip() for item in value):
            errors.append(f"{key}: every item must be a non-empty string")
    if isinstance(data.get("acceptance_criteria"), list) and not data["acceptance_criteria"]:
        errors.append("acceptance_criteria: must contain at least one criterion")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python scripts/validate_ai_work_item.py PATH.json", file=sys.stderr)
        return 2
    path = Path(argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read valid JSON from {path}: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {data['id']} — {data['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
