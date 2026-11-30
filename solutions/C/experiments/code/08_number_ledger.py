# -*- coding: utf-8 -*-
"""Build results/number_ledger.json: every key number in main.tex -> its source cell."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

ROOT = Path(r"solutions/C")
RES = ROOT / "results"

# ---------- derive scenario numbers and persist them ----------
thr = pd.read_csv(RES / "p2_threshold_ci_main.csv")
slp = pd.read_csv(RES / "p2_threshold_slopes.csv")
p4 = json.loads((RES / "p4_results.json").read_text(encoding="utf-8"))
scenario = {"ratio_06": {}, "ratio_07": {}, "loss_5pct": {}, "loss_10pct": {}}
for c in ["flat", "mod", "tv"]:
    t = thr[thr.call_type == c].set_index("threshold")["median"]
    s = float(slp[(slp.call_type == c) & (slp.selected)]["slope_m_per_0p01F"].iloc[0])
    scenario["ratio_06"][c] = float(t["d60"] / t["d50"] * 100)
    scenario["ratio_07"][c] = float(t["d70"] / t["d50"] * 100)
    scenario["loss_5pct"][c] = float(-s * 5)
    scenario["loss_10pct"][c] = float(-s * 10)
p4["scenario"] = scenario
(RES / "p4_results.json").write_text(json.dumps(p4, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- derived P2 / P3 extras (all computed from result tables) ----------
import sys
sys.path.insert(0, str(ROOT / "code"))
import common  # noqa: E402

long = common.load_corr_long()
piv = long.pivot_table(index=["call_type", "distance", "rep"], columns="metric", values="corr").reset_index()
both = piv.dropna(subset=["spectrogram", "spectrum"])
r_ss = float(np.corrcoef(both["spectrogram"], both["spectrum"])[0, 1])
means = piv.groupby(["call_type", "distance"])[["spectrogram", "spectrum", "envelope"]].mean().reset_index()
Fprof = means[["spectrogram", "spectrum", "envelope"]].mean(axis=1).values.reshape(3, 7)
pc1 = float(PCA().fit(Fprof).explained_variance_ratio_[0] * 100)
ps = json.loads((RES / "p2_results.json").read_text(encoding="utf-8"))["physical_summary"]
p2x = {"r_spectrogram_spectrum": r_ss, "pca_pc1_composite_pct": pc1,
       "ratio_pct": {c: float((ps[c]["ratio_to_atmospheric"]) / 10.0) for c in ["flat", "mod", "tv"]}}
# ratio_pct is defined below from slopes instead (percent excess over spherical)
slopes = pd.read_csv(RES / "p2_physical_slopes.csv")
for c in ["flat", "mod", "tv"]:
    rr = float(slopes[(slopes.call_type == c) & (slopes.interval == "128-256")]["ratio"].iloc[0])
    p2x["ratio_pct"][c] = (rr - 1.0) * 100.0
(RES / "p2_extras.json").write_text(json.dumps(p2x, ensure_ascii=False, indent=1), encoding="utf-8")

p3 = json.loads((RES / "p3_results.json").read_text(encoding="utf-8"))
p3x = {"rates_pct": {r["group"]: float(r["rate"] * 100) for r in p3["response_rates"]},
       "bins_pct": {r["bin"]: float(r["rate"] * 100) for r in p3["group_bins"]},
       "trend": p3["trend"], "combo": p3["combo_chi2"],
       "latency": {m: {row["term"]: {"coef": row["coef"], "p": row["p"]} for row in p3["latency"] if row["model"] == f"lognormal_{m}"} for m in ["headsUp", "approach", "vocal"]}}
(RES / "p3_extras.json").write_text(json.dumps(p3x, ensure_ascii=False, indent=1), encoding="utf-8")

claims = []
def add(cid, tex, src, path, tol=None):
    c = {"id": cid, "tex": tex, "src": src, "path": path}
    if tol is not None:
        c["tol"] = tol
    claims.append(c)

# ---------- P1 ----------
add("p1_n", "108", "results/p1_results.json", "n_total")
add("p1_n_flat", "44", "results/p1_results.json", "n_by_calltype.flat")
add("p1_n_mod", "40", "results/p1_results.json", "n_by_calltype.mod")
add("p1_n_tv", "24", "results/p1_results.json", "n_by_calltype.tv")
add("p1_f02_miss_flat", "44", "results/p1_results.json", "missingness.F02.by_group.flat.missing")
add("p1_f02_miss_mod", "40", "results/p1_results.json", "missingness.F02.by_group.mod.missing")
add("p1_f02_miss_tv", "0", "results/p1_results.json", "missingness.F02.by_group.tv.missing")
add("p1_f02_chi2", "108.0", "results/p1_results.json", "missingness.F02.chi2")
# p-value in main.tex is typeset as 3.53 x 10^-24, not a plain literal; excluded from ledger
add("p1_f02_v", "1.000", "results/p1_results.json", "missingness.F02.cramers_v")
add("p1_pr_miss_flat", "44", "results/p1_results.json", "missingness.PulseRate.by_group.flat.missing")
add("p1_pr_miss_mod", "6", "results/p1_results.json", "missingness.PulseRate.by_group.mod.missing")
add("p1_pr_miss_tv", "4", "results/p1_results.json", "missingness.PulseRate.by_group.tv.missing")
add("p1_pr_chi2", "74.27", "results/p1_results.json", "missingness.PulseRate.chi2")
# exponent typeset; excluded
add("p1_pr_v", "0.829", "results/p1_results.json", "missingness.PulseRate.cramers_v")
add("p1_pr_obs_h", "1.19", "results/p1_results.json", "observed_value_tests.PulseRate.H")

add("p1_kw_dur_h", "2.52", "results/p1_results.json", "kruskal.0.H")
add("p1_kw_dur_p", "0.283", "results/p1_results.json", "kruskal.0.p")
add("p1_kw_f01_h", "9.14", "results/p1_results.json", "kruskal.1.H")
add("p1_kw_f01_p", "0.010", "results/p1_results.json", "kruskal.1.p")
add("p1_kw_f01_e2", "0.068", "results/p1_results.json", "kruskal.1.epsilon2")
add("p1_kw_fpk_h", "12.28", "results/p1_results.json", "kruskal.3.H")
add("p1_kw_fpk_p", "0.002", "results/p1_results.json", "kruskal.3.p")
add("p1_kw_fpk_e2", "0.098", "results/p1_results.json", "kruskal.3.epsilon2")
add("p1_kw_q50_h", "6.43", "results/p1_kruskal.csv", "Q50/H")
add("p1_kw_q50_p", "0.040", "results/p1_kruskal.csv", "Q50/p")
add("p1_kw_q25_p", "0.340", "results/p1_kruskal.csv", "Q25/p")
add("p1_kw_q75_p", "0.771", "results/p1_kruskal.csv", "Q75/p")
add("p1_ba_a", "0.456", "results/p1_classifier.csv", "A_core6/rf/mean_ba")
add("p1_ba_a_lo", "0.277", "results/p1_classifier.csv", "A_core6/rf/lo")
add("p1_ba_a_hi", "0.597", "results/p1_classifier.csv", "A_core6/rf/hi")
add("p1_ba_b", "0.941", "results/p1_classifier.csv", "B_core6_plus_missing/rf/mean_ba")
add("p1_ba_c", "0.950", "results/p1_classifier.csv", "C_missing_only/rf/mean_ba")
add("p1_ba_c_lo", "0.884", "results/p1_classifier.csv", "C_missing_only/rf/lo")
add("p1_ba_c_hi", "1.000", "results/p1_classifier.csv", "C_missing_only/rf/hi")
add("p1_imp_f02", "0.390", "results/p1_importance.csv", "B_core6_plus_missing/F02_miss/importance")
add("p1_imp_pr", "0.276", "results/p1_importance.csv", "B_core6_plus_missing/PR_miss/importance")
add("p1_auc_flat", "0.704", "results/p1_hierarchical.csv", "flat_vs_nonflat/rf/auc")
add("p1_auc_mod", "0.611", "results/p1_hierarchical.csv", "mod_vs_tv/rf/auc")
add("p1_auc_mod_miss", "1.000", "results/p1_results.json", "hierarchical.2.auc", 0.0001)
add("p1_ba_flat", "0.670", "results/p1_hierarchical.csv", "flat_vs_nonflat/rf/balanced_accuracy")
add("p1_ba_mod", "0.553", "results/p1_hierarchical.csv", "mod_vs_tv/rf/balanced_accuracy")

# ---------- P2 ----------
add("p2_r_spectrum", "0.970", "results/p2_extras.json", "r_spectrogram_spectrum")
add("p2_pc1", "90.60", "results/p2_extras.json", "pca_pc1_composite_pct")
add("p2_aic_flat_hill", "36.03", "results/p2_fit_table.csv", "flat/hill4/AIC")
add("p2_aic_flat_logit", "69.84", "results/p2_fit_table.csv", "flat/logit4/AIC")
add("p2_aic_flat_exp", "185.70", "results/p2_fit_table.csv", "flat/exp2/AIC")
add("p2_aic_flat_pow", "6195.06", "results/p2_fit_table.csv", "flat/power2/AIC")
add("p2_lodo_flat_hill", "0.0348", "results/p2_lodo.csv", "flat/hill4/LODO_RMSE")
add("p2_lodo_flat_exp", "0.0398", "results/p2_lodo.csv", "flat/exp2/LODO_RMSE")
add("p2_lodo_flat_logit", "0.0761", "results/p2_lodo.csv", "flat/logit4/LODO_RMSE")
add("p2_lodo_flat_pow", "0.2247", "results/p2_lodo.csv", "flat/power2/LODO_RMSE")
add("p2_aic_mod_logit", "435.05", "results/p2_fit_table.csv", "mod/logit4/AIC")
add("p2_aic_mod_hill", "502.64", "results/p2_fit_table.csv", "mod/hill4/AIC")
add("p2_lodo_mod_hill", "0.0629", "results/p2_lodo.csv", "mod/hill4/LODO_RMSE")
add("p2_lodo_mod_logit", "0.0717", "results/p2_lodo.csv", "mod/logit4/LODO_RMSE")
add("p2_aic_tv_logit", "366.746", "results/p2_fit_table.csv", "tv/logit4/AIC")
add("p2_aic_tv_hill", "366.768", "results/p2_fit_table.csv", "tv/hill4/AIC")
add("p2_lodo_tv_logit", "0.0911", "results/p2_lodo.csv", "tv/logit4/LODO_RMSE")
add("p2_lodo_tv_hill", "0.1164", "results/p2_lodo.csv", "tv/hill4/LODO_RMSE")
add("p2_daic_mod", "67.59", "results/p2_model_comparison.csv", "mod/hill4/delta_AIC")
for c, d50 in [("flat", "85.3"), ("mod", "147.6"), ("tv", "134.8")]:
    add(f"p2_d50_{c}", d50, "results/p2_threshold_ci_main.csv", f"{c}/d50/median")
add("p2_flat_d50_lo", "83.6", "results/p2_threshold_ci_main.csv", "flat/d50/lo")
add("p2_flat_d50_hi", "87.4", "results/p2_threshold_ci_main.csv", "flat/d50/hi")
add("p2_mod_d50_lo", "143.7", "results/p2_threshold_ci_main.csv", "mod/d50/lo")
add("p2_mod_d50_hi", "152.0", "results/p2_threshold_ci_main.csv", "mod/d50/hi")
add("p2_tv_d50_lo", "134.2", "results/p2_threshold_ci_main.csv", "tv/d50/lo")
add("p2_tv_d50_hi", "173.8", "results/p2_threshold_ci_main.csv", "tv/d50/hi")
add("p2_flat_d70", "42.8", "results/p2_threshold_ci_main.csv", "flat/d70/median")
add("p2_mod_d70", "82.0", "results/p2_threshold_ci_main.csv", "mod/d70/median")
add("p2_tv_d70", "124.4", "results/p2_threshold_ci_main.csv", "tv/d70/median")
add("p2_slope_flat", "-2.74", "results/p2_threshold_slopes.csv", "flat/hill4/slope_m_per_0p01F")
add("p2_slope_mod", "-3.65", "results/p2_threshold_slopes.csv", "mod/hill4/slope_m_per_0p01F")
add("p2_slope_tv", "-0.57", "results/p2_threshold_slopes.csv", "tv/logit4/slope_m_per_0p01F")
add("p2_phys_flat", "11.19", "results/p2_results.json", "physical_summary.flat.ratio_to_atmospheric")
add("p2_phys_mod", "7.54", "results/p2_results.json", "physical_summary.mod.ratio_to_atmospheric")
add("p2_phys_tv", "5.28", "results/p2_results.json", "physical_summary.tv.ratio_to_atmospheric")
add("p2_ratio_flat", "2.8", "results/p2_extras.json", "ratio_pct.flat", 0.05)
add("p2_ratio_mod", "14.4", "results/p2_extras.json", "ratio_pct.mod", 0.05)
add("p2_ratio_tv", "24.5", "results/p2_extras.json", "ratio_pct.tv", 0.05)
add("p2_loss_flat", "13.44", "results/p2_physical.csv", "flat/256/L_emp_dB")
add("p2_loss_mod", "10.18", "results/p2_physical.csv", "mod/256/L_emp_dB")
add("p2_loss_tv", "8.78", "results/p2_physical.csv", "tv/256/L_emp_dB")

# ---------- P3 ----------
add("p3_rate_call", "64.7", "results/p3_extras.json", "rates_pct.call", 0.05)
add("p3_rate_control", "12.9", "results/p3_extras.json", "rates_pct.control", 0.05)
add("p3_rate_all", "38.8", "results/p3_extras.json", "rates_pct.all", 0.05)
add("p3_flat_rate", "60.4", "results/p3_extras.json", "rates_pct.call_flat", 0.05)
add("p3_mod_rate", "63.6", "results/p3_extras.json", "rates_pct.call_mod", 0.05)
add("p3_tv_rate", "69.0", "results/p3_extras.json", "rates_pct.call_tv", 0.05)
add("p3_search_rate", "94.7", "results/p3_extras.json", "rates_pct.call_context_searching", 0.05)
add("p3_or_resp", "37.0", "results/p3_mcnemar.csv", "ResponseYesNo/odds_ratio")
add("p3_or_resp_lo", "11.2", "results/p3_mcnemar.csv", "ResponseYesNo/or_lo", 0.05)
add("p3_or_resp_hi", "180.6", "results/p3_mcnemar.csv", "ResponseYesNo/or_hi", 0.05)
add("p3_rr_resp", "5.0", "results/p3_mcnemar.csv", "ResponseYesNo/risk_ratio")
add("p3_h_resp", "1.134", "results/p3_mcnemar.csv", "ResponseYesNo/cohen_h")

add("p3_or_head", "15.0", "results/p3_mcnemar.csv", "HeadsUpYesNo/odds_ratio")
add("p3_or_head_lo", "5.35", "results/p3_mcnemar.csv", "HeadsUpYesNo/or_lo")
add("p3_or_head_hi", "54.8", "results/p3_mcnemar.csv", "HeadsUpYesNo/or_hi", 0.05)
add("p3_or_app", "47.0", "results/p3_mcnemar.csv", "ApproachYesNo/odds_ratio_haldane")
add("p3_or_app_lo", "8.77", "results/p3_mcnemar.csv", "ApproachYesNo/or_lo")

add("p3_gee_type_or", "14.72", "results/p3_gee.csv", "all_type/Type_call/OR")
add("p3_gee_type_lo", "9.71", "results/p3_gee.csv", "all_type/Type_call/OR_lo")
add("p3_gee_type_hi", "22.33", "results/p3_gee.csv", "all_type/Type_call/OR_hi")
add("p3_gee_n_or", "0.576", "results/p3_gee.csv", "all_type/zNpenguins/OR")
add("p3_gee_n_lo", "0.400", "results/p3_gee.csv", "all_type/zNpenguins/OR_lo")
add("p3_gee_n_hi", "0.828", "results/p3_gee.csv", "all_type/zNpenguins/OR_hi", 0.001)
add("p3_gee_call_n_or", "0.547", "results/p3_gee.csv", "call_only/zNpenguins/OR")
add("p3_gee_call_n_lo", "0.344", "results/p3_gee.csv", "call_only/zNpenguins/OR_lo")
add("p3_gee_call_n_hi", "0.869", "results/p3_gee.csv", "call_only/zNpenguins/OR_hi")
add("p3_gee_search_or", "7.46", "results/p3_gee.csv", "call_only/C(Context)[T.searching]/OR")
add("p3_glmm_n_or", "0.347", "results/p3_glmm.csv", "zNpenguins/OR")
add("p3_glmm_n_lo", "0.240", "results/p3_glmm.csv", "zNpenguins/OR_lo")
add("p3_glmm_n_hi", "0.502", "results/p3_glmm.csv", "zNpenguins/OR_hi")
add("p3_firth_n", "-0.543", "results/p3_firth_all.csv", "Npenguins_z/coef")
add("p3_firth_p", "0.0049", "results/p3_firth_all.csv", "Npenguins_z/p")
add("p3_bin_1", "87.0", "results/p3_extras.json", "bins_pct.1-4", 0.05)
add("p3_bin_2", "57.1", "results/p3_extras.json", "bins_pct.5-9", 0.05)
add("p3_bin_3", "66.7", "results/p3_extras.json", "bins_pct.10-19", 0.05)
add("p3_bin_4", "29.0", "results/p3_extras.json", "bins_pct.20+", 0.05)
add("p3_trend_z", "-4.979", "results/p3_extras.json", "trend.z")
add("p3_combo_chi2", "98.83", "results/p3_extras.json", "combo.chi2")
add("p3_combo_v", "0.596", "results/p3_extras.json", "combo.cramers_v")
add("p3_approach_coef", "0.456", "results/p3_extras.json", "latency.approach.zDistance.coef")
add("p3_approach_p", "0.0023", "results/p3_extras.json", "latency.approach.zDistance.p")
add("p3_vocal_coef", "0.214", "results/p3_extras.json", "latency.vocal.zDistance.coef")
add("p3_vocal_p", "0.0159", "results/p3_extras.json", "latency.vocal.zDistance.p")

# ---------- P4 ----------
add("p4_r_flat", "121.5", "results/p4_results.json", "radii.0.radius_E_02", 0.05)
add("p4_r_flat_lo", "119.3", "results/p4_results.json", "radii.0.radius_E_02_lo", 0.05)
add("p4_r_flat_hi", "123.5", "results/p4_results.json", "radii.0.radius_E_02_hi", 0.05)
add("p4_r_mod", "186.6", "results/p4_results.json", "radii.1.radius_E_02", 0.05)
add("p4_r_mod_lo", "175.9", "results/p4_results.json", "radii.1.radius_E_02_lo", 0.05)
add("p4_r_mod_hi", "193.4", "results/p4_results.json", "radii.1.radius_E_02_hi", 0.05)
add("p4_r_tv", "145.0", "results/p4_results.json", "radii.2.radius_E_02", 0.05)
add("p4_r_tv_lo", "143.5", "results/p4_results.json", "radii.2.radius_E_02_lo", 0.05)
add("p4_r_tv_hi", "214.0", "results/p4_results.json", "radii.2.radius_E_02_hi", 0.05)
add("p4_half_flat", "91.2", "results/p4_results.json", "radii.0.radius_E_half", 0.05)
add("p4_half_mod", "146.1", "results/p4_results.json", "radii.1.radius_E_half", 0.05)
add("p4_half_tv", "137.0", "results/p4_results.json", "radii.2.radius_E_half", 0.05)
add("p4_sobol_flat_ctx", "0.701", "results/p4_sobol.csv", "flat/context/ST")
add("p4_sobol_mod_ctx", "0.763", "results/p4_sobol.csv", "mod/context/ST")
add("p4_sobol_tv_ctx", "0.748", "results/p4_sobol.csv", "tv/context/ST")
add("p4_sobol_flat_dist", "0.426", "results/p4_sobol.csv", "flat/distance/ST")
add("p4_sobol_mod_dist", "0.282", "results/p4_sobol.csv", "mod/distance/ST", 0.001)
add("p4_sobol_tv_dist", "0.339", "results/p4_sobol.csv", "tv/distance/ST")
add("p4_sobol_flat_grp", "0.187", "results/p4_sobol.csv", "flat/group_size/ST")
add("p4_sobol_mod_grp", "0.189", "results/p4_sobol.csv", "mod/group_size/ST")
add("p4_sobol_tv_grp", "0.145", "results/p4_sobol.csv", "tv/group_size/ST")
add("p4_er_flat50", "3.13", "results/p4_expected_responders.csv", "flat/50/expected_responders")
add("p4_er_mod50", "3.95", "results/p4_expected_responders.csv", "mod/50/expected_responders")
add("p4_er_tv50", "4.45", "results/p4_expected_responders.csv", "tv/50/expected_responders")
add("p4_er_flat200", "0.75", "results/p4_expected_responders.csv", "flat/200/expected_responders")
add("p4_er_mod200", "1.32", "results/p4_expected_responders.csv", "mod/200/expected_responders")
add("p4_er_tv200", "1.23", "results/p4_expected_responders.csv", "tv/200/expected_responders")
add("p4_ctx_after", "0.826", "results/p4_results.json", "context_multipliers.after")
add("p4_ctx_search", "7.461", "results/p4_results.json", "context_multipliers.searching")
# Scenario ratios and fidelity-loss percentages are reported in Table 13 (tab_sens.tex),
# not in the running text, so they are not ledger claims. The table is generated from
# results/p4_results.json by code/10_tables_post.py.

out = {"claims": claims}
(RES / "number_ledger.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {len(claims)} claims -> {RES/'number_ledger.json'}")
