import argparse, json
from terraforge.core import Experiment
from terraforge.domains import AgriculturalGrowth, SpatialDiffusion
from terraforge.eo import MultispectralSensor

def main():
    p=argparse.ArgumentParser(prog="terraforge"); sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("demo","diffusion"):
        q=sub.add_parser(name); q.add_argument("--seed",type=int,default=7); q.add_argument("--steps",type=int,default=24); q.add_argument("--size",type=int,default=48)
    a=p.parse_args()
    if a.cmd=="demo":
        r=Experiment(AgriculturalGrowth(a.size,a.size,disturbance_probability=.002),a.steps,a.seed).run()
        o=MultispectralSensor(a.seed).observe(r.final_state)
        out={"experiment":"synthetic_agricultural_eo","steps":r.steps,"metrics":r.metrics,"observation_shape":list(o.reflectance.shape),"bands":o.bands,"cloud_fraction":float(o.cloud_mask.mean()),"truth_layers":sorted(o.truth)}
    else:
        r=Experiment(SpatialDiffusion(a.size,a.size),a.steps,a.seed).run(); out={"experiment":"spatial_diffusion","steps":r.steps,"metrics":r.metrics}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
