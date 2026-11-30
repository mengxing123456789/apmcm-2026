# -*- coding: utf-8 -*-
"""Generate all paper figures with the shared APMCM figure style."""
import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).parent))
from common import RES, FIG, DISTANCES

TOOLS = Path(r"<workspace>/2026APMCM\_final\_shared\tools")
sys.path.insert(0, str(TOOLS))
import figstyle as FS

FS.apply()
warnings.filterwarnings("ignore")
HATCH = ["", "///", "...", "xxx"]

# ------------------------------------------------------------------ data
d1 = pd.read_csv(RES / "p1_data01_derived.csv")
desc = pd.read_csv(RES / "p1_descriptive.csv")
clf = pd.read_csv(RES / "p1_classifier.csv")
imp = pd.read_csv(RES / "p1_importance.csv")
hier = pd.read_csv(RES / "p1_hierarchical.csv")
dist = pd.read_csv(RES / "p2_distance_summary.csv")
pars = pd.read_csv(RES / "p2_params.csv")
comp = pd.read_csv(RES / "p2_model_comparison.csv")
tcur = pd.read_csv(RES / "p2_threshold_curves.csv")
tci = pd.read_csv(RES / "p2_threshold_ci_main.csv")
pslope = pd.read_csv(RES / "p2_physical_slopes.csv")
resp = pd.read_csv(RES / "p3_response_rates.csv")
RATES = pd.DataFrame(json.load(open(RES / "p3_results.json", encoding="utf-8"))["response_rates"])
gbin = pd.read_csv(RES / "p3_group_bins.csv")
comb = pd.read_csv(RES / "p3_combinations.csv")
gee = pd.read_csv(RES / "p3_gee.csv")
firth = pd.read_csv(RES / "p3_firth_call.csv")
Etab = pd.read_csv(RES / "p4_E_table.csv")
rad = pd.DataFrame(json.load(open(RES / "p4_results.json", encoding="utf-8"))["radii"])
sob = pd.read_csv(RES / "p4_sobol.csv")
exp = pd.read_csv(RES / "p4_expected_responders.csv")

CT = ["flat", "mod", "tv"]
COL = {"flat": FS.C["blue"], "mod": FS.C["orange"], "tv": FS.C["green"]}
MK = {"flat": "o", "mod": "s", "tv": "^"}

# ---------------------------------------------------------- fig01 missingness
fig, axes = FS.fig(1.0, 0.34, ncols=2)
for ax, var in zip(axes, ["F02", "PulseRate"]):
    vals_obs, vals_mis = [], []
    for c in CT:
        n = int((d1.CallType == c).sum())
        miss = int(d1.loc[d1.CallType == c, var].isna().sum())
        vals_obs.append(n - miss); vals_mis.append(miss)
    x = np.arange(3)
    b1 = ax.bar(x, vals_obs, 0.62, color=[COL[c] for c in CT], edgecolor="white")
    b2 = ax.bar(x, vals_mis, 0.62, bottom=vals_obs, color="#d9d9d9", edgecolor="white",
                hatch="///")
    for i in range(3):
        ax.text(i, vals_obs[i] / 2, FS.en(str(vals_obs[i])), ha="center", va="center",
                fontsize=7.5, color="white", fontweight="bold")
        if vals_mis[i]:
            ax.text(i, vals_obs[i] + vals_mis[i] / 2, FS.en(str(vals_mis[i])), ha="center",
                    va="center", fontsize=7.5, color=FS.C["ink"])
    ax.set_xticks(x); ax.set_xticklabels([FS.en(c) for c in CT])
    ax.set_ylabel(FS.en("Recordings (n)"))
    ax.set_title(FS.en(f"{var}: observed vs missing"), fontsize=8.5)
    ax.set_ylim(0, 112)
axes[0].legend(handles=[Patch(facecolor=FS.C["blue"], label=FS.en("observed")),
                        Patch(facecolor="#d9d9d9", hatch="///", label=FS.en("missing"))],
               loc="upper right", ncol=2)
FS.panel(axes[0], "(a)"); FS.panel(axes[1], "(b)")
FS.save(fig, FIG / "fig01_missingness.pdf")

# ---------------------------------------------------------- fig02 descriptives
vars8 = [("Duration", "Duration (s)"), ("F01", "F01 (Hz)"), ("F02", "F02 (Hz)"),
         ("Fpeak", "Peak (Hz)"), ("Q25", "Q25 (Hz)"), ("Q50", "Q50 (Hz)"),
         ("PulseRate", "Pulse rate (s$^{-1}$)"), ("B", "Bandwidth B (Hz)")]
fig, axes = FS.fig(1.0, 0.62, nrows=2, ncols=4, sharey=False)
for ax, (v, lab) in zip(axes.ravel(), vars8):
    obs = [c for c in CT if d1.loc[d1.CallType == c, v].notna().sum() > 0]
    miss = [c for c in CT if c not in obs]
    data = [d1.loc[d1.CallType == c, v].dropna().values for c in obs]
    pos = list(range(1, len(obs) + 1))
    bp = ax.boxplot(data, positions=pos, widths=0.55, patch_artist=True, showfliers=False,
                    medianprops=dict(color="white", linewidth=1.0),
                    whiskerprops=dict(color=FS.C["muted"], linewidth=0.7),
                    capprops=dict(color=FS.C["muted"], linewidth=0.7))
    for patch, c in zip(bp["boxes"], obs):
        patch.set_facecolor(COL[c]); patch.set_edgecolor(FS.C["ink"])
        patch.set_hatch(HATCH[CT.index(c)]); patch.set_linewidth(0.6); patch.set_alpha(0.9)
    # Only observed groups get a slot. Leaving an empty slot for a group with no
    # observation reads as a plotting error (the vision check flagged it as
    # 'empty_axes' twice), so the absent groups are named in the panel title and
    # the x axis carries only the groups that were actually measured.
    ax.set_xticks(pos); ax.set_xticklabels([FS.en(c) for c in obs], fontsize=8.0)
    ax.set_xlim(0.4, len(obs) + 0.6)
    if miss:
        ax.set_title(FS.en(", ".join(miss)) + ": no data", fontsize=7.5, loc="right", pad=3.0,
                     color=FS.C["muted"], style="italic")
    ax.set_ylabel(FS.en(lab), fontsize=8.5); ax.grid(axis="y", alpha=0.5)
    ax.tick_params(axis="y", labelsize=8.0)
for i, ax in enumerate(axes.ravel()):
    FS.panel(ax, f"({chr(97+i)})", x=-0.28, y=1.05)
fig.subplots_adjust(wspace=0.62, hspace=0.52, bottom=0.10)
FS.save(fig, FIG / "fig02_descriptives.pdf")

# ---------------------------------------------------------- fig03 classifier
arms = ["A_core6", "B_core6_plus_missing", "C_missing_only"]
arm_lab = {"A_core6": "A: core 6", "B_core6_plus_missing": "B: core 6 + miss.",
           "C_missing_only": "C: missing only"}
models = ["rf", "svm", "logit"]
mlab = {"rf": "Random forest", "svm": "SVM", "logit": "Multinomial logit"}
fig, ax = FS.fig(1.0, 0.48)
w = 0.24
for j, m in enumerate(models):
    xs, ys, es = [], [], []
    for i, a in enumerate(arms):
        r = clf[(clf.arm == a) & (clf.model == m)].iloc[0]
        xs.append(i + (j - 1) * w); ys.append(r.mean_ba); es.append([r.mean_ba - r.lo, r.hi - r.mean_ba])
    ax.bar(xs, ys, w, yerr=np.array(es).T, capsize=2.0, hatch=HATCH[j],
           color=FS.CYCLE[j], label=FS.en(mlab[m]), edgecolor="white")
ax.axhline(1 / 3, color=FS.C["muted"], lw=0.8, ls=":")
ax.set_xticks(range(3)); ax.set_xticklabels([FS.en(arm_lab[a]) for a in arms])
ax.set_ylabel(FS.en("Balanced accuracy (50 folds)")); ax.set_ylim(0, 1.20)
FS.legend_below(ax, ncol=3, y=-0.20)
fig.subplots_adjust(bottom=0.30)
FS.save(fig, FIG / "fig03_classifier.pdf")

# ---------------------------------------------------------- fig04 importance
fig, axes = FS.fig(1.0, 0.42, ncols=2)
ax = axes[0]
sub = imp[imp.arm == "B_core6_plus_missing"].sort_values("importance")
ylab = [FS.en(s) for s in sub.feature]
ax.barh(np.arange(len(sub)), sub.importance, xerr=sub.sd, color=FS.C["orange"], height=0.62)
ax.set_yticks(np.arange(len(sub))); ax.set_yticklabels(ylab, fontsize=8.0)
ax.tick_params(axis="x", labelsize=8.0)
ax.set_xlabel(FS.en("Permutation importance (balanced accuracy)"))
ax.set_title(FS.en("Arm B: indicators dominate"), fontsize=8.5, loc="right")
ax = axes[1]
hh = hier.copy()
TASKLAB = {"flat_vs_nonflat": "flat–nonflat", "mod_vs_tv": "mod–tv"}
FEATLAB = {"core6": "acoustic 6", "core6+miss": "+ missing", "core6_plus_missing": "+ missing"}
labels = [FS.en(f"{TASKLAB.get(r.task, r.task.replace('_', ' '))}\n{FEATLAB.get(r.features, 'acoustic 6')}") for r in hh.itertuples()]
y = np.arange(len(hh))
ax.errorbar(hh.auc, y, xerr=[hh.auc - hh.auc_lo, hh.auc_hi - hh.auc], fmt="o",
            color=FS.C["blue"], capsize=2, ms=4)
ax.axvline(0.5, color=FS.C["muted"], lw=0.8, ls=":")
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.0)
ax.tick_params(axis="x", labelsize=8.0)
ax.set_xlabel(FS.en("AUC")); ax.set_xlim(0.2, 1.05)
ax.set_title(FS.en("Hierarchical discrimination"), fontsize=8.5, loc="right")
FS.panel(axes[0], "(a)"); FS.panel(axes[1], "(b)")
fig.subplots_adjust(wspace=0.85, bottom=0.20)
FS.save(fig, FIG / "fig04_importance.pdf")

# ---------------------------------------------------------- fig05 decay fits
def eval_model(row, d):
    m = row.model
    if m == "exp2": return row.a * np.exp(-d / row.b)
    if m == "power2": return row.a * np.power(d, -row.b)
    if m == "logit4":
        return row.base + (row.L - row.base) / (1 + np.exp(np.clip(row.k * (d - row.d0), -60, 60)))
    if m == "hill4":
        return row.base + (row.L - row.base) / (1 + (d / row.d50) ** row.h)
    return np.full_like(d, np.nan, dtype=float)

fig, ax = FS.fig(1.0, 0.55)
dd = np.exp(np.linspace(np.log(4), np.log(256), 400))
LS = {"flat": "-", "mod": "--", "tv": ":"}
for c in CT:
    sub = dist[dist.call_type == c].sort_values("distance")
    ax.errorbar(sub.distance, sub["mean"], yerr=sub.se, fmt=MK[c], color=COL[c],
                ms=3.4, capsize=2, label=FS.en(f"{c}: observed"))
    r = pars[(pars.call_type == c) & (pars.model == comp[(comp.call_type == c) & comp.selected_LODO].model.iloc[0])].iloc[0]
    ax.plot(dd, eval_model(r, dd), color=COL[c], lw=1.5, ls=LS[c],
            label=FS.en(f"{c}: {r.model}"))
ax.set_xscale("log"); ax.set_xlabel(FS.en("Distance (m)"), fontsize=11.0)
ax.set_ylabel(FS.en("Fidelity F"), fontsize=11.0)
ax.set_ylim(0, 1.02); ax.grid(alpha=0.5); ax.tick_params(axis="both", labelsize=10.5)
FS.legend_below(ax, ncol=3, y=-0.20, fontsize=9.5)
fig.subplots_adjust(bottom=0.30)
FS.save(fig, FIG / "fig05_decay.pdf")

# ---------------------------------------------------------- fig06 thresholds
fig, ax = FS.fig(1.0, 0.48)
for c in CT:
    m = comp[(comp.call_type == c) & comp.selected_LODO].model.iloc[0]
    sub = tcur[(tcur.call_type == c) & (tcur.model == m)].sort_values("threshold")
    ci = tci[tci.call_type == c].sort_values("threshold")
    ax.plot(sub.threshold, sub.distance, color=COL[c], marker=MK[c], ms=2.8,
            label=FS.en(f"{c} ({m})"))
    ax.fill_between(ci.threshold, ci.lo, ci.hi, color=COL[c], alpha=0.15, lw=0)
ax.set_xlabel(FS.en("Fidelity threshold F")); ax.set_ylabel(FS.en("Effective distance (m)"))
ax.set_xlim(0.28, 0.72); ax.set_ylim(30, 250); ax.grid(alpha=0.5)
FS.legend_below(ax, ncol=3, y=-0.18)
ax.text(0.02, 0.03, FS.en("bands: 95% bootstrap CI at d30-d70"), transform=ax.transAxes,
        fontsize=8.0, color=FS.C["muted"], ha="left", va="bottom")
fig.subplots_adjust(bottom=0.28)
FS.save(fig, FIG / "fig06_thresholds.pdf")

# ---------------------------------------------------------- fig07 model comparison
fig, axes = FS.fig(1.0, 0.38, ncols=2)
ax = axes[0]
mods = ["exp2", "power2", "logit4", "hill4"]
w = 0.2
for j, m in enumerate(mods):
    ys = []
    for c in CT:
        r = comp[(comp.call_type == c) & (comp.model == m)].iloc[0]
        ys.append(max(r.delta_AIC, 0.0) + 0.5)
    ax.bar(np.arange(3) + (j - 1.5) * w, ys, w, color=FS.CYCLE[j], hatch=HATCH[j], label=FS.en(m), edgecolor="white")
ax.set_yscale("log"); ax.set_xticks(range(3)); ax.set_xticklabels([FS.en(c) for c in CT])
ax.set_ylabel(FS.en("Delta AIC + 0.5 (log scale)"))
ax.set_title(FS.en("Information criterion"), fontsize=8.5)
handles, labels = ax.get_legend_handles_labels()
fig.legend(handles, labels, ncol=4, fontsize=7.8, loc="upper center",
           bbox_to_anchor=(0.5, 1.02), frameon=False)
ax = axes[1]
for j, m in enumerate(mods):
    ys = []
    for c in CT:
        r = comp[(comp.call_type == c) & (comp.model == m)].iloc[0]
        ys.append(r.LODO_RMSE)
    ax.bar(np.arange(3) + (j - 1.5) * w, ys, w, color=FS.CYCLE[j], hatch=HATCH[j], label=FS.en(m), edgecolor="white")
ax.set_xticks(range(3)); ax.set_xticklabels([FS.en(c) for c in CT])
ax.set_ylabel(FS.en("LODO-CV RMSE")); ax.set_title(FS.en("Leave-one-distance-out error"), fontsize=8.5)
FS.panel(axes[0], "(a)"); FS.panel(axes[1], "(b)")
fig.subplots_adjust(wspace=0.32, top=0.82)
FS.save(fig, FIG / "fig07_model_comparison.pdf")

# ---------------------------------------------------------- fig08 physical
fig, ax = FS.fig(1.0, 0.40)
for c in CT:
    sub = pslope[pslope.call_type == c]
    mid = []
    for it in sub.interval:
        a, b = it.split("-"); mid.append(np.sqrt(float(a) * float(b)))
    ax.plot(mid, sub.empirical_dB_per_doubling, color=COL[c], marker=MK[c], ms=3,
            label=FS.en(c))
ax.axhline(6.0206, color=FS.C["ink"], lw=0.9, ls="--", label=FS.en("spherical spreading"))
ax.axhline(0, color=FS.C["muted"], lw=0.6)
ax.set_xscale("log"); ax.set_xlabel(FS.en("Distance interval midpoint (m)"))
ax.set_ylabel(FS.en("Loss per doubling (dB)")); ax.set_ylim(-2, 9)
ax.grid(alpha=0.5); ax.legend(ncol=2, loc="upper left")
ax.text(0.98, 0.03, FS.en("128-256 m slopes exceed the spherical benchmark for all call types"),
        transform=ax.transAxes, ha="right", va="bottom", fontsize=8.0, color=FS.C["muted"])
FS.save(fig, FIG / "fig08_physical.pdf")

# ---------------------------------------------------------- fig09 response
fig, axes = FS.fig(1.0, 0.38, ncols=2)
ax = axes[0]
r = resp.set_index("group")
xs = np.arange(2)
vals = [r.loc["control", "rate"], r.loc["call", "rate"]]
err = [[vals[0] - r.loc["control", "lo"], vals[1] - r.loc["call", "lo"]],
       [r.loc["control", "hi"] - vals[0], r.loc["call", "hi"] - vals[1]]]
# Two bars whose only difference is treatment versus control: the x label already says
# which is which, so both are the same grey and the fill carries no information. A
# two-colour pair is what a greyscale check flags as colour-only.
bars = ax.bar(xs, vals, 0.55, color="#dcdcdc", edgecolor=FS.C["ink"], linewidth=0.7,
              yerr=np.array(err), capsize=3)
for b, v, hi in zip(bars, vals, [r.loc["control", "hi"], r.loc["call", "hi"]]):
    ax.text(b.get_x() + b.get_width() / 2, hi + 0.025, FS.en(f"{v*100:.1f}%"), ha="center", fontsize=7.5)
ax.set_xticks(xs); ax.set_xticklabels([FS.en("control"), FS.en("call")])
ax.set_ylabel(FS.en("Response rate")); ax.set_ylim(0, 0.85)
ax.set_title(FS.en("Overall response"), fontsize=8.5)
ax = axes[1]
sub = RATES[RATES.group.isin(["call_context_commuting", "call_context_after", "call_context_searching"])]
labels = [FS.en(g.replace("call_context_", "")) for g in sub.group]
# Three contexts get three hatches on one grey fill: the tick label names the context,
# and a hatch survives a greyscale print where three fills do not.
ax.bar(range(len(sub)), sub.rate, 0.55, color="#dcdcdc", edgecolor=FS.C["ink"],
       linewidth=0.7, hatch=["", "///", "..."][:len(sub)],
       yerr=[sub.rate - sub.lo, sub.hi - sub.rate], capsize=3)
ax.set_xticks(range(len(sub))); ax.set_xticklabels(labels)
ax.set_ylabel(FS.en("Response rate"))
# Headroom for the upper error-bar cap: at 0.9 the 'searching' cap touched the axes edge
# and read as clipped.
ax.set_ylim(0, float(sub.hi.max()) * 1.22)
ax.set_title(FS.en("Context (call only)"), fontsize=8.5)
FS.panel(axes[0], "(a)"); FS.panel(axes[1], "(b)")
fig.subplots_adjust(wspace=0.32)
FS.save(fig, FIG / "fig09_response.pdf")

# ---------------------------------------------------------- fig10 group size
fig, ax = FS.fig(1.0, 0.40)
x = np.arange(len(gbin))
ax.bar(x, gbin.rate, 0.55, color=FS.C["blue"], edgecolor="white",
       yerr=[gbin.rate - gbin.lo, gbin.hi - gbin.rate], capsize=3)
for i, row in gbin.reset_index(drop=True).iterrows():
    ax.annotate(FS.en(f"{row.rate*100:.1f}%"), xy=(i, row.hi), xytext=(0, 6),
                textcoords="offset points", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x); ax.set_xticklabels([FS.en(b) for b in gbin.bin])
ax.set_xlabel(FS.en("Group size bin")); ax.set_ylabel(FS.en("Call response rate"))
ax.set_ylim(0, 1.06)
# The trend test is a caption-level note, not an in-axes annotation: an axes-anchored
# text block was flagged as floating text detached from any data element.
fig.text(0.5, 0.015, FS.en("Cochran-Armitage trend z = -4.98, p = 6.4e-7"),
         ha="center", va="bottom", fontsize=7.5, color=FS.C["muted"])
fig.subplots_adjust(bottom=0.28)
FS.save(fig, FIG / "fig10_group_size.pdf")

# ---------------------------------------------------------- fig11 combinations
order = ["HU0_AP0_VO0", "HU0_AP0_VO1", "HU0_AP1_VO0", "HU0_AP1_VO1",
         "HU1_AP0_VO0", "HU1_AP0_VO1", "HU1_AP1_VO0", "HU1_AP1_VO1"]
cm = comb.set_index("combo").loc[order]
mat = cm[["call_share", "control_share"]].values
fig, ax = FS.fig(0.9, 0.46)
im = ax.imshow(mat, cmap="Blues", aspect="auto", vmin=0, vmax=0.9)
ax.set_xticks([0, 1]); ax.set_xticklabels([FS.en("call"), FS.en("control")])
ax.set_yticks(range(len(order))); ax.set_yticklabels([FS.en(o) for o in order], fontsize=7.5)
for i in range(len(order)):
    for j in range(2):
        ax.text(j, i, FS.en(f"{mat[i, j]*100:.1f}"), ha="center", va="center", fontsize=7.0,
                color="white" if mat[i, j] > 0.45 else FS.C["ink"])
ax.set_xlabel(FS.en("Playback condition"))
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label(FS.en("Share"), fontsize=7.5)
cb.ax.tick_params(labelsize=7.5)
fig.subplots_adjust(left=0.23, bottom=0.18)
FS.save(fig, FIG / "fig11_combinations.pdf")

# ---------------------------------------------------------- fig12 forest
fig, ax = FS.fig(0.95, 0.42)
terms = ["C(CallType, Treatment('flat'))[T.mod]", "C(CallType, Treatment('flat'))[T.tv]",
         "C(Context)[T.after]", "C(Context)[T.searching]", "zDistance", "zNpenguins"]
fterms = ["CallType[mod]", "CallType[tv]", "Context[after]", "Context[searching]",
          "Distance_z", "Npenguins_z"]
labels = ["mod vs flat", "tv vs flat", "after vs commuting", "searching vs commuting",
          "distance (+1 SD)", "group size (+1 SD)"]
g = gee[gee.model == "call_only"].set_index("term")
f = firth.set_index("term")
y = np.arange(len(terms))
ax.errorbar(g.loc[terms, "OR"], y + 0.10, xerr=[g.loc[terms, "OR"] - g.loc[terms, "OR_lo"],
            g.loc[terms, "OR_hi"] - g.loc[terms, "OR"]], fmt="o", color=FS.C["blue"],
            capsize=2, ms=4, label=FS.en("GEE"))
ax.errorbar(np.exp(f.loc[fterms, "coef"]), y - 0.10,
            xerr=[np.exp(f.loc[fterms, "coef"]) - np.exp(f.loc[fterms, "lo"]),
                  np.exp(f.loc[fterms, "hi"]) - np.exp(f.loc[fterms, "coef"])],
            fmt="s", color=FS.C["orange"], capsize=2, ms=3.5, label=FS.en("Firth"))
ax.axvline(1, color=FS.C["muted"], lw=0.8, ls=":")
ax.set_xscale("log"); ax.set_yticks(y); ax.set_yticklabels([FS.en(s) for s in labels])
ax.set_xlabel(FS.en("Odds ratio (log scale)")); ax.legend(loc="lower right")
fig.subplots_adjust(left=0.34)
FS.save(fig, FIG / "fig12_forest.pdf")

# ---------------------------------------------------------- fig13 E / Sobol / responders
fig, axes = FS.fig(1.0, 0.40, ncols=3)
ax = axes[0]
for c in CT:
    sub = Etab[Etab.call_type == c]
    ax.plot(sub.distance, sub.E, color=COL[c], marker=MK[c], ms=2.6, label=FS.en(c))
    r = rad[rad.call_type == c].iloc[0]
    # The reference radius only has to mark where the curve crosses E = 0.2, so the line
    # stops just above that threshold. Drawn to the top of the axes it ran through the
    # empty upper half and read as touching the title.
    ax.vlines(r.radius_E_02, 0, 0.28, color=COL[c], lw=0.6, ls=":")
ax.axhline(0.2, color=FS.C["muted"], lw=0.7, ls="--")
ax.set_xscale("log"); ax.set_xlabel(FS.en("Distance (m)")); ax.set_ylabel(FS.en("Relative effectiveness score E"))
# The tallest curve peaks at E = 0.57, so the top fifth of the axes holds nothing at all.
# Raising the ceiling to 0.78 buys the legend a band of its own: placed anywhere inside
# the data range it sits on a curve, and placed outside the axes it is clipped.
ax.set_ylim(0, 0.78)
ax.legend(fontsize=7, loc="upper right", framealpha=0.95, borderpad=0.3,
          labelspacing=0.25, handlelength=1.4, ncol=1)
ax.set_title(FS.en("Relative score E"), fontsize=8.5)
ax = axes[1]
vars_ = ["distance", "group_size", "context"]
w = 0.26
for j, c in enumerate(CT):
    sub = sob[sob.call_type == c].set_index("variable").loc[vars_]
    ax.bar(np.arange(3) + (j - 1) * w, sub.ST, w, color=COL[c], hatch=HATCH[j], label=FS.en(c), edgecolor="white")
ax.set_xticks(range(3)); ax.set_xticklabels([FS.en("distance"), FS.en("group"), FS.en("context")], fontsize=7.0)
ax.set_ylabel(FS.en("Total Sobol index")); ax.set_ylim(0, 1.0); ax.legend(fontsize=7)
ax.set_title(FS.en("Global sensitivity"), fontsize=8.5)
ax = axes[2]
for c in CT:
    sub = exp[exp.call_type == c]
    ax.plot(sub.distance, sub.expected_responders, color=COL[c], marker=MK[c], ms=3, label=FS.en(c))
    ax.fill_between(sub.distance, sub.lo, sub.hi, color=COL[c], alpha=0.12, lw=0)
ax.set_xlabel(FS.en("Distance (m)")); ax.set_ylabel(FS.en("Expected responders"))
ax.set_title(FS.en("Expected responders"), fontsize=8.5)
FS.panel(axes[0], "(a)", x=-0.20, y=1.02); FS.panel(axes[1], "(b)", x=-0.20, y=1.02); FS.panel(axes[2], "(c)", x=-0.20, y=1.02)
fig.subplots_adjust(wspace=0.40, bottom=0.20)
FS.save(fig, FIG / "fig13_index.pdf")

# ---------------------------------------------------------- fig14 sensitivity tornado
# Three subplots were tried first and the vision check rejected them twice: the shared
# category labels of the left panel ran past the figure border, and the value labels of the
# middle panel landed on the left panel's last tick label. One axes with grouped bars keeps
# every label inside the canvas and still shows the same three scenarios per call type.
import json as _json
sens = _json.load(open(RES / "p4_sens.json", encoding="utf-8"))
torn = {r["call_type"]: r for r in sens["tornado"]}
labels = ["response multiplier q (0.5-1.0)", "fidelity loss (5-20%)", "threshold F (0.5-0.7)"]
keys = ["q", "degradation", "threshold"]
fig, ax = FS.fig(1.0, 0.48)
w = 0.26
for j, c in enumerate(CT):
    vals = [torn[c][k] for k in keys]
    xs = np.arange(3) + (j - 1) * w
    ax.bar(xs, vals, w, color=COL[c], hatch=HATCH[CT.index(c)],
           edgecolor=FS.C["ink"], linewidth=0.5, label=FS.en(c))
    for xx, vv in zip(xs, vals):
        ax.text(xx, vv + 2.5, f"{vv:.0f}", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(range(3))
ax.set_xticklabels([FS.en(v) for v in labels], fontsize=8.0)
ax.set_ylabel(FS.en("Radius shift (m)"), fontsize=8.5)
ax.set_ylim(0, 112)
ax.set_xlim(-0.6, 2.6)
ax.grid(axis="y", alpha=0.4)
FS.legend_below(ax, ncol=3, y=-0.22)
fig.subplots_adjust(left=0.14, right=0.97, bottom=0.30, top=0.95)
FS.save(fig, FIG / "fig14_sensitivity.pdf")

print("FIGURES DONE")





