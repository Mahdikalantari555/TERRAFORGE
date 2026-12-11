# TERRAFORGE — Reference Scenarios and Demonstration Workflows

These scenarios define practical end-to-end products that the library should support incrementally. They are also acceptance tests for architecture decisions.

## Scenario 1 — Diffusion playground (early release)
**Question:** how does a spatial quantity spread and decay over time?

Create a seeded field with one or more sources, choose boundary conditions and diffusion parameters, run a fixed number of steps, and export state snapshots and summary metrics.

User value: numerical teaching, kernel testing, and algorithm prototyping.

Acceptance: deterministic run, documented boundaries, finite outputs, a simple visualization/export path, and a Rust/Python comparison when both kernels exist.

## Scenario 2 — Synthetic agricultural landscape
**Question:** how do spatially heterogeneous fields and management zones evolve?

Generate terrain, parcels, soil properties, crop classes, and weather forcing. Simulate a transparent reference vegetation/water process and record field-level and pixel-level state.

User value: test spatial analysis and crop-monitoring algorithms without private farm data.

Acceptance: reproducible world, coherent parcel geometry, explicit units, truth labels, and a dataset manifest.

## Scenario 3 — Drought counterfactual
**Question:** how does a controlled rainfall deficit alter soil and vegetation trajectories?

Create paired worlds with identical initial conditions and matched random streams; change only the declared rainfall forcing. Compare soil moisture, vegetation state, and observation response.

User value: controlled sensitivity experiments and stress-detection benchmark construction.

Acceptance: counterfactual difference is attributable to the changed simulator input by construction; report does not overstate real-world causal identification.

## Scenario 4 — Multi-date optical observation
**Question:** how do latent surface changes appear in repeated optical acquisitions?

Run a process model, acquire observations on a schedule, and apply band response, illumination, noise, clouds, and missingness. Export observations separately from truth.

User value: develop temporal remote-sensing methods and test cloud robustness.

Acceptance: exact acquisition metadata, stable band ordering, observation-quality masks, and uncorrupted truth.

## Scenario 5 — Optical plus SAR observation
**Question:** how does multi-sensor observation complement or disagree across conditions?

Apply optical and radar observation operators to the same latent world with distinct acquisition schedules and error models.

User value: multi-sensor fusion and missing-modality experiments.

Acceptance: modality-specific metadata and masks, explicit sensor assumptions, and no claim of operational sensor equivalence without validation.

## Scenario 6 — Fire spread and recovery
**Question:** how do local spread rules, fuel heterogeneity, weather, and barriers affect disturbance patterns?

Build a landscape, define fuel and environmental fields, simulate spread and recovery, and create event truth masks.

User value: benchmark segmentation, event detection, and spatiotemporal forecasting.

Acceptance: deterministic baseline, documented spread assumptions, event provenance, and scenario-held-out evaluation.

## Scenario 7 — Urban growth
**Question:** how do accessibility, neighborhood effects, and constraints influence spatial expansion?

Generate a synthetic settlement, road network, land-use constraints, and agents or transition rules. Track urban expansion over time.

User value: test change detection and spatial forecasting.

Acceptance: transparent rules, reproducible scenarios, and spatial-block splits.

## Scenario 8 — Synthetic benchmark challenge
**Question:** does an algorithm generalize to unseen spatial structures and conditions?

Generate scenario families with held-out seeds, parameter ranges, and structural regimes. Train/evaluate baseline algorithms under documented splits.

User value: reproducible algorithm comparison and shortcut-learning detection.

Acceptance: immutable benchmark version, baselines, metrics, confidence intervals, and compute report.

## Scenario 9 — Learned generator versus procedural baseline
**Question:** does a learned model add useful diversity or fidelity beyond procedural generation?

Train a small optional model on generated scenarios, evaluate on held-out parameter regimes, and compare quality, diversity, physical constraints, runtime, and memory.

User value: evidence-based adoption of generative AI.

Acceptance: model card, fixed compute budget, reproducible seeds, and task-based results. Attractive samples alone are insufficient.

## Scenario 10 — Interactive world laboratory
**Question:** can a researcher construct and inspect a scenario without writing all configuration code?

Use the lab interface to create a world, inspect process dependencies, run a scenario, compare truth and observations, and export the exact manifest.

User value: discoverability and teaching.

Acceptance: exported experiment runs outside the UI with equivalent configuration and results.
