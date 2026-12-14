import json
import numpy as np
import pytest

from terraforge.synth import (
    LUTCanopy, ProSAILCanopy, SensorBand, SensorProfile, SpectralCurve, SpectralLibrary, build_lookup_table,
    generate_classification_augmentation, generic_multispectral_profile,
    save_dataset, sensor_profile_from_csv, sentinel2_profile_from_xlsx,
    SynthEngine, validate_scene,
)
from terraforge.synth.physics import CanopyParameters, ReferenceCanopy


def test_scene_is_reproducible_and_truth_is_independent_of_sensor_noise():
    a = SynthEngine(noise_std=0.0, cloud_probability=0.0).generate_scene(size=24, seed=7)
    b = SynthEngine(noise_std=0.02, cloud_probability=0.0).generate_scene(size=24, seed=7)
    np.testing.assert_array_equal(a.truth["land_cover"], b.truth["land_cover"])
    np.testing.assert_array_equal(a.truth["lai"], b.truth["lai"])
    assert not np.array_equal(a.observation, b.observation)
    assert a.observation.shape == (24, 24, 4)
    assert np.isfinite(a.observation).all()


def test_scene_clouds_do_not_change_ground_truth():
    cloudy = SynthEngine(cloud_probability=.3).generate_scene(size=32, seed=11)
    clear = SynthEngine(cloud_probability=0).generate_scene(size=32, seed=11)
    np.testing.assert_array_equal(cloudy.truth["land_cover"], clear.truth["land_cover"])
    np.testing.assert_array_equal(cloudy.truth["lai"], clear.truth["lai"])
    assert np.array_equal(cloudy.quality["valid_observation"], ~cloudy.quality["cloud"])
    assert np.isnan(cloudy.observation[cloudy.quality["cloud"]]).all()


def test_time_series_keeps_world_and_changes_phenology():
    engine = SynthEngine(cloud_probability=0)
    early, peak, late = engine.generate_time_series(
        acquisition_days=[60, 180, 330], size=24, seed=3)
    np.testing.assert_array_equal(early.truth["land_cover"], peak.truth["land_cover"])
    np.testing.assert_array_equal(peak.truth["land_cover"], late.truth["land_cover"])
    assert peak.truth["lai"].mean() > early.truth["lai"].mean()
    assert peak.truth["lai"].mean() > late.truth["lai"].mean()


def test_srf_integration_constant_spectrum():
    from terraforge.synth.spectral import integrate_srf
    band = generic_multispectral_profile().bands[0]
    curve = SpectralCurve("constant", np.array([400, 500, 600]),
                          np.array([.2, .2, .2]), "test")
    assert integrate_srf(curve, band) == pytest.approx(.2, abs=1e-6)


def test_spectral_library_csv_import(tmp_path):
    path = tmp_path/"spectra.csv"
    path.write_text("material,wavelength_nm,reflectance\nsoil,400,0.12\nsoil,500,0.18\nsoil,600,0.2\n",
                    encoding="utf-8")
    library = SpectralLibrary.from_csv(path, source="USGS sample", license="CC0 1.0")
    assert library["soil"].source == "USGS sample"
    assert library["soil"].license == "CC0 1.0"
    assert library["soil"].resample([450])[0] == pytest.approx(.15)


def test_srf_csv_import(tmp_path):
    path = tmp_path/"srf.csv"
    path.write_text("band,wavelength_nm,response\nred,600,0.2\nred,650,1\nred,700,0.2\n",
                    encoding="utf-8")
    profile = sensor_profile_from_csv(path, name="test", version="1", source="fixture")
    assert profile.bands[0].name == "red"
    assert profile.source == "fixture"


def test_lookup_table_is_reproducible_and_aligned():
    a = build_lookup_table(12, seed=4)
    b = build_lookup_table(12, seed=4)
    np.testing.assert_array_equal(a.spectra, b.spectra)
    assert a.spectra.shape == (12, 211)
    assert all(len(v) == 12 for v in a.parameters.values())
    assert a.maturity == "L0"


def test_classification_augmentation_balanced_and_masked(tmp_path):
    ds = generate_classification_augmentation(
        samples_per_class=2, patch_size=12, seed=9,
        engine=SynthEngine(cloud_probability=.1))
    assert ds.images.shape == (10, 12, 12, 4)
    assert np.array_equal(np.bincount(ds.labels, minlength=5), np.full(5, 2))
    assert np.array_equal(ds.semantic_masks[:, 6, 6], ds.labels)
    assert ds.valid_masks[:, 6, 6].all()
    assert len(np.unique(ds.sample_seeds)) == len(ds.sample_seeds)
    assert ds.semantic_masks.shape == (10, 12, 12)
    assert ds.valid_masks.shape == (10, 12, 12)
    assert np.isfinite(ds.images).all()
    path = save_dataset(ds, tmp_path/"mini_synth.npz")
    with np.load(path) as saved:
        assert saved["images"].shape == ds.images.shape
        manifest = json.loads(str(saved["manifest_json"]))
        assert manifest["generator"] == "terraforge.synth.classification_augmentation"


def test_coarse_sensor_aggregates_labels_categorically():
    base = generic_multispectral_profile()
    coarse = SensorProfile(base.name, "coarse-test", base.bands, spatial_factor=2)
    scene = SynthEngine(sensor=coarse, cloud_probability=0).generate_scene(size=24, seed=2)
    assert scene.observation.shape == (12, 12, 4)
    assert scene.truth["land_cover"].shape == (12, 12)
    assert set(np.unique(scene.truth["land_cover"])).issubset({0, 1, 2, 3, 4})


def test_classification_dataset_respects_coarse_sensor_pixel_support():
    base = generic_multispectral_profile()
    coarse = SensorProfile(base.name, "coarse-chip", base.bands, spatial_factor=2)
    ds = generate_classification_augmentation(
        samples_per_class=1, patch_size=8, seed=21,
        engine=SynthEngine(sensor=coarse, cloud_probability=0))
    assert ds.images.shape == (5, 8, 8, 4)
    assert np.array_equal(ds.semantic_masks[:, 4, 4], ds.labels)


def test_scene_validation_reports_contract_status():
    scene = SynthEngine(cloud_probability=.1).generate_scene(size=24, seed=1)
    report = validate_scene(scene)
    assert report.passed
    assert report.maturity.startswith("L1 software")


def test_invalid_sensor_noise_and_lut_bounds_fail_fast():
    with pytest.raises(ValueError):
        SynthEngine(noise_std=-1)
    with pytest.raises(ValueError):
        build_lookup_table(4, bounds={"lai": (2, 2)})


def test_lut_canopy_surrogate_matches_exact_lut_rows_and_generates_scene():
    lut = build_lookup_table(16, seed=17)
    model = LUTCanopy(lut, neighbors=1)
    i = 3
    params = CanopyParameters(
        lai=float(lut.parameters["lai"][i]),
        cab=float(lut.parameters["cab"][i]),
        soil_brightness=float(lut.parameters["soil_brightness"][i]),
        soil_moisture=float(lut.parameters["soil_moisture"][i]),
    )
    np.testing.assert_allclose(model.simulate(params, lut.wavelengths_nm),
                               lut.spectra[i], atol=1e-6)
    scene = SynthEngine(canopy_model=model, cloud_probability=0).generate_scene(
        size=16, seed=8)
    assert scene.observation.shape == (16, 16, 4)
    assert scene.metadata["canopy_model"].startswith("lut_surrogate:")


def test_prosail_adapter_uses_real_pyprosail_positional_contract(monkeypatch):
    import sys
    from types import SimpleNamespace
    calls = {}
    def fake_run(*args):
        calls["args"] = args
        return np.column_stack((np.linspace(.4, 2.5, 2101), np.full(2101, .25)))
    fake = SimpleNamespace(run=fake_run, Planophile=(1, 0))
    monkeypatch.setitem(sys.modules, "pyprosail", fake)
    model = ProSAILCanopy()
    params = CanopyParameters(lai=2.0, cab=42, car=10, cw=.02, cm=.01,
                              leaf_angle=60, soil_moisture=.2,
                              solar_zenith=25, solar_azimuth=15,
                              view_zenith=7, relative_azimuth=130)
    out = model.simulate(params, [400, 500, 700])
    args = calls["args"]
    assert len(args) == 14
    assert args[0:9] == (1.5, 42, 10, 0.0, .02, .01, .8, 2.0, .01)
    assert args[9:14] == (25, 15, 7, 145, 60)
    np.testing.assert_allclose(out, [.25, .25, .25])


def test_reference_canopy_responds_to_soil_moisture():
    model = ReferenceCanopy()
    wl = np.arange(400, 2501, 10)
    dry = model.simulate(CanopyParameters(lai=0, soil_moisture=0), wl)
    wet = model.simulate(CanopyParameters(lai=0, soil_moisture=1), wl)
    assert not np.allclose(dry, wet)
    assert wet.mean() < dry.mean()


def test_reference_canopy_batch_matches_scalar():
    model = ReferenceCanopy()
    wl = np.arange(400, 2501, 10)
    batch = model.simulate_batch([1.0, 3.0], [30.0, 55.0], [0.8, 1.2], wl)
    first = model.simulate(CanopyParameters(lai=1.0, cab=30.0, soil_brightness=.8), wl)
    second = model.simulate(CanopyParameters(lai=3.0, cab=55.0, soil_brightness=1.2), wl)
    np.testing.assert_allclose(batch, np.stack([first, second]))


def test_reference_canopy_bounds():
    model = ReferenceCanopy()
    out = model.simulate(CanopyParameters(lai=3.0), np.arange(400, 2501, 10))
    assert out.shape == (211,)
    assert np.isfinite(out).all()
    assert np.all((out >= 0) & (out <= 1))



def test_optional_torch_dataset_adapter():
    torch = pytest.importorskip("torch")
    ds = generate_classification_augmentation(samples_per_class=1, patch_size=8,
                                               seed=13, classes=[1],
                                               engine=SynthEngine(cloud_probability=0))
    torch_ds = ds.to_torch_dataset()
    image, label, valid, semantic = torch_ds[0]
    assert tuple(image.shape) == (4, 8, 8)
    assert label.dtype == torch.long
    assert tuple(valid.shape) == (8, 8)
    assert tuple(semantic.shape) == (8, 8)



def test_sentinel2_srf_workbook_parser_and_native_resolutions(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from openpyxl import Workbook
    path = tmp_path / "sentinel2_fixture.xlsx"
    workbook = Workbook()
    workbook.remove(workbook.active)
    centers = {"B1": 443, "B2": 493, "B3": 560, "B4": 665, "B5": 705,
               "B6": 740, "B7": 783, "B8": 833, "B8A": 865, "B9": 945,
               "B10": 1375, "B11": 1610, "B12": 2200}
    for satellite in ("S2A", "S2B", "S2C"):
        sheet = workbook.create_sheet(f"Spectral Responses ({satellite})")
        band_keys = list(centers)
        sheet.append(["SR_WL"] + [f"{satellite}_SR_AV_{key}" for key in band_keys])
        for wavelength in range(400, 2501):
            sheet.append([wavelength] + [
                float(np.exp(-0.5*((wavelength-centers[key])/8.0)**2))
                for key in band_keys
            ])
    workbook.save(path)
    profile = sentinel2_profile_from_xlsx(path, spacecraft="S2C", version="5.0")
    assert len(profile.bands) == 13
    assert profile.name == "sentinel2_s2c_msi"
    assert profile.base_resolution_m == 10
    assert [b.name for b in profile.bands] == [
        "B01", "B02", "B03", "B04", "B05", "B06", "B07",
        "B08", "B8A", "B09", "B10", "B11", "B12"
    ]
    assert [b.spatial_resolution_m for b in profile.bands] == [
        60, 10, 10, 10, 20, 20, 20, 10, 20, 60, 60, 20, 20
    ]
    assert profile.bands[10].wavelengths_nm[np.argmax(profile.bands[10].response)] == 1375


def test_sentinel2_profile_scene_outputs_all_bands_on_10m_grid(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import Workbook
    path = tmp_path / "s2.xlsx"
    workbook = Workbook()
    workbook.remove(workbook.active)
    centers = [443, 493, 560, 665, 705, 740, 783, 833, 865, 945, 1375, 1610, 2200]
    keys = ["B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B9", "B10", "B11", "B12"]
    for sat in ("S2A", "S2B", "S2C"):
        sheet = workbook.create_sheet(f"Spectral Responses ({sat})")
        sheet.append(["SR_WL"] + [f"{sat}_SR_AV_{key}" for key in keys])
        for wavelength in range(400, 2501):
            sheet.append([wavelength] + [
                float(np.exp(-0.5*((wavelength-center)/8.0)**2)) for center in centers
            ])
    workbook.save(path)
    profile = sentinel2_profile_from_xlsx(path, spacecraft="S2A")
    scene = SynthEngine(sensor=profile, cloud_probability=0).generate_scene(size=36, seed=4)
    assert scene.observation.shape == (36, 36, 13)
    assert scene.surface_reflectance.shape == (36, 36, 13)
    assert scene.metadata["band_native_resolution_m"]["B01"] == 60
    assert scene.metadata["band_native_resolution_m"]["B04"] == 10
    assert scene.metadata["band_native_resolution_m"]["B12"] == 20
    assert validate_scene(scene).passed
