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
- **Synth** — integrated physics-aware synthetic remote-sensing scenes, LUTs, sensor sampling and ML-ready labelled augmentation.

The long-term ambition is a synthetic Earth and complex-systems laboratory. The development strategy is incremental: every milestone must deliver a usable end-to-end workflow rather than only infrastructure.

## Quick start

```bash
python -m pip install -e '.[test]'
pytest -q
terraforge demo --seed 7 --steps 24 --size 48
terraforge diffusion --seed 7 --steps 24 --size 48
```

### Synthetic remote-sensing augmentation

```python
from terraforge.synth import SynthEngine, generate_classification_augmentation, save_dataset

engine = SynthEngine(noise_std=0.004, cloud_probability=0.03)
dataset = generate_classification_augmentation(
    samples_per_class=50, patch_size=32, seed=2026, engine=engine
)
save_dataset(dataset, "synthetic_training.npz")
```

For the optional PROSAIL adapter: `python -m pip install -e '.[synth-physics]'`.
See [Synth quick start](docs/SYNTH_QUICKSTART.md) and [scientific foundations](docs/SYNTH_SCIENTIFIC_FOUNDATIONS.md).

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

- [Synth module specification](docs/SYNTH_MODULE_SPECIFICATION.md)
- [Synth implementation proposal](docs/SYNTH_IMPLEMENTATION_PROPOSAL.md)
- [Synth quick start](docs/SYNTH_QUICKSTART.md)
- [Synth scientific foundations](docs/SYNTH_SCIENTIFIC_FOUNDATIONS.md)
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
- [AI engineering operating model](docs/AI_ENGINEERING_OPERATING_MODEL.md)
- [Agent runtime and skills](docs/AGENT_STACK_AND_SKILLS.md)
- [ORCINUS research and adoption decision](docs/ORCINUS_RESEARCH_NOTES.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)

## Local AI agent runtime

```bash
terraforge-agents list
terraforge-agents doctor
terraforge-agents run .ai/work-items/portable-experiments.json --provider codex --dry-run
# Live execution: review the work item first, then explicitly allow host-side tests
terraforge-agents run .ai/work-items/portable-experiments.json --provider codex --allow-host-verification
```

The runtime uses local Codex, OpenCode, or Claude Code CLI installations. It creates an isolated worktree, runs allowlisted verification, requests an independent review, and prepares one local commit. It never pushes or merges. See [the runtime guide](docs/AGENT_STACK_AND_SKILLS.md) before the first live run.

## Optional Rust kernel

```bash
cd rust/terraforge-kernels
cargo test --release
```

The Rust crate is independently testable. Core Python workflows do not require Rust compilation.

## License

MIT. See [LICENSE](LICENSE).
