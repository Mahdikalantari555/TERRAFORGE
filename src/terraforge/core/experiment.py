from dataclasses import dataclass, replace
from itertools import product
import numpy as np
from .model import SpatialProcess
from .state import SpatialState

@dataclass(frozen=True)
class Parameter:
    name: str
    values: tuple
    def __post_init__(self):
        if not self.name or not self.values: raise ValueError("Parameter needs a name and values")

@dataclass
class ExperimentResult:
    seed: int
    steps: int
    final_state: SpatialState
    history: list[dict[str, float]]
    metrics: dict[str, float]
    configuration: dict

@dataclass
class Experiment:
    model: SpatialProcess
    steps: int
    seed: int = 0
    configuration: dict | None = None
    def __post_init__(self):
        if self.steps < 0: raise ValueError("steps cannot be negative")
        if self.configuration is None: self.configuration = {}
    def run(self):
        rng = np.random.default_rng(self.seed)
        state = self.model.initialize(rng)
        history = [self.model.metrics(state)]
        for _ in range(self.steps):
            state = self.model.step(state, rng)
            history.append(self.model.metrics(state))
        return ExperimentResult(self.seed, self.steps, state, history, self.model.metrics(state), dict(self.configuration))

def run_sweep(model, parameters, *, steps, seed=0):
    params = tuple(parameters)
    names = [p.name for p in params]
    if len(names) != len(set(names)): raise ValueError("Parameter names must be unique")
    combos = product(*(p.values for p in params)) if params else [()]
    results = []
    for i, values in enumerate(combos):
        config = dict(zip(names, values, strict=True))
        candidate = replace(model)
        for name, value in config.items():
            if not hasattr(candidate, name): raise AttributeError(f"Model has no parameter {name!r}")
            setattr(candidate, name, value)
        results.append(Experiment(candidate, steps, seed + i, config).run())
    return results
