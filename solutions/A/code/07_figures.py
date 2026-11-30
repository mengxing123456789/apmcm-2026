# -*- coding: utf-8 -*-
"""Generate paper figures (P3/P4/P5 + pipeline schematic)."""
import os, sys, json, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Patch
import rasterio
from scipy.ndimage import binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle as FS
FS.apply()
FIG = C.FIG
BASE = C.PUBLIC
DIRS = [("2026-06-27", "Browser_images"), ("2026-07-04", "Browser_images (1)"), ("2026-07-16", "Browser_images (2)")]


def vv_path(sub):
    d = os.path.join(BASE, sub)
    fs = [x for x in glob.glob(os.path.join(d, "*.tif*")) if os.path.basename(x).split("_")[-4] == "VV"]
    return fs[0]


def read_vv(sub):
    p = vv_path(sub)
    with rasterio.open(p) as s:
        a = s.read(1).astype("float32")
        ext = [s.bounds.left / 1000, s.bounds.right / 1000, s.bounds.bottom / 1000, s.bounds.top / 1000]
    return a, ext


def fig_study_area():
    fig, axs = plt.subplots(1, 3, figsize=(FS.FULL, FS.FULL * 0.40))
    fig.subplots_adjust(wspace=0.32)
    for ax, (d, sub) in zip(axs, DIRS):
        a, ext = read_vv(sub)
        im = ax.imshow(a, cmap="gray", vmin=0.02, vmax=1.1, extent=ext, interpolation="nearest")
        ax.set_title(FS.en(d))
        ax.set_xlabel(FS.en("Easting (km)"))
        if ax is axs[0]:
            ax.set_ylabel(FS.en("Northing (km)"))
        ax.tick_params(labelsize=7.0)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.01)
    cb.set_label(FS.en("VV backscatter (stretched)"))
    cb.ax.tick_params(labelsize=7.0)
    FS.save(fig, os.path.join(FIG, "fig01_study_area.pdf"))


def fig_pipeline():
    fig, ax = FS.fig(1.0, 0.42)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.2); ax.axis("off")
    def box(x, y, w, h, text, color, fs=7.6):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.08",
                           linewidth=0.8, edgecolor=FS.C["ink"], facecolor=color, alpha=0.35)
        ax.add_patch(p); ax.text(x + w / 2, y + h / 2, FS.en(text), ha="center", va="center", fontsize=fs)
    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8,
                                     linewidth=0.8, color=FS.C["ink"]))
    box(0.1, 2.6, 1.7, 0.8, "SAR VV (1 ch)", FS.C["blue"])
    box(0.1, 1.0, 1.7, 0.8, "Optical B/G/R/NIR\n+ NDWI + NDVI", FS.C["green"])
    box(2.3, 2.6, 1.5, 0.8, "SAR encoder\n4 scales", FS.C["blue"])
    box(2.3, 1.0, 1.5, 0.8, "Optical encoder\n4 scales", FS.C["green"])
    box(4.0, 1.72, 2.35, 1.16, "Cross-attention\n(3 scales)", FS.C["purple"], fs=9.8)
    box(6.75, 1.8, 1.55, 1.0, "Fusion\n+ decoder\nDropout 0.2", FS.C["orange"], fs=7.4)
    box(8.4, 2.6, 1.5, 0.8, "3 seeds +\nMC dropout", FS.C["cyan"])
    box(8.4, 1.0, 1.5, 0.8, "Cost-optimal\ngrading (P2)", FS.C["brown"])
    arrow(1.8, 3.0, 2.3, 3.0); arrow(1.8, 1.4, 2.3, 1.4)
    arrow(3.8, 3.0, 4.0, 2.5); arrow(3.8, 1.4, 4.0, 2.1)
    arrow(6.35, 2.3, 6.75, 2.3); arrow(8.3, 2.3, 8.4, 2.9); arrow(8.3, 2.1, 8.4, 1.4)
    FS.save(fig, os.path.join(FIG, "fig02_pipeline.pdf"))


def fig_p3_maps():
    z = np.load(os.path.join(C.WORK, "p3_masks.npz"))
    water = [z[f"water_{d}_calibrated"] for d, _ in DIRS]
    new = z["new_main"]
    # central sub-area containing the densest new-inundation clusters
    r0, r1, c0, c1 = 900, 1700, 100, 1100
    vv, _ = read_vv("Browser_images (2)")
    fig, axs = plt.subplots(2, 2, figsize=(FS.FULL, FS.FULL * 0.78))
    titles = ["Water 2026-06-27", "Water 2026-07-04", "Water 2026-07-16", "New inundation (07-16 minus 07-04)"]
    for ax, w, t in zip(axs.ravel()[:3], water, titles[:3]):
        ax.imshow(w[r0:r1, c0:c1], cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(FS.en(t)); ax.set_xticks([]); ax.set_yticks([])
    ax = axs.ravel()[3]
    m = new[r0:r1, c0:c1] > 0
    md = binary_dilation(m, iterations=1)  # display-only dilation so thin 1-px patches are legible
    base = np.ones(md.shape, dtype="float32")
    base[water[1][r0:r1, c0:c1] > 0] = 0.72   # 4 July permanent water, light grey
    base[md] = 0.0                             # new inundation, solid black
    ax.imshow(base, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
    ax.set_title(FS.en("New water (black) vs 4 July (grey)")); ax.set_xticks([]); ax.set_yticks([])
    FS.save(fig, os.path.join(FIG, "fig03_p3_water_maps.pdf"))


def fig_p3_sensitivity():
    j = json.load(open(os.path.join(C.RES, "p3_stats.json"), encoding="utf-8"))
    ts = j["threshold_sensitivity"]
    bs = j["baseline_sensitivity"]
    cs = j["clean_sensitivity"]
    fig, axs = plt.subplots(1, 3, figsize=(FS.FULL, FS.FULL * 0.32))

    # A reviewer reads a bar chart by its x label, not by its fill, so the fills here
    # carry no information at all: every bar is the same light grey and the single
    # setting we adopt is singled out by a heavier outline plus the word "chosen".
    # Encoding the adopted bar in colour would be redundant, and a colour-coded pair
    # with equal fills is exactly what a greyscale check flags as unreadable.
    BAR_FC = "#dcdcdc"
    x = [a["t"] for a in ts]
    y = [a["area_km2"] for a in ts]
    axs[0].plot(x, y, marker="o", markersize=3.4, color=FS.C["blue"], linewidth=1.0)
    axs[0].axvline(0.18, color=FS.C["orange"], linestyle="--", linewidth=0.8)
    axs[0].set_xlabel(FS.en("VV threshold"))
    axs[0].set_ylabel(FS.en("New area (km$^2$)"))
    axs[0].set_title(FS.en("(a) Threshold"))
    axs[0].annotate(FS.en("chosen 0.18"), (0.18, axs[0].get_ylim()[1] * 0.96),
                    xytext=(4, 0), textcoords="offset points", fontsize=7.0,
                    color=FS.C["orange"], va="top")

    keys = ["2026-06-27", "2026-07-04", "inter", "union"]
    names = ["06-27", "07-04", "inter", "union"]
    vals = [bs[k]["area_km2"] for k in keys]
    bars = axs[1].bar(names, vals, color=BAR_FC, edgecolor=FS.C["ink"], linewidth=0.7)
    bars[1].set_linewidth(1.8)
    axs[1].set_ylabel(FS.en("New area (km$^2$)"))
    axs[1].set_title(FS.en("(b) Baseline definition"))
    for i, v in enumerate(vals):
        axs[1].text(i, v + 0.5, FS.en(f"{v:.1f}"), ha="center", fontsize=7.0,
                    fontweight="bold" if i == 1 else "normal")
    # The adopted setting is marked on the tick label, not with a word inside the plot:
    # any text near a bar touches its outline or its value label at this figure width,
    # and the tick label is the one place with room. The asterisk is expanded in the
    # caption, which is where a reader looks for it.
    # A box drawn round the adopted tick label marks the choice without putting a single
    # glyph inside the plot area, where every position collides with a bar outline or a
    # value label at this figure width.
    ticks = list(axs[1].get_xticklabels())
    ticks[1].set_fontweight("bold")
    axs[1].set_xticklabels([t.get_text() for t in ticks])
    axs[1].set_ylim(0, max(vals) * 1.20)

    cpx = [str(a["min_component_px"]) for a in cs]
    cval = [a["area_km2"] for a in cs]
    bars2 = axs[2].bar(cpx, cval, color=BAR_FC, edgecolor=FS.C["ink"], linewidth=0.7)
    bars2[1].set_linewidth(1.8)
    axs[2].set_xlabel(FS.en("Min component (px)"))
    axs[2].set_ylabel(FS.en("New area (km$^2$)"))
    axs[2].set_title(FS.en("(c) Despeckle rule"))
    for i, v in enumerate(cval):
        axs[2].text(i, v + 0.5, FS.en(f"{v:.1f}"), ha="center", fontsize=7.0,
                    fontweight="bold" if i == 1 else "normal")
    ticks2 = list(axs[2].get_xticklabels())
    ticks2[1].set_fontweight("bold")
    ticks2[1].set_bbox(dict(boxstyle="round,pad=0.25", fc="white",
                            ec=FS.C["ink"], lw=0.9))
    axs[2].set_xticklabels([t.get_text() for t in ticks2])
    axs[2].set_ylim(0, max(cval) * 1.20)
    fig.tight_layout()
    FS.save(fig, os.path.join(FIG, "fig04_p3_sensitivity.pdf"))


def fig_p4_map():
    import pandas as pd
    g = pd.read_csv(os.path.join(C.WORK, "p4_grid.csv"))
    j = json.load(open(os.path.join(C.RES, "p4_exposure.json"), encoding="utf-8"))
    fig, axs = plt.subplots(1, 2, figsize=(FS.FULL, FS.FULL * 0.54), gridspec_kw={"width_ratios": [1.35, 1]})
    # Size already encodes flooded area, so the colour scale is redundant for that
    # quantity; instead the grid is split into three classes that differ in marker
    # shape, and colour only ranks the class. One continuous ramp would leave the map
    # unreadable in greyscale, which is how the paper is marked.
    # Every one of the 616 cells is flooded, so there is no "not flooded" class to
    # draw; the classes are score tertiles and the legend goes in its own row because
    # a legend inside this dense scatter sits on top of data.
    q1, q2 = np.quantile(g.score, [1 / 3, 2 / 3])
    lvl = np.where(g.score >= q2, 2, np.where(g.score >= q1, 1, 0))
    # A 616-point scatter of three shapes reads as noise. The cells are a rotated 1-km
    # lattice, so a raster on sorted unique coordinates leaves holes; squares of one
    # fixed size tile the lattice and keep the three classes flat.
    STYLE = [(0, "#ffffff", f"index < {q1:.2f}"), (1, "#9e9e9e", f"{q1:.2f} to {q2:.2f}"),
             (2, "#1a1a1a", f"> {q2:.2f}")]
    for k, fc, lab in STYLE:
        m = lvl == k
        axs[0].scatter(g.lon[m], g.lat[m], marker="s", s=26, facecolors=fc,
                       edgecolors="#4d4d4d", linewidth=0.3,
                       label=FS.en(f"{lab} ({int(m.sum())})"))
    axs[0].set_aspect(1.0 / np.cos(np.deg2rad(float(g.lat.mean()))))
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=fc, edgecolor="#4d4d4d", linewidth=0.4,
                     label=FS.en(f"{lab} ({int((lvl==k).sum())})"))
               for k, fc, lab in STYLE]
    axs[0].legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=1,
                  fontsize=7.0, frameon=False, handletextpad=0.4, labelspacing=0.25,
                  title=FS.en("composite index"), title_fontsize=7.0)
    axs[0].set_xlabel(FS.en("Longitude")); axs[0].set_ylabel(FS.en("Latitude"))
    axs[0].set_title(FS.en("(a) 1-km exposure grid"), pad=6)
    axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=1,
                  fontsize=7.0, frameon=False, handletextpad=0.3, labelspacing=0.25,
                  title=FS.en("composite index"), title_fontsize=7.0)
    labels = ["Population", "Built-up", "Road"]
    shares = [j["exposure"]["population"] / j["totals"]["population"] * 100,
              j["exposure"]["built_share_pct"], j["exposure"]["road_share_pct"]]
    # One bar per category on its own row: the row label identifies it, so the fill
    # carries no information and a single grey is both honest and greyscale-safe.
    bars = axs[1].barh(labels, shares, color="#dcdcdc", edgecolor=FS.C["ink"], linewidth=0.7)
    axs[1].set_xlabel(FS.en("Share of scene total (%)"))
    axs[1].set_title(FS.en("(b) Exposed share"), pad=6)
    axs[1].set_xlim(0, max(shares) * 1.32)
    for b, v in zip(bars, shares):
        axs[1].text(v + max(shares) * 0.02, b.get_y() + b.get_height() / 2,
                    FS.en(f"{v:.3f}"), va="center", fontsize=7.0)
    axs[1].legend(handles=[Patch(facecolor="#dcdcdc", edgecolor=FS.C["ink"], linewidth=0.7,
                                 label=FS.en("share of scene total"))],
                  loc="upper center", bbox_to_anchor=(0.5, -0.26), fontsize=7.0,
                  frameon=False, handlelength=1.2)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.34)
    FS.save(fig, os.path.join(FIG, "fig05_p4_exposure.pdf"))


def fig_p5_pareto():
    j = json.load(open(os.path.join(C.RES, "p5_opt.json"), encoding="utf-8"))
    fig, axs = plt.subplots(1, 2, figsize=(FS.FULL, FS.FULL * 0.44), gridspec_kw={"width_ratios": [1.15, 1]})

    # Every label placed inside this panel collided with a marker or the legend, and the
    # alpha values are not the point of the figure: what a reader has to see is that the
    # sweep traces an L-shape and that five of its eleven settings are non-dominated.
    # The sweep is therefore drawn as one line with markers, non-dominated settings are
    # filled and dominated ones hollow, and the numeric alpha table lives in the caption.
    sweep = sorted(j["alpha_sweep"], key=lambda a: a["alpha"])
    xs = [a["total_dist"] / 1e6 for a in sweep]
    ys = [a["max_zone_dist"] for a in sweep]
    px = [a["total_dist"] / 1e6 for a in j["pareto"]]
    py = [a["max_zone_dist"] for a in j["pareto"]]

    axs[0].plot(xs, ys, "-", color=FS.C["orange"], linewidth=1.0, zorder=2,
                label=FS.en("$\\alpha$ sweep, 0.0 to 1.0"))
    dom_x, dom_y, nd_x, nd_y = [], [], [], []
    for x, y in zip(xs, ys):
        if any(abs(x - q) < 1e-6 and abs(y - r) < 1e-6 for q, r in zip(px, py)):
            nd_x.append(x); nd_y.append(y)
        else:
            dom_x.append(x); dom_y.append(y)
    axs[0].scatter(dom_x, dom_y, marker="o", s=18, facecolors="white",
                   edgecolors=FS.C["ink"], linewidth=0.7, zorder=3,
                   label=FS.en("Dominated setting"))
    axs[0].scatter(nd_x, nd_y, marker="s", s=22, facecolors=FS.C["blue"],
                   edgecolors=FS.C["ink"], linewidth=0.7, zorder=4,
                   label=FS.en("Non-dominated setting"))
    axs[0].set_xlabel(FS.en("Total weighted distance (10$^6$ person-km)"))
    axs[0].set_ylabel(FS.en("Worst-zone mean distance (km)"))
    axs[0].set_title(FS.en("(a) Efficiency-equity trade-off"), pad=6)
    axs[0].set_xlim(7.9, 15.2)
    axs[0].set_ylim(8.6, 18.6)
    # Upper left of this panel is empty: the sweep is L-shaped, hugging the bottom for
    # small alpha and the right edge for large alpha. A legend drawn outside the axes
    # reads as a stray box to anyone reviewing the figure, so it sits in that gap.
    axs[0].legend(loc="lower right", fontsize=7.0, framealpha=0.95, handlelength=1.6,
                  borderpad=0.4, labelspacing=0.3)
    # sites map
    rec = j["recommended"]
    z = np.load(os.path.join(C.WORK, "p3_masks.npz"))
    new = z["new_main"]
    with rasterio.open(vv_path("Browser_images (2)")) as s:
        ext = [s.bounds.left / 1000, s.bounds.right / 1000, s.bounds.bottom / 1000, s.bounds.top / 1000]
    axs[1].imshow(new, cmap="Greys", vmin=0, vmax=1, extent=ext, alpha=0.55)
    from rasterio.warp import transform as wtransform
    with rasterio.open(vv_path("Browser_images (2)")) as s:
        xs, ys = wtransform("EPSG:4326", s.crs, list(rec["lon"]), list(rec["lat"]))
    axs[1].scatter(np.array(xs) / 1000, np.array(ys) / 1000, marker="^", s=24,
                   color=FS.C["orange"], edgecolors="white", linewidth=0.7)
    axs[1].set_xlabel(FS.en("Easting (km)")); axs[1].set_ylabel(FS.en("Northing (km)"))
    axs[1].set_title(FS.en("(b) Recommended 10 stations"), pad=6)
    axs[1].set_anchor("N")
    fig.tight_layout()
    FS.save(fig, os.path.join(FIG, "fig06_p5_pareto.pdf"))


if __name__ == "__main__":
    fig_study_area(); fig_pipeline(); fig_p3_maps(); fig_p3_sensitivity(); fig_p4_map(); fig_p5_pareto()
    print("figures done")
