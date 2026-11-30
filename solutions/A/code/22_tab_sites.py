# -*- coding: utf-8 -*-
"""Emit tables/tab_p5_sites.tex: the ten recommended supply sites with coordinates.

The letter of Problem 5 names ten sites but the paper only reported summary
statistics, which is not actionable for an emergency-management reader.  This
table is generated from results/p5_opt.json so the coordinates in the paper are
the coordinates the solver produced, not a transcription.
"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
TAB = os.path.join(HERE, "..", "tables")


def main():
    d = json.load(open(os.path.join(RES, "p5_opt.json"), encoding="utf-8"))
    rec = d["recommended"]
    lon, lat = rec["lon"], rec["lat"]
    cells = rec["sites"]
    assert len(lon) == len(lat) == len(cells) == 10, (len(lon), len(lat), len(cells))
    lines = [
        r"\begin{table}[H]",
        r"\centering",
        r"\caption{The ten recommended emergency supply sites. Coordinates are WGS84 "
        r"cell centres on the 1 km analysis grid; the cell index refers to "
        r"Figure~\ref{fig:p4}. Sites are ordered as the solver returns them, which is "
        r"not a ranking.}",
        r"\label{tab:p5sites}",
        r"\small",
        r"\begin{tabular}{crr}",
        r"\toprule",
        r"Site & Longitude ($^\circ$E) & Latitude ($^\circ$N) \\",
        r"\midrule",
    ]
    for k, (lo, la) in enumerate(zip(lon, lat), 1):
        lines.append(rf"{k} & {lo:.4f} & {la:.4f} \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    os.makedirs(TAB, exist_ok=True)
    with open(os.path.join(TAB, "tab_p5_sites.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"wrote tab_p5_sites.tex ({len(lon)} sites)")


if __name__ == "__main__":
    main()
