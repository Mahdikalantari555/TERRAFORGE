# TERRAFORGE Roadmap

The roadmap is organized around user-visible, independently useful releases. Feature status is not inferred from this roadmap alone; implementation and CI must be checked before claiming completion.

## Current baseline — 0.1 research foundation
- [x] Deterministic experiment runner and seed ownership.
- [x] Aligned spatial state contract.
- [x] Reference agricultural growth and generic diffusion processes.
- [x] Transparent six-band synthetic optical observation baseline.
- [x] Optional standalone Rust diffusion kernel.
- [x] Python/Rust CI workflow.
- [ ] Portable experiment manifest and result serialization.
- [ ] Clean-environment packaging verification and full quick-start smoke test.

## 0.2 — Portable experiments
**User outcome:** save, share, validate, and rerun experiments from a manifest.
- [ ] Versioned JSON/YAML schema.
- [ ] Named independent random streams.
- [ ] Result and artifact serialization.
- [ ] CLI validate/run/inspect/export commands.
- [ ] End-to-end manifest-only tutorial.

## 0.3 — Coupled process laboratory
**User outcome:** simulate interacting processes with explicit dependencies.
- [ ] Process protocol and dependency graph.
- [ ] Scheduler with deterministic execution order.
- [ ] Event queue, forcing fields, and boundary strategies.
- [ ] Coupled rainfall → soil water → vegetation example.
- [ ] Stability and balance diagnostics.

## 0.4 — Spatial world builder
**User outcome:** create interpretable synthetic landscapes and objects.
- [ ] Grid metadata: resolution, affine transform, CRS, nodata, pixel semantics.
- [ ] Procedural terrain, land-cover mosaics, and soil fields.
- [ ] Irregular parcels and object geometry.
- [ ] Rasterization and spatial masks.
- [ ] Optional geospatial export and landscape tutorial.

## 0.5 — Observation and dataset factory
**User outcome:** generate a multi-date synthetic EO dataset with known truth.
- [ ] Sensor registry and response-function contract.
- [ ] Documented optical reflectance and illumination reference models.
- [ ] Acquisition schedules and spatial response.
- [ ] Clouds, shadows, noise, quality masks, and missingness.
- [ ] Truth/observation separation and label provenance.
- [ ] Complete dataset package and dataset card.

## 0.6 — Scenario and benchmark factory
**User outcome:** generate controlled scenario families and evaluate methods fairly.
- [ ] Domain randomization and scenario templates.
- [ ] Counterfactual paired scenarios.
- [ ] Spatial-, temporal-, region-, and scenario-held-out splits.
- [ ] Fidelity, diversity, and task-based metrics.
- [ ] Baselines, uncertainty intervals, and benchmark reports.

## 0.7 — Scientific process portfolio
**User outcome:** access documented, composable reference models.
- [ ] Hydrology and soil-water balance.
- [ ] Vegetation growth and phenology.
- [ ] Energy/heat transfer.
- [ ] Reaction-diffusion and transport.
- [ ] Optional fire, erosion, and urban-growth modules.
- [ ] Model cards, units, validity ranges, and numerical diagnostics.

## 0.8 — Native acceleration
**User outcome:** run larger workloads efficiently on CPUs.
- [ ] Profile end-to-end reference workloads.
- [ ] Port selected bottlenecks to Rust.
- [ ] Python/native parity tests and benchmarks.
- [ ] Optional PyO3/maturin bindings.
- [ ] Chunked execution and memory profiling.

## 0.9 — Generative extensions
**User outcome:** evaluate learned generators against strong non-neural baselines.
- [ ] Optional ML dependency extra.
- [ ] CPU-sized VAE or conditional GAN experiment.
- [ ] Held-out scenario and diversity evaluation.
- [ ] Physical-constraint and task-utility metrics.
- [ ] Diffusion research prototype only if compute and evidence justify it.

## 0.10 — Interactive laboratory
**User outcome:** create, inspect, compare, and export experiments visually.
- [ ] World/layer/time viewer.
- [ ] Parameter editor and process graph inspector.
- [ ] Scenario and counterfactual comparison.
- [ ] Truth/observation inspection and diagnostics.
- [ ] Manifest export and reproducible CLI execution.

## 1.0 — Stable scientific library
- [ ] Stable public API and configuration schema.
- [ ] Semantic versioning and migration policy.
- [ ] Complete API reference, tutorials, examples, and benchmark suite.
- [ ] Packaging, security, dependency, and performance review.
- [ ] Independent validation for all published scientific claims.
- [ ] Reproducible release artifacts and governance process.

## Cross-cutting requirements
Every milestone includes tests, runnable examples, documented assumptions, resource expectations, provenance, and a release note. No feature is considered complete merely because its interface or placeholder exists.


## Integrated Synth programme

**Status: implementation in progress.** The complete target capability is specified in `docs/SYNTH_MODULE_SPECIFICATION.md`. This is a workstream inside TERRAFORGE, not a separate TerraSynth product or roadmap.

- [x] **S0 — Initial scientific contracts:** spectral/sensor/scene contracts, seed separation, truth/observation separation, model maturity metadata, contract validation. Full versioned scenario schema and units registry remain open.
- [ ] **S1 — Procedural worlds:** first generic land-cover mosaics and low-frequency terrain implemented; irregular parcels, calibrated spatial statistics, heterogeneous soil fields and field-level calendars remain open.
- [ ] **S2 — Dynamic physical state:** a reference seasonal LAI envelope/time-series interface exists; coupled daily growth, water, biomass, VWC, stress and WOFOST/PCSE adapters remain open.
- [ ] **S3 — Physical multispectral observation:** SRF integration, generic spatial response, simplified atmosphere/noise/clouds and optional PyProSAIL adapter implemented; Py6S, calibrated SRFs/PSF, full geometry and radiometric paths remain open.
- [ ] **S4 — Dataset and truth factory:** balanced classification chips, semantic/validity masks and NPZ export implemented; Zarr/GeoTIFF, dataset cards, multi-scale truth, provenance graph and leakage-safe split tooling remain open.
- [ ] **S5 — Independent validation and extensions:** physical/spectral/spatiotemporal validation, sensitivity/uncertainty, synthetic-to-real, later SCOPE/LESS and new modalities.

Each phase requires an executable vertical slice, tests, examples, resource measurements, documentation, and evidence appropriate to its scientific claims. The initial operational modality is multispectral optical; the generic land-cover mosaic is the first executable world and agriculture is the first detailed process domain, not a restriction on future domains. Hyperspectral, SAR, and thermal remain future extensions.
