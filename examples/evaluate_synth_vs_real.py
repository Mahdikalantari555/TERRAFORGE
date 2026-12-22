#!/usr/bin/env python3
"""Evaluate TERRAFORGE synthetic imagery against a real multispectral NPZ chip.

Zero-download, reusable comparison utility. Pure NumPy is required for spectral
metrics (per-class centroid SAM, NDVI, NDWI, NDMI, and B12:B11 ratio). When
``scikit-learn`` is installed, this script additionally reports 5-fold domain-
classifier AUC, zero-shot transfer, and spatially split few-shot augmentation
benchmarks.

Expected ``--real-npz`` schema:
  - ``bands``: 1-D array of band names (e.g. ``['B01', ..., 'B12', 'SCL']``)
  - One 2-D float array per band name matching ``bands`` (surface reflectance)
  - Optional ``SCL`` 2-D integer array (Sentinel-2 Scene Classification Layer)
  - Optional ``sun_zenith`` scalar (degrees) and ``datetime`` ISO string

Important caveat:
  Heuristic SCL + spectral-index pseudo-labels derived from a single real
  chip are NOT authoritative field ground truth. Treat these metrics as
  diagnostic realism checks rather than operational validation.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from terraforge.synth import (
    LUTCanopy,
    ProSAILCanopy,
    ReferenceCanopy,
    SpectralLibrary,
    SynthEngine,
    build_lookup_table,
    generate_classification_augmentation,
    generic_multispectral_profile,
    sensor_profile_from_csv,
    sentinel2_nominal_profile,
    sentinel2_profile_from_xlsx,
)
from terraforge.synth.pipeline import CLASS_NAMES

EXCLUDED_KEYS = {"SCL", "mask", "valid_mask", "qa"}


def _safe_norm_diff(a: np.ndarray, b: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    denom = a + b
    return (a - b) / np.where(np.abs(denom) < eps, eps, denom)


def _sam_deg(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-12 or nb < 1e-12:
        return float("nan")
    cos_ang = float(np.clip(np.dot(a, b) / (na * nb), -1.0, 1.0))
    return math.degrees(math.acos(cos_ang))


def _band_lookup(band_names: list[str], candidates: tuple[str, ...]) -> int | None:
    lower_map = {b.lower(): i for i, b in enumerate(band_names)}
    for cand in candidates:
        idx = lower_map.get(cand.lower())
        if idx is not None:
            return idx
    return None


def compute_spectral_indices(x: np.ndarray, band_names: list[str]) -> dict[str, np.ndarray]:
    """Compute available spectral indices using pure NumPy."""
    out: dict[str, np.ndarray] = {"mean_refl": np.mean(x, axis=1)}
    i_green = _band_lookup(band_names, ("B03", "green"))
    i_red = _band_lookup(band_names, ("B04", "red"))
    i_nir = _band_lookup(band_names, ("B08", "nir"))
    i_nir_n = _band_lookup(band_names, ("B8A", "B08", "nir"))
    i_swir1 = _band_lookup(band_names, ("B11", "swir1"))
    i_swir2 = _band_lookup(band_names, ("B12", "swir2"))
    if i_nir is not None and i_red is not None:
        out["ndvi"] = _safe_norm_diff(x[:, i_nir], x[:, i_red])
    if i_green is not None and i_nir is not None:
        out["ndwi"] = _safe_norm_diff(x[:, i_green], x[:, i_nir])
    if i_nir_n is not None and i_swir1 is not None:
        out["ndmi"] = _safe_norm_diff(x[:, i_nir_n], x[:, i_swir1])
    if i_swir2 is not None and i_swir1 is not None:
        out["b12_b11"] = x[:, i_swir2] / np.maximum(x[:, i_swir1], 1e-6)
    return out


def build_pseudo_labels(
    cube: np.ndarray,
    band_names: list[str],
    scl: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[str, int], str]:
    """Build non-overlapping heuristic pseudo-labels from spectral indices (and optional SCL)."""
    i_blue = _band_lookup(band_names, ("B02", "blue"))
    i_green = _band_lookup(band_names, ("B03", "green"))
    i_red = _band_lookup(band_names, ("B04", "red"))
    i_nir = _band_lookup(band_names, ("B08", "nir"))
    i_swir1 = _band_lookup(band_names, ("B11", "swir1"))
    if None in (i_blue, i_green, i_red, i_nir):
        raise ValueError(
            f"Real NPZ must contain blue/green/red/nir bands for pseudo-labeling; got {band_names}"
        )
    b_blue = cube[:, :, i_blue]
    b_green = cube[:, :, i_green]
    b_red = cube[:, :, i_red]
    b_nir = cube[:, :, i_nir]
    b_swir1 = cube[:, :, i_swir1] if i_swir1 is not None else None
    ndvi = _safe_norm_diff(b_nir, b_red)
    ndwi = _safe_norm_diff(b_green, b_nir)
    vis = (b_blue + b_green + b_red) / 3.0

    if scl is not None:
        scl_water = scl == 6
        scl_veg = scl == 4
        scl_bare = scl == 5
        mode = "SCL + spectral-index heuristic pseudo-labels (NOT ground truth)"
    else:
        scl_water = np.ones(cube.shape[:2], dtype=bool)
        scl_veg = np.ones(cube.shape[:2], dtype=bool)
        scl_bare = np.ones(cube.shape[:2], dtype=bool)
        mode = "spectral-index-only heuristic pseudo-labels (no SCL; NOT ground truth)"

    swir_water = (b_swir1 < 0.08) if b_swir1 is not None else True
    swir_soil = (b_swir1 > b_nir) if b_swir1 is not None else True
    swir_dry = (b_swir1 > 0.18) if b_swir1 is not None else True

    masks = {
        0: scl_water & (ndwi > 0.10) & (ndvi < 0.00) & swir_water,
        1: scl_veg & (ndvi > 0.55) & (b_nir > 0.25),
        2: scl_bare & (ndvi >= 0.05) & (ndvi < 0.22) & swir_soil & (b_red > b_blue * 1.60),
        3: scl_bare & (ndvi >= -0.05) & (ndvi < 0.20) & (vis > 0.14) & (b_red <= b_blue * 1.45),
        4: scl_bare & (ndvi >= 0.22) & (ndvi < 0.45) & swir_dry,
    }
    labels = np.full(cube.shape[:2], -1, dtype=np.int64)
    counts: dict[str, int] = {}
    for cid, mask in masks.items():
        # Preserve disjointness deterministically if a mask overlaps (e.g. without SCL).
        clean_mask = mask & (labels == -1)
        labels[clean_mask] = cid
        counts[CLASS_NAMES[cid]] = int(clean_mask.sum())
    return labels, counts, mode


def load_real_npz(path: Path) -> tuple[np.ndarray, list[str], np.ndarray | None, dict[str, Any]]:
    with np.load(path, allow_pickle=False) as archive:
        if "bands" not in archive.files:
            raise ValueError(f"{path} is missing required 'bands' array")
        raw_bands = [str(b) for b in archive["bands"].tolist()]
        band_names = [b for b in raw_bands if b not in EXCLUDED_KEYS and b in archive.files]
        if not band_names:
            raise ValueError(f"{path} contains no spectral band arrays matching 'bands'")
        cube = np.stack([archive[b] for b in band_names], axis=-1).astype(np.float32)
        scl = archive["SCL"].astype(np.int32) if "SCL" in archive.files else None
        meta: dict[str, Any] = {}
        if "sun_zenith" in archive.files:
            meta["sun_zenith"] = float(np.asarray(archive["sun_zenith"]).item())
        if "datetime" in archive.files:
            meta["datetime"] = str(np.asarray(archive["datetime"]).item())
        if "item_id" in archive.files:
            meta["item_id"] = str(np.asarray(archive["item_id"]).item())
    return cube, band_names, scl, meta


def build_sensor(args: argparse.Namespace):
    if args.sensor == "sentinel2-nominal":
        return sentinel2_nominal_profile()
    if args.sensor == "generic":
        return generic_multispectral_profile()
    if args.sensor == "csv":
        if not args.srf_path:
            raise ValueError("--srf-path is required when --sensor csv")
        return sensor_profile_from_csv(
            args.srf_path,
            name=Path(args.srf_path).stem,
            version="user-csv",
            source=str(args.srf_path),
        )
    if args.sensor == "s2-xlsx":
        if not args.srf_path:
            raise ValueError("--srf-path is required when --sensor s2-xlsx")
        return sentinel2_profile_from_xlsx(args.srf_path, spacecraft=args.spacecraft)
    raise ValueError(f"Unsupported --sensor: {args.sensor!r}")


def build_canopy_model(args: argparse.Namespace, library: SpectralLibrary):
    if args.model == "reference":
        return ReferenceCanopy(library)
    if args.model == "prosail-lut":
        prosail = ProSAILCanopy()
        lut = build_lookup_table(n_samples=args.lut_samples, seed=args.seed, model=prosail)
        return LUTCanopy(lut, neighbors=4)
    raise ValueError(f"Unsupported --model: {args.model!r}")


def _infer_day_of_year(meta: dict[str, Any], default: int = 180) -> int:
    raw = meta.get("datetime")
    if not raw:
        return default
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return int(dt.timetuple().tm_yday)
    except ValueError:
        return default


def _balanced_real_sample(
    cube: np.ndarray, labels: np.ndarray, per_class: int, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    xs, ys = [], []
    for cid in sorted(CLASS_NAMES):
        idx = np.argwhere(labels == cid)
        if len(idx) == 0:
            continue
        take = min(per_class, len(idx))
        chosen = rng.choice(len(idx), size=take, replace=False)
        pts = idx[chosen]
        xs.append(cube[pts[:, 0], pts[:, 1]])
        ys.append(np.full(take, cid, dtype=np.int64))
    return np.vstack(xs), np.concatenate(ys)


def evaluate_spectral_metrics(
    real_cube: np.ndarray,
    real_labels: np.ndarray,
    synth_x: np.ndarray,
    synth_y: np.ndarray,
    band_names: list[str],
) -> dict[str, Any]:
    per_class: dict[str, Any] = {}
    sams: list[float] = []
    for cid, cname in CLASS_NAMES.items():
        rm = real_labels == cid
        sm = synth_y == cid
        if not rm.any() or not sm.any():
            continue
        xr = real_cube[rm]
        xs = synth_x[sm]
        sam = _sam_deg(xr.mean(axis=0), xs.mean(axis=0))
        sams.append(sam)
        r_idx = {k: round(float(np.mean(v)), 4) for k, v in compute_spectral_indices(xr, band_names).items()}
        s_idx = {k: round(float(np.mean(v)), 4) for k, v in compute_spectral_indices(xs, band_names).items()}
        per_class[cname] = {
            "n_real": int(rm.sum()),
            "n_synth": int(sm.sum()),
            "centroid_sam_deg": round(sam, 3),
            "real_indices": r_idx,
            "synth_indices": s_idx,
        }
    return {
        "macro_sam_deg": round(float(np.mean(sams)), 3) if sams else float("nan"),
        "per_class": per_class,
    }


def evaluate_sklearn_metrics(
    real_cube: np.ndarray,
    real_labels: np.ndarray,
    synth_x: np.ndarray,
    synth_y: np.ndarray,
    *,
    samples_per_class: int,
    seed: int,
    n_seeds: int,
    rf_trees: int,
    n_grid: tuple[int, ...] = (3, 5, 10, 25),
) -> dict[str, Any] | None:
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
        from sklearn.model_selection import StratifiedKFold
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        return None

    # 1. Domain-classifier 5-fold AUC (real vs synthetic)
    x_rb, y_rb = _balanced_real_sample(real_cube, real_labels, samples_per_class, seed)
    present_classes = sorted(set(y_rb.tolist()) & set(synth_y.tolist()))
    if len(present_classes) < 2:
        return {"skipped": "fewer than 2 common classes present in real pseudo-labels"}

    def _auc(xr: np.ndarray, xs: np.ndarray, s: int) -> dict[str, float]:
        X = np.vstack([xr, xs])
        y = np.concatenate([np.ones(len(xr), dtype=int), np.zeros(len(xs), dtype=int)])
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=s)
        out: dict[str, float] = {}
        for name, clf in (
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=s))),
            ("rf", RandomForestClassifier(n_estimators=rf_trees, random_state=s, n_jobs=1)),
        ):
            aucs = []
            for tr, va in skf.split(X, y):
                clf.fit(X[tr], y[tr])
                aucs.append(float(roc_auc_score(y[va], clf.predict_proba(X[va])[:, 1])))
            out[name] = round(float(np.mean(aucs)), 4)
        return out

    domain_auc: dict[str, Any] = {"overall": _auc(x_rb, synth_x, seed), "per_class": {}}
    for cid in present_classes:
        xr = x_rb[y_rb == cid]
        xs = synth_x[synth_y == cid]
        if len(xr) >= 5 and len(xs) >= 5:
            domain_auc["per_class"][CLASS_NAMES[cid]] = _auc(xr, xs, seed + cid)

    # 2. Spatial split (top rows train, ~6% buffer gap, bottom rows test)
    h = real_cube.shape[0]
    buffer_rows = max(4, min(32, h // 16))
    train_end = (h - buffer_rows) // 2
    test_start = train_end + buffer_rows
    top_cube, top_labels = real_cube[:train_end], real_labels[:train_end]
    bot_cube, bot_labels = real_cube[test_start:], real_labels[test_start:]
    test_mask = np.isin(bot_labels, present_classes)
    X_test, y_test = bot_cube[test_mask], bot_labels[test_mask]

    # Zero-shot transfer (synthetic only -> held-out real)
    zero_shot: dict[str, dict[str, float]] = {}
    for name, clf in (
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=seed))),
        ("rf", RandomForestClassifier(n_estimators=rf_trees, random_state=seed, n_jobs=1)),
    ):
        clf.fit(synth_x, synth_y)
        pred = clf.predict(X_test)
        zero_shot[name] = {
            "macro_f1": round(float(f1_score(y_test, pred, average="macro")), 4),
            "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        }

    # Few-shot augmentation (only classes with enough pixels in train strip)
    train_pool = {cid: top_cube[top_labels == cid] for cid in present_classes}
    max_avail = min(len(v) for v in train_pool.values())
    active_n = [n for n in n_grid if n <= max_avail]
    few_shot: dict[str, dict[str, Any]] = {"logreg": {}, "rf": {}}
    conditions = ("real_only", "real+synth_1x", "real+jitter_1x")

    for n_real in active_n:
        scores: dict[str, dict[str, dict[str, list[float]]]] = {
            m: {c: {"macro_f1": [], "accuracy": []} for c in conditions}
            for m in ("logreg", "rf")
        }
        for s in range(n_seeds):
            rng = np.random.default_rng(seed + 1000 * n_real + s)
            xr_parts, yr_parts, xs_parts, ys_parts, jit_parts = [], [], [], [], []
            for cid in present_classes:
                pool = train_pool[cid]
                sub = pool[rng.choice(len(pool), size=n_real, replace=False)]
                xr_parts.append(sub)
                yr_parts.append(np.full(n_real, cid, dtype=np.int64))
                sidx = np.flatnonzero(synth_y == cid)
                xs_parts.append(synth_x[rng.choice(sidx, size=n_real, replace=(n_real > len(sidx)))])
                ys_parts.append(np.full(n_real, cid, dtype=np.int64))
                band_std = np.std(sub, axis=0, ddof=1) if len(sub) > 1 else np.full(sub.shape[1], 0.01)
                band_std = np.maximum(band_std, 1e-4)
                jit_parts.append(np.clip(sub + rng.normal(0.0, 0.15 * band_std, size=sub.shape), 0.0, 1.5))
            X_real = np.vstack(xr_parts)
            y_real = np.concatenate(yr_parts)
            datasets = {
                "real_only": (X_real, y_real),
                "real+synth_1x": (np.vstack([X_real, np.vstack(xs_parts)]), np.concatenate([y_real, np.concatenate(ys_parts)])),
                "real+jitter_1x": (np.vstack([X_real, np.vstack(jit_parts)]), np.concatenate([y_real, y_real])),
            }
            for cname, (Xtr, ytr) in datasets.items():
                lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=s))
                lr.fit(Xtr, ytr)
                pred_lr = lr.predict(X_test)
                scores["logreg"][cname]["macro_f1"].append(float(f1_score(y_test, pred_lr, average="macro")))
                scores["logreg"][cname]["accuracy"].append(float(accuracy_score(y_test, pred_lr)))

                rf = RandomForestClassifier(n_estimators=rf_trees, random_state=s, n_jobs=1)
                rf.fit(Xtr, ytr)
                pred_rf = rf.predict(X_test)
                scores["rf"][cname]["macro_f1"].append(float(f1_score(y_test, pred_rf, average="macro")))
                scores["rf"][cname]["accuracy"].append(float(accuracy_score(y_test, pred_rf)))

        for m in ("logreg", "rf"):
            few_shot[m][str(n_real)] = {
                c: {
                    "macro_f1_mean": round(float(np.mean(scores[m][c]["macro_f1"])), 4),
                    "macro_f1_std": round(float(np.std(scores[m][c]["macro_f1"])), 4),
                    "accuracy_mean": round(float(np.mean(scores[m][c]["accuracy"])), 4),
                }
                for c in conditions
            }

    return {
        "split": {
            "train_rows": [0, int(train_end)],
            "buffer_rows": [int(train_end), int(test_start)],
            "test_rows": [int(test_start), int(h)],
            "test_total": int(len(y_test)),
            "n_seeds": int(n_seeds),
            "rf_trees": int(rf_trees),
        },
        "domain_auc": domain_auc,
        "zero_shot": zero_shot,
        "few_shot": few_shot,
    }


def _print_report(report: dict[str, Any]) -> None:
    print(f"Real chip: {report['real_npz']} | item={report['real_meta'].get('item_id', 'n/a')}")
    print(f"Labels:    {report['pseudo_label_mode']}")
    print(f"           counts={report['pseudo_label_counts']}")
    print(
        f"Synthetic: sensor={report['synth_config']['sensor_profile']} "
        f"model={report['synth_config']['model']} "
        f"bands={len(report['common_bands'])} ({', '.join(report['common_bands'])})"
    )
    print(
        f"           solar_zenith={report['synth_config']['solar_zenith']:.2f} deg, "
        f"day_of_year={report['synth_config']['day_of_year']}, "
        f"samples/class={report['synth_config']['samples_per_class']}"
    )
    print("\n--- Spectral Metrics (pure NumPy) ---")
    print(f"Macro centroid SAM: {report['spectral']['macro_sam_deg']:.3f} deg")
    print(f"{'Class':<15} {'SAM':>7} {'NDVI(r/s)':>17} {'NDWI(r/s)':>17} {'NDMI(r/s)':>17} {'B12/B11(r/s)':>17}")
    for cname, row in report["spectral"]["per_class"].items():
        ri, si = row["real_indices"], row["synth_indices"]
        def _pair(k: str) -> str:
            if k not in ri or k not in si:
                return "n/a"
            return f"{ri[k]:+.3f}/{si[k]:+.3f}"
        print(
            f"{cname:<15} {row['centroid_sam_deg']:>6.2f}° "
            f"{_pair('ndvi'):>17} {_pair('ndwi'):>17} {_pair('ndmi'):>17} {_pair('b12_b11'):>17}"
        )

    sk = report.get("sklearn")
    if sk is None:
        print("\n(scikit-learn not installed; skipping AUC, zero-shot, and few-shot metrics)")
        return
    if "skipped" in sk:
        print(f"\n(sklearn metrics skipped: {sk['skipped']})")
        return

    print("\n--- Domain Classifier 5-Fold AUC (real vs synth; 0.5=indistinguishable) ---")
    ov = sk["domain_auc"]["overall"]
    print(f"Overall: LR={ov['logreg']:.4f}  RF={ov['rf']:.4f}")
    for cname, vals in sk["domain_auc"]["per_class"].items():
        print(f"  {cname:<15} LR={vals['logreg']:.4f}  RF={vals['rf']:.4f}")

    print("\n--- Zero-Shot Transfer (synth only -> held-out real) ---")
    for m, vals in sk["zero_shot"].items():
        print(f"  {m:<8} macro_f1={vals['macro_f1']:.4f}  acc={vals['accuracy']:.4f}")

    sp = sk["split"]
    print(
        f"\n--- Spatial Few-Shot Augmentation (train={sp['train_rows']}, "
        f"buffer={sp['buffer_rows']}, test={sp['test_rows']} n={sp['test_total']}, "
        f"{sp['n_seeds']} seeds) ---"
    )
    for m in ("logreg", "rf"):
        print(f"Model: {m}")
        for n_str, conds in sk["few_shot"][m].items():
            parts = [
                f"{c}={v['macro_f1_mean']:.4f}±{v['macro_f1_std']:.4f} ({v['accuracy_mean']:.4f})"
                for c, v in conds.items()
            ]
            print(f"  n={n_str:<3} " + " | ".join(parts))

    print("\nCaveat: " + report["caveat"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real-npz", required=True, help="Path to real multispectral NPZ chip")
    parser.add_argument(
        "--sensor",
        choices=("sentinel2-nominal", "generic", "csv", "s2-xlsx"),
        default="sentinel2-nominal",
    )
    parser.add_argument("--srf-path", default=None, help="SRF CSV or Copernicus XLSX path")
    parser.add_argument("--spacecraft", default="S2A", choices=("S2A", "S2B", "S2C"))
    parser.add_argument("--model", choices=("reference", "prosail-lut"), default="reference")
    parser.add_argument("--lut-samples", type=int, default=2048)
    parser.add_argument("--samples-per-class", type=int, default=60)
    parser.add_argument("--patch-size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--solar-zenith", type=float, default=None)
    parser.add_argument("--day-of-year", type=int, default=None)
    parser.add_argument("--n-seeds", type=int, default=10)
    parser.add_argument("--rf-trees", type=int, default=200)
    parser.add_argument("--output-json", default=None, help="Optional JSON output path")
    args = parser.parse_args()

    real_path = Path(args.real_npz)
    real_cube, real_bands, scl, real_meta = load_real_npz(real_path)
    sensor = build_sensor(args)
    library = SpectralLibrary.procedural_reference()
    canopy = build_canopy_model(args, library)
    solar_zenith = float(args.solar_zenith) if args.solar_zenith is not None else float(real_meta.get("sun_zenith", 30.0))
    day_of_year = int(args.day_of_year) if args.day_of_year is not None else _infer_day_of_year(real_meta)

    engine = SynthEngine(
        library=library,
        sensor=sensor,
        canopy_model=canopy,
        solar_zenith=solar_zenith,
    )
    ds = generate_classification_augmentation(
        samples_per_class=args.samples_per_class,
        patch_size=args.patch_size,
        seed=args.seed,
        engine=engine,
        day_of_year=day_of_year,
    )
    synth_bands = list(ds.band_names)
    common_bands = [b for b in real_bands if b in synth_bands]
    if not common_bands:
        raise ValueError(
            f"No common bands between real NPZ ({real_bands}) and synth sensor ({synth_bands})"
        )
    r_idx = [real_bands.index(b) for b in common_bands]
    s_idx = [synth_bands.index(b) for b in common_bands]
    real_common = real_cube[:, :, r_idx]
    center = args.patch_size // 2
    synth_x = ds.images[:, center, center, :][:, s_idx].astype(np.float32)
    synth_y = ds.labels.astype(np.int64)

    real_labels, counts, label_mode = build_pseudo_labels(real_common, common_bands, scl=scl)
    spectral = evaluate_spectral_metrics(real_common, real_labels, synth_x, synth_y, common_bands)
    sk_metrics = evaluate_sklearn_metrics(
        real_common,
        real_labels,
        synth_x,
        synth_y,
        samples_per_class=args.samples_per_class,
        seed=args.seed,
        n_seeds=args.n_seeds,
        rf_trees=args.rf_trees,
    )

    report: dict[str, Any] = {
        "real_npz": str(real_path),
        "real_meta": real_meta,
        "common_bands": common_bands,
        "pseudo_label_mode": label_mode,
        "pseudo_label_counts": counts,
        "synth_config": {
            "sensor_profile": sensor.name,
            "sensor_maturity": sensor.maturity,
            "model": args.model,
            "samples_per_class": args.samples_per_class,
            "patch_size": args.patch_size,
            "seed": args.seed,
            "solar_zenith": solar_zenith,
            "day_of_year": day_of_year,
        },
        "spectral": spectral,
        "sklearn": sk_metrics,
        "caveat": (
            "Pseudo-labels are heuristic SCL/spectral-index labels from a single real "
            "scene and are NOT authoritative field ground truth. Non-vegetation classes "
            "use L0 procedural_reference priors even when --model prosail-lut is selected."
        ),
    }
    _print_report(report)
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nSaved JSON report to {out_path}")


if __name__ == "__main__":
    main()
