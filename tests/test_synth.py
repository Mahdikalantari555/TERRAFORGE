import json
import numpy as np
import pytest

from terraforge.synth import (
    LUTCanopy, ProSAILCanopy, SensorBand, SensorProfile, SpectralCurve, SpectralLibrary,
    SyntheticScene, build_lookup_table, generate_classification_augmentation,
    generic_multispectral_profile, load_dataset, save_dataset, sensor_profile_from_csv,
    sentinel2_nominal_profile, sentinel2_profile_from_xlsx, split_dataset,
    SynthEngine, validate_scene,
)
from terraforge.synth.physics import CanopyParameters, ReferenceCanopy, SpectralLUT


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
        return np.column_stack((np.linspace(400, 2500, 2101), np.full(2101, .25)))
    fake = SimpleNamespace(run=fake_run, Planophile=(1, 0))
    monkeypatch.setitem(sys.modules, "pyprosail", fake)
    model = ProSAILCanopy()
    params = CanopyParameters(lai=2.0, cab=42, car=10, cw=.02, cm=.01,
                              leaf_angle=60, soil_moisture=.2,
                              solar_zenith=25, view_zenith=7, relative_azimuth=130)
    out = model.simulate(params, [400, 500, 700])
    args = calls["args"]
    assert len(args) == 15
    assert args[0:9] == (1.5, 42, 10, 0.0, .02, .01, .8, 2.0, .01)
    assert args[9:15] == (25, 7, 130, 2, 60, 0.0)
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


def test_procedural_l0_vegetation_and_dry_vs_soil_spectra():
    lib = SpectralLibrary.procedural_reference()
    veg = lib["vegetation"]
    blue, green, red, nir, swir1, swir2 = veg.resample([490, 560, 665, 842, 1610, 2190])
    assert green > red
    assert green > blue
    assert swir2 < swir1 < nir

    dry = lib["dry_vegetation"]
    soil = lib["bare_soil"]
    dry_pts = dry.resample([842, 1610, 2100, 2190])
    soil_pts = soil.resample([842, 1610, 2100, 2190])
    assert not np.allclose(dry_pts, soil_pts, atol=0.02)
    # Lignocellulose absorption near 2100 nm produces a stronger dip in dry veg than bare soil.
    assert (dry_pts[1] - dry_pts[2]) > (soil_pts[1] - soil_pts[2])


def test_sentinel2_nominal_profile_and_subset_validation():
    profile = sentinel2_nominal_profile()
    assert profile.name == "sentinel2_nominal_msi"
    assert profile.maturity.startswith("L0 nominal")
    assert len(profile.bands) == 13
    assert profile.base_resolution_m == 10
    assert {b.spatial_resolution_m for b in profile.bands} == {10, 20, 60}
    subset = sentinel2_nominal_profile(bands=["B02", "B03", "B04", "B08"])
    assert [b.name for b in subset.bands] == ["B02", "B03", "B04", "B08"]
    with pytest.raises(ValueError):
        sentinel2_nominal_profile(bands=["B99"])
    with pytest.raises(ValueError):
        sentinel2_nominal_profile(bands=[])


def test_srf_csv_spatial_resolution_parsing_and_validation(tmp_path):
    good = tmp_path / "srf_res.csv"
    good.write_text(
        "band,wavelength_nm,response,spatial_resolution_m\n"
        "B01,433,0.1,60\nB01,443,1.0,60\nB01,453,0.1,60\n"
        "B04,650,0.1,10\nB04,665,1.0,10\nB04,680,0.1,10\n",
        encoding="utf-8",
    )
    profile = sensor_profile_from_csv(good, name="res_test", version="1", source="fixture")
    assert {b.name: b.spatial_resolution_m for b in profile.bands} == {"B01": 60, "B04": 10}

    bad_conflict = tmp_path / "srf_conflict.csv"
    bad_conflict.write_text(
        "band,wavelength_nm,response,spatial_resolution_m\n"
        "B01,433,0.5,60\nB01,443,1.0,20\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        sensor_profile_from_csv(bad_conflict, name="bad", version="1", source="fixture")

    bad_val = tmp_path / "srf_bad_res.csv"
    bad_val.write_text(
        "band,wavelength_nm,response,spatial_resolution_m\n"
        "B01,433,0.5,12.5\nB01,443,1.0,12.5\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        sensor_profile_from_csv(bad_val, name="bad", version="1", source="fixture")


def test_spectral_lut_validates_wavelengths():
    params = {"lai": np.array([1.0, 2.0])}
    spectra = np.full((2, 3), 0.2, dtype=np.float32)
    with pytest.raises(ValueError):
        SpectralLUT(params, spectra, np.array([400.0, 500.0]), "m", "1", "L0", 0)
    with pytest.raises(ValueError):
        SpectralLUT(params, spectra, np.array([400.0, 500.0, 500.0]), "m", "1", "L0", 0)
    with pytest.raises(ValueError):
        SpectralLUT(params, spectra, np.array([400.0, np.nan, 600.0]), "m", "1", "L0", 0)


def test_lut_canopy_simulate_batch_forwards_solar_zenith_and_rejects_unknown_kwargs():
    wl = np.array([400.0, 600.0, 800.0])
    params = {
        "lai": np.array([2.0, 2.0]),
        "cab": np.array([40.0, 40.0]),
        "soil_brightness": np.array([1.0, 1.0]),
        "soil_moisture": np.array([0.3, 0.3]),
        "solar_zenith": np.array([10.0, 70.0]),
    }
    spectra = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]], dtype=np.float32)
    lut = SpectralLUT(params, spectra, wl, "fake", "1", "L0", 0)
    model = LUTCanopy(lut, neighbors=1)
    low = model.simulate_batch([2.0], [40.0], [1.0], wl, soil_moisture=[0.3], solar_zenith=[10.0])
    high = model.simulate_batch([2.0], [40.0], [1.0], wl, soil_moisture=[0.3], solar_zenith=[70.0])
    np.testing.assert_allclose(low[0], spectra[0], atol=1e-6)
    np.testing.assert_allclose(high[0], spectra[1], atol=1e-6)
    with pytest.raises(TypeError):
        model.simulate_batch([2.0], [40.0], [1.0], wl, unknown_param=1.0)


def test_synthetic_scene_validates_wavelengths_and_surface_finite():
    base = SynthEngine(cloud_probability=0.0).generate_scene(size=12, seed=5)
    with pytest.raises(ValueError):
        SyntheticScene(base.observation, base.surface_reflectance, base.truth,
                       base.quality, base.wavelengths_nm[:2], base.band_names, base.metadata)
    bad_wl = base.wavelengths_nm.copy()
    bad_wl[0] = np.nan
    with pytest.raises(ValueError):
        SyntheticScene(base.observation, base.surface_reflectance, base.truth,
                       base.quality, bad_wl, base.band_names, base.metadata)
    bad_sr = base.surface_reflectance.copy()
    bad_sr[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        SyntheticScene(base.observation, bad_sr, base.truth,
                       base.quality, base.wavelengths_nm, base.band_names, base.metadata)


@pytest.mark.parametrize("bad_value", [999.0, -0.05])
def test_validate_scene_rejects_out_of_range_observations(bad_value):
    base = SynthEngine(cloud_probability=0.0).generate_scene(size=12, seed=5)
    obs = base.observation.copy()
    obs[0, 0, 0] = bad_value
    bad_scene = SyntheticScene(obs, base.surface_reflectance, base.truth,
                               base.quality, base.wavelengths_nm, base.band_names, base.metadata)
    report = validate_scene(bad_scene)
    assert not report.passed
    assert report.checks["valid_observations_bounds"] is False


def test_bare_soil_reflectance_coupled_to_soil_brightness_and_moisture():
    scene = SynthEngine(cloud_probability=0.0, noise_std=0.0).generate_scene(size=48, seed=19)
    soil = scene.truth["land_cover"] == 2
    # Exclude 1-pixel class boundaries affected by the 3x3 PSF blur.
    interior = np.zeros_like(soil)
    interior[1:-1, 1:-1] = (
        soil[1:-1, 1:-1]
        & soil[:-2, 1:-1] & soil[2:, 1:-1]
        & soil[1:-1, :-2] & soil[1:-1, 2:]
        & soil[:-2, :-2] & soil[:-2, 2:]
        & soil[2:, :-2] & soil[2:, 2:]
    )
    assert interior.sum() > 20
    sb = scene.truth["soil_brightness"][interior]
    sm = scene.truth["soil_moisture"][interior]
    assert np.std(sb) > 0.05
    assert np.std(sm) > 0.05
    from terraforge.synth.pipeline import _blur
    sb_blurred = _blur(scene.truth["soil_brightness"][..., None])[..., 0][interior]
    sm_blurred = _blur(scene.truth["soil_moisture"][..., None])[..., 0][interior]
    mean_refl = scene.surface_reflectance[interior].mean(axis=1)
    assert np.corrcoef(sb_blurred, mean_refl)[0, 1] > 0.85
    assert np.corrcoef(sm_blurred, mean_refl)[0, 1] < -0.3


def test_generate_time_series_varies_atmosphere_and_rejects_duplicates():
    engine = SynthEngine(noise_std=0.0, cloud_probability=0.0, atmosphere_transmittance=0.95)
    s1, s2 = engine.generate_time_series(acquisition_days=[100, 101], size=32, seed=12)
    built = s1.truth["land_cover"] == 3
    assert built.any()
    assert not np.allclose(s1.observation[built], s2.observation[built])
    with pytest.raises(ValueError):
        engine.generate_time_series(acquisition_days=[100, 100], size=16, seed=12)


@pytest.mark.parametrize("prob", [0.02, 0.2])
def test_smooth_cloud_mask_matches_requested_fraction(prob):
    from terraforge.synth.pipeline import _smooth_cloud_mask
    rng = np.random.default_rng(123)
    mask = _smooth_cloud_mask(rng, (32, 32), prob)
    assert mask.shape == (32, 32)
    assert mask.dtype == bool
    assert abs(float(mask.mean()) - prob) <= 0.02


def test_integrate_cube_handles_narrow_sub_5nm_band():
    from terraforge.synth.pipeline import _integrate_cube
    wl = np.arange(400.0, 2501.0, 5.0)
    cube = np.full((4, 4, wl.size), 0.35, dtype=np.float32)
    narrow = SensorBand("narrow_662", np.array([661.0, 662.0, 663.0]), np.array([0.0, 1.0, 0.0]))
    sensor = SensorProfile("narrow_test", "1.0", (narrow,), maturity="L0", source="test")
    integrated = _integrate_cube(cube, wl, sensor)
    assert integrated.shape == (4, 4, 1)
    np.testing.assert_allclose(integrated, 0.35, atol=1e-6)


def test_load_dataset_round_trip_and_split_dataset_disjoint_groups(tmp_path):
    ds = generate_classification_augmentation(
        samples_per_class=4, patch_size=8, seed=31,
        engine=SynthEngine(cloud_probability=0.05),
    )
    path = save_dataset(ds, tmp_path / "roundtrip.npz")
    loaded = load_dataset(path)
    np.testing.assert_array_equal(loaded.images, ds.images)
    np.testing.assert_array_equal(loaded.labels, ds.labels)
    np.testing.assert_array_equal(loaded.semantic_masks, ds.semantic_masks)
    np.testing.assert_array_equal(loaded.valid_masks, ds.valid_masks)
    np.testing.assert_array_equal(loaded.group_ids, ds.group_ids)
    np.testing.assert_array_equal(loaded.sample_seeds, ds.sample_seeds)
    assert loaded.band_names == ds.band_names
    assert loaded.metadata == json.loads(json.dumps(ds.metadata, sort_keys=True))

    splits_a = split_dataset(loaded, train_fraction=0.6, val_fraction=0.2, seed=7)
    splits_b = split_dataset(loaded, train_fraction=0.6, val_fraction=0.2, seed=7)
    g_train = set(splits_a["train"].group_ids.tolist())
    g_val = set(splits_a["val"].group_ids.tolist())
    g_test = set(splits_a["test"].group_ids.tolist())
    assert g_train and g_val and g_test
    assert g_train.isdisjoint(g_val)
    assert g_train.isdisjoint(g_test)
    assert g_val.isdisjoint(g_test)
    assert (g_train | g_val | g_test) == set(loaded.group_ids.tolist())
    np.testing.assert_array_equal(splits_a["train"].group_ids, splits_b["train"].group_ids)


def test_cli_synth_augment_sentinel2_nominal(tmp_path, monkeypatch, capsys):
    from terraforge import cli
    out_file = tmp_path / "s2_nominal.npz"
    monkeypatch.setattr(
        "sys.argv",
        [
            "terraforge", "synth-augment",
            "--sensor", "sentinel2-nominal",
            "--samples-per-class", "1",
            "--patch-size", "8",
            "--seed", "99",
            "--output", str(out_file),
        ],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["sensor_profile"] == "sentinel2_nominal_msi"
    assert len(payload["bands"]) == 13
    assert payload["images"] == [5, 8, 8, 13]
    loaded = load_dataset(out_file)
    assert loaded.images.shape == (5, 8, 8, 13)
    assert len(loaded.band_names) == 13


def test_procedural_l0_water_concrete_and_bare_soil_priors():
    lib = SpectralLibrary.procedural_reference()
    water = lib["water"]
    w_blue, w_green, w_red, w_nir, w_swir1, w_swir2 = water.resample(
        [490, 560, 665, 842, 1610, 2190]
    )
    ndvi = (w_nir - w_red) / (w_nir + w_red)
    ndwi = (w_green - w_nir) / (w_green + w_nir)
    assert 0.025 <= w_blue <= 0.04
    assert 0.035 <= w_green <= 0.05
    assert 0.015 <= w_red <= 0.03
    assert w_nir < 0.012
    assert w_swir1 < 0.006 and w_swir2 < 0.006
    assert ndvi < -0.25
    assert ndwi > 0.25

    concrete = lib["concrete"]
    c_vals = concrete.resample([490, 560, 665, 842, 1610, 2190])
    assert np.all((c_vals >= 0.24) & (c_vals <= 0.32))
    assert np.all(np.diff(c_vals) >= 0)

    soil = lib["bare_soil"]
    s_blue, s_green, s_red, s_nir, s_swir1, s_2160, s_2205, s_2400 = soil.resample(
        [490, 560, 665, 842, 1610, 2160, 2205, 2400]
    )
    assert 0.15 <= s_blue < s_green < s_red < s_nir < s_swir1 <= 0.33
    assert s_2205 < s_2160
    assert s_2400 < s_swir1
    assert soil.source.endswith("v3 (L0)")


def test_classification_dataset_metadata_includes_spatial_resolutions():
    sensor = sentinel2_nominal_profile()
    ds = generate_classification_augmentation(
        samples_per_class=1,
        patch_size=8,
        seed=17,
        engine=SynthEngine(sensor=sensor, cloud_probability=0.0),
    )
    assert ds.metadata["base_resolution_m"] == 10
    res_map = ds.metadata["band_native_resolution_m"]
    assert res_map["B01"] == 60
    assert res_map["B04"] == 10
    assert res_map["B12"] == 20
    assert set(res_map.keys()) == set(ds.band_names)


def test_parcel_world_mode_is_deterministic_and_preserves_center_class():
    eng = SynthEngine(world_mode="parcels", cloud_probability=0.0)
    a = eng.generate_scene(size=64, seed=19, center_class=2)
    b = eng.generate_scene(size=64, seed=19, center_class=2)
    np.testing.assert_array_equal(a.truth["land_cover"], b.truth["land_cover"])
    np.testing.assert_array_equal(a.observation, b.observation)
    assert a.metadata["world_mode"] == "parcels"
    assert a.truth["land_cover"][32, 32] == 2
    assert validate_scene(a).passed
    with pytest.raises(ValueError):
        SynthEngine(world_mode="invalid")


def test_cli_synth_augment_world_mode_parcels(tmp_path, monkeypatch, capsys):
    from terraforge import cli
    out_file = tmp_path / "parcels.npz"
    monkeypatch.setattr(
        "sys.argv",
        [
            "terraforge", "synth-augment",
            "--sensor", "sentinel2-nominal",
            "--world-mode", "parcels",
            "--samples-per-class", "1",
            "--patch-size", "16",
            "--seed", "12",
            "--output", str(out_file),
        ],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["world_mode"] == "parcels"
    assert payload["images"] == [5, 16, 16, 13]
