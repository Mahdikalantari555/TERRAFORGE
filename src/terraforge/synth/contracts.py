"""Versioned, dependency-light contracts for Synth."""
from dataclasses import dataclass, field
import numpy as np


@dataclass(frozen=True)
class SensorBand:
    name: str
    wavelengths_nm: np.ndarray
    response: np.ndarray
    spatial_resolution_m: int = 10

    def __post_init__(self):
        wl = np.asarray(self.wavelengths_nm, dtype=np.float64)
        rsp = np.asarray(self.response, dtype=np.float64)
        if not self.name or wl.ndim != 1 or rsp.shape != wl.shape or wl.size < 2:
            raise ValueError("A band needs a name and matching 1-D wavelength/response arrays")
        if not np.all(np.isfinite(wl)) or not np.all(np.diff(wl) > 0):
            raise ValueError("Band wavelengths must be finite and strictly increasing")
        if not np.all(np.isfinite(rsp)) or np.any(rsp < 0) or not np.any(rsp > 0):
            raise ValueError("SRF response must be finite, non-negative, and non-zero")
        if not isinstance(self.spatial_resolution_m, int) or self.spatial_resolution_m < 1:
            raise ValueError("spatial_resolution_m must be a positive integer")
        object.__setattr__(self, "wavelengths_nm", wl.copy())
        object.__setattr__(self, "response", rsp.copy())


@dataclass(frozen=True)
class SensorProfile:
    name: str
    version: str
    bands: tuple[SensorBand, ...]
    radiometric_quantity: str = "surface_reflectance"
    maturity: str = "L0"
    source: str = "generic parameterized SRFs; not a real sensor"
    spatial_factor: int = 1
    base_resolution_m: int = 10

    def __post_init__(self):
        if not self.name or not self.version or not self.bands:
            raise ValueError("Sensor profile needs a name, version, and at least one band")
        if not isinstance(self.spatial_factor, int) or self.spatial_factor < 1:
            raise ValueError("spatial_factor must be a positive integer")
        if not isinstance(self.base_resolution_m, int) or self.base_resolution_m < 1:
            raise ValueError("base_resolution_m must be a positive integer")
        if any(b.spatial_resolution_m % self.base_resolution_m for b in self.bands):
            raise ValueError("Each band resolution must be an integer multiple of base_resolution_m")
        names = [b.name for b in self.bands]
        if len(names) != len(set(names)):
            raise ValueError("Band names must be unique")


@dataclass
class SyntheticScene:
    observation: np.ndarray
    surface_reflectance: np.ndarray
    truth: dict[str, np.ndarray]
    quality: dict[str, np.ndarray]
    wavelengths_nm: np.ndarray
    band_names: tuple[str, ...]
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self):
        self.observation = np.asarray(self.observation, dtype=np.float32)
        self.surface_reflectance = np.asarray(self.surface_reflectance, dtype=np.float32)
        if self.observation.ndim != 3 or self.surface_reflectance.shape != self.observation.shape:
            raise ValueError("Observation and surface reflectance must be aligned HxWxB arrays")
        if self.observation.shape[-1] != len(self.band_names):
            raise ValueError("Band metadata does not match observation channels")
        self.wavelengths_nm = np.asarray(self.wavelengths_nm, dtype=np.float64)
        if self.wavelengths_nm.ndim != 1 or self.wavelengths_nm.size != len(self.band_names):
            raise ValueError("wavelengths_nm must be a 1-D array matching band_names length")
        if not np.all(np.isfinite(self.wavelengths_nm)):
            raise ValueError("wavelengths_nm must be finite")
        if not np.all(np.isfinite(self.surface_reflectance)):
            raise ValueError("surface_reflectance must be finite")
        for key, value in self.truth.items():
            arr = np.asarray(value)
            if arr.shape != self.observation.shape[:2]:
                raise ValueError(f"Truth layer {key!r} must match the spatial grid")
            self.truth[key] = arr.copy()
        for key, value in self.quality.items():
            arr = np.asarray(value, dtype=bool)
            if arr.shape != self.observation.shape[:2]:
                raise ValueError(f"Quality mask {key!r} must match the spatial grid")
            self.quality[key] = arr.copy()
