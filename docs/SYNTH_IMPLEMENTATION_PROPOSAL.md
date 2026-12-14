# Synth Module — Architecture Proposal and Implementation Plan

**Status:** Architecture approved by the user; implementation in progress  
**Target repository:** `Mahdikalantari555/TERRAFORGE`  
**Branch:** `design/synth-module-spec`  
**Decision:** integrated Synth scope and phased implementation sequence approved; implementation proceeds in evidence-gated phases

## 1. Executive proposal

Integrate the full capability set from the TerraSynth brief into TERRAFORGE as one module named **Synth** (`terraforge.synth`). TERRAFORGE remains the only product, repository, package, release process, and roadmap.

Do not create a TerraSynth repository, top-level product, parallel roadmap, or duplicated simulation/data infrastructure. Synth is a vertical workflow module that composes the existing WorldFoundry, ProcessForge, ObservationForge, DataForge, ExperimentForge, EvidenceForge, and NativeForge capabilities.

The first operational workflow is multispectral optical remote sensing. The first executable scene recipe is a generic land-cover mosaic; agriculture is the first detailed process domain. Other domains remain possible through shared contracts. Hyperspectral, SAR, and thermal are future extension points, not first-release operational simulators.

## 2. Why this is the recommended architecture

The existing TERRAFORGE architecture already separates latent world state, process evolution, observation, dataset/provenance, and evidence. Rebuilding those responsibilities inside a second framework would create duplicate contracts and incompatible execution paths.

The missing work is primarily scientific depth and end-to-end integration:
- the existing agricultural and multispectral baselines are transparent toy models; the Synth vertical slice adds explicit adapters and observation stages without retroactively validating those baselines;
- terrain, irregular parcels, and soil heterogeneity are not yet implemented;
- PROSAIL adapter and a reference soil/canopy model now exist; a complete atmosphere adapter and measured soil integration remain open;
- SRF integration and a generic spatial response now exist; official sensor SRFs and measured PSF/MTF profiles remain open;
- full remote-sensing dataset packaging and independent multi-scale truth need implementation;
- sensor-specific and synthetic-to-real validation remain future work.

Synth should own the domain-specific composition and adapters while shared platform modules own generic infrastructure.

## 3. Scope commitments

### Included in the target capability
- Procedural synthetic Earth/world construction: terrain, fields/parcels, soil, vegetation, and spatial patterns.
- Dynamic hidden states: LAI, biomass, VWC, soil water, phenology, stress, and required environmental variables.
- Physical observation path: canopy RT, soil reflectance, illumination/view geometry, and atmospheric effects.
- Multispectral sensor simulation: SRFs, band integration, PSF/pixel footprint, resampling, noise, quantization, acquisition geometry, cloud/shadow/quality masks, and missing observations.
- Multi-date datasets, metadata, provenance, and GeoTIFF/Zarr exports.
- Independent ground truth at pixel/cell, field/object, event, and time/trajectory supports, with uncertainty and provenance.
- Scientific validation, benchmark protocols, sensitivity/uncertainty analysis, and synthetic-to-real transfer evaluation.
- CPU-first reference execution; optional Rust optimization after profiling.
- Extensible adapters for future physics, sensors, domains, and modalities.

### First implementation boundary
- Multispectral optical only.
- Generic land-cover scene recipe first; agriculture remains the first detailed process-domain recipe.
- PROSAIL first canopy RT adapter.
- Soil reflectance as an explicit model/input.
- Py6S as a later optional atmospheric adapter after the first canopy-to-band vertical slice.
- WOFOST/PCSE as crop-dynamics adapter candidates; any interim internal growth process remains explicitly reference-grade.
- SCOPE and LESS later as optional engines.
- Hyperspectral/SAR/thermal contracts may be prepared, but no operational output claim.

### Not included in first implementation
- A new standalone TerraSynth product or repository.
- Rewriting existing shared platform engines inside Synth.
- Mandatory GPU, cloud, commercial data, or network access.
- Unvalidated claims of Sentinel-2/Landsat equivalence.
- A learned generator replacing the physical reference pipeline.

## 4. Proposed implementation phases and gates

Each phase is a vertical slice with runnable example, tests, documentation, provenance, and a release note. Later phases may overlap only when their contracts are stable.

### Phase S0 — Scientific contracts and executable scenario specification
**Deliverables**
- Versioned Synth scenario schema and unit/time/spatial conventions.
- Hidden-state variable registry and truth/observation separation.
- Named random-stream policy and reproducibility rules.
- Adapter protocols and model maturity/evidence metadata.
- A small manifest describing the complete agricultural multispectral experiment.

**Exit gate**
- Schema validation tests, unit/shape/time contract tests, deterministic manifest round-trip, and architecture review.
- No physics or sensor fidelity claims at this phase.

### Phase S1 — Procedural agricultural world
**Deliverables**
- Terrain/elevation and spatially heterogeneous soil fields.
- Irregular parcels, field IDs, management zones, and independent field calendars.
- Vegetation initialization and controllable spatial/fractal patterns.
- World manifest and raster/vector exports.

**Exit gate**
- Seed reproducibility; geometry/raster alignment; field-boundary and area checks; spatial-statistics diagnostics; CPU smoke benchmark.

### Phase S2 — Dynamic physical state
**Deliverables**
- Daily state trajectory and acquisition-date snapshots.
- LAI, biomass, VWC, soil water, phenology, and stress contracts.
- WOFOST/PCSE adapter spike and a transparent fallback/reference process for tests.
- Weather/forcing and management/event support.

**Exit gate**
- Dimensional checks, numerical/stability diagnostics, independent field calendars, trajectory continuity, and no hidden truth derived from observations.
- Crop-model adapter maturity is reported honestly.

### Phase S3 — Physical multispectral observation
**Deliverables**
- PROSAIL adapter with explicit parameter mapping and validity checks.
- Soil reflectance operator and canopy/soil mixture semantics.
- Multispectral band SRFs and integration.
- Acquisition geometry and a documented surface-reflectance or TOA pathway.
- PSF, pixel footprint, resampling, noise, quantization, clouds/shadows, and missingness.

**Exit gate**
- Reference-case spectral tests; SRF integration tests; radiometric bounds/units; spatial-support tests; quality-mask tests; deterministic sensor noise.
- Sensor presets remain “inspired by” until independently validated.

### Phase S4 — Dataset, truth, and validation factory
**Deliverables**
- Multi-date dataset package and dataset card.
- Zarr and GeoTIFF/COG optional exports.
- Multi-scale truth, event history, uncertainty, and provenance.
- Spatial/temporal/scenario-held-out splits and leakage checks.
- Physical, spectral, spatial, temporal, distributional, and task-based metrics.

**Exit gate**
- Export/import round trips; truth-observation separation; mask semantics; split reproducibility; checksums; benchmark report with multiple seeds and uncertainty intervals.

### Phase S5 — Independent evaluation and extensibility
**Deliverables**
- Independent comparison against suitable reference spectra/measurements and real multispectral acquisitions.
- Synthetic-to-real experiments on held-out data.
- Sensitivity and uncertainty studies.
- SCOPE/LESS adapter evaluations where justified.
- Stable extension guide for new worlds, physics, and sensors.

**Exit gate**
- Reproducible validation report; limitations and model maturity by component; no unsupported “realistic satellite” or operational-equivalence claims.

## 5. Initial experiment proposal

Suggested benchmark target (not a hard system limit):
- 200 variable-size synthetic fields;
- three years of daily hidden-state simulation;
- independent field growth calendars;
- irregular multispectral acquisition schedule;
- four initial bands (Blue, Green, Red, NIR);
- ground truth for LAI, biomass, VWC, phenology, and stress;
- CPU-first execution and Zarr output.

CI should run a smaller smoke fixture; the full target is a reproducible developer benchmark. Memory estimates and chunk sizes must be measured before fixing the default scale.

## 6. Proposed repository/document changes

The documentation-first change set should:
1. add `docs/SYNTH_MODULE_SPECIFICATION.md`;
2. add this proposal and phase gates;
3. update `docs/ARCHITECTURE.md` to define Synth as an integrated vertical module;
4. update `ROADMAP.md` with the proposed Synth phases and explicit status;
5. link the documents from `README.md`.

This section records the original documentation-first proposal. The implementation is now tracked in the Synth package, tests, example, CLI and optional dependency extra.

## 7. Main risks and mitigations

| Risk | Mitigation |
|---|---|
| Scope becomes too large | Vertical slices and explicit phase exit gates |
| Toy processes are mistaken for physical models | Per-model maturity, assumptions, and evidence |
| Inverse crime / label leakage | Ground truth emitted from latent state before observation |
| False sensor fidelity claims | SRF/radiometry/geometry validation before sensor-equivalence claims |
| Pixel truth misrepresents sensor footprint | Explicit spatial support and aggregation operators |
| Daily multi-year state exhausts memory | Chunking, snapshots/checkpoints, and measured memory budgets |
| External packages break core installation | Lazy optional adapters and dependency extras |
| Agriculture leaks into generic platform contracts | Agriculture-specific recipes stay inside Synth; shared contracts remain domain-neutral |

## 8. Architecture decisions accepted

The user approved the integrated Synth direction and requested implementation. The accepted decisions are:
1. One product/repository: TERRAFORGE only.
2. One new module: `terraforge.synth`; no standalone TerraSynth.
3. Synth composes existing platform engines instead of duplicating them.
4. Multispectral optical is the first operational modality.
5. A generic land-cover mosaic is the first executable world; agriculture is the first detailed process world, not the platform's only domain.
6. PROSAIL is the first canopy RT adapter; crop and atmospheric adapters are staged.
7. Full capability is the target, but delivery is phased and evidence-gated.

Implementation proceeds phase by phase. The first executable slice now includes generic multispectral scene generation, spectral-library/SRF ingestion, a reference canopy model, an optional PyProSAIL adapter, LUT sampling, classification augmentation, time-series phenology envelopes, and contract validation. This is not completion of the full target: Py6S, crop-process coupling, WOFOST/PCSE, measured sensor PSFs, large-scale Zarr/COG packaging, and independent synthetic-to-real benchmarks remain gated work. No placeholder is counted as a completed capability.


## 9. Current implementation evidence (first vertical slice)

Implemented in `terraforge.synth`: deterministic random streams for world/state/atmosphere/noise/cloud; spatially coherent five-class land-cover scenes and low-frequency terrain; spectral-library and generic SRF CSV ingestion; SRF-weighted band integration, generic spatial response, atmosphere/noise/cloud effects; reference canopy model (L0) and optional PyProSAIL adapter; Latin-hypercube LUT generation with model maturity metadata; balanced classification chips, semantic labels, validity masks, NPZ export, and an optional lazy-import PyTorch dataset adapter; time-series scenes with a fixed world and reference seasonal LAI envelope; and contract-level scene validation.

The executable slice is intentionally honest about maturity: built-in spectra, reference canopy, generic sensor, terrain illumination and atmosphere are L0. PyProSAIL is an L1 adapter until independently checked against reference spectra/measurements. Passing unit tests proves software contracts, not empirical sensor fidelity.
