from dataclasses import dataclass
import numpy as np
from terraforge.core.state import SpatialState

@dataclass
class SpatialDiffusion:
    """Explicit 2-D diffusion with optional source injection."""
    width: int = 32
    height: int = 32
    diffusion: float = .15
    decay: float = .01
    source_strength: float = 0.
    source_x: int | None = None
    source_y: int | None = None
    def __post_init__(self):
        if min(self.width,self.height)<2: raise ValueError("Grid dimensions must be >= 2")
        if not 0 <= self.diffusion <= .25: raise ValueError("diffusion must be in [0,.25]")
        if not 0 <= self.decay <= 1: raise ValueError("decay must be in [0,1]")
    def initialize(self,rng):
        a=np.zeros((self.height,self.width)); a[self.height//2,self.width//2]=1.
        return SpatialState({"concentration":a},metadata={"domain":"spatial_diffusion"})
    def step(self,state,rng):
        a=state.get("concentration"); p=np.pad(a,1,mode="edge")
        lap=p[1:-1,:-2]+p[1:-1,2:]+p[:-2,1:-1]+p[2:,1:-1]-4*a
        out=np.maximum(0,a+self.diffusion*lap-self.decay*a)
        if self.source_strength:
            x=self.width//2 if self.source_x is None else self.source_x
            y=self.height//2 if self.source_y is None else self.source_y
            if not (0<=x<self.width and 0<=y<self.height): raise ValueError("Source outside grid")
            out[y,x]+=self.source_strength
        return state.with_layers({"concentration":out})
    def metrics(self,state):
        a=state.get("concentration")
        return {"total_mass":float(a.sum()),"peak":float(a.max()),"occupied_fraction":float((a>1e-6).mean())}
