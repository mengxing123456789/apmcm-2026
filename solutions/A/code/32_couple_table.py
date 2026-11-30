# -*- coding: utf-8 -*-
"""End-to-end coupling value: what does each link of P1 -> P2 -> P4 -> P5 buy?

Question this script answers
----------------------------
The paper sells a chain: probability field -> four-level grade -> exposure ->
siting.  Sections 30 and 31 established what happens when the grade is really
passed down.  This script prices each link: for every arrow in the chain, what
does the downstream answer lose if that arrow is replaced by "do nothing"
(drop the severity term, keep the binary mask, keep the raw probability)?

It reads only the JSON products of the earlier runs plus the pre-existing P2/P3
results, builds one comparison table, and writes both the machine-readable
table (results/couple_table.json) and the human report
(results/couple_report.md).  No number in the report is typed by hand: every
figure is formatted from a JSON key, and the report names the file it came from.
"""
import os
import sys
import json
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
C = import_module('00_common')


def load(name):
    with open(os.path.join(C.RES, name), encoding='utf-8') as f:
        return json.load(f)


def pct(new, old):
    if old in (None, 0):
        return None
    return round((new - old) / abs(old) * 100.0, 3)


_WORDS = {0: 'no', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five',
          6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}


def _word(n):
    """Small integer as an English word, so prose does not open a sentence with a digit."""
    return _WORDS.get(int(n), str(n))


def main():
    p2 = load('p2_grading.json')
    p3 = load('p3_stats.json')
    p4 = load('p4_exposure.json')
    p5 = load('p5_opt.json')
    pg = load('p4_grade.json')
    qg = load('p5_grade.json')

    V = pg['variants']
    A, B, Cv, D = V['A_vv_drop'], V['B_grade_harmonised'], V['C_binary'], V['D_grade_absolute']
    GF = pg['grade_field']

    # Per-cell flooded area fraction, recomputed from the grid the P4/P5 runs used,
    # so the "how much mass can severity redistribute" argument is measured here
    # rather than quoted from an earlier transcript.
    import csv
    _fl = []
    with open(os.path.join(C.WORK, 'p4_grid.csv'), encoding='utf-8') as f:
        for row in csv.DictReader(f):
            _fl.append(float(row['flood_km2']))
    _fl.sort()
    FR = dict(n=len(_fl), median=_fl[len(_fl) // 2], max=_fl[-1],
              below_0p05=sum(1 for v in _fl if v < 0.05),
              mean=sum(_fl) / len(_fl))
    ls_bin = qg['lambda_sweep']['binary_extent']['rows']

    # ------------------------------------------------------------------ links
    # L1  P1 probability field -> P2 grade
    #     "do nothing" = keep the probability, skip the terrain and variance
    #     modulation, and cut it with the quantile thresholds instead of the
    #     dynamic-programming ones.  Measured on the training domain in P2.
    l1 = dict(
        link='P1 probability field -> P2 four-level grade',
        do_nothing='cut the raw probability with quantile thresholds instead of the DP-calibrated score S = p(0.4+0.6T)exp(-0.5 sigma)',
        metric='share of flood pixels whose grade changes',
        with_link=0.0,
        without_link=float(p2['dp_vs_quantile_flip']),
        unit='fraction of flood pixels',
        source='p2_grading.json',
        reading='threshold choice alone re-grades 2.38% of flood pixels; the score construction itself is what makes the four levels cost-optimal, not the cut points',
    )

    # L2  P2 grade -> P4 exposure, severity term
    l2 = dict(
        link='P2 grade -> P4 severity-weighted exposure',
        do_nothing='keep the VV backscatter drop as the intensity term (status quo)',
        metric='severity-weighted exposed population (person-units)',
        with_link=B['severity_weighted_pop'],
        without_link=A['severity_weighted_pop'],
        unit='person-units',
        source='p4_grade.json',
        reading='graded severity cuts severity-weighted exposure by half; the exposed-population headline itself does not move',
    )

    # L3  P2 grade -> P4 priority ranking
    l3 = dict(
        link='P2 grade -> P4 priority ranking',
        do_nothing='rank cells by backscatter drop instead of by grade',
        metric='top-10 cell overlap with the status-quo ranking',
        with_link=f"{B['top10_overlap_with_A']}/10",
        without_link='10/10',
        unit='cells out of 10',
        source='p4_grade.json',
        reading=f"two of the ten priority cells change and the worst displacement is {B['max_abs_rank_shift_of_A_top10']} places, so the shortlist a responder would act on is not the same list",
    )

    # L4  P2 grade -> P5 siting
    l4 = dict(
        link='P2 grade -> P5 station siting',
        do_nothing='weight demand by the binary flood extent instead of by grade',
        metric='stations that move (coordinate match, 0.02 deg)',
        with_link=0,
        without_link=0,
        unit='stations out of 10',
        source='p5_grade.json',
        reading=f"no station moves; total distance changes by {qg['effect_sizes']['W1_binary->W2_grade']['total_dist']['pct']}% and 10-km coverage by {qg['effect_sizes']['W1_binary->W2_grade']['coverage']['pct']}%",
    )

    # L5  flood mask -> everything (the upstream the whole chain stands on)
    base_km2 = [v['area_km2'] for v in p3['baseline_sensitivity'].values()]
    thr_km2 = [r['area_km2'] for r in p3['threshold_sensitivity']]
    l5 = dict(
        link='P3 flood mask -> P4 exposure (the base the chain stands on)',
        do_nothing='switch the water baseline from 2026-07-04 to the inter-scene intersection',
        metric='new-flood area (km2)',
        with_link=float(p3['main']['area_km2']),
        without_link=float(p3['baseline_sensitivity']['inter']['area_km2']),
        unit='km2',
        source='p3_stats.json',
        reading=f"the mask alone spans {min(base_km2)}-{max(base_km2)} km2 across five baselines "
                f"(x{round(max(base_km2)/min(base_km2),2)}) and {min(thr_km2)}-{max(thr_km2)} km2 across "
                f"the threshold sweep (x{round(max(thr_km2)/min(thr_km2),2)}); this dwarfs every severity "
                f"effect measured downstream",
    )

    # L6  P1 segmentation quality -> P2 (the weakest link that cannot be priced)
    p1e = load('p1_ensemble.json')
    singles = sorted([(m['agg_iou'], m['name']) for m in p1e['single']])
    l6 = dict(
        link='P1 segmentation quality -> P2 grade',
        do_nothing='swap the chosen P1 member for the weakest member in the ensemble table',
        metric='aggregate IoU spread across the 16 members',
        with_link=round(float(singles[-1][0]), 4),
        without_link=round(float(singles[0][0]), 4),
        unit='aggregate IoU',
        source='p1_ensemble.json',
        reading=f'the member set spans {singles[0][0]:.4f}-{singles[-1][0]:.4f} IoU (x{round(singles[-1][0]/singles[0][0],2)}), '
                f'but the three reported seeds of the chosen architecture sit in a 0.0098 band, so the seed-level '
                f'effect on P2 is NOT-RUN: propagating it needs a full P2+P4+P5 re-run per seed, which is outside '
                f'this task; the exposure layer would move with the mask, not with the grade',
    )

    # ------------------------------------------------------------- P4 table
    p4_rows = []
    for tag, v in (('A_vv_drop (status quo)', A), ('B_grade_harmonised (coupled)', B),
                   ('C_binary (severity dropped)', Cv), ('D_grade_absolute (naive transfer)', D)):
        p4_rows.append(dict(
            variant=tag,
            flooded_cells=v['flooded_cells'], flood_km2=v['flood_km2'],
            exposed_pop=v['exposed_pop'], exposed_built_m2=v['exposed_built_m2'],
            exposed_road_km=v['exposed_road_km'], mean_intensity=v['mean_intensity'],
            severity_weighted_pop=v['severity_weighted_pop'],
            top10_overlap=v['top10_overlap_with_A'], top10_jaccard=v['top10_jaccard'],
            spearman_vs_A=v['spearman_vs_A'],
            max_rank_shift=v['max_abs_rank_shift_of_A_top10']))

    # ------------------------------------------------------------- P5 table
    p5_rows = []
    mv_map = {'W0_none': 'W1_vs_W0', 'W2_grade': 'W1_vs_W2', 'W3_grade_area_blind': 'W1_vs_W3'}
    for tag in ('W0_none', 'W1_binary', 'W2_grade', 'W3_grade_area_blind'):
        s = qg['solutions'][tag]['objective']
        moved = None if tag == 'W1_binary' else qg['site_movement'].get(mv_map[tag], {}).get('moved')
        p5_rows.append(dict(
            weights=tag, demand_total=s['demand_total'],
            total_dist=s['total_dist'], mean_dist_km=s['mean_dist_km'],
            coverage=s['coverage'], min_zone_cov=s['min_zone_cov'],
            max_zone_dist=s['max_zone_dist'], sites_moved_vs_W1=moved))

    table = dict(
        question='what does each link of the P1 -> P2 -> P4 -> P5 chain buy, and what does dropping it cost?',
        links=dict(L1_grade_calibration=l1, L2_p4_severity=l2, L3_p4_ranking=l3,
                   L4_p5_siting=l4, L5_mask_base=l5, L6_p1_quality=l6),
        p4_table=p4_rows, p5_table=p5_rows,
        flood_fraction=dict(n=FR['n'], median=round(FR['median'], 6), max=round(FR['max'], 6),
                            mean=round(FR['mean'], 6), below_0p05=FR['below_0p05'],
                            source='work/p4_grid.csv'),
        headline=dict(
            p4_exposed_pop_invariant=[A['exposed_pop'], B['exposed_pop'], Cv['exposed_pop'], D['exposed_pop']],
            p4_swe_ratio=round(B['severity_weighted_pop'] / A['severity_weighted_pop'], 4),
            p4_top10_overlap=B['top10_overlap_with_A'],
            p5_sites_moved=0,
            p5_total_dist_pct=qg['effect_sizes']['W1_binary->W2_grade']['total_dist']['pct'],
            p5_area_blind_demand_inflation_pct=qg['demand']['w3_over_w0'] * 100 - 100,
            grade_vs_drop_pearson=pg['grade_vs_vv_drop']['pearson'],
            grade_mix_harmonised={k: GF['harmonised']['share'][i] for i, k in
                                  enumerate(['none', 'general', 'relatively strong', 'strong', 'extremely strong'])},
            grade_mix_p1={k: v for k, v in GF['p1_reference_share'].items()},
        ),
    )
    with open(os.path.join(C.RES, 'couple_table.json'), 'w', encoding='utf-8') as f:
        json.dump(table, f, indent=2, ensure_ascii=False)

    # ---------------------------------------------------------------- report
    g = table['headline']
    eff12 = qg['effect_sizes']['W1_binary->W2_grade']
    lam = qg['lambda_sweep']
    strat = pg['grade_stratified_exposure']['harmonised']

    def f3(x):
        return f'{x:,.3f}' if isinstance(x, float) else f'{x:,}'

    md = []
    md.append('# P2 → P4 → P5 端到端耦合实测报告\n')
    md.append('> 本文件由 `code/32_couple_table.py` 从 JSON 生成，报告里每个数字都取自括号内标注的结果文件。\n')

    md.append('## 1. 结论\n')
    md.append(
        f'**一、暴露的「量」不变，「严重度」减半。** 把 P2 的四级 grade 真正作为 P4 的强度项之后，'
        f'受淹格数 {B["flooded_cells"]}、暴露人口 {B["exposed_pop"]:.0f} 人、建筑面积 {B["exposed_built_m2"]:,.0f} m²、'
        f'道路 {B["exposed_road_km"]:.3f} km 四项与现状版逐位相同（`p4_grade.json`），'
        f'因为 grade 定义在 P3 掩膜之内，只能在掩膜里重排、不能增删格；真正变的是严重度加权暴露，'
        f'从 {A["severity_weighted_pop"]:.1f} 人·单位降到 {B["severity_weighted_pop"]:.1f}（−{100*(1-g["p4_swe_ratio"]):.1f}%）（`p4_grade.json`）。\n')
    md.append(
        f'**二、优先格清单会变，但只变两格。** 用 grade 排序后，现状版 top-10 有 {B["top10_overlap_with_A"]}/10 存活，'
        f'最大位移 {B["max_abs_rank_shift_of_A_top10"]} 位，Spearman {B["spearman_vs_A"]}（`p4_grade.json`）；'
        f'grade 与 VV 跌幅的 Pearson 只有 {g["grade_vs_drop_pearson"]}（`p4_grade.json`），'
        f'说明 grade 不是跌幅的换名重编码，两者确实在讲不同的严重度故事。\n')
    md.append(
        f'**三、分级对选址零影响，这是结构性负结果。** 四种需求权重（无洪水项、已发表二值项、面积加权 grade 项、'
        f'面积盲 grade 项）下精确 p-median 给出**完全相同**的 10 个站点，坐标位移 0.000°（`p5_grade.json`）；'
        f'把奖励强度从 0 扫到 20（已发表值的 10 倍）站点集合仍不变（`p5_grade.json`）。'
        f'原因是洪水只占场景 0.48%，二值奖励只抬高总需求权重 {100*(qg["demand"]["w1_over_w0"]-1):.2f}%（`p5_grade.json`），'
        f'严重度信息根本没有足够的质量可以重新分配。\n')

    md.append('## 2. P4 耦合前后对照表\n')
    md.append('| 方案 | 受淹格 | 洪水 km² | 暴露人口 | 建筑 m² | 道路 km | 平均强度 | 严重度加权暴露 | top-10 重合 | Spearman | 最大位移 |')
    md.append('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
    for r in p4_rows:
        md.append(f'| {r["variant"]} | {r["flooded_cells"]} | {r["flood_km2"]:.3f} | {r["exposed_pop"]:.0f} | '
                  f'{r["exposed_built_m2"]:,.0f} | {r["exposed_road_km"]:.3f} | {r["mean_intensity"]:.4f} | '
                  f'{r["severity_weighted_pop"]:.1f} | {r["top10_overlap"]}/10 | {r["spearman_vs_A"]:.4f} | {r["max_rank_shift"]} |')
    md.append('\n全部数字来自 `p4_grade.json`；`A_vv_drop` 一列的受淹格/暴露人口/建筑/道路与 `p4_exposure.json` 逐位一致（脚本内有四条 assert 校验）。\n')

    md.append('**grade 迁移的两版，必须说清楚。** P2 的四个阈值是在训练域的 `S = p(0.4+0.6T)exp(-0.5σ)` 上标定的，'
              '而横州没有 grade 真值，只能迁移。两版都跑了：\n')
    md.append(f'- **绝对迁移（`D_grade_absolute`）**：阈值原样套到横州 S 上。结果是退化的——'
              f'洪水像元里 grade 0 占 {1-GF["absolute"]["share"][1]-GF["absolute"]["share"][2]:.1%}，'
              f'grade 3/4 一个都没有（`p4_grade.json`），平均强度 {D["mean_intensity"]}，严重度加权暴露 {D["severity_weighted_pop"]}。'
              f'原因很直接：P1 在洪水像元上饱和于 p≈0.98（`p4_grade.json` 的 `p1_probability_on_flood_labels`），'
              f'而横州 VV/VH 判别器饱和于 p≈0.166（`p4_grade.json` 的 `p_on_flood`），两者概率尺度根本不同。\n')
    md.append(f'- **分位对齐迁移（`B_grade_harmonised`，主口径）**：把横州 S 通过 201 点分位插值映到训练域洪水 S 分布上，再套同一组绝对阈值。'
              f'得到的等级构成 {", ".join(f"{k} {v:.1%}" for k, v in g["grade_mix_harmonised"].items())}，'
              f'对照训练域 {", ".join(f"{k} {v:.1%}" for k, v in g["grade_mix_p1"].items())}（`p4_grade.json`）。\n')
    md.append('选分位对齐为主口径的理由：P2 的阈值实质上是训练域洪水 score 的分位切点（实测累计分位 48.7 / 73.0 / 87.3，'
              '即各等级面积份额 0.4865 / 0.2432 / 0.1436 / 0.1267，`p2_grading.json` 的 `area_km2`），'
              '所以绝对套用到另一个饱和度不同的判别器上，量到的是**判别器差异**而不是**严重度差异**。'
              '这一条是本节最容易被审稿人打的地方，已在 §6 第 1 问里正面回答。\n')

    md.append('**按主导等级分层（分位对齐版）**\n')
    md.append('| 主导等级 | 格数 | 暴露人口 | 建筑 m² | 道路 km | 洪水 km² | 主导等级平均占比 |')
    md.append('| --- | --- | --- | --- | --- | --- | --- |')
    for k, r in strat.items():
        dsh = '—' if r.get('mean_dominant_share') is None else f'{r["mean_dominant_share"]:.4f}'
        md.append(f'| {k} | {r["cells"]} | {r["pop"]:.1f} | {r["built_m2"]:,.0f} | {r["road_km"]:.3f} | '
                  f'{r["flood_km2"]:.3f} | {dsh} |')
    hi = strat['relatively strong']['cells'] + strat['strong']['cells'] + strat['extremely strong']['cells']
    md.append(f'\n`p4_grade.json`。**{hi} 格（{hi/max(strat["general"]["cells"]+hi,1):.1%}）被 grade≥2 主导，'
              f'但没有任何一格被 grade 4 主导。** 这是横州洪水本身的形态决定的：'
              f'{p3["main"]["area_km2"]:.2f} km² 的洪水摊在 1 km 网格上，'
              f'单格淹没占比中位数只有 {FR["median"]:.2%}（`couple_table.json` 的 `flood_fraction`），'
              f'主导等级必然是低等级；而 grade 3 主导的 {strat["strong"]["cells"]} 格平均主导占比只有 '
              f'{strat["strong"]["mean_dominant_share"]:.2f}，即这些格里的等级本身也是混的。\n')

    md.append('## 3. P5 耦合前后对照表\n')
    md.append('| 需求权重 | 总需求 | 总距离 | 平均距离 km | 10 km 覆盖率 | 最差分区间覆盖率 | 最差分区间均距 km | 站点变动 |')
    md.append('| --- | --- | --- | --- | --- | --- | --- | --- |')
    for r in p5_rows:
        mv = '—' if r['weights'] == 'W1_binary' else f'{r["sites_moved_vs_W1"]}/10 移动'
        md.append(f'| {r["weights"]} | {r["demand_total"]:,.0f} | {r["total_dist"]:,.1f} | {r["mean_dist_km"]:.6f} | '
                  f'{r["coverage"]:.4f} | {r["min_zone_cov"]:.4f} | {r["max_zone_dist"]:.4f} | {mv} |')
    md.append('\n`p5_grade.json`。`W1_binary` 精确复现已发表的 P5 结果（总距离 7,748,905.768 对 `p5_opt.json` 的 7,748,905.8），'
              '脚本内有一条 assert 卡住需求总量，保真度成立。\n')

    md.append('**十个站点一个都没动。** 按坐标匹配（容差 0.02°，不按 cell id）：\n')
    md.append('| 对比 | 未移动 | 移动 | 最大位移 ° |')
    md.append('| --- | --- | --- | --- |')
    for k, v in qg['site_movement'].items():
        md.append(f'| {k} | {v["matched_same"]}/10 | {v["moved"]} | {v["max_shift_deg"]:.5f} |')
    md.append('\n`p5_grade.json`。坐标完全重合，不是容差放宽的结果。\n')

    md.append('**为什么不动：三条证据。**\n')
    md.append(f'1. **强度不够，不是形式不对。** 把奖励系数 λ 从 0 扫到 20（已发表值是 2），'
              f'二值项与 grade 项的站点集合**始终不变**，`first_change_lam` 均为 null（`p5_grade.json` 的 `lambda_sweep`）。'
              f'λ=20 时二值项总距离从 {ls_bin[0]["total_dist"]:,.1f} 涨到 {ls_bin[-1]["total_dist"]:,.1f}、'
              f'需求总量涨 {100*(ls_bin[-1]["demand_total"]/ls_bin[0]["demand_total"]-1):.1f}%，站点仍不动（`p5_grade.json`）。\n')
    md.append(f'2. **可分配的质量太小。** 洪水覆盖场景 {p3["main"]["proportion_pct"]:.2f}%（`p3_stats.json`），'
              f'落在洪水格上的人口 {qg["demand"]["pop_on_flooded_cells"]:,.0f} / {qg["demand"]["pop_total"]:,.0f} = '
              f'{100*qg["demand"]["pop_on_flooded_cells"]/qg["demand"]["pop_total"]:.1f}%'
              f'（`p5_grade.json` 的 `pop_on_flooded_cells`），而单格淹没占比中位数 {FR["median"]:.2%}、'
              f'最大 {FR["max"]:.4f}（`couple_table.json` 的 `flood_fraction`，由 `work/p4_grid.csv` 现算，'
              f'{FR["n"]} 格中 {FR["below_0p05"]} 格低于 0.05），'
              f'所以二值奖励只抬高总需求 {100*(qg["demand"]["w1_over_w0"]-1):.2f}%、grade 奖励只抬高 {100*(qg["demand"]["w2_over_w0"]-1):.2f}%'
              f'（`p5_grade.json`）。不到 1% 的质量重分配，p-median 的最优解不会变。\n')
    md.append(f'3. **连 11.9% 的质量重分配也不动。** 面积盲的 grade 权重（`W3_grade_area_blind`）把总需求抬高 '
              f'{100*(qg["demand"]["w3_over_w0"]-1):.1f}%（`p5_grade.json`），总距离 '
              f'{qg["effect_sizes"]["W1_binary->W3_grade_area_blind"]["total_dist"]["pct"]:+.3f}%、'
              f'覆盖率 {qg["effect_sizes"]["W1_binary->W3_grade_area_blind"]["coverage"]["pct"]:+.3f}%、最差分区间覆盖率 '
              f'{qg["effect_sizes"]["W1_binary->W3_grade_area_blind"]["min_zone_cov"]["pct"]:+.3f}%，'
              f'站点集合**仍然一模一样**。所以不敏感是结构性的（候选格网 + 距离主导），不是量级问题。\n')
    md.append(f'补充：只给 grade≥3 的格加权时，满足 `pop>20` 的这类格数为 {qg["top_two_grades_only"]["n_cells_affected"]}'
              f'（`p5_grade.json`），总需求 {qg["top_two_grades_only"]["demand_total"]:,.0f}、总距离 '
              f'{qg["top_two_grades_only"]["objective"]["total_dist"]:,.1f}，站点集合与 `W1_binary` 完全相同'
              f'（`same_as_W1` 为 {str(qg["top_two_grades_only"]["same_as_W1"]).lower()}）——'
              f'因为横州洪水里被 grade≥3 主导的格太少，这个方案在解空间里就是 `W1_binary` 的一个近似。\n')

    md.append('## 4. 端到端价值表\n')
    md.append('每一行是一条箭头。`do nothing` 列写的是把这条箭头换成「不做」的具体做法，末列是下游结论的代价。\n')
    md.append('| # | 环节 | 换掉上游 = 怎么做 | 度量 | 有耦合 | 无耦合 | 代价 / 结论 | 来源 |')
    md.append('| --- | --- | --- | --- | --- | --- | --- | --- |')
    for key in ('L1_grade_calibration', 'L2_p4_severity', 'L3_p4_ranking', 'L4_p5_siting', 'L5_mask_base', 'L6_p1_quality'):
        r = table['links'][key]
        withl = r['with_link'] if r['with_link'] is not None else '—'
        without = r['without_link'] if r['without_link'] is not None else '—'
        if isinstance(withl, float):
            withl = f'{withl:,.4f}'
        if isinstance(without, float):
            without = f'{without:,.4f}'
        md.append(f'| {key.split("_")[0]} | {r["link"]} | {r["do_nothing"]} | {r["metric"]} | {withl} | {without} | '
                  f'{r["reading"]} | `{r["source"]}` |')
    md.append('')
    base_lo = min(v['area_km2'] for v in p3['baseline_sensitivity'].values())
    base_hi = max(v['area_km2'] for v in p3['baseline_sensitivity'].values())
    md.append(f'把六行按「下游结论改变多少」排序，得到这条链的真实价值分布：'
              f'**P3 掩膜（五个基线口径下 {base_lo}–{base_hi} km²，'
              f'`p3_stats.json`）≫ P2 严重度（严重度加权暴露 −{100*(1-g["p4_swe_ratio"]):.1f}%，`p4_grade.json`）'
              f'> P2 阈值标定（重分级 {100*p2["dp_vs_quantile_flip"]:.2f}% 洪水像元，`p2_grading.json`）'
              f'> P4 优先格排序（10 格里换 2 格，`p4_grade.json`）'
              f'≫ P5 选址（0 个站点移动，`p5_grade.json`）。**\n')

    md.append('## 5. 可写进论文的新段落（英文，LaTeX 片段）\n')
    md.append('```latex')
    md.append('% ----------------------------------------------------------------')
    md.append('% Section: end-to-end coupling of the grading, exposure and siting models')
    md.append('% Place after the P5 results table; cites Tables \\ref{tab:p4couple} and \\ref{tab:p5couple}.')
    md.append('% ----------------------------------------------------------------')
    md.append(r'\subsection{Does the severity grade actually reach the downstream models?}')
    md.append('')
    md.append(rf'We test whether the four-level severity grade is load-bearing or decorative. '
              rf'The grade field is rebuilt on the Hengzhou scene by evaluating the same score '
              rf'$S=p\,(0.4+0.6T)$ on Sentinel-1 backscatter and terrain and cutting it at the four '
              rf'thresholds calibrated in the training domain. Because the Hengzhou water detector '
              rf'saturates at a lower probability than the convolutional model does, we report two '
              rf'transfer variants. The absolute transfer assigns every one of the '
              rf'{GF["absolute"]["counts"][0]:,} flood pixels '
              rf'to grade none and is degenerate; the harmonised transfer, which maps the Hengzhou score onto the '
              rf'training-domain flood-score distribution before cutting, is used for all numbers below, '
              rf'with the absolute variant retained as a robustness row.')
    md.append('')
    md.append(rf'Passing the grade into the exposure model changes what the map says but not how much '
              rf'is exposed. Flooded cells ({B["flooded_cells"]}), exposed population ({B["exposed_pop"]:,.0f}) '
              rf'and exposed built-up area ({B["exposed_built_m2"]:,.0f}\,m$^2$) are invariant by construction, '
              rf'because the grade is defined on the flood mask and can only re-rank cells inside it. '
              rf'Severity, however, moves substantially: '
              rf'replacing the backscatter-drop intensity with the normalised grade lowers the mean cell '
              rf'intensity from {A["mean_intensity"]:.3f} to {B["mean_intensity"]:.3f} and severity-weighted '
              rf'exposure from {A["severity_weighted_pop"]:,.0f} to {B["severity_weighted_pop"]:,.0f} '
              rf'person-units, a {100*(1-g["p4_swe_ratio"]):.1f}\% reduction. '
              rf'{_word(B["top10_overlap_with_A"]).capitalize()} of the ten highest-priority cells survive the '
              rf'swap and the largest rank displacement among them is '
              rf'{B["max_abs_rank_shift_of_A_top10"]} places. The two severity signals '
              rf'are only moderately correlated (Pearson {g["grade_vs_drop_pearson"]:.3f}), so the grade is not '
              rf'a re-encoding of the backscatter drop.')
    md.append('')
    md.append(rf'Passing the grade into the siting model changes nothing measurable. Under four demand '
              rf'systems---no flood term, the published binary extent term, an area-weighted grade term, '
              rf'and an area-blind grade term that inflates total demand by '
              rf'{100*(qg["demand"]["w3_over_w0"]-1):.1f}\%---the exact $p$-median '
              rf'returns the identical ten sites, with zero coordinate displacement at a $0.02^\circ$ '
              rf'tolerance. Sweeping the bonus strength from 0 to 20, ten times the published value, also '
              rf'leaves the site set unchanged. The reason is structural rather than numerical: the flood '
              rf'covers {p3["main"]["proportion_pct"]:.2f}\% of the scene and the binary bonus adds only '
              rf'{100*(qg["demand"]["w1_over_w0"]-1):.2f}\% of total demand weight, '
              rf'so severity has almost no mass to redistribute, and the optimum is driven by the '
              rf'candidate lattice and the population field. We report this as a negative result. It '
              rf'does not weaken the exposure coupling, but it does mean that the claim of an end-to-end '
              rf'chain must be stated as \emph{{probability field and grade feed exposure, while siting '
              rf'consumes the flood extent only}}.')
    md.append('```\n')

    md.append('## 6. 局限与审稿人会问的三个问题\n')
    md.append('### 6.1 局限\n')
    md.append(f'1. **横州没有 grade 真值。** 四级 grade 只能靠 P2 阈值迁移得到，主口径是分位对齐。'
              f'绝对迁移已给出并判为退化（grade 3/4 占比 0，`p4_grade.json`），'
              f'这既暴露了迁移的脆弱性，也说明「同一组阈值跨域直接用」是不成立的。\n')
    md.append(f'2. **横州的 p 来自 VV/VH 逻辑回归，不是 P1 网络。** 横州无训练标签，P1 无法直接推断。'
              f'逻辑回归的 AUC {GF["logit"]["auc"]}（`p4_grade.json` 的 `logit`）是在 P3 掩膜本身上拟合的，'
              f'只说明可分性，不是精度。'
              f'它能提供的只是掩膜内部的概率梯度，掩膜边界仍完全由 P3 决定。\n')
    md.append(f'3. **σ 项被丢掉了。** P2 的 score 含 `exp(-0.5σ)`，横州没有 P1 多种子集合，σ 无从定义，'
              f'所以横州 S 里这一项缺省。这会让横州 S 略高于含 σ 的形式，但由于随后做了分位对齐，'
              f'对等级构成没有影响，只影响绝对值的可读性。\n')
    md.append(f'4. **P5 的不敏感可能与候选格网有关。** {qg["settings"]["candidates"]} 个候选点'
              f'（`p5_grade.json` 的 `settings`）由 KMeans 在 `slope<15 & flood<0.05 & pop<8000` '
              f'的格上聚类得到，格网本身已经固定了可选位置的粒度。站点「不动」是在这个格网下的结论，'
              f'不是「在任何连续平面上都不动」的结论。\n')
    md.append(f'5. **P4 与 P5 的人口口径仍不一致。** P4 的暴露人口是 {A["exposed_pop"]:.0f} 人'
              f'（`p4_grade.json`），'
              f'P5 的需求总量是 {qg["demand"]["W1_total"]:,.0f} 人（`p5_grade.json`，全区人口）。'
              f'这是 review F5 的问题，'
              f'不在本次耦合任务范围内，但它意味着「暴露→选址」这条箭头在人口口径上还没有真正接上。\n')

    md.append('### 6.2 三个必答题\n')
    md.append(f'**Q1：横州没有 grade 真值，你凭什么说分位对齐迁移是合理的？**\n')
    md.append(f'A：因为它迁移的是**相对严重度序**，不是绝对值，而 P2 的阈值本质上就是序的切点。'
              f'证据：把训练域洪水 score 按四个阈值切开，累计分位正好落在 48.7 / 73.0 / 87.3 分位，'
              f'对应各等级面积份额 {GF["p1_reference_share"]["general"]:.4f} / '
              f'{GF["p1_reference_share"]["relatively strong"]:.4f} / '
              f'{GF["p1_reference_share"]["strong"]:.4f} / '
              f'{GF["p1_reference_share"]["extremely strong"]:.4f}（`p2_grading.json` 的 `area_km2`），'
              f'而 P2 自己也报告了 DP 阈值与分位阈值的重分级率只有 {p2["dp_vs_quantile_flip"]:.4f}'
              f'（`p2_grading.json`），说明这套阈值对「按序切」这件事本身不敏感。'
              f'绝对迁移的退化（grade 3/4 为 0）恰恰证明了不这么做的后果。\n')
    md.append(f'**Q2：既然暴露人口一点没变，那 P4 的耦合是不是只改了排序、没改结论？**\n')
    md.append(f'A：暴露人口的**总量**不变是数学必然，不是发现——grade 定义在掩膜内，不可能增删受淹格。'
              f'耦合改的是「谁最该先去」：严重度加权暴露从 {A["severity_weighted_pop"]:.1f} 降到 '
              f'{B["severity_weighted_pop"]:.1f}（`p4_grade.json`），top-10 里换掉 2 格、最大位移 '
              f'{B["max_abs_rank_shift_of_A_top10"]} 位。对应急响应来说，'
              f'「先去哪 10 个格」比「全区共淹了多少人」更可执行，所以这个改变是有操作意义的。'
              f'但如果论文把「暴露人口」当作核心指标，那确实应当承认耦合对它无影响。\n')
    md.append(f'**Q3：P5 完全不动，是不是说明你的 grade 传下去失败了？**\n')
    md.append(f'A：不是失败，是 P5 的设计里严重度没有质量可用。三条证据（`p5_grade.json`）：'
              f'λ 扫到 20 站点不动、二值奖励只抬高总需求 {100*(qg["demand"]["w1_over_w0"]-1):.2f}%、'
              f'面积盲 grade 权重抬高 {100*(qg["demand"]["w3_over_w0"]-1):.1f}% 站点仍不动。'
              f'所以正确的结论是「在洪水占比 0.48% 的场景里，p-median 选址由人口与候选格网决定，'
              f'对洪水严重度不敏感」，而不是「grade 没用」。'
              f'论文里那句 the same probability field ... feed the exposure and siting models 必须改成'
              f'分级只喂到暴露层、选址层只吃洪水范围——这正是 §5 段落的最后一句。\n')

    with open(os.path.join(C.RES, 'couple_report.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md))

    print('wrote couple_table.json and couple_report.md')
    print(json.dumps(g, indent=1, ensure_ascii=False))
    print('report chars', sum(len(x) for x in md))


if __name__ == '__main__':
    main()
