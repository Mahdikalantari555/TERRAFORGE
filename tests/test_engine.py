import numpy as np
import pytest
from terraforge import Experiment, Parameter, SpatialState, run_sweep
from terraforge.domains import AgriculturalGrowth, SpatialDiffusion
from terraforge.eo import MultispectralSensor

def test_state_validation():
    with pytest.raises(ValueError): SpatialState({"a":np.zeros((2,2)),"b":np.zeros((3,3))})
def test_seed_reproducibility():
    m=AgriculturalGrowth(12,10,disturbance_probability=.03)
    a=Experiment(m,8,19).run(); b=Experiment(m,8,19).run()
    np.testing.assert_array_equal(a.final_state.get("biomass"),b.final_state.get("biomass"))
def test_history_has_initial_and_each_step():
    r=Experiment(AgriculturalGrowth(8,8),5,2).run()
    assert len(r.history)==6 and r.final_state.time_step==5
def test_parameter_sweep_isolated():
    m=AgriculturalGrowth(8,8)
    out=run_sweep(m,[Parameter("growth_rate",(.03,.08))],steps=4,seed=3)
    assert len(out)==2 and m.growth_rate==.075
def test_diffusion_spreads():
    r=Experiment(SpatialDiffusion(15,15,.2),6,1).run()
    a=r.final_state.get("concentration")
    assert np.all(a>=0) and np.count_nonzero(a)>1 and a.max()<1
def test_sensor_and_truth_contract():
    s=Experiment(AgriculturalGrowth(9,11),4,5).run().final_state
    o=MultispectralSensor(5,cloud_probability=.2).observe(s)
    assert o.reflectance.shape==(6,11,9)
    assert np.array_equal(o.valid_mask,~o.cloud_mask)
    assert "stress" in o.truth
