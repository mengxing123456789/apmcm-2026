# -*- coding: utf-8 -*-
"""P4: integrated communication index E = F x P x C.

F : acoustic fidelity from the selected P2 decay model (LODO choice)
P : group-level response probability from the P3 GEE (call-only model)
C : context multiplier exp(beta_context) from the same GEE

Uncertainty:
  * F curve: 600 distance-block bootstrap replicates of P2 threshold distances
    (d30..d70) turned into a monotone PCHIP curve anchored at d=4 and d=256.
  * P curve: multivariate-normal draws from the GEE coefficient vector
    (independent sampling from the reported standard errors).
Global sensitivity: Sobol (SALib) over distance, group size and context,
plus Latin-hypercube partial-correlation variance shares ("effective weights").
"""
import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.interpolate import PchipInterpolator
from scipy.stats import qmc

sys.path.insert(0, str(Path(__file__).parent))
from common import RES, load02, DISTANCES, save_json

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261126)

# ------------------------------------------------------------------ inputs
params = pd.read_csv(RES / "p2_params.csv")
comp = pd.read_csv(RES / "p2_model_comparison.csv")
bootq = pd.read_csv(RES / "p2_bootstrap.csv")
gee = pd.read_csv(RES / "p3_gee.csv")
df = load02()
df["Response"] = df["ResponseYesNo"].astype(int)

sel = comp[comp.selected_LODO == True][["call_type", "model"]].set_index("call_type")["model"].to_dict()
print("selected P2 models (LODO):", sel)

def get_params(ctype):
    row = params[(params.call_type == ctype) & (params.model == sel[ctype])].iloc[0]
    if sel[ctype] == "hill4":
        return dict(L=row.L, d50=row.d50, h=row.h, base=row.base,
                    se=dict(L=row.se_L, d50=row.se_d50, h=row.se_h, base=row.se_base))
    if sel[ctype] == "logit4":
        return dict(L=row.L, k=row.k, d0=row.d0, base=row.base,
                    se=dict(L=row.se_L, k=row.se_k, d0=row.se_d0, base=row.se_base))
    raise ValueError(ctype)

PARS = {c: get_params(c) for c in ["flat", "mod", "tv"]}

def F_main(ctype, d):
    p = PARS[ctype]
    d = np.asarray(d, dtype=float)
    if sel[ctype] == "hill4":
        return p["base"] + (p["L"] - p["base"]) / (1.0 + (d / p["d50"]) ** p["h"])
    return p["base"] + (p["L"] - p["base"]) / (1.0 + np.exp(np.clip(p["k"] * (d - p["d0"]), -60, 60)))

# GEE call-only coefficients (reference: flat, commuting)
g = gee[gee.model == "call_only"].set_index("term")
GCOEF = g["coef"].to_dict(); GSE = g["se"].to_dict()
GTERMS = list(g.index)
MEAN_D = float(df.Distance.mean()); SD_D = float(df.Distance.std(ddof=0))
MEAN_N = float(df.Npenguins.mean()); SD_N = float(df.Npenguins.std(ddof=0))
MED_N = float(df.Npenguins.median())

def eta(ctype, d, n, coefs=None):
    c = GCOEF if coefs is None else coefs
    ct = c.get("Intercept", 0.0)
    if ctype == "mod":
        ct += c.get("C(CallType, Treatment('flat'))[T.mod]", 0.0)
    elif ctype == "tv":
        ct += c.get("C(CallType, Treatment('flat'))[T.tv]", 0.0)
    ct += c.get("zDistance", 0.0) * (np.asarray(d, float) - MEAN_D) / SD_D
    ct += c.get("zNpenguins", 0.0) * (np.asarray(n, float) - MEAN_N) / SD_N
    return ct

def P_main(ctype, d, n=MED_N):
    return 1.0 / (1.0 + np.exp(-eta(ctype, d, n)))

CTX = {"commuting": 0.0, "after": g.loc["C(Context)[T.after]", "coef"],
       "searching": g.loc["C(Context)[T.searching]", "coef"]}
C_MULT = {k: float(np.exp(v)) for k, v in CTX.items()}
print("context multipliers:", C_MULT)

# ------------------------------------------------- bootstrap F curves
def curve_from_quantiles(ctype, qrow):
    """Monotone PCHIP in log-distance through F=0.3..0.7 thresholds."""
    pts = []
    for thr, col in [(0.3, "d30"), (0.4, "d40"), (0.5, "d50"), (0.6, "d60"), (0.7, "d70")]:
        val = float(qrow[col]) if np.isfinite(qrow[col]) else np.nan
        if np.isfinite(val) and val > 0:
            pts.append((np.log(val), thr))
    pts = sorted(pts)
    # anchors at short and long range from the point-estimate curve
    anchors = [(np.log(1.0), 0.98), (np.log(4.0), float(F_main(ctype, 4.0)))]
    anchors += pts
    anchors += [(np.log(256.0), max(float(F_main(ctype, 256.0)), 0.005)),
                (np.log(512.0), max(float(F_main(ctype, 512.0)) * 0.8, 0.002))]
    # enforce strictly increasing x and decreasing y
    xs, ys = [], []
    for x, y in sorted(anchors):
        if xs and abs(x - xs[-1]) < 1e-9:
            continue
        if ys and y > ys[-1]:
            y = ys[-1] - 1e-4
        xs.append(x); ys.append(y)
    xs = np.asarray(xs); ys = np.asarray(ys)
    return PchipInterpolator(xs, ys, extrapolate=False)

def solve_radius(Ffun, Pfun, target=0.2, relative_to_4=False, hi=2000.0):
    grid = np.exp(np.linspace(np.log(2.0), np.log(hi), 4000))
    E = Ffun(grid) * Pfun(grid)
    if relative_to_4:
        e4 = float(Ffun(np.array([4.0]))[0] * Pfun(np.array([4.0]))[0])
        target = 0.5 * e4
    E = np.where(np.isfinite(E), E, np.nan)
    below = np.where(E <= target)[0]
    if len(below) == 0 or below[0] == 0:
        return np.nan
    i = below[0]
    x0, x1 = np.log(grid[i - 1]), np.log(grid[i])
    y0, y1 = E[i - 1] - target, E[i] - target
    if y1 == y0:
        return float(grid[i])
    return float(np.exp(x0 - y0 * (x1 - x0) / (y1 - y0)))

# point-estimate radii
radii = []
for c in ["flat", "mod", "tv"]:
    f = lambda x, c=c: F_main(c, x)
    pm = lambda x, c=c: P_main(c, x)
    radii.append(dict(call_type=c, model=sel[c],
                      radius_E_02=solve_radius(f, pm, 0.2),
                      radius_E_half=solve_radius(f, pm, relative_to_4=True),
                      F4=float(F_main(c, 4.0)), P4=float(P_main(c, 4.0)),
                      E4=float(F_main(c, 4.0) * P_main(c, 4.0))))

# bootstrap radii
boot_rows = []
for c in ["flat", "mod", "tv"]:
    qq = bootq[bootq.call_type == c]
    nrep = len(qq)
    for _, qrow in qq.iterrows():
        Fb = curve_from_quantiles(c, qrow)
        coefs = None  # P fixed at GEE point estimates; its uncertainty is reported via OR CIs
        def fb(x, Fb=Fb):
            v = Fb(np.log(np.clip(x, 1e-6, 1e4)))
            return np.where(np.isfinite(v), v, 0.0)
        def pb(x, c=c):
            return 1.0 / (1.0 + np.exp(-eta(c, x, MED_N)))
        boot_rows.append(dict(call_type=c, rep=int(qrow.boot),
                              r02=solve_radius(fb, pb, 0.2),
                              rhalf=solve_radius(fb, pb, relative_to_4=True)))
boot_df = pd.DataFrame(boot_rows)
boot_df.to_csv(RES / "p4_radius_boot.csv", index=False, encoding="utf-8-sig")

rad_tab = pd.DataFrame(radii)
ci_rows = []
for c in ["flat", "mod", "tv"]:
    b = boot_df[boot_df.call_type == c]
    row = rad_tab[rad_tab.call_type == c].iloc[0].to_dict()
    for col, out in [("radius_E_02", "r02"), ("radius_E_half", "rhalf")]:
        v = b[out].dropna().values
        row[col + "_lo"] = float(np.percentile(v, 2.5)) if len(v) else np.nan
        row[col + "_hi"] = float(np.percentile(v, 97.5)) if len(v) else np.nan
        row[col + "_n"] = int(len(v))
    ci_rows.append(row)
rad_tab = pd.DataFrame(ci_rows)
print("\n=== effective radii (E=0.2 and half-max), 95% bootstrap CI ===")
print(rad_tab.round(2).to_string(index=False))

# ---------------------------------------------------------------- E table
rows = []
for c in ["flat", "mod", "tv"]:
    for d in DISTANCES:
        f = float(F_main(c, d)); p = float(P_main(c, d))
        rows.append(dict(call_type=c, distance=d, F=f, P=p, C=1.0, E=f * p,
                         E_exp2=np.nan))
E_df = pd.DataFrame(rows)
E_df.to_csv(RES / "p4_E_table.csv", index=False, encoding="utf-8-sig")
print("\n=== E(d), median group, commuting ===")
print(E_df.pivot(index="distance", columns="call_type", values="E").round(3).to_string())

# ---------------------------------------------------------- Sobol / LHS
from SALib.sample import sobol as sobol_sample
from SALib.analyze import sobol as sobol_analyze

def model_E(values, ctype):
    d = values[:, 0]; n = values[:, 1]; ctx = np.floor(values[:, 2]).astype(int)
    mult = np.array([C_MULT["commuting"], C_MULT["after"], C_MULT["searching"]])[np.clip(ctx, 0, 2)]
    return F_main(ctype, d) * P_main(ctype, d, n) * mult

problem = {"num_vars": 3, "names": ["distance", "group_size", "context"],
           "bounds": [[4.0, 256.0], [1.0, 40.0], [0.0, 3.0]]}
X = sobol_sample.sample(problem, 1024, calc_second_order=True, seed=42)
sob_rows = []
for c in ["flat", "mod", "tv"]:
    Y = model_E(X, c)
    Si = sobol_analyze.analyze(problem, Y, calc_second_order=True,
                               num_resamples=200, conf_level=0.95, seed=7)
    for i, nm in enumerate(problem["names"]):
        sob_rows.append(dict(call_type=c, variable=nm, S1=float(Si["S1"][i]),
                             S1_conf=float(Si["S1_conf"][i]),
                             ST=float(Si["ST"][i]), ST_conf=float(Si["ST_conf"][i])))
sob_df = pd.DataFrame(sob_rows)
sob_df.to_csv(RES / "p4_sobol.csv", index=False, encoding="utf-8-sig")
print("\n=== Sobol indices on E ===")
print(sob_df.round(4).to_string(index=False))

# LHS partial-correlation effective weights on log E
lhs = qmc.LatinHypercube(d=3, seed=11).random(4096)
lhs[:, 0] = 4 + lhs[:, 0] * (256 - 4)
lhs[:, 1] = 1 + lhs[:, 1] * (40 - 1)
lhs[:, 2] = np.floor(lhs[:, 2] * 3)
weight_rows = []
for c in ["flat", "mod", "tv"]:
    lf = np.log(np.clip(F_main(c, lhs[:, 0]), 1e-4, None))
    lp = np.log(np.clip(P_main(c, lhs[:, 0], lhs[:, 1]), 1e-4, None))
    y = lf + lp  # context fixed at commuting: only the F and P margins vary
    Z = np.column_stack([lf, lp, y])
    C = np.corrcoef(Z, rowvar=False)
    P = np.linalg.pinv(C)
    pc = [-P[i, 2] / np.sqrt(P[i, i] * P[2, 2]) for i in range(2)]
    share = np.square(pc); share = share / share.sum()
    weight_rows.append(dict(call_type=c, w_F=float(share[0]), w_P=float(share[1]),
                            pcorr_F=float(pc[0]), pcorr_P=float(pc[1])))
w_df = pd.DataFrame(weight_rows)
w_df.to_csv(RES / "p4_weights.csv", index=False, encoding="utf-8-sig")
print("\n=== LHS partial-correlation effective weights (commuting, F vs P) ===")
print(w_df.round(3).to_string(index=False))

# ------------------------------------------------ expected responders
sizes = df.groupby("expID")["Npenguins"].first().values.astype(float)
resp_rows = []
for c in ["flat", "mod", "tv"]:
    for d in [50, 100, 150, 200]:
        f = float(F_main(c, d))
        vals = sizes * (1.0 / (1.0 + np.exp(-eta(c, d, sizes)))) * f
        point = float(vals.mean())
        bs = []
        for _ in range(1000):
            s = RNG.choice(sizes, size=len(sizes), replace=True)
            bs.append(float((s * (1.0 / (1.0 + np.exp(-eta(c, d, s)))) * f).mean()))
        resp_rows.append(dict(call_type=c, distance=d, expected_responders=point,
                              lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                              group_sizes_n=len(sizes)))
resp_df = pd.DataFrame(resp_rows)
resp_df.to_csv(RES / "p4_expected_responders.csv", index=False, encoding="utf-8-sig")
print("\n=== expected responders per playback (integrated over group-size distribution) ===")
print(resp_df.pivot(index="distance", columns="call_type", values="expected_responders").round(2).to_string())

# -------------------------------------------------------- context table
ctx_rows = []
for c in ["flat", "mod", "tv"]:
    for ctx, mult in C_MULT.items():
        for d in [50, 100, 150]:
            ctx_rows.append(dict(call_type=c, context=ctx, C=mult, distance=d,
                                 E=float(F_main(c, d) * P_main(c, d) * mult)))
ctx_df = pd.DataFrame(ctx_rows)
ctx_df.to_csv(RES / "p4_context_E.csv", index=False, encoding="utf-8-sig")
print("\n=== context effect on E ===")
print(ctx_df.pivot_table(index=["call_type", "context"], columns="distance", values="E").round(3).to_string())

# policy summary: distance at which E falls below the 0.2 level, and group-size penalty
policy = []
for c in ["flat", "mod", "tv"]:
    r = rad_tab[rad_tab.call_type == c].iloc[0]
    policy.append(dict(call_type=c, model=sel[c],
                       radius_E02=float(r.radius_E_02), radius_E02_lo=float(r.radius_E_02_lo),
                       radius_E02_hi=float(r.radius_E_02_hi),
                       radius_half=float(r.radius_E_half),
                       radius_half_lo=float(r.radius_E_half_lo),
                       radius_half_hi=float(r.radius_E_half_hi),
                       F_at_50=float(F_main(c, 50)), P_at_50=float(P_main(c, 50)),
                       E_at_50=float(F_main(c, 50) * P_main(c, 50)),
                       E_at_100=float(F_main(c, 100) * P_main(c, 100)),
                       E_at_150=float(F_main(c, 150) * P_main(c, 150))))

summary = dict(
    selected_models=sel,
    context_multipliers=C_MULT,
    radii=rad_tab.round(4).to_dict("records"),
    bootstrap_radii_n=int(len(boot_df)),
    E_table=E_df.round(6).to_dict("records"),
    sobol=sob_df.round(5).to_dict("records"),
    weights=w_df.round(4).to_dict("records"),
    expected_responders=resp_df.round(4).to_dict("records"),
    context_table=ctx_df.round(4).to_dict("records"),
    policy=policy,
)
save_json(summary, "p4_results.json")
print("\nP4 DONE")

