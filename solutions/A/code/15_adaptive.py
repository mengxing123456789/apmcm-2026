# -*- coding: utf-8 -*-
"""P1 decision rule: can the model's own uncertainty set the per-patch threshold?

The ensemble already beats every single member, but its worst failure mode is unchanged:
on the 58 validation patches whose true water fraction is below 1% it over-predicts the
area by 4.6x, because a few hundred false-positive pixels are a huge relative error when
the true area is a few hundred pixels.

Every published flood map uses one global threshold. This script tests three label-free
decision rules that use information the network already produces:

  A. global threshold (baseline)
  B. uncertainty-adaptive: thr_k = t0 + b * (u_k - median(u)),  u_k = mean posterior std
  C. hysteresis: a component survives only if it contains a pixel above a high threshold

No labels are used to choose the rule parameters per patch; the sweep is scored on the
same validation set, and the selected operating point is reported with its whole sweep so
the reader can see how much of the gain is tuning.
"""
import os, sys, json
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

from members import ACTIVE as GOOD  # checkpoint set, see members.py


def binarise_adaptive(probs, std, t0, b):
    u = std.reshape(std.shape[0], -1).mean(1)
    thr = t0 + b * (u - np.median(u))
    thr = np.clip(thr, 0.05, 0.95)[:, None, None]
    return (probs >= thr).astype(np.float32)


def binarise_hysteresis(probs, lo, hi):
    out = np.zeros_like(probs, dtype=np.float32)
    for k in range(probs.shape[0]):
        weak = probs[k] >= lo
        if not weak.any():
            continue
        lb, n = ndimage.label(weak)
        if n == 0:
            continue
        strong = probs[k] >= hi
        keep_ids = np.unique(lb[strong])
        keep_ids = keep_ids[keep_ids > 0]
        if keep_ids.size:
            out[k] = np.isin(lb, keep_ids).astype(np.float32)
    return out


def score(binary, y, probs):
    """Metrics on a hard mask; Brier is kept from the continuous map so it stays comparable."""
    b = binary.astype(bool); yy = y.astype(bool)
    tp = int((b & yy).sum()); fp = int((b & ~yy).sum()); fn = int((~b & yy).sum())
    agg = tp / (tp + fp + fn + 1e-12)
    ious, rel, at, ap = [], [], [], []
    for k in range(b.shape[0]):
        t = int(yy[k].sum()); p = int(b[k].sum())
        at.append(t); ap.append(p)
        u = int((b[k] & yy[k]).sum()); un = int((b[k] | yy[k]).sum())
        ious.append(u / un if un else 1.0)
        rel.append((p - t) / t if t > 0 else np.nan)
    at = np.array(at, float); ap = np.array(ap, float); rel = np.array(rel)
    pr = at / (b.shape[1] * b.shape[2])
    buckets = []
    for lo, hi in [(0.0, 0.01), (0.01, 0.05), (0.05, 0.20), (0.20, 0.50), (0.50, 1.0)]:
        m = (pr >= lo) & (pr <= hi)
        if not m.any():
            continue
        buckets.append(dict(lo=lo, hi=hi, n=int(m.sum()),
                            mean_iou=float(np.mean(np.array(ious)[m])),
                            area_rel_err_mean=float(np.nanmean(rel[m])),
                            total_bias=float((ap[m].sum() - at[m].sum()) / max(at[m].sum(), 1))))
    return dict(agg_iou=float(agg), mean_iou=float(np.mean(ious)),
                median_iou=float(np.median(ious)),
                area_rel_err_mean=float(np.nanmean(rel)),
                area_rel_err_median=float(np.nanmedian(rel)),
                area_rel_err_p90=float(np.nanpercentile(rel, 90)),
                total_bias=float((ap.sum() - at.sum()) / max(at.sum(), 1)),
                brier=float(np.mean((probs - y) ** 2)), by_pos_rate=buckets)


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"])
    y = np.asarray(lab[va], np.uint8)

    probs, stds = [], []
    for t in GOOD:
        z = np.load(os.path.join(common.WORK, f"p1_probs_{t}.npz"))
        probs.append(z["probs"].astype(np.float32)); stds.append(z["std"].astype(np.float32))
    P = np.mean(probs, 0); S = np.mean(stds, 0)
    print(f"[ens] {len(GOOD)} members, val={P.shape}, mean std={S.mean():.4f}")

    out = dict(n_val=int(len(va)), members=GOOD)

    glob_sweep = []
    for t0 in (0.40, 0.45, 0.50, 0.55, 0.60):
        r = score((P >= t0).astype(np.float32), y, P); r["t0"] = t0
        glob_sweep.append(r)
    out["global"] = glob_sweep

    adapt_sweep = []
    for t0 in (0.40, 0.45, 0.50, 0.55):
        for b in (-1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 3.0):
            r = score(binarise_adaptive(P, S, t0, b), y, P); r.update(t0=t0, b=b)
            adapt_sweep.append(r)
    out["adaptive"] = adapt_sweep

    hyst_sweep = []
    for lo in (0.30, 0.40, 0.50):
        for hi in (0.60, 0.70, 0.80, 0.90):
            if hi <= lo:
                continue
            r = score(binarise_hysteresis(P, lo, hi), y, P); r.update(lo=lo, hi=hi)
            hyst_sweep.append(r)
    out["hysteresis"] = hyst_sweep

    # combination: adaptive threshold, then hysteresis on the resulting probability
    comb_sweep = []
    for t0, b in ((0.45, 1.0), (0.50, 1.0), (0.50, 2.0), (0.55, 1.0)):
        base = binarise_adaptive(P, S, t0, b)
        for minpx in (16, 32, 64):
            clean = np.zeros_like(base)
            for k in range(base.shape[0]):
                m = base[k] > 0
                if not m.any():
                    continue
                lb, n = ndimage.label(m)
                sizes = ndimage.sum(m, lb, range(1, n + 1))
                clean[k] = np.isin(lb, np.nonzero(sizes >= minpx)[0] + 1).astype(np.float32)
            r = score(clean, y, P); r.update(t0=t0, b=b, min_px=minpx)
            comb_sweep.append(r)
    out["combined"] = comb_sweep

    common.jsave(out, "p1_adaptive.json")

    def best(rows, key="agg_iou"):
        return max(rows, key=lambda r: r[key])

    for name in ("global", "adaptive", "hysteresis", "combined"):
        rows = out[name]
        b = best(rows)
        desc = {k: b[k] for k in ("t0", "b", "lo", "hi", "min_px") if k in b}
        print(f"{name:<11} best aggIoU {b['agg_iou']:.4f}  meanIoU {b['mean_iou']:.4f}  "
              f"areaErr {b['area_rel_err_mean']:.3f}  bias {b['total_bias']:+.4f}  {desc}")
        tiny = b["by_pos_rate"][0]
        print(f"            tiny-water bucket: n={tiny['n']} meanIoU {tiny['mean_iou']:.3f} "
              f"areaErr {tiny['area_rel_err_mean']:.2f} bias {tiny['total_bias']:+.3f}")


if __name__ == "__main__":
    main()
