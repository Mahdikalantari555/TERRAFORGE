# TERRAFORGE — Feature Catalogue

This catalogue describes the intended capability space. It is not a claim that every feature is implemented. Implementation status is tracked in ROADMAP.md and the repository issue tracker.

Status vocabulary:
- **Implemented:** present in the current repository and covered by tests.
- **Next:** targeted for the next useful milestone.
- **Planned:** designed, not yet implemented.
- **Research:** requires feasibility or scientific validation before product commitment.

## 1. WorldFoundry — procedural worlds

### Terrain and hydrology
- Elevation fields, ridges, valleys, plateaus, basins, and controlled roughness.
- Slope, aspect, curvature, flow direction, flow accumulation, and drainage networks.
- Rivers, lakes, wetlands, catchments, and configurable water bodies.
- Erosion/deposition scenarios and terrain evolution.
- Multi-resolution terrain and nested regions.

### Land surface and objects
- Land-cover mosaics with controllable patch size, fragmentation, and spatial autocorrelation.
- Irregular agricultural parcels, field boundaries, crop rotations, and management zones.
- Forest stands, vegetation patches, urban blocks, roads, channels, and infrastructure.
- Soil classes and continuous soil-property fields.
- Object placement with exclusion zones, adjacency constraints, and realistic spatial distributions.

### World controls
- Seeded procedural generation and parameterized templates.
- Region-level heterogeneity and spatial gradients.
- Correlated fields and conditional generation.
- Scenario families and counterfactual variants.
- Generation manifests and exact provenance.

## 2. ProcessForge — dynamic systems

- Generic diffusion and transport.
- Reaction-diffusion and coupled reaction/transport.
- Water balance, infiltration, runoff, soil moisture, evaporation, and drainage.
- Surface energy and heat transfer.
- Vegetation growth, phenology, biomass, and stress response.
- Soil erosion, sediment transport, and deposition.
- Fire spread and disturbance/recovery.
- Contaminant transport and decay.
- Land-cover transition and urban growth.
- Cellular automata, agent-based models, and network dynamics.
- Feedback loops, thresholds, tipping points, and regime shifts.
- Stochastic disturbances and extreme-event scenarios.
- Process graph, scheduler, forcing, boundaries, and event queue.

Every model must expose assumptions, units, valid ranges, stability constraints, and diagnostics. Domain-specific models begin as transparent reference models, not unqualified operational predictions.

## 3. ObservationForge — virtual sensors

### Optical
- Configurable spectral bands and response functions.
- Surface reflectance and optional top-of-atmosphere pathways.
- Illumination geometry, shadows, atmospheric attenuation, and BRDF effects.
- Spatial point-spread function, pixel footprint, resampling, quantization, and noise.
- Clouds, cloud shadows, haze, saturation, striping, and missing observations.
- Acquisition geometry and per-observation metadata.
- Multi-sensor and irregular revisit schedules.

### Radar and other modalities
- SAR backscatter reference models, incidence angle, speckle, terrain effects, and layover/shadow approximations.
- Polarization and frequency configuration.
- Thermal, lidar, hyperspectral, and in-situ observations as future optional modules.

### Sensor presets
Presets may approximate public sensor characteristics, but names such as Sentinel-2 or Landsat must not imply equivalence unless band response, radiometry, geometry, processing level, and validation are documented. Presets should expose their approximations.

## 4. DataForge — datasets and truth

- Pixel, object, field, event, and time-interval labels.
- Multi-label and probabilistic labels.
- Latent-state snapshots and process-specific causal provenance.
- Observation validity and quality masks.
- Change maps and event histories.
- Reproducible train/validation/test splits with spatial and temporal blocking.
- Domain randomization and scenario stratification.
- Dataset cards, schema validation, checksums, and manifests.
- Export to NumPy/NPZ first, then GeoTIFF/COG, Zarr, NetCDF, STAC, GeoParquet, and interoperable formats via optional adapters.

## 5. ExperimentForge — scientific workflows

- Single-run experiments and parameter sweeps.
- Replicated runs, Monte Carlo, sensitivity and uncertainty analysis.
- Ablation and factorial experiment designs.
- Paired counterfactual comparisons.
- Checkpoint/restart and resumable runs.
- Parallel execution with deterministic random streams.
- Structured metrics, diagnostics, logs, and artifact registry.
- CLI and Python APIs.
- Reproducible report generation.

## 6. EvidenceForge — validation and benchmarks

- Determinism and serialization round-trip tests.
- Conservation and balance diagnostics.
- Positivity, boundedness, and finite-state checks.
- Convergence and grid/time-step refinement.
- Spatial/temporal/spectral fidelity.
- Distributional similarity and diversity.
- Label correctness and leakage detection.
- Downstream task utility and robustness.
- Benchmark baselines and public scenario suites.
- Machine-readable benchmark cards and reports.

## 7. Learning and generative extensions

- Procedural and stochastic generators remain baseline methods.
- Conditional VAE/GAN models may learn distributions of fields or observations.
- Diffusion models may be explored for high-dimensional spatial and temporal synthesis.
- Neural cellular automata may model local pattern growth.
- Physics-informed and hybrid models may emulate or constrain processes.
- Domain randomization and sim-to-real evaluation measure generalization.

Learned generators must report training data, compute requirements, seed policy, failure cases, and comparison to non-neural baselines. A low training loss or attractive image is not sufficient evidence of realism.

## 8. NativeForge — performance

- Profile-guided Rust kernels.
- Parallel CPU execution and SIMD where supported.
- Chunked/tiled computation and memory-aware streaming.
- Optional Python bindings and stable C ABI only when justified.
- Future GPU backend behind a backend-neutral interface.
- Reproducible benchmark suite measuring runtime, peak memory, throughput, and numerical deviation.

## 9. Lab Interface — interactive tools

- Scenario editor and parameter controls.
- Layer and time-step viewer.
- Side-by-side counterfactual comparison.
- Process graph inspection.
- Ground-truth and observation overlays.
- Experiment queue, logs, diagnostics, and reports.
- Export and shareable scenario manifests.

The UI is an optional client of the library, not the source of scientific truth or the only way to access features.
