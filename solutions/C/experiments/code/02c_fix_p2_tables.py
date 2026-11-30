# -*- coding: utf-8 -*-
"""Align P2 threshold tables with the LODO-selected model (flat hill4, mod hill4, tv logit4)."""
import json
import numpy as np
import pandas as pd
from pathlib import Path

RES = Path(r"solutions/C\results")
boot = pd.read_csv(RES / "p2_bootstrap_all.csv")
comp = pd.read_csv(RES / "p2_model_comparison.csv")
sel = comp[comp.selected_LODO == True].set_index("call_type")["model"].to_dict()
print("selected:", sel)

# 1) best flag in p2_thresholds.csv
thr = pd.read_csv(RES / "p2_thresholds.csv")
thr["best"] = [bool(sel.get(r.call_type) == r.model) for r in thr.itertuples()]
thr.to_csv(RES / "p2_thresholds.csv", index=False, encoding="utf-8-sig")
print(thr[thr.best].round(3).to_string(index=False))

# 2) 600-replicate bootstrap CI for the selected model only
rows = []
for c, m in sel.items():
    sub = boot[(boot.call_type == c) & (boot.model == m)]
    for thr_name in ["d30", "d40", "d50", "d60", "d70"]:
        v = sub[thr_name].dropna().values
        rows.append(dict(call_type=c, model=m, threshold=thr_name,
                         median=float(np.median(v)),
                         lo=float(np.percentile(v, 2.5)),
                         hi=float(np.percentile(v, 97.5)), n_boot=int(len(v))))
ci = pd.DataFrame(rows)
ci.to_csv(RES / "p2_threshold_ci.csv", index=False, encoding="utf-8-sig")
ci.to_csv(RES / "p2_threshold_ci_main.csv", index=False, encoding="utf-8-sig")
print(ci.round(3).to_string(index=False))

# 3) update p2_results.json so downstream/report readers see one truth
p = RES / "p2_results.json"
d = json.load(open(p, encoding="utf-8"))
d["main_model"] = sel
d["threshold_ci_main"] = ci.round(6).to_dict("records")
json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
print("updated", p)
