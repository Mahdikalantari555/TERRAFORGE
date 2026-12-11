---
name: terraforge-implementation
description: Implement one scoped TERRAFORGE work item as a complete, maintainable vertical slice with tests, examples, documentation, and reproducible evidence.
---

# Implementation Workflow

1. Read `AGENTS.md`, the work item, relevant docs, and affected code before editing.
2. Confirm acceptance criteria and identify assumptions; do not silently change scope.
3. Implement the smallest complete user-visible capability. Prefer typed, readable Python and minimal runtime dependencies.
4. Keep Python as the public API. Add Rust only after profiling demonstrates a bottleneck and parity can be tested.
5. Preserve deterministic seeds, explicit units/shapes/dtypes, and separation of latent truth, state, observations, labels, and metadata.
6. Add tests for normal, boundary, invalid, and deterministic behavior. Add a runnable example and update docs.
7. Run the exact verification commands. Never weaken or skip tests to obtain a pass.
8. Leave review to a separate agent/session. Report files, commands, results, limitations, and follow-ups.
