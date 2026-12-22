"""End-to-end deterministic world -> physics -> sensor workflow."""
from dataclasses import dataclass
import inspect
import numpy as np
from .contracts import SyntheticScene, SensorProfile
from .physics import CanopyParameters, ReferenceCanopy
from .spectral import SpectralLibrary, generic_multispectral_profile

CLASS_NAMES = {0: "water", 1: "vegetation", 2: "bare_soil",
               3: "built_up", 4: "dry_vegetation"}
MATERIAL_BY_CLASS = {0: "water", 1: "vegetation", 2: "bare_soil",
                     3: "concrete", 4: "dry_vegetation"}
_SOIL_PROPERTY_CLASSES = (1, 2)


def _smooth_cloud_mask(rng, shape, probability):
    h, w = shape
    if probability <= 0:
        return np.zeros(shape, dtype=bool)
    if probability >= 1:
        return np.ones(shape, dtype=bool)
    gh, gw = max(2, (h + 7) // 8), max(2, (w + 7) // 8)
    coarse = rng.random((gh, gw))
    y_src = np.linspace(0, gh - 1, h)
    x_src = np.linspace(0, gw - 1, w)
    y0 = np.floor(y_src).astype(int)
    x0 = np.floor(x_src).astype(int)
    y1 = np.minimum(y0 + 1, gh - 1)
    x1 = np.minimum(x0 + 1, gw - 1)
    wy = (y_src - y0)[:, None]
    wx = (x_src - x0)[None, :]
    field = (
        (1.0 - wy) * (1.0 - wx) * coarse[y0[:, None], x0[None, :]]
        + (1.0 - wy) * wx * coarse[y0[:, None], x1[None, :]]
        + wy * (1.0 - wx) * coarse[y1[:, None], x0[None, :]]
        + wy * wx * coarse[y1[:, None], x1[None, :]]
    )
    field = field + rng.random(shape) * 1e-6
    return field >= np.quantile(field, 1.0 - probability)


_CLASS_PROBS = np.array([0.12, 0.34, 0.24, 0.18, 0.12], dtype=float)
WORLD_MODES = ("voronoi", "parcels")


def _spatially_coherent_labels(rng, size, center_class=None, center_block=1):
    n_centers = max(8, size//3)
    centers = rng.integers(0, size, size=(n_centers, 2))
    labels_for_centers = rng.choice(5, size=n_centers, p=_CLASS_PROBS)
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


def _parcel_labels(rng, size, center_class=None, center_block=1):
    """Generate a rotated/axis-aligned rectangular parcel mosaic via BSP."""
    if rng.random() < 0.25:
        theta = 0.0
        pad = size
    else:
        theta = float(rng.uniform(-np.pi / 4.0, np.pi / 4.0))
        cos_t = float(np.cos(theta))
        sin_t = float(np.sin(theta))
        pad = int(np.ceil(size * (abs(cos_t) + abs(sin_t)))) + 2

    canvas = np.empty((pad, pad), dtype=np.uint8)
    min_side = max(2, int(round(0.8 * (size ** 0.52))))
    max_leaf = max(min_side * 2, int(round(min_side * 3.0)))
    max_depth = 8 if size >= 256 else 7 if size >= 64 else 5
    road_w = max(1, min(2, size // 160))

    stack = [(0, pad, 0, pad, 0)]
    roads = []
    while stack:
        y0, y1, x0, x1, depth = stack.pop()
        h = y1 - y0
        w = x1 - x0
        can_split_y = h >= 2 * min_side
        can_split_x = w >= 2 * min_side
        stop = (
            depth >= max_depth
            or (not can_split_y and not can_split_x)
            or (depth >= 2 and h <= max_leaf and w <= max_leaf and rng.random() < 0.35)
        )
        if stop:
            canvas[y0:y1, x0:x1] = int(rng.choice(5, p=_CLASS_PROBS))
            continue

        if can_split_y and can_split_x:
            split_y = rng.random() < (h / (h + w))
        else:
            split_y = can_split_y

        if split_y:
            pos = int(rng.integers(y0 + min_side, y1 - min_side + 1))
            stack.append((y0, pos, x0, x1, depth + 1))
            stack.append((pos, y1, x0, x1, depth + 1))
            if size >= 32 and depth <= 2 and rng.random() < 0.4:
                roads.append((True, y0, y1, x0, x1, pos))
        else:
            pos = int(rng.integers(x0 + min_side, x1 - min_side + 1))
            stack.append((y0, y1, x0, pos, depth + 1))
            stack.append((y0, y1, pos, x1, depth + 1))
            if size >= 32 and depth <= 2 and rng.random() < 0.4:
                roads.append((False, y0, y1, x0, x1, pos))

    half_road = road_w // 2
    for is_horiz, y0, y1, x0, x1, pos in roads:
        if is_horiz:
            r0 = max(y0, pos - half_road)
            r1 = min(y1, r0 + road_w)
            canvas[r0:r1, x0:x1] = 3
        else:
            c0 = max(x0, pos - half_road)
            c1 = min(x1, c0 + road_w)
            canvas[y0:y1, c0:c1] = 3

    if theta == 0.0:
        labels = canvas
    else:
        half = 0.5 * (size - 1)
        offset = 0.5 * (pad - 1)
        coords = np.arange(size, dtype=np.float32) - half
        dy = coords[:, None]
        dx = coords[None, :]
        ry = np.rint(cos_t * dy - sin_t * dx + offset).astype(np.int32)
        rx = np.rint(sin_t * dy + cos_t * dx + offset).astype(np.int32)
        np.clip(ry, 0, pad - 1, out=ry)
        np.clip(rx, 0, pad - 1, out=rx)
        labels = canvas[ry, rx]

    if size >= 48 and rng.random() < 0.45:
        half_w = max(0.75, min(3.5, size / 160.0))
        horizontal = bool(rng.integers(0, 2))
        t = np.linspace(0.0, 1.0, size)
        base = rng.uniform(0.2, 0.8) * size
        amp1 = rng.uniform(0.04, 0.14) * size
        amp2 = rng.uniform(0.01, 0.05) * size
        freq1 = rng.uniform(0.6, 1.5)
        freq2 = rng.uniform(1.8, 3.5)
        phase1 = rng.uniform(0.0, 2.0 * np.pi)
        phase2 = rng.uniform(0.0, 2.0 * np.pi)
        center = (
            base
            + amp1 * np.sin(2.0 * np.pi * freq1 * t + phase1)
            + amp2 * np.sin(2.0 * np.pi * freq2 * t + phase2)
        )
        grid = np.arange(size, dtype=np.float32)
        if horizontal:
            river_mask = np.abs(grid[:, None] - center[None, :]) <= half_w
        else:
            river_mask = np.abs(grid[None, :] - center[:, None]) <= half_w
        labels[river_mask] = 0

    if center_class is not None:
        block = max(1, int(center_block))
        start = (size // block // 2) * block
        labels[start:start + block, start:start + block] = int(center_class)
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
    wl_min, wl_max = float(wavelengths_nm[0]), float(wavelengths_nm[-1])
    output = []
    for band in sensor.bands:
        b_wl = band.wavelengths_nm
        if b_wl[-1] < wl_min or b_wl[0] > wl_max:
            raise ValueError(f"Sensor band {band.name!r} does not overlap model wavelengths")
        overlap_lo = max(wl_min, float(b_wl[0]))
        overlap_hi = min(wl_max, float(b_wl[-1]))
        model_in_band = wavelengths_nm[(wavelengths_nm >= overlap_lo) & (wavelengths_nm <= overlap_hi)]
        band_in_model = b_wl[(b_wl >= overlap_lo) & (b_wl <= overlap_hi)]
        support = np.union1d(model_in_band, band_in_model)
        if support.size < 2:
            pt = float(support[0])
            rsp = float(np.interp(pt, b_wl, band.response, left=0.0, right=0.0))
            if rsp <= 0:
                raise ValueError(f"Sensor band {band.name!r} does not overlap model wavelengths")
            idx_r = int(np.clip(np.searchsorted(wavelengths_nm, pt, side="left"), 1, wavelengths_nm.size - 1))
            idx_l = idx_r - 1
            alpha = (pt - wavelengths_nm[idx_l]) / (wavelengths_nm[idx_r] - wavelengths_nm[idx_l])
            output.append((1.0 - alpha) * cube[..., idx_l] + alpha * cube[..., idx_r])
            continue
        response = np.interp(support, b_wl, band.response, left=0.0, right=0.0)
        quadrature = np.zeros_like(support)
        intervals = np.diff(support)
        quadrature[:-1] += intervals / 2.0
        quadrature[1:] += intervals / 2.0
        weights_on_support = response * quadrature
        total = weights_on_support.sum()
        if total <= 0:
            raise ValueError(f"Sensor band {band.name!r} does not overlap model wavelengths")
        weights_on_support /= total
        # Project piecewise-linear weights back onto the model wavelength grid.
        idx_r = np.clip(np.searchsorted(wavelengths_nm, support, side="left"), 1, wavelengths_nm.size - 1)
        idx_l = idx_r - 1
        alpha = (support - wavelengths_nm[idx_l]) / (wavelengths_nm[idx_r] - wavelengths_nm[idx_l])
        grid_weights = np.zeros_like(wavelengths_nm)
        np.add.at(grid_weights, idx_l, weights_on_support * (1.0 - alpha))
        np.add.at(grid_weights, idx_r, weights_on_support * alpha)
        output.append(np.tensordot(cube, grid_weights, axes=([-1], [0])))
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
    h2, w2 = h // factor, w // factor
    blocks = array[:h2 * factor, :w2 * factor].reshape(h2, factor, w2, factor)
    flat = blocks.transpose(0, 2, 1, 3).reshape(h2 * w2, factor * factor)
    unique_vals = np.unique(flat)
    if unique_vals.size == 1:
        return np.full((h2, w2), unique_vals[0], dtype=array.dtype)
    if unique_vals.size <= 64:
        counts = np.stack([(flat == val).sum(axis=1) for val in unique_vals], axis=1)
        return unique_vals[np.argmax(counts, axis=1)].reshape(h2, w2).astype(array.dtype, copy=False)
    sorted_flat = np.sort(flat, axis=1)
    m, k = sorted_flat.shape
    is_start = np.ones((m, k), dtype=bool)
    is_start[:, 1:] = sorted_flat[:, 1:] != sorted_flat[:, :-1]
    row_idx, col_idx = np.nonzero(is_start)
    next_col = np.empty_like(col_idx)
    same_row = np.zeros(col_idx.size, dtype=bool)
    same_row[:-1] = row_idx[:-1] == row_idx[1:]
    next_col[:-1] = np.where(same_row[:-1], col_idx[1:], k)
    next_col[-1] = k
    counts_2d = np.zeros((m, k), dtype=np.int32)
    counts_2d[row_idx, col_idx] = next_col - col_idx
    best_col = np.argmax(counts_2d, axis=1)
    return sorted_flat[np.arange(m), best_col].reshape(h2, w2).astype(array.dtype, copy=False)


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
    solar_zenith: float = 30.0
    world_mode: str = "voronoi"

    def __post_init__(self):
        self.library = self.library or SpectralLibrary.procedural_reference()
        self.sensor = self.sensor or generic_multispectral_profile()
        self.canopy_model = self.canopy_model or ReferenceCanopy(self.library)
        if self.noise_std < 0 or not 0 <= self.cloud_probability < 1:
            raise ValueError("Invalid sensor noise/cloud probability")
        if not 0 < self.atmosphere_transmittance <= 1 or not 0 <= self.path_reflectance <= 1:
            raise ValueError("Invalid simplified atmospheric parameters")
        if not np.isfinite(self.solar_zenith) or not 0 <= self.solar_zenith <= 80:
            raise ValueError("solar_zenith must be in [0, 80] degrees")
        if self.world_mode not in WORLD_MODES:
            raise ValueError(f"world_mode must be one of {list(WORLD_MODES)}")

    def _simulate_batch_supports_solar_zenith(self):
        params = inspect.signature(self.canopy_model.simulate_batch).parameters
        return (
            "solar_zenith" in params
            or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
        )

    def generate_scene(self, *, size=64, seed=0, center_class=None, day_of_year=180):
        if size < 8:
            raise ValueError("Scene size must be >= 8")
        if not 1 <= int(day_of_year) <= 366:
            raise ValueError("day_of_year must be in [1, 366]")
        if center_class is not None and int(center_class) not in CLASS_NAMES:
            raise ValueError(f"center_class must be one of {sorted(CLASS_NAMES)}")
        streams = np.random.SeedSequence(seed).spawn(5)
        world_rng, state_rng = [np.random.default_rng(s) for s in streams[:2]]
        atmosphere_rng = np.random.default_rng(np.random.SeedSequence([seed, int(day_of_year), 3]))
        noise_rng = np.random.default_rng(np.random.SeedSequence([seed, int(day_of_year), 4]))
        cloud_rng = np.random.default_rng(np.random.SeedSequence([seed, int(day_of_year), 5]))
        if self.world_mode == "parcels":
            labels = _parcel_labels(
                world_rng, size, center_class, center_block=self.sensor.spatial_factor)
        else:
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
            if class_id in _SOIL_PROPERTY_CLASSES:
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
                    batch_kwargs = {"soil_moisture": soil_m}
                    if self._simulate_batch_supports_solar_zenith():
                        batch_kwargs["solar_zenith"] = self.solar_zenith
                    spectra = self.canopy_model.simulate_batch(
                        lai_values, cab_values, soil_b, wl, **batch_kwargs)
                    flat_cube[indices] = np.clip(spectra * brightness[:, None], 0, 1)
                else:
                    for idx, lv, cv, sb, sm, br in zip(indices, lai_values,
                                                        cab_values, soil_b, soil_m, brightness):
                        flat_cube[idx] = np.clip(
                            self.canopy_model.simulate(
                                CanopyParameters(float(lv), cab=float(cv),
                                                 soil_brightness=float(sb),
                                                 soil_moisture=float(sm),
                                                 solar_zenith=float(self.solar_zenith)), wl) * br, 0, 1)
            elif class_id == 2:
                soil_r = self.library[material].resample(wl)
                wet_soil = self.library["water"].resample(wl)
                soil_spectrum = (soil_r[None, :] * (1.0 - 0.35 * soil_m[:, None]) +
                                 wet_soil[None, :] * (0.35 * soil_m[:, None]))
                cube[mask] = np.clip(soil_spectrum * soil_b[:, None], 0, 0.95)
            else:
                base = self.library[material].resample(wl)
                cube[mask] = np.clip(base[None, :]*brightness[:, None], 0, 1)
        cube *= terrain_illumination[:, :, None]
        surface_bands = _integrate_cube(cube, wl, self.sensor)
        if self.atmosphere_transmittance == 1.0:
            trans = np.ones((size, size), dtype=float)
        else:
            lower_trans = min(0.85, max(0.01, self.atmosphere_transmittance - 0.05))
            trans = np.clip(atmosphere_rng.normal(self.atmosphere_transmittance, .008,
                                                  size=(size, size)), lower_trans, 1.0)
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
                               "solar_zenith": float(self.solar_zenith),
                               "world_mode": self.world_mode,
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
                               "soil_property_active_classes": list(_SOIL_PROPERTY_CLASSES),
                               "seed_streams": ["world", "state", "atmosphere", "sensor_noise", "cloud"]})

    def generate_time_series(self, *, acquisition_days, size=64, seed=0):
        days = [int(day) for day in acquisition_days]
        if not days or any(day < 1 or day > 366 for day in days):
            raise ValueError("acquisition_days must be non-empty day-of-year values in [1, 366]")
        if len(set(days)) != len(days):
            raise ValueError("acquisition_days must not contain duplicates")
        if days != sorted(days):
            raise ValueError("acquisition_days must be sorted in ascending order")
        return [self.generate_scene(size=size, seed=seed, day_of_year=day) for day in days]
