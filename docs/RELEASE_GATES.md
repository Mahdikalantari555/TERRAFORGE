# TERRAFORGE — Release Gates and Quality Bar

## 1. General rule

A version number is not a scientific certification. Release gates apply to software quality and to each model's declared maturity separately.

## 2. Every release
- Clean installation in a fresh environment.
- Automated tests pass on the supported matrix.
- CLI smoke test and at least one complete tutorial.
- Documentation matches actual behavior.
- No accidental network or data download in core workflows.
- Dependencies and licenses reviewed.
- Changelog and migration notes updated.
- Known limitations published.

## 3. Core API release gate
- Input/output contracts and error behavior tested.
- Seed and random-stream semantics documented.
- Serialization schema versioned.
- Backward compatibility tested for supported manifests.
- Optional dependencies isolated.

## 4. Scientific model release gate
- Equations, units, assumptions, and valid ranges documented.
- Maturity level assigned.
- Numerical invariants and limiting cases tested.
- Independent validation described when empirical claims are made.
- Failure modes and uncertainty documented.

## 5. Sensor release gate
- Band definitions and units explicit.
- Acquisition and geometry metadata explicit.
- Noise/mask semantics documented.
- Latent truth remains separate from observation.
- Sensor-specific claims supported by calibration/validation.

## 6. Dataset/benchmark release gate
- Dataset card and manifest included.
- Labels and masks have defined semantics.
- Split strategy and leakage risks documented.
- Checksums and provenance recorded where feasible.
- Baselines and metrics are reproducible.

## 7. Native kernel release gate
- Python reference exists.
- Invalid inputs fail safely.
- Numerical parity policy documented.
- Performance evidence includes memory and multiple sizes.
- Fallback path works without native compilation.

## 8. 1.0 additional gate
- Public API and configuration schema stabilized.
- Deprecation and semantic-versioning policy active.
- Full user documentation and examples.
- Maintainer and security reporting process.
- Independent review of major scientific claims.
- Reproducible release artifacts and provenance.
