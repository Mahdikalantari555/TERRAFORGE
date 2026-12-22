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
                  self.solar_zenith, self.view_zenith, self.relative_azimuth,
                  )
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

    def simulate_batch(self, lai, cab, soil_brightness, wavelengths_nm, *,
                       solar_zenith=30.0, soil_moisture=None):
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
        moisture = (np.full(lai.shape, 0.5) if soil_moisture is None
                    else np.broadcast_to(np.asarray(soil_moisture, dtype=float), lai.shape))
        wet_soil = self.library["water"].resample(wl)
        soil_spectrum = (soil_r[None, :] * (1.0 - 0.35*moisture.reshape(-1, 1)) +
                         wet_soil[None, :] * (0.35*moisture.reshape(-1, 1)))
        soil = np.clip(soil_spectrum * soil_brightness.reshape(-1, 1), 0, 0.95)
        spectra = np.clip(cover[:, None]*green + (1-cover[:, None])*soil, 0, 1)
        return spectra.reshape(lai.shape + (wl.size,))

    def simulate(self, params, wavelengths_nm):
        return self.simulate_batch(params.lai, params.cab, params.soil_brightness,
                                   wavelengths_nm, solar_zenith=params.solar_zenith,
                                   soil_moisture=params.soil_moisture)


class ProSAILCanopy:
    """Optional adapter to the PyPI PyProSAIL PROSPECT+SAIL forward model.

    Note: fixed internal defaults are used for leaf structure (``N=1.5``),
    senescent brown pigments (``cbrown=0.0``), hotspot parameter
    (``hspot=0.01``), and leaf inclination distribution type
    (``typelidf=2``). ``CanopyParameters.soil_brightness`` is inactive in
    this adapter because PyProSAIL uses ``psoil = 1.0 - soil_moisture`` with
    its built-in dry/wet soil reflectance spectra.
    """
    name = "pyprosail"
    version = "1.1.x"
    maturity = "L1 physical canopy RT adapter; default soil spectra; not sensor calibrated"
    FIXED_PARAMETERS = {"N": 1.5, "cbrown": 0.0, "hspot": 0.01, "typelidf": 2}
    INACTIVE_PARAMETERS = ("soil_brightness",)

    def __init__(self):
        try:
            import pyprosail
        except ImportError as exc:
            raise ImportError(
                "PROSAIL adapter requires pyprosail. Install terraforge-spatial[synth-physics]."
            ) from exc
        self._module = pyprosail

    def simulate(self, params: CanopyParameters, wavelengths_nm):
        # PyProSAIL 1.1.x API uses (tts, tto, psi, typelidf, lidfa, lidfb).
        # psi is relative azimuth; it is not an absolute view azimuth.
        result = self._module.run(
            1.5, params.cab, params.car, 0.0, params.cw, params.cm,
            1.0 - params.soil_moisture, params.lai, 0.01,
            params.solar_zenith, params.view_zenith, params.relative_azimuth,
            2, params.leaf_angle, 0.0
        )
        result = np.asarray(result, dtype=float)
        if result.ndim != 2 or result.shape[1] < 2:
            raise ValueError("PyProSAIL must return wavelength/reflectance columns")
        raw_wavelengths = result[:, 0]
        # PyProSAIL 1.1.x returns nm; older wrappers returned micrometres.
        source_wl = raw_wavelengths * 1000.0 if np.nanmax(raw_wavelengths) < 10.0 else raw_wavelengths
        source_r = result[:, 1]
        if (not np.all(np.isfinite(source_wl)) or not np.all(np.diff(source_wl) > 0)
                or not np.all(np.isfinite(source_r))
                or np.any((source_r < 0) | (source_r > 1))):
            raise FloatingPointError("PyProSAIL returned invalid wavelength/reflectance values")
        target = np.asarray(wavelengths_nm, dtype=float)
        if target.size and (target.min() < source_wl[0] or target.max() > source_wl[-1]):
            raise ValueError("Requested wavelengths exceed PyProSAIL's 400–2500 nm coverage")
        return np.interp(target, source_wl, source_r)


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
        wl = np.asarray(self.wavelengths_nm, dtype=np.float64)
        if wl.ndim != 1 or wl.size != self.spectra.shape[1]:
            raise ValueError("LUT wavelengths_nm must be a 1-D array matching spectra columns")
        if not np.all(np.isfinite(wl)) or not np.all(np.diff(wl) > 0):
            raise ValueError("LUT wavelengths_nm must be finite and strictly increasing")
        self.wavelengths_nm = wl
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
                  "soil_brightness": (0.5, 1.5), "soil_moisture": (0.05, 0.95)}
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
        unsupported = set(sampled) - {"lai", "cab", "soil_brightness", "soil_moisture"}
        if unsupported:
            raise ValueError(f"ReferenceCanopy does not use LUT parameters: {sorted(unsupported)}")
        spectra = model.simulate_batch(sampled["lai"], sampled.get("cab", 40.0),
                                       sampled.get("soil_brightness", 1.0), wl,
                                       soil_moisture=sampled.get("soil_moisture"))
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



class LUTCanopy:
    """Fast k-nearest-neighbour spectral surrogate backed by a physical/reference LUT.

    The LUT's physical maturity is preserved; interpolation does not upgrade it.
    """
    DEFAULTS = {"lai": 2.0, "cab": 40.0, "car": 8.0, "cw": 0.012, "cm": 0.009,
                "leaf_angle": 55.0, "soil_brightness": 1.0, "soil_moisture": 0.5,
                "solar_zenith": 30.0, "view_zenith": 5.0, "relative_azimuth": 0.0}

    def __init__(self, lut: SpectralLUT, *, neighbors=4):
        if neighbors < 1:
            raise ValueError("neighbors must be positive")
        if not {"lai"}.issubset(lut.parameters):
            raise ValueError("LUT must contain LAI")
        self.lut = lut
        self.neighbors = min(int(neighbors), lut.spectra.shape[0])
        self.keys = tuple(lut.parameters)
        self.defaults = dict(self.DEFAULTS)
        self.defaults.update({key: float(np.median(values))
                              for key, values in lut.parameters.items()})
        self.parameter_matrix = np.column_stack([lut.parameters[k] for k in self.keys])
        self.scales = np.maximum(np.ptp(self.parameter_matrix, axis=0), 1e-8)
        self._shift = self.parameter_matrix.min(axis=0) + 0.5 * self.scales
        self._scaled_params = np.ascontiguousarray(
            (self.parameter_matrix - self._shift) / self.scales, dtype=np.float64
        )
        self._param_norm2 = np.sum(self._scaled_params * self._scaled_params, axis=1)
        self.name = f"lut_surrogate:{lut.model}"
        self.version = f"{lut.model_version}:lut"
        self.maturity = lut.maturity

    def _spectra_on_grid(self, wavelengths_nm):
        target = np.asarray(wavelengths_nm, dtype=float)
        source = self.lut.wavelengths_nm
        if target.min() < source.min() or target.max() > source.max():
            raise ValueError("Requested wavelengths fall outside LUT spectral coverage")
        right = np.searchsorted(source, target, side="left")
        right = np.clip(right, 1, len(source)-1)
        left = right - 1
        weight = (target-source[left])/(source[right]-source[left])
        return (self.lut.spectra[:, left]*(1-weight)[None, :] +
                self.lut.spectra[:, right]*weight[None, :])

    def _lookup(self, query, wavelengths_nm):
        n_rows = max(np.asarray(value).size for value in query.values())
        columns = []
        for key in self.keys:
            value = np.asarray(query.get(key, self.defaults[key]), dtype=np.float64)
            columns.append(np.broadcast_to(value.reshape(-1), (n_rows,)))
        scaled_query = (np.column_stack(columns) - self._shift) / self.scales
        spectra = self._spectra_on_grid(wavelengths_nm)
        n_lut = self._scaled_params.shape[0]
        output = np.empty((scaled_query.shape[0], spectra.shape[1]), dtype=np.float32)
        chunk_size = max(1, min(1024, 2_000_000 // max(1, n_lut)))
        params_t = self._scaled_params.T
        param_norm2 = self._param_norm2
        for start in range(0, scaled_query.shape[0], chunk_size):
            q = scaled_query[start:start+chunk_size]
            q_norm2 = np.sum(q * q, axis=1, keepdims=True)
            distances = q @ params_t
            distances *= -2.0
            distances += q_norm2
            distances += param_norm2
            np.maximum(distances, 0.0, out=distances)
            if self.neighbors == 1:
                nearest = np.argmin(distances, axis=1)
                output[start:start+len(q)] = spectra[nearest]
            else:
                nearest = np.argpartition(distances, self.neighbors-1, axis=1)[:, :self.neighbors]
                d = np.sqrt(np.take_along_axis(distances, nearest, axis=1))
                weights = 1.0/np.maximum(d, 1e-8)
                weights /= weights.sum(axis=1, keepdims=True)
                output[start:start+len(q)] = np.einsum("nk,nkw->nw", weights, spectra[nearest])
        return output

    def simulate_batch(self, lai, cab, soil_brightness, wavelengths_nm, *,
                       soil_moisture=None, **extra):
        allowed = set(self.keys) | set(self.DEFAULTS)
        unknown = set(extra) - allowed
        if unknown:
            raise TypeError(
                f"LUTCanopy.simulate_batch got unexpected keyword argument(s): "
                f"{sorted(unknown)}"
            )
        query = {"lai": lai, "cab": cab, "soil_brightness": soil_brightness}
        if soil_moisture is not None:
            query["soil_moisture"] = soil_moisture
        for key, value in extra.items():
            if value is not None and key in self.keys:
                query[key] = value
        active_keys = list(query)
        broadcasted = np.broadcast_arrays(*[np.asarray(query[k], dtype=float) for k in active_keys])
        out_shape = broadcasted[0].shape
        flat_query = {k: arr.reshape(-1) for k, arr in zip(active_keys, broadcasted)}
        wl = np.asarray(wavelengths_nm, dtype=float)
        return self._lookup(flat_query, wl).reshape(out_shape + (wl.size,))

    def simulate(self, params: CanopyParameters, wavelengths_nm):
        query = {name: getattr(params, name) for name in CanopyParameters.__dataclass_fields__}
        return self._lookup(query, wavelengths_nm)[0]
