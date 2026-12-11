# Roadmap

## v0.1 — research foundation
- [x] Deterministic experiment runner and seed ownership.
- [x] Aligned spatial state contract.
- [x] Agricultural growth and generic diffusion reference processes.
- [x] Transparent six-band synthetic optical observation baseline.
- [x] Optional Rust diffusion kernel and CPU CI.
- [ ] Configuration manifests and result serialization.

## v0.2 — coupled spatial systems
- [ ] Explicit process graph and named state exchange.
- [ ] Event scheduler, boundary conditions, disturbances and forcing fields.
- [ ] Grid metadata: affine transform, CRS, resolution and nodata semantics.
- [ ] Property-based tests and performance/memory benchmarks.

## v0.3 — Earth-observation realism
- [ ] Sensor response functions and sensor configuration registry.
- [ ] Surface reflectance, illumination, atmosphere, BRDF and spatial response.
- [ ] Cloud, shadow, QA and missing-observation models.
- [ ] Sentinel-2/Landsat-like presets, then SAR observation physics.
- [ ] GeoTIFF/COG, Zarr, NetCDF, STAC and GeoParquet adapters.

## v0.4 — synthetic data science
- [ ] Procedural terrain, fields, land-cover and object generation.
- [ ] Label provenance and scenario/domain randomization.
- [ ] Spectral, spatial, temporal and task-based fidelity metrics.
- [ ] Public benchmark scenarios and reproducible baselines.

## v0.5 — accelerated generation
- [ ] Profile Python kernels; optimize only demonstrated bottlenecks in Rust.
- [ ] Optional Python-Rust bindings after API and kernel contracts stabilize.
- [ ] CPU benchmarks for procedural, VAE and tiny conditional GAN generators.
- [ ] Publish throughput, memory, diversity and fidelity reports.

## v1.0 — stable library
- [ ] Stable public API, semantic versioning and migration policy.
- [ ] Complete docs, tutorials, API reference and examples.
- [ ] Independent scientific validation and release checklist.
