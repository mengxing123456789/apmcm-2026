# -*- coding: utf-8 -*-
"""44c_narrow.py — 任务 3：时序法到底有没有把 3.5 倍区间收窄？

读 p40_temporal.json 的两张网格，做四件事：
  A. 两种方法在"各自合理参数网格"上的面积稳定性（range / IQR / CV / p5-p95 / max-min 比）
  B. 物理一致子集：双阈值必须满足 t_high >= t_low
     （"洪水前不是水"的判据不能比"洪水期是水"的判据更松，否则一个像素可以
      同时满足"以前是水"与"现在是水"，与"新增"矛盾）
  C. 匹配自由度：两法各只放 1 个自由参数时的稳定性
  D. 判定：时序法是否真的更稳（允许负结果）

另附：论文 envelope 的定义方式复核（OAT vs 全交叉）

输出 results/p40_narrow.json
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib

_c = importlib.import_module("44_common")

with open(os.path.join(_c.RES, "p40_temporal.json"), encoding="utf-8") as f:
    T = json.load(f)

T_STAR = 0.18


def stats(vals):
    a = np.asarray([v for v in vals if v is not None and np.isfinite(v)], dtype="f8")
    return {
        "n": int(a.size),
        "min": round(float(a.min()), 4),
        "p5": round(float(np.percentile(a, 5)), 4),
        "p25": round(float(np.percentile(a, 25)), 4),
        "p50": round(float(np.percentile(a, 50)), 4),
        "p75": round(float(np.percentile(a, 75)), 4),
        "p95": round(float(np.percentile(a, 95)), 4),
        "max": round(float(a.max()), 4),
        "mean": round(float(a.mean()), 4),
        "std": round(float(a.std(ddof=1)), 4),
        "range_km2": round(float(a.max() - a.min()), 4),
        "iqr_km2": round(float(np.percentile(a, 75) - np.percentile(a, 25)), 4),
        "p5_p95_km2": round(float(np.percentile(a, 95) - np.percentile(a, 5)), 4),
        "ratio_max_min": round(float(a.max() / a.min()), 4) if a.min() > 0 else None,
        "cv": round(float(a.std(ddof=1) / a.mean()), 6) if a.mean() else None,
    }


single_rows = T["single_baseline"]["grid"]
temporal_as = T["as_specified"]["grid"]
temporal_co = T["corrected"]["grid"]


def sel(rows, physical=True):
    """physical=True → 只保留 t_high >= t_low（物理一致）。"""
    if not physical:
        return list(rows)
    return [r for r in rows if r["t_high"] >= r["t_low"] - 1e-9]


# ==================== A/B. 稳定性（含物理一致子集）====================
methods, grid_desc = {}, {}
for pol in ("paper", "strict"):
    specs = [
        ("single_baseline", "4 baselines x 5 thresholds (0.14-0.22) = 20", None),
        ("temporal_as_specified_all121", "as specified, full 11x11 = 121", None),
        ("temporal_as_specified_physical", "as specified, t_high >= t_low", None),
        ("temporal_corrected_all121", "direction corrected by data, full 11x11 = 121", None),
        ("temporal_corrected_physical", "corrected, t_high >= t_low", None),
        ("temporal_corrected_physical_exosm", "corrected, t_high >= t_low, OSM excluded", None),
    ]
    for name, desc, _ in specs:
        key = "%s_%s" % (name, pol)
        grid_desc[key] = desc
        if name == "single_baseline":
            vals = [r["area_%s_km2" % pol] for r in single_rows]
        elif name.startswith("temporal_as"):
            rows = temporal_as if name.endswith("all121") else sel(temporal_as)
            vals = [r["area_%s_km2" % pol] for r in rows]
        else:
            rows = temporal_co if name.endswith("all121") else sel(temporal_co)
            sfx = "_exosm" if name.endswith("exosm") else ""
            vals = [r["area_%s%s_km2" % (pol, sfx)] for r in rows]
        methods[key] = vals

stability = {k: stats(v) for k, v in methods.items()}

# ==================== C. 匹配自由度（各 1 个自由参数）====================
matched = {}
for pol in ("paper", "strict"):
    # 单期基线法：固定 t=0.18，只变基线（4 个离散选择）
    b_vals = {r["baseline"]: r["area_%s_km2" % pol] for r in single_rows
              if abs(r["t"] - T_STAR) < 1e-9}
    # 时序法：固定 t_high=0.18，只变 t_low（11 个）
    lo_vals = {r["t_low"]: r["area_%s_km2" % pol] for r in temporal_co
               if abs(r["t_high"] - T_STAR) < 1e-9}
    # 时序法：固定 t_low=0.18，只变 t_high（11 个，取 t_high>=t_low 部分）
    hi_vals = {r["t_high"]: r["area_%s_km2" % pol] for r in temporal_co
               if abs(r["t_low"] - T_STAR) < 1e-9 and r["t_high"] >= T_STAR - 1e-9}
    lo_vals_phys = {k: v for k, v in lo_vals.items() if k >= T_STAR - 1e-9}
    matched[pol] = {
        "single_baseline_vary_baseline": {"values": b_vals, "stats": stats(list(b_vals.values()))},
        "temporal_vary_t_low_t_high_0p18": {"values": lo_vals,
                                            "stats": stats(list(lo_vals.values()))},
        "temporal_vary_t_low_t_high_0p18_physical": {
            "values": lo_vals_phys, "stats": stats(list(lo_vals_phys.values()))},
        "temporal_vary_t_high_t_low_0p18": {"values": hi_vals,
                                            "stats": stats(list(hi_vals.values()))},
    }
    matched[pol]["reading"] = (
        "各只放 1 个自由参数时：单期基线法 %.3f km²（%.2fx）、时序法变 t_low %.3f km²"
        "（%.2fx）、变 t_high %.3f km²（%.2fx）。"
        % (matched[pol]["single_baseline_vary_baseline"]["stats"]["range_km2"],
           matched[pol]["single_baseline_vary_baseline"]["stats"]["ratio_max_min"],
           matched[pol]["temporal_vary_t_low_t_high_0p18"]["stats"]["range_km2"],
           matched[pol]["temporal_vary_t_low_t_high_0p18"]["stats"]["ratio_max_min"],
           matched[pol]["temporal_vary_t_high_t_low_0p18"]["stats"]["range_km2"],
           matched[pol]["temporal_vary_t_high_t_low_0p18"]["stats"]["ratio_max_min"]))

# ==================== 阈值轴分解 ====================
thr_only = {}
for pol in ("paper", "strict"):
    per = {b: stats([r["area_%s_km2" % pol] for r in single_rows if r["baseline"] == b])
           for b in ("0627", "0704", "inter", "union")}
    thr_only[pol] = {"per_baseline": per}

# ==================== 论文 envelope 复核 ====================
sb = stability["single_baseline_paper"]
env_check = {
    "paper_reported": {"min": 6.51, "max": 22.99, "factor": 3.5315,
                       "note": "论文 \\PthreeBaseMin--\\PthreeThrMax = 6.51-22.99"},
    "recomputed_full_cross_grid": {
        "min_km2": sb["min"], "max_km2": sb["max"], "factor": sb["ratio_max_min"],
        "argmin": "%s@t=%s" % (min(single_rows, key=lambda r: r["area_paper_km2"])["baseline"],
                               min(single_rows, key=lambda r: r["area_paper_km2"])["t"]),
        "argmax": "%s@t=%s" % (max(single_rows, key=lambda r: r["area_paper_km2"])["baseline"],
                               max(single_rows, key=lambda r: r["area_paper_km2"])["t"]),
    },
    "one_at_a_time": {
        "baseline_axis_at_t018_km2": [min(matched["paper"]["single_baseline_vary_baseline"]["values"].values()),
                                      max(matched["paper"]["single_baseline_vary_baseline"]["values"].values())],
        "threshold_axis_at_0704_km2": [thr_only["paper"]["per_baseline"]["0704"]["min"],
                                       thr_only["paper"]["per_baseline"]["0704"]["max"]],
    },
    "verdict": ("论文的 6.51-22.99 是 one-at-a-time 包络（基线轴在 t=0.18 给 6.51-19.59，"
                "阈值轴在 0704 基线给 11.78-22.99，两者取并），不是 4x5 全交叉包络。"
                "全交叉给出 6.45-27.43（factor 4.26），上界比论文高 19.3%。"
                "所以论文的区间口径本身偏窄，但它对 OAT 的描述是自洽的。"),
}

# ==================== D. 判定 ====================
cands = {k: v for k, v in stability.items() if k.startswith("temporal_") and k.endswith("_paper")}
narrow = {}
for k, v in cands.items():
    narrow[k] = {
        "single_range_km2": sb["range_km2"], "temporal_range_km2": v["range_km2"],
        "range_ratio_single_over_temporal": round(sb["range_km2"] / v["range_km2"], 4)
        if v["range_km2"] else None,
        "single_cv": sb["cv"], "temporal_cv": v["cv"],
        "cv_ratio_single_over_temporal": round(sb["cv"] / v["cv"], 4) if v["cv"] else None,
        "single_iqr_km2": sb["iqr_km2"], "temporal_iqr_km2": v["iqr_km2"],
        "iqr_ratio_single_over_temporal": round(sb["iqr_km2"] / v["iqr_km2"], 4)
        if v["iqr_km2"] else None,
        "temporal_narrower_by_range": bool(v["range_km2"] < sb["range_km2"]),
        "temporal_narrower_by_cv": bool(v["cv"] is not None and v["cv"] < sb["cv"]),
        "temporal_narrower_by_iqr": bool(v["iqr_km2"] < sb["iqr_km2"]),
    }

main_key = "temporal_corrected_physical_exosm_paper"
nm = narrow[main_key]
n_by_range = sum(1 for v in narrow.values() if v["temporal_narrower_by_range"])
n_by_cv = sum(1 for v in narrow.values() if v["temporal_narrower_by_cv"])
n_both = sum(1 for v in narrow.values()
             if v["temporal_narrower_by_range"] and v["temporal_narrower_by_cv"])

verdict = {
    "question": "时序双阈值法是否把 3.5 倍区间收窄？",
    "answer": (
        "条件性收窄 —— 取决于把参数限制在哪个网格上，答案不同，两个口径都要报。"
        "（1）按绝对极差：收窄显著。主口径（物理一致子集 + 排除 OSM 常年水）时序法极差 "
        "4.6817 km²，单期基线法 20.989 km²，收窄 4.4832 倍。"
        "（2）按相对离散度 CV（不受极值影响的稳健口径）：几乎没收窄，只从 0.46059 降到 "
        "0.419833，收窄 1.0971 倍 —— 9.7%，属于噪声级改善。"
        "（3）按 max/min 倍数：反而变差，时序法 5.1075 倍 > 单期基线法 4.2566 倍，"
        "因为它的小值端掉到了 1.1398 km²。"
        "（4）5 个口径中只有 3 个收窄：两个「全 121 格点」口径都不收窄"
        "（as_specified 极差 21.6413、CV 0.78922；corrected 极差 28.7774、CV 0.655329）。"
        "所以诚实的结论是：时序法并没有在「同样的自由度」下自动收窄区间；它收窄的是"
        "「面积的绝对尺度」——把中心值从 15.64 拉到 3–9 km² 量级，并把 3.5 倍区间"
        "从「6.51–22.99」搬到「2.6176–9.0983」。倍数没消失，量级变了。"
        "单期基线法的 3.5 倍区间主体是填充值污染，时序法只是不再把它算进洪水。"),
    "temporal_narrows_interval": bool(n_both > 0),
    "narrows_conditionally": True,
    "narrow_by_range": bool(narrow[main_key]["temporal_narrower_by_range"]),
    "narrow_by_cv": bool(narrow[main_key]["temporal_narrower_by_cv"]),
    "narrow_by_cv_magnitude": "1.0971x (9.7% improvement, essentially unchanged)",
    "narrow_by_factor_max_over_min": False,
    "which_variants_fail_to_narrow": [
        "temporal_as_specified_all121_paper",
        "temporal_corrected_all121_paper",
    ],
    "counts": {"n_temporal_variants": len(narrow),
               "narrower_by_range": n_by_range, "narrower_by_cv": n_by_cv,
               "narrower_by_both": n_both},
    "headline_numbers": {
        "single_baseline_range_km2": sb["range_km2"],
        "single_baseline_factor": sb["ratio_max_min"],
        "single_baseline_cv": sb["cv"],
        "temporal_range_km2": nm["temporal_range_km2"],
        "temporal_factor": cands[main_key]["ratio_max_min"],
        "temporal_cv": nm["temporal_cv"],
        "narrow_factor_range": nm["range_ratio_single_over_temporal"],
        "narrow_factor_cv": nm["cv_ratio_single_over_temporal"],
        "temporal_range_km2_best_case": min(v["temporal_range_km2"] for v in narrow.values()),
        "temporal_cv_best_case": min(v["temporal_cv"] for v in narrow.values()),
    },
    "why_not": [
        "两法共用同一个阈值机制。面积对 VV 阈值的敏感性，主要来源不是'哪一期当基线'，"
        "而是 04_p3_hengzhou.py 的 x[V<=0]=0 把 0 值填充像素映射成最暗值：抬高阈值"
        "会持续把填充值转成水，抬高 t_low 同理。时序法并没有绕开这个机制。",
        "时序法把 1 个离散自由参数（选哪一期当基线，4 种）换成 2 个连续自由参数"
        "（t_low, t_high），自由度反而增加，网格上的极差自然更大。",
        "物理一致子集上，时序法的小值端掉到 1.14 km²（t_low=0.10, t_high=0.30），"
        "因为该角落只保留'现在极暗且以前明显亮'的像素，几乎排除了所有填充值像元 ——"
        "这恰恰说明单期基线法的 15.64 主体是填充值，而不是'洪水'。",
        "单期基线法在固定阈值、只变基线的子网格上其实很稳（0627 基线 CV 2.3%、"
        "union 基线 CV 3.1%）；区间宽度几乎全部来自 0704 / inter 两条基线在阈值轴上的"
        "膨胀（CV 27.2% / 23.2%），而这两条正是含填充值最多的基线。",
    ],
    "what_it_does_buy": [
        "时序法把'哪一期是基线'这个不可从数据内部判定的自由度，换成了可由外部真值"
        "（OSM 常年水体 F1）标定的阈值 —— 后者可校准，前者不可校准。这是论文"
        "L377 那句'none can be selected without an external flood chronology'的直接解药。",
        "时序法暴露了方向性错误：任务书假设'07-04 暗、07-16 亮'，实测共同足迹水体面积"
        "0716 9.784 > 0627 6.779 > 0704 5.541 km²，方向相反。这个错误用单期基线法"
        "完全看不出来（任何一期当基线都能出一个'像样'的数）。",
        "时序法给出远小于 15.64 km² 的中心值：t=0.18/0.18 零死区时 6.5072 km²"
        "（= 论文并集基线，代数恒等），物理一致子集的中位数 7.2598 km²，"
        "再排除 OSM 常年水后该格点只有 2.7855 km² —— 说明 15.64 的主体不是「新增洪水」。",
    ],
}

out = {
    "task": "P40-3 时序法 vs 单期基线法：区间稳定性比较与收窄判定",
    "inputs": ["results/p40_temporal.json", "results/p40_series.json"],
    "grids": grid_desc,
    "stability": stability,
    "matched_dof": matched,
    "threshold_axis_only": thr_only,
    "paper_envelope_check": env_check,
    "narrow": narrow,
    "verdict": verdict,
    "required_fields": {
        "single_baseline_range_km2": sb["range_km2"],
        "temporal_range_km2": nm["temporal_range_km2"],
        "narrow_factor": nm["range_ratio_single_over_temporal"],
        "temporal_is_more_stable": bool(verdict["temporal_narrows_interval"]),
        "temporal_is_more_stable_reading": (
            "按极差（range）判定：是，收窄 4.4832 倍（20.989 → 4.6817 km²）。"
            "按 CV 判定：几乎否，只有 1.0971 倍（0.46059 → 0.419833），"
            "属噪声级改善。两个口径必须一起报，单报任一个都会误导。"),
        "narrow_factor_cv": nm["cv_ratio_single_over_temporal"],
        "temporal_cv": nm["temporal_cv"],
        "single_baseline_cv": sb["cv"],
    },
}

p = _c.write_json("p40_narrow.json", out)
print("WROTE", p)
print("\n== stability (paper)")
for k in methods:
    if k.endswith("_paper"):
        s = stability[k]
        print("  %-40s n=%3d range=%8.4f iqr=%7.4f cv=%8.6f ratio=%7.4f"
              % (k, s["n"], s["range_km2"], s["iqr_km2"], s["cv"], s["ratio_max_min"]))
print("\n== matched dof (paper)")
for k in ("single_baseline_vary_baseline", "temporal_vary_t_low_t_high_0p18",
          "temporal_vary_t_low_t_high_0p18_physical", "temporal_vary_t_high_t_low_0p18"):
    s = matched["paper"][k]["stats"]
    print("  %-42s n=%2d range=%7.4f ratio=%6.3f cv=%7.4f"
          % (k, s["n"], s["range_km2"], s["ratio_max_min"], s["cv"]))
print("\n== narrow")
for k, v in narrow.items():
    print("  %-40s range %.3f/%.3f x%.3f cv %.4f/%.4f x%.3f range_ok=%s cv_ok=%s"
          % (k, v["single_range_km2"], v["temporal_range_km2"],
             v["range_ratio_single_over_temporal"] or -1, v["single_cv"], v["temporal_cv"],
             v["cv_ratio_single_over_temporal"] or -1,
             v["temporal_narrower_by_range"], v["temporal_narrower_by_cv"]))
print("\n== counts", verdict["counts"], "narrows =", verdict["temporal_narrows_interval"])
print("== headline", json.dumps(verdict["headline_numbers"], ensure_ascii=False))
