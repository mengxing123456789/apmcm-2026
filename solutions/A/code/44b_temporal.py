# -*- coding: utf-8 -*-
"""44b_temporal.py — 任务 2：时序双阈值变化检测 vs 单期基线法。

一、任务书指定的时序规则（原样实现，用于对账）
    新增淹没 iff S(07-04) < t_low 且 S(07-16) >= t_high      （"先暗后亮"）

二、数据实际时序（本轮实测，见 p40_series.json）
    共同足迹上的水体面积：0716 9.78 > 0627 6.78 > 0704 5.54 km²
    即 07-16 最湿、07-04 最干 —— 洪水峰值在 07-16 之后，不是之前。
    因此"先暗后亮"方向与数据相反；物理上对应的是"先亮后暗"：
    新增淹没 iff S(07-16) < t_low 且 S(06-27) >= t_high 且 S(07-04) >= t_high

三、单期基线法（对照）
    new = water(07-16, t) & ~water(baseline, t)，
    baseline ∈ {0627, 0704, inter, union}，t ∈ [0.14, 0.22] 步长 0.02（论文合理区间）

填充值两种口径：
    paper  : 沿用 04_p3_hengzhou.py，0 值不屏蔽（= 论文口径）
    strict : 0 值视为无效，参与比较的期次必须有效

输出 results/p40_temporal.json
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib

_c = importlib.import_module("44_common")
DATES, SHORT = _c.DATES, _c.SHORT
D0, D1, D2 = DATES

V, H, px = _c.load()
valid = _c.valid(V)
N, ninfo = _c.normalize(V)
S = _c.smooth(N)
allv = valid[D0] & valid[D1] & valid[D2]

osm_path = os.path.join(_c.WORK, "p3_osm_water.npz")
osm = np.load(osm_path)["m"] if os.path.exists(osm_path) else np.zeros_like(allv)

GRID = [round(0.10 + 0.02 * i, 2) for i in range(11)]
TGRID = [0.14, 0.16, 0.18, 0.20, 0.22]


def km_of(m, fill_policy, extra_mask=None):
    """按填充值口径把布尔掩膜折算成清洗后面积。"""
    if fill_policy == "strict":
        m = m & allv
    if extra_mask is not None:
        m = m & extra_mask
    return round(_c.km2(int(_c.clean(m).sum()), px), 4)


def q(arr):
    a = np.asarray(arr, dtype="f8")
    a = a[np.isfinite(a)]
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
        "range": round(float(a.max() - a.min()), 4),
        "iqr": round(float(np.percentile(a, 75) - np.percentile(a, 25)), 4),
        "ratio_max_min": round(float(a.max() / a.min()), 4) if a.min() > 0 else None,
        "cv": round(float(a.std(ddof=1) / a.mean()), 6) if a.mean() else None,
    }


# ==================== 一、任务书指定方向 ====================
grid_asgiven = []
for tl in GRID:
    for th in GRID:
        row = {"t_low": tl, "t_high": th, "th_gt_tl": bool(th > tl)}
        for pol in ("paper", "strict"):
            m = (S[D1] < tl) & (S[D2] >= th)
            row["area_%s_km2" % pol] = km_of(m, pol)
        grid_asgiven.append(row)

# ==================== 二、数据实际方向（先亮后暗）====================
grid_corrected = []
for tl in GRID:
    for th in GRID:
        row = {"t_low": tl, "t_high": th}
        for pol in ("paper", "strict"):
            m = (S[D2] < tl) & (S[D0] >= th) & (S[D1] >= th)
            row["area_%s_km2" % pol] = km_of(m, pol)
            row["area_%s_exosm_km2" % pol] = km_of(m, pol, ~osm)
        grid_corrected.append(row)


def summarise(grid, key):
    return q([r[key] for r in grid])


# ==================== 三、单期基线法 ====================
def water_mask(dt, t, pol):
    w = S[dt] <= t
    if pol == "strict":
        w = w & valid[dt]
    return w


base_defs = {
    "0627": lambda t, pol: water_mask(D0, t, pol),
    "0704": lambda t, pol: water_mask(D1, t, pol),
    "inter": lambda t, pol: water_mask(D0, t, pol) & water_mask(D1, t, pol),
    "union": lambda t, pol: water_mask(D0, t, pol) | water_mask(D1, t, pol),
}

single_grid = []
for bname, bfn in base_defs.items():
    for t in TGRID:
        row = {"baseline": bname, "t": t}
        for pol in ("paper", "strict"):
            w16 = water_mask(D2, t, pol)
            wb = bfn(t, pol)
            m = w16 & ~wb
            if pol == "strict":
                m = m & valid[D2] & valid[D0] & valid[D1]
            row["area_%s_km2" % pol] = round(_c.km2(int(_c.clean(m).sum()), px), 4)
            row["area_%s_exosm_km2" % pol] = round(
                _c.km2(int(_c.clean(m & ~osm).sum()), px), 4)
        single_grid.append(row)

# ==================== 四、平台最优组 ====================
def plateau_opt(grid, key):
    idx = {(r["t_low"], r["t_high"]): r[key] for r in grid}
    rows = []
    for r in grid:
        tl, th = r["t_low"], r["t_high"]
        nb = []
        for dl in (-0.02, 0.0, 0.02):
            for dh in (-0.02, 0.0, 0.02):
                if dl == 0.0 and dh == 0.0:
                    continue
                k = (round(tl + dl, 2), round(th + dh, 2))
                if k in idx:
                    nb.append(abs(idx[k] - r[key]))
        if nb:
            rows.append((float(np.mean(nb)), r[key], tl, th))
    rows.sort()
    med = float(np.median([r[key] for r in grid]))
    nm = min(rows, key=lambda x: abs(x[1] - med))
    return {
        "criterion": "min mean |dA| over 8 neighbouring grid points (parameter plateau)",
        "t_low": rows[0][2], "t_high": rows[0][3], "area_km2": rows[0][1],
        "local_sensitivity_km2": round(rows[0][0], 4),
        "runner_up": [{"t_low": r[2], "t_high": r[3], "area_km2": r[1],
                       "local_sensitivity_km2": round(r[0], 4)} for r in rows[1:4]],
        "nearest_to_median": {"t_low": nm[2], "t_high": nm[3], "area_km2": nm[1],
                              "local_sensitivity_km2": round(nm[0], 4)},
    }


# ==================== 四b、逐期水体面积（证明时序方向）====================
water_by_date = {}
for pol in ("paper", "strict"):
    per_t = {}
    for t in TGRID:
        per_t["t_%s" % t] = {}
        for dt in _c.DATES:
            w = water_mask(dt, t, pol)
            per_t["t_%s" % t][dt] = _c.km2(int(_c.clean(w).sum()), px)
        per_t["t_%s" % t]["exosm"] = {
            dt: _c.km2(int(_c.clean(water_mask(dt, t, pol) & ~osm).sum()), px)
            for dt in _c.DATES
        }
    water_by_date[pol] = per_t

# 排序检验：全阈值区间内 0716 是否始终最大
order_check = {}
for pol in ("paper", "strict"):
    ok = []
    for t in TGRID:
        vals = [water_by_date[pol]["t_%s" % t][dt] for dt in _c.DATES]
        ok.append(vals[2] == max(vals))
    order_check[pol] = {
        "thresholds_checked": ["%s" % t for t in TGRID],
        "n_thresholds": len(TGRID),
        "n_thresholds_with_0716_largest": int(sum(ok)),
        "order_holds_everywhere": bool(all(ok)),
        "order_at_t_0p18_km2": {dt: water_by_date[pol]["t_0.18"][dt] for dt in _c.DATES},
        "order_at_t_0p18_exosm_km2": water_by_date[pol]["t_0.18"]["exosm"],
    }

# 无填充值口径：限三期共同有效足迹。零值像元一个都不在内，
# 因此逐期水体面积可直接比较（同一足迹、同一像元集合）。
allv = valid[D0] & valid[D1] & valid[D2]
water_allv = {}
for t in TGRID:
    water_allv["t_%s" % t] = {}
    for dt in _c.DATES:
        w = (S[dt] <= t) & allv
        water_allv["t_%s" % t][dt] = _c.km2(int(_c.clean(w).sum()), px)
    water_allv["t_%s" % t]["exosm"] = {
        dt: _c.km2(int(_c.clean((S[dt] <= t) & allv & ~osm).sum()), px)
        for dt in _c.DATES
    }

allv_order = {"thresholds_checked": ["%s" % t for t in TGRID]}
for tag, sub in (("total", None), ("exosm", "exosm")):
    ok = []
    for t in TGRID:
        cell = water_allv["t_%s" % t]
        if sub:
            vals = [cell[sub][dt] for dt in _c.DATES]
        else:
            vals = [cell[dt] for dt in _c.DATES]
        ok.append(vals[2] == max(vals) and vals[1] == min(vals))
    allv_order[tag] = {
        "n_thresholds_with_0716_max_and_0704_min": int(sum(ok)),
        "order_holds_everywhere": bool(all(ok)),
        "at_t_0p18_km2": water_allv["t_0.18"] if not sub
                        else water_allv["t_0.18"]["exosm"],
        "all_thresholds_0716_0627_0704": {
            t: ([water_allv["t_%s" % t][sub][dt] for dt in _c.DATES] if sub
                else [water_allv["t_%s" % t][dt] for dt in _c.DATES])
            for t in TGRID},
    }


# ==================== 五、组装 ====================
out = {
    "task": "P40-2 时序双阈值变化检测（含单期基线法同网格对照）",
    "rule": {
        "as_specified": "new iff S(07-04) < t_low AND S(07-16) >= t_high",
        "corrected_by_data": ("new iff S(07-16) < t_low AND S(06-27) >= t_high "
                              "AND S(07-04) >= t_high"),
        "why_corrected": ("实测共同足迹水体面积 0716 9.78 > 0627 6.78 > 0704 5.54 km²，"
                          "07-16 是最湿的一期，洪水峰值在其之后；任务书假设的"
                          "「07-04 洪水期变暗、07-16 退水恢复」与数据相反。"),
        "single_baseline": "new iff water(07-16,t) AND NOT water(baseline,t)",
        "S": "VV normalised to 2026-06-27 (percentile mapping), 3x3 median filtered",
        "water_threshold": "S <= t",
        "min_component_px": _c.MIN_PX,
        "pixel_area_km2": round(_c.px2km2(px), 10),
        "grid_temporal": {"t_low": GRID, "t_high": GRID, "n": len(grid_asgiven)},
        "grid_single": {"baselines": list(base_defs), "t": TGRID, "n": len(single_grid)},
        "fill_value_handling": {
            "paper": "0 treated as darkest value (04_p3_hengzhou.py behaviour)",
            "strict": "0 = invalid; every compared date must be valid",
        },
    },
    "as_specified": {
        "grid": grid_asgiven,
        "stats": {pol: summarise(grid_asgiven, "area_%s_km2" % pol)
                  for pol in ("paper", "strict")},
    },
    "corrected": {
        "grid": grid_corrected,
        "stats": {pol: summarise(grid_corrected, "area_%s_km2" % pol)
                  for pol in ("paper", "strict")},
        "stats_exosm": {pol: summarise(grid_corrected, "area_%s_exosm_km2" % pol)
                        for pol in ("paper", "strict")},
        "optimum": {pol: plateau_opt(grid_corrected, "area_%s_km2" % pol)
                    for pol in ("paper", "strict")},
        "optimum_exosm": {pol: plateau_opt(grid_corrected, "area_%s_exosm_km2" % pol)
                          for pol in ("paper", "strict")},
    },
    "single_baseline": {
        "grid": single_grid,
        "stats": {pol: summarise(single_grid, "area_%s_km2" % pol)
                  for pol in ("paper", "strict")},
        "stats_exosm": {pol: summarise(single_grid, "area_%s_exosm_km2" % pol)
                        for pol in ("paper", "strict")},
        "by_baseline_paper": {
            b: q([r["area_paper_km2"] for r in single_grid if r["baseline"] == b])
            for b in base_defs
        },
        "at_t_0p18_paper": {r["baseline"]: r["area_paper_km2"]
                            for r in single_grid if abs(r["t"] - 0.18) < 1e-9},
        "at_t_0p18_strict": {r["baseline"]: r["area_strict_km2"]
                             for r in single_grid if abs(r["t"] - 0.18) < 1e-9},
    },
    "validation": {
        "reproduced_0704_baseline_t018_km2": [r["area_paper_km2"] for r in single_grid
                                              if r["baseline"] == "0704"
                                              and abs(r["t"] - 0.18) < 1e-9][0],        "reproduced_0627_baseline_t018_km2": [r["area_paper_km2"] for r in single_grid
                                              if r["baseline"] == "0627"
                                              and abs(r["t"] - 0.18) < 1e-9][0],
        "reproduced_union_t018_km2": [r["area_paper_km2"] for r in single_grid
                                      if r["baseline"] == "union"
                                      and abs(r["t"] - 0.18) < 1e-9][0],
        "reproduced_inter_t018_km2": [r["area_paper_km2"] for r in single_grid
                                      if r["baseline"] == "inter"
                                      and abs(r["t"] - 0.18) < 1e-9][0],
        "expected_from_p3_stats_json": {"0704": 15.64, "0627": 10.35,
                                        "inter": 19.59, "union": 6.51},
    },
    "water_area_by_date": {
        "what": ("逐期水体面积（water iff S <= t，含 min-component 5 px 清洗），"
                 "用来证明三期水体时序：07-16 最湿、07-04 最干。"),
        "pixel_area_km2": round(_c.px2km2(px), 10),
        "by_policy": water_by_date,
        "order_check": order_check,
        "fill_free_common_footprint": {
            "what": ("限三期共同有效足迹（allv）的逐期水体面积 —— 零值像元一个都不在内，"
                     "是唯一无填充值污染的口径，方向判定以此为准。"),
            "footprint_px": int(allv.sum()),
            "footprint_km2": _c.km2(int(allv.sum()), px),
            "by_threshold": water_allv,
            "order_check": allv_order,
        },
    },
}

p = _c.write_json("p40_temporal.json", out)
print("WROTE", p)
for sec in ("as_specified", "corrected"):
    print("\n=====", sec)
    for pol in ("paper", "strict"):
        print(" ", pol, out[sec]["stats"][pol])
    if sec == "corrected":
        for pol in ("paper", "strict"):
            print("  exosm", pol, out[sec]["stats_exosm"][pol])
print("\n===== single_baseline")
for pol in ("paper", "strict"):
    print(" ", pol, out["single_baseline"]["stats"][pol])
print(" by_baseline_paper", {k: (v["min"], v["max"]) for k, v in
                             out["single_baseline"]["by_baseline_paper"].items()})
print(" at t=0.18 paper", out["single_baseline"]["at_t_0p18_paper"])
print(" at t=0.18 strict", out["single_baseline"]["at_t_0p18_strict"])
print("\nVALIDATION", out["validation"])
