# AI Engineering Kit

This directory contains provider-neutral operating instructions for autonomous AI work in TERRAFORGE.

## Start here
1. Read [repository instructions](../AGENTS.md).
2. Read [the operating model](../docs/AI_ENGINEERING_OPERATING_MODEL.md).
3. Select a work item from [the queue](WORK_QUEUE.md).
4. Read the matching role prompt under `roles/`.
5. Validate the work item:
   ```bash
   python scripts/validate_ai_work_item.py .ai/work-items/portable-experiments.json
   ```

## Roles
- `roles/orchestrator.md`
- `roles/implementer.md`
- `roles/qa.md`
- `roles/independent-reviewer.md`
- `roles/scientific-reviewer.md`
- `roles/performance-reviewer.md`

## Work-item contract
Work items are JSON files under `work-items/`. Keep one owner, explicit non-goals, risk tier, dependencies, acceptance criteria, and verification commands. Update status and evidence as work progresses.

## Important
This is an agent operating kit, not a live agent runtime. It can be used with any coding agent that can read and modify this repository. Provider-specific orchestration can be added later without changing the work-item contract.
