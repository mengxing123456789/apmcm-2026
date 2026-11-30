# -*- coding: utf-8 -*-
"""C, P2 supplement: individual-level effective range.

The published ladder fits one curve per call type to the mean fidelity at each
distance and bootstraps that mean.  A bootstrap of a mean converges to the mean,
so it cannot say how much recording-to-recording variation there is.  This
script fits every replicate separately and reports the distribution of the
effective range, which is the quantity a single playback actually delivers.

Family choice: each replicate has seven points, so only the two-parameter family
(exp2) is identifiable per replicate; the four-parameter families are fitted at
population level in 02_p2.py.  Distances below the fitted floor are not
inverted, and failed fits are counted instead of dropped silently.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

import common

DIST = np.array(common.DISTANCES, float)
CALLS = ["flat", "mod", "tv"]
THRS = [0.7, 0.6, 0.5, 0.4, 0.3]


def exp2(d, a, b):
    return a * np.exp(-d / b) + (1 - a)


def fit_one(d, y):
    p0s = [[max(y[0] - y[-1], 0.05), 100.0], [0.3, 50.0], [0.6, 200.0]]
    best = None
    for p0 in p0s:
        try:
            p, _ = curve_fit(exp2, d, y, p0=p0, maxfev=20000,
                             bounds=([0.0, 1.0], [1.5, 5000.0]))
        except Exception:
            continue
        r = float(np.sum((exp2(d, *p) - y) ** 2))
        if best is None or r < best[0]:
            best = (r, p)
    return best


def invert(a, b, t):
    """exp2(d)=t -> d; returns nan when the curve cannot reach t."""
    lo = 1 - a
    if a <= 0 or t <= lo + 1e-9:
        return float("nan")
    d = -b * np.log((t - lo) / a)
    return float(d) if d > 0 else float("nan")


def main():
    w = common.composite_F()
    out = dict(thresholds=THRS, family="exp2 (two-parameter; only this is identifiable with seven points)",
               calls={}, failures={}, note=__doc__.strip().splitlines()[0])
    for ct in CALLS:
        piv = w[w.call_type == ct].pivot_table(index="rep", columns="distance", values="F")
        piv = piv.reindex(columns=DIST)
        rows, fails = [], 0
        for rep, row in piv.iterrows():
            y = row.values.astype(float)
            ok = np.isfinite(y)
            if ok.sum() < 5:
                fails += 1
                continue
            best = fit_one(DIST[ok], y[ok])
            if best is None:
                fails += 1
                continue
            r, (a, b) = best
            rec = dict(rep=int(rep), a=float(a), b=float(b), sse=r,
                       f4=float(y[0]) if np.isfinite(y[0]) else None,
                       f256=float(y[-1]) if np.isfinite(y[-1]) else None)
            for t in THRS:
                rec[f"d{int(round(t * 100)):02d}"] = invert(a, b, t)
            rows.append(rec)
        df = pd.DataFrame(rows)
        if df.empty:
            out["calls"][ct] = dict(n=0, failures=fails)
            continue
        summary = dict(n=int(len(df)), failures=fails)
        for t in THRS:
            col = f"d{int(round(t * 100)):02d}"
            v = df[col].dropna()
            summary[col] = dict(n=int(len(v)),
                                median=float(v.median()),
                                q1=float(v.quantile(.25)),
                                q3=float(v.quantile(.75)),
                                p05=float(v.quantile(.05)),
                                p95=float(v.quantile(.95)),
                                below_50m=float((v < 50).mean()) if len(v) else None,
                                above_150m=float((v > 150).mean()) if len(v) else None)
        summary["share_reaching_05"] = float(df["d50"].notna().mean())
        # percentage forms, so the paper can quote the same quantity the ledger checks
        summary["share_reaching_05_pct"] = round(100.0 * summary["share_reaching_05"], 2)
        for t_ in THRS:
            col_ = f"d{int(round(t_ * 100)):02d}"
            v_ = df[col_].dropna()
            summary[col_]["median"] = summary[col_]["median"]
            summary[col_]["share_defined_pct"] = round(100.0 * float(df[col_].notna().mean()), 2)
        out["calls"][ct] = summary
        common.save_csv(df, f"p31_individual_{ct}.csv")
        print(ct, json.dumps({k: summary[k] for k in ("n", "share_reaching_05")}), flush=True)
        for t in THRS:
            k = f"d{int(round(t * 100)):02d}"
            s = summary[k]
            print(f"   {k}: median {s['median']:.1f} IQR [{s['q1']:.1f},{s['q3']:.1f}] "
                  f"p05-p95 [{s['p05']:.1f},{s['p95']:.1f}] n={s['n']}", flush=True)
    common.save_json(out, "p31_individual.json")
    print("saved p31_individual.json", flush=True)


if __name__ == "__main__":
    main()
