# AI Work Queue

| ID | Work item | Priority | Risk | Status | Depends on |
|---|---|---:|---|---|---|
| TF-002 | Portable experiment manifests and result serialization | P0 | R1 | ready | TF-001 baseline |
| INFRA-002 | Local autonomous agent runtime, profiles, and portable skills | P0 | R2 | in_progress | Existing AI operating model |
| TF-003 | Coupled process protocol and deterministic scheduler | P1 | R2 | planned | TF-002 |
| TF-004 | Spatial world metadata and procedural terrain | P1 | R1 | planned | TF-002 |

The runtime owns execution evidence; the queue remains the human-readable backlog. Update both queue and JSON work-item status when a task is accepted. Parallel work requires disjoint file/API ownership. Never mark accepted without actual verification and independent review.
