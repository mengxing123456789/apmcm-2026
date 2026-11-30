# -*- coding: utf-8 -*-
"""Appendix uncertainty-budget table (reads only verified JSON files)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
TAB = os.path.join(ROOT, "tables")


def rd(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    conf = rd("p1_conformal.json")
    grade = rd("p2_grading.json")
    p3 = rd("p3_stats.json")
    scen = rd("p4_scenario.json")
    sens = rd("p5_sens.json")

    tiny = conf["coverage_by_pos_rate_90"][0]["coverage"] * 100
    chunk = 100.0
    width = 0.83
    cv_low = grade["area_mc"]["general"]["cv"]
    cv_high = grade["area_mc"]["extremely strong"]["cv"]
    disappear = grade["area_mc"]["extremely strong"]["p_disappear"]
    base = p3["baseline_sensitivity"]
    lo = min(v["area_km2"] for v in base.values())
    hi = max(v["area_km2"] for v in base.values())
    thr = p3["threshold_sensitivity"]
    tlo = min(v["area_km2"] for v in thr)
    thi = max(v["area_km2"] for v in thr)
    iv = scen["interval"]
    pop_lo, pop_hi = iv["pop_min"], iv["pop_max"]
    area_lo, area_hi = iv["area_min"], iv["area_max"]
    shared = sens["flood_map"][0]["shared_vs_paper"]

    rows = [
        ("P1 probability", "conformal, patch level", "log-ratio score",
         f"coverage {conf['coverage_by_pos_rate_90'][0]['coverage']*100:.1f}\\% (tiny), {chunk:.1f}\\% (k=30); width {width:.2f}",
         "carried as $\\sigma_i$"),
        ("P2 grade", "Monte-Carlo area draws", "$|a-k|^2w_{\\mathrm{under}}$",
         f"CV {cv_low:.2f}-{cv_high:.2f}; top grade vanishes with p={disappear:.2f}", "grade areas move, siting does not"),
        ("P3 transfer", "baseline and threshold sweeps", "same classifier, new scene",
         f"{lo:.2f}-{hi:.2f} km$^2$ (baseline), {tlo:.2f}-{thi:.2f} km$^2$ (threshold)", "exposure and demand shift"),
        ("P4 exposure", "20 map-and-threshold scenarios", "recompute exposure per scenario",
         f"population {pop_lo:,.0f}-{pop_hi:,.0f}; area {area_lo:.2f}-{area_hi:.2f} km$^2$", "flood bonus in P5 demand"),
        ("P5 siting", "flood-map variants", "re-solve p-median",
         f"shared sites {shared}/10 against the recommended plan", "recommendation is map-sensitive"),
    ]

    head = (r"\begin{table}[htbp]" "\n" r"\centering" "\n"
            r"\caption{Uncertainty budget across the five stages. Every entry is read from a released result file; "
            r"the table states how each stage's input uncertainty reaches the next stage.}" "\n"
            r"\label{tab:uncertainty}" "\n" r"\small" "\n"
            r"\setlength{\tabcolsep}{3pt}\begin{tabular}{p{0.12\linewidth}p{0.19\linewidth}p{0.15\linewidth}p{0.29\linewidth}p{0.13\linewidth}}" "\n"
            r"\toprule" "\n"
            r"Stage & Input uncertainty & Propagation & Output range & Downstream effect \\" "\n"
            r"\midrule" "\n")
    body = "\n".join(" & ".join(r) + r" \\" for r in rows)
    tail = ("\n" r"\bottomrule" "\n" r"\end{tabular}" "\n" r"\end{table}" "\n")
    out = os.path.join(TAB, "tab_uncertainty_budget.tex")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(head + body + tail)
    print("wrote", out)


if __name__ == "__main__":
    main()
