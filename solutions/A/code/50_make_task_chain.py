# -*- coding: utf-8 -*-
"""Draw the five-stage task chain as a single vector figure (appendix)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
FIG = os.path.join(ROOT, "figures")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 7,
    "axes.linewidth": 0.0,
    "pdf.fonttype": 42,
})


def rd(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def box(ax, x, y, w, h, title, lines, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=0.6, edgecolor="#333333", facecolor=fc))
    ax.text(x + w / 2, y + h - 0.055, title, ha="center", va="top", fontsize=6.8, fontweight="bold")
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.115 - 0.052 * i, line, ha="center", va="top", fontsize=6.2)


def main():
    ens = rd("p1_ensemble.json")
    grade = rd("p2_grading.json")
    p3 = rd("p3_stats.json")
    p4 = rd("p4_exposure.json")

    iou = ens["components"][0]["agg_iou"]
    a = grade["area_km2"]
    flood = p3["main"]["area_km2"]
    pop = p4["exposure"]["population"]

    fig, ax = plt.subplots(figsize=(5.76, 1.95))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    w, h, y = 0.188, 0.70, 0.16
    xs = [0.004, 0.201, 0.398, 0.595, 0.792]
    colors = ["#eef3f8", "#eef7ef", "#fbf4e8", "#f4eef8", "#f7eeee"]
    titles = ["P1 Field", "P2 Grade", "P3 Transfer", "P4 Exposure", "P5 Siting"]
    bodies = [
        ["S1 + S2 input", "dual branch, 6 members", f"IoU {iou:.3f}", r"$p_i,\ \sigma_i$"],
        ["score to 4 grades", "DP cuts", f"{a['general']:.1f}/{a['relatively strong']:.1f}", f"{a['strong']:.1f}/{a['extremely strong']:.1f}"],
        ["pseudo-dB check", "OSM calibration", f"{flood:.2f} km2", "6.51-22.99"],
        ["population, built", "roads, flood share", f"{int(pop):,} people", "score $E_c$"],
        ["p-median", "30 scenarios", "10 sites", "letter"],
    ]
    for x, t, lines, fc in zip(xs, titles, bodies, colors):
        box(ax, x, y, w, h, t, lines, fc)

    for x in xs[:-1]:
        ax.add_patch(FancyArrowPatch((x + w + 0.004, y + h / 2), (x + 0.196, y + h / 2),
                                     arrowstyle="-|>", mutation_scale=9, linewidth=0.7, color="#444444"))

    ax.text(0.5, 0.035, "one probability field, one grade map, one exposure surface, one siting decision",
            ha="center", va="center", fontsize=6.8, style="italic")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.005)
    out = os.path.join(FIG, "fig00_task_chain.pdf")
    fig.savefig(out, bbox_inches="tight", pad_inches=0.01)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
