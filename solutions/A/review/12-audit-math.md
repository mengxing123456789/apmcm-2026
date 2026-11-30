# APMCM A 题数学与数字链独立复核

> 审计对象：`solutions/A`
> 审计方式：只读复核；未修改论文源文件、代码或结果文件。
> 复核日期：2026-11-28

## 总结论

| 编号 | 疑点 | 结论 | 严重级别 |
|---|---|---|---|
| 1 | P1 常数/线性基线 | **部分成立**：论文确实没有基线数值；“官方要求至少一个简单可复现基线”在官方文件中无依据，需核查 | **P2**（若外部评审硬性要求基线，则升 P1） |
| 2 | P2 代价公式 | **成立**：论文公式漏写“高估时权重为 1”的分支，与代码及正文不一致 | **P1** |
| 3 | P3 新增面积与算术 | **成立**：6.51 是并集基线，15.64 是 0704 单期基线；论文 headline 使用 15.64；算术不闭合 2.02–2.03 km² | **P0** |
| 4 | P4 暴露指标 | **成立**：E_c 缺新增面积、淹没比例、地形、医院/避难所项 | **P1** |
| 5 | P5 需求与预算 | **成立**：P5 用全域人口加权，不是 P4 暴露人口 1,906；**不成立**：8.262M 与 7.749M 不是不同目标 | **P1**（需求口径）/ **P2**（预算数字） |

---

## 1. P1：常数/线性基线

### 结论

**部分成立。**

- 论文确实没有 all-water、all-dry、常数模型或线性基线数值。
- 但“官方要求至少一个简单可复现基线”在本次提供的官方题面及全部官方 PDF/文本中没有依据，需核查该说法的来源。

### 证据

- `paper/main.tex:176` 只有定性句：

  > “A model that predicts all water would score well on aggregate pixel accuracy but fail on the small patches that dominate the area error.”

- `paper/main.tex:258-370` 的 P1 全节没有 all-water/all-dry 或常数、线性基线数值。
- `paper/tables/tab_p1.tex` 只有 5 个学习模型行：SAR、optical、early、concat、cross，没有基线行。
- `paper/tables/tab_validation.tex` 的 P1 independent check 只列 261 patches、per-patch IoU、area error、sparse-water frontier、three loss arms，没有常数基线数值。
- `paper/numbers.tex` 没有 P1 基线宏。
- `<workspace>\2026apmcm官方文件\_extract\problem_A.txt:85-97` 只要求独立样本评价、面积估计误差、相对面积误差、空间重叠、不同地表覆盖下 FP/FN 影响，没有 “baseline / 简单基线 / 至少一个简单可复现基线” 字样。
- `format_spec.txt:48` 只有 “simple in expression”，与基线无关；`rules_discipline.txt`、`rules_notice.txt` 也没有基线要求。

### 复算

输入：

- `work/split.json`：`val_idx` 长度 261，`train_idx` 长度 739，`n_val=261`，`n_train=739`。
- `work/cache/label.npy`：shape `(1000, 256, 256)`，dtype `uint8`。

all-water（所有像素预测为水）：

- `aggregate_iou = 0.14020833567184507`
- `mean_patch_iou = 0.14020833567184507`
- `median_patch_iou = 0.041900634765625`
- `zero_water_patches = 11`
- `true_area_min / median / max = 0 / 2746 / 64949 px`

all-dry（所有像素预测为干）：

- `aggregate_iou = 0.0`
- `mean_patch_iou = 0.0421455938697318`
- `median_patch_iou = 0.0`

与 `review/audit_p1_baseline.json` 对照：

- `all_water.aggregate_iou`、`mean_patch_iou`、`median_patch_iou`、`zero_water_patches` 全部逐位一致。
- `all_dry.aggregate_iou`、`mean_patch_iou`、`median_patch_iou` 全部逐位一致。
- 但 `mean_area_bias_nonzero=148.31722415817478`、`median_area_bias=21.002280719050905` 与按论文定义 `(pred−true)/true` 复算的 `147.31722415817484 / 20.002280719050905` 各多 1.0；该 JSON 实际采用 `pred/true` 比值，不是相对偏差。引用时必须注明口径。

附带事实核对：

- 验证集 all-water 的 pixel accuracy 约为 `0.1402`，all-dry 约为 `0.8598`；全 1000 patch 分别约为 `0.1899 / 0.8101`。
- 因此 `main.tex:176` 的 “all water would score well on aggregate pixel accuracy” 方向写反：高像素准确率来自 all-dry，不是 all-water。

### 最小修复

1. 在 P1 结果表增加一行 `all-water`、一行 `all-dry`，数值直接引用 `review/audit_p1_baseline.json` 的 `all_water` / `all_dry` 键；表中同时注明 `mean_area_bias_nonzero` 是 `pred/true` 比值口径。
2. 将 `main.tex:176` 改为类似：

   > “An all-dry prediction would score about 86% on aggregate pixel accuracy but would miss every water patch; an all-water prediction would score only about 14%.”

3. 若“至少一个简单可复现基线”来自外部评审细则，补充该细则的出处；若仅来自内部审稿建议，按 P2 处理即可。

---

## 2. P2：代价公式与代码不一致

### 结论

**成立。** 论文公式缺少“高估时权重为 1”的分段，导致按公式字面复现不出代码/正文的 36 与 9。

### 证据

`paper/main.tex:383-388`：

```tex
C(a,k)=w_under(a)|a-k|^2,\qquad
w_under=(0,\,1,\,1.5,\,4)
```

正文接着说：

> “predicting general when the truth is extremely strong costs 4×3²=36, while the reverse costs 1×3²=9”

`code/03_p2_grading.py:75-83`：

```python
def cost_matrix():
    # C[assigned, reference]; under-estimation weights grow with severity
    w_under = np.array([0.0, 1.0, 1.5, 4.0])
    C = np.zeros((4, 4))
    for a in range(4):
        for k in range(4):
            d = abs(a - k)
            C[a, k] = d * d * (w_under[k] if a < k else 1.0)
    return C
```

使用处在 `code/03_p2_grading.py:97`：

```python
wc = cnt @ C.T   # (bins,4)
```

`cnt[:,k]` 的列是 reference grade，因此矩阵按 `C[assigned, reference]` 使用。

### 方向核对

| 真值 → 预测 | 论文公式字面 | 代码 `C[assigned,reference]` | 正文 |
|---|---:|---:|---:|
| extreme → general（低估） | `4×3²=36` | `36` | `36` |
| general → extreme（高估） | `0×3²=0` | `1×3²=9` | `9` |

论文公式只对低估加权：`w_under(a)` 以 reference `a` 取值。按公式，truth=general（a=1）、pred=extreme（k=4）时 `w_under(1)=0`，代价为 0；但代码对高估使用 `else 1.0`，所以给出 9。正文的“reverse costs 1×3²=9”与代码一致，与公式不一致。

### 最小修复

将 `main.tex:385-386` 的公式改为包含高估分支的形式，例如：

```tex
C(a,k)=\bigl[w_{\mathrm{under}}(a)\mathbf{1}\{k<a\}
+\mathbf{1}\{k\ge a\}\bigr]|a-k|^2
```

并在公式下注明：“`a` 为 reference grade，`k` 为 predicted grade；高估使用单位权重 1.0。” 代码无需改动。

---

## 3. P3：新增面积口径与算术不闭合

### 结论

**成立。**

`results/p40_reconcile.json` 明确支持 **6.51 km² 是并集基线**，而 **15.64 km² 是 0704 单期基线**；论文摘要、§6 结果段、建议信和结论均以 15.64 作为 headline，6.51 只作为区间下界或“更严格替代”。

### 证据

`results/p40_reconcile.json` 关键键：

- `published.baseline_0704 = 15.64`
- `published.baseline_0627 = 10.35`
- `published.baseline_inter = 19.59`
- `published.baseline_union = 6.51`
- `published.envelope_min = 6.51`
- `published.envelope_max = 22.99`
- `published.gross = 15.64`
- `published.net = 12.04`
- `published.drained = 3.59`

复现：

- `reproduction_of_published[0]`：`baseline_0704`，`recomputed_km2=15.6357`，`abs_diff_km2=0.0043`，`matches=true`
- `reproduction_of_published[1]`：`baseline_0627`，`recomputed_km2=10.3471`，`matches=true`
- `reproduction_of_published[2]`：`baseline_inter`，`recomputed_km2=19.5863`，`matches=true`
- `reproduction_of_published[3]`：`baseline_union`，`recomputed_km2=6.5072`，`matches=true`

归因：

- `attribution.why[3]`：

  > “真正的方法差异只有一条：15.64 用 0704 单期当基线，而 0704 是三期里最干的一期（共同足迹水体 5.541 km²，0627 是 6.779，0716 是 9.784）。拿最干的一期当‘洪水前’，必然把 0627 已经是水、0704 退成陆地的那些像元算成‘新增’。并集基线（6.51）要求两期都非水，才是物理上正确的‘洪水前’。”

- `attribution.decomposition_of_the_gap_15p64_to_6p51.total_gap_km2 = 9.13`
- `attribution.decomposition_of_the_gap_15p64_to_6p51.due_to_baseline_choice_km2 = 9.13`
- 同键 `note`：

  > “全部 9.13 km² 的差额都来自‘哪一期算洪水前’这一个自由度，不来自阈值、不来自清洗、不来自归一化。”

裁决：

- `verdict.recommended_value_km2 = 6.5072`
- `verdict.which_end_of_the_published_envelope_does_the_data_support = "the lower end (6.5 km² order), not 15.64"`
- `verdict.recommended_interval_km2 = [2.6176, 9.0983]`
- `verdict.outside_envelope = true`
- `verdict.outside_direction = "below the lower bound (2.62 < 6.51), never above the point estimate"`

### 论文中的 15.64 使用位置

- 摘要 `paper/main.tex:110`：`\PthreeArea` = 15.64（`paper/numbers.tex:163`），范围 `6.51--22.99`（`numbers.tex:212,215`）。
- §6 结果 `paper/main.tex:430`：使用 15.64、12.04、3.59，并声称“Measured on the same cleaned masks”。
- §6 说明 `paper/main.tex:457`：仅把 union 6.51 称为 “stricter alternative”。
- 建议信 `paper/main.tex:558`：`\PthreeArea` = 15.64 + 6.51–22.99。
- 结论 `paper/main.tex:602`：15.64 + 6.51–22.99。
- 数据表 `paper/main.tex:738`：15.64；`paper/main.tex:739`：0.4808%。

### 算术

```text
84.60 + 15.64 − 3.59 = 96.65
98.67 − 96.65 = 2.02

15.64 − 3.59 = 12.05
12.05 − 12.04 = 0.01（四舍五入）

98.67 − 84.60 = 14.07
14.07 − 12.04 = 2.03
```

因此，`84.60 + 15.64 − 3.59` 与 `98.67` 相差 **2.02 km²**；`98.67 − 84.60` 与 `12.04` 相差 **2.03 km²**。

`results/multitemporal_report.md:84-86` 明确说明：

- `84.60/98.67` 是未清洗掩膜值；
- 清洗后为 `83.77101759107246 / 97.75184122647258 km²`；
- `15.64/3.59` 是清洗后值；
- 论文同一段混用未清洗水体面积与清洗后增量，造成约 2.02–2.03 km² 的缺口。

此外，`results/p3_domain_calib.json → reconcile_receded` 同时记录：

- `water_total_km2.pre = 84.6`
- `water_total_km2.flood = 98.67`
- `cleaned.new_km2 = 15.64`
- `cleaned.receded_km2 = 3.59`
- `net_km2.cleaned = 12.04`

这组数本身不能闭合：按前三项，净增应为 `98.67−84.60=14.07`；按 `15.64−3.59` 应为 `12.05`；`12.04` 与两者都不一致。

### 最小修复

1. 统一 P3 的水体面积口径：把 `84.60/98.67` 改成清洗后值 `83.7710/97.7518`，或在表格和正文明确标注“水体面积为未清洗、增量为清洗后”。
2. 用同一套清洗掩膜重算 `new / receded / net`，保证 `pre + new − receded = flood`；当前 `15.64 / 3.59 / 12.04` 与 `84.60 / 98.67` 不可同时成立。
3. 摘要、§6、建议信不要只写 15.64 作为“新增淹没面积”。最小改法二选一：
   - 采用 `p40_reconcile.verdict.recommended_value_km2 = 6.5072`，区间使用 `2.6176–9.0983`；
   - 或保留 15.64，但全文统一标注为“4 July single-baseline operational estimate”，并同时报告 union baseline 6.51（或 6.5072），不得把 15.64 当并集基线。

---

## 4. P4：E_c 指标缺失

### 结论

**成立。** E_c 目前只有人口、建成区、道路、强度四项，缺新增淹没面积、淹没比例、地形、医院/避难所项。

### 证据

`paper/main.tex:467` 的文字是：

> “The assessment unit is a 1~km grid cell, over which we compute flood area, exposed population, built-up area, road length and mean intensity.”

但 `paper/main.tex:469` 的公式只有四项：

```tex
E_c=0.40\tilde{P}_c+0.30\tilde{B}_c
    +0.15\tilde{R}_c+0.15\tilde{I}_c
```

- `flood_area` 只在 `main.tex:467` 被“计算”，没有进入 `E_c`。
- 没有 `inundation proportion`（淹没面积占格网/场景比例）项。
- 没有地形项（slope / elevation / relief）。
- 没有医院/避难所项（facility exposure 或最近距离）。

`paper/tables/tab_p4.tex` 只有四行：

- Population
- Built-up area
- Road length
- Mean density

没有 flood area、inundation proportion、terrain、hospital/shelter 行。

`code/05_p4_exposure.py:128` 与论文公式一致：

```python
comp = 0.40*rank(pop_exp) + 0.30*rank(built_exp) \
     + 0.15*rank(road_exp) + 0.15*rank(inten)
```

没有 flood_area、比例、地形或设施项。

### results/p4_exposure.json 的 POI 计数

- `poi_counts = {hospital: 2, clinic: 0, doctors: 0, shelter: 0, school: 8}`
- `poi_in_flood = {hospital: 0, clinic: 0, doctors: 0, shelter: 0, school: 0}`

其他关键值：

- `flood = {area_km2: 15.64, flooded_cells: 616, share_pct: 0.4808}`
- `exposure = {population: 1906, built_m2: 17780, road_km: 0.05, mean_intensity: 0.74}`
- `totals.population = 1024802`

补充：

- `paper/numbers.tex:251` 的 `\PfourFlood=15.64` 在 `main.tex` 和 `tables/` 中完全未被引用。
- `paper/numbers.tex:187` 的 `\PfourFloodShare=48.5` 来自 `code/11_numbers.py:186` 的 `pg4["grade_field"]["harmonised"]["share"][1]*100`，是等级面积 share，不是 flood-area share。`results/p4_grade.json → grade_field.harmonised.share[1]=0.4855` 可核对；P4 真实的 flood area share 是 `results/p4_exposure.json → flood.share_pct=0.4808`。
- `main.tex:479` 只报告 `\PfourCells=616` / `\PfourCellsTotal=3304` = `18.6%` 的格数占比，没有报告 15.64 km² 或 0.4808% 的面积占比。

### 最小修复

1. 在 P4 增加一张核心指标表，至少报告 `flood.area_km2=15.64`、`flood.share_pct=0.4808`、`poi_counts` 与 `poi_in_flood`；不要只用 `PfourFloodShare=48.5` 这个错误宏。
2. 将 `E_c` 至少扩展为五项：人口、建成区、道路、强度、新增淹没面积/比例；若模型不允许加项，则在正文明确说明 `E_c` 是“暴露排序指数”，新增面积/比例单独作为 P4 核心指标报告，不能声称已经进入综合模型。
3. 地形项最小实现：从 P2 的 DEM 聚合 `slope`/`elevation` 到 1 km 格网，加入 `E_c` 或做低洼 vs 高地暴露对比。
4. 医院/避难所项：本场景 `poi_in_flood` 全为 0，最小合规做法是保留 `poi_counts`/`poi_in_flood` 表并在正文说明“本场景设施暴露为 0，设施项不参与排序”；不能把 48.5 误当 flood share。

---

## 5. P5：需求口径与预算数字

### 结论

- **需求口径：成立。** P5 用全域 1 km 人口按淹没比例加权，不是 P4 暴露人口 1,906。
- **8.262M 与 7.749M 是不同目标：不成立。** 两者是同一目标函数下的贪心解与精确 MILP 解。

### 需求权重证据

`code/06_p5_opt.py:88-91`：

```python
dem_mask = pop_cell > 20
w = pop_cell.copy()
w = w * (1.0 + 2.0 * np.clip(flood_cell, 0, 1))
w[~dem_mask] = 0
```

- `pop_cell` 来自与 P4 相同的 `pop_window.npz`，是全域 1 km 人口栅格。
- `flood_cell` 来自 `work/p4_grid.csv` 的每格 `flood_km2`，仅作为 1–3 倍权重。
- `p5_opt.json.settings.demand_total = 1,031,737.0`
- `p4_exposure.json.totals.population = 1,024,802`
- `p4_exposure.json.exposure.population = 1,906`
- `1,031,737 / 1,024,802 ≈ 1.0068`；`1,031,737 / 1,906 ≈ 541.3`

因此 P5 的需求是“全域人口 × 淹没加成”，不是 P4 的 `exposure.population=1,906`。

论文内部的直接矛盾：

- `main.tex:223` 假设写：“Demand is proportional to exposed population.”
- `main.tex:171` Task Chain 写：“Problem 5 treats the resident population of each one-kilometre cell as demand, weights it by whether the cell is inundated.”
- `main.tex:476` 写：“Problem 5 uses population as demand, not this score.”
- `main.tex:495` 写：“300 demand points aggregated from the population raster.”

代码与 `main.tex:171`/`495` 一致，和 `main.tex:223` 的“exposed population”不一致。

### 8.262M 与 7.749M

- `results/p5_budget.json.rows[2]`（P=10）：

  - `total_dist = 8,261,779.687553429`
  - `mean_dist_km = 8.00764427687821`
  - `coverage = 0.7127585617243714`
  - `min_zone_cov = 0.5402351565086293`

- `results/p5_opt.json.exact_pmedian`：

  - `status = "Optimal"`
  - `total_dist = 7,748,905.7681861995`
  - `max_zone_dist = 8.038022260257106`
  - `min_zone_cov = 0.6414557517469881`
  - `coverage = 0.731768468922087`

差值：

```text
8,261,779.69 − 7,748,905.77 = 512,873.92
512,873.92 / 7,748,905.77 ≈ 6.62%
```

`code/25_p5_budget.py:25` 明确读取 `p5_opt.json["efficiency_curve"]`；`code/06_p5_opt.py:196` 注释为 `# efficiency curve P=5..20 (pure distance greedy)`；`code/06_p5_opt.py:207-227` 是 CBC MILP 精确 p-median。两者都调用同一个 `evaluate()` 的 `f1=(wS*D[:,a['sidx']].min(axis=1)).sum()`，因此是同一目标、不同算法，不是不同目标。

`main.tex:495-510` 只使用 exact `7.749M` 和 recommended `7.799M`，没有把 `8.262M` 当作论文结果；8.262M 只在 `p5_budget.json` 的内部贪心曲线中。若正文引用 8.262M 并称其为精确最优，才是错误；当前正文没有这样使用。

### 最小修复

1. 在 `main.tex:223` 将 “Demand is proportional to exposed population” 改成与代码一致的表述，例如：

   > “Demand is the resident population of each 1 km cell, weighted by its inundation fraction (1–3×).”

2. 在 P5 数据表明确列出 `demand_total=1,031,737`、其中 `exposure.population=1,906` 的占比约 `0.18%`，说明服务口径是全域人口而非仅淹没人口；若实际要服务的是暴露人口，则必须改代码重跑，不能只改文字。
3. 若保留 `p5_budget.json` 的 8.262M，必须标注“pure-distance greedy, P=10”并说明它不等于 `exact_pmedian` 的 7.749M；正文不要混用两个数字作为同一最优值。

---

## 优先级排序

1. **P3（P0）**：15.64 与 6.51 的口径及算术不闭合，摘要、§6、建议信全部受影响。
2. **P4（P1）**：官方 P4 核心指标缺失，E_c 目前不能支撑“综合灾害评估”表述。
3. **P5（P1）**：需求人口口径与假设段直接矛盾；8.262/7.749 本身不是论文错误，但必须标清贪心/精确。
4. **P2（P1）**：公式缺 else 分支，复现者按公式会得到错误代价矩阵。
5. **P1（P2）**：基线数值缺失；官方文件没有“简单基线”硬性要求，但 `main.tex:176` 的 all-water 方向写反，建议至少按 P1 修正该句。
