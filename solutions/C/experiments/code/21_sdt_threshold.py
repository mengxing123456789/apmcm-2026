"""
21_sdt_threshold.py — Direction 2: give P2's fidelity thresholds a signal-detection anchor.

Three quantities, all estimated from Data03-11 (9 degradation tables, 7 distances,
300 replicates each) with NO free threshold:

  (A) Identification ROC / d'_ident  — "can the receiver tell WHICH call type this is?"
      Ideal observer = LDA on the 3-channel correlation vector (spectrogram, spectrum,
      envelope), 5-fold stratified CV out-of-fold decision scores, AUC per
      (call_type, distance), d' = sqrt(2) * Phi^-1(AUC).

  (B) Chance criterion F*(d) — equal-error point of the two empirical F distributions
      (signal = true call type at distance d; noise = the other two call types at the
      same distance). This replaces the arbitrary 0.3/0.5/0.7 ladder with a criterion
      derived from the data's own overlap.

  (C) Fidelity discriminability d'_fid(F, d) = atanh(F) / sigma_z(d), where sigma_z(d)
      is the between-replicate sd of Fisher-z(F) at distance d. This asks: how much
      evidence does a given F value carry against the null of zero fidelity, AT THAT
      DISTANCE. If d' is not constant along a fixed-F contour, that fixed F is not a
      constant-evidence criterion.

Outputs (new files only):
  results/p21_sdt.json
  results/p21_dprime_ident.csv
  results/p21_sigma_z.csv
  results/p21_fcrit.csv
  results/p21_anchors.csv

Sample sizes are reported everywhere: n per (call_type, distance) cell is 190-300
replicates; the LDA uses 650-900 rows per distance across the three types.
"""
from __future__ import annotations

import sys
import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, roc_curve

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import common as C

RNG = np.random.default_rng(20261126)
METRICS = ["spectrogram", "spectrum", "envelope"]
N_BOOT = 400
F_REF = [0.30, 0.50, 0.70]


def dz(auc: float) -> float:
    """d' from AUC under the equal-variance Gaussian model."""
    auc = float(np.clip(auc, 1e-6, 1 - 1e-6))
    return float(np.sqrt(2.0) * norm.ppf(auc))


def auc_ci(y, score, n_boot=N_BOOT, seed=20261126):
    """Bootstrap CI for AUC (resample observations)."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    score = np.asarray(score)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    out = []
    for _ in range(n_boot):
        pi = rng.choice(pos, len(pos), replace=True)
        ni = rng.choice(neg, len(neg), replace=True)
        idx = np.concatenate([pi, ni])
        yy = y[idx]
        ss = score[idx]
        if yy.min() == yy.max():
            continue
        out.append(roc_auc_score(yy, ss))
    out = np.asarray(out)
    return (float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), len(out))


def equal_error_threshold(signal, noise):
    """Criterion c at which P(signal >= c) == P(noise >= c) (equal error rate point).

    Returns (c, eep, auc) where eep is the common tail probability.
    Uses the empirical ROC of noise-vs-signal.
    """
    signal = np.asarray(signal, float)
    noise = np.asarray(noise, float)
    y = np.concatenate([np.ones(len(signal)), np.zeros(len(noise))])
    s = np.concatenate([signal, noise])
    fpr, tpr, thr = roc_curve(y, s)
    # equal-error: minimise |tpr - (1 - fpr)|
    gap = np.abs(tpr - (1.0 - fpr))
    k = int(np.argmin(gap))
    auc = roc_auc_score(y, s)
    return float(thr[k]), float(1.0 - fpr[k]), float(auc)


def main():
    long = C.load_corr_long()
    wide = (
        long.pivot_table(index=["call_type", "distance", "rep"], columns="metric", values="corr")
        .reset_index()
    )
    # composite F per (call_type, distance, rep) — same definition as P2
    Fdf = C.composite_F(long)

    out = {"meta": {"n_cells": int(len(wide)), "distances": list(C.DISTANCES),
                    "n_boot_auc": N_BOOT, "seed": 20261126,
                    "source": "Data03-11 via common.load_corr_long / composite_F"}}

    # ------------------------------------------------------------------ (A) ident ROC
    rows_a = []
    for d, sub in wide.groupby("distance"):
        sub = sub.dropna(subset=METRICS)
        X = np.asarray(sub[METRICS].to_numpy(dtype=float))
        y3 = np.asarray(sub["call_type"].tolist())
        for ct in C.CALL_ORDER:
            yb = (y3 == ct).astype(int)
            if yb.min() == yb.max():
                continue
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261126)
            sc = np.zeros(len(yb), float)
            for tr, te in skf.split(X, yb):
                m = LDA(solver="svd").fit(X[tr], yb[tr])
                sc[te] = m.decision_function(X[te])
            auc = float(roc_auc_score(yb, sc))
            lo, hi, nb = auc_ci(yb, sc)
            rows_a.append(dict(call_type=ct, distance=int(d), n=len(yb), n_pos=int(yb.sum()),
                               auc=auc, auc_lo=lo, auc_hi=hi, n_boot=nb,
                               d_ident=dz(auc), d_ident_lo=dz(lo), d_ident_hi=dz(hi)))
    A = pd.DataFrame(rows_a).sort_values(["call_type", "distance"])
    C.save_csv(A, "p21_dprime_ident.csv")
    out["A_ident"] = A.to_dict("records")

    # ------------------------------------------------------- (B) sigma_z(d) of composite F
    rows_b = []
    for (ct, d), sub in Fdf.groupby(["call_type", "distance"]):
        f = np.asarray(sub["F"].dropna(), float)
        f = np.clip(f, -0.999999, 0.999999)
        z = np.arctanh(f)
        rows_b.append(dict(call_type=ct, distance=int(d), n=len(z),
                           mean_F=float(np.mean(f)), mean_z=float(np.mean(z)),
                           sd_z=float(np.std(z, ddof=1))))
    B = pd.DataFrame(rows_b).sort_values(["call_type", "distance"])
    C.save_csv(B, "p21_sigma_z.csv")
    out["B_sigma_z"] = B.to_dict("records")

    # ------------------------------------------------- (C) chance criterion F*(d)
    rows_c = []
    for d in C.DISTANCES:
        sub = Fdf[Fdf["distance"] == d]
        for ct in C.CALL_ORDER:
            sig = np.asarray(sub.loc[sub["call_type"] == ct, "F"].dropna(), float)
            noi = np.asarray(sub.loc[sub["call_type"] != ct, "F"].dropna(), float)
            if len(sig) < 20 or len(noi) < 20:
                continue
            c, eep, auc = equal_error_threshold(sig, noi)
            rows_c.append(dict(call_type=ct, distance=int(d),
                               n_signal=len(sig), n_noise=len(noi),
                               Fcrit=c, eep=eep, auc=auc, d_prime=dz(auc)))
    Cf = pd.DataFrame(rows_c).sort_values(["call_type", "distance"])
    C.save_csv(Cf, "p21_fcrit.csv")
    out["C_fcrit"] = Cf.to_dict("records")

    # ------------------------------------- (D) d'_fid implied by a fixed F, per distance
    rows_d = []
    for _, r in B.iterrows():
        rec = dict(call_type=r["call_type"], distance=int(r["distance"]), n=int(r["n"]),
                   sd_z=r["sd_z"])
        for F in F_REF:
            rec[f"d_fid_F{int(F*100)}"] = float(np.arctanh(F) / r["sd_z"])
        # also the model-implied fidelity at this distance
        rows_d.append(rec)
    D = pd.DataFrame(rows_d).sort_values(["call_type", "distance"])

    # model-implied F(d) from the P2 selected models (read fitted params, do not refit)
    params = pd.read_csv(C.RES / "p2_params.csv")
    sel = {"flat": "hill4", "mod": "hill4", "tv": "logit4"}

    def F_model(ct, d):
        row = params[(params["call_type"] == ct) & (params["model"] == sel[ct])].iloc[0]
        if sel[ct] == "hill4":
            return float(C.hill4(d, row["L"], row["d50"], row["h"], row["base"]))
        return float(C.logit4(d, row["L"], row["k"], row["d0"], row["base"]))

    D["F_model"] = [F_model(r["call_type"], r["distance"]) for _, r in D.iterrows()]
    D["d_fid_model"] = [float(np.arctanh(np.clip(r["F_model"], -0.999999, 0.999999)) / r["sd_z"])
                        for _, r in D.iterrows()]
    # crossing of F*(d) by the model curve
    fcrit_map = {(r["call_type"], int(r["distance"])): r["Fcrit"] for _, r in Cf.iterrows()}
    D["Fcrit"] = [fcrit_map.get((r["call_type"], int(r["distance"])), np.nan) for _, r in D.iterrows()]
    D["F_minus_Fcrit"] = D["F_model"] - D["Fcrit"]
    C.save_csv(D, "p21_anchors.csv")
    out["D_anchors"] = D.to_dict("records")

    # --------------------------- (E) distances at d'=1 and d'=2 on the FIDELITY axis
    # d'_fid(F_model(d), d) is not monotone in d because sd_z shrinks; we report where it
    # crosses 1 and 2 by linear interpolation on the 7 measured distances, and flag
    # "not crossed" honestly.
    anchors = {}
    for ct in C.CALL_ORDER:
        sub = D[D["call_type"] == ct].sort_values("distance")
        dvec = sub["distance"].to_numpy(float)
        dpr = sub["d_fid_model"].to_numpy(float)
        rec = {"d_prime_by_distance": dict(zip(dvec.astype(int).tolist(),
                                               np.round(dpr, 4).tolist()))}
        for k in (1.0, 2.0):
            cr = []
            for i in range(len(dvec) - 1):
                a, b = dpr[i] - k, dpr[i + 1] - k
                if a == 0:
                    cr.append(float(dvec[i]))
                elif a * b < 0:
                    cr.append(float(dvec[i] + (dvec[i + 1] - dvec[i]) * (-a) / (b - a)))
            rec[f"crossings_d_prime_{int(k)}"] = cr
            rec[f"crossed_{int(k)}"] = bool(len(cr) > 0)
        # chance-criterion crossing on the F axis
        dd = sub["F_minus_Fcrit"].to_numpy(float)
        cr = []
        for i in range(len(dvec) - 1):
            a, b = dd[i], dd[i + 1]
            if a == 0:
                cr.append(float(dvec[i]))
            elif a * b < 0:
                cr.append(float(dvec[i] + (dvec[i + 1] - dvec[i]) * (-a) / (b - a)))
        rec["crossings_Fcrit"] = cr
        rec["crossed_Fcrit"] = bool(len(cr) > 0)
        # identification d' monotonicity check
        ai = A[A["call_type"] == ct].sort_values("distance")
        rec["d_ident_range"] = [float(ai["d_ident"].min()), float(ai["d_ident"].max())]
        rec["d_ident_by_distance"] = dict(zip(ai["distance"].astype(int).tolist(),
                                              np.round(ai["d_ident"].to_numpy(), 4).tolist()))
        anchors[ct] = rec
    out["E_anchors"] = anchors

    # ------------- (G) fit the chance criterion F*(d) itself and solve F_model = F*_fit
    # This yields a single "chance-anchored fidelity distance" per call type, directly
    # comparable to P2's d50 — but with a criterion derived from the data rather than 0.5.
    from scipy.optimize import curve_fit

    def fit_one(fam, d, r):
        if fam == "hill4":
            f = lambda x, L, d50, h, base: C.hill4(x, L, d50, h, base)
            starts = [[1.0, 50, 1.5, 0.05], [0.9, 100, 2.5, 0.0], [0.85, 30, 1.0, 0.2]]
            lo, hi = [0.2, 1, 0.2, -0.5], [2.0, 800, 12, 0.9]
        else:
            f = lambda x, L, k, d0, base: C.logit4(x, L, k, d0, base)
            starts = [[1.0, 0.02, 80, 0.1], [0.9, 0.05, 120, 0.05], [1.1, 0.01, 50, 0.2]]
            lo, hi = [0.2, 1e-4, -400, -0.5], [2.0, 2.0, 800, 0.9]
        best = None
        for s in starts:
            s = list(np.clip(s, lo, hi))
            try:
                p, _ = curve_fit(f, d, r, p0=s, bounds=(lo, hi), maxfev=20000)
            except Exception:
                continue
            rmse = float(np.sqrt(np.mean((f(d, *p) - r) ** 2)))
            if best is None or rmse < best[0]:
                best = (rmse, p, fam)
        return best

    rows_g = []
    for ct in C.CALL_ORDER:
        sub = Cf[Cf["call_type"] == ct].sort_values("distance")
        d = sub["distance"].to_numpy(float)
        r = sub["Fcrit"].to_numpy(float)
        cands = [x for x in (fit_one("hill4", d, r), fit_one("logit4", d, r)) if x is not None]
        if not cands:
            rows_g.append(dict(call_type=ct, status="NOT-RUN: no family converged"))
            continue
        rmse, p, fam = min(cands, key=lambda x: x[0])
        rec = dict(call_type=ct, family=fam, rmse=rmse, params=[float(v) for v in p],
                   Fcrit_fit_by_distance={int(dd): float(
                       C.hill4(dd, *p) if fam == "hill4" else C.logit4(dd, *p))
                       for dd in C.DISTANCES})
        # solve F_model(d) = Fcrit_fit(d) on a fine grid
        grid = np.linspace(4, 400, 3961)
        g = np.array([(C.hill4(x, *p) if fam == "hill4" else C.logit4(x, *p)) - F_model(ct, x)
                      for x in grid])
        cr = []
        for i in range(len(grid) - 1):
            if g[i] == 0:
                cr.append(float(grid[i]))
            elif g[i] * g[i + 1] < 0:
                cr.append(float(grid[i] + (grid[i + 1] - grid[i]) * (-g[i]) / (g[i + 1] - g[i])))
        rec["chance_anchored_distance"] = cr
        rec["n_crossings"] = len(cr)
        rows_g.append(rec)
    out["G_chance_anchored"] = rows_g

    # ------- (H) constant-evidence SDT criterion: F_thr(d) = tanh(d' * sigma_z(d))
    # sigma_z(d) is the measured between-replicate sd of Fisher-z(F) at distance d, so
    # this criterion asks for a FIXED number of noise standard deviations of evidence.
    # No arbitrary constant enters except d' itself. Crossing of F_model(d) with F_thr(d)
    # is the SDT-anchored fidelity distance.
    rows_h = []
    for ct in C.CALL_ORDER:
        sub = B[B["call_type"] == ct].sort_values("distance")
        sd = sub["sd_z"].to_numpy(float)
        dvec = sub["distance"].to_numpy(float)
        rec = dict(call_type=ct, n_per_distance=dict(zip(dvec.astype(int).tolist(),
                                                         sub["n"].astype(int).tolist())),
                   sd_z_by_distance=dict(zip(dvec.astype(int).tolist(), np.round(sd, 5).tolist())))
        for k in (1.0, 2.0):
            thr = np.tanh(k * sd)
            rec[f"F_thr_d_prime_{int(k)}"] = dict(zip(dvec.astype(int).tolist(), np.round(thr, 5).tolist()))
            grid = np.linspace(4, 400, 3961)
            # interpolate sd_z on log-distance for a smooth threshold curve
            sd_grid = np.interp(grid, dvec, sd)
            thr_grid = np.tanh(k * sd_grid)
            g = np.array([F_model(ct, x) for x in grid]) - thr_grid
            cr = []
            for i in range(len(grid) - 1):
                if g[i] == 0:
                    cr.append(float(grid[i]))
                elif g[i] * g[i + 1] < 0:
                    cr.append(float(grid[i] + (grid[i + 1] - grid[i]) * (-g[i]) / (g[i + 1] - g[i])))
            rec[f"sdt_distance_d_prime_{int(k)}"] = cr
            rec[f"sdt_crossed_{int(k)}"] = bool(len(cr) > 0)
        rows_h.append(rec)
    out["H_sdt_constant_evidence"] = rows_h

    # ---- (I) calibration of P2's fitted curve against the independent chance criterion,
    # plus formal monotonicity tests for both d'_ident and d'_fid (needed to decide whether
    # ANY d'-anchor can be inverted into a distance).
    from scipy.stats import spearmanr, mannwhitneyu
    rows_i = []
    for ct in C.CALL_ORDER:
        sub = D[D["call_type"] == ct].sort_values("distance")
        d = sub["distance"].to_numpy(float)
        fm = sub["F_model"].to_numpy(float)
        fc = sub["Fcrit"].to_numpy(float)
        near = d <= 32
        rec = dict(call_type=ct,
                   max_abs_dev_near_field_4_32m=float(np.max(np.abs(fm[near] - fc[near]))),
                   mean_signed_dev_near_field=float(np.mean(fm[near] - fc[near])),
                   max_abs_dev_all=float(np.max(np.abs(fm - fc))),
                   F_model_by_distance=dict(zip(d.astype(int).tolist(), np.round(fm, 4).tolist())),
                   Fcrit_by_distance=dict(zip(d.astype(int).tolist(), np.round(fc, 4).tolist())))
        # last crossing on the empirical table (use the final sign change, most conservative)
        sgn = np.sign(fm - fc)
        cross = []
        for i in range(len(d) - 1):
            if sgn[i] != sgn[i + 1]:
                a, b = fm[i] - fc[i], fm[i + 1] - fc[i + 1]
                cross.append(float(d[i] + (d[i + 1] - d[i]) * (-a) / (b - a)))
        rec["empirical_crossings"] = cross
        rec["last_crossing"] = cross[-1] if cross else None
        # monotonicity of identification d'
        ai = A[A["call_type"] == ct].sort_values("distance")
        rho, p = spearmanr(ai["distance"].to_numpy(float), ai["d_ident"].to_numpy(float))
        rec["d_ident_spearman_rho_vs_distance"] = float(rho)
        rec["d_ident_spearman_p"] = float(p)
        rec["d_ident_monotone_decreasing"] = bool(rho < 0 and p < 0.05)
        rec["d_ident_monotone_increasing"] = bool(rho > 0 and p < 0.05)
        # near field vs far field identification
        near_v = ai.loc[ai["distance"] <= 32, "d_ident"].to_numpy(float)
        far_v = ai.loc[ai["distance"] >= 64, "d_ident"].to_numpy(float)
        u, pu = mannwhitneyu(far_v, near_v, alternative="two-sided")
        rec["d_ident_near_median"] = float(np.median(near_v))
        rec["d_ident_far_median"] = float(np.median(far_v))
        rec["d_ident_near_vs_far_mwu_p"] = float(pu)
        rows_i.append(rec)
    out["I_calibration_and_monotonicity"] = rows_i

    # ---- (J) is composite F even a valid discriminator? AUC>0.5 mask per (type,distance),
    # and the identification horizon computed ONLY over cells where F actually separates
    # the true type from the other two. This is the honest version of the F* criterion.
    rows_j = []
    for ct in C.CALL_ORDER:
        sub = Cf[Cf["call_type"] == ct].sort_values("distance")
        d = sub["distance"].to_numpy(float)
        auc = sub["auc"].to_numpy(float)
        valid = auc > 0.5
        rec = dict(call_type=ct,
                   auc_by_distance=dict(zip(d.astype(int).tolist(), np.round(auc, 4).tolist())),
                   valid_by_distance=dict(zip(d.astype(int).tolist(), valid.tolist())),
                   n_valid=int(valid.sum()), n_cells=int(len(d)),
                   auc_min=float(auc.min()), auc_max=float(auc.max()))
        # F is "the call is more faithful than other types" only where AUC>0.5
        if valid.any():
            dv, av = d[valid], auc[valid]
            rec["valid_distances"] = dv.astype(int).tolist()
            rec["valid_auc_range"] = [float(av.min()), float(av.max())]
            rec["identification_horizon_m"] = float(dv.max()) if len(dv) < len(d) else None
            rec["horizon_note"] = ("F separates the true type up to the largest measured "
                                   "distance; no horizon within 4-256 m"
                                   if len(dv) == len(d) else
                                   "F stops separating beyond this distance")
        else:
            rec["valid_distances"] = []
            rec["identification_horizon_m"] = None
            rec["horizon_note"] = "F never separates this type (AUC<=0.5 at every distance)"
        rows_j.append(rec)
    out["J_f_validity"] = rows_j

    # ------------------- (F) comparison against the P2 F=0.5 / 0.3 / 0.7 threshold distances
    p2 = pd.read_csv(C.RES / "p2_thresholds.csv")
    p2 = p2[p2["best"] == True] if "best" in p2.columns else p2
    cmp_rows = []
    for ct in C.CALL_ORDER:
        row = p2[p2["call_type"] == ct].iloc[0]
        cmp_rows.append(dict(call_type=ct, model=sel[ct],
                             p2_d30=float(row["d30"]), p2_d50=float(row["d50"]),
                             p2_d70=float(row["d70"]),
                             d_prime_at_p2_d50=float(np.arctanh(0.5) /
                                                     D[(D["call_type"] == ct)]["sd_z"].mean())))
    out["F_vs_p2"] = cmp_rows
    C.save_json(out, "p21_sdt.json")

    # ---------------------------------------------------------------- console summary
    print("=" * 78)
    print("A. IDENTIFICATION d' (ideal observer = LDA on 3-channel correlation vector)")
    print(A.pivot(index="distance", columns="call_type", values="d_ident").round(3).to_string())
    print("\n   AUC:")
    print(A.pivot(index="distance", columns="call_type", values="auc").round(3).to_string())
    print("\nB. sigma_z of composite F (between-replicate, Fisher-z scale)")
    print(B.pivot(index="distance", columns="call_type", values="sd_z").round(4).to_string())
    print("\nC. Chance criterion F* (equal-error of signal vs other-call F distributions)")
    print(Cf.pivot(index="distance", columns="call_type", values="Fcrit").round(4).to_string())
    print("\n   AUC of that signal/noise separation:")
    print(Cf.pivot(index="distance", columns="call_type", values="auc").round(3).to_string())
    print("\nD. d'_fid implied by a FIXED F, per distance (atanh(F)/sd_z)")
    print(D.pivot(index="distance", columns="call_type", values="d_fid_F50").round(3).to_string())
    print("\n   model-implied F vs chance criterion F*  (negative = below chance)")
    print(D.pivot(index="distance", columns="call_type", values="F_minus_Fcrit").round(4).to_string())
    print("\nE. anchors")
    for ct, rec in anchors.items():
        print(f"  {ct:5s} d'=1 crossings {rec['crossings_d_prime_1']}  "
              f"d'=2 {rec['crossings_d_prime_2']}  F*=crossings {rec['crossings_Fcrit']}")
        print(f"        d_ident range {np.round(rec['d_ident_range'],3).tolist()}")

    print("\nI. calibration vs chance criterion + monotonicity of identification d'")
    for r in out["I_calibration_and_monotonicity"]:
        print(f"  {r['call_type']:5s} near-field max|F_model-F*|={r['max_abs_dev_near_field_4_32m']:.4f} "
              f"mean dev={r['mean_signed_dev_near_field']:+.4f}  last crossing={r['last_crossing']}")
        print(f"        d_ident rho={r['d_ident_spearman_rho_vs_distance']:+.3f} "
              f"p={r['d_ident_spearman_p']:.4f} near_med={r['d_ident_near_median']:.3f} "
              f"far_med={r['d_ident_far_median']:.3f} MWU p={r['d_ident_near_vs_far_mwu_p']:.4g}")


    print("\nJ. is composite F a valid discriminator? (AUC>0.5 mask)")
    for r in out["J_f_validity"]:
        print(f"  {r['call_type']:5s} valid {r['n_valid']}/{r['n_cells']} at {r['valid_distances']} "
              f"AUC {r['auc_min']:.3f}-{r['auc_max']:.3f} horizon={r['identification_horizon_m']}")

    print("\nF. vs P2 thresholds")
    for r in cmp_rows:
        print(f"  {r['call_type']:5s} {r['model']:7s} d30={r['p2_d30']:.2f} d50={r['p2_d50']:.2f} "
              f"d70={r['p2_d70']:.2f}")

    print("\nG. chance-anchored fidelity distance (solve F_model = fitted F*)")
    for r in out["G_chance_anchored"]:
        if "status" in r:
            print(f"  {r['call_type']:5s} {r['status']}")
            continue
        print(f"  {r['call_type']:5s} {r['family']:6s} rmse={r['rmse']:.4f} "
              f"dist={[round(x,2) for x in r['chance_anchored_distance']]}")

    print("\nH. constant-evidence SDT criterion  F_thr(d)=tanh(d'*sigma_z(d))")
    for r in out["H_sdt_constant_evidence"]:
        print(f"  {r['call_type']:5s} d'=1 dist={[round(x,2) for x in r['sdt_distance_d_prime_1']]}  "
              f"d'=2 dist={[round(x,2) for x in r['sdt_distance_d_prime_2']]}")
        print(f"        F_thr(d'=1) {r['F_thr_d_prime_1']}")


if __name__ == "__main__":
    main()
