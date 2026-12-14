"""End-to-end deterministic world -> physics -> sensor workflow."""
from dataclasses import dataclass
import numpy as np
from .contracts import SyntheticScene, SensorProfile
from .physics import CanopyParameters, ReferenceCanopy
from .spectral import SpectralLibrary, generic_multispectral_profile

CLASS_NAMES = {0: "water", 1: "vegetation", 2: "bare_soil",
               3: "built_up", 4: "dry_vegetation"}
MATERIAL_BY_CLASS = {0: "water", 1: "vegetation", 2: "bare_soil",
                     3: "concrete", 4: "dry_vegetation"}


def _smooth_cloud_mask(rng, shape, probability):
    h, w = shape
    if probability <= 0:
        return np.zeros(shape, dtype=bool)
    gh, gw = max(2, (h+7)//8), max(2, (w+7)//8)
    coarse = rng.random((gh, gw))
    rows = np.minimum(np.arange(h)*gh//h, gh-1)
    cols = np.minimum(np.arange(w)*gw//w, gw-1)
    field = coarse[rows[:, None], cols[None, :]]
    return field >= np.quantile(field, 1.0-probability)


def _spatially_coherent_labels(rng, size, center_class=None, center_block=1):
    n_centers = max(8, size//3)
    centers = rng.integers(0, size, size=(n_centers, 2))
    labels_for_centers = rng.choice(5, size=n_centers, p=[.12, .34, .24, .18, .12])
    if center_class is not None:
        centers = np.vstack([centers, [size//2, size//2]])
        labels_for_centers = np.append(labels_for_centers, int(center_class))
    yy, xx = np.mgrid[:size, :size]
    distance = ((yy[..., None]-centers[:, 0])**2 +
                (xx[..., None]-centers[:, 1])**2)
    labels = labels_for_centers[np.argmin(distance, axis=-1)]
    if center_class is not None:
        block = max(1, int(center_block))
        start = (size // block // 2) * block
        labels[start:start+block, start:start+block] = int(center_class)
    return labels


def _terrain(rng, size):
    n = max(3, size//16)
    coarse = rng.normal(0, 1, (n, n))
    axis, target = np.linspace(0, 1, n), np.linspace(0, 1, size)
    rows = np.stack([np.interp(target, axis, row) for row in coarse])
    elevation = np.stack([np.interp(target, axis, rows[:, j])
                          for j in range(size)], axis=1)
    elevation = (elevation - elevation.mean()) / (elevation.std() + 1e-8) * 90 + 250
    gy, gx = np.gradient(elevation)
    slope = np.hypot(gx, gy)
    illumination = np.clip(1.0 - 0.12*np.tanh(slope/18.0), 0.85, 1.0)
    return elevation.astype(np.float32), illumination.astype(np.float32)


def _integrate_cube(cube, wavelengths_nm, sensor):
    wavelengths_nm = np.asarray(wavelengths_nm, dtype=float)
    # Trapezoidal quadrature weights, including half-weights at both endpoints.
    quadrature = np.zeros_like(wavelengths_nm)
    intervals = np.diff(wavelengths_nm)
    quadrature[:-1] += intervals / 2.0
    quadrature[1:] += intervals / 2.0
    output = []
    for band in sensor.bands:
        response = np.interp(wavelengths_nm, band.wavelengths_nm, band.response,
                             left=0.0, right=0.0)
        weights = response * quadrature
        total = weights.sum()
        if total <= 0:
            raise ValueError(f"Sensor band {band.name!r} does not overlap model wavelengths")
        output.append(np.tensordot(cube, weights/total, axes=([-1], [0])))
    return np.stack(output, axis=-1)


def _apply_band_spatial_support(cube, sensor):
    """Approximate each band native pixel integration, then resample to base GSD."""
    h, w, _ = cube.shape
    output = []
    for index, band in enumerate(sensor.bands):
        factor = band.spatial_resolution_m // sensor.base_resolution_m
        image = _blur(cube[..., index:index+1])[..., 0]
        if factor > 1:
            pad_h = (-h) % factor
            pad_w = (-w) % factor
            padded = np.pad(image, ((0, pad_h), (0, pad_w)), mode="edge")
            low = _block_mean(padded, factor)
            image = np.repeat(np.repeat(low, factor, axis=0), factor, axis=1)[:h, :w]
        output.append(image)
    return np.stack(output, axis=-1)


def _block_mean(array, factor):
    h, w = array.shape[:2]
    h2, w2 = h//factor, w//factor
    cropped = array[:h2*factor, :w2*factor]
    if array.ndim == 2:
        return cropped.reshape(h2, factor, w2, factor).mean(axis=(1, 3))
    return cropped.reshape(h2, factor, w2, factor, array.shape[-1]).mean(axis=(1, 3))


def _block_mode(array, factor):
    h, w = array.shape
    h2, w2 = h//factor, w//factor
    blocks = array[:h2*factor, :w2*factor].reshape(h2, factor, w2, factor)
    result = np.empty((h2, w2), dtype=array.dtype)
    for y in range(h2):
        for x in range(w2):
            values, counts = np.unique(blocks[y, :, x, :], return_counts=True)
            result[y, x] = values[np.argmax(counts)]
    return result


def _blur(image):
    kernel = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], dtype=float) / 16
    padded = np.pad(image, ((1,1),(1,1),(0,0)), mode="edge")
    result = np.zeros_like(image)
    h, w = image.shape[:2]
    for dy in range(3):
        for dx in range(3):
            result += kernel[dy, dx]*padded[dy:dy+h, dx:dx+w]
    return result


@dataclass
class SynthEngine:
    library: SpectralLibrary | None = None
    sensor: SensorProfile | None = None
    canopy_model: object | None = None
    noise_std: float = 0.003
    cloud_probability: float = 0.02
    atmosphere_transmittance: float = 0.96
    path_reflectance: float = 0.008

    def __post_init__(self):
        self.library = self.library or SpectralLibrary.procedural_reference()
        self.sensor = self.sensor or generic_multispectral_profile()
        self.canopy_model = self.canopy_model or ReferenceCanopy(self.library)
        if self.noise_std < 0 or not 0 <= self.cloud_probability < 1:
            raise ValueError("Invalid sensor noise/cloud probability")
        if not 0 < self.atmosphere_transmittance <= 1 or not 0 <= self.path_reflectance <= 1:
            raise ValueError("Invalid simplified atmospheric parameters")

    def generate_scene(self, *, size=64, seed=0, center_class=None, day_of_year=180):
        if size < 8:
            raise ValueError("Scene size must be >= 8")
        if not 1 <= int(day_of_year) <= 366:
            raise ValueError("day_of_year must be in [1, 366]")
        if center_class is not None and int(center_class) not in CLASS_NAMES:
            raise ValueError(f"center_class must be one of {sorted(CLASS_NAMES)}")
        streams = np.random.SeedSequence(seed).spawn(5)
        world_rng, state_rng, atmosphere_rng = [np.random.default_rng(s) for s in streams[:3]]
        noise_rng = np.random.default_rng(np.random.SeedSequence([seed, int(day_of_year), 4]))
        cloud_rng = np.random.default_rng(np.random.SeedSequence([seed, int(day_of_year), 5]))
        labels = _spatially_coherent_labels(
            world_rng, size, center_class, center_block=self.sensor.spatial_factor)
        elevation, terrain_illumination = _terrain(world_rng, size)
        wl = np.arange(400.0, 2501.0, 5.0)
        cube = np.empty((size, size, wl.size), dtype=np.float32)
        lai = np.zeros((size, size), dtype=np.float32)
        cab = np.zeros_like(lai)
        soil_brightness = np.zeros_like(lai)
        soil_moisture = np.zeros_like(lai)
        seasonal = 0.25 + 0.75 * np.clip(np.sin(np.pi*(day_of_year-35)/245), 0, 1)
        for class_id, material in MATERIAL_BY_CLASS.items():
            mask = labels == class_id
            count = int(mask.sum())
            if not count:
                continue
            brightness = state_rng.uniform(.88, 1.12, count)
            soil_b = state_rng.uniform(.65, 1.45, count)
            soil_m = state_rng.uniform(.05, .95, count)
            soil_brightness[mask] = soil_b
            soil_moisture[mask] = soil_m
            if class_id == 1:
                lai_values = state_rng.uniform(.3, 6.5, count) * seasonal
                cab_values = state_rng.uniform(20, 75, count)
                lai[mask], cab[mask] = lai_values, cab_values
                flat_cube = cube.reshape(-1, wl.size)
                indices = np.flatnonzero(mask)
                if hasattr(self.canopy_model, "simulate_batch"):
                    spectra = self.canopy_model.simulate_batch(
                        lai_values, cab_values, soil_b, wl, soil_moisture=soil_m)
                    flat_cube[indices] = np.clip(spectra * brightness[:, None], 0, 1)
                else:
                    for idx, lv, cv, sb, sm, br in zip(indices, lai_values,
                                                        cab_values, soil_b, soil_m, brightness):
                        flat_cube[idx] = np.clip(
                            self.canopy_model.simulate(
                                CanopyParameters(float(lv), cab=float(cv),
                                                 soil_brightness=float(sb),
                                                 soil_moisture=float(sm)), wl) * br, 0, 1)
            else:
                base = self.library[material].resample(wl)
                cube[mask] = np.clip(base[None, :]*brightness[:, None], 0, 1)
        cube *= terrain_illumination[:, :, None]
        surface_bands = _integrate_cube(cube, wl, self.sensor)
        trans = np.clip(atmosphere_rng.normal(self.atmosphere_transmittance, .008,
                                              size=(size, size)), .85, 1.0)
        toa_cube = np.clip(cube * trans[:, :, None] + self.path_reflectance, 0, 1)
        toa_bands = _integrate_cube(toa_cube, wl, self.sensor)
        surface_bands = _apply_band_spatial_support(surface_bands, self.sensor)
        toa_bands = _apply_band_spatial_support(toa_bands, self.sensor)
        factor = self.sensor.spatial_factor
        if factor > 1:
            surface_bands, toa_bands = (_block_mean(x, factor) for x in (surface_bands, toa_bands))
            labels = _block_mode(labels, factor)
            lai, cab, soil_brightness, soil_moisture, elevation = (
                _block_mean(x, factor) for x in (lai, cab, soil_brightness, soil_moisture, elevation))
        clean_observation = np.clip(toa_bands + noise_rng.normal(0, self.noise_std, toa_bands.shape), 0, 1).astype(np.float32)
        cloud = _smooth_cloud_mask(cloud_rng, clean_observation.shape[:2], self.cloud_probability)
        observation = clean_observation.copy()
        observation[cloud] = np.nan
        truth = {"land_cover": labels.astype(np.uint8), "lai": lai.astype(np.float32),
                 "cab": cab.astype(np.float32), "soil_brightness": soil_brightness.astype(np.float32),
                 "soil_moisture": soil_moisture.astype(np.float32),
                 "elevation_m": elevation.astype(np.float32)}
        quality = {"cloud": cloud, "valid_observation": ~cloud,
                   "domain": np.ones(labels.shape, dtype=bool)}
        return SyntheticScene(observation, surface_bands.astype(np.float32), truth, quality,
                              np.asarray([np.average(b.wavelengths_nm, weights=b.response)
                                          for b in self.sensor.bands]),
                              tuple(b.name for b in self.sensor.bands),
                              {"generator": "terraforge.synth", "schema_version": "1.0",
                               "seed": int(seed), "day_of_year": int(day_of_year),
                               "sensor_profile": self.sensor.name,
                               "sensor_profile_version": self.sensor.version,
                               "sensor_maturity": self.sensor.maturity,
                               "spectral_library_sources": sorted({c.source for c in self.library.curves.values()}),
                               "spectral_library_licenses": sorted({c.license for c in self.library.curves.values()}),
                               "sensor_profile_source": self.sensor.source,
                               "base_resolution_m": self.sensor.base_resolution_m,
                               "band_native_resolution_m": {b.name: b.spatial_resolution_m
                                                             for b in self.sensor.bands},
                               "canopy_model": self.canopy_model.name,
                               "canopy_maturity": self.canopy_model.maturity,
                               "observation_quantity": "TOA-like reflectance approximation",
                               "surface_quantity": "surface reflectance",
                               "terrain_model": "low-frequency relief with first-order illumination L0",
                               "atmosphere_model": "simplified_path_transmittance_L0",
                               "atmosphere_transmittance": self.atmosphere_transmittance,
                               "path_reflectance": self.path_reflectance,
                               "noise_std": self.noise_std,
                               "cloud_probability": self.cloud_probability,
                               "class_names": CLASS_NAMES.copy(),
                               "seed_streams": ["world", "state", "atmosphere", "sensor_noise", "cloud"]})

    def generate_time_series(self, *, acquisition_days, size=64, seed=0):
        days = [int(day) for day in acquisition_days]
        if not days or any(day < 1 or day > 366 for day in days):
            raise ValueError("acquisition_days must be non-empty day-of-year values in [1, 366]")
        if days != sorted(days):
            raise ValueError("acquisition_days must be sorted in ascending order")
        return [self.generate_scene(size=size, seed=seed, day_of_year=day) for day in days]
