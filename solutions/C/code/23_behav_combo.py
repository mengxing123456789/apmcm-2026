"""
23_behav_combo.py — Direction 4: model the response COMBINATION as a joint probability
model instead of an 8-cell contingency table with structural zeros.

Reviewer J9: the 8-combination chi-square has expected counts < 5 in several cells and
four combinations have ZERO control trials, so the test is invalid. Reviewer J10: nothing
models whether call TYPE raises a SPECIFIC combination.

What this script does on Data02 (n = 278 trials = 139 matched call/control pairs):

  (A) Re-derives the 8 combinations and reports the structural zeros explicitly.
  (B) Marginal behaviour prevalences with Wilson CI, split call vs control.
  (C) Pairwise associations among the three behaviours (HeadsUp, Approach, Vocal),
      measured as odds ratios with Fisher exact tests, SEPARATELY in the call and the
      control arm — because a structural zero in control is a finding, not a nuisance.
  (D) Conditional-independence test: fit the log-linear model of MUTUAL INDEPENDENCE
      (HU ⊥ AP ⊥ VO) and the SATURATED model, per arm, and compare via likelihood-ratio
      G^2 with the correct df. Also fit the three PAIRWISE models to identify which pair
      drives the dependence. Because several cells are zero, the LR statistic is
      supplemented with an exact-style permutation null (labels shuffled within arm,
      2000 draws) so no asymptotics are assumed.
  (E) A multivariate probit with a shared latent correlation matrix is NOT identifiable
      at n = 139 per arm with a structural zero, so instead we fit per-combination
      logistic regressions (call vs control, and call type within the call arm) with
      Firth penalisation, and control the family with Benjamini-Hochberg FDR. This is
      the honest version of "does call type raise a SPECIFIC combination".

Outputs (new only): results/p23_behav_combo.json, results/p23_pairs.csv,
results/p23_independence.csv, results/p23_combo_models.csv
"""
from __future__ import annotations

import sys
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, chi2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

RNG = np.random.default_rng(20261126)
BEH = ["HeadsUpYesNo", "ApproachYesNo", "VocalYesNo"]
SHORT = {"HeadsUpYesNo": "HU", "ApproachYesNo": "AP", "VocalYesNo": "VO"}
N_PERM = 2000


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(max(0.0, c - h)), float(min(1.0, c + h)))


def loglin_g2(tab, marginals=("HU",)):
    """G^2 for a given log-linear model on a 2x2x2 table, with df.

    tab indexed [HU, AP, VO] with 0/1 levels, values are counts.
    Supported models: 'indep' (all three mutually independent),
                      'HUxAP','HUxVO','APxVO' (one interaction), 'sat'.
    Returns (G2, df).
    """
    T = np.asarray(tab, float)
    T = np.where(T <= 0, 1e-10, T)
    n = T.sum()
    # saturated MLE = observed
    m_sat = T
    if marginals == ("indep",):
        # mutual independence: m = n * p_i p_j p_k
        p = [T.sum(axis=(1, 2)) / n, T.sum(axis=(0, 2)) / n, T.sum(axis=(0, 1)) / n]
        m = n * np.einsum("i,j,k->ijk", p[0], p[1], p[2])
        df = 4
    elif marginals in [("HUxAP",), ("HUxVO",), ("APxVO",)]:
        pair = marginals[0]
        if pair == "HUxAP":
            J = T.sum(axis=2) / n
            mk = T.sum(axis=(0, 1)) / n
            m = n * np.einsum("ij,k->ijk", J, mk)
            df = 3
        elif pair == "HUxVO":
            J = T.sum(axis=1) / n
            mj = T.sum(axis=(0, 2)) / n
            m = n * np.einsum("ik,j->ijk", J, mj)
            df = 3
        else:  # APxVO
            J = T.sum(axis=0) / n
            mi = T.sum(axis=(1, 2)) / n
            m = n * np.einsum("jk,i->ijk", J, mi)
            df = 3
    elif marginals == ("sat",):
        return 0.0, 0
    else:
        raise ValueError(marginals)
    m = np.where(m <= 0, 1e-10, m)
    G2 = float(2.0 * (T * np.log(T / m)).sum())
    return G2, df


def main():
    df = C.load02()
    df["Response"] = df["ResponseYesNo"].astype(int)
    for b in BEH:
        df[b] = df[b].astype(int)
    # design_matrix() in common.py expects pre-centred columns named Distance_c /
    # Npenguins_c (03_p3.py builds them from zDistance/zNpenguins). Centre on the FULL
    # 278-trial sample so the coefficients stay comparable to the published P3 models.
    _d = pd.to_numeric(df["Distance"], errors="coerce")
    _n = pd.to_numeric(df["Npenguins"], errors="coerce")
    df["Distance_c"] = (_d - _d.mean()) / _d.std(ddof=0)
    df["Npenguins_c"] = (_n - _n.mean()) / _n.std(ddof=0)
    df["CallType"] = df["CallType"].astype(str)
    df["Context"] = df["Context"].astype(str)
    out = {"meta": {"n_trials": int(len(df)), "n_pairs": int(df.expID.nunique()),
                    "n_perm": N_PERM, "seed": 20261126,
                    "source": "Data02 (Data_AfricanPenguins_playbacks_data.csv) via common.load02"}}

    # ---------------- (A) combinations and structural zeros -------------------------
    df["combo"] = (df["HeadsUpYesNo"].astype(str) + df["ApproachYesNo"].astype(str)
                   + df["VocalYesNo"].astype(str))
    df["combo"] = ("HU" + df["HeadsUpYesNo"].astype(str) + "_AP" +
                   df["ApproachYesNo"].astype(str) + "_VO" + df["VocalYesNo"].astype(str))
    ct = pd.crosstab(df["combo"], df["Type"])
    ct = ct.reindex(sorted(ct.index))
    A = ct.reset_index()
    A.columns = ["combo"] + list(A.columns[1:])
    zero_ctrl = A[A.get("control", 0) == 0]["combo"].tolist() if "control" in A else []
    zero_call = A[A.get("call", 0) == 0]["combo"].tolist() if "call" in A else []
    out["A_combinations"] = A.to_dict("records")
    out["A_structural_zeros"] = {
        "n_combos": int(len(A)),
        "control_zero_combos": zero_ctrl,
        "call_zero_combos": zero_call,
        "n_control_zero": len(zero_ctrl),
        "note": (f"{len(zero_ctrl)} of {len(A)} combinations have zero control trials, so the "
                 "8-cell chi-square of reviewer J9 rests on structural zeros and is not "
                 "valid: the asymptotic null distribution is not attained."),
    }
    # expected counts under independence, to document the invalidity quantitatively
    obs = ct.to_numpy(float)
    if obs.shape == (8, 2):
        exp = np.outer(obs.sum(axis=1), obs.sum(axis=0)) / obs.sum()
        out["A_expected_counts"] = {
            "min_expected": float(exp.min()),
            "n_cells_expected_lt5": int((exp < 5).sum()),
            "n_cells_total": int(exp.size),
            "chi2": float(chi2(obs, exp)[0]) if False else float(((obs - exp) ** 2 / np.where(exp > 0, exp, np.nan)).sum()),
            "df": int((obs.shape[0] - 1) * (obs.shape[1] - 1)),
        }

    # ---------------- (B) marginal prevalences --------------------------------------
    rows_b = []
    for arm in ["call", "control"]:
        s = df[df["Type"] == arm]
        for b in BEH:
            k, n = int(s[b].sum()), int(len(s))
            lo, hi = wilson(k, n)
            rows_b.append(dict(arm=arm, behaviour=SHORT[b], k=k, n=n, rate=k / n,
                               lo=lo, hi=hi))
    B = pd.DataFrame(rows_b)
    C.save_csv(B, "p23_marginals.csv")
    out["B_marginals"] = B.to_dict("records")

    # ---------------- (C) pairwise associations per arm -----------------------------
    rows_c = []
    for arm in ["call", "control"]:
        s = df[df["Type"] == arm]
        for a, b in itertools.combinations(BEH, 2):
            tab = pd.crosstab(s[a], s[b]).reindex(index=[0, 1], columns=[0, 1]).fillna(0)
            t = tab.to_numpy(float)
            # add 0.5 only if a zero cell prevents the OR from being finite
            orv, p = fisher_exact(t)
            if not np.isfinite(orv) or orv in (0.0, np.inf):
                t2 = t + 0.5
                orv = float((t2[0, 0] * t2[1, 1]) / (t2[0, 1] * t2[1, 0]))
                note = "Haldane-Anscombe 0.5 correction applied (zero cell)"
            else:
                note = "exact"
            rows_c.append(dict(arm=arm, pair=f"{SHORT[a]}-{SHORT[b]}",
                               a1b1=int(t[1, 1]), a1b0=int(t[1, 0]),
                               a0b1=int(t[0, 1]), a0b0=int(t[0, 0]),
                               OR=float(orv), fisher_p=float(p), note=note,
                               n=int(t.sum())))
    Cp = pd.DataFrame(rows_c)
    C.save_csv(Cp, "p23_pairs.csv")
    out["C_pairs"] = Cp.to_dict("records")

    # ---------------- (D) conditional independence, log-linear + permutation ---------
    rows_d = []
    for arm in ["call", "control"]:
        s = df[df["Type"] == arm]
        # A behaviour that is CONSTANT within the arm collapses the 2x2x2 table and
        # makes the asymptotic df=4 independence test invalid. Detect that first.
        const_beh = [SHORT[b] for b in BEH if s[b].nunique() == 1]
        T = np.zeros((2, 2, 2))
        for i, hu in enumerate([0, 1]):
            for j, ap in enumerate([0, 1]):
                for k, vo in enumerate([0, 1]):
                    T[i, j, k] = len(s[(s[BEH[0]] == hu) & (s[BEH[1]] == ap) &
                                       (s[BEH[2]] == vo)])
        n = T.sum()
        rec = dict(arm=arm, n=int(n), constant_behaviours=const_beh)
        g2_ind, df_ind = loglin_g2(T, ("indep",))
        # effective df: drop one factor per constant behaviour (df 4 -> 1 per factor)
        df_eff = df_ind - 3 * len(const_beh) if len(const_beh) else df_ind
        rec["G2_independence"] = g2_ind
        rec["df_independence"] = df_ind
        rec["df_effective"] = int(max(1, df_eff))
        rec["p_independence_asymptotic"] = float(1 - chi2.cdf(g2_ind, max(1, df_eff)))
        rec["df_note"] = ("one or more behaviours are constant within this arm, so the "
                          "nominal df=%d is not attainable; the effective df collapses "
                          "to %d and the asymptotic p is reported on that df. The "
                          "permutation p is unaffected because it re-uses the same "
                          "degenerate marginals." % (df_ind, max(1, df_eff))
                          if const_beh else "full 2x2x2 table, nominal df")
        # permutation null: shuffle the three behaviour columns independently within arm
        perm = []
        arr = s[BEH].to_numpy()
        for _ in range(N_PERM):
            Tp = np.zeros((2, 2, 2))
            sh = np.column_stack([RNG.permutation(arr[:, c]) for c in range(3)])
            for i in range(2):
                for j in range(2):
                    for k in range(2):
                        Tp[i, j, k] = ((sh[:, 0] == i) & (sh[:, 1] == j) &
                                       (sh[:, 2] == k)).sum()
            Tp = np.where(Tp <= 0, 1e-10, Tp)
            g, _ = loglin_g2(Tp, ("indep",))
            perm.append(g)
        perm = np.asarray(perm)
        rec["G2_perm_median"] = float(np.median(perm))
        rec["G2_perm_p95"] = float(np.percentile(perm, 95))
        rec["n_perm_exceed"] = int((perm >= g2_ind).sum())
        rec["p_permutation"] = float((perm >= g2_ind).mean())
        rec["p_permutation_resolution"] = float(1.0 / N_PERM)
        rec["p_permutation_reported"] = (
            f"p < {1.0 / N_PERM:.4f}" if (perm >= g2_ind).sum() == 0
            else f"p = {(perm >= g2_ind).mean():.4f}")
        rec["perm_note"] = ("permutation null keeps the marginals and destroys only the "
                            "association, so it is valid with structural zeros")
        # which pairwise model is closest?
        best = None
        for pair in ["HUxAP", "HUxVO", "APxVO"]:
            g2p, dfp = loglin_g2(T, (pair,))
            if best is None or g2p < best[1]:
                best = (pair, g2p, dfp)
            rec[f"G2_{pair}"] = g2p
            rec[f"df_{pair}"] = dfp
        rec["best_pair_model"] = best[0]
        rec["G2_best_pair"] = best[1]
        rec["df_best_pair"] = best[2]
        rec["G2_drop_vs_independence"] = g2_ind - best[1]
        rows_d.append(rec)
    D = pd.DataFrame(rows_d)
    C.save_csv(D, "p23_independence.csv")
    out["D_independence"] = D.to_dict("records")

    # ---------------- (E) per-combination logistic models ---------------------------
    # Build a pair-level frame: one row per (expID, Type) with the combination label.
    combos = sorted(df["combo"].unique())
    rows_e = []
    # E1: call vs control, per combination -> Firth logistic on a single indicator
    for cb in combos:
        y = (df["combo"] == cb).astype(int).to_numpy()
        x = (df["Type"] == "call").astype(float).to_numpy()
        if y.sum() == 0 or y.sum() == len(y):
            rows_e.append(dict(model="call_vs_control", combo=cb, n=int(len(y)),
                               n_event=int(y.sum()), OR=np.nan, se=np.nan, p=np.nan,
                               note="NOT-RUN: outcome constant, no variation to model"))
            continue
        X = np.column_stack([np.ones(len(x)), x])
        beta, se, iters = C.firth_logit(X, y)
        from scipy.stats import norm as _norm
        z = beta[1] / se[1] if se[1] > 0 else np.nan
        rows_e.append(dict(model="call_vs_control", combo=cb, n=int(len(y)),
                           n_event=int(y.sum()), beta=float(beta[1]), se=float(se[1]),
                           OR=float(np.exp(beta[1])), z=float(z),
                           p=float(2 * (1 - _norm.cdf(abs(z)))) if np.isfinite(z) else np.nan,
                           note="Firth penalised logistic"))
    E = pd.DataFrame(rows_e)
    # BH-FDR within the call_vs_control family
    m = E["p"].notna().sum()
    if m:
        order = E["p"].rank(method="first", na_option="keep")
        E["q_bh"] = (E["p"] * m / order).clip(upper=1.0)
    C.save_csv(E, "p23_combo_models.csv")
    out["E_combo_models"] = E.to_dict("records")
    out["E_family_size"] = int(m)

    # ---------------- (F) does call TYPE raise a SPECIFIC combination? (J10) --------
    # Within the call arm only (n = 139), per-combination Firth logistic on call type.
    call = df[df["Type"] == "call"].copy()
    rows_f = []
    for cb in combos:
        y = (call["combo"] == cb).astype(int).to_numpy()
        if y.sum() == 0 or y.sum() == len(y):
            rows_f.append(dict(combo=cb, n=int(len(y)), n_event=int(y.sum()),
                               OR_mod_vs_flat=np.nan, OR_tv_vs_flat=np.nan,
                               p_mod=np.nan, p_tv=np.nan,
                               note="NOT-RUN: outcome constant within call arm"))
            continue
        X, names = C.design_matrix(call, call_only=True, ref="flat")
        beta, se, iters = C.firth_logit(X, y)
        from scipy.stats import norm as _norm
        rec = dict(combo=cb, n=int(len(y)), n_event=int(y.sum()))
        for nm, lab in [("CallType[mod]", "mod"), ("CallType[tv]", "tv")]:
            if nm in names:
                i = names.index(nm)
                z = beta[i] / se[i] if se[i] > 0 else np.nan
                rec[f"beta_{lab}"] = float(beta[i])
                rec[f"OR_{lab}_vs_flat"] = float(np.exp(beta[i]))
                rec[f"p_{lab}"] = (float(2 * (1 - _norm.cdf(abs(z))))
                                   if np.isfinite(z) else np.nan)
        rec["note"] = f"Firth logistic, iters={iters}"
        rows_f.append(rec)
    F = pd.DataFrame(rows_f)
    for lab in ["mod", "tv"]:
        col = f"p_{lab}"
        if col in F:
            mm = F[col].notna().sum()
            if mm:
                order = F[col].rank(method="first", na_option="keep")
                F[f"q_{lab}_bh"] = (F[col] * mm / order).clip(upper=1.0)
    C.save_csv(F, "p23_combo_by_calltype.csv")
    out["F_combo_by_calltype"] = F.to_dict("records")

    # ---------------- (G) multinomial logit over the 8 combinations -----------------
    # Small-sample honest version: statsmodels MNLogit on 8 outcomes with n=139 is
    # heavily over-parameterised (7*(k) coefficients). Instead report the information
    # criteria of the two competing structures so the reader can see the cost:
    #   M1 mutual independence of the three behaviours (df=4)
    #   M2 best pairwise model (df=3)
    #   M3 saturated (df=0)
    rows_g = []
    for arm in ["call", "control"]:
        s = df[df["Type"] == arm]
        T = np.zeros((2, 2, 2))
        for i in range(2):
            for j in range(2):
                for k in range(2):
                    T[i, j, k] = len(s[(s[BEH[0]] == i) & (s[BEH[1]] == j) &
                                       (s[BEH[2]] == k)])
        T = np.where(T <= 0, 1e-10, T)
        n = T.sum()
        ll_sat = float((T * np.log(T / n)).sum())
        for label, marg, npar in [("indep", ("indep",), 3),
                                  ("HUxVO", ("HUxVO",), 5),
                                  ("sat", ("sat",), 7)]:
            if label == "sat":
                ll = ll_sat
            else:
                g2, _ = loglin_g2(T, marg)
                ll = ll_sat - g2 / 2.0
            rows_g.append(dict(arm=arm, model=label, n=int(n), n_params=npar,
                               loglik=ll, AIC=float(-2 * ll + 2 * npar),
                               BIC=float(-2 * ll + np.log(n) * npar)))
    G = pd.DataFrame(rows_g)
    C.save_csv(G, "p23_model_selection.csv")
    out["G_model_selection"] = G.to_dict("records")

    C.save_json(out, "p23_behav_combo.json")

    # ---------------- console -------------------------------------------------------
    print("=" * 78)
    print("A. combinations (n=%d trials, %d pairs)" % (len(df), df.expID.nunique()))
    print(A.to_string(index=False))
    print(f"   control-zero combinations: {zero_ctrl}")
    print(f"   expected<5 cells: {out['A_expected_counts']['n_cells_expected_lt5']}"
          f"/{out['A_expected_counts']['n_cells_total']}  min expected="
          f"{out['A_expected_counts']['min_expected']:.2f}")
    print("\nB. marginal prevalence by arm")
    print(B.round(4).to_string(index=False))
    print("\nC. pairwise association (Fisher exact)")
    print(Cp.round(4).to_string(index=False))
    print("\nD. conditional independence (log-linear G^2 + permutation)")
    for r in out["D_independence"]:
        print(f"  {r['arm']:8s} n={r['n']:3d}  G2_indep={r['G2_independence']:8.3f} "
              f"df={r['df_independence']}->{r['df_effective']} "
              f"p_asym={r['p_independence_asymptotic']:.4g} "
              f"p_perm={r['p_permutation']:.4f}"
              + (f"  constant={r['constant_behaviours']}" if r['constant_behaviours'] else ""))
        print(f"           best pair model {r['best_pair_model']} G2={r['G2_best_pair']:.3f} "
              f"(drop {r['G2_drop_vs_independence']:.3f})")
    print("\nE. per-combination Firth logistic (call vs control)")
    print(E.round(4).to_string(index=False))
    print("\nF. per-combination Firth logistic WITHIN call arm (call type effect, J10)")
    print(F.round(4).to_string(index=False))
    print("\nG. model selection over combination structures")
    print(G.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
