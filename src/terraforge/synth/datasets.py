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
                                          seed=0, classes=None, engine=None):
    """Generate balanced labelled patches for few-shot classification augmentation."""
    if samples_per_class < 1 or patch_size < 8:
        raise ValueError("samples_per_class must be positive and patch_size >= 8")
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
                                                  center_class=class_id)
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
                                   "class_names": CLASS_NAMES.copy(),
                                   "sensor_profile": engine.sensor.name,
                                   "sensor_profile_version": engine.sensor.version,
                                   "sensor_maturity": engine.sensor.maturity,
                                   "canopy_model": engine.canopy_model.name,
                                   "canopy_maturity": engine.canopy_model.maturity,
                                   "spectral_library_sources": sorted({c.source for c in engine.library.curves.values()}),
                                   "spectral_library_licenses": sorted({c.license for c in engine.library.curves.values()}),
                                   "sensor_profile_source": engine.sensor.source,
                                   "noise_std": engine.noise_std,
                                   "cloud_probability": engine.cloud_probability,
                                   "atmosphere_transmittance": engine.atmosphere_transmittance,
                                   "path_reflectance": engine.path_reflectance,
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
