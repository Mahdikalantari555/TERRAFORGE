# TERRAFORGE — Incremental Development Plan

**Guiding constraint:** every milestone must be independently useful, testable, demonstrable, and releasable. Do not build a long chain of infrastructure that produces no usable workflow until the end.

## 1. Release strategy

Each milestone has four deliverables:
1. a working user workflow;
2. a stable-enough public contract;
3. automated tests and a runnable example;
4. documentation describing limits and next steps.

The project should prefer vertical slices over isolated horizontal infrastructure. A vertical slice completes a real task from configuration to result.

## 2. Milestones

### M0 — Reproducible experiment foundation (current 0.1 line)
**User value:** run deterministic spatial experiments and reference processes on a laptop.

Deliver:
- spatial state and experiment runner;
- reference diffusion and agricultural growth;
- transparent multispectral observation baseline;
- optional standalone Rust diffusion kernel;
- quick-start CLI and tests.

Close-out:
- configuration manifest and result serialization;
- verify package installation from a clean environment;
- CI green on supported Python versions and Rust stable;
- example output and explicit model limitations.

### M1 — Portable experiment packages (0.2)
**User value:** save, share, rerun, and compare experiments without reconstructing Python code.

Deliver:
- versioned JSON/YAML manifest;
- serialization of parameters, seeds, metrics, and run metadata;
- deterministic named random streams;
- CLI commands to validate, run, inspect, and export a manifest;
- one complete example that runs from manifest alone.

Do not require a database or remote service.

### M2 — Coupled process laboratory (0.3)
**User value:** model interactions rather than isolated layers.

Deliver:
- process protocol and directed dependency graph;
- named field inputs/outputs and validation;
- explicit scheduler and event queue;
- forcing fields and boundary-condition strategies;
- one useful coupled example (e.g. rainfall → soil moisture → vegetation response);
- diagnostics for stability, mass balance, and process failures.

Keep the reference grid regular and 2D initially. Do not introduce meshes, agents, and 3D all at once.

### M3 — Spatially meaningful worlds (0.4)
**User value:** construct meaningful landscapes and objects, not just anonymous arrays.

Deliver:
- grid metadata: cell size, origin, affine transform, CRS identifier, nodata, and pixel interpretation;
- terrain and land-cover procedural builders;
- irregular field/parcel objects;
- spatial masks and rasterization;
- export a small world to an open geospatial format through an optional extra;
- one tutorial that creates a synthetic landscape and maps its fields.

### M4 — Synthetic observation and dataset pipeline (0.5)
**User value:** generate a labeled remote-sensing dataset with known acquisition conditions.

Deliver:
- sensor configuration and band response abstraction;
- reflectance/illumination reference model with documented approximations;
- acquisition schedule and spatial sampling;
- clouds, shadows, noise, and missingness;
- observation/truth separation;
- labels and provenance;
- export a complete toy multi-date dataset.

### M5 — Scenario and benchmark factory (0.6)
**User value:** generate controlled experiments and evaluate algorithms fairly.

Deliver:
- scenario templates and domain randomization;
- counterfactual scenario pairs;
- spatial/temporal split strategies;
- benchmark task definitions and baseline adapters;
- fidelity, diversity, and downstream task metrics;
- benchmark report with uncertainty across seeds.

### M6 — Scientific model portfolio (0.7)
**User value:** use a growing collection of transparent process models.

Deliver incrementally:
- hydrology and soil-water reference models;
- vegetation growth and phenology;
- heat/energy balance;
- transport and reaction-diffusion;
- erosion or fire as a separate optional domain package;
- documented units, assumptions, valid regimes, and numerical diagnostics for each.

Each model is released with at least one end-to-end scenario. Avoid a large catalogue of unvalidated equations.

### M7 — Performance and native kernels (0.8)
**User value:** run larger scenarios faster on ordinary hardware.

Deliver:
- benchmark Python reference kernels;
- identify actual bottlenecks with profiles;
- port selected kernels to Rust;
- compare numerical outputs and edge cases;
- optional Python bindings;
- chunked execution and memory benchmarks.

A Rust rewrite is accepted only when it improves a documented workload or materially improves safety/robustness. Python fallback remains supported.

### M8 — Generative learning extensions (0.9)
**User value:** add learned diversity and emulation where procedural models are insufficient.

Deliver:
- optional ML extra;
- small CPU-capable baseline experiment;
- procedural baseline and held-out evaluation;
- conditional VAE or tiny GAN prototype;
- later diffusion model only if resource budgets and evidence justify it;
- model cards, seeds, compute reports, diversity and fidelity tests.

Neural generation must never become necessary to build or run basic worlds.

### M9 — Interactive research laboratory (0.10)
**User value:** explore worlds, scenarios, and experiments visually.

Deliver:
- optional local UI or notebook workflow;
- map/layer/time viewer;
- parameter editing and scenario launch;
- comparison and diagnostics;
- exportable manifests and results.

The CLI and Python API remain first-class.

### M10 — Stable public library (1.0)
**User value:** rely on documented, compatible, independently validated APIs.

Release gates:
- stable core contracts and semantic versioning;
- complete API reference, tutorials, examples, and migration guide;
- supported platform/Python matrix;
- security, dependency, packaging, and performance review;
- independent scientific validation for claims made;
- reproducible benchmark publication;
- governance and contribution process.

## 3. Definition of done for every feature

A feature is not done when code merely exists. It is done when:
- public behavior is documented;
- valid and invalid inputs are tested;
- deterministic behavior is tested where promised;
- units and coordinate semantics are explicit;
- resource limits and failure modes are known;
- example demonstrates real user value;
- integration tests verify compatibility with the pipeline;
- benchmark exists for performance-sensitive code;
- scientific claims are proportional to evidence.

## 4. Risk-first development order

Resolve foundational risks early:
1. state, units, time, and spatial metadata contracts;
2. process coupling and random-stream semantics;
3. truth/observation separation and provenance;
4. serialization and reproducibility;
5. numerical stability and benchmark protocol;
6. native acceleration and generative ML only after reference behavior exists.

## 5. Release discipline

- Keep main branch continuously installable.
- Prefer small cohesive feature batches and a single logical commit per batch.
- Use feature branches only for risky or parallel work; merge validated work back to main.
- CI must run tests, lint/static checks where configured, packaging checks, and Rust tests.
- Never mark an owner-only real-data validation task complete without the owner-provided data and a recorded run.
- Update ROADMAP.md and this document when scope or evidence changes.
