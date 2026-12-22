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
        if target.size and (target.min() < self.wavelengths_nm[0] or
                            target.max() > self.wavelengths_nm[-1]):
            raise ValueError(
                f"Requested wavelengths [{target.min()}, {target.max()}] nm exceed "
                f"the measured spectrum coverage [{self.wavelengths_nm[0]}, "
                f"{self.wavelengths_nm[-1]}] nm; extrapolation is not allowed."
            )
        return np.interp(target, self.wavelengths_nm, self.reflectance)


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
        """Parameterized L0 teaching priors, NOT measured spectra or a validated library."""
        wl = np.arange(400.0, 2501.0, 5.0)
        sigmoid = lambda x: 1.0 / (1.0 + np.exp(-np.clip(x, -60.0, 60.0)))
        # Green vegetation (L0 prior): blue ~0.04, green peak ~0.097, red trough ~0.031-0.037,
        # crisp red-edge 700-740nm, NIR plateau ~0.43-0.44, water dips 1450/1940nm,
        # SWIR1 ~0.23, SWIR2 ~0.12.
        veg_base = (
            0.036
            + 0.062 * np.exp(-0.5 * ((wl - 555.0) / 28.0) ** 2)
            - 0.010 * np.exp(-0.5 * ((wl - 672.0) / 18.0) ** 2)
            + 0.405 * sigmoid((wl - 715.0) / 11.0)
        )
        swir_step = (
            1.0
            - 0.50 * sigmoid((wl - 1350.0) / 120.0)
            - 0.25 * sigmoid((wl - 1880.0) / 120.0)
        )
        water_abs = (
            1.0
            - 0.05 * np.exp(-0.5 * ((wl - 975.0) / 30.0) ** 2)
            - 0.09 * np.exp(-0.5 * ((wl - 1200.0) / 45.0) ** 2)
            - 0.52 * np.exp(-0.5 * ((wl - 1450.0) / 60.0) ** 2)
            - 0.70 * np.exp(-0.5 * ((wl - 1940.0) / 70.0) ** 2)
        )
        vegetation = veg_base * swir_step * water_abs
        # Dry/senescent vegetation (NPV, L0 prior): gradual VIS/NIR slope, SWIR1 peak,
        # distinct ligno-cellulose absorption near 2100nm (and weaker dip near 2300nm).
        dry = (
            0.090
            + 0.25 * sigmoid((wl - 720.0) / 140.0)
            + 0.08 * sigmoid((wl - 1350.0) / 180.0)
            - 0.14 * sigmoid((wl - 2020.0) / 140.0)
            - 0.08 * np.exp(-0.5 * ((wl - 1450.0) / 60.0) ** 2)
            - 0.09 * np.exp(-0.5 * ((wl - 1940.0) / 65.0) ** 2)
            - 0.13 * np.exp(-0.5 * ((wl - 2100.0) / 55.0) ** 2)
            - 0.05 * np.exp(-0.5 * ((wl - 2300.0) / 45.0) ** 2)
        )
        # Bare soil (L0 prior): typical sunlit mineral soil (~0.15-0.32) rising smoothly
        # VIS->SWIR1 with water dips at 1410/1910nm, slight clay/OH dip near 2205nm,
        # and gentle drop toward 2400nm.
        soil = (
            0.150
            + 0.195 * (1.0 - np.exp(-(wl - 400.0) / 680.0))
            - 0.040 * np.exp(-0.5 * ((wl - 1410.0) / 40.0) ** 2)
            - 0.050 * np.exp(-0.5 * ((wl - 1910.0) / 50.0) ** 2)
            - 0.030 * np.exp(-0.5 * ((wl - 2205.0) / 35.0) ** 2)
            - 0.075 * sigmoid((wl - 2280.0) / 95.0)
        )
        # Optical water (L0 prior): clean-to-coastal/river water with blue ~0.033,
        # green peak ~0.042 (530-560nm), red ~0.018, NIR < 0.010, SWIR < 0.006.
        water = (
            (
                0.014 * np.exp(-0.5 * ((wl - 490.0) / 70.0) ** 2)
                + 0.029 * np.exp(-0.5 * ((wl - 550.0) / 60.0) ** 2)
                + 0.013 * np.exp(-0.5 * ((wl - 650.0) / 48.0) ** 2)
            )
            * (1.0 - 0.90 * sigmoid((wl - 725.0) / 28.0))
            + 0.0018
        )
        # Impervious concrete/built-up (L0 prior): ~0.24-0.32 rising gently VIS->SWIR.
        built = 0.24 + 0.000038 * (wl - 400.0)
        asphalt = 0.055 + 0.000012 * (wl - 400.0)
        curves = {
            "vegetation": vegetation, "dry_vegetation": dry, "bare_soil": soil,
            "water": water, "concrete": built, "asphalt": asphalt,
        }
        return cls({name: SpectralCurve(name, wl, np.clip(values, 0.0, 0.95),
                                         "TERRAFORGE procedural spectral prior v3 (L0)",
                                         "MIT code; generated parameters, not measured data", "L0")
                    for name, values in curves.items()})


def sensor_profile_from_csv(path, *, name, version, source,
                             band_column="band", wavelength_column="wavelength_nm",
                             response_column="response", maturity="L1", spatial_factor=1,
                             resolution_column="spatial_resolution_m", base_resolution_m=10):
    grouped = {}
    resolutions = {}
    with Path(path).open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames or []
        required = {band_column, wavelength_column, response_column}
        if not required.issubset(fieldnames):
            raise ValueError(f"SRF CSV must contain columns {sorted(required)}")
        has_resolution = resolution_column is not None and resolution_column in fieldnames
        for row in reader:
            band_name = row[band_column].strip()
            grouped.setdefault(band_name, []).append(
                (float(row[wavelength_column]), float(row[response_column])))
            if has_resolution:
                raw_res = row.get(resolution_column)
                if raw_res is not None and str(raw_res).strip() != "":
                    parsed = float(raw_res)
                    if not np.isfinite(parsed) or parsed <= 0 or not parsed.is_integer():
                        raise ValueError(
                            f"Band {band_name!r} has invalid {resolution_column!r}: {raw_res!r}"
                        )
                    res_int = int(parsed)
                    prev = resolutions.get(band_name)
                    if prev is not None and prev != res_int:
                        raise ValueError(
                            f"Band {band_name!r} has conflicting {resolution_column!r}: "
                            f"{prev} vs {res_int}"
                        )
                    resolutions[band_name] = res_int
    bands = []
    for band_name, pairs in grouped.items():
        pairs.sort()
        wl, response = np.asarray(pairs, dtype=float).T
        bands.append(SensorBand(band_name, wl, response,
                                spatial_resolution_m=resolutions.get(band_name, 10)))
    if not bands:
        raise ValueError("SRF CSV contains no bands")
    return SensorProfile(name, version, tuple(bands), maturity=maturity,
                         source=source, spatial_factor=spatial_factor,
                         base_resolution_m=base_resolution_m)


def _gaussian_band(name, center_nm, fwhm_nm, spatial_resolution_m=10):
    wl = np.arange(max(350, center_nm - 3*fwhm_nm),
                   min(2501, center_nm + 3*fwhm_nm) + 1, 2.0)
    sigma = fwhm_nm / 2.354820045
    return SensorBand(name, wl, np.exp(-0.5*((wl-center_nm)/sigma)**2),
                      spatial_resolution_m=spatial_resolution_m)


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



_SENTINEL2_BANDS = ("B01", "B02", "B03", "B04", "B05", "B06", "B07",
                    "B08", "B8A", "B09", "B10", "B11", "B12")
_SENTINEL2_GSD = {
    "B01": 60, "B02": 10, "B03": 10, "B04": 10, "B05": 20,
    "B06": 20, "B07": 20, "B08": 10, "B8A": 20, "B09": 60,
    "B10": 60, "B11": 20, "B12": 20,
}
# Nominal ESA Sentinel-2 MSI central wavelengths and bandwidths (FWHM, nm).
_SENTINEL2_NOMINAL_SPEC = {
    "B01": (443.0, 20.0),
    "B02": (490.0, 65.0),
    "B03": (560.0, 35.0),
    "B04": (665.0, 30.0),
    "B05": (705.0, 15.0),
    "B06": (740.0, 15.0),
    "B07": (783.0, 20.0),
    "B08": (842.0, 115.0),
    "B8A": (865.0, 20.0),
    "B09": (945.0, 20.0),
    "B10": (1375.0, 30.0),
    "B11": (1610.0, 90.0),
    "B12": (2190.0, 180.0),
}


def sentinel2_nominal_profile(*, version="nominal-l0", bands="all"):
    """Zero-dependency L0 Gaussian approximation of the 13 Sentinel-2 MSI bands.

    Uses nominal central wavelengths, FWHMs, and 10/20/60 m native GSDs.
    This is an L0 nominal approximation and NOT an official flight SRF; use
    ``sentinel2_profile_from_xlsx`` for official Copernicus average SRFs.
    """
    if bands == "all":
        selected = _SENTINEL2_BANDS
    elif isinstance(bands, str):
        raise ValueError(
            f"Unsupported bands selector {bands!r}; use 'all' or a sequence of "
            f"band names from {_SENTINEL2_BANDS}"
        )
    else:
        selected = tuple(bands)
        if not selected:
            raise ValueError("bands sequence must not be empty")
        unknown = [b for b in selected if b not in _SENTINEL2_NOMINAL_SPEC]
        if unknown:
            raise ValueError(
                f"Unknown Sentinel-2 band(s) {unknown}; valid bands: {_SENTINEL2_BANDS}"
            )
    sensor_bands = tuple(
        _gaussian_band(
            band_name,
            _SENTINEL2_NOMINAL_SPEC[band_name][0],
            _SENTINEL2_NOMINAL_SPEC[band_name][1],
            spatial_resolution_m=_SENTINEL2_GSD[band_name],
        )
        for band_name in selected
    )
    return SensorProfile(
        name="sentinel2_nominal_msi",
        version=str(version),
        bands=sensor_bands,
        radiometric_quantity="surface_reflectance_or_toa_reflectance_by_pipeline",
        maturity="L0 nominal Gaussian SRF approximation; NOT official flight SRF",
        source=("Nominal Sentinel-2 MSI central wavelengths, FWHMs, and 10/20/60 m GSDs "
                "(Gaussian approximation); not official flight SRFs or flight-calibrated"),
        spatial_factor=1,
        base_resolution_m=10,
    )


def sentinel2_profile_from_xlsx(path, *, spacecraft="S2A", version="5.0"):
    """Load official Copernicus MSI average SRFs from its published workbook.

    The workbook is distributed by Copernicus/SentiWiki and is intentionally
    not bundled here. The caller must supply the exact downloaded version.
    """
    spacecraft = str(spacecraft).upper()
    if spacecraft not in {"S2A", "S2B", "S2C"}:
        raise ValueError("spacecraft must be one of S2A, S2B, or S2C")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ImportError(
            "Reading the official Sentinel-2 SRF workbook requires openpyxl; "
            "install terraforge-spatial[synth-sensor]."
        ) from exc
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet_name = f"Spectral Responses ({spacecraft})"
        if sheet_name not in workbook.sheetnames:
            raise ValueError(f"Official SRF workbook is missing sheet {sheet_name!r}")
        rows = workbook[sheet_name].iter_rows(values_only=True)
        header = None
        data_rows = []
        required_columns = {"SR_WL"} | {f"{spacecraft}_SR_AV_{band}" for band in
                                        ("B1", "B2", "B3", "B4", "B5", "B6", "B7",
                                         "B8", "B8A", "B9", "B10", "B11", "B12")}
        for row in rows:
            values = list(row)
            if header is None:
                normalized = {str(value).strip(): i for i, value in enumerate(values)
                              if value is not None}
                if required_columns.issubset(normalized):
                    header = normalized
                continue
            wavelength = values[header["SR_WL"]] if header["SR_WL"] < len(values) else None
            if wavelength is None:
                continue
            data_rows.append(values)
    finally:
        workbook.close()
    if not data_rows:
        raise ValueError(f"No spectral response samples found in {sheet_name!r}")
    bands = []
    for band_name in _SENTINEL2_BANDS:
        column_name = f"{spacecraft}_SR_AV_B{band_name[1:].lstrip('0')}"
        if column_name not in header:
            raise ValueError(f"Official SRF workbook is missing column {column_name!r}")
        pairs = []
        for row in data_rows:
            if header["SR_WL"] >= len(row) or header[column_name] >= len(row):
                continue
            wavelength, response = row[header["SR_WL"]], row[header[column_name]]
            if wavelength is not None and response is not None:
                pairs.append((float(wavelength), float(response)))
        pairs.sort()
        wavelengths, response = np.asarray(pairs, dtype=float).T
        bands.append(SensorBand(
            band_name, wavelengths, response,
            spatial_resolution_m=_SENTINEL2_GSD[band_name]
        ))
    return SensorProfile(
        name=f"sentinel2_{spacecraft.lower()}_msi",
        version=str(version),
        bands=tuple(bands),
        radiometric_quantity="surface_reflectance_or_toa_reflectance_by_pipeline",
        maturity="L1 official average SRF + nominal native GSD; atmosphere/MTF not flight-calibrated",
        source=("Copernicus Sentinel-2 MSI SRF workbook COPE-GSEG-EOPG-TN-15-0007 "
                f"version {version}; average detector responses; spacecraft {spacecraft}"),
        spatial_factor=1,
        base_resolution_m=10,
    )
