# -*- coding: utf-8 -*-
"""32_boot_scheme.py — does the resampling scheme change the confidence interval?

The publication bootstrap resamples whole replicates, so the seven distances of one
recording enter and leave together.  An i.i.d. row bootstrap throws that structure away.
This script runs both schemes on the same data and the same model family, and reports
the ratio of interval widths: a ratio well below one means the i.i.d. scheme is
anti-conservative, which is the quantitative reason for the block scheme.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from common import (RES, load_corr_long, composite_F, save_json, save_csv,
                    exp2, power2, logit4, hill4, inv_exp2, inv_power2, inv_logit4, inv_hill4)

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261127)
DIST = np.array([4, 8, 16, 32, 64, 128, 256], float)
CALLS = ["flat", "mod", "tv"]
MAIN = {"flat": "hill4", "mod": "hill4", "tv": "logit4"}
B = 300

FAMILIES = {
    "exp2": dict(fun=exp2, p0=[0.9, 100.0], lo=[0.2, 5.0], hi=[1.3, 3000.0], k=2, inv=inv_exp2),
    "power2": dict(fun=power2, p0=[1.2, 0.15], lo=[0.1, 0.005], hi=[5.0, 2.0], k=2, inv=inv_power2),
    "logit4": dict(fun=logit4, p0=[0.9, 0.03, 100.0, 0.15],
                   lo=[0.3, 0.001, 1.0, 0.0], hi=[1.3, 0.5, 2000.0, 0.6], k=4, inv=inv_logit4),
    "hill4": dict(fun=hill4, p0=[0.9, 100.0, 2.0, 0.15],
                  lo=[0.3, 1.0, 0.1, 0.0], hi=[1.3, 2000.0, 12.0, 0.6], k=4, inv=inv_hill4),
}


def fit(d, y, se, fam):
    spec = FAMILIES[fam]
    wts = 1.0 / np.maximum(se, 1e-4) ** 2
    best = None
    for p0 in (spec["p0"],):
        try:
            r = least_squares(lambda p: np.sqrt(wts) * (spec["fun"](d, *p) - y),
                              p0, bounds=(spec["lo"], spec["hi"]), max_nfev=4000)
        except Exception:
            return None
        if not np.all(np.isfinite(r.x)):
            return None
        if best is None or r.cost < best.cost:
            best = r
    return {"params": best.x, "cost": best.cost}


def thr(f, fam, level):
    try:
        return float(FAMILIES[fam]["inv"](f["params"], level))
    except Exception:
        return np.nan


w = composite_F(load_corr_long())
w = w[w.F.notna()].copy()

rows = []
for ct in CALLS:
    fam = MAIN[ct]
    sub = w[w.call_type == ct]
    piv = sub.pivot_table(index="rep", columns="distance", values="F")
    levels = [0.3, 0.5, 0.7]

    def summarise(y, se, ok):
        f = fit(DIST[ok], y[ok], se[ok], fam)
        if f is None:
            return None
        return dict((lv, thr(f, fam, lv)) for lv in levels)

    # block scheme: resample whole replicates
    blk = []
    for _ in range(B):
        S = piv.iloc[RNG.integers(0, len(piv), len(piv))]
        y = S.mean(axis=0).reindex(DIST).values.astype(float)
        sd = S.std(axis=0, ddof=1).reindex(DIST).values.astype(float)
        nn = S.count().reindex(DIST).values.astype(float)
        se = sd / np.sqrt(np.maximum(nn, 1))
        ok = np.isfinite(y) & np.isfinite(se) & (se > 1e-6)
        r = summarise(y, se, ok) if ok.sum() >= 5 else None
        if r:
            blk.append(r)

    # i.i.d. scheme: resample rows inside each distance, ignoring the replicate
    iid = []
    per_d = {d: sub[sub.distance == d].F.values.astype(float) for d in DIST}
    for _ in range(B):
        y = np.array([RNG.choice(per_d[d], len(per_d[d]), replace=True).mean() for d in DIST])
        sd = np.array([RNG.choice(per_d[d], len(per_d[d]), replace=True).std(ddof=1) for d in DIST])
        nn = np.array([float(len(per_d[d])) for d in DIST])
        se = sd / np.sqrt(np.maximum(nn, 1))
        ok = np.isfinite(y) & np.isfinite(se) & (se > 1e-6)
        r = summarise(y, se, ok) if ok.sum() >= 5 else None
        if r:
            iid.append(r)

    for lv in levels:
        a = np.array([r[lv] for r in blk if np.isfinite(r.get(lv, np.nan))])
        b = np.array([r[lv] for r in iid if np.isfinite(r.get(lv, np.nan))])
        if len(a) < 30 or len(b) < 30:
            continue
        wa = np.quantile(a, .975) - np.quantile(a, .025)
        wb = np.quantile(b, .975) - np.quantile(b, .025)
        rows.append(dict(call_type=ct, model=fam, level=lv,
                         block_lo=float(np.quantile(a, .025)), block_hi=float(np.quantile(a, .975)),
                         iid_lo=float(np.quantile(b, .025)), iid_hi=float(np.quantile(b, .975)),
                         block_width=float(wa), iid_width=float(wb),
                         ratio=float(wb / wa) if wa > 0 else np.nan,
                         n_block=len(a), n_iid=len(b)))
    print(ct, "block", len(blk), "iid", len(iid))

df = pd.DataFrame(rows)
save_csv(df, "p2_boot_scheme.csv")
print(df.round(3).to_string(index=False))
r = df.ratio.replace([np.inf, -np.inf], np.nan).dropna()
save_json(dict(
    B=B,
    note="ratio = iid interval width / block interval width; below one means the i.i.d. "
         "scheme is anti-conservative",
    rows=rows,
    ratio_min=float(r.min()) if len(r) else None,
    ratio_median=float(r.median()) if len(r) else None,
    ratio_max=float(r.max()) if len(r) else None,
    n_cells=int(len(r)),
    n_cells_below_one=int((r < 1).sum()),
), "p2_boot_scheme.json")
print("wrote results/p2_boot_scheme.json")
