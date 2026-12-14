"""Canopy radiative-transfer adapters and deterministic LUT construction."""
from dataclasses import dataclass
import numpy as np
from .spectral import SpectralCurve, SpectralLibrary


@dataclass(frozen=True)
class CanopyParameters:
    lai: float
    cab: float = 40.0
    car: float = 8.0
    cw: float = 0.012
    cm: float = 0.009
    leaf_angle: float = 55.0
    soil_brightness: float = 1.0
    solar_zenith: float = 30.0
    view_zenith: float = 5.0
    relative_azimuth: float = 0.0

    def __post_init__(self):
        if not 0 <= self.lai <= 8 or not 0 <= self.cab <= 120 or not 0 <= self.car <= 30:
            raise ValueError("Canopy parameters outside documented reference bounds")
        if not 0.001 <= self.cw <= 0.08 or not 0.001 <= self.cm <= 0.05:
            raise ValueError("Leaf water/dry matter outside documented reference bounds")
        if not 0 <= self.leaf_angle <= 90 or not 0.1 <= self.soil_brightness <= 2:
            raise ValueError("Leaf angle or soil brightness outside supported bounds")
        if not 0 <= self.solar_zenith <= 80 or not 0 <= self.view_zenith <= 60:
            raise ValueError("Illumination/view zenith outside supported bounds")


class ReferenceCanopy:
    """Beer-Lambert canopy/soil mixture used for software integration (L0).

    This transparent approximation is not a replacement for PROSAIL and is not
    empirically calibrated. Use ProSAILCanopy for a radiative-transfer pathway.
    """
    name = "reference_beer_lambert"
    version = "1.0"
    maturity = "L0"

    def __init__(self, library=None):
        self.library = library or SpectralLibrary.procedural_reference()

    def simulate(self, params: CanopyParameters, wavelengths_nm):
        wl = np.asarray(wavelengths_nm, dtype=float)
        leaf = self.library["vegetation"]
        soil = self.library["bare_soil"]
        leaf_r = leaf.resample(wl)
        soil_r = np.clip(soil.resample(wl) * params.soil_brightness, 0, 0.95)
        k = 0.5 / max(np.cos(np.deg2rad(params.solar_zenith)), 0.15)
        cover = 1.0 - np.exp(-k * params.lai)
        cab_effect = np.exp(-max(params.cab - 40.0, 0.0) / 180.0)
        green = leaf_r * (0.92 + 0.08*cab_effect)
        return np.clip(cover*green + (1-cover)*soil_r, 0, 1)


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
        # PyProSAIL returns wavelength in micrometres and canopy reflectance.
        result = self._module.run(
            1.5, params.cab, params.car, 0.0, params.cw, params.cm,
            params.lai, params.leaf_angle, 0.01, params.solar_zenith,
            params.view_zenith, params.relative_azimuth, self._typelidf)
        source_wl = np.asarray(result[:, 0], dtype=float) * 1000.0
        source_r = np.asarray(result[:, 1], dtype=float)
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
    """Create a reproducible Latin-hypercube parameter/spectrum lookup table."""
    if n_samples < 1:
        raise ValueError("n_samples must be positive")
    model = model or ReferenceCanopy()
    wl = np.asarray(wavelengths_nm if wavelengths_nm is not None
                    else np.arange(400.0, 2501.0, 10.0), dtype=float)
    if wl.ndim != 1 or wl.size < 3 or not np.all(np.diff(wl) > 0):
        raise ValueError("wavelengths_nm must be a strictly increasing 1-D grid")
    limits = bounds or {
        "lai": (0.1, 7.0), "cab": (10.0, 85.0), "car": (1.0, 20.0),
        "cw": (0.005, 0.035), "cm": (0.002, 0.02),
        "leaf_angle": (25.0, 75.0), "soil_brightness": (0.5, 1.5),
    }
    rng = np.random.default_rng(seed)
    sampled = {}
    for name, (low, high) in limits.items():
        if not low < high:
            raise ValueError(f"Invalid LUT bounds for {name}")
        strata = (np.arange(n_samples) + rng.random(n_samples)) / n_samples
        rng.shuffle(strata)
        sampled[name] = low + strata*(high-low)
    spectra = []
    for i in range(n_samples):
        p = CanopyParameters(**{k: float(v[i]) for k, v in sampled.items()})
        spectra.append(model.simulate(p, wl))
    return SpectralLUT(sampled, np.asarray(spectra), wl, model.name,
                       model.version, model.maturity, seed)
