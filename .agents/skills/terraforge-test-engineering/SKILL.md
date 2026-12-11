---
name: terraforge-test-engineering
description: Design and run deterministic unit, integration, property, numerical, and regression tests for TERRAFORGE Python and Rust code.
---

# Test Engineering

- Test public behavior and invariants, not private implementation details.
- Cover nominal, edge, invalid, empty, extreme, and shape/dtype cases.
- For stochastic code, pin seeds and test repeatability without assuming unrelated random streams are identical.
- For spatial processes, test boundary conditions, finite outputs, stability, and conservation/balance where the model claims it.
- For sensors, test masks, band order, noise behavior, units, and truth/observation separation.
- For Python/Rust kernels, test parity and error semantics.
- Prefer small deterministic fixtures; no network, paid API, GPU, or real satellite data in unit tests.
- A test is useful only if it fails when the behavior is wrong. Avoid tautological assertions.
- Record exact commands and exit codes. A skipped test is not a pass.
