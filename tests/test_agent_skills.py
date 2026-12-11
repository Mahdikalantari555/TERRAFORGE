import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_agent_skills", ROOT / "scripts/validate_agent_skills.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_all_portable_skills_have_valid_metadata():
    assert MODULE.validate(ROOT) == []
