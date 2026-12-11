# TERRAFORGE — Product Vision and Product Charter

**Status:** living design document  
**Target:** an ambitious, independently useful, CPU-first scientific software library  
**Product identity:** a reproducible laboratory for constructing synthetic worlds, evolving complex spatial systems, observing them through virtual sensors, and testing scientific and machine-learning methods against known truth.

## 1. Mission

TERRAFORGE makes controlled experimentation on spatial and dynamic systems accessible without requiring privileged access to real-world data, expensive sensors, cloud infrastructure, or GPU hardware.

A user should be able to define a world, specify its initial conditions and governing processes, run it forward in time, observe it through one or more virtual instruments, obtain exact provenance and ground truth, and evaluate an algorithm against a reproducible benchmark.

The project is not merely an image generator, a GIS wrapper, a crop simulator, or a neural-network framework. It is a composable scientific experimentation system whose first-class objects are worlds, processes, observations, scenarios, experiments, and evidence.

## 2. Product promise

Every release must provide a complete useful workflow at its own scale:

1. Construct or load a small synthetic spatial world.
2. Define state variables and at least one transformation over time.
3. Execute a deterministic experiment.
4. observe or export the result.
5. inspect metrics and provenance.
6. reproduce the result from a saved manifest.

A release is not considered useful merely because it adds an abstract interface or an isolated algorithm. Each milestone must include an executable end-to-end example, tests, documentation, and a demonstrable output.

## 3. Product principles

### 3.1 World truth is not sensor observation
The latent state of a simulated world is distinct from measurements produced by a sensor. Clouds, noise, quantization, resolution, missing data, and calibration error may corrupt observations; they must not silently rewrite the underlying truth.

### 3.2 Physics before learned appearance
Procedural and mechanistic models provide transparent, controllable baselines. Learned generators may add diversity or emulate expensive processes, but must be compared against simpler baselines and must not be presented as physically valid by virtue of visual plausibility.

### 3.3 Progressive fidelity
A simple model should be useful before a sophisticated model exists. Each process and sensor declares its fidelity level, assumptions, valid parameter range, and evidence status. Higher fidelity is additive, not a prerequisite for the entire library.

### 3.4 CPU-first by default
Small and medium experiments must run on ordinary multicore CPUs. Optional native acceleration and future GPU backends may improve throughput but cannot be required for core installation, examples, or scientific reproducibility.

### 3.5 Reproducibility is a feature
Seeds, configuration, software versions, model identifiers, input provenance, and output checksums should be recorded. Reproducibility must be tested, not merely claimed.

### 3.6 Polyglot only where justified
Python is the user-facing research API. Rust is the preferred systems language for measured performance bottlenecks and robust low-level kernels. C interoperability may be added for stable ABI integration or existing scientific libraries, not as a second implementation of every feature.

### 3.7 Honest scientific claims
Software correctness, numerical stability, physical validity, sensor fidelity, and usefulness for downstream tasks are separate claims requiring separate evidence.

### 3.8 Composability over monoliths
World generation, process simulation, sensor observation, data packaging, and evaluation should be usable independently and combinable through explicit contracts.

## 4. Users and primary jobs

- **Remote-sensing researchers:** generate multi-temporal optical/SAR-like data with exact latent labels and controlled acquisition conditions.
- **Earth-system scientists:** test hypotheses and numerical methods on controllable spatial processes.
- **Complex-systems researchers:** explore local interactions, emergent patterns, feedback, and multi-agent dynamics.
- **ML researchers:** create controlled training and stress-test sets, measure sim-to-real transfer, and detect shortcut learning.
- **Educators and students:** demonstrate spatial processes and scientific experimentation without large datasets.
- **Scientific software developers:** benchmark algorithms against deterministic reference scenarios.

## 5. Product pillars

1. **WorldFoundry:** procedural construction of terrain, land cover, objects, networks, and initial conditions.
2. **ProcessForge:** time integration, coupled processes, events, forcing, boundaries, and interactions.
3. **ObservationForge:** virtual optical, radar, and other sensor pipelines.
4. **DataForge:** datasets, labels, splits, metadata, provenance, and export.
5. **ExperimentForge:** reproducible runs, sweeps, Monte Carlo studies, ablations, and reports.
6. **EvidenceForge:** numerical tests, fidelity metrics, benchmark suites, and scientific validation.
7. **NativeForge:** optional Rust kernels and future accelerator backends.
8. **Lab Interface:** optional interactive exploration and scenario authoring.

## 6. Scope boundaries

TERRAFORGE will not claim to replace validated operational models, calibrated sensor simulators, GIS platforms, or domain-specific numerical solvers. It may integrate with them. A built-in reference model is a transparent starting point unless independent evidence establishes a stronger claim.

The project will not make deep learning mandatory, require a cloud account, silently download large datasets, or couple its core API to one satellite archive or one research domain.

## 7. Definition of a useful release

A milestone is releasable when it has:
- a user-visible workflow with a runnable example;
- documented inputs, outputs, units, defaults, and assumptions;
- deterministic tests and failure-mode tests;
- resource expectations and graceful limits;
- versioned configuration and provenance;
- an example artifact or report;
- a migration note if public behavior changes.

## 8. Long-term ambition

The long-term ambition is a synthetic Earth and complex-systems laboratory: users can generate counterfactual worlds, simulate interacting physical and behavioral processes at multiple scales, observe them through virtual instruments, and publish reproducible scientific benchmarks. The ambition is deliberately larger than the first implementation; the architecture must make progress useful at every intermediate stage.
