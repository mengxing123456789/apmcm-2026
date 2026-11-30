# -*- coding: utf-8 -*-
"""34_degradation.py — what a relative loss of correlation costs, in radius and area.

The problem asks for a sensitivity to the responding share and to a threshold shift.  A
relative loss delta on the fidelity axis is the same object seen from the other side: if the
decision threshold stays at theta, a curve scaled by (1-delta) crosses it at the distance where
the unscaled curve reaches theta/(1-delta).  That inversion is one line and gives the
recruiting area, which is what a manager actually loses when the channel is noisy.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd

from common import RES, save_json, save_csv, logit4, hill4, inv_logit4, inv_hill4

CALLS = ["flat", "mod", "tv"]
MAIN = {"flat": ("hill4", inv_hill4, ("L", "d50", "h", "base")),
        "mod": ("hill4", inv_hill4, ("L", "d50", "h", "base")),
        "tv": ("logit4", inv_logit4, ("L", "k", "d0", "base"))}
DELTAS = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
TIERS = [("potential", 0.5), ("reliable", 0.7)]

raw = json.load(open(RES / "p2_results.json", encoding="utf-8"))
P = {}
for ct in CALLS:
    fam, _, keys = MAIN[ct]
    for r in raw["params"]:
        if r["call_type"] == ct and r["model"] == fam:
            P[ct] = [float(r[k]) for k in keys]

rows = []
for ct in CALLS:
    fam, inv, _ = MAIN[ct]
    p = P[ct]
    for tier, theta in TIERS:
        r0 = float(inv(p, theta))
        for delta in DELTAS:
            thr = theta / (1.0 - delta)
            try:
                r = float(inv(p, thr))
            except Exception:
                r = float("nan")
            finite = np.isfinite(r)
            rows.append(dict(call_type=ct, model=fam, tier=tier, delta=delta,
                             thr_eff=thr, radius_m=r if finite else None,
                             area_km2=np.pi * r ** 2 / 1e6 if finite else None,
                             area_loss_pct=100.0 * (1.0 - r ** 2 / r0 ** 2) if finite else None,
                             base_radius_m=r0))
df = pd.DataFrame(rows)
save_csv(df, "p4_degradation.csv")

def get(ct, tier, delta, col):
    m = df[(df.call_type == ct) & (df.tier == tier) & (np.isclose(df.delta, delta))]
    v = m[col].iloc[0] if len(m) else None
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else float(v)

out = dict(note="delta is a relative loss on the fidelity axis; the effective threshold becomes "
                "theta/(1-delta). Area is the disc of that radius, not the surveyed area.",
           rows=rows)
for tier, _ in TIERS:
    for ct in CALLS:
        for d in (0.05, 0.10, 0.20, 0.30):
            k = int(round(d * 100))
            out[f"{tier}_{ct}_r{k}"] = get(ct, tier, d, "radius_m")
            out[f"{tier}_{ct}_loss{k}"] = get(ct, tier, d, "area_loss_pct")
save_json(out, "p4_degradation.json")
print(df.round(2).to_string(index=False))
print("wrote results/p4_degradation.json")
