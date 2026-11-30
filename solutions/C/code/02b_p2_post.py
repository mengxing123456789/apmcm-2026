# -*- coding: utf-8 -*-
"""02b_p2_post.py — P2 post-processing: LODO-based model choice, threshold-curve
slopes, all-family bootstrap CIs, Hill exponent test against inverse-square law.
"""
import sys, os, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy import stats
from common import (RES, load_corr_long, composite_F, save_json, save_csv,
                    exp2, power2, logit4, hill4, inv_exp2, inv_power2, inv_logit4, inv_hill4)
from concurrent.futures import ProcessPoolExecutor

warnings.filterwarnings("ignore")
DIST = np.array([4, 8, 16, 32, 64, 128, 256], float)
CALLS = ["flat", "mod", "tv"]
FAMILIES = {
    "exp2": dict(fun=exp2, p0=[0.9, 150.0], lo=[0.2, 5.0], hi=[1.3, 3000.0], names=["a", "b"], k=2, inv=inv_exp2),
    "power2": dict(fun=power2, p0=[1.2, 0.15], lo=[0.1, 0.005], hi=[5.0, 2.0], names=["a", "b"], k=2, inv=inv_power2),
    "logit4": dict(fun=logit4, p0=[0.9, 0.03, 100.0, 0.15], lo=[0.3, 0.001, 1.0, 0.0], hi=[1.3, 0.5, 2000.0, 0.6],
                   names=["L", "k", "d0", "base"], k=4, inv=inv_logit4),
    "hill4": dict(fun=hill4, p0=[0.9, 100.0, 2.0, 0.15], lo=[0.3, 1.0, 0.1, 0.0], hi=[1.3, 2000.0, 12.0, 0.6],
                  names=["L", "d50", "h", "base"], k=4, inv=inv_hill4),
}

_wd = composite_F(load_corr_long())
_wd = _wd[_wd.F.notna()].copy()
PIV = {ct: _wd[_wd.call_type == ct].pivot_table(index="rep", columns="distance", values="F") for ct in CALLS}


def fit_family(d, y, se, fam, n_starts=6, seed=0):
    spec = FAMILIES[fam]
    rng = np.random.default_rng(seed)
    wts = 1.0 / np.maximum(se, 1e-4) ** 2
    best = None
    starts = [np.array(spec["p0"], float)]
    for _ in range(n_starts - 1):
        p = np.array(spec["p0"], float)
        span = np.array(spec["hi"]) - np.array(spec["lo"])
        p = p + rng.normal(0, 0.15, len(p)) * span
        p = np.clip(p, np.array(spec["lo"]) + 1e-9, np.array(spec["hi"]) - 1e-9)
        starts.append(p)
    for p0 in starts:
        try:
            res = least_squares(lambda p: np.sqrt(wts) * (spec["fun"](d, *p) - y), p0,
                                bounds=(spec["lo"], spec["hi"]), max_nfev=8000)
        except Exception:
            continue
        sse = float(np.sum(wts * (spec["fun"](d, *res.x) - y) ** 2))
        if best is None or sse < best[0]:
            best = (sse, res.x)
    if best is None:
        return None
    sse, p = best
    mu = spec["fun"](d, *p)
    n2ll = float(np.sum((y - mu) ** 2 / se ** 2 + np.log(2 * np.pi * se ** 2)))
    return dict(params=p, sse=sse, n2ll=n2ll, aic=n2ll + 2 * spec["k"], bic=n2ll + spec["k"] * np.log(len(y)))


def boot_one(args):
    ct, seed = args
    rng = np.random.default_rng(seed)
    P = PIV[ct]
    idx = rng.integers(0, len(P), len(P))
    S = P.iloc[idx]
    y = S.mean(axis=0).reindex(DIST).values
    sd = S.std(axis=0, ddof=1).reindex(DIST).values
    nn = S.count().reindex(DIST).values
    se = sd / np.sqrt(np.maximum(nn, 1))
    ok = np.isfinite(y) & np.isfinite(se) & (se > 1e-6)
    if ok.sum() < 5:
        return []
    out = []
    for fam in FAMILIES:
        f = fit_family(DIST[ok], y[ok], se[ok], fam, n_starts=4, seed=seed)
        if f is None:
            continue
        row = dict(rep=seed, call_type=ct, model=fam, BIC=f["bic"])
        for thr in [0.3, 0.4, 0.5, 0.6, 0.7]:
            try:
                row[f"d{int(thr*100)}"] = float(FAMILIES[fam]["inv"](f["params"], thr))
            except Exception:
                row[f"d{int(thr*100)}"] = np.nan
        out.append(row)
    return out


def main():
    summ = pd.read_csv(RES / "p2_distance_summary.csv")
    params = pd.read_csv(RES / "p2_params.csv")
    lodo = pd.read_csv(RES / "p2_lodo.csv")
    fit = pd.read_csv(RES / "p2_fit_table.csv")

    main_models = {}
    comp_rows = []
    for ct in CALLS:
        l = lodo[lodo.call_type == ct].copy()
        f = fit[fit.call_type == ct].copy()
        m = l.merge(f[["model", "AIC", "BIC", "R2"]], on="model")
        best_lodo = m.sort_values("LODO_RMSE").iloc[0]
        best_aic = m.sort_values("AIC").iloc[0]
        for _, r in m.iterrows():
            comp_rows.append(dict(call_type=ct, model=r.model, AIC=r.AIC, BIC=r.BIC, R2=r.R2,
                                  LODO_RMSE=r.LODO_RMSE, LODO_MAE=r.LODO_MAE,
                                  delta_AIC=r.AIC - m.AIC.min(), delta_LODO=r.LODO_RMSE - m.LODO_RMSE.min(),
                                  selected_LODO=(r.model == best_lodo.model), selected_AIC=(r.model == best_aic.model)))
        main_models[ct] = dict(model=best_lodo.model, LODO_RMSE=float(best_lodo.LODO_RMSE),
                               AIC=float(best_lodo.AIC), AIC_best_model=best_aic.model, AIC_best=float(best_aic.AIC),
                               delta_AIC_vs_best=float(best_lodo.AIC - best_aic.AIC),
                               conflict=bool(best_lodo.model != best_aic.model))
    comp = pd.DataFrame(comp_rows)
    save_csv(comp, "p2_model_comparison.csv")
    print(comp.round(4).to_string(index=False))

    curve_rows, slope_rows = [], []
    grid = np.round(np.arange(0.30, 0.801, 0.01), 2)
    for ct in CALLS:
        for fam in FAMILIES:
            p = params[(params.call_type == ct) & (params.model == fam)]
            if len(p) == 0:
                continue
            pv = p[FAMILIES[fam]["names"]].values[0].astype(float)
            if not np.all(np.isfinite(pv)):
                continue
            for g in grid:
                try:
                    d = float(FAMILIES[fam]["inv"](pv, g))
                except Exception:
                    d = np.nan
                curve_rows.append(dict(call_type=ct, model=fam, threshold=float(g), distance=d))
            d30 = float(FAMILIES[fam]["inv"](pv, 0.30)); d70 = float(FAMILIES[fam]["inv"](pv, 0.70))
            slope_rows.append(dict(call_type=ct, model=fam, d30=d30, d70=d70, delta_d=d70 - d30,
                                   slope_m_per_0p01F=(d70 - d30) / 0.4 * 0.01,
                                   selected=(main_models[ct]["model"] == fam)))
    curves = pd.DataFrame(curve_rows)
    slopes = pd.DataFrame(slope_rows)
    save_csv(curves, "p2_threshold_curves.csv")
    save_csv(slopes, "p2_threshold_slopes.csv")
    print("\nSLOPES"); print(slopes.round(3).to_string(index=False))

    B = 500
    tasks = [(ct, 900000 + b * 7 + i) for b in range(B) for i, ct in enumerate(CALLS)]
    rows = []
    with ProcessPoolExecutor(max_workers=min(10, os.cpu_count() or 4)) as ex:
        for i, res in enumerate(ex.map(boot_one, tasks, chunksize=4)):
            rows.extend(res)
            if (i + 1) % 300 == 0:
                print("boot", i + 1, "/", len(tasks))
    boot = pd.DataFrame(rows)
    save_csv(boot, "p2_bootstrap_all.csv")

    ci_rows = []
    for ct in CALLS:
        sel = main_models[ct]["model"]
        sub = boot[(boot.call_type == ct) & (boot.model == sel)]
        for thr in ["d30", "d40", "d50", "d60", "d70"]:
            v = sub[thr].replace([np.inf, -np.inf], np.nan).dropna()
            ci_rows.append(dict(call_type=ct, model=sel, threshold=thr, median=float(v.median()),
                                lo=float(v.quantile(.025)), hi=float(v.quantile(.975)), n_boot=len(v)))
    ci = pd.DataFrame(ci_rows)
    save_csv(ci, "p2_threshold_ci_main.csv")
    print("\nMAIN THRESHOLD CI"); print(ci.round(2).to_string(index=False))

    sel_rows = []
    for ct in CALLS:
        sub = boot[boot.call_type == ct]
        g = sub.loc[sub.groupby("rep").BIC.idxmin()]
        vc = g.model.value_counts(normalize=True)
        for mm, share in vc.items():
            sel_rows.append(dict(call_type=ct, model=mm, share=float(share)))
    sel = pd.DataFrame(sel_rows)
    save_csv(sel, "p2_bootstrap_model_share.csv")
    print("\nBOOTSTRAP MODEL SHARE"); print(sel.round(3).to_string(index=False))

    hill_rows = []
    for ct in CALLS:
        p = params[(params.call_type == ct) & (params.model == "hill4")].iloc[0]
        h, se = float(p.h), float(p.se_h)
        hill_rows.append(dict(call_type=ct, h=h, se=se, lo=h - 1.96 * se, hi=h + 1.96 * se,
                              z_vs_2=(h - 2) / se, p_vs_2=float(2 * (1 - stats.norm.cdf(abs((h - 2) / se)))),
                              d50=float(p.d50), L=float(p.L), base=float(p.base)))
    hilldf = pd.DataFrame(hill_rows)
    save_csv(hilldf, "p2_hill_exponent.csv")
    print("\nHILL EXPONENT"); print(hilldf.round(3).to_string(index=False))

    res = json.loads((RES / "p2_results.json").read_text(encoding="utf-8"))
    phys = res["physical_summary"]
    sl = pd.read_csv(RES / "p2_physical_slopes.csv")
    for ct in CALLS:
        p = params[(params.call_type == ct) & (params.model == "hill4")].iloc[0]
        phys[ct]["hill_h"] = float(p.h); phys[ct]["hill_h_se"] = float(p.se_h)
        phys[ct]["hill_h_lo"] = float(p.h - 1.96 * p.se_h); phys[ct]["hill_h_hi"] = float(p.h + 1.96 * p.se_h)
        s = summ[summ.call_type == ct].set_index("distance")
        f4, f256 = float(s.loc[4, "mean"]), float(s.loc[256, "mean"])
        loss = -20 * np.log10(f256 / f4)
        sph = 20 * np.log10(256 / 4)
        atm = 0.005 * 252
        rough = float(phys[ct]["roughness_loss_dB"])
        phys[ct].update(dict(F_at_4m=f4, F_at_256m=f256, empirical_loss_4_to_256_dB=loss,
                             spherical_loss_4_to_256_dB=sph, atmospheric_loss_dB=atm, roughness_loss_dB=rough,
                             physical_total_dB=sph + atm + rough, observed_minus_physical_dB=loss - (sph + atm + rough),
                             physical_over_observed_ratio=(sph + atm + rough) / loss))
        q = sl[(sl.call_type == ct) & (sl.interval == "128-256")]
        phys[ct]["far_octave_dB_per_doubling"] = float(q.empirical_dB_per_doubling.iloc[0])
        phys[ct]["far_octave_ratio_to_spherical"] = float(q.ratio.iloc[0])
    res["physical_summary"] = phys
    res["main_model"] = main_models
    res["model_comparison"] = comp.round(6).to_dict("records")
    res["threshold_ci_main"] = ci.round(4).to_dict("records")
    res["threshold_slopes"] = slopes.round(5).to_dict("records")
    res["hill_exponent"] = hilldf.round(5).to_dict("records")
    save_json(res, "p2_results.json")
    print("\nPHYS"); print(json.dumps({k: {kk: round(vv, 3) for kk, vv in v.items() if isinstance(vv, (int, float))} for k, v in phys.items() if k != "assumptions"}, indent=1))
    print("P2 POST DONE")


if __name__ == "__main__":
    main()
