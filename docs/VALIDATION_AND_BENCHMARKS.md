# TERRAFORGE — Verification, Validation, and Benchmark Protocol

## 1. Why validation is layered

Passing unit tests establishes neither physical validity nor real-world usefulness. TERRAFORGE uses separate evidence layers and reports them separately.

## 2. Software verification

Required tests include:
- valid and invalid input contracts;
- deterministic seed behavior;
- serialization round trips;
- shape, dtype, finite-value, and bounds checks;
- boundary-condition behavior;
- scheduler dependency validation;
- failure handling and actionable errors;
- optional dependency isolation;
- Python/Rust parity where kernels overlap.

Property-based and fuzz testing should be added for parsers, dimensions, numerical kernels, and manifests as the API matures.

## 3. Numerical verification

For numerical processes, use analytical solutions, manufactured solutions, conservation diagnostics, convergence tests, refinement studies, and stability envelopes where applicable. Record tolerances and the rationale for them.

## 4. Physical and empirical validation

Physical validation compares a model against independent reference data or accepted benchmark solutions within a defined domain. Document calibration data, held-out data, parameter estimation, uncertainty, and limitations. Avoid tuning and evaluating on the same reference sample without disclosure.

## 5. Observation validation

Assess band ordering, units, response functions, noise, spatial response, acquisition geometry, masks, and temporal sampling. Compare distributions and cross-band relationships, not only image appearance. Sensor-specific claims require sensor-specific evidence.

## 6. Synthetic data fidelity

Recommended metric families:
- marginal distribution and quantile error;
- spatial autocorrelation and variograms;
- texture and patch-size distributions;
- spectral covariance and index distributions;
- temporal autocorrelation, trend, and phenology metrics;
- cross-variable dependency and physical residuals;
- event frequency and severity distributions;
- diversity, coverage, and rare-event recall.

No single metric is sufficient. Metrics should be selected before comparing generators.

## 7. Task-based evaluation

Train and test algorithms under controlled protocols:
- train on synthetic, test on held-out synthetic scenarios;
- train on synthetic, test on independent real data where available;
- compare real-only, synthetic-only, and mixed training;
- test spatial, temporal, sensor, and domain shifts;
- measure calibration, uncertainty, robustness, and failure cases.

Synthetic data utility is task-specific. Improved performance on a synthetic test set does not establish real-world transfer.

## 8. Benchmark protocol

Every public benchmark should publish:
- versioned scenario and data manifests;
- exact split definitions;
- baseline code and environment;
- metric definitions and aggregation;
- multiple seeds and uncertainty intervals;
- compute and memory requirements;
- known limitations and prohibited interpretations.

Benchmark updates must not silently change data, splits, or metrics under an existing benchmark version.

## 9. Performance benchmarking

Measure wall-clock time, throughput, peak memory, scaling with grid size, thread count, and numerical deviation from reference outputs. Report hardware, OS, compiler, Python/Rust versions, warm-up, repetitions, and command. Avoid headline speedups from incomparable environments.

## 10. Release evidence

A release report should state:
- tests passed and platforms covered;
- numerical checks performed;
- model maturity levels;
- benchmark results and hardware;
- known failures and limitations;
- reproducibility instructions.

A green CI run means the tested software checks passed; it does not certify scientific validity.
