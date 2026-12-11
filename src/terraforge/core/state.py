from dataclasses import dataclass, field
import numpy as np

@dataclass
class SpatialState:
    """Aligned finite 2-D layers describing a spatial world at one time step."""
    layers: dict[str, np.ndarray]
    time_step: int = 0
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self):
        if not self.layers:
            raise ValueError("SpatialState requires at least one layer")
        out, shape = {}, None
        for name, value in self.layers.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Layer names must be non-empty strings")
            arr = np.asarray(value, dtype=np.float64)
            if arr.ndim != 2:
                raise ValueError(f"Layer {name!r} must be 2-D")
            if shape is None: shape = arr.shape
            if arr.shape != shape: raise ValueError("All layers must share one shape")
            if not np.isfinite(arr).all(): raise ValueError(f"Layer {name!r} has non-finite values")
            out[name] = arr.copy()
        if self.time_step < 0: raise ValueError("time_step cannot be negative")
        self.layers = out

    @property
    def shape(self):
        return next(iter(self.layers.values())).shape

    def get(self, name):
        try: return self.layers[name]
        except KeyError as exc: raise KeyError(f"Unknown layer: {name}") from exc

    def with_layers(self, updates, *, time_step=None):
        merged = {k: v.copy() for k, v in self.layers.items()}
        merged.update(updates)
        return SpatialState(merged, self.time_step + 1 if time_step is None else time_step, self.metadata.copy())

    def copy(self):
        return SpatialState(self.layers, self.time_step, self.metadata.copy())
