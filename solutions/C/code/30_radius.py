# -*- coding: utf-8 -*-
"""30_radius.py — Step 4: effective communication radius, physics instead of extrapolation.

The empirical radii in results/p2_threshold_ci_main.csv come from fitting a decay law to
seven measured points and inverting it.  Here the same thresholds are inverted on the
forward-simulated curve (variant C_hybrid, 25 distances from 1.5 m to 384 m), so the radius
becomes a prediction of the propagation model rather than an extrapolation of a fitted curve.

Writes results/p30_radius.json
"""
import sys, io, json, warnings
warnings.filterwarnings("ignore")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
CALLS = ["flat", "mod", "tv"]
THR = [0.30, 0.40, 0.50, 0.60, 0.70]
DIST = [4, 8, 16, 32, 64, 128, 256]


def radius(curve, thr):
    """Largest distance at which the curve is still >= thr (log-linear interpolation)."""
    d = np.array(sorted(float(k) for k in curve.keys()))
    f = np.array([curve[str(int(x))] if str(int(x)) in curve else curve[str(x)] for x in d])
    if f[0] < thr:
        return float("nan")
    for i in range(len(d) - 1, 0, -1):
        if f[i] < thr <= f[i - 1]:
            x0, x1 = np.log10(d[i - 1]), np.log10(d[i])
            y0, y1 = f[i - 1], f[i]
            return float(10 ** (x0 + (thr - y0) * (x1 - x0) / (y1 - y0)))
    return float(d[-1])


def curves_of(block):
    return {c: {str(int(k)): block[c][str(int(k))]["composite"] for k in block[c]} for c in CALLS}


def main():
    sim = json.load(open(RES / "p30_sim.json", encoding="utf-8"))
    ci = pd.read_csv(RES / "p2_threshold_ci_main.csv")
    dense = curves_of(sim["sim_dense"])
    seven = curves_of(sim["sim"])

    rows = []
    for c in CALLS:
        for t in THR:
            key = "d%d" % int(round(t * 100))
            q = ci[(ci["call_type"] == c) & (ci["threshold"] == key)]
            if not len(q):
                continue
            o_med = float(q["median"].iloc[0])
            o_lo = float(q["lo"].iloc[0])
            o_hi = float(q["hi"].iloc[0])
            s_dense = radius(dense[c], t)
            s_seven = radius(seven[c], t)
            rows.append(dict(call_type=c, threshold=t, level=key,
                             sim_radius_m=s_dense, sim_radius_from_7pts_m=s_seven,
                             obs_radius_m=o_med, obs_lo=o_lo, obs_hi=o_hi,
                             diff_m=s_dense - o_med,
                             diff_pct=100.0 * (s_dense - o_med) / o_med,
                             ratio=s_dense / o_med,
                             within_ci=bool(o_lo <= s_dense <= o_hi)))

    per_call = {}
    for c in CALLS:
        sub = [r for r in rows if r["call_type"] == c]
        per_call[c] = dict(
            thresholds=[r["threshold"] for r in sub],
            sim_radius_m=[round(r["sim_radius_m"], 3) for r in sub],
            obs_radius_m=[round(r["obs_radius_m"], 3) for r in sub],
            diff_m=[round(r["diff_m"], 3) for r in sub],
            diff_pct=[round(r["diff_pct"], 2) for r in sub],
            mean_abs_diff_pct=float(np.mean([abs(r["diff_pct"]) for r in sub])),
            n_within_ci=int(sum(r["within_ci"] for r in sub)),
        )

    dpct = np.array([abs(r["diff_pct"]) for r in rows])
    out = dict(
        schema="p30_radius/1",
        method=("sim_radius: largest distance on the simulated composite curve (variant C_hybrid, "
                "25 distances, 1.5-384 m) at which F >= threshold, log-linear interpolation; "
                "obs_radius: bootstrap median of the fitted decay law (p2_threshold_ci_main.csv), "
                "lo/hi its 2.5-97.5 percentile"),
        thresholds=THR,
        rows=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows],
        per_call=per_call,
        summary=dict(n_rows=len(rows),
                     mean_abs_diff_pct=float(dpct.mean()),
                     median_abs_diff_pct=float(np.median(dpct)),
                     max_abs_diff_pct=float(dpct.max()),
                     n_within_ci=int(sum(r["within_ci"] for r in rows)),
                     mean_ratio=float(np.mean([r["ratio"] for r in rows]))),
        sensitivity={},
    )

    # sensitivity of the radius prediction to the propagation assumption
    for v in ("B_duct", "D_paramfree", "A_freefield", "C_hybrid_7pts"):
        cv = seven if v == "C_hybrid_7pts" else curves_of(sim["variants"][v])
        rr = {}
        for c in CALLS:
            rr[c] = {("d%d" % int(round(t * 100))): round(radius(cv[c], t), 2)
                     for t in THR}
        out["sensitivity"][v] = rr

    (RES / "p30_radius.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print("%-5s %-4s %8s %8s %8s %8s %6s" % ("call", "F", "sim_m", "obs_m", "diff_m", "diff%", "inCI"))
    for r in rows:
        print("%-5s %-4.1f %8.1f %8.1f %+8.1f %+8.1f %6s" % (
            r["call_type"], r["threshold"], r["sim_radius_m"], r["obs_radius_m"],
            r["diff_m"], r["diff_pct"], r["within_ci"]))
    print("summary:", {k: (round(v, 3) if isinstance(v, float) else v)
                       for k, v in out["summary"].items()})
    print("sensitivity d50:", {v: out["sensitivity"][v]["flat"]["d50"] for v in out["sensitivity"]})
    print("wrote", (RES / "p30_radius.json").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
