---
name: terraforge-scientific-validation
description: Evaluate TERRAFORGE process, sensor, and synthetic-data models for dimensional consistency, numerical verification, physical plausibility, calibration, validation, and defensible maturity claims.
---

# Scientific Validation

For every model, record:
- Model maturity: reference/educational, calibrated, validated, or operational.
- Equations, parameter meanings/ranges, units, dimensions, and numerical method.
- Initial and boundary conditions, spatial/temporal scale, forcing, and stochastic assumptions.
- Validity domain, known failure modes, and uncertainty.
- Verification evidence (code/numerical properties) separately from validation evidence (comparison with independent observations or accepted references).

Check dimensional consistency, limiting behavior, stability, conservation/balance where appropriate, and reproducibility. Synthetic truth validates the generator's bookkeeping, not real-world fidelity. Never upgrade maturity based on visual plausibility or an agent's assertion.
