# -*- coding: utf-8 -*-
"""P2 supplement: hierarchical (partial-pooling) per-replicate curve model.

For every replicate (one recording row, seven distances) a four-parameter curve
is fitted (hill4 for flat/mod, logit4 for tv).  The distance at which the fitted
curve crosses F = 0.5 is the replicate-level d50.  Log d50 values are then
partially pooled with an empirical-Bayes normal prior N(mu, tau^2), where the
within-replicate standard error sigma_i comes from the Jacobian (delta method)
of the fitted curve, with a 50-draw residual bootstrap as fallback.

The same model is re-fitted seven times per call type with one distance held
out, and the predicted mean F at the held-out distance is compared with the
published marginal hill4/logit4 LODO values in results/p2_lodo.csv.
"""
import sys, os, json
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import least_squares, minimize_scalar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

DIST = np.array(common.DISTANCES, float)
CALLS = ["flat", "mod", "tv"]
MODEL = {"flat": "hill4", "mod": "hill4", "tv": "logit4"}
FALLBACK_P0 = {"flat": [0.83, 98.0, 1.9, 0.07],
               "mod": [0.81, 181.0, 2.3, 0.05],
               "tv": [0.75, 0.22, 134.0, 0.27]}
N_BOOT_SIGMA = 50
SEED = 20261127


# ----------------------------------------------------------------- curve families
def hill4(d, L, d50, h, base):
    return base + (L - base) / (1.0 + (d / d50) ** h)


def logit4(d, L, k, d0, base):
    return base + (L - base) / (1.0 + np.exp(np.clip(k * (d - d0), -50.0, 50.0)))


def fam_fun(fam, d, p):
    return hill4(d, *p) if fam == "hill4" else logit4(d, *p)


def bounds_of(fam):
    if fam == "hill4":
        return ([0.05, 0.5, 0.05, 0.0], [1.6, 1e4, 25.0, 0.95])
    return ([0.05, 1e-5, -1e3, 0.0], [1.6, 2.0, 1e4, 0.95])


def start_values(y, p0):
    """Three deterministic starts: population fit plus flatter/steeper variants."""
    ymax = float(np.nanmax(y)); ymin = float(np.nanmin(y))
    starts = [list(p0)]
    starts.append([min(max(ymax, 0.55), 1.3), p0[1], max(p0[2] * 0.5, 0.2),
                   max(min(ymin * 0.5, 0.3), 0.0)])
    starts.append([min(max(ymax, 0.55), 1.3) * 0.9, p0[1] * 1.5,
                   max(p0[2] * 2.0, 0.5), 0.0])
    return starts


def fit_curve(d, y, fam, p0, nstart=3, max_nfev=800):
    """Bounded multi-start least squares. Returns (sse, params, result) or None."""
    lo, hi = bounds_of(fam)
    best = None
    for q in start_values(y, p0)[:nstart]:
        try:
            res = least_squares(lambda p: fam_fun(fam, d, p) - y, q,
                                bounds=(lo, hi), max_nfev=max_nfev)
        except Exception:
            continue
        if not np.all(np.isfinite(res.fun)):
            continue
        sse = float(np.sum(res.fun ** 2))
        if best is None or sse < best[0]:
            best = (sse, res.x, res)
    return best


def d50_cross(fam, p):
    """Distance where fitted F(d) = 0.5, plus the gradient wrt p."""
    if fam == "hill4":
        L, dd, h, base = p
        if not (min(base, L) < 0.5 < max(base, L)) or h <= 0:
            return np.nan, None
        R = (L - 0.5) / (0.5 - base)
        q = R ** (1.0 / h)
        grad = np.array([dd / h * R ** (1.0 / h - 1.0) / (0.5 - base),
                         q,
                         -dd * q * np.log(R) / (h * h),
                         dd / h * R ** (1.0 / h - 1.0) * (L - 0.5) / (0.5 - base) ** 2])
        return float(dd * q), grad
    L, k, d0, base = p
    if not (min(base, L) < 0.5 < max(base, L)) or k <= 0:
        return np.nan, None
    R = (L - 0.5) / (0.5 - base)
    grad = np.array([1.0 / (k * (L - 0.5)), -np.log(R) / (k * k), 1.0,
                     1.0 / (k * (0.5 - base))])
    return float(d0 + np.log(R) / k), grad


def sigma_from_jacobian(fam, p, res, sse, m):
    """Delta-method SE of d50 from the least-squares Jacobian."""
    dd, grad = d50_cross(fam, p)
    if not np.isfinite(dd) or grad is None:
        return np.nan
    dof = max(m - 4, 1)
    cov = np.linalg.pinv(res.jac.T @ res.jac) * (sse / dof)
    var = float(grad @ cov @ grad)
    return float(np.sqrt(var)) if np.isfinite(var) and var >= 0 else np.nan


def sigma_from_bootstrap(d, y, fam, p0, p_fit, n_boot=N_BOOT_SIGMA, seed=SEED):
    """Residual bootstrap SE of log d50, used when the Jacobian fails."""
    yhat = fam_fun(fam, d, p_fit)
    resid = y - yhat
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        yb = yhat + rng.choice(resid, size=len(resid), replace=True)
        b = fit_curve(d, yb, fam, p_fit, nstart=1, max_nfev=500)
        if b is None:
            continue
        dd, _ = d50_cross(fam, b[1])
        if np.isfinite(dd) and dd > 0:
            vals.append(np.log(dd))
    if len(vals) < 10:
        return np.nan
    return float(np.std(vals, ddof=1))


# ----------------------------------------------------------------- empirical Bayes
def tau_dl(y, s):
    """DerSimonian-Laird moment estimator (reported as a cross-check)."""
    w = 1.0 / s ** 2
    mu = float(np.sum(w * y) / np.sum(w))
    q = float(np.sum(w * (y - mu) ** 2))
    df = len(y) - 1
    c = float(np.sum(w) - np.sum(w ** 2) / np.sum(w))
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    return mu, float(np.sqrt(tau2))


def tau_ml(y, s):
    """ML estimate of mu and tau in y_i ~ N(mu, tau^2 + s_i^2)."""
    def nll(logtau2):
        v = s ** 2 + np.exp(logtau2)
        w = 1.0 / v
        mu = np.sum(w * y) / np.sum(w)
        return 0.5 * np.sum(np.log(v) + (y - mu) ** 2 / v)
    res = minimize_scalar(nll, bounds=(np.log(1e-10), np.log(100.0)), method="bounded")
    tau2 = float(np.exp(res.x))
    v = s ** 2 + tau2
    w = 1.0 / v
    mu = float(np.sum(w * y) / np.sum(w))
    return mu, float(np.sqrt(tau2))


def qstats(v, prefix):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {f"{prefix}_n": 0}
    return {f"{prefix}_n": int(len(v)),
            f"{prefix}_median": float(np.median(v)),
            f"{prefix}_q1": float(np.quantile(v, 0.25)),
            f"{prefix}_q3": float(np.quantile(v, 0.75)),
            f"{prefix}_p05": float(np.quantile(v, 0.05)),
            f"{prefix}_p95": float(np.quantile(v, 0.95)),
            f"{prefix}_min": float(np.min(v)),
            f"{prefix}_max": float(np.max(v))}


# ----------------------------------------------------------------- fits / EB
def load_start_params():
    """Population-fit parameters from p2_results.json as per-replicate starts."""
    path = common.RES / "p2_results.json"
    out = dict(FALLBACK_P0)
    try:
        with open(path, "r", encoding="utf-8") as f:
            res = json.load(f)
        for rec in res["params"]:
            ct = rec["call_type"]
            if rec["model"] != MODEL[ct]:
                continue
            if MODEL[ct] == "hill4":
                p = [rec["L"], rec["d50"], rec["h"], rec["base"]]
            else:
                p = [rec["L"], rec["k"], rec["d0"], rec["base"]]
            if np.all(np.isfinite(p)):
                out[ct] = [float(x) for x in p]
    except Exception as exc:  # keep the documented fallbacks, never hide the reason
        print(f"[warn] could not read p2_results.json params ({exc}); using fallback starts")
    return out


def fit_all_replicates():
    w = common.composite_F()
    starts = load_start_params()
    rows, summaries = [], {}
    for ct in CALLS:
        fam = MODEL[ct]
        p0 = starts[ct]
        piv = (w[w.call_type == ct]
               .pivot_table(index="rep", columns="distance", values="F")
               .reindex(columns=DIST))
        recs = []
        for rep, row in piv.iterrows():
            y = row.values.astype(float)
            ok = np.isfinite(y)
            rec = dict(call_type=ct, model=fam, rep=int(rep), n_points=int(ok.sum()),
                       status="ok", L=np.nan, d50_param=np.nan, h=np.nan, k=np.nan,
                       d0=np.nan, base=np.nan, sse=np.nan, d50_raw=np.nan,
                       se_d50=np.nan, sigma_log=np.nan, weight=np.nan,
                       d50_shrunk=np.nan, log_d50=np.nan, log_d50_post=np.nan,
                       rank_raw=np.nan, rank_shrunk=np.nan)
            if ok.sum() < 5:
                rec["status"] = "insufficient_points"
                recs.append(rec)
                continue
            best = fit_curve(DIST[ok], y[ok], fam, p0)
            if best is None:
                rec["status"] = "fit_failed"
                recs.append(rec)
                continue
            sse, p, res = best
            rec.update(sse=float(sse), L=float(p[0]), base=float(p[3]))
            if fam == "hill4":
                rec.update(d50_param=float(p[1]), h=float(p[2]))
            else:
                rec.update(k=float(p[1]), d0=float(p[2]))
            dd, _ = d50_cross(fam, p)
            if not np.isfinite(dd) or dd <= 0:
                rec["status"] = "no_finite_d50"
                recs.append(rec)
                continue
            se = sigma_from_jacobian(fam, p, res, sse, int(ok.sum()))
            if not np.isfinite(se) or se <= 0:
                se = sigma_from_bootstrap(DIST[ok], y[ok], fam, p0, p)
            if not np.isfinite(se) or se <= 0:
                rec["status"] = "bad_sigma"
                recs.append(rec)
                continue
            rec.update(d50_raw=float(dd), se_d50=float(se), sigma_log=float(se / dd))
            recs.append(rec)

        df = pd.DataFrame(recs)
        used = df[df.status == "ok"].copy()
        summary = dict(model=fam,
                       n_total=int(len(df)),
                       n_insufficient_points=int((df.status == "insufficient_points").sum()),
                       n_fit_failed=int((df.status == "fit_failed").sum()),
                       n_no_finite_d50=int((df.status == "no_finite_d50").sum()),
                       n_bad_sigma=int((df.status == "bad_sigma").sum()),
                       n_used=int(len(used)))
        summary["n_no_finite_total"] = (summary["n_insufficient_points"] + summary["n_fit_failed"]
                                        + summary["n_no_finite_d50"] + summary["n_bad_sigma"])
        # strict: fitted curve never reaches F=0.5; total: all rows without any finite d50 estimate
        summary["share_no_finite_d50_pct"] = float(100.0 * summary["n_no_finite_d50"] / len(df))
        summary["share_no_estimate_pct"] = float(100.0 * summary["n_no_finite_total"] / len(df))

        if len(used) >= 5:
            yv = np.log(used.d50_raw.values.astype(float))
            sv = used.sigma_log.values.astype(float)
            good = np.isfinite(yv) & np.isfinite(sv) & (sv > 0)
            yv, sv = yv[good], sv[good]
            used = used.loc[good].copy()
            summary["n_used"] = int(len(used))
            mu_ml, tau_ml_ = tau_ml(yv, sv)
            mu_dl, tau_dl_ = tau_dl(yv, sv)
            tau2 = tau_ml_ ** 2
            b = tau2 / (tau2 + sv ** 2)
            yhat = mu_ml + b * (yv - mu_ml)
            used["weight"] = b
            used["log_d50"] = yv
            used["log_d50_post"] = yhat
            used["d50_shrunk"] = np.exp(yhat)
            used["rank_raw"] = used.d50_raw.rank(method="average")
            used["rank_shrunk"] = used.d50_shrunk.rank(method="average")
            rho, pval = stats.spearmanr(used.d50_raw, used.d50_shrunk)
            summary.update(
                mu_log=float(mu_ml), tau_log_ml=float(tau_ml_), tau_log_dl=float(tau_dl_),
                tau_ratio=float(np.exp(tau_ml_)),
                spearman_rho=float(rho), spearman_p=float(pval),
                max_rank_shift=int(np.max(np.abs(used.rank_raw - used.rank_shrunk))),
            )
            summary.update(qstats(used.sigma_log.values, "sigma_log"))
            summary.update(qstats(used.weight.values, "weight"))
            for label, col in [("d50_raw", "d50_raw"), ("d50_shrunk", "d50_shrunk")]:
                v = used[col].values.astype(float)
                summary[label] = dict(
                    n=int(len(v)), median=float(np.median(v)),
                    q1=float(np.quantile(v, 0.25)), q3=float(np.quantile(v, 0.75)),
                    mean=float(np.mean(v)), sd=float(np.std(v, ddof=1)),
                    p05=float(np.quantile(v, 0.05)), p95=float(np.quantile(v, 0.95)))
            summary["share_d50_above_256_pct"] = float(100.0 * np.mean(used.d50_raw > 256.0))
            summary["median_abs_log_change"] = float(np.median(np.abs(yhat - yv)))
            summary["median_pct_change"] = float(100.0 * np.median(used.d50_shrunk / used.d50_raw - 1.0))
            # write posterior columns back to the full per-replicate frame (all rows kept)
            for col in ["weight", "log_d50", "log_d50_post", "d50_shrunk", "rank_raw", "rank_shrunk"]:
                df.loc[used.index, col] = used[col].values
        else:
            summary["error"] = "fewer than five usable replicates"
        summaries[ct] = summary
        rows.extend(df.to_dict("records"))
        print(f"[{ct}] {summary}", flush=True)
    return pd.DataFrame(rows), summaries


# ----------------------------------------------------------------- LODO
def lodo_one(ct):
    fam = MODEL[ct]
    p0 = load_start_params()[ct]
    w = common.composite_F()
    piv = (w[w.call_type == ct]
           .pivot_table(index="rep", columns="distance", values="F")
           .reindex(columns=DIST))
    folds = []
    for k, dk in enumerate(DIST):
        recs = []
        for rep, row in piv.iterrows():
            y = row.values.astype(float)
            if not np.isfinite(y[k]):
                continue
            ok = np.isfinite(y)
            ok[k] = False
            if ok.sum() < 5:
                continue
            best = fit_curve(DIST[ok], y[ok], fam, p0)
            if best is None:
                continue
            sse, p, res = best
            dd, _ = d50_cross(fam, p)
            if not np.isfinite(dd) or dd <= 0:
                continue
            se = sigma_from_jacobian(fam, p, res, sse, int(ok.sum()))
            if not np.isfinite(se) or se <= 0:
                se = sigma_from_bootstrap(DIST[ok], y[ok], fam, p0, p)
            if not np.isfinite(se) or se <= 0:
                continue
            recs.append(dict(rep=rep, obs=float(y[k]), p=p, d50=float(dd),
                             sigma_log=float(se / dd)))
        if len(recs) < 10:
            folds.append(dict(distance=float(dk), n=len(recs), status="too_few"))
            continue
        yv = np.log(np.array([r["d50"] for r in recs]))
        sv = np.array([r["sigma_log"] for r in recs])
        mu, tau = tau_ml(yv, sv)
        pred_raw, pred_shr = [], []
        for i, r in enumerate(recs):
            pred_raw.append(float(fam_fun(fam, np.array([dk]), r["p"])[0]))
            b = tau ** 2 / (tau ** 2 + r["sigma_log"] ** 2)
            dd_s = float(np.exp(mu + b * (yv[i] - mu)))
            p = r["p"].copy()
            L, base = p[0], p[3]
            if fam == "hill4":
                p[1] = dd_s * ((L - 0.5) / (0.5 - base)) ** (-1.0 / p[2])
            else:
                p[2] = dd_s - np.log((L - 0.5) / (0.5 - base)) / p[1]
            pred_shr.append(float(fam_fun(fam, np.array([dk]), p)[0]))
        folds.append(dict(distance=float(dk), n=len(recs), status="ok",
                          obs_mean=float(np.mean([r["obs"] for r in recs])),
                          pred_hier=float(np.mean(pred_shr)),
                          pred_raw_rep=float(np.mean(pred_raw)),
                          mu_log=float(mu), tau_log=float(tau)))
    okf = [f for f in folds if f["status"] == "ok"]
    out = dict(model=fam, n_folds=len(okf), folds=folds)
    for key in ["pred_hier", "pred_raw_rep"]:
        if okf:
            err = np.array([f[key] - f["obs_mean"] for f in okf])
            out[f"rmse_{key.replace('pred_', '')}"] = float(np.sqrt(np.mean(err ** 2)))
            out[f"mae_{key.replace('pred_', '')}"] = float(np.mean(np.abs(err)))
            ep = [f for f in okf if f["distance"] in (DIST[0], DIST[-1])]
            out[f"rmse_endpoints_{key.replace('pred_', '')}"] = float(
                np.sqrt(np.mean([(f[key] - f["obs_mean"]) ** 2 for f in ep])))
    return out


def load_marginal_lodo():
    df = pd.read_csv(common.RES / "p2_lodo.csv")
    out = {}
    for ct in CALLS:
        s = df[(df.call_type == ct) & (df.model == MODEL[ct])]
        if len(s):
            r = s.iloc[0]
            out[ct] = dict(model=MODEL[ct], rmse=float(r.LODO_RMSE),
                           mae=float(r.LODO_MAE),
                           rmse_endpoints=float(r.LODO_RMSE_endpoints),
                           n_folds=int(r.n_folds), source="results/p2_lodo.csv")
    return out


# ----------------------------------------------------------------- main
def main():
    rows, summaries = fit_all_replicates()
    common.save_csv(rows, "p2_hier_individual.csv")

    marginal = load_marginal_lodo()
    lodo = {}
    for ct in CALLS:
        r = lodo_one(ct)
        m = marginal.get(ct)
        if m and "rmse_hier" in r and "rmse_raw_rep" in r:
            r["marginal"] = m
            r["delta_hier_minus_marginal"] = float(r["rmse_hier"] - m["rmse"])
            r["ratio_hier_over_marginal"] = float(r["rmse_hier"] / m["rmse"])
            r["delta_raw_rep_minus_marginal"] = float(r["rmse_raw_rep"] - m["rmse"])
        lodo[ct] = r
        print(f"[LODO {ct}] { {k: v for k, v in r.items() if k != 'folds'} }", flush=True)

    best_calls = [ct for ct in CALLS
                  if "delta_hier_minus_marginal" in lodo[ct] and lodo[ct]["delta_hier_minus_marginal"] < 0]
    worst_calls = [ct for ct in CALLS
                   if "delta_hier_minus_marginal" in lodo[ct] and lodo[ct]["delta_hier_minus_marginal"] >= 0]

    hi = [lodo[ct]["rmse_hier"] for ct in CALLS if "rmse_hier" in lodo[ct]]
    mi = [lodo[ct]["marginal"]["rmse"] for ct in CALLS if "marginal" in lodo[ct]]
    headline = {
        "tau_log": {ct: summaries[ct].get("tau_log_ml") for ct in CALLS},
        "d50_median_shrunk": {ct: summaries[ct].get("d50_shrunk", {}).get("median") for ct in CALLS},
        "share_no_finite_d50_pct": {ct: summaries[ct].get("share_no_finite_d50_pct") for ct in CALLS},
        "lodo_rmse_hier": {ct: lodo[ct].get("rmse_hier") for ct in CALLS},
        "lodo_rmse_marginal": {ct: lodo[ct].get("marginal", {}).get("rmse") for ct in CALLS},
        "lodo_hier_better_calls": best_calls,
        "lodo_hier_worse_calls": worst_calls,
        "lodo_rmse_mean_hier_vs_marginal": [float(np.mean(hi)) if hi else None,
                                             float(np.mean(mi)) if mi else None],
    }
    headline["share_no_finite_d50_pct"]["all"] = float(
        100.0 * sum(summaries[ct]["n_no_finite_d50"] for ct in CALLS) /
        sum(summaries[ct]["n_total"] for ct in CALLS))

    out = dict(
        method=dict(
            curve={"flat": "hill4", "mod": "hill4", "tv": "logit4"},
            d50="solution of fitted F(d)=0.5; replicates whose fitted curve never reaches 0.5 have no finite d50",
            sigma="Jacobian delta-method SE of d50 divided by d50 (log scale); 50-draw residual bootstrap fallback",
            prior="log(d50) ~ N(mu, tau^2); mu,tau by maximum likelihood (DerSimonian-Laird reported as cross-check)",
            shrinkage="posterior weight B_i = tau^2/(tau^2+sigma_i^2); d50_shrunk = exp(mu + B_i(log d50_i - mu))",
            lodo="7-fold leave-one-distance-out; per replicate curve fitted on six distances, d50 shrunk, predicted mean F compared with observed mean on the same replicate subset",
        ),
        calls=summaries,
        lodo=lodo,
        headline=headline,
        n_total=int(len(rows)),
        generated_by="code/35_hier.py",
    )
    common.save_json(out, "p2_hier.json")

    # ------------------------------------------------------------- report
    def fmt(x, nd=2):
        return "NA" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"

    def sgn(x, nd=4):
        return "NA" if x is None or not np.isfinite(x) else f"{x:+.{nd}f}"

    def iqr(d):
        return f"{fmt(d['median'],1)} [{fmt(d['q1'],1)}, {fmt(d['q3'],1)}]"

    lines = []
    lines.append("# P2 分层（部分池化）曲线模型报告")
    lines.append("")
    lines.append("- 做了什么：对 3 种叫声共 %d 条 replicate 逐条拟合 4 参数曲线（flat/mod 用 hill4、tv 用 logit4），"
                 "对 log d50 做经验贝叶斯收缩（σ_i 由 Jacobian delta 法给出），并做 7 折留一距离交叉验证。" % len(rows))
    parts = []
    for ct in CALLS:
        s = summaries[ct]
        parts.append(f"{ct} {s['n_total']} 条中距离点不足 {s['n_insufficient_points']}、拟合失败 {s['n_fit_failed']}、"
                     f"曲线不降过 0.5 的 {s['n_no_finite_d50']}、可用 {s['n_used']}")
    lines.append("- 数据可用性：" + "；".join(parts) + "。")
    lines.append("- 组间 SD：τ（对数尺度）= " + " / ".join(fmt(summaries[ct]["tau_log_ml"], 3) for ct in CALLS)
                 + "；后验权重中位数（IQR）= " + " / ".join(
                     f"{fmt(summaries[ct]['weight_median'],2)}（{fmt(summaries[ct]['weight_q1'],2)}–{fmt(summaries[ct]['weight_q3'],2)}）"
                     for ct in CALLS) + "。")
    lines.append("- 收缩前后 d50 中位/IQR（m）：" + "；".join(
        f"{ct} {iqr(summaries[ct]['d50_raw'])} → {iqr(summaries[ct]['d50_shrunk'])}" for ct in CALLS) + "。")
    lines.append("- 排序：Spearman ρ = " + " / ".join(fmt(summaries[ct]["spearman_rho"], 3) for ct in CALLS)
                 + f"，最大名次变动 " + " / ".join(str(summaries[ct]["max_rank_shift"]) for ct in CALLS) + " 位。")
    lines.append("- 无有限 d50（拟合曲线从未降到 0.5）：%s；合计 %d/%d = %.1f%%。" % (
        " / ".join(f"{ct} {summaries[ct]['n_no_finite_d50']}/{summaries[ct]['n_total']}（{fmt(summaries[ct]['share_no_finite_d50_pct'],1)}%）" for ct in CALLS),
        sum(summaries[ct]["n_no_finite_d50"] for ct in CALLS), len(rows),
        headline["share_no_finite_d50_pct"]["all"]))
    lodo_bits = []
    for ct in CALLS:
        r = lodo[ct]
        lodo_bits.append(f"{ct} {fmt(r['rmse_hier'],4)} vs {fmt(r['marginal']['rmse'],4)}")
    lines.append("- LODO RMSE（分层 vs 边际）：" + "；".join(lodo_bits) + "。")
    raw_bits = []
    for ct in CALLS:
        r = lodo[ct]
        raw_bits.append(f"{ct} {fmt(r['rmse_raw_rep'],4)} vs {fmt(r['marginal']['rmse'],4)}")
    lines.append("- LODO 对照（不收缩逐条曲线 vs 边际）：" + "；".join(raw_bits) + "。")
    lines.append("- 结论：收缩后的分层模型整体劣于边际（三叫声平均 RMSE %s vs %s）：flat %s、mod %s，"
                 "tv 基本持平（%s，相对差 %s%%）；不收缩的逐条曲线在 mod/tv 反而优于边际，说明主要损失来自把 d50 向组均值收缩、抹掉了个体差异，"
                 "而 flat 上则是逐条 4 参数曲线本身在 6 个训练距离上不稳定。" % (
                     fmt(headline["lodo_rmse_mean_hier_vs_marginal"][0], 4),
                     fmt(headline["lodo_rmse_mean_hier_vs_marginal"][1], 4),
                     sgn(lodo["flat"]["delta_hier_minus_marginal"]), sgn(lodo["mod"]["delta_hier_minus_marginal"]),
                     sgn(lodo["tv"]["delta_hier_minus_marginal"]),
                     fmt(100.0 * (lodo["tv"]["ratio_hier_over_marginal"] - 1.0), 2)))
    lines.append("- 论文写法建议：把分层模型写成个体异质性的描述性分析（τ、收缩幅度、无有限 d50 比例），"
                 "预测主表仍用边际 hill4/logit4；LODO 表并列两种结果并如实说明分层在 flat/mod 更差、tv 仅持平，不要用平均值掩盖差异。")
    report = "\n".join(lines) + "\n"
    path = common.RES / "hier_report.md"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(report)
    print(f"[saved] {path}")
    print("\n=== HEADLINE ===")
    print(json.dumps(headline, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
