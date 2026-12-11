# TERRAFORGE

**A reproducible laboratory for synthetic worlds, spatial complex systems, and synthetic Earth observation.**

TERRAFORGE is a data-independent, CPU-first scientific library for constructing spatial worlds, simulating coupled processes, observing them through virtual sensors, and evaluating algorithms against explicit ground truth.

It combines:
- **WorldFoundry** — procedural terrain, land cover, parcels, objects, and initial conditions.
- **ProcessForge** — coupled spatial processes, events, forcing, and time evolution.
- **ObservationForge** — synthetic optical, radar, and other sensor measurements.
- **DataForge** — datasets, labels, masks, splits, and provenance.
- **ExperimentForge** — deterministic experiments, sweeps, counterfactuals, and reports.
- **EvidenceForge** — numerical verification, fidelity metrics, and benchmarks.
- **NativeForge** — optional Rust acceleration with Python reference behavior.

The long-term ambition is a synthetic Earth and complex-systems laboratory. The development strategy is incremental: every milestone must deliver a usable end-to-end workflow rather than only infrastructure.

## Quick start

```bash
python -m pip install -e '.[test]'
pytest -q
terraforge demo --seed 7 --steps 24 --size 48
terraforge diffusion --seed 7 --steps 24 --size 48
```

## Principles

1. Latent world truth is separate from sensor observations.
2. Procedural and physical baselines precede learned generation.
3. CPU-only workflows remain first-class; GPU support is optional.
4. Python is the research API; Rust is used where profiling justifies it.
5. Every experiment is reproducible and carries provenance.
6. Scientific maturity is declared per model and supported by evidence.
7. Every release is independently useful.

## Project status

TERRAFORGE is early-stage research software. Current reference processes and sensor outputs are deliberately transparent prototypes, not validated operational models or calibrated Sentinel/Landsat/SAR simulators. See the scientific modeling policy before interpreting outputs.

## Documentation

- [Product vision and charter](docs/PRODUCT_VISION.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Complete feature catalogue](docs/FEATURE_CATALOG.md)
- [Incremental development plan](docs/DEVELOPMENT_PLAN.md)
- [Scientific modeling and fidelity policy](docs/SCIENTIFIC_MODELING.md)
- [Data model and provenance](docs/DATA_AND_PROVENANCE.md)
- [Validation and benchmark protocol](docs/VALIDATION_AND_BENCHMARKS.md)
- [Performance and Rust strategy](docs/PERFORMANCE_AND_NATIVE.md)
- [Extensions and interactive lab](docs/EXTENSIONS_AND_LAB.md)
- [Reference scenarios](docs/SCENARIOS.md)
- [Release gates](docs/RELEASE_GATES.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)

## Optional Rust kernel

```bash
cd rust/terraforge-kernels
cargo test --release
```

The Rust crate is independently testable. Core Python workflows do not require Rust compilation.

## License

MIT. See [LICENSE](LICENSE).
