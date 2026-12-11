# TERRAFORGE

**A reproducible experiment engine for spatial complex systems and synthetic Earth observation.**

TERRAFORGE is a data-independent, CPU-first open-source library for building spatial worlds, simulating coupled processes, generating sensor-like Earth-observation (EO) measurements, and evaluating experiments with explicit ground truth.

It is both:
- **A spatial complex-systems laboratory** — diffusion, transport, local interactions, disturbances, feedback, and coupled processes.
- **An EO synthesis toolkit** — latent geophysical/biophysical state to multispectral observations, masks, metadata, and traceable labels.

The library does not require satellite archives, credentials, cloud services, or GPU hardware to run its examples.

## Design principles

1. Reproducibility: every experiment has an explicit seed and serializable configuration.
2. Separation of world and observation: process state is never confused with sensor measurements.
3. Ground-truth provenance: labels originate from simulated latent state, not from corrupted imagery.
4. CPU-first: fast procedural baselines before neural generators.
5. Polyglot by evidence: Python for research ergonomics; Rust for profiled computational kernels. Native acceleration is optional, never required for basic use.
6. Scientific honesty: toy models are identified as toy models; sensor equivalence requires independent validation.

## Planned architecture

~~~text
Experiment API
  ├── Spatial World (grid, fields, geometry, metadata)
  ├── Process Engine (time, coupling, events, boundary conditions)
  │     ├── Agricultural growth / water / stress
  │     └── Generic diffusion / transport / interaction
  ├── Observation Engine
  │     ├── Multispectral optical baseline
  │     ├── Cloud / shadow / missingness
  │     └── Future SAR and sensor-specific physics
  ├── Synthetic data + truth provenance
  └── Validation, metrics, benchmarks, exporters

Python SDK ───────── Rust kernels (optional)
~~~

## Status

This is an early research-software release. The initial implementation focuses on a stable experiment contract, reference spatial processes, and transparent synthetic multispectral observations. It is **not yet** a calibrated Sentinel-2/Landsat/Sentinel-1 simulator, nor a validated crop model.

See [ROADMAP.md](ROADMAP.md), [SCIENTIFIC_VALIDATION.md](docs/SCIENTIFIC_VALIDATION.md), and [CONTRIBUTING.md](CONTRIBUTING.md).

## Quick start

~~~bash
python -m pip install -e '.[test]'
pytest -q
terraforge demo --seed 7 --steps 24 --size 48
terraforge diffusion --seed 7 --steps 24 --size 48
~~~

## Optional Rust kernel

The Rust crate is independently testable and is intended for performance-critical numerical kernels. It does not change the Python installation path.

~~~bash
cd rust/terraforge-kernels
cargo test --release
~~~

## License

MIT. See [LICENSE](LICENSE).
