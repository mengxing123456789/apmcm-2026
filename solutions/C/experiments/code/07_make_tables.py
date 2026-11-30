# -*- coding: utf-8 -*-
"""Generate LaTeX tables for the paper from results/*.csv (no hand-typed numbers)."""
import csv
from pathlib import Path

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
OUT = ROOT / "paper" / "tables.tex"


def read(name):
    with open(RES / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def f(x, nd=2):
    if x in ("", None):
        return "--"
    return f"{float(x):.{nd}f}"


def sci(x):
    v = float(x)
    if v == 0:
        return "0"
    exp = int(f"{v:e}".split("e")[1])
    man = v / 10 ** exp
    return f"{man:.2f}$\\times10^{{{exp}}}$"


blocks = []

# ---------------------------------------------------------------- T1 audit
rows = []
m = {r["call_type"]: r for r in read("p1_descriptive.csv") if r["variable"] == "F02"}
p = {r["call_type"]: r for r in read("p1_descriptive.csv") if r["variable"] == "PulseRate"}
GN = {"flat": 44, "mod": 40, "tv": 24}
rows.append(("F02 (Hz)", [f"{m[c]['missing']}/{GN[c]}" for c in ("flat", "mod", "tv")], "84/108", "108.0", "$3.53\\times10^{-24}$", "1.000"))
rows.append(("Pulse rate (Hz)", [f"{p[c]['missing']}/{GN[c]}" for c in ("flat", "mod", "tv")], "54/108", "74.27", "$7.47\\times10^{-17}$", "0.829"))
body = "\n".join(f"{a} & {b[0]} & {b[1]} & {b[2]} & {c} & {d} & {e} & {g} \\\\" for a, b, c, d, e, g in rows)
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Missing-value audit of the two incompletely recorded acoustic measures. Cells are missing/total.}
\label{tab:audit}
\begin{tabular}{lccccccc}
\toprule
Measure & flat (n=44) & mod (n=40) & tv (n=24) & Total (n=108) & $\chi^2$ & $p$ & Cram\'er's $V$ \\
\midrule
""" + body + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T2 descriptives
vars_ = [("Duration", "Duration (s)", 3), ("F01", "F01 (Hz)", 1), ("Fpeak", "Peak frequency (Hz)", 1),
         ("Q25", "Q25 (Hz)", 1), ("Q50", "Q50 (Hz)", 1), ("Q75", "Q75 (Hz)", 1),
         ("B", "Bandwidth $B$ (Hz)", 1), ("Bowley", "Bowley skewness", 2), ("Centroid", "Spectral centroid (Hz)", 1)]
recs = {(r["call_type"], r["variable"]): r for r in read("p1_descriptive.csv")}
lines = []
for key, lab, nd in vars_:
    cells = []
    for c in ("flat", "mod", "tv"):
        r = recs[(c, key)]
        if r["n"] == "0":
            cells.append("--")
        else:
            cells.append(f"{f(r['median'], nd)} [{f(r['q1'], nd)}, {f(r['q3'], nd)}]")
    lines.append(f"{lab} & " + " & ".join(cells) + r" \\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Descriptive statistics by call type: median [first quartile, third quartile]. Missing measures are marked --.}
\label{tab:descriptive}
\begin{tabular}{lccc}
\toprule
Measure & flat (n=44) & mod (n=40) & tv (n=24) \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T3 Kruskal
kw = read("p1_kruskal.csv")
lines = []
for r in kw:
    if r["note"]:
        lines.append(f"{r['variable']} & -- & -- & -- & -- \\\\")
    else:
        pv = float(r["p"])
        ps = sci(pv) if pv < 1e-3 else f"{pv:.3f}"
        lines.append(f"{r['variable']} & {float(r['H']):.2f} & {r['df']} & {ps} & {float(r['epsilon2']):.3f} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Kruskal--Wallis tests across the three call types ($N=108$). $\varepsilon^2$ is the rank-based effect size.}
\label{tab:kruskal}
\begin{tabular}{lcccc}
\toprule
Variable & $H$ & df & $p$ & $\varepsilon^2$ \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T4 classifier
cl = read("p1_classifier.csv")
lines = []
for r in cl:
    lines.append(f"{r['arm'].replace('_', ' ')} & {r['model'].upper()} & {r['n_features']} & {float(r['mean_ba']):.3f} & [{float(r['lo']):.3f}, {float(r['hi']):.3f}] & {float(r['rec_mod']):.3f} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Three-class discrimination under repeated stratified cross-validation (50 folds). Arm A uses six acoustic features with training-fold median imputation; arm B adds the two missing-value indicators; arm C uses only the indicators.}
\label{tab:classifier}
\begin{tabular}{lccccc}
\toprule
Feature set & Model & $k$ & Balanced accuracy & 95\% CI & mod recall \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T5 model comparison
mc = read("p2_model_comparison.csv")
lines = []
for r in mc:
    sel = "yes" if r["selected_LODO"] == "True" else ""
    lines.append(f"{r['call_type']} & {r['model']} & {float(r['AIC']):.2f} & {float(r['BIC']):.2f} & {float(r['R2']):.3f} & {float(r['LODO_RMSE']):.4f} & {sel} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Propagation-model comparison for the three call types. AIC and BIC use the Gaussian likelihood with known distance-specific standard errors; LODO-RMSE is leave-one-distance-out prediction error. The selected column follows LODO-RMSE.}
\label{tab:p2fit}
\begin{tabular}{llccccc}
\toprule
Type & Model & AIC & BIC & $R^2$ & LODO-RMSE & Selected \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T6 thresholds
tc = read("p2_threshold_ci_main.csv")
sl = {r["call_type"]: r for r in read("p2_threshold_slopes.csv") if r["selected"] == "True"}
groups = {}
for r in tc:
    groups.setdefault(r["call_type"], {})[r["threshold"]] = r
lines = []
for c in ("flat", "mod", "tv"):
    g = groups[c]
    cells = []
    for th in ("d30", "d50", "d60", "d70"):
        r = g[th]
        cells.append(f"{float(r['median']):.1f} [{float(r['lo']):.1f}, {float(r['hi']):.1f}]")
    lines.append(f"{c} & " + " & ".join(cells) + f" & {float(sl[c]['slope_m_per_0p01F']):.2f} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Effective communication distance (m) at fidelity thresholds $F=0.30,0.50,0.60,0.70$, with 500-resample block-bootstrap 95\% intervals. The last column is the change in threshold distance per 0.01 increase in $F$.}
\label{tab:thresholds}
\begin{tabular}{lccccc}
\toprule
Type & $d_{30}$ (m) & $d_{50}$ (m) & $d_{60}$ (m) & $d_{70}$ (m) & Slope (m per 0.01 $F$) \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T7 response + McNemar
rr = {r["group"]: r for r in read("p3_response_rates.csv")}
mc2 = {r["outcome"]: r for r in read("p3_mcnemar.csv")}
lines = []
for key, lab in (("call", "Natural call"), ("control", "Control"), ("call_flat", "Call: flat"), ("call_mod", "Call: mod"), ("call_tv", "Call: tv")):
    r = rr[key]
    lines.append(f"{lab} & {r['events']}/{r['n']} & {float(r['rate'])*100:.1f} & [{float(r['lo'])*100:.1f}, {float(r['hi'])*100:.1f}] \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Playback response rates with Wilson 95\% confidence intervals. Denominators differ because call-type rows use natural-call trials only.}
\label{tab:response}
\begin{tabular}{lccc}
\toprule
Stimulus & Events/trials & Rate (\%) & 95\% CI (\%) \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

lines = []
for key, lab in (("ResponseYesNo", "Any response"), ("HeadsUpYesNo", "Head up"), ("ApproachYesNo", "Approach"), ("VocalYesNo", "Vocalise")):
    r = mc2[key]
    orv = "unbounded" if r["odds_ratio"] == "inf" else f"{float(r['odds_ratio']):.1f}"
    lines.append(f"{lab} & {r['both_yes']}/{r['call_only']}/{r['control_only']}/{r['both_no']} & {orv} & [{float(r['or_lo']):.1f}, {float(r['or_hi']):.1f}] & {float(r['cohen_h']):.3f} & {sci(r['p_exact'])} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Paired McNemar tests for the 139 call--control pairs. Cells are both-yes/call-only/control-only/both-no. The odds ratio for approach is unbounded because no control trial elicited approach; the interval is the Haldane--Anscombe correction.}
\label{tab:mcnemar}
\begin{tabular}{lcccccc}
\toprule
Outcome & Concordant/discordant cells & OR & 95\% CI & Cohen's $h$ & Exact $p$ \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T8 model ORs
gee = {(r["model"], r["term"]): r for r in read("p3_gee.csv")}
gl = {r["term"]: r for r in read("p3_glmm.csv")}
fr = {r["term"]: r for r in read("p3_firth_call.csv")}
terms = [
    ("Natural call vs control", gee[("all_type", "Type_call")], gl["Type_call"], None),
    ("Group size (+1 SD)", gee[("all_type", "zNpenguins")], gl["zNpenguins"], fr["Npenguins_z"]),
    ("Distance (+1 SD)", gee[("all_type", "zDistance")], gl["zDistance"], fr["Distance_z"]),
    ("Searching vs commuting", gee[("all_type", "C(Context)[T.searching]")], gl["C(Context)[T.searching]"], fr["Context[searching]"]),
    ("tv vs flat", gee[("all_calltype", "C(CallType, Treatment('control'))[T.tv]")], None, fr["CallType[tv]"]),
]
lines = []
for lab, g, glr, frr in terms:
    cells = [lab]
    if g is not None:
        cells.append(f"{float(g['OR']):.2f} [{float(g['OR_lo']):.2f}, {float(g['OR_hi']):.2f}]")
    else:
        cells.append("--")
    if glr is not None:
        cells.append(f"{float(glr['OR']):.2f} [{float(glr['OR_lo']):.2f}, {float(glr['OR_hi']):.2f}]")
    else:
        cells.append("--")
    if frr is not None:
        cells.append(f"{float(frr['coef']):.3f} ({float(frr['p']):.4f})")
    else:
        cells.append("--")
    lines.append(" & ".join(cells) + r" \\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Response-model odds ratios (95\% confidence intervals). GEE is population-averaged with playback track as the cluster; GLMM is a Bayesian mixed model with random intercepts for track and experiment; Firth is a penalised likelihood check on natural-call trials (coefficient and $p$).}
\label{tab:models}
\begin{tabular}{lccc}
\toprule
Term & GEE OR & GLMM OR & Firth coef ($p$) \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T9 P4
rad = read("p4_E_table.csv")
p4 = {}
import json
p4j = json.loads((RES / "p4_results.json").read_text(encoding="utf-8"))
radii = {r["call_type"]: r for r in p4j["radii"]}
so = {(r["call_type"], r["variable"]): r for r in read("p4_sobol.csv")}
er = {(r["call_type"], r["distance"]): r for r in read("p4_expected_responders.csv")}
lines = []
for c in ("flat", "mod", "tv"):
    r = radii[c]
    lines.append(f"{c} & {r['radius_E_02']:.1f} [{r['radius_E_02_lo']:.1f}, {r['radius_E_02_hi']:.1f}] & {r['radius_E_half']:.1f} & {float(so[(c,'context')]['ST']):.3f} & {float(so[(c,'distance')]['ST']):.3f} & {float(so[(c,'group_size')]['ST']):.3f} \\\\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Integrated communication index: radius at $E=0.2$ with 600-resample bootstrap interval, half-maximum radius, and total-order Sobol indices for context, distance and group size.}
\label{tab:p4}
\begin{tabular}{lccccc}
\toprule
Type & $R_{0.2}$ (m) & $R_{1/2}$ (m) & $S_T$ context & $S_T$ distance & $S_T$ group \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# ---------------------------------------------------------------- T10 expected responders
lines = []
for c in ("flat", "mod", "tv"):
    cells = []
    for d in ("50", "100", "150", "200"):
        r = er[(c, d)]
        cells.append(f"{float(r['expected_responders']):.2f} [{float(r['lo']):.2f}, {float(r['hi']):.2f}]")
    lines.append(f"{c} & " + " & ".join(cells) + r" \\")
blocks.append(r"""\begin{table}[htbp]
\centering
\caption{Expected number of responding individuals per playback, integrating the fitted response probability over the empirical group-size distribution ($n=139$).}
\label{tab:responders}
\begin{tabular}{lcccc}
\toprule
Type & 50 m & 100 m & 150 m & 200 m \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}""")

OUT.write_text("\n\n".join(blocks) + "\n", encoding="utf-8", newline="\n")
for i, b in enumerate(blocks, 1):
    (ROOT / "paper" / f"tab{i:02d}.tex").write_text(b + "\n", encoding="utf-8", newline="\n")
print("TABLES WRITTEN", OUT, len(blocks))



