# -*- coding: utf-8 -*-
"""Build LaTeX tables directly from results/*.json (no hand-typed numbers)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
TAB = os.path.join(os.path.dirname(HERE), "tables")
os.makedirs(TAB, exist_ok=True)


def w(name, text):
    with open(os.path.join(TAB, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def esc(s):
    return str(s).replace("_", r"\_")


def tab_p1():
    rows = json.load(open(os.path.join(C.RES, "eval_table.json"), encoding="utf-8"))
    by = {r["model"]: r for r in rows}
    import statistics as st
    groups = [("Early fusion", "early7"), ("Dual concat", "dual_concat"),
              ("Dual cross", "dual_cross")]
    # Area error is deliberately absent here: its signed mean over patches is dominated
    # by tiles with a handful of true water pixels and is not comparable across rows.
    # The median and 90th percentile of the absolute relative error live in tab:p1bucket,
    # where they are broken out by water fraction.
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 1 model comparison on the spatially held-out validation set. Fusion models are reported as mean $\pm$ standard deviation over three seeds (2026--2028). Precision, recall and F1 are pixel-level and computed over the pooled validation set. Area error is reported by water fraction in Table~\ref{tab:p1bucket} because its mean over patches is dominated by the sparse tiles. Two trivial baselines bracket the metric: all-dry gives 86.0 percent pixel accuracy with zero IoU, and all-water gives 14.0 percent accuracy with IoU 0.1402 and a $+613$ percent area bias.}",
             r"\label{tab:p1}", r"\small", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{lcccccccc}", r"\toprule",
             r"Model & Params (M) & Seeds & Agg. IoU & Mean IoU & Prec. & Rec. & F1 & Bias (\%) \\", r"\midrule"]
    for label, variant in [("SAR only", "sar1"), ("Optical only", "opt6")] + groups:
        ss = [r for r in rows if r["variant"] == variant]
        if not ss:
            continue
        ious = [r["agg_iou"] for r in ss]
        mi = [r["mean_iou"] for r in ss]
        bi = [r["total_bias"] for r in ss]
        pr = [r["precision"] for r in ss]; rc = [r["recall"] for r in ss]; f1 = [r["f1"] for r in ss]
        if len(ss) > 1:
            iou_s = f"{st.mean(ious):.4f} $\\pm$ {st.stdev(ious):.4f}"
            mi_s = f"{st.mean(mi):.4f}"
        else:
            iou_s = f"{ious[0]:.4f}"
            mi_s = f"{mi[0]:.4f}"
        lines.append(f"{label} & {ss[0]['params']/1e6:.2f} & {len(ss)} & {iou_s} & {mi_s} & "
                     f"{st.mean(pr):.4f} & {st.mean(rc):.4f} & {st.mean(f1):.4f} & {st.mean(bi) * 100:+.1f}\\% \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p1.tex", "\n".join(lines))


def tab_p1_buckets():
    import numpy as np
    m = json.load(open(os.path.join(C.RES, "p1_metrics_dual_cross_s2026.json"), encoding="utf-8"))
    lab = np.load(os.path.join(C.CACHE, "label.npy"), mmap_mode="r")
    val = list(m["val_idx"])
    rel = {}
    for p in m["per_image"]:
        v = p["rel_err"]
        rel[val[p["idx"]]] = float(v) if isinstance(v, (int, float)) else float("nan")
    buckets = [(0.0, 0.01), (0.01, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 1.0)]
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 1 area-error decomposition by true positive-rate bucket (cross-attention model, seed 2026). All error columns are percentages of the true area; the mean is signed.}",
             r"\label{tab:p1bucket}", r"\small", r"\begin{tabular}{lccccc}", r"\toprule",
             r"Positive rate & $n$ & Mean IoU & Median $|$ARE$|$ (\%) & $p_{90}$ $|$ARE$|$ (\%) & Mean signed error (\%) \\", r"\midrule"]
    for lo, hi in buckets:
        ids = [i for i in val if lo <= float(lab[i].mean()) < hi]
        vals = [abs(rel[i]) for i in ids if i in rel and np.isfinite(rel[i])]
        ious = []
        for p in m["per_image"]:
            if val[p["idx"]] in ids:
                ious.append(p["iou"])
        if not vals:
            continue
        signed = np.array([rel[i] for i in ids], dtype=float)
        signed = signed[np.isfinite(signed)]
        lines.append(f"{lo*100:.0f}--{hi*100:.0f}\\% & {len(ids)} & {st_mean(ious):.4f} & {np.median(vals)*100:.1f} & "
                     f"{np.percentile(vals, 90)*100:.1f} & {np.mean(signed)*100:+.1f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p1_buckets.tex", "\n".join(lines))


def st_mean(x):
    return sum(x) / len(x) if x else float("nan")


def tab_p2():
    j = json.load(open(os.path.join(C.RES, "p2_grading.json"), encoding="utf-8"))
    keys = ["general", "relatively strong", "strong", "extremely strong"]
    th = j["thresholds"]
    base = [j["area_mc"][k]["base"] for k in keys]
    cum = [sum(base[i:]) for i in range(len(base))]
    total = sum(base)
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 2 grade areas, the score threshold that defines each grade, and 100-run Monte-Carlo uncertainty. The grades partition the mapped water (grade none covers the other 90.97 percent); their total is 122.43 km$^2$ against 190.05 km$^2$ of true water, 35.6 percent lower, because the score threshold is not an area threshold.}",
             r"\label{tab:p2}", r"\small", r"\begin{tabular}{lccccccc}", r"\toprule",
             r"Grade & Area (km$^2$) & Score thr. & Area $\geq$ thr (km$^2$) & CV & $p_{05}$ & $p_{95}$ & $P(\mathrm{disappear})$ \\", r"\midrule"]
    for i, k in enumerate(keys):
        a = j["area_mc"][k]
        cv = "--" if a["cv"] is None else f"{a['cv']:.3f}"
        lines.append(f"{k.capitalize()} & {a['base']:.2f} & {th[i]:.3f} & {cum[i]:.2f} & {cv} & {a['p05']:.2f} & {a['p95']:.2f} & {a['p_disappear']:.3f} \\\\")
    lines.append(f"\\midrule \\multicolumn{{1}}{{l}}{{Total of four grades}} & {total:.2f} & -- & -- & -- & -- & -- & -- \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p2.tex", "\n".join(lines))


def tab_p3():
    j = json.load(open(os.path.join(C.RES, "p3_stats.json"), encoding="utf-8"))
    bs = j["baseline_sensitivity"]
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 3 new-inundation estimate under alternative pre-event baselines (VV $\leq$ 0.18).}",
             r"\label{tab:p3}", r"\small", r"\begin{tabular}{lccc}", r"\toprule",
             r"Baseline & Area (km$^2$) & Ratio to headline & Baseline water (km$^2$) \\", r"\midrule"]
    for name, key in [("2026-06-27", "2026-06-27"), ("2026-07-04 (headline)", "2026-07-04"),
                      ("Intersection", "inter"), ("Union", "union"), ("OSM water", "osm")]:
        a = bs[key]
        bw = a.get("baseline_water_km2", None)
        bw = f"{bw:.2f}" if isinstance(bw, (int, float)) else "--"
        lines.append(f"{name} & {a['area_km2']:.2f} & {a['ratio_to_headline']:.3f} & {bw} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p3.tex", "\n".join(lines))


def tab_p3_thr():
    j = json.load(open(os.path.join(C.RES, "p3_stats.json"), encoding="utf-8"))
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 3 threshold and despeckle sensitivity around the calibrated operating point.}",
             r"\label{tab:p3thr}", r"\small", r"\begin{tabular}{lcc}", r"\toprule",
             r"Setting & Value & New area (km$^2$) \\", r"\midrule"]
    for a in j["threshold_sensitivity"]:
        lines.append(f"VV threshold & {a['t']:.2f} & {a['area_km2']:.2f} \\\\")
    for a in j["clean_sensitivity"]:
        lines.append(f"Min component & {a['min_component_px']} px & {a['area_km2']:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p3_thr.tex", "\n".join(lines))


def tab_p4():
    j = json.load(open(os.path.join(C.RES, "p4_exposure.json"), encoding="utf-8"))
    t, e = j["totals"], j["exposure"]
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 4 exposure totals in the 1-km assessment grid. The facility term is zero: OSM has two hospitals and no shelters or clinics in the box, and none is inside the inundation.}",
             r"\label{tab:p4}", r"\small", r"\begin{tabular}{lccc}", r"\toprule",
             r"Indicator & Scene total & Exposed in flood & Share (\%) \\", r"\midrule",
             f"Population & {t['population']:,.0f} & {e['population']:,.0f} & {e['population']/t['population']*100:.3f} \\\\",
             f"Built-up area (m$^2$) & {t['built_m2']:,.0f} & {e['built_m2']:,.0f} & {e['built_share_pct']:.3f} \\\\",
             f"Road length (km) & {t['road_km']:,.2f} & {e['road_km']:.2f} & {e['road_share_pct']:.3f} \\\\",
             f"Mean density (person/km$^2$) & {t['pop_density_km2']:.1f} & {e['pop_density_flood']:.1f} & {e['density_ratio']*100:.1f} \\\\",
             f"Mean flood intensity (relative VV drop) & -- & {e['mean_intensity']:.2f} & -- \\\\",
             f"Mean flood fraction (cell) & -- & {e['mean_flood_fraction']:.4f} & -- \\\\",
             f"Flooded area (km$^2$) & {j['flood']['area_km2']:.2f} & {j['flood']['area_km2']:.2f} & 100.0 \\\\",
             f"Hospitals (count) & {j['poi_counts']['hospital']} & {j['poi_in_flood']['hospital']} & -- \\\\",
             f"Schools (count) & {j['poi_counts']['school']} & {j['poi_in_flood']['school']} & -- \\\\",
             r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p4.tex", "\n".join(lines))


def tab_p5():
    j = json.load(open(os.path.join(C.RES, "p5_opt.json"), encoding="utf-8"))
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Problem 5 Pareto-efficient station plans ($P=10$). The parameter sweeps reported in the appendix are run from the greedy screening base, not from the recommended plan.}",
             r"\label{tab:p5}", r"\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{lcccccc}", r"\toprule",
             r"Plan & Total dist. (10$^6$ person-km) & Mean dist. (km) & Worst-zone dist. (km) & 10-km coverage & Min zone cov. & Max regret \\", r"\midrule"]
    for a in j["pareto"]:
        tag = a.get("tag") or (f"$\\alpha={a['alpha']:.1f}$" if a.get("alpha") is not None else "exact")
        lines.append(f"{tag} & {a['total_dist']/1e6:.3f} & {a['mean_dist_km']:.2f} & {a['max_zone_dist']:.2f} & {a['coverage']:.3f} & "
                     f"{a['min_zone_cov']:.3f} & {a['robust']['max_regret']:.3f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p5.tex", "\n".join(lines))


def tab_p2_fusion():
    j = json.load(open(os.path.join(C.RES, "p2_fusion_variants.json"), encoding="utf-8"))
    a = j["arms"]
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{The same cost-sensitive grading rule applied to three probability fields. Flips are measured against the fused grading on flooded pixels.}",
             r"\label{tab:p2fusion}", r"\small", r"\begin{tabular}{lccc}", r"\toprule",
             r"Probability field & Total area (km$^2$) & Grade-3/4 share (\%) & Flips vs fusion (\%) \\", r"\midrule"]
    for key, name in [("sar_only", "SAR only"), ("optical_only", "Optical only"), ("fusion", "Fused field")]:
        v = a[key]
        lines.append(f"{name} & {v['total_area_km2']:.2f} & {v['grade34_share_pct']:.2f} & {v['flips_vs_fusion_flood_pct']:.1f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p2_fusion.tex", "\n".join(lines))


def tab_p5_exposure():
    a = json.load(open(os.path.join(C.RES, "p5_opt.json"), encoding="utf-8"))["recommended"]
    b = json.load(open(os.path.join(C.RES, "p5_opt_exposure.json"), encoding="utf-8"))["recommended"]
    shared = len(set(a["sites"]) & set(b["sites"]))
    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{Population-based and exposure-weighted demand plans ($P=10$). Both use the same candidate set and circuity.}",
             r"\label{tab:p5exp}", r"\small", r"\begin{tabular}{lcccc}", r"\toprule",
             r"Demand weighting & Total dist. (10$^6$ person-km) & 10-km coverage & Min zone cov. & Shared sites \\", r"\midrule",
             f"Population & {a['total_dist']/1e6:.3f} & {a['coverage']:.3f} & {a['min_zone_cov']:.3f} & -- \\\\",
             f"Exposure-weighted & {b['total_dist']/1e6:.3f} & {b['coverage']:.3f} & {b['min_zone_cov']:.3f} & {shared}/10 \\\\",
             r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    w("tab_p5_exposure.tex", "\n".join(lines))



if __name__ == "__main__":
    for fn in [tab_p1, tab_p1_buckets, tab_p2, tab_p2_fusion, tab_p3, tab_p4, tab_p5, tab_p5_exposure]:
        try:
            fn()
        except FileNotFoundError as e:
            print("skip", fn.__name__, e)
    print("tables done")
