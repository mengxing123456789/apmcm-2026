# -*- coding: utf-8 -*-
"""Appendix map-robustness stress test: compare the three published flood-map plans."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
TAB = os.path.join(ROOT, "tables")


def main():
    with open(os.path.join(RES, "p5_sens.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    rows = []
    for m in d["flood_map"]:
        rows.append((m["label"], m["total_dist"] / 1e6, m["coverage"], m["min_zone_cov"],
                     m["shared_vs_paper"]))
    head = (r"\begin{table}[htbp]" "\n" r"\centering" "\n"
            r"\caption{Map-robustness stress test for P5. The three plans are solved on union, calibrated and "
            r"intersection flood masks with the same 180-candidate pool and 300 demand points; the last column "
            r"counts sites shared with the recommended plan. This is a stress test, not a replacement.}" "\n"
            r"\label{tab:maprobust}" "\n" r"\small" "\n"
            r"\begin{tabular}{p{0.32\linewidth}rrrr}" "\n"
            r"\toprule" "\n"
            r"Flood map & Total distance (10$^6$ person-km) & Coverage & Min-zone coverage & Shared sites \\" "\n"
            r"\midrule" "\n")
    body = "\n".join(f"{a} & {b:.2f} & {c:.3f} & {e:.3f} & {s}/10 \\\\" for a, b, c, e, s in rows)
    tail = ("\n" r"\bottomrule" "\n" r"\end{tabular}" "\n" r"\end{table}" "\n")
    out = os.path.join(TAB, "tab_p5_maprobust.tex")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(head + body + tail)
    print("wrote", out)


if __name__ == "__main__":
    main()
