# Synth quick start

Install the base package and tests:

```bash
python -m pip install -e '.[test]'
```

Generate a deterministic multispectral scene:

```python
from terraforge.synth import SynthEngine

engine = SynthEngine(noise_std=0.003, cloud_probability=0.02)
scene = engine.generate_scene(size=64, seed=42, day_of_year=180)
print(scene.observation.shape)       # rows, columns, bands
print(scene.band_names)
print(scene.truth["land_cover"])     # independent class truth
print(scene.quality["valid_observation"])
```

Generate a time series with one fixed world and irregular acquisitions:

```python
series = engine.generate_time_series(
    acquisition_days=[65, 110, 178, 246, 315],
    size=64,
    seed=42,
)
```

Generate class-balanced fine-tuning candidates, reload them, and create leakage-safe group splits:

```python
from terraforge.synth import (
    generate_classification_augmentation, load_dataset, save_dataset, split_dataset,
)

dataset = generate_classification_augmentation(
    samples_per_class=100,
    patch_size=32,
    seed=2026,
    engine=engine,
)
save_dataset(dataset, "synthetic_training.npz")
reloaded = load_dataset("synthetic_training.npz")
splits = split_dataset(reloaded, train_fraction=0.7, val_fraction=0.15, seed=0)
# splits["train"], splits["val"], splits["test"] have disjoint group_ids.
# dataset.images: N x H x W x B
# dataset.labels: center-pixel class
# dataset.semantic_masks: per-pixel class truth
# dataset.valid_masks: observation-validity mask; use it during training

# Optional PyTorch bridge (PyTorch is not a core dependency):
torch_dataset = dataset.to_torch_dataset(include_masks=True)
# each item: image [B,H,W], class_label, valid_mask, semantic_mask
```

Optionally export a `SyntheticScene` observation cube to a multi-band `float32` GeoTIFF (requires the optional `geo` extra / `rasterio`):

```python
from terraforge.synth import export_geotiff

export_geotiff(scene, "synthetic_scene.tif", crs="EPSG:32610", origin=(0.0, 0.0))
```

Generate a classification augmentation dataset from the CLI:

```bash
terraforge synth-augment \
  --sensor sentinel2-nominal \
  --model reference \
  --samples-per-class 50 \
  --patch-size 32 \
  --noise-std 0.003 \
  --cloud-probability 0.02 \
  --solar-zenith 30.0 \
  --day-of-year 180 \
  --world-mode parcels \
  --seed 2026 \
  --output synthetic_training.npz
```

Supported `--sensor` choices are `generic`, `sentinel2-nominal`, `csv`, and `s2-xlsx` (with `--srf-path` and `--spacecraft S2A|S2B|S2C` for external SRFs). Pass `--world-mode parcels` for rectangular rotated/axis-aligned parcel mosaics (default `voronoi`) and `--model prosail-lut --lut-samples 64` to build a PyProSAIL LUT surrogate when `synth-physics` is installed.

To benchmark synthetic data against a local real scene NPZ (e.g. exported via `GeoDataEngine`, with zero downloads inside TERRAFORGE), run:

```bash
python examples/evaluate_synth_vs_real.py \
  --real-npz path/to/real_s2_chip.npz \
  --sensor sentinel2-nominal \
  --model reference
```

Run the scene engine with the PROSAIL canopy adapter (optional dependency):

```python
from terraforge.synth import ProSAILCanopy, SynthEngine

physical_engine = SynthEngine(canopy_model=ProSAILCanopy())
scene = physical_engine.generate_scene(size=64, seed=7)
```

PyProSAIL 1.1.x compiles its Fortran model and requires a Fortran compiler on many Linux installations; see its installation notes before installing.

Use a precomputed LUT as a fast canopy surrogate:

```python
from terraforge.synth import LUTCanopy, SynthEngine, build_lookup_table

lut = build_lookup_table(1024, seed=5)  # reference LUT; L0 maturity is preserved
fast_engine = SynthEngine(canopy_model=LUTCanopy(lut))
scene = fast_engine.generate_scene(size=64, seed=5)
```

For a physically stronger surrogate, build the LUT with `ProSAILCanopy()` after installing the optional dependency. The surrogate interpolates within that LUT's sampled parameter domain; it cannot exceed the fidelity of the underlying model or sampling coverage.

Generate a PROSAIL LUT (optional dependency):

```bash
python -m pip install -e '.[synth-physics]'
```

```python
from terraforge.synth import ProSAILCanopy, build_lookup_table

lut = build_lookup_table(2048, seed=5, model=ProSAILCanopy())
print(lut.spectra.shape, lut.parameters.keys(), lut.maturity)
```

Use a measured spectral library by converting it to tidy CSV with columns
`material,wavelength_nm,reflectance`, then:

```python
from terraforge.synth import SpectralLibrary
library = SpectralLibrary.from_csv(
    "measured_spectra.csv",
    source="USGS Spectral Library v7 / sample identifier",
    license="CC0 1.0",
)
```

The built-in spectra and generic sensor are demonstration priors only. For scientific use, supply measured spectra and the official SRF of the sensor being studied. See [scientific foundations](SYNTH_SCIENTIFIC_FOUNDATIONS.md).


## Sentinel-2 MSI profile (nominal and official SRFs)

For zero-dependency prototyping, use `sentinel2_nominal_profile()` (L0 Gaussian
approximation of the 13 MSI bands with 10/20/60 m native GSDs — **not** an
official flight SRF):

```python
from terraforge.synth import SynthEngine, sentinel2_nominal_profile

sensor = sentinel2_nominal_profile()  # or bands=["B02", "B03", "B04", "B08"]
scene = SynthEngine(sensor=sensor).generate_scene(size=64, seed=7)
```

Download the official Copernicus MSI SRF workbook (version 5.0) from the
[SentiWiki S2 document library](https://sentiwiki.copernicus.eu/web/s2-documents)
(file: `sentinel-2-spectral-response-functions-v5.xlsx`). Then install the
optional workbook reader and load the spacecraft-specific average SRFs:

```bash
pip install -e '.[synth-sensor,synth-physics]'
```

```python
from terraforge.synth import (
    ProSAILCanopy, SynthEngine, sentinel2_profile_from_xlsx,
)

sensor = sentinel2_profile_from_xlsx(
    "sentinel-2-spectral-response-functions-v5.xlsx",
    spacecraft="S2A",  # S2A, S2B, or S2C
    version="5.0",
)
engine = SynthEngine(sensor=sensor, canopy_model=ProSAILCanopy())
scene = engine.generate_scene(size=120, seed=7)
# 13 MSI bands, represented on a common 10 m grid.
# B05/B06/B07/B8A/B11/B12 are integrated at 20 m support;
# B01/B09/B10 are integrated at 60 m support before resampling.
```

The 20 m and 60 m bands are pixel-area averaged and then nearest-neighbour
resampled to the common 10 m grid. This represents nominal native GSD, not the
measured band-specific PSF/MTF or the complete L1C resampling chain. The output
is a research observation simulation, not an ESA Level-1C/Level-2A product.
The atmospheric path remains the explicitly marked simplified L0 model.

External real satellite downloads and imagery ingestion belong in `GeoDataEngine`;
TERRAFORGE remains data-independent and offline.
