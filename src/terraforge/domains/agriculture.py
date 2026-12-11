from dataclasses import dataclass
import numpy as np
from terraforge.core.state import SpatialState

@dataclass
class AgriculturalGrowth:
    """Toy coupled biomass-water-stress model; not an agronomic forecast."""
    width: int = 32
    height: int = 32
    growth_rate: float = 0.075
    water_recharge: float = 0.035
    water_use: float = 0.045
    stress_strength: float = 0.8
    water_diffusion: float = 0.08
    disturbance_probability: float = 0.0

    def __post_init__(self):
        if min(self.width, self.height) < 2: raise ValueError("Grid dimensions must be >= 2")
        if min(self.growth_rate, self.water_recharge, self.water_use) < 0: raise ValueError("Rates cannot be negative")
        if not 0 <= self.water_diffusion <= 0.25: raise ValueError("water_diffusion must be in [0, .25]")
        if not 0 <= self.disturbance_probability <= 1: raise ValueError("disturbance_probability must be in [0, 1]")

    def initialize(self, rng):
        shape = (self.height, self.width)
        noise = rng.normal(0, .025, shape)
        water = np.clip(.62 + noise, .2, .95)
        biomass = np.clip(.12 + noise * .2, .04, .2)
        return SpatialState({"biomass": biomass, "soil_moisture": water, "stress": np.zeros(shape), "field_id": np.ones(shape)}, metadata={"domain":"synthetic_agriculture","model":"toy_growth_v0"})

    def step(self, state, rng):
        b, w = state.get("biomass"), state.get("soil_moisture")
        p = np.pad(w, 1, mode="edge")
        lap = p[1:-1,:-2] + p[1:-1,2:] + p[:-2,1:-1] + p[2:,1:-1] - 4*w
        w = np.clip(w + self.water_diffusion*lap + self.water_recharge - self.water_use*b, 0, 1)
        season = .55 + .45*np.sin(2*np.pi*(state.time_step % 36)/36)
        water_stress = np.clip((.58-w)/.58, 0, 1)
        disturbance = (rng.random(state.shape) < self.disturbance_probability).astype(float)
        stress = np.clip(self.stress_strength*water_stress + disturbance, 0, 1)
        b = np.clip(b + self.growth_rate*season*(1-stress)*b*(1-b) - .025*disturbance, 0, 1)
        return state.with_layers({"biomass":b, "soil_moisture":w, "stress":stress})

    def metrics(self, state):
        b, s = state.get("biomass"), state.get("stress")
        return {"mean_biomass":float(b.mean()), "mean_stress":float(s.mean()), "stressed_fraction":float((s>=.5).mean()), "biomass_std":float(b.std())}
