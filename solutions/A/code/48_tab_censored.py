# -*- coding: utf-8 -*-
"""Build the appendix table for the left-censored mixture threshold."""
import os
import sys
import json
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
C = import_module('00_common')
D = json.load(open(os.path.join(C.RES, "p3_censored.json"), encoding="utf-8"))

ROWS = [("OSM-calibrated ($t^\\star=0.18$)", "t_star"),
        ("Censored mixture (label free)", "mixture"),
        ("Otsu on the clipped product", "otsu")]

lines = [r"\begin{table}[tbp]", r"\centering",
         r"\caption{Water/non-water thresholds on the three Sentinel-1 scenes. Water area is"
         r" over the whole scene; precision, recall, F1 and IoU are against the OSM permanent-water"
         r" polygons, which never enter the mixture fit. ``Anchor'' is the display value $v$;"
         r" dB is $20(v-1)$.}",
         r"\label{tab:p3cens}",
         r"\small",
         r"\begin{tabular}{lcccccc}", r"\toprule",
         r"Date & Rule & Anchor & dB & Water (km$^2$) & $F_1$ & IoU \\", r"\midrule"]
for dt in ("2026-06-27", "2026-07-04", "2026-07-16"):
    d = D["dates"][dt]
    for name, key in ROWS:
        o = d["osm_" + key]
        anchor = {"t_star": "0.180", "mixture": f"{d['threshold']:.3f}",
                  "otsu": f"{d['otsu']:.3f}"}[key]
        db = 20.0 * (float(anchor) - 1.0)
        lines.append(f"{dt} & {name} & {anchor} & {db:.2f} & "
                     f"{d['water_km2_' + key]:.1f} & {o['f1']:.3f} & {o['iou']:.3f} \\\\")
    lines.append(r"\midrule")
lines = lines[:-1]
lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
out = os.path.join(C.ROOT, "tables", "tab_p3_censored.tex")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("wrote", out)
print(f"new flood: mixture {D['new_flood_km2']['mixture']:.2f} km2 vs "
      f"t* {D['new_flood_km2']['t_star']:.2f} km2 ({D['agreement_pct']:.1f} % apart)")
