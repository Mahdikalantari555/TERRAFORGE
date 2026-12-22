import argparse
import json
from pathlib import Path
import numpy as np
from terraforge.core import Experiment
from terraforge.domains import AgriculturalGrowth, SpatialDiffusion
from terraforge.eo import MultispectralSensor


def main():
    p = argparse.ArgumentParser(prog="terraforge")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("demo", "diffusion"):
        q = sub.add_parser(name)
        q.add_argument("--seed", type=int, default=7)
        q.add_argument("--steps", type=int, default=24)
        q.add_argument("--size", type=int, default=48)
    s = sub.add_parser("synth-augment", help="generate a labelled synthetic multispectral classification dataset")
    s.add_argument("--seed", type=int, default=2026)
    s.add_argument("--samples-per-class", type=int, default=50)
    s.add_argument("--patch-size", type=int, default=32)
    s.add_argument("--output", default="synthetic_training.npz")
    s.add_argument("--sensor", choices=("generic", "sentinel2-nominal", "csv", "s2-xlsx"), default="generic")
    s.add_argument("--srf-path", default=None, help="path to SRF CSV or official Sentinel-2 XLSX workbook")
    s.add_argument("--spacecraft", choices=("S2A", "S2B", "S2C"), default="S2A")
    s.add_argument("--model", choices=("reference", "prosail-lut"), default="reference")
    s.add_argument("--lut-samples", type=int, default=64)
    s.add_argument("--noise-std", type=float, default=0.003)
    s.add_argument("--cloud-probability", type=float, default=0.02)
    s.add_argument("--solar-zenith", type=float, default=30.0)
    s.add_argument("--day-of-year", type=int, default=180)
    s.add_argument("--world-mode", choices=("voronoi", "parcels"), default="voronoi")
    a = p.parse_args()
    if a.cmd == "demo":
        r = Experiment(AgriculturalGrowth(a.size, a.size, disturbance_probability=.002), a.steps, a.seed).run()
        o = MultispectralSensor(a.seed).observe(r.final_state)
        out = {"experiment": "synthetic_agricultural_eo", "steps": r.steps, "metrics": r.metrics,
               "observation_shape": list(o.reflectance.shape), "bands": o.bands,
               "cloud_fraction": float(o.cloud_mask.mean()), "truth_layers": sorted(o.truth)}
    elif a.cmd == "diffusion":
        r = Experiment(SpatialDiffusion(a.size, a.size), a.steps, a.seed).run()
        out = {"experiment": "spatial_diffusion", "steps": r.steps, "metrics": r.metrics}
    else:
        from terraforge.synth import (
            LUTCanopy, ProSAILCanopy, SynthEngine, build_lookup_table,
            generate_classification_augmentation, generic_multispectral_profile,
            save_dataset, sensor_profile_from_csv, sentinel2_nominal_profile,
            sentinel2_profile_from_xlsx,
        )
        if a.sensor == "generic":
            sensor = generic_multispectral_profile()
        elif a.sensor == "sentinel2-nominal":
            sensor = sentinel2_nominal_profile()
        elif a.sensor == "csv":
            if not a.srf_path:
                p.error("--srf-path is required when --sensor is csv")
            sensor = sensor_profile_from_csv(
                a.srf_path, name=Path(a.srf_path).stem, version="1.0", source=str(a.srf_path)
            )
        else:
            if not a.srf_path:
                p.error("--srf-path is required when --sensor is s2-xlsx")
            sensor = sentinel2_profile_from_xlsx(a.srf_path, spacecraft=a.spacecraft)
        if a.model == "reference":
            canopy_model = None
        else:
            lut = build_lookup_table(a.lut_samples, seed=a.seed, model=ProSAILCanopy())
            canopy_model = LUTCanopy(lut)
        engine = SynthEngine(
            sensor=sensor,
            canopy_model=canopy_model,
            noise_std=a.noise_std,
            cloud_probability=a.cloud_probability,
            solar_zenith=a.solar_zenith,
            world_mode=a.world_mode,
        )
        dataset = generate_classification_augmentation(
            samples_per_class=a.samples_per_class,
            patch_size=a.patch_size,
            seed=a.seed,
            engine=engine,
            day_of_year=a.day_of_year,
        )
        save_dataset(dataset, a.output)
        out = {
            "experiment": "synth_classification_augmentation",
            "output": a.output,
            "images": list(dataset.images.shape),
            "classes": {str(int(k)): int(v) for k, v in zip(*np.unique(dataset.labels, return_counts=True))},
            "bands": dataset.band_names,
            "sensor_profile": engine.sensor.name,
            "canopy_model": engine.canopy_model.name,
            "solar_zenith": engine.solar_zenith,
            "day_of_year": a.day_of_year,
            "noise_std": engine.noise_std,
            "cloud_probability": engine.cloud_probability,
            "world_mode": engine.world_mode,
        }
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
