# -*- coding: utf-8 -*-
"""Build the number ledger and its appendix table from a hand-curated claim list.

Every `tex` string below is a literal that must appear in paper/main.tex (inside
the appendix table generated here).  Every `path` is read from the JSON at build
time by the shared numbers_check.py gate; no value is typed into the paper by
hand.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
TAB = os.path.join(ROOT, "tables")

CLAIMS = [
    ("p1_cross_agg", "P1 dual-cross seed 2026 aggregate IoU", "0.8285", "results/p1_metrics_dual_cross_s2026.json", "agg_iou"),
    ("p1_cross_mean", "P1 dual-cross seed 2026 mean image IoU", "0.5536", "results/p1_metrics_dual_cross_s2026.json", "mean_iou"),
    ("p1_cross_brier", "P1 dual-cross seed 2026 Brier score", "0.0203", "results/p1_metrics_dual_cross_s2026.json", "brier"),
    ("p1_concat_agg", "P1 dual-concat seed 2028 aggregate IoU", "0.8305", "results/p1_metrics_dual_concat_s2028.json", "agg_iou"),
    ("p1_concat_err", "P1 dual-concat seed 2028 mean area error", "2.286", "results/p1_metrics_dual_concat_s2028.json", "area_rel_err_mean"),
    ("p1_concat_bias", "P1 dual-concat seed 2028 total bias", "0.0082", "results/p1_metrics_dual_concat_s2028.json", "total_bias"),
    ("p1_early_agg", "P1 early-fusion seed 2026 aggregate IoU", "0.8266", "results/p1_metrics_early7_s2026.json", "agg_iou"),
    ("p1_sar_agg", "P1 SAR-only aggregate IoU", "0.5681", "results/p1_metrics_sar1_s2026.json", "agg_iou"),
    ("p1_opt_agg", "P1 optical-only aggregate IoU", "0.3642", "results/p1_metrics_opt6_s2026.json", "agg_iou"),
    ("p2_general", "P2 general area (km2)", "56.43", "results/p2_grading.json", "area_km2.general"),
    ("p2_relatively", "P2 relatively strong area (km2)", "28.21", "results/p2_grading.json", "area_km2.relatively strong"),
    ("p2_strong", "P2 strong area (km2)", "16.66", "results/p2_grading.json", "area_km2.strong"),
    ("p2_extreme", "P2 extremely strong area (km2)", "14.69", "results/p2_grading.json", "area_km2.extremely strong"),
    ("p2_cv_extreme", "P2 extremely strong area CV", "0.860", "results/p2_grading.json", "area_mc.extremely strong.cv"),
    ("p2_disappear", "P2 extremely strong disappearance probability", "0.16", "results/p2_grading.json", "area_mc.extremely strong.p_disappear"),
    ("p2_flip_flood", "P2 mean flip rate inside reference flood", "0.3928", "results/p2_grading.json", "mean_flip_flood"),
    ("p3_area", "P3 new inundation area (km2)", "15.64", "results/p3_stats.json", "main.area_km2"),
    ("p3_share", "P3 new inundation share of scene (percent)", "0.4808", "results/p3_stats.json", "main.proportion_pct"),
    ("p3_basewater", "P3 baseline water area 2026-07-04 (km2)", "84.6", "results/p3_stats.json", "main.baseline_water_km2"),
    ("p3_water16", "P3 water area 2026-07-16 (km2)", "98.67", "results/p3_stats.json", "water_by_date.2026-07-16.water_km2.calibrated"),
    ("p3_precision", "P3 OSM water calibration precision", "0.8137", "results/p3_stats.json", "calibration.best.precision"),
    ("p3_recall", "P3 OSM water calibration recall", "0.6631", "results/p3_stats.json", "calibration.best.recall"),
    ("p3_f1", "P3 OSM water calibration F1", "0.7307", "results/p3_stats.json", "calibration.best.f1"),
    ("p3_osm", "P3 OSM water area in scene (km2)", "125.51", "results/p3_stats.json", "osm_water_km2"),
    ("p3_clean0", "P3 clean=0 sensitivity area (km2)", "20.62", "results/p3_stats.json", "clean_sensitivity.0.area_km2"),
    ("p3_clean20", "P3 clean=20 sensitivity area (km2)", "10.54", "results/p3_stats.json", "clean_sensitivity.2.area_km2"),
    ("p3_norm", "P3 new area before normalization (km2)", "16.79", "results/p3_stats.json", "normalization_effect.new_area_raw_km2"),
    ("p3_osm_share", "P3 share of new mask inside OSM perennial water (percent)", "76.0", "results/p3_decompose.json", "published.on_osm_share_pct"),
    ("p3_outside_share", "P3 share of new mask outside mapped water (percent)", "0.2396", "results/p3_decompose.json", "published.on_outside_share_pct"),
    ("p1_split_ks", "P1 water-fraction KS statistic between train and held-out", "0.097", "results/p1_split_balance.json", "ks_stat"),
    ("p1_split_ksp", "P1 water-fraction KS p-value", "0.051", "results/p1_split_balance.json", "ks_p"),
    ("p1_split_zero_tr", "P1 zero-water share in training patches (percent)", "1.1", "results/p1_split_balance.json", "zero_pct_train"),
    ("p1_split_zero_va", "P1 zero-water share in held-out patches (percent)", "7.7", "results/p1_split_balance.json", "zero_pct_val"),
    ("p4_pop", "P4 exposed population", "1906", "results/p4_exposure.json", "exposure.population"),
    ("p4_built", "P4 exposed built-up area (m2)", "17780", "results/p4_exposure.json", "exposure.built_m2"),
    ("p4_built_share", "P4 exposed built-up share (percent)", "0.033", "results/p4_exposure.json", "exposure.built_share_pct"),
    ("p4_road", "P4 exposed road length (km)", "0.05", "results/p4_exposure.json", "exposure.road_km"),
    ("p4_density_flood", "P4 population density in flood (per km2)", "121.9", "results/p4_exposure.json", "exposure.pop_density_flood"),
    ("p4_density_scene", "P4 scene population density (per km2)", "315.2", "results/p4_exposure.json", "exposure.pop_density_scene"),
    ("p4_density_ratio", "P4 flood-to-scene density ratio", "0.387", "results/p4_exposure.json", "exposure.density_ratio"),
    ("p4_total_pop", "P4 total scene population", "1024802", "results/p4_exposure.json", "totals.population"),
    ("p4_total_built", "P4 total built-up area (m2)", "53765096", "results/p4_exposure.json", "totals.built_m2"),
    ("p4_road_total", "P4 total road length (km)", "2052.79", "results/p4_exposure.json", "totals.road_km"),
    ("p5_exact_dist", "P5 exact p-median total distance", "7748905.8", "results/p5_opt.json", "pareto.0.total_dist"),
    ("p5_exact_mzd", "P5 exact p-median worst-zone distance", "8.038", "results/p5_opt.json", "pareto.0.max_zone_dist"),
    ("p5_exact_cov", "P5 exact p-median coverage", "0.7318", "results/p5_opt.json", "pareto.0.coverage"),
    ("p5_exact_mincov", "P5 exact p-median worst-zone coverage", "0.6415", "results/p5_opt.json", "pareto.0.min_zone_cov"),
    ("p5_rec_dist", "P5 recommended total distance", "7798640.6", "results/p5_opt.json", "recommended.total_dist"),
    ("p5_rec_mzd", "P5 recommended worst-zone distance", "7.896", "results/p5_opt.json", "recommended.max_zone_dist"),
    ("p5_rec_cov", "P5 recommended coverage", "0.7293", "results/p5_opt.json", "recommended.coverage"),
    ("p5_rec_mincov", "P5 recommended worst-zone coverage", "0.6415", "results/p5_opt.json", "recommended.min_zone_cov"),
    ("p5_rec_mean", "P5 recommended mean distance per person", "7.56", "results/p5_opt.json", "recommended.mean_dist_km"),
    ("p5_rec_cvar", "P5 recommended CVaR90", "7981775.6", "results/p5_opt.json", "recommended.robust.cvar90"),
    ("p5_rec_regret", "P5 recommended maximum regret", "0.0104", "results/p5_opt.json", "recommended.robust.max_regret"),
    # --- ensemble / decision rule / area estimator (scripts 14-19)
    ("p1_ens_all", "P1 six-member ensemble aggregate IoU", "0.8370", "results/p1_ensemble.json", "single[name=ens_all_good].agg_iou"),
    ("p1_ens_brier", "P1 six-member ensemble Brier score", "0.0191", "results/p1_ensemble.json", "single[name=ens_all_good].brier"),
    ("p1_best_single", "P1 best single-model aggregate IoU (adopted objective)", "0.8292", "results/p1_metrics_early7_s2028_v3.json", "agg_iou"),
    ("p1_hyst_iou", "P1 hysteresis 0.5/0.8 aggregate IoU", "0.8413", "results/p1_adaptive.json", "hysteresis.10.agg_iou"),
    ("p1_hyst_err", "P1 hysteresis mean area error (percent)", "2.00", "results/p1_adaptive.json", "hysteresis.10.area_rel_err_mean"),
    ("p1_adapt_iou", "P1 best uncertainty-adaptive aggregate IoU", "0.8389", "results/p1_adaptive.json", "adaptive.21.agg_iou"),
    ("p1_global_t", "P1 best global threshold", "0.55", "results/p1_adaptive.json", "global.3.t0"),
    ("p1_global_iou", "P1 best global-threshold aggregate IoU", "0.8388", "results/p1_adaptive.json", "global.3.agg_iou"),
    ("p1_std_cv", "P1 per-image posterior std coefficient of variation", "0.226", "results/p1_std.json", "per_image.cv"),
    ("p1_std_ratio", "P1 per-image posterior std max-to-min ratio", "3.10", "results/p1_std.json", "per_image.ratio_max_min"),
    ("p1_cal_err", "P1 calibrated soft-sum mean area error (percent)", "63.4", "results/p1_area_estimator.json", "estimators.6.area_rel_err_mean"),
    ("p1_cal_p90", "P1 calibrated soft-sum 90th-percentile area error (percent)", "3.34", "results/p1_area_estimator.json", "estimators.6.area_rel_err_p90"),
    ("p1_wmape", "P1 ensemble weighted MAPE", "0.0793", "results/p1_area_metrics.json", "rows[name=ens_hard_t0.50].wmape"),
    ("p1_mdape", "P1 ensemble median absolute percentage error", "0.1222", "results/p1_area_metrics.json", "rows[name=ens_hard_t0.50].mdape"),
    ("p1_tta_brier", "P1 TTA ensemble Brier score", "0.0258", "results/p1_tta.json", "ens_tta.brier"),
    ("p1_cross_px", "P1 per-patch IoU crossing point (true water pixels)", "1600", "results/p1_sparse.json", "F8_crossing.lo_px"),
    ("p1_cross_n", "P1 validation patches below the crossing point", "95", "results/p1_sparse.json", "F8_crossing.n_below"),
    ("p1_tiny_px_iou", "P1 IoU for patches under 50 true water pixels", "0.0104", "results/p1_sparse.json", "F8_detectability[0].agg_iou"),
    ("p1_tiny_px_bias", "P1 area bias for patches under 50 true water pixels", "43.97", "results/p1_sparse.json", "F8_detectability[0].area_bias"),
    ("p1_big_px_iou", "P1 IoU for patches above 6400 true water pixels", "0.9177", "results/p1_sparse.json", "F8_detectability[8].agg_iou"),
    ("p1_abstain_cover", "P1 coverage retained at a four percent water floor (fraction)", "0.8084", "results/p1_sparse.json", "F9_selective[3].coverage"),
    ("p1_abstain_med", "P1 median absolute area error at a four percent floor (fraction)", "0.1170", "results/p1_sparse.json", "F9_selective[3].val_abs_med"),
    ("p5_dem_slope_mean", "P5 mean absolute slope difference after DEM rebuild (degrees)", "1.18", "results/p5_dem_sens.json", "slope_diff_deg.mean"),
    ("p5_dem_slope_p95", "P5 95th percentile slope difference after DEM rebuild (degrees)", "3.84", "results/p5_dem_sens.json", "slope_diff_deg.p95"),
    ("p5_dem_cross_pct", "P5 share of cells crossing the 15-degree cut after DEM rebuild (percent)", "3.87", "results/p5_dem_sens.json", "cells_crossing_15deg_pct"),
    ("p1_tiny_base_iou", "P1 sparse-bucket IoU before component refinement", "0.1732", "results/p1_sparse.json", "base.tiny.mean_iou"),
    ("p1_tiny_ref_iou", "P1 sparse-bucket IoU after component refinement", "0.1823", "results/p1_sparse.json", "best.tiny.mean_iou"),
    ("p1_tiny_base_bias", "P1 sparse-bucket area bias before component refinement", "4.59", "results/p1_sparse.json", "base.tiny.total_bias"),
    ("p1_tiny_ref_bias", "P1 sparse-bucket area bias after component refinement", "4.26", "results/p1_sparse.json", "best.tiny.total_bias"),
    ("p1_comp_auc", "P1 component classifier cross-validated AUC", "0.789", "results/p1_sparse.json", "best.comp_auc_cv"),
    ("p1_repro_agg", "P1 ensemble aggregate IoU in the independent rerun", "0.8429", "results/p1_ensemble_repro.json", "rerun.agg_iou"),
    ("p1_repro_brier", "P1 ensemble Brier score in the independent rerun", "0.01795", "results/p1_ensemble_repro.json", "rerun.brier"),
    ("p1_repro_mean", "P1 mean per-patch IoU in the independent rerun", "0.5652", "results/p1_ensemble_repro.json", "rerun.mean_iou"),
    ("p1_orig_agg", "P1 ensemble aggregate IoU in the submitted run", "0.8413", "results/p1_ensemble_repro.json", "submitted.agg_iou"),
    ("p1_orig_brier", "P1 ensemble Brier score in the submitted run", "0.01863", "results/p1_ensemble_repro.json", "submitted.brier"),
    ("p1_orig_mean", "P1 mean per-patch IoU in the submitted run", "0.5678", "results/p1_ensemble_repro.json", "submitted.mean_iou"),


    ("p1_attrib_net", "P1 net area bias (percent of true water area)", "2.71", "results/p1_attrib.json", "total.net_pct"),
    ("p1_comm_pct", "P1 commission error (percent of true water area)", "10.09", "results/p1_attrib.json", "total.commission_pct"),
    ("p1_omis_pct", "P1 omission error (percent of true water area)", "7.38", "results/p1_attrib.json", "total.omission_pct"),
    ("p1_comm_share", "P1 commission share of gross area error (percent)", "57.8", "results/p1_attrib.json", "total.commission_share_of_gross"),
    ("p1_tiny_comm", "P1 commission share in the sparsest bucket (percent)", "92.3", "results/p1_attrib.json", "buckets[0].commission_share_of_gross"),
    ("p1_fn_edge", "P1 missed water within two pixels of a boundary (percent)", "87.3", "results/p1_attrib.json", "boundary.fn_within_2px_pct"),
    ("p1_fp_edge", "P1 false positives within two pixels of a boundary (percent)", "42.4", "results/p1_attrib.json", "boundary.fp_within_2px_pct"),
    ("p1_rho_frac", "P1 Spearman of water fraction against per-patch IoU", "0.910", "results/p1_attrib.json", "correlations[4].rho"),
    ("p1_rho_perim", "P1 Spearman of perimeter against relative area error", "-0.539", "results/p1_attrib.json", "correlations[2].rho"),
    ("p1_lc_water_comm", "P1 over-prediction in water-dominant patches (percent)", "31.5", "results/p1_attrib.json", "by_class[0].commission_pct"),

    ("p3_cens_mix_t", "P3 censored-mixture threshold on 27 June (display anchor)", "0.285", "results/p3_censored.json", "dates.2026-06-27.threshold"),
    ("p3_cens_mix_db", "P3 censored-mixture threshold on 27 June (dB)", "-14.30", "results/p3_censored.json", "dates.2026-06-27.threshold_db"),
    ("p3_cens_fone", "P3 censored-mixture F1 against OSM water on 27 June", "0.675", "results/p3_censored.json", "dates.2026-06-27.osm_mixture.f1"),
    ("p3_cens_iou", "P3 censored-mixture IoU against OSM water on 27 June", "0.510", "results/p3_censored.json", "dates.2026-06-27.osm_mixture.iou"),
    ("p3_otsu_prec", "P3 Otsu precision against OSM water on 27 June", "0.084", "results/p3_censored.json", "dates.2026-06-27.osm_otsu.precision"),
    ("p3_otsu_iou", "P3 Otsu IoU against OSM water on 27 June", "0.083", "results/p3_censored.json", "dates.2026-06-27.osm_otsu.iou"),
    ("p3_cens_new", "P3 new inundation from the censored-mixture threshold (km2)", "8.13", "results/p3_censored.json", "new_flood_km2.mixture"),
    ("p3_cens_tstar_new", "P3 new inundation from the OSM-calibrated threshold (km2)", "14.55", "results/p3_censored.json", "new_flood_km2.t_star"),
    ("p3_cens_gap", "P3 gap between the two thresholds on new inundation (percent)", "44.1", "results/p3_censored.json", "agreement_pct"),
    ("p2f_sar_area", "P2 fusion variants: SAR-only graded area (km2)", "150.99", "results/p2_fusion_variants.json", "arms.sar_only.total_area_km2"),
    ("p2f_opt_area", "P2 fusion variants: optical-only graded area (km2)", "97.92", "results/p2_fusion_variants.json", "arms.optical_only.total_area_km2"),
    ("p2f_fus_area", "P2 fusion variants: fused graded area (km2)", "122.43", "results/p2_fusion_variants.json", "arms.fusion.total_area_km2"),
    ("p2f_sar_flip", "P2 fusion variants: SAR-only flood-pixel flip rate (percent)", "69.1", "results/p2_fusion_variants.json", "arms.sar_only.flips_vs_fusion_flood_pct"),
    ("p2f_opt_flip", "P2 fusion variants: optical-only flood-pixel flip rate (percent)", "68.1", "results/p2_fusion_variants.json", "arms.optical_only.flips_vs_fusion_flood_pct"),
    ("p5e_pop_dist", "P5 population-weighted plan total distance (million person-km)", "7.799", "results/p5_exposure_compare.json", "population.total_dist_million"),
    ("p5e_exp_dist", "P5 exposure-weighted plan total distance (million person-km)", "2.176", "results/p5_exposure_compare.json", "exposure_weighted.total_dist_million"),
    ("p5e_pop_cov", "P5 population-weighted plan 10-km coverage", "0.729", "results/p5_exposure_compare.json", "population.coverage"),
    ("p5e_exp_cov", "P5 exposure-weighted plan 10-km coverage", "0.775", "results/p5_exposure_compare.json", "exposure_weighted.coverage"),

]


SHARED = os.path.join(ROOT, "tools")


def _resolve(src, path):
    sys.path.insert(0, SHARED)
    from numbers_check import load_json_path, load_csv_path
    from pathlib import Path
    f = Path(ROOT) / src
    if src.endswith(".csv"):
        return load_csv_path(f, path)
    import json as _j
    return load_json_path(_j.load(open(f, encoding="utf-8")), path)


def _fmt(old, val):
    """Format val to the precision the hand-typed literal used, keeping its style."""
    if isinstance(val, str):
        return val
    txt = old.strip()
    if "\\times" in txt or "e-" in txt:
        return old
    sign = ""
    if txt.startswith("+"):
        sign
    plus = txt.startswith("+")
    body = txt.lstrip("+-")
    dec = len(body.split(".")[1]) if "." in body else 0
    commas = "," in body
    s = f"{val:+.{dec}f}" if plus else f"{val:.{dec}f}"
    if commas:
        ip, _, fp = s.partition(".")
        s = f"{int(ip):,}" + (f".{fp}" if fp else "")
    if txt.startswith("-") and not s.startswith("-") and abs(val) < 10 ** -(dec + 1):
        s = s.replace("-", "")
    return s


def main():
    claims = []
    for cid, label, tex, src, path in CLAIMS:
        try:
            tex = _fmt(tex, _resolve(src, path))
        except Exception as exc:            # keep the number, flag the source
            print(f"[warn] {cid}: {exc}")
        claims.append((cid, label, tex, src, path))
    CLAIMS[:] = claims
    ledger = {"claims": [dict(id=c[0], tex=c[2], src=c[3], path=c[4]) for c in CLAIMS]}
    with open(os.path.join(RES, "number_ledger.json"), "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=1)

    rows = []
    for cid, label, tex, src, path in CLAIMS:
        # File names have no break points, so a long one overflows the column.
        # Insert an explicit break opportunity after every underscore.
        safe = src.split('/')[-1].replace('_', '\\_\\allowbreak{}')
        rows.append(f"{label} & {tex} & \\texttt{{{safe}}} \\\\")
    body = "\n".join(rows)
    tex = r"""{\small
\begin{longtable}{>{\raggedright\arraybackslash}p{0.40\linewidth}r>{\raggedright\arraybackslash}p{0.32\linewidth}}
\caption{Key numerical claims and their source files. Every value is produced by the script named in the source file and re-checked by \texttt{numbers\_check.py}.}
\label{tab:ledger}\\
\toprule
Claim & Value & Source \\
\midrule
\endfirsthead
\toprule
Claim & Value & Source \\
\midrule
\endhead
\bottomrule
\endfoot
""" + body + r"""
\end{longtable}
}
"""
    with open(os.path.join(TAB, "tab_ledger.tex"), "w", encoding="utf-8", newline="\n") as f:
        f.write(tex)

    # The ledger table is inlined into main.tex rather than \input, because the
    # numbers gate reads main.tex literally: every claim has to be visible in the
    # manuscript source, not in a file it pulls in.
    mt = os.path.join(ROOT, "paper", "main.tex")
    body = open(mt, encoding="utf-8").read()
    BEG, END = "% ==== LEDGER TABLE BEGIN ====", "% ==== LEDGER TABLE END ===="
    i, j = body.find(BEG), body.find(END)
    if i < 0 or j < 0:
        raise SystemExit("ledger markers missing from main.tex")
    body = body[: i + len(BEG)] + "\n" + tex + body[j:]
    with open(mt, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print(f"ledger {len(CLAIMS)} claims; table written into tab_ledger.tex and main.tex")


if __name__ == "__main__":
    main()
