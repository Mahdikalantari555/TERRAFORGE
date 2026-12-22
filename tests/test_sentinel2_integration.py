"""Opt-in integration tests against real PyProSAIL and official Copernicus SRFs.

Run with TERRAFORGE_S2_SRF_XLSX=/path/to/official-v5.xlsx after installing
the synth-physics and synth-sensor extras.
"""
import os
from pathlib import Path

import numpy as np
import pytest

from terraforge.synth import (
    LUTCanopy, ProSAILCanopy, SynthEngine, build_lookup_table,
    sentinel2_profile_from_xlsx, validate_scene, generate_classification_augmentation,
)
from terraforge.synth.physics import CanopyParameters
from terraforge.synth.spectral import _trapezoid


def _official_srf_path():
    value = os.environ.get("TERRAFORGE_S2_SRF_XLSX")
    if not value or not Path(value).is_file():
        pytest.skip("Set TERRAFORGE_S2_SRF_XLSX to the official Copernicus S2 SRF workbook")
    return Path(value)


def test_real_pyprosail_forward_spectrum():
    pytest.importorskip("pyprosail")
    model = ProSAILCanopy()
    wavelengths = np.arange(400.0, 2501.0, 5.0)
    spectrum = model.simulate(
        CanopyParameters(
            lai=3.0, cab=48.0, car=9.0, cw=0.02, cm=0.01,
            leaf_angle=55.0, soil_moisture=0.35,
            solar_zenith=28.0, view_zenith=8.0, relative_azimuth=35.0,
        ),
        wavelengths,
    )
    assert spectrum.shape == wavelengths.shape
    assert np.isfinite(spectrum).all()
    assert np.all((spectrum >= 0.0) & (spectrum <= 1.0))
    red = float(np.interp(665.0, wavelengths, spectrum))
    nir = float(np.interp(833.0, wavelengths, spectrum))
    assert nir > red
    assert (nir - red) / (nir + red) > 0.35


def test_official_copernicus_s2a_s2b_s2c_v5_srf_centres_and_native_gsd():
    path = _official_srf_path()
    expected = {
        "B01": (430, 455), "B02": (480, 505), "B03": (545, 575),
        "B04": (650, 680), "B05": (690, 720), "B06": (725, 755),
        "B07": (770, 795), "B08": (815, 850), "B8A": (850, 880),
        "B09": (925, 965), "B10": (1340, 1410), "B11": (1570, 1660),
        "B12": (2150, 2250),
    }
    for spacecraft in ("S2A", "S2B", "S2C"):
        profile = sentinel2_profile_from_xlsx(path, spacecraft=spacecraft, version="5.0")
        assert len(profile.bands) == 13
        assert profile.maturity.startswith("L1 official average SRF")
        for band in profile.bands:
            centre = _trapezoid(band.wavelengths_nm * band.response, band.wavelengths_nm) / _trapezoid(
                band.response, band.wavelengths_nm
            )
            low, high = expected[band.name]
            assert low <= centre <= high, (spacecraft, band.name, centre)
            assert np.isfinite(band.response).all()
            assert np.all(band.response >= 0)
        assert {b.spatial_resolution_m for b in profile.bands} == {10, 20, 60}


def test_real_prosail_lut_to_512px_sentinel2_scene_and_fewshot_augmentation():
    pytest.importorskip("pyprosail")
    path = _official_srf_path()
    sensor = sentinel2_profile_from_xlsx(path, spacecraft="S2A", version="5.0")
    physical_model = ProSAILCanopy()
    lut = build_lookup_table(
        48, seed=2026, model=physical_model,
        wavelengths_nm=np.arange(400.0, 2501.0, 10.0),
    )
    assert lut.spectra.shape == (48, 211)
    assert np.isfinite(lut.spectra).all()
    assert np.all((lut.spectra >= 0) & (lut.spectra <= 1))
    fast_canopy = LUTCanopy(lut, neighbors=4)
    engine = SynthEngine(
        sensor=sensor, canopy_model=fast_canopy,
        noise_std=0.003, cloud_probability=0.02,
    )
    scene = engine.generate_scene(size=512, seed=20261214, day_of_year=185)
    report = validate_scene(scene)
    assert report.passed, report.to_dict()
    assert scene.observation.shape == (512, 512, 13)
    assert scene.surface_reflectance.shape == (512, 512, 13)
    assert scene.truth["land_cover"].shape == (512, 512)
    assert np.isfinite(scene.observation[scene.quality["valid_observation"]]).all()
    assert np.isnan(scene.observation[scene.quality["cloud"]]).all()
    assert scene.metadata["sensor_profile"] == "sentinel2_s2a_msi"
    assert scene.metadata["band_native_resolution_m"]["B01"] == 60
    assert scene.metadata["band_native_resolution_m"]["B04"] == 10
    assert scene.metadata["band_native_resolution_m"]["B12"] == 20
    assert np.all(np.std(scene.observation[scene.quality["valid_observation"]], axis=0) > 0)


    fewshot = generate_classification_augmentation(
        samples_per_class=3, patch_size=32, seed=20261215, engine=engine
    )
    assert fewshot.images.shape == (15, 32, 32, 13)
    np.testing.assert_array_equal(np.bincount(fewshot.labels, minlength=5),
                                  np.full(5, 3))
    assert fewshot.semantic_masks.shape == (15, 32, 32)
    assert fewshot.valid_masks.shape == (15, 32, 32)

    torch = pytest.importorskip("torch")
    torch_dataset = fewshot.to_torch_dataset(include_masks=True)
    image, label, valid_mask, semantic_mask = torch_dataset[0]
    assert tuple(image.shape) == (13, 32, 32)
    assert label.dtype == torch.long and int(label) in range(5)
    assert tuple(valid_mask.shape) == (32, 32)
    assert tuple(semantic_mask.shape) == (32, 32)

    from torch import nn
    from torch.utils.data import DataLoader
    torch.manual_seed(7)
    model = nn.Sequential(
        nn.Conv2d(13, 16, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Linear(16, 5),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    batch_images, batch_labels, _, _ = next(iter(DataLoader(torch_dataset, batch_size=15)))
    before = model[-1].weight.detach().clone()
    loss = nn.functional.cross_entropy(model(batch_images), batch_labels)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
    assert torch.isfinite(loss)
    assert not torch.equal(before, model[-1].weight.detach())
