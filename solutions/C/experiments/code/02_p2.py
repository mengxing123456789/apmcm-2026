# -*- coding: utf-8 -*-
"""02_p2.py — P2: propagation degradation of acoustic fidelity.

Four model families (exponential, power, logistic, Hill) fitted to distance means
with inverse-variance weights; AIC/BIC; leave-one-distance-out cross-validation;
block bootstrap (resampling recording rows, preserving cross-distance dependence);
effective communication distances at F = 0.5/0.6/0.7; physical propagation benchmark.
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import least_squares
from common import (RES, load_corr_long, composite_F, save_json, save_csv,
                    exp2, power2, logit4, hill4, inv_exp2, inv_power2, inv_logit4, inv_hill4)

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261126)
DIST = np.array([4, 8, 16, 32, 64, 128, 256], float)
CALLS = ["flat", "mod", "tv"]

w = composite_F(load_corr_long())
w = w[w.F.notna()].copy()

# ------------------------------------------------------------------ distance summary
rows = []
for ct in CALLS:
    for d in DIST:
        v = w[(w.call_type == ct) & (w.distance == d)].F.values
        rows.append(dict(call_type=ct, distance=int(d), n=len(v), mean=float(v.mean()),
                         sd=float(v.std(ddof=1)), se=float(v.std(ddof=1) / np.sqrt(len(v))),
                         median=float(np.median(v)), q1=float(np.quantile(v, .25)), q3=float(np.quantile(v, .75))))
summ = pd.DataFrame(rows)
save_csv(summ, "p2_distance_summary.csv")
print(summ.round(3).to_string(index=False))

# ------------------------------------------------------------------ model definitions
FAMILIES = {
    "exp2": dict(fun=exp2, p0=[0.9, 100.0],
                 lo=[0.2, 5.0], hi=[1.3, 3000.0],
                 names=["a", "b"], k=2, inv=inv_exp2),
    "power2": dict(fun=power2, p0=[1.2, 0.15],
                   lo=[0.1, 0.005], hi=[5.0, 2.0],
                   names=["a", "b"], k=2, inv=inv_power2),
    "logit4": dict(fun=logit4, p0=[0.9, 0.03, 100.0, 0.15],
                   lo=[0.3, 0.001, 1.0, 0.0], hi=[1.3, 0.5, 2000.0, 0.6],
                   names=["L", "k", "d0", "base"], k=4, inv=inv_logit4),
    "hill4": dict(fun=hill4, p0=[0.9, 100.0, 2.0, 0.15],
                  lo=[0.3, 1.0, 0.1, 0.0], hi=[1.3, 2000.0, 12.0, 0.6],
                  names=["L", "d50", "h", "base"], k=4, inv=inv_hill4),
}


def fit_family(d, y, se, fam, n_starts=8):
    """Weighted least squares on distance means; weights = 1/se^2."""
    spec = FAMILIES[fam]
    wts = 1.0 / np.maximum(se, 1e-4) ** 2
    best = None
    starts = [np.array(spec["p0"], float)]
    for _ in range(n_starts - 1):
        p = np.array(spec["p0"], float)
        span = np.array(spec["hi"]) - np.array(spec["lo"])
        p = p + RNG.normal(0, 0.15, len(p)) * span
        p = np.clip(p, np.array(spec["lo"]) + 1e-9, np.array(spec["hi"]) - 1e-9)
        starts.append(p)
    for p0 in starts:
        try:
            res = least_squares(lambda p: np.sqrt(wts) * (spec["fun"](d, *p) - y), p0,
                                bounds=(spec["lo"], spec["hi"]), max_nfev=20000)
        except Exception:
            continue
        sse = float(np.sum(wts * (spec["fun"](d, *res.x) - y) ** 2))
        if best is None or sse < best[0]:
            best = (sse, res.x, res)
    if best is None:
        return None
    sse, p, res = best
    mu = spec["fun"](d, *p)
    # Gaussian log-likelihood with known SE
    n2ll = float(np.sum((y - mu) ** 2 / se ** 2 + np.log(2 * np.pi * se ** 2)))
    k = spec["k"]
    n = len(y)
    aic = n2ll + 2 * k
    bic = n2ll + k * np.log(n)
    # weighted R2
    ybar = np.sum(wts * y) / np.sum(wts)
    r2 = 1 - sse / np.sum(wts * (y - ybar) ** 2)
    rmse = float(np.sqrt(np.mean((y - mu) ** 2)))
    mae = float(np.mean(np.abs(y - mu)))
    # parameter covariance
    J = res.jac
    try:
        cov = np.linalg.pinv(J.T @ J)
        sep = np.sqrt(np.clip(np.diag(cov), 0, None))
    except Exception:
        sep = np.full(len(p), np.nan)
    return dict(params=p, se=sep, sse=sse, n2ll=n2ll, aic=aic, bic=bic, r2=r2, rmse=rmse, mae=mae, n=n, k=k)


fit_rows, param_rows = [], []
for ct in CALLS:
    s = summ[summ.call_type == ct]
    d = s.distance.values.astype(float); y = s["mean"].values; se = s.se.values
    for fam in FAMILIES:
        f = fit_family(d, y, se, fam)
        if f is None:
            continue
        fit_rows.append(dict(call_type=ct, model=fam, k=f["k"], n=f["n"], AIC=f["aic"], BIC=f["bic"],
                             R2=f["r2"], RMSE=f["rmse"], MAE=f["mae"], SSE=f["sse"]))
        row = dict(call_type=ct, model=fam, AIC=f["aic"], BIC=f["bic"])
        for nm, pv, sv in zip(FAMILIES[fam]["names"], f["params"], f["se"]):
            row[nm] = float(pv); row[f"se_{nm}"] = float(sv)
        param_rows.append(row)
fitdf = pd.DataFrame(fit_rows)
paramdf = pd.DataFrame(param_rows)
save_csv(fitdf, "p2_fit_table.csv")
save_csv(paramdf, "p2_params.csv")
print("\nFIT TABLE")
print(fitdf.round(2).to_string(index=False))

# Akaike weights per call type
aw = []
for ct in CALLS:
    s = fitdf[fitdf.call_type == ct].copy()
    dA = s.AIC - s.AIC.min()
    s["akaike_weight"] = np.exp(-0.5 * dA) / np.exp(-0.5 * dA).sum()
    s["delta_AIC"] = dA
    aw.append(s)
awdf = pd.concat(aw)
save_csv(awdf, "p2_akaike.csv")

# ------------------------------------------------------------------ LODO cross-validation
lodo_rows = []
for ct in CALLS:
    s = summ[summ.call_type == ct]
    d = s.distance.values.astype(float); y = s["mean"].values; se = s.se.values
    for fam in FAMILIES:
        preds = []
        for i in range(len(d)):
            tr = np.ones(len(d), bool); tr[i] = False
            f = fit_family(d[tr], y[tr], se[tr], fam, n_starts=6)
            if f is None:
                preds.append(np.nan); continue
            preds.append(float(FAMILIES[fam]["fun"](np.array([d[i]]), *f["params"])[0]))
        preds = np.array(preds)
        ok = np.isfinite(preds)
        rmse = float(np.sqrt(np.mean((preds[ok] - y[ok]) ** 2)))
        mae = float(np.mean(np.abs(preds[ok] - y[ok])))
        # endpoint holds (4 m and 256 m) = extrapolation
        ep = np.array([0, len(d) - 1])
        rmse_ep = float(np.sqrt(np.mean((preds[ep] - y[ep]) ** 2)))
        lodo_rows.append(dict(call_type=ct, model=fam, LODO_RMSE=rmse, LODO_MAE=mae,
                              LODO_RMSE_endpoints=rmse_ep, n_folds=len(d)))
lododf = pd.DataFrame(lodo_rows)
save_csv(lododf, "p2_lodo.csv")
print("\nLODO-CV")
print(lododf.round(3).to_string(index=False))

# ------------------------------------------------------------------ thresholds (point estimates)
def thresholds_for(ct, fam, params):
    out = {}
    for thr in [0.3, 0.4, 0.5, 0.6, 0.7]:
        out[f"d{int(thr*100)}"] = float(FAMILIES[fam]["inv"](params, thr))
    return out

thr_rows = []
for ct in CALLS:
    s = fitdf[fitdf.call_type == ct]
    best = s.sort_values("BIC").iloc[0].model
    for fam in FAMILIES:
        p = paramdf[(paramdf.call_type == ct) & (paramdf.model == fam)]
        if len(p) == 0:
            continue
        pv = p[FAMILIES[fam]["names"]].values[0].astype(float)
        th = thresholds_for(ct, fam, pv)
        thr_rows.append(dict(call_type=ct, model=fam, best=(fam == best), **th))
thrdf = pd.DataFrame(thr_rows)
save_csv(thrdf, "p2_thresholds.csv")
print("\nTHRESHOLDS")
print(thrdf.round(1).to_string(index=False))

# ------------------------------------------------------------------ block bootstrap
B = 600
piv = {ct: w[w.call_type == ct].pivot_table(index="rep", columns="distance", values="F") for ct in CALLS}
boot_rows, boot_sel = [], []
for b in range(B):
    for ct in CALLS:
        P = piv[ct]
        idx = RNG.integers(0, len(P), len(P))
        S = P.iloc[idx]
        y = S.mean(axis=0).reindex(DIST).values
        sd = S.std(axis=0, ddof=1).reindex(DIST).values
        nn = S.count().reindex(DIST).values
        se = sd / np.sqrt(np.maximum(nn, 1))
        ok = np.isfinite(y) & np.isfinite(se) & (se > 1e-6)
        if ok.sum() < 5:
            continue
        bics = {}
        for fam in FAMILIES:
            f = fit_family(DIST[ok], y[ok], se[ok], fam, n_starts=4)
            if f is not None:
                bics[fam] = f["bic"]
                if fam == "exp2":
                    pass
        if not bics:
            continue
        best = min(bics, key=bics.get)
        boot_sel.append(dict(boot=b, call_type=ct, best=best, **{f"BIC_{k}": v for k, v in bics.items()}))
        f = fit_family(DIST[ok], y[ok], se[ok], best, n_starts=4)
        if f is not None:
            th = thresholds_for(ct, best, f["params"])
            boot_rows.append(dict(boot=b, call_type=ct, model=best, **th))
    if (b + 1) % 100 == 0:
        print("bootstrap", b + 1)
bootdf = pd.DataFrame(boot_rows)
save_csv(bootdf, "p2_bootstrap.csv")
seldf = pd.DataFrame(boot_sel)

# bootstrap CI for thresholds of the best point-estimate model
best_map = {ct: fitdf[fitdf.call_type == ct].sort_values("BIC").iloc[0].model for ct in CALLS}
ci_rows = []
for ct in CALLS:
    best = best_map[ct]
    sub = bootdf[(bootdf.call_type == ct) & (bootdf.model == best)]
    for thr in ["d30", "d40", "d50", "d60", "d70"]:
        v = sub[thr].replace([np.inf, -np.inf], np.nan).dropna()
        ci_rows.append(dict(call_type=ct, model=best, threshold=thr, median=float(v.median()) if len(v) else np.nan,
                            lo=float(v.quantile(.025)) if len(v) else np.nan,
                            hi=float(v.quantile(.975)) if len(v) else np.nan, n_boot=len(v)))
cidth = pd.DataFrame(ci_rows)
save_csv(cidth, "p2_threshold_ci.csv")
print("\nTHRESHOLD CI (best model per call type)")
print(cidth.round(1).to_string(index=False))

# model-selection stability
stab = seldf.groupby(["call_type", "best"]).size().reset_index(name="n")
stab["share"] = stab.n / stab.groupby("call_type").n.transform("sum")
save_csv(stab, "p2_model_stability.csv")
print("\nMODEL STABILITY")
print(stab.round(3).to_string(index=False))

# ------------------------------------------------------------------ physical benchmark
ALPHA_ATM = 0.005  # dB/m, ~5 dB/km at 1 kHz, 20 C, 80% RH
C_SOUND = 343.0
FREQ = 1000.0
SIGMA = 0.10      # rms sea-surface height (m)
GRAZ = np.deg2rad(10.0)

def roughness_loss(f=FREQ, sigma=SIGMA, theta=GRAZ, c=C_SOUND):
    k = 2 * np.pi * f / c
    return float(np.exp(-2 * (k * sigma * np.sin(theta)) ** 2))

R = roughness_loss()
phys_rows = []
f0 = {ct: float(summ[(summ.call_type == ct) & (summ.distance == 4)]["mean"].iloc[0]) for ct in CALLS}
for ct in CALLS:
    s = summ[summ.call_type == ct].set_index("distance")
    for d in DIST:
        f = float(s.loc[d, "mean"])
        L_emp = -20 * np.log10(f / f0[ct])
        L_sph = -20 * np.log10(d / 4.0)
        L_atm = ALPHA_ATM * (d - 4.0)
        L_rough = -20 * np.log10(R)
        L_phys = L_sph + L_atm + L_rough
        phys_rows.append(dict(call_type=ct, distance=int(d), F=f, L_emp_dB=L_emp, L_spherical_dB=L_sph,
                              L_atmospheric_dB=L_atm, L_roughness_dB=L_rough, L_physical_total_dB=L_phys,
                              excess_dB=L_emp - L_phys))
phys = pd.DataFrame(phys_rows)
# local slopes per doubling
slope_rows = []
for ct in CALLS:
    s = phys[phys.call_type == ct].set_index("distance")
    for a, b in [(4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 256)]:
        slope_rows.append(dict(call_type=ct, interval=f"{a}-{b}", empirical_dB_per_doubling=float(s.loc[b, "L_emp_dB"] - s.loc[a, "L_emp_dB"]),
                               spherical_dB_per_doubling=6.0206, ratio=float((s.loc[b, "L_emp_dB"] - s.loc[a, "L_emp_dB"]) / 6.0206)))
slopes = pd.DataFrame(slope_rows)
save_csv(phys, "p2_physical.csv")
save_csv(slopes, "p2_physical_slopes.csv")
print("\nPHYSICAL")
print(phys[phys.call_type == "flat"].round(2).to_string(index=False))
print("\nSLOPES (flat)")
print(slopes[slopes.call_type == "flat"].round(2).to_string(index=False))

# exponential effective attenuation per call type
exp_params = paramdf[paramdf.model == "exp2"].set_index("call_type")
phys_summary = {}
for ct in CALLS:
    b = float(exp_params.loc[ct, "b"])
    alpha_eff = 8.686 / b  # dB/m
    phys_summary[ct] = dict(b_m=b, alpha_eff_dB_per_m=alpha_eff, alpha_eff_dB_per_km=alpha_eff * 1000,
                            ratio_to_atmospheric=alpha_eff / ALPHA_ATM,
                            loss_per_doubling_at_128m=8.686 * 128 / b,
                            spherical_per_doubling=6.0206,
                            roughness_coeff=R, roughness_loss_dB=-20 * np.log10(R))
phys_summary["assumptions"] = dict(alpha_atm_dB_per_m=ALPHA_ATM, freq_Hz=FREQ, sigma_m=SIGMA,
                                   grazing_deg=float(np.rad2deg(GRAZ)), c_m_s=C_SOUND)
print("\nPHYS SUMMARY", phys_summary)

# ------------------------------------------------------------------ results json
out = dict(
    n_rows=int(len(w)), distances=DIST.tolist(), calls=CALLS,
    distance_summary=summ.round(6).to_dict("records"),
    fit=fitdf.round(4).to_dict("records"),
    params=paramdf.round(6).to_dict("records"),
    lodo=lododf.round(4).to_dict("records"),
    thresholds=thrdf.round(3).to_dict("records"),
    threshold_ci=cidth.round(3).to_dict("records"),
    model_stability=stab.round(4).to_dict("records"),
    best_model=best_map,
    physical=phys.round(4).to_dict("records"),
    physical_slopes=slopes.round(4).to_dict("records"),
    physical_summary=phys_summary,
)
save_json(out, "p2_results.json")
print("P2 DONE")
