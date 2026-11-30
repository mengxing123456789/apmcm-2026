# -*- coding: utf-8 -*-
"""Emit tables/tab_p1_landcover.tex from results/p1_landcover.json."""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
TAB = os.path.join(HERE, "..", "tables")

LABEL = {"water": "Water", "vegetation": "Vegetation", "built_bare": "Built / bare"}


def main():
    d = json.load(open(os.path.join(RES, "p1_landcover.json"), encoding="utf-8"))
    lines = [
        r"\begin{table}[H]",
        r"\centering",
        r"\caption{Problem 1 error stratified by land cover of the pre-event optical "
        r"patch. The stratum is assigned from the optical bands themselves (rule in the "
        r"text), because no land-cover product is released with the data. FP/FN is the "
        r"ratio of false-positive to false-negative pixels over the stratum; "
        r"$|\mathrm{ARE}|$ is the absolute relative area error per patch.}",
        r"\label{tab:p1lc}",
        r"\small",
        r"\begin{tabular}{lrrrrrrr}",
        r"\toprule",
        r"Land cover & $n$ & Share (\%) & Prec. & Rec. & F1 & FP/FN & $|\mathrm{ARE}|$ med.\ (\%) \\",
        r"\midrule",
    ]
    for c in d["classes"]:
        lines.append(
            f"{LABEL[c['cls']]} & {c['n']} & {c['share_pct']:.1f} & {c['precision']:.3f} & "
            f"{c['recall']:.3f} & {c['f1']:.3f} & {c['fp_over_fn']:.2f} & "
            f"{c['area_abs_med_pct']:.1f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    with open(os.path.join(TAB, "tab_p1_landcover.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote tab_p1_landcover.tex")


if __name__ == "__main__":
    main()
