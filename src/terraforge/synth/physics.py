"""Canopy radiative-transfer adapters and deterministic LUT construction."""
from dataclasses import dataclass
import numpy as np
from .spectral import SpectralLibrary


@dataclass(frozen=True)
class CanopyParameters:
    lai: float
    cab: float = 40.0
    car: float = 8.0
    cw: float = 0.012
    cm: float = 0.009
    leaf_angle: float = 55.0
    soil_brightness: float = 1.0
    soil_moisture: float = 0.5
    solar_zenith: float = 30.0
    view_zenith: float = 5.0
    relative_azimuth: float = 0.0

    def __post_init__(self):
        values = (self.lai, self.cab, self.car, self.cw, self.cm,
                  self.leaf_angle, self.soil_brightness, self.soil_moisture,
                  self.solar_zenith, self.view_zenith, self.relative_azimuth)
        if not np.all(np.isfinite(values)):
            raise ValueError("Canopy parameters must be finite")
        if not 0 <= self.lai <= 8 or not 0 <= self.cab <= 120 or not 0 <= self.car <= 30:
            raise ValueError("Canopy parameters outside documented reference bounds")
        if not 0.001 <= self.cw <= 0.08 or not 0.001 <= self.cm <= 0.05:
            raise ValueError("Leaf water/dry matter outside documented reference bounds")
        if not 0 <= self.leaf_angle <= 90 or not 0.1 <= self.soil_brightness <= 2:
            raise ValueError("Leaf angle or soil brightness outside supported bounds")
        if not 0 <= self.soil_moisture <= 1:
            raise ValueError("soil_moisture must be in [0, 1] (0=dry, 1=wet)")
        if not 0 <= self.solar_zenith <= 80 or not 0 <= self.view_zenith <= 60:
            raise ValueError("Illumination/view zenith outside supported bounds")
        if not 0 <= self.relative_azimuth <= 360:
            raise ValueError("relative_azimuth must be in [0, 360]")


class ReferenceCanopy:
    """Beer-Lambert canopy/soil mixture used for software integration (L0)."""
    name = "reference_beer_lambert"
    version = "1.0"
    maturity = "L0"

    def __init__(self, library=None):
        self.library = library or SpectralLibrary.procedural_reference()

    def simulate_batch(self, lai, cab, soil_brightness, wavelengths_nm, *, solar_zenith=30.0):
        lai, cab, soil_brightness = np.broadcast_arrays(
            np.asarray(lai, dtype=float), np.asarray(cab, dtype=float),
            np.asarray(soil_brightness, dtype=float))
        wl = np.asarray(wavelengths_nm, dtype=float)
        leaf_r = self.library["vegetation"].resample(wl)
        soil_r = self.library["bare_soil"].resample(wl)
        k = 0.5 / max(np.cos(np.deg2rad(solar_zenith)), 0.15)
        cover = 1.0 - np.exp(-k * lai.reshape(-1))
        cab_effect = np.exp(-np.abs(cab.reshape(-1) - 40.0) / 180.0)
        green = leaf_r[None, :] * (0.92 + 0.08*cab_effect[:, None])
        soil = np.clip(soil_r[None, :] * soil_brightness.reshape(-1, 1), 0, 0.95)
        spectra = np.clip(cover[:, None]*green + (1-cover[:, None])*soil, 0, 1)
        return spectra.reshape(lai.shape + (wl.size,))

    def simulate(self, params, wavelengths_nm):
        return self.simulate_batch(params.lai, params.cab, params.soil_brightness,
                                   wavelengths_nm, solar_zenith=params.solar_zenith)


class ProSAILCanopy:
    """Optional adapter to PyProSAIL (PROSPECT + SAIL); maturity depends on evidence."""
    name = "pyprosail"
    version = "external"
    maturity = "L1 adapter; not sensor calibrated"

    def __init__(self, *, typelidf=None):
        try:
            import pyprosail
        except ImportError as exc:
            raise ImportError("PROSAIL adapter requires the optional 'pyprosail' package. "
                              "Install with: pip install 'terraforge-spatial[synth-physics]'") from exc
        self._module = pyprosail
        self._typelidf = typelidf if typelidf is not None else pyprosail.Planophile

    def simulate(self, params: CanopyParameters, wavelengths_nm):
        result = self._module.run(
            1.5, params.cab, params.car, 0.0, params.cw, params.cm,
            1.0 - params.soil_moisture, params.lai, 0.01, params.solar_zenith,
            params.view_zenith, params.relative_azimuth, self._typelidf,
            Py6S=True)
        result = np.asarray(result, dtype=float)
        if result.ndim != 2 or result.shape[1] < 2:
            raise ValueError("PyProSAIL must return wavelength/reflectance columns (Py6S=True)")
        source_wl = result[:, 0] * 1000.0
        source_r = result[:, 1]
        if not np.all(np.isfinite(source_r)):
            raise FloatingPointError("PyProSAIL returned non-finite reflectance")
        return np.interp(np.asarray(wavelengths_nm, dtype=float), source_wl, source_r)


@dataclass
class SpectralLUT:
    parameters: dict[str, np.ndarray]
    spectra: np.ndarray
    wavelengths_nm: np.ndarray
    model: str
    model_version: str
    maturity: str
    seed: int

    def __post_init__(self):
        self.spectra = np.asarray(self.spectra, dtype=np.float32)
        if self.spectra.ndim != 2 or self.spectra.shape[0] == 0:
            raise ValueError("LUT spectra must be a non-empty sample x wavelength matrix")
        if any(len(v) != self.spectra.shape[0] for v in self.parameters.values()):
            raise ValueError("LUT parameter arrays must align with spectra")


def build_lookup_table(n_samples=256, *, seed=0, model=None,
                       wavelengths_nm=None, bounds=None):
    if n_samples < 1:
        raise ValueError("n_samples must be positive")
    model = model or ReferenceCanopy()
    wl = np.asarray(wavelengths_nm if wavelengths_nm is not None
                    else np.arange(400.0, 2501.0, 10.0), dtype=float)
    if wl.ndim != 1 or wl.size < 3 or not np.all(np.diff(wl) > 0):
        raise ValueError("wavelengths_nm must be a strictly increasing 1-D grid")
    if bounds is not None:
        limits = bounds
    elif isinstance(model, ReferenceCanopy):
        # These are the only parameters that affect the L0 reference spectra.
        limits = {"lai": (0.1, 7.0), "cab": (10.0, 85.0),
                  "soil_brightness": (0.5, 1.5)}
    elif isinstance(model, ProSAILCanopy):
        limits = {"lai": (0.1, 7.0), "cab": (10.0, 85.0),
                  "car": (1.0, 20.0), "cw": (0.005, 0.035),
                  "cm": (0.002, 0.02), "leaf_angle": (25.0, 75.0),
                  "soil_moisture": (0.05, 0.95),
                  "solar_zenith": (10.0, 65.0), "view_zenith": (0.0, 40.0),
                  "relative_azimuth": (0.0, 180.0)}
    else:
        raise ValueError("Custom canopy adapters must be given explicit LUT parameter bounds")
    rng = np.random.default_rng(seed)
    sampled = {}
    for name, (low, high) in limits.items():
        if not low < high:
            raise ValueError(f"Invalid LUT bounds for {name}")
        strata = (np.arange(n_samples) + rng.random(n_samples)) / n_samples
        rng.shuffle(strata)
        sampled[name] = low + strata*(high-low)
    if isinstance(model, ReferenceCanopy):
        unsupported = set(sampled) - {"lai", "cab", "soil_brightness"}
        if unsupported:
            raise ValueError(f"ReferenceCanopy does not use LUT parameters: {sorted(unsupported)}")
        spectra = model.simulate_batch(sampled["lai"], sampled.get("cab", 40.0),
                                       sampled.get("soil_brightness", 1.0), wl)
    else:
        if "lai" not in sampled:
            raise ValueError("LUT bounds must include lai")
        spectra = []
        for i in range(n_samples):
            params = CanopyParameters(**{k: float(v[i]) for k, v in sampled.items()})
            spectra.append(model.simulate(params, wl))
        spectra = np.asarray(spectra)
    return SpectralLUT(sampled, np.asarray(spectra), wl, model.name,
                       model.version, model.maturity, seed)
