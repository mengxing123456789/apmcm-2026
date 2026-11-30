# P2 → P4 → P5 端到端耦合实测报告

> 本文件由 `code/32_couple_table.py` 从 JSON 生成，报告里每个数字都取自括号内标注的结果文件。

## 1. 结论

**一、暴露的「量」不变，「严重度」减半。** 把 P2 的四级 grade 真正作为 P4 的强度项之后，受淹格数 616、暴露人口 1906 人、建筑面积 17,779 m²、道路 0.047 km 四项与现状版逐位相同（`p4_grade.json`），因为 grade 定义在 P3 掩膜之内，只能在掩膜里重排、不能增删格；真正变的是严重度加权暴露，从 1559.0 人·单位降到 702.4（−54.9%）（`p4_grade.json`）。

**二、优先格清单会变，但只变两格。** 用 grade 排序后，现状版 top-10 有 8/10 存活，最大位移 28 位，Spearman 0.9746（`p4_grade.json`）；grade 与 VV 跌幅的 Pearson 只有 0.4421（`p4_grade.json`），说明 grade 不是跌幅的换名重编码，两者确实在讲不同的严重度故事。

**三、分级对选址零影响，这是结构性负结果。** 四种需求权重（无洪水项、已发表二值项、面积加权 grade 项、面积盲 grade 项）下精确 p-median 给出**完全相同**的 10 个站点，坐标位移 0.000°（`p5_grade.json`）；把奖励强度从 0 扫到 20（已发表值的 10 倍）站点集合仍不变（`p5_grade.json`）。原因是洪水只占场景 0.48%，二值奖励只抬高总需求权重 0.83%（`p5_grade.json`），严重度信息根本没有足够的质量可以重新分配。

## 2. P4 耦合前后对照表

| 方案 | 受淹格 | 洪水 km² | 暴露人口 | 建筑 m² | 道路 km | 平均强度 | 严重度加权暴露 | top-10 重合 | Spearman | 最大位移 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A_vv_drop (status quo) | 616 | 15.634 | 1906 | 17,779 | 0.047 | 0.7401 | 1559.0 | 10/10 | 1.0000 | 0 |
| B_grade_harmonised (coupled) | 616 | 15.634 | 1906 | 17,779 | 0.047 | 0.3402 | 702.4 | 8/10 | 0.9746 | 28 |
| C_binary (severity dropped) | 616 | 15.634 | 1906 | 17,779 | 0.047 | 1.0000 | 1906.0 | 7/10 | 0.9644 | 26 |
| D_grade_absolute (naive transfer) | 616 | 15.634 | 1906 | 17,779 | 0.047 | 0.0000 | 0.0 | 7/10 | 0.9644 | 26 |

全部数字来自 `p4_grade.json`；`A_vv_drop` 一列的受淹格/暴露人口/建筑/道路与 `p4_exposure.json` 逐位一致（脚本内有四条 assert 校验）。

**grade 迁移的两版，必须说清楚。** P2 的四个阈值是在训练域的 `S = p(0.4+0.6T)exp(-0.5σ)` 上标定的，而横州没有 grade 真值，只能迁移。两版都跑了：

- **绝对迁移（`D_grade_absolute`）**：阈值原样套到横州 S 上。结果是退化的——洪水像元里 grade 0 占 100.0%，grade 3/4 一个都没有（`p4_grade.json`），平均强度 0.0，严重度加权暴露 0.0。原因很直接：P1 在洪水像元上饱和于 p≈0.98（`p4_grade.json` 的 `p1_probability_on_flood_labels`），而横州 VV/VH 判别器饱和于 p≈0.166（`p4_grade.json` 的 `p_on_flood`），两者概率尺度根本不同。

- **分位对齐迁移（`B_grade_harmonised`，主口径）**：把横州 S 通过 201 点分位插值映到训练域洪水 S 分布上，再套同一组绝对阈值。得到的等级构成 none 0.0%, general 48.5%, relatively strong 24.4%, strong 27.0%, extremely strong 0.0%，对照训练域 none 0.0%, general 48.6%, relatively strong 24.3%, strong 14.4%, extremely strong 12.7%（`p4_grade.json`）。

选分位对齐为主口径的理由：P2 的阈值实质上是训练域洪水 score 的分位切点（实测累计分位 48.7 / 73.0 / 87.3，即各等级面积份额 0.4865 / 0.2432 / 0.1436 / 0.1267，`p2_grading.json` 的 `area_km2`），所以绝对套用到另一个饱和度不同的判别器上，量到的是**判别器差异**而不是**严重度差异**。这一条是本节最容易被审稿人打的地方，已在 §6 第 1 问里正面回答。

**按主导等级分层（分位对齐版）**

| 主导等级 | 格数 | 暴露人口 | 建筑 m² | 道路 km | 洪水 km² | 主导等级平均占比 |
| --- | --- | --- | --- | --- | --- | --- |
| none | 0 | 0.0 | 0 | 0.000 | 0.000 | — |
| general | 506 | 1510.6 | 14,314 | 0.047 | 8.280 | 0.8485 |
| relatively strong | 50 | 288.2 | 2,611 | 0.000 | 2.559 | 0.5521 |
| strong | 60 | 107.2 | 854 | 0.000 | 4.795 | 0.6494 |
| extremely strong | 0 | 0.0 | 0 | 0.000 | 0.000 | — |

`p4_grade.json`。**110 格（17.9%）被 grade≥2 主导，但没有任何一格被 grade 4 主导。** 这是横州洪水本身的形态决定的：15.64 km² 的洪水摊在 1 km 网格上，单格淹没占比中位数只有 0.86%（`couple_table.json` 的 `flood_fraction`），主导等级必然是低等级；而 grade 3 主导的 60 格平均主导占比只有 0.65，即这些格里的等级本身也是混的。

## 3. P5 耦合前后对照表

| 需求权重 | 总需求 | 总距离 | 平均距离 km | 10 km 覆盖率 | 最差分区间覆盖率 | 最差分区间均距 km | 站点变动 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W0_none | 1,023,219 | 7,684,044.7 | 7.509680 | 0.7316 | 0.6409 | 8.0542 | 0/10 移动 |
| W1_binary | 1,031,737 | 7,748,905.8 | 7.510547 | 0.7318 | 0.6415 | 8.0380 | — |
| W2_grade | 1,026,433 | 7,708,947.5 | 7.510424 | 0.7316 | 0.6411 | 8.0480 | 0/10 移动 |
| W3_grade_area_blind | 1,145,413 | 8,491,715.2 | 7.413671 | 0.7409 | 0.6321 | 8.0545 | 0/10 移动 |

`p5_grade.json`。`W1_binary` 精确复现已发表的 P5 结果（总距离 7,748,905.768 对 `p5_opt.json` 的 7,748,905.8），脚本内有一条 assert 卡住需求总量，保真度成立。

**十个站点一个都没动。** 按坐标匹配（容差 0.02°，不按 cell id）：

| 对比 | 未移动 | 移动 | 最大位移 ° |
| --- | --- | --- | --- |
| W1_vs_W2 | 10/10 | 0 | 0.00000 |
| W1_vs_W0 | 10/10 | 0 | 0.00000 |
| W0_vs_W2 | 10/10 | 0 | 0.00000 |
| W1_vs_W3 | 10/10 | 0 | 0.00000 |
| W2_vs_W3 | 10/10 | 0 | 0.00000 |

`p5_grade.json`。坐标完全重合，不是容差放宽的结果。

**为什么不动：三条证据。**

1. **强度不够，不是形式不对。** 把奖励系数 λ 从 0 扫到 20（已发表值是 2），二值项与 grade 项的站点集合**始终不变**，`first_change_lam` 均为 null（`p5_grade.json` 的 `lambda_sweep`）。λ=20 时二值项总距离从 7,684,044.7 涨到 8,332,655.3、需求总量涨 8.3%，站点仍不动（`p5_grade.json`）。

2. **可分配的质量太小。** 洪水覆盖场景 0.48%（`p3_stats.json`），落在洪水格上的人口 187,430 / 1,024,802 = 18.3%（`p5_grade.json` 的 `pop_on_flooded_cells`），而单格淹没占比中位数 0.86%、最大 0.4195（`couple_table.json` 的 `flood_fraction`，由 `work/p4_grid.csv` 现算，616 格中 530 格低于 0.05），所以二值奖励只抬高总需求 0.83%、grade 奖励只抬高 0.31%（`p5_grade.json`）。不到 1% 的质量重分配，p-median 的最优解不会变。

3. **连 11.9% 的质量重分配也不动。** 面积盲的 grade 权重（`W3_grade_area_blind`）把总需求抬高 11.9%（`p5_grade.json`），总距离 +9.586%、覆盖率 +1.244%、最差分区间覆盖率 -1.465%，站点集合**仍然一模一样**。所以不敏感是结构性的（候选格网 + 距离主导），不是量级问题。

补充：只给 grade≥3 的格加权时，满足 `pop>20` 的这类格数为 28（`p5_grade.json`），总需求 1,051,318、总距离 7,857,911.5，站点集合与 `W1_binary` 完全相同（`same_as_W1` 为 true）——因为横州洪水里被 grade≥3 主导的格太少，这个方案在解空间里就是 `W1_binary` 的一个近似。

## 4. 端到端价值表

每一行是一条箭头。`do nothing` 列写的是把这条箭头换成「不做」的具体做法，末列是下游结论的代价。

| # | 环节 | 换掉上游 = 怎么做 | 度量 | 有耦合 | 无耦合 | 代价 / 结论 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 | P1 probability field -> P2 four-level grade | cut the raw probability with quantile thresholds instead of the DP-calibrated score S = p(0.4+0.6T)exp(-0.5 sigma) | share of flood pixels whose grade changes | 0.0000 | 0.0238 | threshold choice alone re-grades 2.38% of flood pixels; the score construction itself is what makes the four levels cost-optimal, not the cut points | `p2_grading.json` |
| L2 | P2 grade -> P4 severity-weighted exposure | keep the VV backscatter drop as the intensity term (status quo) | severity-weighted exposed population (person-units) | 702.4000 | 1,559.0000 | graded severity cuts severity-weighted exposure by half; the exposed-population headline itself does not move | `p4_grade.json` |
| L3 | P2 grade -> P4 priority ranking | rank cells by backscatter drop instead of by grade | top-10 cell overlap with the status-quo ranking | 8/10 | 10/10 | two of the ten priority cells change and the worst displacement is 28 places, so the shortlist a responder would act on is not the same list | `p4_grade.json` |
| L4 | P2 grade -> P5 station siting | weight demand by the binary flood extent instead of by grade | stations that move (coordinate match, 0.02 deg) | 0 | 0 | no station moves; total distance changes by -0.516% and 10-km coverage by -0.027% | `p5_grade.json` |
| L5 | P3 flood mask -> P4 exposure (the base the chain stands on) | switch the water baseline from 2026-07-04 to the inter-scene intersection | new-flood area (km2) | 15.6400 | 19.5900 | the mask alone spans 6.51-19.59 km2 across five baselines (x3.01) and 11.78-22.99 km2 across the threshold sweep (x1.95); this dwarfs every severity effect measured downstream | `p3_stats.json` |
| L6 | P1 segmentation quality -> P2 grade | swap the chosen P1 member for the weakest member in the ensemble table | aggregate IoU spread across the 16 members | 0.8385 | 0.3642 | the member set spans 0.3642-0.8385 IoU (x2.3), but the three reported seeds of the chosen architecture sit in a 0.0098 band, so the seed-level effect on P2 is NOT-RUN: propagating it needs a full P2+P4+P5 re-run per seed, which is outside this task; the exposure layer would move with the mask, not with the grade | `p1_ensemble.json` |

把六行按「下游结论改变多少」排序，得到这条链的真实价值分布：**P3 掩膜（五个基线口径下 6.51–19.59 km²，`p3_stats.json`）≫ P2 严重度（严重度加权暴露 −54.9%，`p4_grade.json`）> P2 阈值标定（重分级 2.38% 洪水像元，`p2_grading.json`）> P4 优先格排序（10 格里换 2 格，`p4_grade.json`）≫ P5 选址（0 个站点移动，`p5_grade.json`）。**

## 5. 可写进论文的新段落（英文，LaTeX 片段）

```latex
% ----------------------------------------------------------------
% Section: end-to-end coupling of the grading, exposure and siting models
% Place after the P5 results table; cites Tables \ref{tab:p4couple} and \ref{tab:p5couple}.
% ----------------------------------------------------------------
\subsection{Does the severity grade actually reach the downstream models?}

We test whether the four-level severity grade is load-bearing or decorative. The grade field is rebuilt on the Hengzhou scene by evaluating the same score $S=p\,(0.4+0.6T)$ on Sentinel-1 backscatter and terrain and cutting it at the four thresholds calibrated in the training domain. Because the Hengzhou water detector saturates at a lower probability than the convolutional model does, we report two transfer variants. The absolute transfer assigns every one of the 28,959 flood pixels to grade none and is degenerate; the harmonised transfer, which maps the Hengzhou score onto the training-domain flood-score distribution before cutting, is used for all numbers below, with the absolute variant retained as a robustness row.

Passing the grade into the exposure model changes what the map says but not how much is exposed. Flooded cells (616), exposed population (1,906) and exposed built-up area (17,779\,m$^2$) are invariant by construction, because the grade is defined on the flood mask and can only re-rank cells inside it. Severity, however, moves substantially: replacing the backscatter-drop intensity with the normalised grade lowers the mean cell intensity from 0.740 to 0.340 and severity-weighted exposure from 1,559 to 702 person-units, a 54.9\% reduction. Eight of the ten highest-priority cells survive the swap and the largest rank displacement among them is 28 places. The two severity signals are only moderately correlated (Pearson 0.442), so the grade is not a re-encoding of the backscatter drop.

Passing the grade into the siting model changes nothing measurable. Under four demand systems---no flood term, the published binary extent term, an area-weighted grade term, and an area-blind grade term that inflates total demand by 11.9\%---the exact $p$-median returns the identical ten sites, with zero coordinate displacement at a $0.02^\circ$ tolerance. Sweeping the bonus strength from 0 to 20, ten times the published value, also leaves the site set unchanged. The reason is structural rather than numerical: the flood covers 0.48\% of the scene and the binary bonus adds only 0.83\% of total demand weight, so severity has almost no mass to redistribute, and the optimum is driven by the candidate lattice and the population field. We report this as a negative result. It does not weaken the exposure coupling, but it does mean that the claim of an end-to-end chain must be stated as \emph{probability field and grade feed exposure, while siting consumes the flood extent only}.
```

## 6. 局限与审稿人会问的三个问题

### 6.1 局限

1. **横州没有 grade 真值。** 四级 grade 只能靠 P2 阈值迁移得到，主口径是分位对齐。绝对迁移已给出并判为退化（grade 3/4 占比 0，`p4_grade.json`），这既暴露了迁移的脆弱性，也说明「同一组阈值跨域直接用」是不成立的。

2. **横州的 p 来自 VV/VH 逻辑回归，不是 P1 网络。** 横州无训练标签，P1 无法直接推断。逻辑回归的 AUC 0.9835（`p4_grade.json` 的 `logit`）是在 P3 掩膜本身上拟合的，只说明可分性，不是精度。它能提供的只是掩膜内部的概率梯度，掩膜边界仍完全由 P3 决定。

3. **σ 项被丢掉了。** P2 的 score 含 `exp(-0.5σ)`，横州没有 P1 多种子集合，σ 无从定义，所以横州 S 里这一项缺省。这会让横州 S 略高于含 σ 的形式，但由于随后做了分位对齐，对等级构成没有影响，只影响绝对值的可读性。

4. **P5 的不敏感可能与候选格网有关。** 180 个候选点（`p5_grade.json` 的 `settings`）由 KMeans 在 `slope<15 & flood<0.05 & pop<8000` 的格上聚类得到，格网本身已经固定了可选位置的粒度。站点「不动」是在这个格网下的结论，不是「在任何连续平面上都不动」的结论。

5. **P4 与 P5 的人口口径仍不一致。** P4 的暴露人口是 1906 人（`p4_grade.json`），P5 的需求总量是 1,031,737 人（`p5_grade.json`，全区人口）。这是 review F5 的问题，不在本次耦合任务范围内，但它意味着「暴露→选址」这条箭头在人口口径上还没有真正接上。

### 6.2 三个必答题

**Q1：横州没有 grade 真值，你凭什么说分位对齐迁移是合理的？**

A：因为它迁移的是**相对严重度序**，不是绝对值，而 P2 的阈值本质上就是序的切点。证据：把训练域洪水 score 按四个阈值切开，累计分位正好落在 48.7 / 73.0 / 87.3 分位，对应各等级面积份额 0.4865 / 0.2432 / 0.1436 / 0.1267（`p2_grading.json` 的 `area_km2`），而 P2 自己也报告了 DP 阈值与分位阈值的重分级率只有 0.0238（`p2_grading.json`），说明这套阈值对「按序切」这件事本身不敏感。绝对迁移的退化（grade 3/4 为 0）恰恰证明了不这么做的后果。

**Q2：既然暴露人口一点没变，那 P4 的耦合是不是只改了排序、没改结论？**

A：暴露人口的**总量**不变是数学必然，不是发现——grade 定义在掩膜内，不可能增删受淹格。耦合改的是「谁最该先去」：严重度加权暴露从 1559.0 降到 702.4（`p4_grade.json`），top-10 里换掉 2 格、最大位移 28 位。对应急响应来说，「先去哪 10 个格」比「全区共淹了多少人」更可执行，所以这个改变是有操作意义的。但如果论文把「暴露人口」当作核心指标，那确实应当承认耦合对它无影响。

**Q3：P5 完全不动，是不是说明你的 grade 传下去失败了？**

A：不是失败，是 P5 的设计里严重度没有质量可用。三条证据（`p5_grade.json`）：λ 扫到 20 站点不动、二值奖励只抬高总需求 0.83%、面积盲 grade 权重抬高 11.9% 站点仍不动。所以正确的结论是「在洪水占比 0.48% 的场景里，p-median 选址由人口与候选格网决定，对洪水严重度不敏感」，而不是「grade 没用」。论文里那句 the same probability field ... feed the exposure and siting models 必须改成分级只喂到暴露层、选址层只吃洪水范围——这正是 §5 段落的最后一句。
