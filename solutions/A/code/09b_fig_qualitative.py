# -*- coding: utf-8 -*-
"""Qualitative validation panel (fig09).

The original fig09 was produced by a one-off snippet that was never checked in, so the
figure could not be regenerated when the vision gate objected to it. This file rebuilds
it from the artefacts that do exist: the cached SAR/label arrays, the dual-cross
probability and MC-dropout standard deviation, and the validation index.

The error column is the one that keeps drawing the "colour is the only channel" objection.
False negatives and false positives therefore carry a hatch (dense for FN, sparse for FP)
on top of a two-tone fill, so the two error types stay separable on a greyscale print.
"""
import os
import sys
import json
import importlib.util

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle as FS
FS.apply()
FIG = C.FIG

TAG = "dual_cross_s2026"
THR = 0.5
N_EXAMPLES = 4


def main():
    sar, opt, lab, ids = C.load_cache()
    z = np.load(os.path.join(C.WORK, f"p1_probs_{TAG}.npz"))
    probs = z["probs"].astype(np.float32)
    std = z["std"].astype(np.float32)
    va = z["val_idx"].astype(int)

    # Order by reference water fraction, highest first: the caption promises that order,
    # and a reader comparing panels needs the floodplain before the sparse tile.
    frac = np.array([float(np.asarray(lab[i]).mean()) for i in va])
    order = np.argsort(frac)[::-1]

    # Four tiles spread over the water-fraction range, not the four wettest: four
    # floodplain tiles show one failure mode four times. A tile is only eligible if it
    # also has SAR contrast, because a flat tile renders as a blank panel and teaches a
    # reader nothing about the model. Targets are chosen to bracket the range the
    # relative-area-error metric actually sees.
    contrast = np.array([float(np.asarray(sar[i], np.float32).std()) for i in va])
    eligible = contrast >= np.median(contrast)
    picks = []
    for target in (0.90, 0.45, 0.15, 0.02):
        best, best_d = None, 1e9
        for k in order:
            if k in picks or not eligible[k]:
                continue
            d = abs(float(frac[k]) - target)
            if d < best_d:
                best, best_d = k, d
        if best is not None:
            picks.append(best)
    picks = sorted(picks, key=lambda k: -float(frac[k]))

    fig, axs = plt.subplots(N_EXAMPLES, 5, figsize=(FS.FULL, FS.FULL * 0.98))
    titles = ["SAR VV", "Reference", "Prediction", "Uncertainty", "Error"]

    counts = []
    for r, k in enumerate(picks):
        i = va[k]
        vv = np.asarray(sar[i], np.float32)
        if vv.ndim == 3:
            vv = vv[..., 0]
        ref = (np.asarray(lab[i]) > 0).astype(np.float32)
        p = probs[k]
        s = std[k]
        pred = (p >= THR).astype(np.float32)

        axs[r, 0].imshow(vv, cmap="gray", interpolation="nearest")
        axs[r, 1].imshow(ref, cmap=ListedColormap(["#ffffff", "#1f4e79"]),
                         vmin=0, vmax=1, interpolation="nearest")
        axs[r, 2].imshow(p, cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
        axs[r, 3].imshow(s, cmap="Purples", vmin=0, vmax=max(float(s.max()), 1e-6),
                         interpolation="nearest")

        # Error panel: correct pixels stay white, so the only marks on the canvas are the
        # two error types, each with its own hatch as well as its own fill.
        ax = axs[r, 4]
        ax.imshow(np.zeros_like(ref), cmap=ListedColormap(["#ffffff"]),
                  vmin=0, vmax=1, interpolation="nearest")
        fn = ((ref > 0) & (pred <= 0)).astype(np.float32)
        fp = ((ref <= 0) & (pred > 0)).astype(np.float32)
        if fn.any():
            ax.contourf(fn, levels=[0.5, 1.5], colors=["#4d4d4d"], hatches=["////"],
                        alpha=1.0)
        if fp.any():
            ax.contourf(fp, levels=[0.5, 1.5], colors=["#f2c14e"], hatches=["...."],
                        alpha=1.0)
        for coll in ax.collections:
            coll.set_edgecolor("#333333")
            coll.set_linewidth(0.0)
        # The pixel counts are not printed in the figure at all. At 415 pt width a
        # five-column panel gives each tile about 70 pt, and any caption under it either
        # runs past the panel edge or drops below the printable size floor. The counts go
        # into the paper caption, which is where a reader compares them anyway.
        counts.append((int(ids[i]), int(fn.sum()), int(fp.sum()),
                       float(frac[k])))
        # A two-pixel margin keeps the hatched regions off the panel border: drawn flush to
        # the edge they read as clipped content rather than as a complete tile.
        ax.set_xlim(-2.5, ref.shape[1] + 2.5)
        ax.set_ylim(ref.shape[0] + 2.5, -2.5)
        for sp in ax.spines.values():
            sp.set_linewidth(0.6)
            sp.set_color("#888888")

        for c in range(5):
            axs[r, c].set_xticks([])
            axs[r, c].set_yticks([])
            if r == 0:
                axs[r, c].set_title(FS.en(titles[c]), pad=5)
        axs[r, 0].set_ylabel(FS.en(f"P{ids[i]}"), fontsize=8.0)

    # The key is one caption line, not a legend box: five columns already have headers,
    # and a legend would either cover a panel or shrink the tiles.
    fig.tight_layout()
    fig.subplots_adjust(hspace=0.12, wspace=0.06)
    FS.save(fig, os.path.join(FIG, "fig09_p1_qualitative.pdf"))
    print("fig09 rebuilt:", counts)
    with open(os.path.join(C.RES, "fig09_tiles.json"), "w", encoding="utf-8") as f:
        json.dump([dict(patch=c[0], fn_px=c[1], fp_px=c[2], water_fraction=round(c[3], 4))
                   for c in counts], f, indent=1)


if __name__ == "__main__":
    main()
