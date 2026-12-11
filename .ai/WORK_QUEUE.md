# AI Work Queue

This queue is the shared operational view. Detailed scope and acceptance criteria live in JSON work items.

| ID | Work item | Priority | Risk | Status | Depends on |
|---|---|---:|---|---|---|
| TF-002 | Portable experiment manifests and result serialization | P0 | R1 | ready | TF-001 baseline |
| TF-003 | Coupled process protocol and deterministic scheduler | P1 | R2 | planned | TF-002 |
| TF-004 | Spatial world metadata and procedural terrain | P1 | R1 | planned | TF-002 |

## Queue rules
- One work item has one accountable implementer at a time.
- Parallel work requires disjoint file ownership and stable interface contracts.
- Update this table when status changes; keep JSON work item status in sync.
- Do not mark an item accepted until verification and independent review evidence are recorded.

## Suggested loop
Orchestrator selects highest-priority unblocked item → implementer executes → QA verifies → independent reviewer inspects → orchestrator records acceptance or sends concrete findings back.
