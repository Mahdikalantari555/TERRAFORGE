import argparse, json
from terraforge.core import Experiment
from terraforge.domains import AgriculturalGrowth, SpatialDiffusion
from terraforge.eo import MultispectralSensor


def main():
    p=argparse.ArgumentParser(prog="terraforge"); sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("demo","diffusion"):
        q=sub.add_parser(name); q.add_argument("--seed",type=int,default=7); q.add_argument("--steps",type=int,default=24); q.add_argument("--size",type=int,default=48)
    s=sub.add_parser("synth-augment", help="generate a labelled synthetic multispectral classification dataset")
    s.add_argument("--seed", type=int, default=2026)
    s.add_argument("--samples-per-class", type=int, default=50)
    s.add_argument("--patch-size", type=int, default=32)
    s.add_argument("--output", default="synthetic_training.npz")
    a=p.parse_args()
    if a.cmd=="demo":
        r=Experiment(AgriculturalGrowth(a.size,a.size,disturbance_probability=.002),a.steps,a.seed).run()
        o=MultispectralSensor(a.seed).observe(r.final_state)
        out={"experiment":"synthetic_agricultural_eo","steps":r.steps,"metrics":r.metrics,"observation_shape":list(o.reflectance.shape),"bands":o.bands,"cloud_fraction":float(o.cloud_mask.mean()),"truth_layers":sorted(o.truth)}
    elif a.cmd=="diffusion":
        r=Experiment(SpatialDiffusion(a.size,a.size),a.steps,a.seed).run(); out={"experiment":"spatial_diffusion","steps":r.steps,"metrics":r.metrics}
    else:
        from terraforge.synth import generate_classification_augmentation, save_dataset
        dataset = generate_classification_augmentation(samples_per_class=a.samples_per_class,
                                                        patch_size=a.patch_size, seed=a.seed)
        save_dataset(dataset, a.output)
        out={"experiment":"synth_classification_augmentation","output":a.output,
             "images":list(dataset.images.shape),"classes":{str(int(k)):int(v) for k,v in zip(*__import__("numpy").unique(dataset.labels,return_counts=True))},
             "bands":dataset.band_names}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
