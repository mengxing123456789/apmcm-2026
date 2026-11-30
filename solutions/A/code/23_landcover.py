# -*- coding: utf-8 -*-
"""Land-cover stratification of the Problem 1 errors.

The problem statement asks explicitly for the effect of *different land-cover
conditions* on the false-positive / false-negative balance and on the area
estimate.  The earlier draft only stratified by water fraction, which answers a
different question: it says how the error depends on how much water a patch
contains, not on what the ground looks like.

There is no land-cover product in the released data, so the stratum is built
from the pre-event optical bands themselves, which is the only land-cover
information the task gives us.  Three indices are computed per patch from the
four optical channels (blue, green, red, near-infrared):

    NDVI = (NIR - R) / (NIR + R)          vegetation vigour
    NDWI = (G - NIR) / (G + NIR)          open water
    brightness = mean of the four bands   bare soil and built-up are bright

Each patch is assigned to the dominant class by the mean index over its pixels,
using fixed thresholds rather than quantiles so that the classes mean the same
thing on any split:

    water       mean NDWI  >  0.00
    vegetation  mean NDVI  >  0.30  (and not water)
    built/bare  otherwise

Metrics are then computed per class against the label, for the nine-member
ensemble posterior, so the table says where the error lives rather than how big
it is on average.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

GOOD = ["early7_s2026", "early7_s2027", "early7_s2028",
        "dual_concat_s2026", "dual_concat_s2027", "dual_concat_s2028",
        "dual_cross_s2026", "dual_cross_s2027", "dual_cross_s2028"]

THR = 0.5


def class_of(ndwi, ndvi):
    if ndwi > 0.00:
        return "water"
    if ndvi > 0.30:
        return "vegetation"
    return "built_bare"


def main():
    sar, opt, lab, ids = C.load_cache()
    split = C.split_train_val()
    va = np.array(split["val_idx"])
    y = (np.asarray(lab[va]) > 0)
    o = np.asarray(opt[va], np.float32) / 255.0
    blue, green, red, nir = o[:, 0], o[:, 1], o[:, 2], o[:, 3]

    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = np.where((nir + red) > 1e-6, (nir - red) / (nir + red), 0.0)
        ndwi = np.where((green + nir) > 1e-6, (green - nir) / (green + nir), 0.0)
    ndvi_m = ndvi.reshape(len(va), -1).mean(1)
    ndwi_m = ndwi.reshape(len(va), -1).mean(1)
    bright_m = o.reshape(len(va), 4, -1).mean((1, 2))

    P = np.mean([np.load(os.path.join(C.WORK, f"p1_probs_{t}.npz"))["probs"].astype(np.float32)
                 for t in GOOD], 0)
    pred = (P >= THR)

    rows = []
    for lo, hi in [("water", None), ("vegetation", None), ("built_bare", None)]:
        pass
    cls = np.array([class_of(a, b) for a, b in zip(ndwi_m, ndvi_m)])
    for name in ["water", "vegetation", "built_bare"]:
        m = cls == name
        n = int(m.sum())
        if n == 0:
            continue
        tp = int((pred[m] & y[m]).sum()); fp = int((pred[m] & ~y[m]).sum())
        fn = int((~pred[m] & y[m]).sum()); tn = int((~pred[m] & ~y[m]).sum())
        prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
        f1 = 2 * prec * rec / max(prec + rec, 1e-9)
        inter = tp; union = tp + fp + fn
        true_area = y[m].reshape(n, -1).sum(1).astype(np.float64)
        pred_area = pred[m].reshape(n, -1).sum(1).astype(np.float64)
        arel = np.abs(pred_area - true_area) / np.maximum(true_area, 1)
        big = true_area >= 100          # patches with a meaningful water body
        rows.append(dict(
            cls=name, n=n,
            share_pct=float(n / len(va) * 100),
            mean_ndvi=float(ndvi_m[m].mean()), mean_ndwi=float(ndwi_m[m].mean()),
            brightness=float(bright_m[m].mean()),
            precision=float(prec), recall=float(rec), f1=float(f1),
            iou=float(inter / max(union, 1)),
            fp_px=int(fp), fn_px=int(fn),
            fp_over_fn=float(fp / max(fn, 1)),
            area_abs_med_pct=float(np.median(arel) * 100),
            area_abs_p90_pct=float(np.percentile(arel, 90) * 100),
            area_bias_pct=float((pred_area.sum() - true_area.sum()) / max(true_area.sum(), 1) * 100),
            n_big=int(big.sum()),
            big_area_abs_med_pct=float(np.median(arel[big]) * 100) if big.any() else None,
            big_area_bias_pct=float((pred_area[big].sum() - true_area[big].sum())
                                    / max(true_area[big].sum(), 1) * 100) if big.any() else None,
        ))

    out = dict(n_val=len(va), threshold=THR, members=len(GOOD),
               rule="water: mean NDWI > 0; vegetation: mean NDVI > 0.30; else built/bare",
               classes=rows)
    with open(os.path.join(C.RES, "p1_landcover.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    print(f"n={len(va)}  threshold {THR}  members {len(GOOD)}")
    for r in rows:
        print(f"{r['cls']:<11} n={r['n']:3d} ({r['share_pct']:4.1f}%)  "
              f"P {r['precision']:.3f} R {r['recall']:.3f} F1 {r['f1']:.3f} IoU {r['iou']:.3f}  "
              f"FP/FN {r['fp_over_fn']:5.2f}  |ARE| med {r['area_abs_med_pct']:6.1f}%  "
              f"bias {r['area_bias_pct']:+7.1f}%")


if __name__ == "__main__":
    main()
