"""ML-ready classification augmentation and portable dataset export."""
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from .pipeline import SynthEngine, CLASS_NAMES


@dataclass
class ClassificationDataset:
    images: np.ndarray
    labels: np.ndarray
    semantic_masks: np.ndarray
    valid_masks: np.ndarray
    group_ids: np.ndarray
    sample_seeds: np.ndarray
    band_names: tuple[str, ...]
    metadata: dict[str, object]

    def to_torch_dataset(self, *, include_masks=True):
        """Return a lazy-import PyTorch TensorDataset (images are NCHW)."""
        try:
            import torch
            from torch.utils.data import TensorDataset
        except ImportError as exc:
            raise ImportError("Install PyTorch separately to use to_torch_dataset().") from exc
        images = torch.from_numpy(np.ascontiguousarray(self.images.transpose(0, 3, 1, 2)))
        labels = torch.from_numpy(self.labels.copy()).long()
        if not include_masks:
            return TensorDataset(images, labels)
        valid = torch.from_numpy(self.valid_masks.copy())
        semantic = torch.from_numpy(self.semantic_masks.copy()).long()
        return TensorDataset(images, labels, valid, semantic)

    def __post_init__(self):
        self.images = np.asarray(self.images, dtype=np.float32)
        self.labels = np.asarray(self.labels, dtype=np.int64)
        self.semantic_masks = np.asarray(self.semantic_masks, dtype=np.uint8)
        self.valid_masks = np.asarray(self.valid_masks, dtype=bool)
        self.group_ids = np.asarray(self.group_ids, dtype=np.int64)
        self.sample_seeds = np.asarray(self.sample_seeds, dtype=np.uint32)
        n = len(self.labels)
        if self.images.ndim != 4 or self.images.shape[0] != n:
            raise ValueError("images must have shape N x H x W x B")
        if self.semantic_masks.shape != self.images.shape[:3] or self.valid_masks.shape != self.images.shape[:3]:
            raise ValueError("Truth/validity masks must align with image chips")
        if self.group_ids.shape != (n,) or self.sample_seeds.shape != (n,):
            raise ValueError("Group IDs/sample seeds must align with samples")
        if self.images.shape[-1] != len(self.band_names) or not np.all(np.isfinite(self.images)):
            raise ValueError("Band names mismatch or dataset images contain non-finite values")


def generate_classification_augmentation(*, samples_per_class=100, patch_size=32,
                                          seed=0, classes=None, engine=None,
                                          day_of_year=180):
    """Generate balanced labelled patches for few-shot classification augmentation."""
    if samples_per_class < 1 or patch_size < 8:
        raise ValueError("samples_per_class must be positive and patch_size >= 8")
    if not 1 <= int(day_of_year) <= 366:
        raise ValueError("day_of_year must be in [1, 366]")
    classes = list(CLASS_NAMES) if classes is None else [int(c) for c in classes]
    if not classes or any(c not in CLASS_NAMES for c in classes):
        raise ValueError(f"classes must be selected from {sorted(CLASS_NAMES)}")
    engine = engine or SynthEngine()
    images, labels, masks, valid_masks, groups, seeds = [], [], [], [], [], []
    child_seeds = np.random.SeedSequence(seed).spawn(samples_per_class*len(classes))
    k = 0
    for class_id in classes:
        for _ in range(samples_per_class):
            child_seed = int(child_seeds[k].generate_state(1, dtype=np.uint32)[0])
            scene = None
            for attempt in range(32):
                scene_size = patch_size * engine.sensor.spatial_factor
                candidate = engine.generate_scene(size=scene_size,
                                                  seed=(child_seed + attempt) % (2**32),
                                                  center_class=class_id,
                                                  day_of_year=day_of_year)
                center = (patch_size//2, patch_size//2)
                if candidate.quality["valid_observation"][center]:
                    scene = candidate
                    used_seed = (child_seed + attempt) % (2**32)
                    break
            if scene is None:
                raise RuntimeError("Could not produce a clear labelled center pixel after 32 deterministic attempts")
            images.append(np.nan_to_num(scene.observation, nan=0.0))
            labels.append(class_id)
            masks.append(scene.truth["land_cover"])
            valid_masks.append(scene.quality["valid_observation"])
            groups.append(k)
            seeds.append(used_seed)
            k += 1
    order = np.random.default_rng(seed+991).permutation(len(labels))
    return ClassificationDataset(np.stack(images)[order], np.asarray(labels)[order],
                                  np.stack(masks)[order], np.stack(valid_masks)[order],
                                  np.asarray(groups)[order], np.asarray(seeds, dtype=np.uint32)[order],
                                  tuple(b.name for b in engine.sensor.bands),
                                  {"generator": "terraforge.synth.classification_augmentation",
                                   "seed": int(seed), "samples_per_class": int(samples_per_class),
                                   "patch_size": int(patch_size), "classes": classes,
                                   "day_of_year": int(day_of_year),
                                   "class_names": CLASS_NAMES.copy(),
                                   "sensor_profile": engine.sensor.name,
                                   "sensor_profile_version": engine.sensor.version,
                                   "sensor_maturity": engine.sensor.maturity,
                                   "canopy_model": engine.canopy_model.name,
                                   "canopy_maturity": engine.canopy_model.maturity,
                                   "spectral_library_sources": sorted({c.source for c in engine.library.curves.values()}),
                                   "spectral_library_licenses": sorted({c.license for c in engine.library.curves.values()}),
                                   "sensor_profile_source": engine.sensor.source,
                                   "base_resolution_m": engine.sensor.base_resolution_m,
                                   "band_native_resolution_m": {b.name: b.spatial_resolution_m
                                                                for b in engine.sensor.bands},
                                   "noise_std": engine.noise_std,
                                   "cloud_probability": engine.cloud_probability,
                                   "atmosphere_transmittance": engine.atmosphere_transmittance,
                                   "path_reflectance": engine.path_reflectance,
                                   "solar_zenith": float(getattr(engine, "solar_zenith", 30.0)),
                                   "cloud_policy": "cloud pixels are zero-filled in image tensor; valid_masks must be used by training/evaluation",
                                   "warning": "Synthetic samples are augmentation candidates, not substitutes for independent real validation."})


def save_dataset(dataset, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = dict(dataset.metadata)
    manifest.update({"band_names": list(dataset.band_names),
                     "image_shape": list(dataset.images.shape),
                     "label_dtype": str(dataset.labels.dtype),
                     "semantic_mask_dtype": str(dataset.semantic_masks.dtype)})
    np.savez_compressed(path, images=dataset.images, labels=dataset.labels,
                        semantic_masks=dataset.semantic_masks, valid_masks=dataset.valid_masks,
                        group_ids=dataset.group_ids, sample_seeds=dataset.sample_seeds,
                        manifest_json=np.asarray(json.dumps(manifest, sort_keys=True)))
    return path


def load_dataset(path):
    """Load a ClassificationDataset previously written by save_dataset()."""
    path = Path(path)
    with np.load(path, allow_pickle=False) as archive:
        manifest = json.loads(str(archive["manifest_json"].item()))
        band_names = tuple(manifest.pop("band_names"))
        for key in ("image_shape", "label_dtype", "semantic_mask_dtype"):
            manifest.pop(key, None)
        return ClassificationDataset(
            images=archive["images"],
            labels=archive["labels"],
            semantic_masks=archive["semantic_masks"],
            valid_masks=archive["valid_masks"],
            group_ids=archive["group_ids"],
            sample_seeds=archive["sample_seeds"],
            band_names=band_names,
            metadata=manifest,
        )


def split_dataset(dataset, *, train_fraction=0.7, val_fraction=0.15, seed=0):
    """Deterministically split a dataset into disjoint group_ids subsets."""
    if not (0.0 < train_fraction < 1.0) or not (0.0 <= val_fraction < 1.0):
        raise ValueError("train_fraction must be in (0, 1) and val_fraction in [0, 1)")
    if train_fraction + val_fraction >= 1.0:
        raise ValueError("train_fraction + val_fraction must be < 1")
    unique_groups = np.unique(dataset.group_ids)
    n_groups = unique_groups.size
    min_groups = 3 if val_fraction > 0 else 2
    if n_groups < min_groups:
        raise ValueError(f"Need at least {min_groups} unique group_ids for requested split; got {n_groups}")
    shuffled = np.random.default_rng(seed).permutation(unique_groups)
    n_train = max(1, min(n_groups - (2 if val_fraction > 0 else 1), int(np.floor(n_groups * train_fraction))))
    if val_fraction > 0:
        n_val = max(1, min(n_groups - n_train - 1, int(np.floor(n_groups * val_fraction))))
    else:
        n_val = 0
    group_splits = {
        "train": shuffled[:n_train],
        "val": shuffled[n_train:n_train + n_val],
        "test": shuffled[n_train + n_val:],
    }
    fractions = {
        "train": float(train_fraction),
        "val": float(val_fraction),
        "test": float(1.0 - train_fraction - val_fraction),
    }
    result = {}
    for split_name, groups in group_splits.items():
        mask = np.isin(dataset.group_ids, groups)
        meta = dict(dataset.metadata)
        meta["split"] = split_name
        meta["split_seed"] = int(seed)
        meta["split_fractions"] = fractions
        result[split_name] = ClassificationDataset(
            images=dataset.images[mask],
            labels=dataset.labels[mask],
            semantic_masks=dataset.semantic_masks[mask],
            valid_masks=dataset.valid_masks[mask],
            group_ids=dataset.group_ids[mask],
            sample_seeds=dataset.sample_seeds[mask],
            band_names=dataset.band_names,
            metadata=meta,
        )
    return result


def export_geotiff(scene, path, *, crs="EPSG:32610", origin=(0.0, 0.0), nodata=np.nan):
    """Export a SyntheticScene observation cube as a multi-band float32 GeoTIFF."""
    try:
        import rasterio
        from rasterio.transform import from_origin
    except ImportError as exc:
        raise ImportError(
            "GeoTIFF export requires rasterio. Install terraforge-spatial[geo]."
        ) from exc
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    obs = np.asarray(scene.observation, dtype=np.float32)
    height, width, count = obs.shape
    resolution = float(scene.metadata.get("base_resolution_m", 10.0))
    transform = from_origin(float(origin[0]), float(origin[1]), resolution, resolution)
    bands_first = np.transpose(obs, (2, 0, 1))
    if not np.isnan(nodata):
        bands_first = np.where(np.isnan(bands_first), np.float32(nodata), bands_first)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=height,
        width=width,
        count=count,
        dtype="float32",
        crs=crs,
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(bands_first)
        dst.descriptions = tuple(scene.band_names)
        tags = {
            str(k): str(scene.metadata[k])
            for k in ("generator", "sensor_profile", "day_of_year", "seed", "observation_quantity")
            if k in scene.metadata
        }
        if tags:
            dst.update_tags(**tags)
    return path
