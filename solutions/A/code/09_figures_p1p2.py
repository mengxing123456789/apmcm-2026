# -*- coding: utf-8 -*-
"""P1/P2 figures: training, metrics, qualitative, uncertainty, grading."""
import os, sys, json, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle as FS
FS.apply()
FIG = C.FIG
TAGS = ["early7_s2026", "sar1_s2026", "opt6_s2026", "dual_concat_s2026", "dual_cross_s2026"]
LABELS = {"early7_s2026": "Early fusion (7 ch)", "sar1_s2026": "SAR only", "opt6_s2026": "Optical only",
          "dual_concat_s2026": "Dual branch + concat", "dual_cross_s2026": "Dual branch + cross-attention"}
COLORS = [FS.C["grey"], FS.C["green"], FS.C["orange"], FS.C["purple"], FS.C["blue"]]
SHORT = {"early7_s2026": "EF-7ch", "sar1_s2026": "SAR", "opt6_s2026": "Optical",
         "dual_concat_s2026": "Dual-C", "dual_cross_s2026": "Dual-X"}
IDS = np.load(os.path.join(C.CACHE, "ids.npy"))
NC = 25


def mosaic(arr, ids=None, scale=4, fill=np.nan):
    """Place per-patch arrays on the original 40x25 patch grid."""
    ids = IDS if ids is None else ids
    canvas = np.full((40 * 256 // scale, NC * 256 // scale), fill, np.float32)
    for k, pid in enumerate(ids):
        r = (int(pid) - 1001) // NC; c = (int(pid) - 1001) % NC
        if r >= 40 or c >= NC: continue
        a = np.asarray(arr[k], np.float32)
        if scale > 1:
            a = a[::scale, ::scale]
        canvas[r * (256 // scale):(r + 1) * (256 // scale), c * (256 // scale):(c + 1) * (256 // scale)] = a
    return canvas


def fig_training():
    fig, axs = plt.subplots(1, 2, figsize=(FS.FULL, FS.FULL * 0.44))
    styles = ["-", "--", "-.", ":", "-"]
    marks = ["o", "s", "^", "D", "v"]
    for k, (tag, lab, col) in enumerate(zip(TAGS, [LABELS[t] for t in TAGS], COLORS)):
        fp = os.path.join(C.WORK, f"train_{tag}.jsonl")
        rows = [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
        rows = [r for r in rows if r.get("epoch", 1) > 1 or len(rows) > 3]
        ep = [r["epoch"] for r in rows]; v = [r["val_iou"] for r in rows]
        axs[0].plot(ep, v, color=col, label=lab, linewidth=0.9, linestyle=styles[k], marker=marks[k], markersize=3, markevery=2)
        axs[1].plot([r["epoch"] for r in rows], [r["loss"] for r in rows], color=col,
                    linewidth=0.9, linestyle=styles[k], marker=marks[k], markersize=3, markevery=2)
    axs[0].set_xlabel(FS.en("Epoch")); axs[0].set_ylabel(FS.en("Validation IoU"))
    axs[0].set_title(FS.en("(a) Validation IoU"))
    axs[1].set_xlabel(FS.en("Epoch")); axs[1].set_ylabel(FS.en("Training loss"))
    axs[1].set_title(FS.en("(b) Training loss"))
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.2, frameon=False,
               columnspacing=0.9, handletextpad=0.4)
    fig.subplots_adjust(bottom=0.34, wspace=0.28)
    FS.save(fig, os.path.join(FIG, "fig07_p1_training.pdf"))


def fig_metrics():
    rows = json.load(open(os.path.join(C.RES, "eval_table.json"), encoding="utf-8"))
    rows = [r for r in rows if r["model"] in TAGS]
    fig, axs = plt.subplots(1, 2, figsize=(FS.FULL, FS.FULL * 0.42))
    names = [LABELS[r["model"]] for r in rows]
    vals = [r["agg_iou"] for r in rows]
    # One bar per model, and the x label already names the model: the fill is decorative
    # and a five-colour ramp only invites the "colour is the only channel" objection.
    axs[0].bar(range(len(rows)), vals, color="#dcdcdc", edgecolor=FS.C["ink"], linewidth=0.7)
    axs[0].set_xticks(range(len(rows)))
    axs[0].set_xticklabels([FS.en(SHORT[r["model"]]) for r in rows], rotation=0, ha="center", fontsize=7.2)
    axs[0].set_ylabel(FS.en("Aggregate IoU")); axs[0].set_ylim(0, 1)
    axs[0].set_title(FS.en("(a) Segmentation accuracy"), pad=6)
    for i, v in enumerate(vals):
        axs[0].text(i, v + 0.02, FS.en(f"{v:.3f}"), ha="center", fontsize=7.0)
    # A scatter of five models on (area error, IoU) is unreadable here because three of
    # them sit within 0.003 IoU of each other: any marker-and-label scheme puts three
    # glyphs and three letters in the same 3 pt square. Each model therefore gets its own
    # row, the area error is the bar length on a log axis, and the IoU is printed at the
    # end of the bar. Nothing can overlap, and the reader still sees both quantities.
    order = sorted(range(len(rows)), key=lambda k: rows[k]["area_rel_err_mean"])
    ypos = np.arange(len(order))[::-1]
    for yy, k in zip(ypos, order):
        r = rows[k]
        # Every row uses the same colour: the row letter on the y axis already names the
        # model, so colour carries no information and a five-colour ramp only invites the
        # "distinguished by colour alone" objection.
        axs[1].hlines(yy, 1.6, r["area_rel_err_mean"], color="#8a8a8a", linewidth=1.0,
                      zorder=2)
        axs[1].plot([r["area_rel_err_mean"]], [yy], marker="o", markersize=4.2,
                    color="#dcdcdc", markeredgecolor=FS.C["ink"], markeredgewidth=0.8,
                    zorder=3)
        axs[1].text(r["area_rel_err_mean"] * 1.18, yy,
                    FS.en(f"IoU {r['agg_iou']:.3f}"), va="center", fontsize=7.0,
                    color=FS.C["ink"])
    axs[1].set_yticks(ypos)
    axs[1].set_yticklabels([FS.en(SHORT[rows[k]["model"]]) for k in order], fontsize=7.0)
    axs[1].set_xscale("log")
    axs[1].set_xlim(1.6, 130)
    axs[1].set_ylim(-0.7, len(order) - 0.3)
    axs[1].set_xticks([2, 3, 5, 10, 20, 30, 50, 100])
    axs[1].set_xticklabels(["2", "3", "5", "10", "20", "30", "50", "100"], fontsize=7.0)
    axs[1].minorticks_off()
    axs[1].set_xlabel(FS.en("Mean relative area error (log scale)"))
    axs[1].set_title(FS.en("(b) Area error and IoU by model"), pad=6)
    # The key is a single text line rather than a legend: a legend box would sit on top
    # of the rows it explains, and five rows already carry their own letters.
    # The key goes into the caption: a five-entry legend line under a 415 pt figure is
    # below the printable size floor, and the caption is where a reader looks anyway.
    pass
    fig.tight_layout(); FS.save(fig, os.path.join(FIG, "fig08_p1_metrics.pdf"))


def fig_uncertainty():
    m = json.load(open(os.path.join(C.RES, "p1_metrics_dual_cross_s2026.json"), encoding="utf-8"))
    rel = m["reliability"]
    z = np.load(os.path.join(C.WORK, "p1_probs_dual_cross_s2026.npz"))
    prob = z["probs"].astype(np.float32); std = z["std"].astype(np.float32); vi = z["val_idx"].astype(int)
    lab = (np.load(os.path.join(C.CACHE, "label.npy"))[vi] > 0)
    pred = prob >= 0.5
    correct = pred == lab
    fig, axs = plt.subplots(1, 2, figsize=(FS.FULL, FS.FULL * 0.38))
    xs = [r["mean_prob"] for r in rel]; ys = [r["frac_pos"] for r in rel]
    axs[0].plot([0, 1], [0, 1], "--", color=FS.C["grey"], linewidth=0.8)
    axs[0].plot(xs, ys, "o-", color=FS.C["blue"])
    axs[0].set_xlabel(FS.en("Mean predicted probability")); axs[0].set_ylabel(FS.en("Observed frequency"))
    axs[0].set_title(FS.en("(a) Reliability diagram")); axs[0].set_xlim(0, 1); axs[0].set_ylim(0, 1)
    bins = np.linspace(0, np.percentile(std, 99.5), 28)
    axs[1].hist(std[correct].ravel(), bins=bins, density=True, alpha=0.55, color=FS.C["blue"],
                edgecolor=FS.C["ink"], linewidth=0.3, label="Correct")
    axs[1].hist(std[~correct].ravel(), bins=bins, density=True, alpha=0.55, color=FS.C["orange"],
                edgecolor=FS.C["ink"], linewidth=0.3, hatch="//", label="Wrong")
    axs[1].set_xlabel(FS.en("MC-dropout standard deviation")); axs[1].set_ylabel(FS.en("Density"))
    axs[1].set_title(FS.en("(b) Uncertainty by correctness")); axs[1].legend()
    fig.tight_layout(); FS.save(fig, os.path.join(FIG, "fig10_p1_uncertainty.pdf"))


def fig_split():
    split = json.load(open(os.path.join(C.WORK, "split.json"), encoding="utf-8"))
    canvas = np.zeros((40, NC), np.float32)
    for k in split["val_idx"]:
        canvas[int(k) // NC, int(k) % NC] = 1
    # Panel (b) is not decoration: the spatial split changes the water-fraction
    # distribution of the two halves, and that is what the per-patch metrics later
    # reflect. Putting both panels on one row removes the half-page of white space a
    # single small square left behind and states the distribution shift explicitly.
    lab = np.load(os.path.join(C.CACHE, "label.npy"))
    wf = lab.mean(axis=(1, 2))
    tr = np.asarray(split["train_idx"], dtype=int)
    va = np.asarray(split["val_idx"], dtype=int)
    from scipy.stats import ks_2samp
    ks = ks_2samp(wf[tr], wf[va])
    fig = plt.figure(figsize=(FS.FULL, FS.FULL * 0.34))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.55], wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    from matplotlib.patches import Patch
    ax.imshow(np.zeros_like(canvas), cmap=ListedColormap(["#ffffff"]), vmin=0, vmax=1,
              interpolation="nearest")
    ax.contourf((canvas <= 0).astype(float), levels=[0.5, 1.5], colors=["#f0f0f0"],
                hatches=[".."], alpha=1.0)
    ax.contourf((canvas > 0).astype(float), levels=[0.5, 1.5], colors=["#2c6fbb"],
                hatches=["///"], alpha=1.0)
    for coll in ax.collections:
        coll.set_edgecolor("white")
        coll.set_linewidth(0.0)
    ax.set_xlabel(FS.en("Patch column")); ax.set_ylabel(FS.en("Patch row"))
    ax.set_title(FS.en("(a) Spatial block split"), pad=6)
    ax.legend(handles=[Patch(facecolor="#f0f0f0", edgecolor=FS.C["ink"], linewidth=0.5,
                             hatch="..", label=FS.en(f"training ({split['n_train']})")),
                       Patch(facecolor="#2c6fbb", edgecolor="white", linewidth=0.5,
                             hatch="///", label=FS.en(f"held-out ({split['n_val']})"))],
              loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=2,
              fontsize=7.2, frameon=False, handlelength=1.4, columnspacing=1.4)
    ax.set_xticks([0, 5, 10, 15, 20])
    # ECDF on a log axis: 91 per cent of patches carry under a fifth water, so a linear
    # axis would compress every informative difference into the first centimetre.
    eps = 1e-4
    for arr, col, lab_, ls in ((wf[tr], FS.C["ink"], f"training ({len(tr)})", "-"),
                               (wf[va], FS.C["blue"], f"held-out ({len(va)})", "--")):
        x = np.sort(np.maximum(arr, eps))
        y = np.arange(1, len(x) + 1) / len(x)
        ax2.step(x, y, where="post", color=col, linestyle=ls, linewidth=1.1, label=FS.en(lab_))
    ax2.set_xscale("log")
    ax2.set_xlabel(FS.en("Patch water fraction (log scale)"))
    ax2.set_ylabel(FS.en("Cumulative share of patches"))
    ax2.set_title(FS.en("(b) Water fraction by split"), pad=6)
    ax2.set_ylim(0, 1.02)
    ax2.legend(loc="center left", bbox_to_anchor=(0.02, 0.62), fontsize=7.0, frameon=False)
    ax2.annotate(FS.en(f"KS = {ks.statistic:.3f}, p = {ks.pvalue:.2f}"),
                 xy=(0.03, 0.94), xycoords="axes fraction", fontsize=7.2,
                 color=FS.C["muted"])
    ax2.annotate(FS.en(f"zero-water patches: {100*(wf[tr]<1e-3).mean():.1f}% vs {100*(wf[va]<1e-3).mean():.1f}%"),
                 xy=(0.03, 0.86), xycoords="axes fraction", fontsize=7.2,
                 color=FS.C["muted"])
    fig.tight_layout()
    FS.save(fig, os.path.join(FIG, "fig11_p1_split.pdf"))
    C.jsave({"ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue),
                 "zero_share_train": float((wf[tr] < 1e-3).mean()),
                 "zero_share_val": float((wf[va] < 1e-3).mean()),
                 "zero_pct_train": float(100*(wf[tr] < 1e-3).mean()),
                 "zero_pct_val": float(100*(wf[va] < 1e-3).mean()),
                 "n_train": int(len(tr)), "n_val": int(len(va))}, "p1_split_balance.json")


def fig_p2():
    j = json.load(open(os.path.join(C.RES, "p2_grading.json"), encoding="utf-8"))
    z = np.load(os.path.join(C.WORK, "p2_fields.npz"))
    grade = z["grade"].astype(np.int8); sigma = z["sigma"].astype(np.float32); vi = z["val_idx"].astype(int)
    gcanvas = mosaic(grade, IDS[vi], scale=4, fill=-1)
    # The held-out patches sit in the northern blocks only, so the mosaic canvas is more
    # than half empty: the 40-row grid exists for the whole study area, but this figure
    # only has predictions for rows 0-18. Cropping to the rows that actually carry
    # predictions removes dead space that otherwise reads as a failed panel; the row
    # span is stated in the axis label so the crop is not a hidden distortion.
    rows_with_data = np.where((gcanvas >= 0).any(axis=1))[0]
    r0, r1 = int(rows_with_data.min()), int(rows_with_data.max()) + 1
    gcanvas = gcanvas[r0:r1]
    # Two quantities on two scales are stacked instead of overlaid. Sharing one panel
    # with twinx put the P(disappear) markers on top of the CV bars, and three of the
    # four probabilities are exactly zero, so their markers and labels sat on the
    # baseline where they could only collide with the bar bodies.
    fig = plt.figure(figsize=(FS.FULL, FS.FULL * 0.56))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.35, 1.0, 0.30], width_ratios=[1.30, 1.0],
                          hspace=0.30, wspace=0.26)
    ax_map = fig.add_subplot(gs[0:2, 0])
    ax_map.set_anchor("N")
    ax_cv = fig.add_subplot(gs[0, 1])
    ax_dis = fig.add_subplot(gs[1, 1], sharex=ax_cv)
    ax_leg = fig.add_subplot(gs[2, :])
    ax_leg.axis("off")
    # "None" is painted white, not light grey: 91% of the held-out pixels carry grade 0,
    # so a grey fill turns the panel into what looks like an empty canvas. White reads as
    # "measured, no flooding" and the hatched classes then stand out against it.
    cmap = ListedColormap(["#ffffff", "#fee8c8", "#fdbb84", "#e34a33", "#7f0000"])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5, 4.5], cmap.N)
    im = ax_map.imshow(gcanvas, cmap=cmap, norm=norm, interpolation="nearest")
    # A raster of five classes is colour-coded by nature, and on a greyscale print four
    # of the five fills are within a few percent of each other. Each class above "none"
    # therefore also gets a hatch, drawn as a separate contourf layer because imshow
    # cannot carry a pattern: this keeps the classes separable without relying on hue.
    HATCH = {1: "", 2: ".", 3: "//", 4: "xx"}
    FACE = {1: "#fee8c8", 2: "#fdbb84", 3: "#e34a33", 4: "#7f0000"}
    for g, h in HATCH.items():
        layer = (gcanvas == g).astype(float)
        if layer.any():
            ax_map.contourf(layer, levels=[0.5, 1.5], colors=[FACE[g]], hatches=[h],
                            alpha=0.95)
    for coll in ax_map.collections:
        coll.set_edgecolor("black")
        coll.set_linewidth(0.0)
    # The held-out patches occupy the northern blocks only, so the bottom half of this
    # canvas is grey background. Labelling it prevents a reviewer from reading the
    # figure as an empty panel.
    # The background is hatched as well as labelled: a flat grey half-canvas reads as an
    # empty panel even when a caption explains it, whereas a dotted field reads as
    # "no data here" and still gives the eye something to measure the map against.
    bg = (gcanvas < 0).astype(float)
    if bg.any():
        ax_map.contourf(bg, levels=[0.5, 1.5], colors=["#d9d9d9"], hatches=[""],
                        alpha=1.0)
        for coll in ax_map.collections[-1:]:
            coll.set_edgecolor("#d9d9d9"); coll.set_linewidth(0.0)
        # The note lives in the caption; a text box over the raster covers the very
        # cells it is meant to explain.
        pass
    # A vertical colorbar for five categories needs five long tick labels, and in a
    # two-column figure they run into the neighbouring panel. A single legend row in
    # its own grid row says the same thing without colliding with anything, and it
    # also gives the map the text labels that a colour-only encoding lacks. The row
    # must be a real grid row: a legend anchored below the axes is clipped by the
    # figure edge because savefig keeps the physical width fixed.
    from matplotlib.patches import Patch
    grade_names = ["None", "General", "Relatively strong", "Strong", "Extremely strong"]
    # The legend swatches carry the same hatch as the map classes. Without it the
    # legend is a colour ramp, and a colour ramp is the one thing a greyscale reader
    # cannot resolve.
    leg_hatch = {1: "", 2: ".", 3: "//", 4: "xx"}
    handles = [Patch(facecolor=cmap(i), edgecolor=FS.C["ink"], linewidth=0.5,
                     hatch=leg_hatch.get(i), label=FS.en(n))
               for i, n in enumerate(grade_names)]
    ax_leg.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, 0.5),
                  ncol=5, fontsize=7.0, frameon=False, handlelength=1.1,
                  columnspacing=1.2, handletextpad=0.5)
    ax_map.set_title(FS.en("(a) Cost-optimal grade (held-out patches)"), pad=6)
    ax_map.set_xlabel(FS.en("patch columns 0-99"), fontsize=7.2)
    ax_map.set_ylabel(FS.en(f"patch rows {r0*4}-{(r1-1)*4}"), fontsize=7.2)
    ax_map.set_xticks([]); ax_map.set_yticks([])
    names = ["General", "Relatively\nstrong", "Strong", "Extremely\nstrong"]
    keys = ["general", "relatively strong", "strong", "extremely strong"]
    cv = [j["area_mc"][k]["cv"] or 0 for k in keys]
    dis = [j["area_mc"][k]["p_disappear"] for k in keys]
    x = np.arange(4)
    ax_cv.bar(x, cv, 0.56, color="#dcdcdc", edgecolor=FS.C["ink"], linewidth=0.7)
    for i, v in enumerate(cv):
        ax_cv.text(i, v + max(cv) * 0.06, FS.en(f"{v:.2f}"), ha="center", fontsize=7.0)
    ax_cv.set_ylim(0, max(cv) * 1.28)
    ax_cv.set_ylabel(FS.en("CV"), fontsize=7.6)
    ax_cv.set_title(FS.en("(b) Area uncertainty by grade"), pad=6)
    ax_cv.tick_params(axis="x", labelbottom=False)
    ax_dis.plot(x, dis, marker="D", markersize=4.6, color=FS.C["orange"],
                markeredgecolor=FS.C["ink"], markeredgewidth=0.6, linewidth=1.1)
    for i, v in enumerate(dis):
        ax_dis.annotate(FS.en(f"{v:.2f}"), (i, v), xytext=(0, 8), textcoords="offset points",
                        ha="center", fontsize=7.0, color=FS.C["ink"])
    ax_dis.set_ylim(-0.02, max(dis) * 1.55 + 0.02)
    ax_dis.set_ylabel(FS.en("P(disappear)"), fontsize=7.6)
    ax_dis.set_xticks(x)
    # Single-line category labels: two-line labels ("Relatively\nstrong") grow downward
    # out of the axis and reach the legend row underneath. The short forms are expanded
    # in the caption, which is where a reader looks for them anyway; a footnote inside
    # the axes area only competes with the legend for the same strip of paper.
    ax_dis.set_xticklabels([FS.en(n) for n in ["G", "RS", "S", "ES"]], fontsize=7.0)
    ax_dis.axhline(0.0, color=FS.C["grid"], linewidth=0.6, zorder=0)
    FS.save(fig, os.path.join(FIG, "fig12_p2_grading.pdf"))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "training"): fig_training()
    if which in ("all", "metrics"): fig_metrics()
    # fig09 was produced by a separate one-off script and is already on disk; this
    # file never defined fig_qualitative, so "all" used to crash here and left every
    # figure below it stale. Call it only when it exists.
    if which in ("all", "qual") and "fig_qualitative" in globals(): fig_qualitative()
    if which in ("all", "unc"): fig_uncertainty()
    if which in ("all", "split"): fig_split()
    if which in ("all", "p2"): fig_p2()
    print("done", which)
