"""
22_weights.py — Direction 3: replace P4's hand-set w_F / w_P with objective weights, and
propagate weight uncertainty into the effective-communication radius.

Reviewer F6: P4 reports w_F/w_P = (0.453,0.547), (0.125,0.875), (0.703,0.297) but the
evaluated formula is E = F * P * C — the weights never enter. This script

  (A) verifies that claim numerically on results/p4_E_table.csv;
  (B) derives objective weights on the 21-row decision matrix (3 call types x 7
      distances, criteria F and P): entropy weight method, CRITIC, equal weights;
  (C) re-parameterises E as a weighted geometric mean with TOTAL exponent 2,
        E_w = F^(2 w_F) * P^(2 w_P) * C,
      which reproduces the published E exactly at w_F = w_P = 0.5 and otherwise moves.
      Radii are solved on the SAME continuous curves P4 uses (F from the selected P2
      decay model, P from the P3 call-only GEE at median group size), so the w = 0.5
      case must return P4's published 121.5 / 186.6 / 145.0 m. That is the validation
      gate for this whole direction.
  (D) propagates weight uncertainty with 1000 Dirichlet draws and reports the radius
      distribution and the call-type RANKING distribution.

Outputs (new only): results/p22_weights.json, results/p22_ewm_critic.csv,
results/p22_radius_by_scheme.csv, results/p22_dirichlet.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

RNG = np.random.default_rng(20261126)
E_TARGET = 0.20
N_DIR = 1000
CRITERIA = ["F", "P"]
HI = 2000.0


# ------------------------------------------------------------------ P4 curve machinery
class P4Curves:
    """Replicates code/04_p4.py's F and P curves exactly (validated by radius match)."""

    def __init__(self):
        self.params = pd.read_csv(C.RES / "p2_params.csv")
        comp = pd.read_csv(C.RES / "p2_model_comparison.csv")
        gee = pd.read_csv(C.RES / "p3_gee.csv")
        df = C.load02()
        self.sel = (comp[comp.selected_LODO == True]
                    .set_index("call_type")["model"].to_dict())
        self.pars = {c: self._gp(c) for c in C.CALL_ORDER}
        g = gee[gee.model == "call_only"].set_index("term")
        self.G = g["coef"].to_dict()
        self.MEAN_D = float(df.Distance.mean())
        self.SD_D = float(df.Distance.std(ddof=0))
        self.MEAN_N = float(df.Npenguins.mean())
        self.SD_N = float(df.Npenguins.std(ddof=0))
        self.MED_N = float(df.Npenguins.median())

    def _gp(self, ct):
        r = self.params[(self.params.call_type == ct) &
                        (self.params.model == self.sel[ct])].iloc[0]
        if self.sel[ct] == "hill4":
            return dict(L=r.L, d50=r.d50, h=r.h, base=r.base)
        return dict(L=r.L, k=r.k, d0=r.d0, base=r.base)

    def F(self, ct, d):
        p = self.pars[ct]
        d = np.asarray(d, float)
        if self.sel[ct] == "hill4":
            return p["base"] + (p["L"] - p["base"]) / (1.0 + (d / p["d50"]) ** p["h"])
        return p["base"] + (p["L"] - p["base"]) / (
            1.0 + np.exp(np.clip(p["k"] * (d - p["d0"]), -60, 60)))

    def P(self, ct, d, n=None):
        n = self.MED_N if n is None else n
        eta = self.G.get("Intercept", 0.0)
        if ct == "mod":
            eta += self.G.get("C(CallType, Treatment('flat'))[T.mod]", 0.0)
        elif ct == "tv":
            eta += self.G.get("C(CallType, Treatment('flat'))[T.tv]", 0.0)
        eta += self.G.get("zDistance", 0.0) * (np.asarray(d, float) - self.MEAN_D) / self.SD_D
        eta += self.G.get("zNpenguins", 0.0) * (n - self.MEAN_N) / self.SD_N
        return 1.0 / (1.0 + np.exp(-eta))

    def radius(self, ct, wF, wP, target=E_TARGET):
        """Distance where F^(2wF) * P^(2wP) crosses target, on the P4 log grid."""
        grid = np.exp(np.linspace(np.log(2.0), np.log(HI), 4000))
        F = np.clip(self.F(ct, grid), 1e-12, None) ** (2.0 * wF)
        P = np.clip(self.P(ct, grid), 1e-12, None) ** (2.0 * wP)
        E = F * P
        E = np.where(np.isfinite(E), E, np.nan)
        below = np.where(E <= target)[0]
        if len(below) == 0:
            return float("nan"), "never_below_target"
        if below[0] == 0:
            return float("nan"), "below_at_2m"
        i = below[0]
        x0, x1 = np.log(grid[i - 1]), np.log(grid[i])
        y0, y1 = E[i - 1] - target, E[i] - target
        if y1 == y0:
            return float(grid[i]), "ok"
        return float(np.exp(x0 - y0 * (x1 - x0) / (y1 - y0))), "ok"


# ----------------------------------------------------------------------- objective weights
def entropy_weights(X: np.ndarray) -> np.ndarray:
    """Entropy weight method on a benefit-type matrix (rows = alternatives)."""
    X = np.asarray(X, float)
    lo, hi = X.min(axis=0), X.max(axis=0)
    span = np.where(hi - lo > 0, hi - lo, 1.0)
    Z = np.clip((X - lo) / span, 1e-9, None)
    Pm = Z / Z.sum(axis=0, keepdims=True)
    n = Z.shape[0]
    e = -(1.0 / np.log(n)) * (Pm * np.log(Pm)).sum(axis=0)
    d = 1.0 - e
    return d / d.sum()


def critic_weights(X: np.ndarray) -> np.ndarray:
    """CRITIC: sigma_j * sum_k (1 - r_jk), normalised."""
    X = np.asarray(X, float)
    sd = X.std(axis=0, ddof=1)
    R = np.corrcoef(X, rowvar=False)
    c = sd * (1.0 - R).sum(axis=0)
    return c / c.sum()


def main():
    cur = P4Curves()
    tab = pd.read_csv(C.RES / "p4_E_table.csv")
    subj = pd.read_csv(C.RES / "p4_weights.csv")
    out = {"meta": {"n_rows": int(len(tab)), "criteria": CRITERIA, "E_target": E_TARGET,
                    "n_dirichlet": N_DIR, "seed": 20261126,
                    "total_exponent": 2.0,
                    "source": "results/p4_E_table.csv, p4_weights.csv, p2_params.csv, "
                              "p3_gee.csv; curves replicated from code/04_p4.py"}}

    # ---- (A) does E depend on the reported weights? --------------------------------
    chk = tab.dropna(subset=["F", "P", "C", "E"]).copy()
    chk["E_fpc"] = chk["F"] * chk["P"] * chk["C"]
    chk["abs_dev"] = (chk["E"] - chk["E_fpc"]).abs()
    out["A_formula_check"] = {
        "n_checked": int(len(chk)),
        "max_abs_dev_E_vs_FPC": float(chk["abs_dev"].max()),
        "mean_abs_dev": float(chk["abs_dev"].mean()),
        "verdict": ("E == F*P*C to machine precision; the reported w_F/w_P never enter the "
                    "evaluated formula — reviewer F6 confirmed numerically"
                    if chk["abs_dev"].max() < 1e-9 else
                    "E differs from F*P*C; weights enter somewhere"),
    }

    # validation gate: w = (0.5,0.5) must reproduce P4's published radii
    pub = {}
    for ct in C.CALL_ORDER:
        r, st = cur.radius(ct, 0.5, 0.5)
        pub[ct] = dict(radius=round(r, 2), status=st)
    out["A_validation_vs_published"] = {
        "replicated": pub,
        "published": {"flat": 121.5, "mod": 186.6, "tv": 145.0},
        "published_source": "results/p4_results.json (radius_E_02) / MODELING_REPORT.md §4.3",
        "max_abs_diff": float(max(abs(pub[c]["radius"] - v)
                                  for c, v in {"flat": 121.5, "mod": 186.6, "tv": 145.0}.items())),
    }

    # ---- (B) objective weights ------------------------------------------------------
    X = chk[CRITERIA].to_numpy(float)
    w_ewm = entropy_weights(X)
    w_cri = critic_weights(X)
    rows = []
    for ct in C.CALL_ORDER:
        s = subj[subj["call_type"] == ct].iloc[0]
        rows.append(dict(call_type=ct, scheme="subjective", w_F=float(s["w_F"]),
                         w_P=float(s["w_P"]), pcorr_F=float(s["pcorr_F"]),
                         pcorr_P=float(s["pcorr_P"])))
    rows += [
        dict(call_type="pooled", scheme="entropy", w_F=float(w_ewm[0]), w_P=float(w_ewm[1]),
             pcorr_F=np.nan, pcorr_P=np.nan),
        dict(call_type="pooled", scheme="CRITIC", w_F=float(w_cri[0]), w_P=float(w_cri[1]),
             pcorr_F=np.nan, pcorr_P=np.nan),
        dict(call_type="pooled", scheme="equal", w_F=0.5, w_P=0.5,
             pcorr_F=np.nan, pcorr_P=np.nan),
    ]
    W = pd.DataFrame(rows)
    C.save_csv(W, "p22_ewm_critic.csv")
    out["B_weights"] = W.to_dict("records")
    out["B_corr_between_criteria"] = float(np.corrcoef(X[:, 0], X[:, 1])[0, 1])
    out["B_criterion_sd"] = {"F": float(X[:, 0].std(ddof=1)), "P": float(X[:, 1].std(ddof=1))}
    out["B_entropy_dispersion"] = {
        "d_F": float(1.0 - (-(1 / np.log(len(X))) *
                            (((np.clip((X[:, 0] - X[:, 0].min()) /
                                       (X[:, 0].max() - X[:, 0].min()), 1e-9, None) /
                               np.clip((X[:, 0] - X[:, 0].min()) /
                                       (X[:, 0].max() - X[:, 0].min()), 1e-9, None).sum())
                              * np.log(np.clip((X[:, 0] - X[:, 0].min()) /
                                               (X[:, 0].max() - X[:, 0].min()), 1e-9, None) /
                                       np.clip((X[:, 0] - X[:, 0].min()) /
                                               (X[:, 0].max() - X[:, 0].min()), 1e-9, None).sum())
                              ).sum()))),
        "note": "d_j = 1 - e_j; larger d_j means the criterion discriminates better",
    }

    # ---- (C) radius under each weighting scheme ------------------------------------
    rad_rows = []
    for ct in C.CALL_ORDER:
        schemes = {
            "subjective": (float(subj[subj["call_type"] == ct]["w_F"].iloc[0]),
                           float(subj[subj["call_type"] == ct]["w_P"].iloc[0])),
            "entropy": (float(w_ewm[0]), float(w_ewm[1])),
            "CRITIC": (float(w_cri[0]), float(w_cri[1])),
            "equal": (0.5, 0.5),
        }
        for name, (a, b) in schemes.items():
            rr, st = cur.radius(ct, a, b)
            rad_rows.append(dict(call_type=ct, scheme=name, w_F=a, w_P=b,
                                 radius=rr, status=st,
                                 E_at_4m=float(cur.F(ct, 4.0) ** (2 * a) *
                                               cur.P(ct, 4.0) ** (2 * b))))
    R = pd.DataFrame(rad_rows)
    C.save_csv(R, "p22_radius_by_scheme.csv")
    out["C_radius_by_scheme"] = R.to_dict("records")

    piv = R.pivot(index="scheme", columns="call_type", values="radius")
    ranks = piv.rank(axis=1, ascending=False)
    out["C_radius_table"] = {k: {kk: round(float(vv), 3) for kk, vv in v.items()}
                             for k, v in piv.to_dict("index").items()}
    out["C_rank_table"] = {k: {kk: int(vv) for kk, vv in v.items()}
                           for k, v in ranks.to_dict("index").items()}
    out["C_rank_stable"] = bool((ranks.nunique() == 1).all())
    schemes = list(piv.index)
    sp = {}
    for i in range(len(schemes)):
        for j in range(i + 1, len(schemes)):
            a = piv.loc[schemes[i], C.CALL_ORDER].to_numpy(float)
            b = piv.loc[schemes[j], C.CALL_ORDER].to_numpy(float)
            rho, p = spearmanr(a, b)
            sp[f"{schemes[i]}__vs__{schemes[j]}"] = {"rho": float(rho), "p": float(p)}
    out["C_scheme_spearman"] = sp
    out["C_radius_range_across_schemes"] = {
        ct: {"min": float(piv[ct].min()), "max": float(piv[ct].max()),
             "spread_pct": float(100 * (piv[ct].max() - piv[ct].min()) / piv[ct].mean())}
        for ct in C.CALL_ORDER}

    # ---- (D) Dirichlet uncertainty propagation -------------------------------------
    wF_obs = np.array([0.5, float(w_ewm[0]), float(w_cri[0]),
                       float(subj["w_F"].mean())])
    spread = float(np.std(wF_obs, ddof=1))
    kappa = max(2.0, 0.25 / max(spread ** 2, 1e-6))
    out["D_kappa"] = float(kappa)
    out["D_wF_across_schemes"] = wF_obs.tolist()
    out["D_spread_between_schemes"] = spread

    dir_rows = []
    for ct in C.CALL_ORDER:
        draws = RNG.dirichlet([kappa * 0.5, kappa * 0.5], size=N_DIR)
        radii, statuses = [], []
        for a, b in draws:
            rr, st = cur.radius(ct, a, b)
            radii.append(rr)
            statuses.append(st)
        radii = np.asarray(radii, float)
        ok = radii[np.isfinite(radii)]
        dir_rows.append(dict(
            call_type=ct, kappa=float(kappa), n_draws=N_DIR, n_valid=int(len(ok)),
            radius_median=float(np.median(ok)), radius_p2_5=float(np.percentile(ok, 2.5)),
            radius_p97_5=float(np.percentile(ok, 97.5)),
            radius_min=float(ok.min()), radius_max=float(ok.max()),
            n_censored=int(sum(1 for s in statuses if s != "ok"))))
    DD = pd.DataFrame(dir_rows)
    C.save_csv(DD, "p22_dirichlet.csv")
    out["D_dirichlet"] = DD.to_dict("records")

    # joint draws: one weight vector applied to all three types -> ordering distribution
    joint = RNG.dirichlet([kappa * 0.5, kappa * 0.5], size=N_DIR)
    order_counts = {}
    for a, b in joint:
        rr = []
        for ct in C.CALL_ORDER:
            r, _ = cur.radius(ct, a, b)
            rr.append(r)
        if not np.all(np.isfinite(rr)):
            continue
        order = tuple(np.array(C.CALL_ORDER)[np.argsort(rr)[::-1]])
        order_counts[order] = order_counts.get(order, 0) + 1
    tot = sum(order_counts.values()) or 1
    out["D_ordering_distribution"] = {
        ">".join(k): {"count": int(v), "share": float(v / tot)}
        for k, v in sorted(order_counts.items(), key=lambda kv: -kv[1])}
    out["D_ordering_stable"] = bool(len(order_counts) == 1)
    out["D_n_joint_valid"] = int(tot)

    C.save_json(out, "p22_weights.json")

    # ---- console -------------------------------------------------------------------
    print("=" * 78)
    print("A. formula check — does the evaluated E use the reported weights?")
    print(f"   max|E - F*P*C| = {out['A_formula_check']['max_abs_dev_E_vs_FPC']:.3e} "
          f"over n={out['A_formula_check']['n_checked']}")
    print(f"   verdict: {out['A_formula_check']['verdict']}")
    print(f"   validation w=(.5,.5): {pub}  max|diff| vs published = "
          f"{out['A_validation_vs_published']['max_abs_diff']:.4f} m")
    print(f"\n   corr(F,P) over the 21 rows = {out['B_corr_between_criteria']:+.4f}")
    print(f"   sd(F)={out['B_criterion_sd']['F']:.4f}  sd(P)={out['B_criterion_sd']['P']:.4f}")
    print("\nB. weights by scheme")
    print(W[["call_type", "scheme", "w_F", "w_P"]].round(4).to_string(index=False))
    print("\nC. E=0.2 radius (m) by scheme")
    print(piv.round(2).to_string())
    print("\n   ranks (1 = largest)")
    print(ranks.round(0).to_string())
    print(f"   rank identical across all schemes: {out['C_rank_stable']}")
    print("\n   pairwise Spearman of radius ordering")
    for k, v in sp.items():
        print(f"     {k:28s} rho={v['rho']:+.3f} p={v['p']:.4f}")
    print("\n   spread across schemes")
    for ct, v in out["C_radius_range_across_schemes"].items():
        print(f"     {ct:5s} {v['min']:.1f} - {v['max']:.1f} m  ({v['spread_pct']:.1f}%)")
    print("\nD. Dirichlet weight perturbation")
    print(f"   kappa={kappa:.3f}  w_F across schemes={np.round(wF_obs,4).tolist()}  "
          f"sd={spread:.4f}")
    print(DD.round(2).to_string(index=False))
    print("\n   ordering distribution (joint draws)")
    for k, v in out["D_ordering_distribution"].items():
        print(f"     {k:22s} {v['count']:4d}  ({v['share']*100:.1f}%)")
    print(f"   ordering stable: {out['D_ordering_stable']}")


if __name__ == "__main__":
    main()
