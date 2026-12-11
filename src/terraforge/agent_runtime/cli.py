"""Command-line entry point for TERRAFORGE's local agent runtime."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .providers import PROVIDERS, available_providers
from .runtime import AgentRunError, run_work_item


def _root() -> Path:
    for candidate in (Path.cwd(), *Path.cwd().parents):
        if (candidate / ".ai/AGENT_REGISTRY.json").is_file() and (candidate / ".agents/skills").is_dir():
            return candidate
    return Path(__file__).resolve().parents[3]


def _list() -> int:
    root = _root()
    registry = json.loads((root / ".ai/AGENT_REGISTRY.json").read_text(encoding="utf-8"))
    print("Agents:")
    for agent in registry["agents"]:
        print(f"  {agent['name']:<22} {agent['purpose']}")
    print("\nSkills:")
    for path in sorted((root / ".agents/skills").glob("*/SKILL.md")):
        print(f"  {path.parent.name}")
    return 0


def _doctor() -> int:
    print("Provider availability:")
    available = available_providers()
    for name, path in available.items():
        print(f"  {name:<12} {path or 'not installed'}")
    print("\nNo credentials are read or displayed by this command.")
    return 0 if any(available.values()) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="terraforge-agents", description="Local provider-neutral TERRAFORGE agent runtime")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="List registered agent profiles and skills")
    sub.add_parser("doctor", help="Check provider CLI availability without reading credentials")
    run = sub.add_parser("run", help="Run one work item in an isolated Git worktree")
    run.add_argument("work_item")
    run.add_argument("--provider", choices=sorted(PROVIDERS), required=True)
    run.add_argument("--review-provider", choices=sorted(PROVIDERS))
    run.add_argument("--repo", default=".")
    run.add_argument("--max-repair-cycles", type=int, default=3)
    run.add_argument("--timeout", type=int, default=1800)
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--allow-host-verification", action="store_true", help="Explicitly allow verification commands to execute repository code on the host")
    args = parser.parse_args(argv)
    if args.command == "list":
        return _list()
    if args.command == "doctor":
        return _doctor()
    try:
        result = run_work_item(args.work_item, args.provider, args.review_provider, args.repo, args.dry_run, args.max_repair_cycles, args.timeout, args.allow_host_verification)
    except (AgentRunError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
