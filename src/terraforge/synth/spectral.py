"""Spectral curves, measured-library ingestion, and SRF integration."""
import csv
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .contracts import SensorBand, SensorProfile


def _trapezoid(values, coordinates):
    # NumPy 2.0 renamed trapz to trapezoid and removed the former alias.
    if hasattr(np, "trapezoid"):
        return np.trapezoid(values, coordinates)
    return np.trapz(values, coordinates)


@dataclass(frozen=True)
class SpectralCurve:
    material: str
    wavelengths_nm: np.ndarray
    reflectance: np.ndarray
    source: str
    license: str = "user-supplied; verify source terms"
    maturity: str = "L1"

    def __post_init__(self):
        wl = np.asarray(self.wavelengths_nm, dtype=np.float64)
        r = np.asarray(self.reflectance, dtype=np.float64)
        if not self.material or wl.ndim != 1 or r.shape != wl.shape or wl.size < 3:
            raise ValueError("SpectralCurve requires material and matching 1-D arrays")
        if not np.all(np.isfinite(wl)) or not np.all(np.diff(wl) > 0):
            raise ValueError("Wavelengths must be finite and strictly increasing")
        if not np.all(np.isfinite(r)) or np.any((r < 0) | (r > 1)):
            raise ValueError("Reflectance must be finite and in [0, 1]")
        object.__setattr__(self, "wavelengths_nm", wl.copy())
        object.__setattr__(self, "reflectance", r.copy())

    def resample(self, wavelengths_nm):
        target = np.asarray(wavelengths_nm, dtype=np.float64)
        return np.interp(target, self.wavelengths_nm, self.reflectance,
                         left=self.reflectance[0], right=self.reflectance[-1])


class SpectralLibrary:
    """A small in-memory library. External spectra retain source/license metadata."""

    def __init__(self, curves):
        self.curves = dict(curves)
        if not self.curves:
            raise ValueError("Spectral library cannot be empty")
        for key, curve in self.curves.items():
            if key != curve.material:
                raise ValueError("Library keys must equal SpectralCurve.material")

    def __getitem__(self, material):
        try:
            return self.curves[material]
        except KeyError as exc:
            raise KeyError(f"Unknown spectral material {material!r}; available: {sorted(self.curves)}") from exc

    @classmethod
    def from_csv(cls, path, *, material_column="material",
                 wavelength_column="wavelength_nm", reflectance_column="reflectance",
                 source=None, license="user-supplied; verify source terms"):
        grouped = {}
        with Path(path).open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            required = {material_column, wavelength_column, reflectance_column}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError(f"CSV must contain columns {sorted(required)}")
            for row in reader:
                name = row[material_column].strip()
                grouped.setdefault(name, []).append(
                    (float(row[wavelength_column]), float(row[reflectance_column])))
        curves = {}
        for name, pairs in grouped.items():
            pairs.sort()
            wl, refl = np.asarray(pairs, dtype=float).T
            curves[name] = SpectralCurve(name, wl, refl, source or str(path), license)
        return cls(curves)

    @classmethod
    def procedural_reference(cls):
        """Parameterized teaching priors, NOT measured spectra or a validated library."""
        wl = np.arange(400.0, 2501.0, 5.0)
        sigmoid = lambda x: 1.0 / (1.0 + np.exp(-x))
        vegetation = 0.045 + 0.42 * sigmoid((wl - 715.0) / 22.0)
        vegetation -= 0.025 * np.exp(-0.5 * ((wl - 675.0) / 18.0) ** 2)
        vegetation *= (1.0 - 0.12 * np.exp(-0.5 * ((wl - 1450.0) / 90.0) ** 2))
        dry = 0.12 + 0.00009 * (wl - 400.0) + 0.035 * np.exp(-0.5 * ((wl - 2100.0) / 250.0) ** 2)
        soil = 0.10 + 0.00011 * (wl - 400.0)
        water = 0.025 * np.exp(-((wl - 500.0) / 260.0) ** 2) + 0.002
        built = 0.20 + 0.000025 * (wl - 400.0)
        asphalt = 0.055 + 0.000012 * (wl - 400.0)
        curves = {
            "vegetation": vegetation, "dry_vegetation": dry, "bare_soil": soil,
            "water": water, "concrete": built, "asphalt": asphalt,
        }
        return cls({name: SpectralCurve(name, wl, np.clip(values, 0, 0.95),
                                         "TERRAFORGE procedural spectral prior v1",
                                         "MIT code; generated parameters, not measured data", "L0")
                    for name, values in curves.items()})


def sensor_profile_from_csv(path, *, name, version, source,
                             band_column="band", wavelength_column="wavelength_nm",
                             response_column="response", maturity="L1", spatial_factor=1):
    grouped = {}
    with Path(path).open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {band_column, wavelength_column, response_column}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"SRF CSV must contain columns {sorted(required)}")
        for row in reader:
            band_name = row[band_column].strip()
            grouped.setdefault(band_name, []).append(
                (float(row[wavelength_column]), float(row[response_column])))
    bands = []
    for band_name, pairs in grouped.items():
        pairs.sort()
        wl, response = np.asarray(pairs, dtype=float).T
        bands.append(SensorBand(band_name, wl, response))
    if not bands:
        raise ValueError("SRF CSV contains no bands")
    return SensorProfile(name, version, tuple(bands), maturity=maturity,
                         source=source, spatial_factor=spatial_factor)


def _gaussian_band(name, center_nm, fwhm_nm):
    wl = np.arange(max(350, center_nm - 3*fwhm_nm),
                   min(2501, center_nm + 3*fwhm_nm) + 1, 2.0)
    sigma = fwhm_nm / 2.354820045
    return SensorBand(name, wl, np.exp(-0.5*((wl-center_nm)/sigma)**2))


def generic_multispectral_profile():
    """Generic broad-band profile; deliberately not Sentinel/Landsat-equivalent."""
    bands = (
        _gaussian_band("blue", 490, 65),
        _gaussian_band("green", 560, 55),
        _gaussian_band("red", 665, 35),
        _gaussian_band("nir", 842, 115),
    )
    return SensorProfile("generic_broadband", "1.0", bands, maturity="L0",
                         source="Gaussian SRF approximations; not a flight sensor")


def integrate_srf(curve, band):
    values = np.interp(band.wavelengths_nm, curve.wavelengths_nm,
                       curve.reflectance, left=curve.reflectance[0],
                       right=curve.reflectance[-1])
    denominator = _trapezoid(band.response, band.wavelengths_nm)
    if denominator <= 0:
        raise ValueError(f"Band {band.name!r} has zero integrated response")
    return float(_trapezoid(values * band.response, band.wavelengths_nm) / denominator)
