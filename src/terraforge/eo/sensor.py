from dataclasses import dataclass
import numpy as np
from terraforge.core.state import SpatialState

@dataclass
class MultispectralObservation:
    reflectance: np.ndarray
    bands: tuple[str,...]
    cloud_mask: np.ndarray
    valid_mask: np.ndarray
    truth: dict[str,np.ndarray]
    metadata: dict[str,object]

@dataclass
class MultispectralSensor:
    """Transparent toy optical model, not calibrated satellite physics."""
    seed: int = 0
    noise_std: float = .005
    cloud_probability: float = .05
    bands: tuple[str,...] = ("blue","green","red","nir","swir1","swir2")
    soil = np.array([.12,.17,.22,.28,.31,.27])
    vegetation = np.array([.035,.07,.04,.48,.22,.12])
    dry_vegetation = np.array([.08,.12,.11,.28,.29,.24])
    def __post_init__(self):
        if self.noise_std<0: raise ValueError("noise_std cannot be negative")
        if not 0<=self.cloud_probability<=1: raise ValueError("cloud_probability must be in [0,1]")
        if len(self.bands)!=6: raise ValueError("Exactly six bands are supported in this baseline")
    def observe(self,state):
        if "biomass" not in state.layers: raise ValueError("Requires biomass layer")
        rng=np.random.default_rng(self.seed+state.time_step)
        b=np.clip(state.get("biomass"),0,1)
        s=np.clip(state.layers.get("stress",np.zeros(state.shape)),0,1)
        spec=(1-b)[None]*self.soil[:,None,None]+(b*(1-s))[None]*self.vegetation[:,None,None]+(b*s)[None]*self.dry_vegetation[:,None,None]
        refl=np.clip(spec+rng.normal(0,self.noise_std,spec.shape),0,1).astype(np.float32)
        cloud=rng.random(state.shape)<self.cloud_probability
        return MultispectralObservation(refl,self.bands,cloud,~cloud,{k:v.copy() for k,v in state.layers.items()},{"sensor_model":"toy_multispectral_v0","seed":self.seed+state.time_step,"not_sensor_calibrated":True})
