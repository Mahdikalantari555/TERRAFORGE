import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_ai_work_item", ROOT / "scripts" / "validate_ai_work_item.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_checked_in_work_item_is_valid():
    data = json.loads((ROOT / ".ai/work-items/portable-experiments.json").read_text())
    assert MODULE.validate(data) == []


def test_missing_acceptance_criteria_is_rejected():
    data = {
        "id": "X", "title": "X", "status": "ready", "priority": "P1",
        "risk": "R0", "owner_role": "implementer", "goal": "Do work",
        "dependencies": [], "scope": ["change"], "non_goals": [],
        "acceptance_criteria": [], "verification": ["pytest"],
        "deliverables": ["code"], "escalation": [], "evidence": []
    }
    assert "acceptance_criteria: must contain at least one criterion" in MODULE.validate(data)


def test_invalid_status_is_rejected():
    data = {
        "id": "X", "title": "X", "status": "done-ish", "priority": "P1",
        "risk": "R0", "owner_role": "implementer", "goal": "Do work",
        "dependencies": [], "scope": ["change"], "non_goals": [],
        "acceptance_criteria": ["works"], "verification": ["pytest"],
        "deliverables": ["code"], "escalation": [], "evidence": []
    }
    assert any(error.startswith("status:") for error in MODULE.validate(data))
