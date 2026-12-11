---
name: terraforge-sensor-modeling
description: Design and review synthetic Earth-observation sensors and datasets, including optical, SAR, thermal, masks, metadata, labels, and provenance.
---

# Sensor and Observation Modeling

Keep latent physical state distinct from sensor observation. Specify band/channel definitions, units, spectral or measurement response assumptions, spatial/temporal resolution, noise, geometry, masks, missingness, and metadata.

For optical data, document reflectance conventions, bandpass approximations, illumination, atmosphere, clouds, and saturation assumptions. For SAR, document polarization, incidence angle, calibration convention, speckle, terrain effects, and whether values are amplitude, intensity, or sigma0/gamma0. For thermal, document radiance/temperature units, emissivity, atmospheric assumptions, and retrieval simplifications.

Use explicit maturity labels. Build deterministic synthetic fixtures with known latent truth, but do not claim sensor realism without calibration against authoritative sensor characteristics and independent data. Record provenance and parameter settings with every generated dataset.
