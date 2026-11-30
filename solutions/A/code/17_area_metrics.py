# -*- coding: utf-8 -*-
"""Area-accuracy metrics that survive the near-zero denominators.

The plain mean of |pred-true|/true explodes on the 58 patches whose true water fraction
is below 1%: a 300-pixel true area makes a 900-pixel false-positive blob a 300% error, so
the mean is a statistic about those 58 patches, not about the map. Four metrics are
reported side by side so the reader can see which claim each one supports:

  wMAPE  = sum|pred-true| / sum(true)        area-weighted, the map-level claim
  MdAPE  = median|pred-true|/true            typical patch, robust to the tail
  P20    = share of patches within +-20%     how often the estimate is usable
  bias   = (sum pred - sum true)/sum true    signed, catches systematic drift
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

from members import ACTIVE as GOOD  # checkpoint set, see members.py


def m4(pred, true):
    pred = np.asarray(pred, float); true = np.asarray(true, float)
    absd = np.abs(pred - true)
    with np.errstate(divide="ignore", invalid="ignore"):
        ape = np.where(true > 0, absd / np.maximum(true, 1), np.nan)
    return dict(wmape=float(absd.sum() / max(true.sum(), 1)),
                mdape=float(np.nanmedian(ape)),
                p20=float(np.nanmean(ape <= 0.20)),
                bias=float((pred.sum() - true.sum()) / max(true.sum(), 1)),
                n=int(len(true)))


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"])
    yv = np.asarray(lab[va], np.uint8)
    true_v = (yv > 0).reshape(len(va), -1).sum(1).astype(float)

    members = {t: np.load(os.path.join(common.WORK, f"p1_probs_{t}.npz"))["probs"].astype(np.float32)
               for t in GOOD}
    P = np.mean(list(members.values()), 0)

    rows = []
    for t, p in members.items():
        hard = (p >= 0.5).reshape(p.shape[0], -1).sum(1).astype(float)
        rows.append(dict(name=t, **m4(hard, true_v)))
    for t in (0.45, 0.50, 0.55, 0.60):
        hard = (P >= t).reshape(P.shape[0], -1).sum(1).astype(float)
        rows.append(dict(name=f"ens_hard_t{t:.2f}", **m4(hard, true_v)))
    soft = P.reshape(P.shape[0], -1).sum(1).astype(float)
    rows.append(dict(name="ens_soft", **m4(soft, true_v)))
    with open(os.path.join(common.RES, "p1_area_estimator.json"), encoding="utf-8") as f:
        cal = json.load(f)["calibration"]
    rows.append(dict(name="ens_calibrated", **m4(cal["a"] + cal["b"] * soft, true_v)))

    out = dict(rows=rows, n_val=int(len(va)),
               note="wMAPE is area-weighted; MdAPE/P20 are per-patch and undefined at true=0")
    common.jsave(out, "p1_area_metrics.json")
    print(f"{'estimator':<20}{'wMAPE':>9}{'MdAPE':>9}{'P20':>8}{'bias':>9}")
    for r in rows:
        print(f"{r['name']:<20}{r['wmape']:9.4f}{r['mdape']:9.4f}{r['p20']:8.3f}{r['bias']:+9.4f}")


if __name__ == "__main__":
    main()
