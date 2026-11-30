# -*- coding: utf-8 -*-
"""Regenerate post-review tables from results files."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
PAP = ROOT / "paper"

kw = pd.read_csv(RES / "p1_kruskal.csv")
mw = pd.read_csv(RES / "p1_mannwhitney.csv")
perm = pd.read_csv(RES / "p1_perm.csv")
dunn = pd.read_csv(RES / "p1_dunn.csv")
d1 = pd.read_csv(RES / "p1_data01_derived.csv")
beh = pd.read_csv(RES / "p3_behave_gee.csv")
sens = json.load(open(RES / "p4_sens.json", encoding="utf-8"))
vocal = json.load(open(RES / "p3_vocal.json", encoding="utf-8"))

def f(x, n=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    if isinstance(x, str):
        return x
    return f"{x:.{n}f}"

def pv(x):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    if x < 1e-4:
        mant, exp = f"{x:.2e}".split("e")
        return f"${mant}\\times10^{{{int(exp)}}}$"
    return f"{x:.3f}"

# ---------------------------------------------------------------- tab03
pair_spec = {
    "F01": [("flat", "tv"), ("mod", "tv")],
    "Fpeak": [("flat", "mod"), ("flat", "tv")],
    "Q50": [("flat", "tv")],
}
rows = []
for _, r in kw.iterrows():
    v = r.variable
    if v in ("F02", "PulseRate"):
        continue
    pr = perm[perm.variable == v]
    pp = pv(float(pr.p_perm.iloc[0])) if len(pr) else "--"
    if v in pair_spec:
        for g1, g2 in pair_spec[v]:
            m = mw[(mw.variable == v) & (mw.group1 == g1) & (mw.group2 == g2)].iloc[0]
            dd = dunn[(dunn.variable == v) & (dunn.group1 == g1) & (dunn.group2 == g2)]
            ph = pv(float(dd.p_holm.iloc[0])) if len(dd) else "--"
            rows.append(f"{v} & {f(r.H,2)} & {pv(r.p)} & {pp} & {g1}--{g2} & {pv(m.p)} & {ph} \\\\")
    else:
        rows.append(f"{v} & {f(r.H,2)} & {pv(r.p)} & {pp} & -- & -- & -- \\\\")
tab03 = r"""\begin{table}[htbp]
\centering
\caption{Kruskal--Wallis tests and a second-family permutation ANOVA (10,000 label permutations), with pairwise Mann--Whitney raw and Holm-corrected $p$ values. Holm values are from the Dunn step-down procedure over the same contrast family.}
\label{tab:kruskal}
\small
\begin{tabular}{lcccccc}
\toprule
Variable & $H$ & $p_{\mathrm{KW}}$ & $p_{\mathrm{perm}}$ & Contrast & $p_{\mathrm{raw}}$ & $p_{\mathrm{Holm}}$ \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
(PAP / "tab03.tex").write_text(tab03, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- tab02b
def cell(v, c):
    s = d1.loc[d1.CallType == c, v].dropna()
    if len(s) == 0:
        return "-- (0)"
    return f"{len(s)}; {s.median():.3f} [{s.quantile(.25):.3f}, {s.quantile(.75):.3f}]"

tab02b = rf"""\begin{{table}}[htbp]
\centering
\caption{{Descriptive statistics for the two partially observed measures. Entries are $n$; median [IQR]. F02 has no flat or mod observations, so only the tv group is described. Pulse rate has no flat observations; mod and tv are compared by Mann--Whitney.}}
\label{{tab:partial}}
\small
\begin{{tabular}}{{lccccl}}
\toprule
Measure & Flat & Mod & Tv & Test & $p$ \\
\midrule
F02 (Hz) & -- (0) & -- (0) & {cell("F02","tv")} & descriptive only & -- \\
Pulse rate (s$^{{-1}}$) & -- (0) & {cell("PulseRate","mod")} & {cell("PulseRate","tv")} & mod vs tv, $H=1.194$ & 0.275 \\
\bottomrule
\end{{tabular}}
\end{{table}}
"""
(PAP / "tab02b.tex").write_text(tab02b, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- tab_decision
tabdec = r"""\begin{table}[htbp]
\centering
\caption{Decision table. No single call type is best for every objective, because the strict-threshold fidelity ranking and the integrated-radius ranking differ.}
\label{tab:decision}
\small
\begin{tabular}{p{0.34\linewidth}p{0.16\linewidth}p{0.40\linewidth}}
\toprule
Objective & Recommended call type & Evidence \\
\midrule
Maximise integrated radius at $E=0.2$ & mod & 186.6~m, versus 145.0~m for tv and 121.5~m for flat \\
Maximise strict-threshold fidelity at $F=0.7$ & tv & 124.5~m, versus 82.2~m for mod and 42.8~m for flat \\
Maximise expected recruits from one 50~m playback & tv & 4.45 individuals, versus 3.95 for mod and 3.13 for flat \\
\bottomrule
\end{tabular}
\end{table}
"""
(PAP / "tab_decision.tex").write_text(tabdec, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- tab_sens
qrows = {(r["q"], r["call_type"]): r for r in sens["q"]}
drows = {(r["degradation"], r["call_type"]): r for r in sens["degradation"]}
trows = {(r["F_threshold"], r["call_type"]): r for r in sens["threshold"]}
lines = []
for q in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    lines.append(f"$q={q:.1f}$ & " + " & ".join(f"{qrows[(q,c)]['radius_E02']:.1f}" for c in ["flat", "mod", "tv"]) + " \\\\")
lines.append("\\midrule")
for d in [0.05, 0.10, 0.15, 0.20]:
    lines.append(f"loss {int(d*100)}\\% & " + " & ".join(f"{drows[(d,c)]['radius_E02']:.1f}" for c in ["flat", "mod", "tv"]) + " \\\\")
lines.append("\\midrule")
for t in [0.5, 0.6, 0.7]:
    lines.append(f"$F={t:.1f}$ & " + " & ".join(f"{trows[(t,c)]['distance']:.1f}" for c in ["flat", "mod", "tv"]) + " \\\\")
tabsens = r"""\begin{table}[htbp]
\centering
\caption{Sensitivity of reported ranges (m). Top block: multiplier $q$ on the response probability (E=0.2 radius). Middle block: uniform loss of fidelity at every distance (E=0.2 radius). Bottom block: distance at which fidelity crosses the stated threshold.}
\label{tab:sens}
\small
\begin{tabular}{lccc}
\toprule
Scenario & Flat & Mod & Tv \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
(PAP / "tab_sens.tex").write_text(tabsens, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- tab_vocal
comp = {r["type"]: r for r in vocal["composition"]}
mix = vocal["mixed_trials"]
tok = vocal["tokens_call_vs_control"]
given = vocal["tokens_given_vocal"]
gs = vocal["group_size_spearman"]
vm = vocal["vocal_matching"]
rep = vocal["within_trial_repetition"]
tabvoc = rf"""\begin{{table}}[htbp]
\centering
\caption{{Vocal-sequence composition in Data02 (VR1--VR19). Tokens are individual calls emitted during a trial; a mixed trial contains at least two call types.}}
\label{{tab:vocal}}
\small
\begin{{tabular}}{{lcccl}}
\toprule
Quantity & Call & Control & Test & $p$ \\
\midrule
Trials with any vocalisation & {comp['call']['share_vocal']*100:.1f}\% & {comp['control']['share_vocal']*100:.1f}\% & Mann--Whitney $U={tok['U']:.1f}$ & {pv(tok['p'])} \\
Mean tokens per trial & {tok['call_mean']:.2f} & {tok['control_mean']:.2f} & -- & -- \\
Mixed-type trials & {mix['table']['true']['call']}/139 & {mix['table']['true']['control']}/139 & $\chi^2={mix['chi2']:.2f}$ & {pv(mix['p'])} \\
Tokens given any vocalisation & {given['call_mean']:.2f} (n={given['call_n']}) & {given['control_mean']:.2f} (n={given['control_n']}) & $U={given['U']:.1f}$ & {given['p']:.3f} \\
Spearman $\rho$ (tokens vs group size) & {gs['rho']:.3f} & -- & $n={gs['n']}$ & {pv(gs['p'])} \\
Type match: observed / expected & {vm['observed_matches']} / {vm['expected_matches']:.2f} & -- & lift {vm['lift']:.2f} & {vm['binom_p']:.3f} \\
Repeated-type share within trial & {rep['mean_max_share']*100:.1f}\% & -- & all-same {rep['share_all_same']*100:.1f}\% & -- \\
\bottomrule
\end{{tabular}}
\end{{table}}
"""
(PAP / "tab_vocal.tex").write_text(tabvoc, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- tab09 append behaviour block
t9 = (PAP / "tab09.tex").read_text(encoding="utf-8")
beh_lines = []
for _, r in beh.iterrows():
    beh_lines.append(f"{r.behavior} & {r.OR:.2f} [{r.lo:.2f}, {r.hi:.2f}] & -- & $p={r.p:.4f}$ \\\\")
block = "\n\\midrule\n\\multicolumn{4}{l}{\\emph{Behaviour-specific group-size OR (GEE)}} \\\\\n" + "\n".join(beh_lines) + "\n"
if "Behaviour-specific" not in t9:
    t9 = t9.replace("\\bottomrule", block + "\\bottomrule")
    (PAP / "tab09.tex").write_text(t9, encoding="utf-8", newline="\n")

print("TABLES DONE")
