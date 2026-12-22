"""Contract-level checks for generated scenes (not empirical realism validation)."""
from dataclasses import dataclass
import numpy as np
from .pipeline import CLASS_NAMES
from .contracts import SyntheticScene


@dataclass(frozen=True)
class SceneValidation:
    passed: bool
    checks: dict[str, bool]
    metrics: dict[str, float]
    maturity: str = "L1 software/contract verification only"

    def to_dict(self):
        return {"passed": self.passed, "checks": dict(self.checks),
                "metrics": dict(self.metrics), "maturity": self.maturity}


def validate_scene(scene: SyntheticScene):
    """Check array, label, mask and reflectance invariants without claiming realism."""
    obs = scene.observation
    valid = scene.quality.get("valid_observation")
    cloud = scene.quality.get("cloud")
    labels = scene.truth.get("land_cover")
    checks = {
        "observation_shape": obs.ndim == 3 and obs.shape[-1] == len(scene.band_names),
        "truth_alignment": all(np.asarray(v).shape == obs.shape[:2] for v in scene.truth.values()),
        "surface_reflectance_finite": np.isfinite(scene.surface_reflectance).all(),
        "surface_reflectance_bounds": bool(np.all((scene.surface_reflectance >= 0) &
                                                   (scene.surface_reflectance <= 1))),
        "valid_observations_finite": bool(valid is not None and np.isfinite(obs[valid]).all()),
        "valid_observations_bounds": bool(
            valid is not None
            and np.isfinite(obs[valid]).all()
            and np.all((obs[valid] >= 0) & (obs[valid] <= 1))
        ),
        "cloud_observations_missing": bool(cloud is not None and np.isnan(obs[cloud]).all()),
        "mask_complement": bool(valid is not None and cloud is not None and np.array_equal(valid, ~cloud)),
        "known_land_cover_classes": bool(labels is not None and set(np.unique(labels)).issubset(CLASS_NAMES)),
        "nonnegative_lai": bool("lai" in scene.truth and np.all(scene.truth["lai"] >= 0)),
    }
    finite_values = obs[np.isfinite(obs)]
    metrics = {
        "valid_fraction": float(valid.mean()) if valid is not None else 0.0,
        "cloud_fraction": float(cloud.mean()) if cloud is not None else 0.0,
        "observation_min": float(finite_values.min()) if finite_values.size else float("nan"),
        "observation_max": float(finite_values.max()) if finite_values.size else float("nan"),
        "class_count": float(len(np.unique(labels))) if labels is not None else 0.0,
    }
    return SceneValidation(all(checks.values()), checks, metrics)
