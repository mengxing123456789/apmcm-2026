# -*- coding: utf-8 -*-
"""P1 area estimation: the threshold is the problem, so take it out of the area chain.

The task does not grade the flood map on pixels alone; it grades the *area* of new
inundation. A hard threshold turns a probability field into an area through a step
function, and that step is exactly what fails on the 58 patches whose true water fraction
is under 1%: a few hundred false positives become a 10x area error.

Three estimators of per-patch water area are compared, all computed from the same
ensemble posterior:

  hard     : count of pixels with p >= t                (what every paper reports)
  soft     : sum of p                                   (expected area, unbiased by construction)
  calibrated: a + b * soft, with (a, b) fitted on the *training* blocks only

The calibrated variant is the honest one: it is fitted where labels are allowed to be
used, then frozen and applied to the held-out blocks. The whole point is that no
threshold appears anywhere in the area chain.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

from members import ACTIVE as GOOD  # checkpoint set, see members.py


def patch_areas(probs, t):
    hard = (probs >= t).reshape(probs.shape[0], -1).sum(1).astype(np.float64)
    soft = probs.reshape(probs.shape[0], -1).sum(1).astype(np.float64)
    return hard, soft


def report(name, pred, true):
    # Signed relative error, kept for the bias story, plus the absolute version.
    # The signed mean is not a usable headline: a patch with one true water pixel and
    # a thousand predicted pixels contributes a relative error near 1000, so the mean
    # over 261 patches is dominated by the sparse tail. The absolute median and the
    # absolute 90th percentile are the statistics we report.
    rel = (pred - true) / np.maximum(true, 1)
    arel = np.abs(rel)
    pr = true / (256.0 * 256.0)
    buckets = []
    for lo, hi in [(0.0, 0.01), (0.01, 0.05), (0.05, 0.20), (0.20, 0.50), (0.50, 1.0)]:
        m = (pr >= lo) & (pr <= hi)
        if not m.any():
            continue
        buckets.append(dict(lo=lo, hi=hi, n=int(m.sum()),
                            area_rel_err_mean=float(np.mean(rel[m])),
                            area_rel_err_median=float(np.median(rel[m])),
                            area_abs_rel_median=float(np.median(arel[m])),
                            total_bias=float((pred[m].sum() - true[m].sum()) / max(true[m].sum(), 1))))
    return dict(name=name,
                area_rel_err_mean=float(np.mean(rel)),
                area_rel_err_median=float(np.median(rel)),
                area_rel_err_p90=float(np.percentile(rel, 90)),
                area_abs_rel_mean=float(np.mean(arel)),
                area_abs_rel_median=float(np.median(arel)),
                area_abs_rel_p90=float(np.percentile(arel, 90)),
                total_bias=float((pred.sum() - true.sum()) / max(true.sum(), 1)),
                rmse_px=float(np.sqrt(np.mean((pred - true) ** 2))),
                mae_px=float(np.mean(np.abs(pred - true))),
                by_pos_rate=buckets)


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"]); tr = np.array(split["train_idx"])
    yv = np.asarray(lab[va], np.uint8)
    yt = np.asarray(lab[tr], np.uint8)
    true_v = (yv > 0).reshape(len(va), -1).sum(1).astype(np.float64)
    true_t = (yt > 0).reshape(len(tr), -1).sum(1).astype(np.float64)

    # ensemble posterior on validation
    P = np.mean([np.load(os.path.join(common.WORK, f"p1_probs_{t}.npz"))["probs"].astype(np.float32)
                 for t in GOOD], 0)

    # the same nine members evaluated on the *training* blocks, so the calibration
    # coefficients come from data the network was fitted on but the validation blocks
    # never see. Requires a forward pass; done here so the fit is reproducible.
    import importlib.util as iu
    def _load(name, fn):
        s = iu.spec_from_file_location(name, os.path.join(HERE, fn))
        m = iu.module_from_spec(s); s.loader.exec_module(m); return m
    t1 = _load("p1train", "01_p1_train.py")
    import torch
    from torch.utils.data import DataLoader
    device = "cuda" if torch.cuda.is_available() else "cpu"
    with open(os.path.join(common.WORK, "chan_stats.json")) as f:
        stats = json.load(f)
    cache = os.path.join(common.WORK, "p1_trainprobs.npz")
    if os.path.exists(cache):
        Pt = np.load(cache)["probs"].astype(np.float32)
    else:
        acc = []
        for tag in GOOD:
            variant = tag.split("_s")[0]
            ds = t1.FloodDS(sar, opt, lab, tr, stats, variant, False)
            dl = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)
            model = t1.Net(variant).to(device)
            model.load_state_dict(torch.load(os.path.join(common.WORK, f"p1_{tag}_best.pt"),
                                             map_location=device))
            model.eval()
            outs = []
            with torch.no_grad():
                for b in dl:
                    if len(b) == 3:
                        xs, xo, _ = b; logit = model(xs.to(device), xo.to(device))
                    else:
                        xs, _ = b; logit = model(xs.to(device), None)
                    outs.append(torch.sigmoid(logit).float().cpu().numpy()[:, 0])
            acc.append(np.concatenate(outs, 0))
            print(f"[train-prob] {tag} done", flush=True)
        Pt = np.mean(acc, 0).astype(np.float16)
        np.savez_compressed(cache, probs=Pt)
        Pt = Pt.astype(np.float32)

    rows = []
    for t in (0.40, 0.45, 0.50, 0.55, 0.60):
        hard, soft = patch_areas(P, t)
        rows.append(report(f"hard_t{t:.2f}", hard, true_v))

    _, soft_v = patch_areas(P, 0.5)
    rows.append(report("soft_sum_p", soft_v, true_v))

    _, soft_t = patch_areas(Pt, 0.5)
    # linear calibration soft -> area, fitted on training blocks only
    A = np.c_[np.ones_like(soft_t), soft_t]
    coef, *_ = np.linalg.lstsq(A, true_t, rcond=None)
    cal_v = coef[0] + coef[1] * soft_v
    cal_v = np.clip(cal_v, 0, None)
    rows.append(report("calibrated_soft", cal_v, true_v))
    # isotonic, also fitted on training blocks
    from sklearn.isotonic import IsotonicRegression
    iso = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(soft_t, true_t)
    rows.append(report("isotonic_soft", iso.predict(soft_v), true_v))

    out = dict(estimators=rows, calibration=dict(a=float(coef[0]), b=float(coef[1])),
               n_val=int(len(va)), n_train=int(len(tr)), members=GOOD)
    common.jsave(out, "p1_area_estimator.json")
    print(f"calibration a={coef[0]:.1f} b={coef[1]:.4f}  (area_px = a + b * sum p)")
    for r in rows:
        print(f"{r['name']:<18} meanRel {r['area_rel_err_mean']:8.3f}  med {r['area_rel_err_median']:7.4f}  "
              f"p90 {r['area_rel_err_p90']:8.3f}  bias {r['total_bias']:+.4f}  MAE {r['mae_px']:8.1f} px")
    print("--- tiny-water bucket (true fraction < 1%)")
    for r in rows:
        b = r["by_pos_rate"][0]
        print(f"  {r['name']:<18} n={b['n']} meanRel {b['area_rel_err_mean']:8.3f} bias {b['total_bias']:+.3f}")


if __name__ == "__main__":
    main()
