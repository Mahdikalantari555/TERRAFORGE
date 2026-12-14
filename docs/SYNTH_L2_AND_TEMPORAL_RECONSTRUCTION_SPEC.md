# Synth Level-2 Products and Temporal Observation Reconstruction — Specification

**Status:** Design specification only; no implementation is included.
**Owner:** terraforge.synth
**Parent product:** TERRAFORGE
**Initial sensor target:** Sentinel-2 L2A-like multispectral optical products
**Execution policy:** deterministic, CPU-first; optional physical engines and storage backends.

## 1. Purpose and boundaries

This specification defines two connected but distinct capabilities:

1. Level-2 surface-reflectance product generation: transform a simulated or supplied Level-1-like optical observation into a documented Level-2 product, including atmospheric correction and quality layers.
2. Temporal reconstruction of cloud-obscured observations: estimate missing surface reflectance and/or latent surface state from clear observations before and after a cloudy acquisition, physical-process priors, and optional auxiliary data.

Level-2 processing estimates surface properties from an acquisition. Temporal reconstruction estimates an unobserved date using information across time. A reconstructed date must never be represented as an actually observed or officially processed satellite acquisition.

Synth remains a research simulator and processing laboratory. It must not claim ESA/Copernicus product equivalence until relevant algorithms, ancillary inputs, product conventions, and independent validation have been implemented.

## 2. Capability A — Level-2 surface-reflectance products

### 2.1 Product definition

The initial target is a Sentinel-2 L2A-like surface reflectance product, not an assertion that Synth emits an official SAFE product.

The product contract must distinguish:
- L1-like input: at-sensor radiance or top-of-atmosphere (TOA) reflectance, with acquisition geometry and radiometric metadata.
- L2 surface reflectance: estimated bottom-of-atmosphere (BOA) reflectance, with units, scale/offset, valid range, and processing lineage.
- Quality layers: cloud, cirrus, cloud shadow, snow/ice, water, saturation, defective pixels, and invalid/nodata masks where supported.
- Ancillary layers: aerosol optical thickness (AOT), water vapour, ozone, elevation/terrain context, and processing diagnostics when available.

Product level and radiometric quantity must be explicit. BOA reflectance must not be confused with TOA reflectance, radiance, or a normalized index.

### 2.2 Processing graph

~~~text
Latent surface + atmosphere + geometry
                 |
                 v
       Physical forward operator
                 |
                 v
       L1-like radiance / TOA
                 |
                 v
       Input validation & masks
                 |
                 v
       Atmospheric correction
        (6S / Py6S pathway)
                 |
        +--------+---------+
        |                  |
        v                  v
  BOA reflectance     Atmospheric state
        |             + diagnostics
        v
  Terrain / adjacency / BRDF corrections
  (only when selected and supported)
        |
        v
  Scaling, quantization, resampling, masks
        |
        v
  L2 product package + provenance + QA
~~~

Forward and inverse pathways must be separately configurable. Synthetic data can provide exact atmospheric and surface truth for controlled verification, but the inversion must not access latent truth unless a test explicitly declares it as an oracle.

### 2.3 Atmospheric correction requirements

The atmospheric-correction adapter must declare:
- engine and version (initial candidate: Py6S / 6S);
- atmospheric profile and source;
- aerosol model/type and AOT, including wavelength/reference convention;
- water-vapour and ozone inputs;
- solar/view geometry, acquisition date/time, and elevation;
- spectral response functions and wavelength integration convention;
- adjacency-effect treatment and whether it is omitted;
- output quantity, units, valid domain, numerical diagnostics, and failure conditions.

Support two explicit modes:

1. **Controlled/synthetic mode:** use known atmosphere parameters from the synthetic scenario to verify inversion and isolate algorithmic error.
2. **Estimation mode:** estimate or accept atmospheric parameters from declared ancillary inputs; report their source and uncertainty.

Do not silently substitute default atmospheric parameters when required inputs are absent. Defaults are allowed only when named in the run configuration and propagated into product metadata.

The first implementation may omit adjacency correction, BRDF normalization, and terrain correction, but must mark each as applied, disabled, or unsupported. A simple multiplicative haze adjustment must not be called a complete atmospheric correction.

### 2.4 Sensor and spatial consistency

- Reuse the existing sensor-profile and official-SRF abstractions.
- Integrate each band using its declared SRF and wavelength convention.
- Preserve native band support and grid-alignment metadata. Any common-grid output must record the resampling kernel and source/target resolution.
- Do not interpret nearest-neighbour upsampling as restoration of native spatial detail.
- Keep PSF/MTF, adjacency, and resampling limitations visible in the product card.
- Support sensor-specific configuration without hard-coding Sentinel-2 assumptions into generic L2 contracts.

### 2.5 L2 product package

A product package should contain:

~~~text
L2-product/
  manifest.json
  product-card.md
  reflectance/
    BOA bands
  quality/
    cloud, shadow, snow, water, saturation, validity
  ancillary/
    AOT, water_vapour, ozone, elevation (when available)
  diagnostics/
    atmospheric parameters, residuals, warnings
  provenance/
    processing graph, input checksums, model versions
  validation/
    reference comparisons and uncertainty summaries
~~~

Required metadata includes sensor/profile and SRF version, acquisition timestamp, CRS/grid transform, band names and units, scale/offset, nodata semantics, processing level, atmospheric inputs, correction options, software versions, seed/scenario when synthetic, and maturity/evidence level.

GeoTIFF/COG is the primary raster-export target; Zarr is suitable for multi-date/chunked experiments. SAFE compatibility may be considered later, but must not be implied by a folder that merely resembles SAFE.

### 2.6 L2 verification and validation

Software and numerical checks:
- TOA/BOA unit, range, scale/offset, band-order, and nodata checks;
- deterministic repeatability and serialization round-trip;
- forward-then-inverse closure under known synthetic atmosphere;
- sensitivity to AOT, water vapour, ozone, geometry, and spectral-response perturbations;
- residual maps and per-band error summaries;
- behavior near saturation, low signal, and invalid atmospheric inputs.

Empirical checks:
- compare against independent real L1C/L2A pairs over matching acquisitions and regions;
- separate calibration from held-out evaluation;
- report per-band bias, MAE/RMSE, robust quantiles, spectral-angle error, and spatial residual structure;
- stratify by land cover, aerosol regime, brightness, and viewing/illumination geometry where data permit.

Synthetic closure is verification, not proof of real-scene atmospheric-correction accuracy. A product can be called L2A-like until independent evidence supports a narrower sensor-/region-specific claim.

## 3. Capability B — Temporal reconstruction of cloud-obscured observations

### 3.1 Problem statement

Clouds and cloud shadows create missing or contaminated optical observations. The goal is to estimate what the surface reflectance and/or selected physical variables could have been at the obscured acquisition time, using:
- valid clear observations before and after the gap;
- the temporal trajectory of latent surface processes;
- physical or semi-physical simulators as priors/constraints;
- optional weather, illumination, SAR, thermal, or other auxiliary observations.

This is temporal reconstruction, not recovery of a uniquely knowable image. For a fully obscured date, multiple surface states may be consistent with available data. Every estimate must therefore carry uncertainty and evidence provenance.

### 3.2 Separate estimation targets

The API and outputs must distinguish three targets:

1. **BOA reflectance reconstruction:** estimate per-band surface reflectance at the missing date. This is the closest target to filling an optical time-series gap.
2. **Latent-state reconstruction:** estimate variables such as LAI, canopy water content, chlorophyll, phenological stage, biomass proxy, or soil state; then pass the estimated state through the observation operator to obtain a model-consistent reflectance estimate.
3. **Derived-product reconstruction:** estimate an index or downstream variable (for example NDVI or a vegetation indicator) directly. This must not be mislabeled as reconstructed multispectral reflectance.

The preferred scientific pathway is latent-state estimation followed by the observation operator, with direct reflectance methods retained as baselines. If the physical state is underdetermined, the output should say so rather than fabricate detail.

### 3.3 Reconstruction architecture

~~~text
Clear observations (t0, t1, ... tn)
       |             |
       v             v
  Quality control  Temporal alignment
       |             |
       +------v------+
              |
     State / trajectory estimator
       ^      |        ^
       |      |        |
  Process   Weather   Optional auxiliary
  simulator forcing   observations
       |      |        |
       +------v--------+
              |
     Posterior state at target date
              |
       +------+------+
       |             |
       v             v
  Observation     Uncertainty
  operator        estimation
       |             |
       +------v------+
       Reconstructed product
       + observed / estimated masks
       + provenance and diagnostics
~~~

The system should support:
- **Smoothing:** use observations before and after the target date; preferred for retrospective gap filling.
- **Filtering/nowcasting:** use only observations available up to the target date; label separately.
- **Forecasting:** extrapolate beyond the last clear observation; this is not gap filling and must have a separate product status.

### 3.4 Estimator strategy

Use a staged, benchmark-driven design rather than selecting a complex neural model by default.

**Required baselines:**
- nearest valid observation / persistence;
- linear interpolation in time;
- robust seasonal or phenology-aware interpolation;
- Whittaker or harmonic smoothing where assumptions are met;
- a state-space/Kalman smoother baseline.

**Physics-guided pathway:**
- define a compact latent state and process transition model;
- use clear-date BOA reflectance as observations through the sensor/reflectance operator;
- assimilate observations with explicit observation-error and process-error models;
- support parameter ensembles or an approximate posterior;
- optionally use a learned residual model only after the physical baseline is evaluated.

The physical model must be treated as a prior or constraint, not as ground truth. If its crop, biome, climate, or management assumptions do not match the scene, uncertainty should increase and the model should be allowed to abstain.

### 3.5 Cloud and quality-mask semantics

- Use separate masks for cloud, cirrus, cloud shadow, haze, snow, saturation, invalid data, and domain exclusion.
- Preserve original observed values and masks unchanged.
- Distinguish missing from contaminated observations; partial contamination may be down-weighted only under a declared error model.
- Do not train or score reconstruction against cloudy pixels as if they were valid reference observations.
- Record cloud-mask source and version. Synthetic cloud masks must be independently controlled from latent surface state.
- Reconstruction must not cross field, object, or domain boundaries without an explicit spatial model.

### 3.6 Gap-length and observability policy

The output must include gap duration, temporal distance to nearest clear observations, number of usable observations on each side, and auxiliary-data availability.

Confidence must degrade as gap length grows, clear observations become one-sided, or the process becomes weakly observable. The estimator must support configurable maximum-gap policies and an **abstain / low-confidence** outcome. Do not promise universal reconstruction for arbitrarily long cloud gaps.

The manifest must record whether the target date is bracketed by clear observations. A one-sided estimate is filtering/forecasting, not two-sided smoothing.

### 3.7 Output contract

For every target date, preserve:
- original observations;
- reconstructed reflectance bands or explicitly named state estimates;
- source/status mask with at least observed, reconstructed, invalid, and outside-domain classes;
- per-band uncertainty or interval where supported;
- confidence/quality summary and gap diagnostics;
- estimator name/version and configuration;
- input acquisition identifiers and quality masks;
- process/physics model versions and maturity;
- auxiliary data and forcing provenance;
- all transformations and checksums.

Never overwrite clear observed pixels by default. If a blended output is offered, preserve the original layer and document the blending rule. Keep reconstructed values distinguishable in all exports and visualizations.

## 4. Synthetic experiments and evaluation protocol

Synth's key advantage is that it can create a complete latent trajectory and then hide selected observations behind controlled clouds. This enables exact, date-specific reference data for reconstruction experiments.

Required experiment design:
1. Generate a coherent multi-date latent trajectory and sensor observations.
2. Generate realistic cloud/shadow masks independently of the surface truth, with controllable spatial and temporal persistence.
3. Retain the clear reference observation and latent state before masking.
4. Apply each reconstruction method using only the information it is allowed to see.
5. Compare reconstructed outputs with the withheld clear observation and independent latent state.
6. Repeat across seeds, gap lengths, cloud fractions, land-cover/crop types, phenological phases, and stress/disturbance events.

Prevent leakage: the estimator must not access the hidden target-date observation, target-date latent truth, future forcing unavailable under the selected mode, or scenario identifiers that reveal the answer. Use held-out worlds/scenarios and time blocks, not random neighboring pixels alone.

### 4.1 Metrics

For reflectance:
- per-band bias, MAE/RMSE, robust absolute-error quantiles;
- spectral angle and spectral-shape error;
- NDVI and other index bias as secondary metrics;
- spatial structure and edge/field-boundary preservation.

For latent state:
- variable-specific error with units;
- trajectory timing/phase error;
- event/stress detection preservation;
- physically meaningful range violations and process residuals.

For uncertainty:
- interval coverage and width;
- calibration/reliability;
- error versus predicted uncertainty;
- selective risk when low-confidence estimates are rejected.

Report metrics by gap length, cloud fraction, phenological phase, land-cover type, and whether the target is bracketed. SSIM/PSNR may be supplementary only; they cannot establish physical or temporal validity.

### 4.2 Real-data validation

Synthetic evaluation is necessary but insufficient. Real evaluation should use independent clear acquisitions artificially masked to create known reference gaps, then compare reconstructed estimates to withheld clear pixels. Also assess naturally cloudy sequences, but do not claim pixel-level accuracy where no clear reference exists.

Use geographically and temporally held-out scenes/fields. Keep the same real test acquisitions across baselines. Report performance separately for interpolation, long gaps, one-sided gaps, and abrupt events.

## 5. Integration with TERRAFORGE

- **ObservationForge:** owns sensor profiles, atmospheric/reflectance operators, acquisition geometry, and quality semantics.
- **ProcessForge:** owns latent-state evolution, forcing, and state-space transition interfaces.
- **DataForge:** owns multi-date products, masks, uncertainty layers, and exports.
- **ExperimentForge:** owns reproducible masking experiments, sweeps, and run manifests.
- **EvidenceForge:** owns closure tests, reconstruction benchmarks, and real-data evaluation.
- **Synth:** composes these services and supplies remote-sensing-specific profiles, recipes, and contracts.

Do not create a parallel time-series engine, raster storage system, or generic dataset framework inside Synth.

## 6. Proposed delivery phases (specification only)

| Phase | Deliverable | Exit criteria |
|---|---|---|
| L2-0 | Product and processing contracts | Versioned L1/L2 quantity, metadata, mask, and provenance schemas |
| L2-1 | Synthetic atmospheric forward/inverse loop | Deterministic closure tests and sensitivity diagnostics |
| L2-2 | Py6S-based atmospheric adapter | Optional dependency, explicit ancillary inputs, CPU tests |
| L2-3 | L2 raster package | BOA bands, QA, metadata, GeoTIFF/COG export |
| TR-0 | Reconstruction contracts and masking benchmark | Leakage-safe synthetic gap benchmark with clear reference |
| TR-1 | Temporal baselines | Persistence, linear, seasonal/Whittaker, and Kalman smoother |
| TR-2 | Process-guided smoother | Latent-state assimilation and uncertainty-aware outputs |
| TR-3 | Real-data benchmark | Held-out clear Sentinel-2 sequences with controlled masking |
| TR-4 | Optional learned residual | Only if it improves held-out performance and calibration over baselines |

These are proposed phases, not implementation commitments or completion claims. Each phase must be independently useful, CPU-capable where practical, tested, and documented.

## 7. Non-goals and scientific safeguards

- Reproducing every internal detail of the official Sen2Cor processor in the first L2 milestone.
- Claiming official ESA SAFE/L2A compatibility without product-format and algorithm conformance.
- Treating cloud-gap estimates as observations or ground truth.
- Reconstructing arbitrary long gaps without uncertainty or abstention.
- Replacing real validation with synthetic closure tests.
- Training a neural inpainting model before strong temporal and state-space baselines exist.
- Using target-date latent truth or withheld clear imagery during inference.
- Treating a plausible-looking image as evidence of correct surface reflectance or phenology.

## 8. Acceptance criteria for this specification

This document is satisfied as a design artifact when the implementation plan, public contracts, and benchmark protocol can be derived without ambiguity. No Python implementation, dependency, generated product, or performance claim is part of this commit.
