---
name: terraforge-independent-review
description: Independently review a TERRAFORGE change for correctness, scientific integrity, security, API compatibility, and regression risk before integration.
---

# Independent Review

Read the diff and relevant source yourself; do not rely on the implementer's summary.

Review in this order:
1. Bugs, wrong outputs, numerical instability, data leakage, and silent failures.
2. Public API compatibility, architecture boundaries, dependency and serialization risks.
3. Security: secrets, path traversal, command injection, unsafe deserialization, untrusted input, and supply-chain changes.
4. Test adequacy: would tests fail if the implementation were wrong? Were tests weakened?
5. Scientific claims: units, equations, assumptions, maturity, validity domain, calibration, and evidence.
6. Performance and memory regressions supported by measurements.

Return a JSON review report with `decision` (`approve` or `revise`), `findings` (severity, file, line, description, suggested_fix), and `summary`. Use `revise` for any blocking or major finding. Do not approve a change whose required tests were not run.
