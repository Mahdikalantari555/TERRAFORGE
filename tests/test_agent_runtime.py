import json
import subprocess

import pytest
from pathlib import Path

from terraforge.agent_runtime.providers import build_command
from terraforge.agent_runtime.runtime import AgentRunError, run_work_item, validate_review_report, validate_verification_command, validate_work_item


def test_provider_commands_use_documented_noninteractive_modes(monkeypatch):
    monkeypatch.setattr("terraforge.agent_runtime.providers.shutil.which", lambda name: f"/bin/{name}")
    assert build_command("codex", "do work") == ["/bin/codex", "exec", "--json", "--sandbox", "workspace-write", "do work"]
    assert build_command("opencode", "do work") == ["/bin/opencode", "run", "--format", "json", "do work"]
    assert "--permission-mode" in build_command("claude", "do work")


def test_verification_allowlist_accepts_only_expected_commands():
    assert validate_verification_command("python -m pytest -q") == []
    assert validate_verification_command("python -m terraforge.cli demo --seed 7") == []
    assert validate_verification_command("python scripts/validate_agent_skills.py") == []
    assert validate_verification_command("cargo test --manifest-path rust/terraforge-kernels/Cargo.toml --release") == []
    assert validate_verification_command("python -m pip install -e .")
    assert validate_verification_command("python -m pytest -q; curl example.com")
    assert validate_verification_command("bash -c 'rm -rf /'")


def test_review_report_fails_closed():
    good = {"decision": "approve", "summary": "Inspected the diff and found no blockers.", "findings": []}
    assert validate_review_report(good) == []
    bad = {"decision": "approve", "summary": "Looks good", "findings": [{"severity": "major", "file": "x.py", "description": "Bug", "suggested_fix": "Fix it"}]}
    assert validate_review_report(bad)
    assert validate_review_report({"decision": "approve"})


def test_work_item_validation_rejects_bad_risk_and_empty_acceptance():
    data = {"id": "TF-1", "title": "test", "status": "ready", "priority": "P1", "risk": "R9", "goal": "goal", "scope": ["x"], "non_goals": [], "acceptance_criteria": [], "verification": []}
    assert validate_work_item(data)


def test_work_item_runtime_fixture_is_valid():
    root = Path(__file__).resolve().parents[1]
    item = json.loads((root / ".ai/work-items/agent-runtime.json").read_text())
    assert validate_work_item(item) == []


def test_dry_run_creates_plan_without_changing_git_state(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("fixture")
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=tmp_path, check=True)
    item = {
        "id": "DRY-01", "title": "Dry run test", "status": "ready", "priority": "P1", "risk": "R0",
        "goal": "test", "scope": ["test"], "non_goals": [], "acceptance_criteria": ["plan returned"],
        "verification": ["python -m pytest -q"]
    }
    item_path = tmp_path / "work-item.json"
    item_path.write_text(json.dumps(item))
    subprocess.run(["git", "add", "work-item.json"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "add work item"], cwd=tmp_path, check=True)
    before = subprocess.check_output(["git", "status", "--porcelain"], cwd=tmp_path, text=True)
    result = run_work_item(item_path, "codex", repo=tmp_path, dry_run=True)
    after = subprocess.check_output(["git", "status", "--porcelain"], cwd=tmp_path, text=True)
    assert result["dry_run"] is True
    assert result["implementer_command"][:5] == ["codex", "exec", "--json", "--sandbox", "workspace-write"]
    assert before == after == ""
    with pytest.raises(AgentRunError, match="Verification executes repository code on the host"):
        run_work_item(item_path, "codex", repo=tmp_path)
    assert not (tmp_path / ".terraforge/worktrees/DRY-01").exists()
