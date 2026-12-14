# Synth — Scientific Foundations, Model Registry, and ML Augmentation

This document records the scientific basis and the limits of the first executable Synth release. The package is a configurable research simulator, not a claim that arbitrary outputs are equivalent to a real satellite.

## 1. Generation graph

```text
Scenario + independent random streams
                 |
                 v
   Coherent land-cover / material world
                 |
                 v
   Latent properties (LAI, Cab, soil state)
                 |
                 v
   Spectral library + canopy model
                 |
                 v
   Surface reflectance spectrum
                 |
                 v
   Atmosphere approximation / adapter
                 |
                 v
   SRF integration -> spatial response -> noise/clouds
                 |
                 v
   Multiband observation + quality masks
                 |
                 +------> Independent class/state truth
                 |
                 v
   ML-ready chips + manifest + validation
```

The observation path is forward-only. Labels are taken from the world generator and latent variables, not inferred from the final image. Cloud and sensor noise therefore cannot change the underlying class or biophysical truth.

## 2. Radiative-transfer model strategy

### PROSPECT / SAIL / PROSAIL

PROSPECT models leaf optical properties from biochemical and structural parameters; SAIL models canopy bidirectional reflectance. Their combination (PROSAIL) is a widely used canopy reflectance model and has a substantial history in vegetation characterization and retrieval. The first adapter is `ProSAILCanopy`, backed by the optional PyProSAIL 1.1.x interface. It is intentionally not imported by the core package.

- Jacquemoud, S., & Baret, F. (1990). PROSPECT: A model of leaf optical properties spectra. *Remote Sensing of Environment, 34*(2), 75–91. https://doi.org/10.1016/0034-4257(90)90100-Z
- Jacquemoud, S., et al. (2009). PROSPECT + SAIL models: A review of use for vegetation characterization. *Remote Sensing of Environment, 113*, S56–S66. https://doi.org/10.1016/j.rse.2008.01.026

PyProSAIL is an LGPL Python interface to the Fortran implementation. Users should cite the scientific PROSAIL literature and PyProSAIL documentation when applicable. The adapter maturity is not automatically inherited from the underlying model; parameter ranges, soil assumptions, geometry and independent evaluation remain the user's responsibility.

### Explicit soil and atmosphere policy

The reference canopy model uses an explicit soil spectral curve and a Beer–Lambert canopy/soil mixture, but is marked L0. It is a transparent integration baseline, not a validated radiative-transfer solution. PyProSAIL currently uses its own soil assumptions in the wrapped model; its adapter does not pretend that an arbitrary measured soil spectrum is injected into SAIL.

The PyProSAIL 1.1.x adapter calls the actual `run(n,cab,car,cbrown,cw,cm,psoil,lai,hspot,tts,tto,psi,typelidf,lidfa,lidfb)` API, using Campbell LIDF (`typelidf=2`) and the numeric mean leaf angle. It passes relative azimuth directly as `psi`. It maps `psoil = 1 - soil_moisture`: `soil_moisture=0` is dry soil and `soil_moisture=1` is wet soil, while `psoil=0` denotes wet and `psoil=1` dry. The wrapper uses bundled dry/wet soil spectra and does not expose a soil-brightness multiplier or arbitrary measured soil endmembers. The separate `soil_brightness` field is therefore only active in the L0 reference canopy, not in this PyProSAIL adapter.

The current atmosphere is a simple transmittance-plus-path-reflectance approximation (L0). Py6S/6S remains a required next adapter for sensor-specific atmospheric radiative transfer: it supports wavelength/filter- and geometry-dependent calculations with atmospheric profiles, aerosol optical thickness and measured ground spectra. It is not silently approximated by the L0 pathway.

## 3. Spectral libraries and licensing

The package supports tidy CSV spectra with `material,wavelength_nm,reflectance` columns. The input file, material identity, and license are retained in each curve. It does not redistribute third-party spectral files by default.

Recommended sources:
- **USGS Spectral Library v7:** measured laboratory, field and airborne spectra for minerals, soils, vegetation and man-made materials. The USGS data release is CC0 1.0; cite Kokaly et al. (2017), USGS Data Series 1035, DOI: https://doi.org/10.3133/ds1035 and data DOI https://doi.org/10.5066/F7RR1WDJ.
- **ECOSTRESS Spectral Library v1:** more than 3,400 natural and man-made spectra, including vegetation and non-photosynthetic vegetation. Review its stated rights and citation requirements before redistribution; do not assume the same license as USGS.
- User-supplied field/laboratory spectra are preferred when the target ecosystem or sensor domain is specific.

The built-in `procedural_reference` library is a parameterized teaching prior (L0), not measured spectral data. It exists for deterministic smoke tests and demonstration only. For research augmentation, replace it with a documented measured library and report the library version, source, preprocessing and license.

## 4. Sensor response and spatial support

A sensor profile contains per-band wavelength/response arrays. The generator integrates the high-resolution spectrum against each SRF; it does not select the nearest wavelength or use nominal band centers as a substitute for SRFs.

The default `generic_broadband` profile uses Gaussian approximations and is L0. It is not a Sentinel-2, Landsat, EnMAP or other flight-sensor profile. `sentinel2_profile_from_xlsx` reads the official Copernicus MSI SRF workbook (average detector responses for S2A/S2B/S2C), including all 13 bands and nominal 10/20/60 m native GSD. Use the exact workbook version required by the product processing baseline; version 5.0 was released in August 2026 and is associated with PB 05.13. The profile does not include detector-level SRF variability. A sensor claim also requires the correct radiometric convention, measured spatial response, processing level and independent comparison.

A 3x3 normalized kernel approximates spatial blur; optional block averaging represents coarser pixel support. For Sentinel-2, bands are integrated at their nominal native GSD (10/20/60 m) and the 20/60 m bands are area-averaged then nearest-neighbour resampled to the common 10 m grid. This is a GSD-aware reference, not the official L1C resampling chain or a measured band-specific PSF/MTF. Ground-truth masks are aggregated with a majority rule rather than interpolated as continuous values.

## 5. Lookup tables and hybrid learning

`build_lookup_table` samples the declared parameter space using a reproducible Latin-hypercube design. Each row stores physical parameters and the resulting spectrum, along with model name/version, maturity and seed. The same interface can be run with the L0 reference canopy or optional PROSAIL adapter. `LUTCanopy` is a k-nearest-neighbour spectral surrogate for high-throughput scene generation; its maturity is inherited from the source LUT and its interpolation domain is bounded by the LUT coverage.

LUTs support:
- controlled coverage of plausible parameter space;
- training/benchmarking retrieval algorithms and emulators;
- sensitivity analysis and parameter identifiability studies;
- rare-condition oversampling when the sampling distribution is explicitly recorded.

LUT density is not evidence of physical accuracy. Bounds and priors must be justified for the biome, species, season, soil and acquisition geometry.

## 6. Few-shot classification augmentation

`generate_classification_augmentation` produces balanced image chips, center-pixel class labels, per-pixel semantic masks, per-pixel observation-validity masks and independent sample group IDs. Each sample is a separately seeded scene realization. This supports:
- class-balanced augmentation;
- rare-class oversampling;
- controlled spectral/atmospheric/noise domain randomization;
- few-shot fine-tuning experiments with limited real labels.

Recommended evaluation protocol:
1. Establish a real-only baseline using spatially and temporally independent train/validation/test data.
2. Fine-tune the same model with real training data plus synthetic augmentation at several synthetic:real ratios (e.g. 0.25x, 0.5x, 1x, 2x).
3. Keep the real validation and test sets unchanged and fully independent of the simulator's parameter fitting.
4. Report per-class F1, macro-F1, balanced accuracy, calibration, and confidence intervals across multiple seeds.
5. Ablate the synthetic physics/model maturity, spectral library, SRF, atmosphere, noise and class-prior settings.
6. Compare against conventional geometric/spectral augmentation and class-weighted sampling.
7. Reject augmentation settings that improve synthetic validation but degrade real held-out performance.

Synthetic data must never be placed in the real test set. Synthetic samples are additional training examples, not independent evidence of real-world accuracy. Use scenario-level splits; never split adjacent chips from the same synthetic scene across train and test.

## 7. Model maturity register

| Component | Current implementation | Maturity | What is not claimed |
|---|---|---:|---|
| Procedural land-cover world | Voronoi regions with five material classes | L0 | Geostatistically calibrated landscape |
| Built-in spectral curves | Parametric priors | L0 | Measured library spectra |
| CSV spectral library | Import and provenance retention | L1 software contract | Automatic harmonization of every library format |
| Reference canopy | Beer–Lambert canopy/soil mixture | L0 | PROSAIL equivalence |
| PyProSAIL adapter | Optional PROSPECT+SAIL call | L1 adapter | Empirical sensor calibration |
| Generic SRFs | Gaussian band responses | L0 | Flight-sensor SRFs |
| Sentinel-2 MSI SRFs | Official S2A/B/C average SRF workbook import; 13 bands | L1 sensor spectral contract | Detector-level variability / flight-calibrated end-to-end response |
| Atmosphere | Transmittance/path-radiance approximation | L0 | 6S atmospheric transfer |
| Spatial response | Normalized 3x3 blur + optional block mean | L0 | Instrument-specific measured PSF |
| LUT | Latin-hypercube sampler | L1 software contract | Calibrated priors |
| Classification chips | Balanced labels and semantic/validity masks | L1 data contract | Accuracy improvement on real imagery |

## 8. Next scientific gates

- Add detector-level official sensor SRFs with exact spacecraft/detector/version provenance.
- Add a Py6S adapter and atmosphere-aware radiance/reflectance pathways.
- Add measured soil/vegetation endmember mixing with documented spatial support.
- Add PCSE/WOFOST process adapters for temporally coherent crop dynamics.
- Add independently validated PSF/MTF and noise profiles.
- Add Zarr/COG package export and STAC-compatible metadata.
- Add benchmark runners that compare real-only, conventional augmentation and real+synthetic fine-tuning.
- Add held-out real data validation before any model is upgraded beyond L1.
