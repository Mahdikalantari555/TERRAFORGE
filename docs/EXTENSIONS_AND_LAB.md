# TERRAFORGE — Extension Ecosystem and Interactive Laboratory

## 1. Extension philosophy

The core library should stay small and dependable. Specialized capabilities belong in optional modules or separately installable extensions when their dependencies, maintenance burden, or scientific scope differ from the core.

## 2. Extension categories

Potential extension families:
- `terraforge-geo`: CRS, raster/vector adapters, reprojection, GeoTIFF/COG, STAC, GeoParquet.
- `terraforge-hydro`: hydrology and catchment processes.
- `terraforge-eco`: vegetation, phenology, soil and ecosystem models.
- `terraforge-eo`: optical, SAR, thermal and other observation operators.
- `terraforge-ml`: optional PyTorch/JAX generators and surrogates.
- `terraforge-viz`: maps, plots, animations and reports.
- `terraforge-lab`: interactive desktop/web research interface.

Names are proposals; package boundaries should be driven by stable contracts and real maintenance needs.

## 3. Extension contract

An extension should declare:
- compatible TERRAFORGE API range;
- dependencies and optional extras;
- registered process, builder, sensor, metric, or exporter types;
- configuration schema and version;
- scientific maturity and validation evidence;
- licensing and data/model provenance;
- CPU/GPU and resource requirements.

Extensions must not silently alter global behavior or register ambiguous names.

## 4. Interactive laboratory

The long-term lab should make the library discoverable, not hide its mechanics. Core panels may include:
- world and layer explorer;
- time-series and event timeline;
- process graph and dependency inspector;
- parameter editor with valid ranges and units;
- scenario and counterfactual comparison;
- observation and truth side-by-side;
- run queue, logs, checkpoints, and diagnostics;
- benchmark and report viewer;
- manifest import/export.

A user must be able to export a manifest and reproduce a UI-created experiment through the CLI or Python API.

## 5. Visualization policy

Visualizations should show units, color scales, masks, time, and data provenance. Distinguish latent truth from noisy observations. Avoid misleading automatic rescaling when comparing scenarios. Make uncertainty and invalid regions visible.

## 6. Collaboration and sharing

Future workflows may support shareable manifests, benchmark packages, and reproducible reports. Remote execution and hosted collaboration are not core requirements. No cloud service should be required for local experimentation.

## 7. Security and trust

Extensions are executable code. Documentation should explain installation and trust boundaries. Dataset loaders should validate paths, sizes, schemas, and archive contents. Do not execute arbitrary code from scenario manifests.
