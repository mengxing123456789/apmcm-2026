# -*- coding: utf-8 -*-
"""Post-review additions: permutation ANOVA, behaviour-specific GEE,
latency censoring sensitivity, and P4 multi-way sensitivity."""
import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq
import statsmodels.api as sm
import statsmodels.formula.api as smf

sys.path.insert(0, str(Path(__file__).parent))
from common import RES, load01, load02, save_json

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261127)

# ---------------------------------------------------------------- J2 permutation ANOVA
d1 = pd.read_csv(RES / "p1_data01_derived.csv")
MEAS = ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75", "B", "Bowley", "Centroid"]
MEAS = [m for m in MEAS if m in d1.columns and d1[m].notna().sum() >= 10 and d1.groupby("CallType")[m].apply(lambda s: s.notna().sum() >= 3).all()]
rows = []
for m in MEAS:
    sub = d1[["CallType", m]].dropna()
    groups = [g[m].values for _, g in sub.groupby("CallType")]
    if len(groups) < 3:
        continue
    Fobs, _ = stats.f_oneway(*groups)
    cnt = 0
    for _ in range(10000):
        perm = RNG.permutation(sub["CallType"].values)
        gs = [sub[m].values[perm == g] for g in sub["CallType"].unique()]
        Fp, _ = stats.f_oneway(*gs)
        if Fp >= Fobs - 1e-12:
            cnt += 1
    rows.append(dict(variable=m, F=Fobs, p_perm=(cnt + 1) / 10001, n=len(sub),
                     groups=sub.CallType.nunique()))
perm_df = pd.DataFrame(rows)
perm_df.to_csv(RES / "p1_perm.csv", index=False, encoding="utf-8-sig")
print("permutation ANOVA:\n", perm_df.round(5).to_string(index=False))

# ---------------------------------------------------------------- J8 behaviour GEEs
d2 = load02()
d2["Response"] = d2.ResponseYesNo.astype(int)
d2["HU"] = d2.HeadsUpYesNo.astype(int)
d2["AP"] = d2.ApproachYesNo.astype(int)
d2["VO"] = d2.VocalYesNo.astype(int)
dc = d2[d2.Type == "call"].copy()
dc["zDistance"] = (dc.Distance - d2.Distance.mean()) / d2.Distance.std(ddof=0)
dc["zNpenguins"] = (dc.Npenguins - d2.Npenguins.mean()) / d2.Npenguins.std(ddof=0)
beh_rows = []
for lab, col in [("HeadsUp", "HU"), ("Approach", "AP"), ("Vocal", "VO")]:
    try:
        mod = smf.gee(f"{col} ~ C(CallType) + C(Context) + zDistance + zNpenguins",
                      groups="PlaybackTrack", data=dc,
                      family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
        b = mod.params["zNpenguins"]; se = mod.bse["zNpenguins"]
        beh_rows.append(dict(behavior=lab, term="zNpenguins", coef=b, se=se,
                             OR=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)),
                             hi=float(np.exp(b + 1.96 * se)),
                             p=float(mod.pvalues["zNpenguins"]), n=int(mod.nobs),
                             positives=int(dc[col].sum())))
    except Exception as e:
        beh_rows.append(dict(behavior=lab, term="zNpenguins", error=str(e)))
beh_df = pd.DataFrame(beh_rows)
beh_df.to_csv(RES / "p3_behave_gee.csv", index=False, encoding="utf-8-sig")
print("behaviour GEE:\n", beh_df.round(4).to_string(index=False))

# ---------------------------------------------------------------- J11 latency censoring
lat_rows = []
for lab, yes, lat in [("HeadsUp", "HU", "HeadsUpLatency"),
                      ("Approach", "AP", "ApproachLatency"),
                      ("Vocal", "VO", "VocalLatency")]:
    obs = dc[lat].dropna()
    cap = 1.5 * float(obs.max()) if len(obs) else np.nan
    y = dc[lat].copy()
    y = y.fillna(cap)
    ok = y.notna() & np.isfinite(y) & (y > 0)
    dd = dc.loc[ok].copy()
    dd["logy"] = np.log(dd[lat].fillna(cap)[ok])
    try:
        mod = smf.ols("logy ~ C(CallType) + C(Context) + zDistance + zNpenguins", data=dd).fit()
        b = mod.params["zDistance"]; se = mod.bse["zDistance"]
        lat_rows.append(dict(behavior=lab, n=int(mod.nobs), cap=cap,
                             coef_zDistance=b, se=se, p=float(mod.pvalues["zDistance"]),
                             multiplier=float(np.exp(b))))
    except Exception as e:
        lat_rows.append(dict(behavior=lab, error=str(e)))
lat_df = pd.DataFrame(lat_rows)
lat_df.to_csv(RES / "p3_latency_sens.csv", index=False, encoding="utf-8-sig")
save_json(dict(models=lat_rows), "p3_latency_sens.json")
print("latency sensitivity:\n", lat_df.round(4).to_string(index=False))

# ---------------------------------------------------------------- F8 P4 sensitivity
params = pd.read_csv(RES / "p2_params.csv")
comp = pd.read_csv(RES / "p2_model_comparison.csv")
gee = pd.read_csv(RES / "p3_gee.csv")
sel = comp[comp.selected_LODO == True][["call_type", "model"]].set_index("call_type")["model"].to_dict()

def getp(c):
    r = params[(params.call_type == c) & (params.model == sel[c])].iloc[0]
    if sel[c] == "hill4":
        return dict(kind="hill", L=r.L, d50=r.d50, h=r.h, base=r.base)
    return dict(kind="logit", L=r.L, k=r.k, d0=r.d0, base=r.base)

PARS = {c: getp(c) for c in ["flat", "mod", "tv"]}

def F(c, d):
    p = PARS[c]; d = np.asarray(d, float)
    if p["kind"] == "hill":
        return p["base"] + (p["L"] - p["base"]) / (1 + (d / p["d50"]) ** p["h"])
    return p["base"] + (p["L"] - p["base"]) / (1 + np.exp(np.clip(p["k"] * (d - p["d0"]), -60, 60)))

g = gee[gee.model == "call_only"].set_index("term")
CO = g.coef.to_dict(); MD = float(d2.Distance.mean()); SD = float(d2.Distance.std(ddof=0))
MN = float(d2.Npenguins.mean()); SN = float(d2.Npenguins.std(ddof=0))

def eta(c, d, n):
    v = CO.get("Intercept", 0.0)
    if c == "mod": v += CO.get("C(CallType, Treatment('flat'))[T.mod]", 0.0)
    if c == "tv": v += CO.get("C(CallType, Treatment('flat'))[T.tv]", 0.0)
    v += CO.get("zDistance", 0.0) * (np.asarray(d, float) - MD) / SD
    v += CO.get("zNpenguins", 0.0) * (np.asarray(n, float) - MN) / SN
    return v

def P(c, d, n):
    return 1 / (1 + np.exp(-eta(c, d, n)))

def solve_radius(c, target=0.2, q=1.0, deg=0.0):
    grid = np.exp(np.linspace(np.log(2), np.log(2000), 4000))
    E = F(c, grid) * (1 - deg) * q * P(c, grid, np.median(d2.Npenguins))
    below = np.where(E <= target)[0]
    if not len(below) or below[0] == 0: return np.nan
    i = below[0]
    x0, x1 = np.log(grid[i-1]), np.log(grid[i]); y0, y1 = E[i-1]-target, E[i]-target
    return float(np.exp(x0 - y0*(x1-x0)/(y1-y0))) if y1 != y0 else float(grid[i])

sizes = d2.groupby("expID")["Npenguins"].first().values.astype(float)
sens = {"q": [], "degradation": [], "threshold": []}
for q in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    for c in ["flat", "mod", "tv"]:
        row = dict(q=q, call_type=c, radius_E02=solve_radius(c, 0.2, q=q))
        for d in [50, 100, 150, 200]:
            row[f"er_{d}"] = float(np.mean(sizes * q * P(c, d, sizes)) * float(F(c, d)))
        sens["q"].append(row)
for deg in [0.05, 0.10, 0.15, 0.20]:
    for c in ["flat", "mod", "tv"]:
        sens["degradation"].append(dict(degradation=deg, call_type=c, radius_E02=solve_radius(c, 0.2, deg=deg)))
for thr in [0.5, 0.6, 0.7]:
    for c in ["flat", "mod", "tv"]:
        grid = np.exp(np.linspace(np.log(2), np.log(2000), 5000))
        fv = F(c, grid)
        idx = np.where(fv <= thr)[0]
        sens["threshold"].append(dict(F_threshold=thr, call_type=c,
                                      distance=float(grid[idx[0]]) if len(idx) else np.nan))
# tornado ranges: q, degradation, threshold
torn = []
for c in ["flat", "mod", "tv"]:
    qrows = [r for r in sens["q"] if r["call_type"] == c]
    dq = abs(max(r["radius_E02"] for r in qrows) - min(r["radius_E02"] for r in qrows))
    drows = [r for r in sens["degradation"] if r["call_type"] == c]
    dd = abs(max(r["radius_E02"] for r in drows) - min(r["radius_E02"] for r in drows))
    trows = [r for r in sens["threshold"] if r["call_type"] == c]
    dt = abs(max(r["distance"] for r in trows) - min(r["distance"] for r in trows))
    torn.append(dict(call_type=c, q=dq, degradation=dd, threshold=dt))
sens["tornado"] = torn
save_json(sens, "p4_sens.json")
print("P4 sensitivity tornado:\n", pd.DataFrame(torn).round(2).to_string(index=False))
print("EXTRA DONE")
