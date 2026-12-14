# TERRAFORGE Synth Module — Scientific and Technical Specification

**Status:** Approved architecture; implementation in progress (first executable vertical slice)  
**Scope owner:** `terraforge.synth`  
**Parent product:** TERRAFORGE (the only product and repository)  
**Initial operational modality:** multispectral optical remote sensing  
**Initial demonstration domain:** synthetic agriculture  
**Execution target:** deterministic CPU-first; acceleration remains optional

## 1. Purpose and product boundary

`Synth` is the synthetic-world-to-sensor dataset-generation module inside TERRAFORGE. It implements the complete synthetic remote-sensing workflow: construct a parameterized world, evolve its hidden physical state, observe that state through explicit physical and sensor operators, package observations with independent ground truth, and validate the resulting dataset.

There is no separate TerraSynth product, repository, package, release train, or roadmap. “TerraSynth” is retired as a product identity; the capabilities described by that proposal are requirements of TERRAFORGE and are owned by its single `Synth` module.

Synth is not a replacement for the existing platform subsystems:
- **WorldFoundry** remains the shared substrate for world geometry, spatial fields, parcels, and initial conditions.
- **ProcessForge** remains the shared process runtime for time evolution, forcing, events, and coupled processes.
- **ObservationForge** remains the shared observation/sensor runtime.
- **DataForge** remains the shared dataset, label, mask, and provenance infrastructure.
- **ExperimentForge** remains the shared experiment execution and reproducibility infrastructure.
- **EvidenceForge** remains the shared verification, validation, and benchmark infrastructure.
- **NativeForge** remains the optional performance layer.

Synth composes these capabilities into a coherent remote-sensing workflow, supplies domain-specific adapters and scenario definitions, and owns the contracts that connect the workflow. It must not fork duplicate world, scheduler, dataset, or benchmark systems.

## 2. Scientific principle

The primary abstraction is a world that exists independently of its observations:

```text
Scenario + Seed
      |
      v
Synthetic World (geometry, terrain, soil, land cover, vegetation)
      |
      v
Hidden Physical State x(t)  <--- forcing, management, events
      |
      v
Physical Observation Operator
(canopy + soil + atmosphere + illumination)
      |
      v
Sensor Operator
(spectral + spatial + temporal sampling + noise)
      |
      v
Observations + Quality Masks
      |
      +------> Dataset Package
      |             |
      v             v
Independent Truth   Provenance + Metadata
      |             |
      +------> Validation and Benchmark
```

The observation operator must be a one-way mapping from hidden state to measurements. Sensor corruption must never modify the world or its truth. Ground truth must be recorded directly from the process/world state and scenario events, never inferred by inverting the generated observation. This prevents inverse-crime evaluation.

## 3. Scope and modality policy

### 3.1 First operational target

The first end-to-end implementation is multispectral optical. The first executable reference world is a generic, spatially coherent land-cover mosaic (water, vegetation, bare soil, built-up surfaces, and dry vegetation), with a canopy model for vegetation. Agriculture remains the first detailed process domain, but Synth's scene, material, sensor, and dataset contracts are domain-neutral.

The architecture is not agriculture-only. The Synth contracts must allow other world types and domains to use the same world/process/observation/dataset interfaces.

### 3.2 Future modalities

Hyperspectral, SAR, thermal, lidar, and in-situ observations are extension targets, not first-release operational outputs. Their extension points may be represented in interfaces and capability registries, but no empty placeholder must be advertised as a working simulator.

### 3.3 Explicit exclusions for the first implementation

- No claim of calibrated Sentinel-2 or Landsat equivalence before sensor-specific response, radiometry, spatial response, processing semantics, and independent validation exist.
- No mandatory GPU, cloud service, commercial data, or network access.
- No learned image generator as a substitute for the physical reference pipeline.
- No requirement to implement PROSAIL, WOFOST, Py6S, SCOPE, or LESS from scratch; use versioned adapters where licensing and APIs permit.

## 4. Logical architecture

The requested seven TerraSynth layers map into the existing TERRAFORGE platform. They are logical responsibilities, not seven new top-level platform modules.

| Logical responsibility | TERRAFORGE owner | Synth contribution |
|---|---|---|
| 1. World Generator | WorldFoundry | Agricultural world recipe, parameter distributions, spatial patterns |
| 2. Earth Process Engine | ProcessForge | Growth/phenology/water/stress process composition and adapters |
| 3. Physics Engine | ObservationForge + Synth | Canopy/soil/atmosphere physical operator adapters and coupling |
| 4. Sensor Engine | ObservationForge | Multispectral sensor profiles, band integration, acquisition recipes |
| 5. Dataset Generator | DataForge | Remote-sensing dataset assembly profile and export configuration |
| 6. Ground Truth Engine | DataForge + ProcessForge | Truth extraction rules from latent state and event history |
| 7. Validation & Benchmark | EvidenceForge + ExperimentForge | RS-specific fidelity, physical, temporal, and transfer protocols |

### 4.1 Synth package boundary

The public Python namespace is `terraforge.synth`. Internal subpackages may be introduced only where they clarify ownership; they are implementation details, not independent products. Proposed organization:

```text
src/terraforge/synth/
  __init__.py
  scenario.py             # versioned synthetic-world scenario contract
  pipeline.py             # compose shared platform services
  worlds/
    agriculture.py        # first reference world recipe
  processes/
    crop.py               # crop-model adapters and process composition
  physics/
    canopy.py             # PROSAIL adapter and physical contracts
    soil.py               # soil reflectance interfaces/reference models
    atmosphere.py         # atmospheric adapter contracts
  sensors/
    multispectral.py      # multispectral sensor profiles and acquisition
  datasets/
    profile.py            # RS dataset assembly/export profile
  truth.py                # latent-state and label extraction rules
  validation/
    protocol.py           # Synth-specific validation plans
```

This is a proposed organization, not a requirement to create empty files. Shared primitives remain in their current platform packages. Synth must import and compose those primitives rather than shadow them.

## 5. World Generator contract

A world scenario must define:
- spatial domain and grid metadata: shape, cell size, origin/transform, CRS, nodata, pixel interpretation;
- terrain/elevation and derived topographic attributes where enabled;
- field/parcel geometries, stable field IDs, boundaries, and management zones;
- soil classes and continuous soil-property fields;
- vegetation/crop identity and initial spatial distribution;
- spatial heterogeneity controls, correlated fields, gradients, patch statistics, and procedural pattern parameters;
- weather/forcing references or generated forcing;
- root seed and named independent random streams.

The agricultural reference recipe must support variable parcel geometry and size, field-level independent calendars, and spatially heterogeneous soil/vegetation. The suggested initial scale of 200 fields is a demonstration target, not a hard-coded limit.

World generation must be deterministic under a fixed scenario, generator version, and seed. Independent named streams must prevent adding a sensor-noise component from changing terrain or crop initialization.

## 6. Dynamic physical state and process contracts

The process layer evolves a hidden state through explicit time. The state schema must support, at minimum:
- LAI;
- biomass;
- vegetation water content (VWC);
- soil moisture/water state;
- chlorophyll or an equivalent canopy biochemical parameter where the selected observation model requires it;
- phenological stage/state;
- stress variables and severity;
- environmental/management variables needed to explain process evolution.

Each field must declare units, spatial/temporal support, valid range where known, producer, and provenance. State integration time and sensor acquisition time are distinct: daily or sub-daily state steps may produce irregular satellite acquisition dates.

Process adapters must declare model name/version, inputs, outputs, units, parameters, initial/boundary conditions, time step, assumptions, validity domain, diagnostics, and maturity level. Coupled processes must state their execution/coupling strategy and numerical implications.

### 6.1 Crop-model adapter policy

- **WOFOST / PCSE:** preferred external crop-dynamics adapter candidates.
- A transparent internal reference process may be used for early integration tests, but must be labeled as a reference/toy model and must not be presented as agronomically validated.
- Adapter absence or incompatible external versions must fail with actionable optional-dependency errors; the core package must remain importable without these dependencies.

### 6.2 Temporal consistency

All observations for a scenario must derive from one coherent state trajectory. Do not generate each date independently. Store state snapshots or reproducible checkpoints sufficient to recover truth at acquisition dates and event times.

## 7. Physical observation operator

The physical operator maps hidden state and environmental geometry to spectral reflectance. It must keep the following effects separable and configurable:
- leaf/canopy optical properties;
- canopy structure and radiative transfer;
- soil reflectance and soil background;
- illumination and viewing geometry;
- atmospheric transmission/path radiance where the chosen pathway includes atmosphere;
- optional anisotropy/BRDF effects when supported by the selected model.

### 7.1 Primary optical model

**PROSAIL is the first-choice canopy optical adapter.** The adapter must document parameter mapping, units, wavelength grid, model version, input validity ranges, numerical failures, and output semantics. It must not imply that PROSAIL alone simulates the full atmosphere, sensor, or spatial mixture.

### 7.2 Soil and atmosphere

Soil reflectance must be an explicit input/operator rather than an unexplained fixed spectral vector. Py6S is the preferred atmospheric adapter candidate for a documented atmospheric pathway. Atmospheric correction/processing level must be explicit: surface-reflectance-like and top-of-atmosphere-like outputs are different products.

### 7.3 Later physical engines

SCOPE and LESS may be integrated later as optional higher-fidelity adapters. They must not be required for the first CPU-capable multispectral vertical slice. Model adapters must expose maturity and evidence independently.

## 8. Multispectral sensor operator

The sensor operator converts continuous or finely sampled spectral radiance/reflectance into sensor measurements. A sensor profile must declare:
- sensor/profile identifier and version;
- band names, spectral response functions (SRFs), wavelength units, and integration convention;
- radiometric quantity and units;
- acquisition date/time and time standard;
- solar/view geometry and relevant acquisition metadata;
- spatial sampling, pixel footprint, point-spread function (PSF), resampling method, and grid alignment;
- noise model, quantization, saturation, and calibration assumptions;
- cloud, cloud-shadow, haze, and quality-mask semantics;
- missing-observation policy and random-stream ownership.

Band integration must use the declared SRF rather than selecting arbitrary wavelength samples. PSF and resampling must be explicit transformations. A pixel-level label must not be naively copied from a finer-resolution latent grid: truth aggregation/support must be described for the sensor footprint.

### 8.1 Initial sensor scope

The first prototype may use four broad bands (Blue, Green, Red, NIR) to prove the complete pipeline. The architecture must allow additional bands and versioned profiles. Sentinel-2 and Landsat profiles become sensor-specific claims only after their SRFs, radiometry, geometry, processing level, and validation are documented.

## 9. Dataset and ground-truth contract

A generated dataset must keep at least four logically separate groups:

1. **Environment:** terrain, soil, weather/forcing, field geometry, management, and world parameters.
2. **Physical state:** LAI, biomass, VWC, soil moisture, chlorophyll, phenology, stress, and process diagnostics.
3. **Observation:** sensor measurements, reflectance/radiance, indices, acquisition geometry, and quality masks.
4. **Metadata/provenance:** scenario, seed streams, software/model versions, parameter values, timestamps, CRS, sensor profile, processing graph, checksums, and uncertainty.

Ground truth requirements:
- preserve latent state separately from sensor observations;
- support pixel/cell, object, field, event, time-interval, and trajectory truth;
- record continuous values and categorical/event labels with units and derivation rules;
- retain truth even where cloud/shadow/noise makes the observation invalid;
- describe spatial support and aggregation from latent cells to sensor pixels;
- retain uncertainty, source, model maturity, and provenance for each truth variable;
- never derive a target from the generated observation if the latent process value is available.

Suggested logical package:

```text
dataset/
  manifest.json
  dataset-card.md
  environment/
  state/
  observations/<sensor>/<acquisition>/
  truth/
  masks/domain/
  masks/observation-quality/
  masks/labels/
  splits/
  provenance/
  validation/
```

The initial in-memory/NPZ workflow may precede chunked storage. Zarr and GeoTIFF/COG are required target exports for the full capability set, implemented through optional dependency extras. Metadata should be designed for later STAC/NetCDF interoperability without making those formats mandatory for the first release.

## 10. Validation and evidence

Validation must distinguish:
1. software/contract correctness;
2. numerical verification of process and observation operators;
3. physical plausibility/consistency;
4. sensor-specific fidelity;
5. statistical similarity and scenario diversity;
6. downstream task utility;
7. synthetic-to-real transfer on independent real data.

Required evidence families include:
- deterministic rerun and serialization round-trip;
- dimensional/unit/range checks and physical residuals;
- analytical/reference comparisons, conservation, convergence, and stability where applicable;
- spectral shape, band covariance, SRF integration, and reflectance/radiance checks;
- spatial autocorrelation, variograms, texture/patch statistics, PSF and resampling checks;
- temporal continuity, phenology trajectory, event timing, and cross-variable dependencies;
- truth/observation alignment, cloud-mask semantics, spatial-support and leakage checks;
- uncertainty intervals across seeds and held-out scenarios;
- downstream task and synthetic-to-real evaluation using independent real acquisitions/labels.

SSIM and PSNR may be supplementary image metrics only; neither is sufficient evidence of physical realism. A green software test suite is not scientific validation.

Every model/profile must declare a maturity level (L0 demonstration through L4 operationally validated) and link the evidence supporting that level.

## 11. Reproducibility, storage, and performance

- A versioned scenario manifest must reconstruct the experiment when declared plugins and versions are available.
- Random streams must be named and independent for world, process components, physics, sensor noise, clouds, and sampling.
- Record software versions, model versions, environment, seed derivation, and artifact checksums.
- CPU-only execution is a first-class acceptance requirement for the initial workflow.
- Use chunking/tiling and lazy/streaming output where needed; avoid materializing multi-year daily cubes unnecessarily.
- Rust acceleration is allowed only after profiling identifies bottlenecks and parity tests protect the Python reference.
- PROSAIL batch execution should be vectorized or chunked where supported; no GPU dependency is introduced.

## 12. Proposed first end-to-end reference experiment

The following values are a benchmark proposal, not fixed product limits:
- 200 synthetic agricultural fields with variable geometry and size;
- three simulated years;
- daily hidden-state evolution;
- irregular multispectral acquisition dates;
- an initial four-band Blue/Green/Red/NIR profile;
- pixel/field/time truth for LAI, biomass, VWC, phenology, and stress;
- deterministic scenario seed and independent streams;
- CPU execution and Zarr output target.

The first vertical slice may use fewer fields and a shorter duration in CI. A separate benchmark profile can exercise the larger target on a developer machine. The experiment must expose per-field growth calendars rather than assuming synchronized planting or phenology.

## 13. Public API and extension rules

The initial public API should be deliberately small and typed. A user should be able to:
1. define or load a Synth scenario;
2. build a world using WorldFoundry;
3. run the process trajectory using ProcessForge;
4. create observations using ObservationForge plus Synth physics/sensor adapters;
5. assemble a dataset using DataForge;
6. validate it using EvidenceForge;
7. save/replay the experiment through ExperimentForge.

Plugins/adapters must be explicit, versioned, capability-declared, and optional when they depend on external scientific packages. Importing `terraforge` or `terraforge.synth` must not eagerly import PyTorch, GDAL, Py6S, PROSAIL, PCSE, SCOPE, or LESS.

## 14. Definition of complete Synth capability

Synth is complete only when all of the following are implemented and covered by tests or documented independent evidence:
- procedural spatial worlds with terrain, parcels, soil and vegetation heterogeneity;
- dynamic hidden physical states and temporally coherent process trajectories;
- explicit canopy/soil/atmospheric physical observation pathway;
- SRF-based multispectral sensor integration and spatial/radiometric effects;
- multi-date datasets with quality masks, metadata, provenance, and interoperable exports;
- independent multi-scale ground truth with spatial support and uncertainty;
- reproducible validation and benchmark protocols, including real-data transfer evaluation;
- documented CPU performance/resource expectations and optional extensibility to new domains and modalities.

A planned adapter, interface, placeholder, or sensor preset does not count as an implemented capability.


## 15. ML augmentation, spectral libraries, and LUT requirements

Synth must support both physically generated observations and ML-ready labelled samples. The initial classification workflow emits balanced chips, center-pixel class labels, pixel-level semantic masks, observation-validity masks, and scenario/sample identifiers. Synthetic samples are training candidates only; they do not replace independent real validation or test data.

The generator must support class-conditional and rare-class sampling; controlled domain randomization over material spectra, canopy parameters, atmosphere, illumination, sensor response, noise and cloud conditions; spectral-library ingestion with source, sample identity, preprocessing and license provenance; sensor SRF ingestion and weighted band integration; reproducible LUT generation using stratified or Latin-hypercube sampling; and explicit model maturity and parameter bounds for every LUT.

The built-in spectral curves and generic SRFs are demonstration priors (L0), not measured references. Measured spectra and official SRFs are required for sensor-/biome-specific scientific claims. LUT sampling density does not imply physical accuracy. A LUT generated by an L0 model remains L0 regardless of its number of rows.

For the first classification use case, compare real-only, real plus conventional augmentation, and real plus synthetic augmentation at multiple synthetic-to-real ratios. Keep the real test set unchanged and independent. Split by complete scenes/scenarios, not adjacent chips. Report macro-F1, per-class F1, balanced accuracy, calibration, uncertainty across seeds, and performance on geographically/temporally held-out real data.

## 16. Scientific references and data sources

- Jacquemoud, S., & Baret, F. (1990). PROSPECT: A model of leaf optical properties spectra. *Remote Sensing of Environment, 34*(2), 75–91. https://doi.org/10.1016/0034-4257(90)90100-Z
- Jacquemoud, S., et al. (2009). PROSPECT + SAIL models: A review of use for vegetation characterization. *Remote Sensing of Environment, 113*, S56–S66. https://doi.org/10.1016/j.rse.2008.01.026
- Kokaly, R. F., et al. (2017). *USGS Spectral Library Version 7*. USGS Data Series 1035. https://doi.org/10.3133/ds1035; data https://doi.org/10.5066/F7RR1WDJ
- Meerdink, S. K., et al. (2019). The ECOSTRESS spectral library version 1.0. *Remote Sensing of Environment, 230*, 111196.
- PyProSAIL documentation: https://pyprosail.readthedocs.io/
- Py6S documentation: https://py6s.readthedocs.io/
- ESA Sentinel-2 spectral response functions: https://sentinels.copernicus.eu/
- Lopes, J. C., Oliveira, J. L., & Lopes, R. P. (2025). A comprehensive review of synthetic image generation methods in remote sensing. *International Journal of Remote Sensing*, 46(15), 5773–5801. https://doi.org/10.1080/01431161.2025.2527373
