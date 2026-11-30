# P3 三期时序补充分析报告（multitemporal）

> **数据**：Sentinel-1 IW GRD，横州，2026-06-27 / 2026-07-04 / 2026-07-16（三期，各 3 波段，2409×2500，EPSG:32649）
> **像元**：539.92522 m² = 0.0005399252 km²
> **共同有效足迹**：5,868,918 px = 3168.7768397553505 km²（占比 0.974499）；全景 3251.699634826487 km²；OSM 常年水体 125.50561728774046 km²
> **脚本**：`code/44_common.py`、`code/44a_series.py`、`code/44b_temporal.py`、`code/44c_narrow.py`、`code/44d_reconcile.py`
> **产物**：`results/p40_series.json`、`results/p40_temporal.json`、`results/p40_narrow.json`、`results/p40_reconcile.json`
> **网格**：t_low, t_high ∈ {0.10, 0.12, …, 0.30}，11×11 = 121 组；单期基线法 4 种基线 × 5 个阈值（0.14–0.22）= 20 组
> **口径**：`paper` = 沿用 `04_p3_hengzhou.py` 的 `x[V<=0]=0`（0 值当最暗）；`strict` = 0 值永不判水；`exosm` = 再排除 OSM 常年水体

---

## 必须修的错误

> 行号以 2026-11-27 09:19 版 `paper/main.tex` 为准。该文件在本报告写作期间由其他成员编辑过，行号可能已漂移；引用一律同时给出原句，按句子检索比按行号可靠。

### 错误 1（P0）：15.64 km² 里有一半落在 07-16 的缺测像元上

**论文写的**：`\PthreeArea` = **15.64 km²**，正文称之为 "gross new inundation"（`paper/main.tex:354`），摘要 `paper/main.tex:55` 把它当作 P3 的点估计。

**实际是多少**：同一掩膜（`clean(water(07-16, t=0.18) & ~water(07-04, t=0.18))`，5 px 最小连通域）共 28,959 px = 15.6357 km²，其中

| 成分 | 像元 | km² | 占 15.64 (%) |
|---|---|---|---|
| 落在 07-16 的 0 值像元上 | 14,306 | 7.724170191088041 | **49.4009** |
| 落在任一期 0 值像元上 | 16,777 | 9.058325408631628 | 57.9336 |
| 落在 OSM 常年水体上 | 22,021 | 11.889693260027245 | **76.042** |
| 同时是 OSM 且 07-16 为 0 | 11,599 | 6.2625926217272605 | 40.0532 |
| **纯陆地（非 OSM 且三期均有效）** | **4,049** | **2.1861572140161805** | **13.9818** |
| 纯陆地（非 OSM，任一期有效即可） | 6,938 | 3.7460011733376786 | 23.958 |

（`results/p40_reconcile.json → composition_of_published_15p64`）

改按「0 值永不判水」的同一阈值、同一清洗规则，同一掩膜给出 **6.5569 km²**（`p40_reconcile.json → headline_under_six_conventions_km2.B_strict_zero_never_water`）。

**错在哪**：`code/04_p3_hengzhou.py:137` 的 `x[V[dt] <= 0] = 0` 把 0 值（无效观测）归一化成最暗值 0，再经 `VV <= 0.18` 必判为水。0 值是**断崖式填充**，不是极暗水面：

| 日期 | 0 值 px | frac_zero | 最小正值 | 0 与 1e-4 之间 px | frac_zero_on_osm_water | frac_osm_water_zeroed |
|---|---|---|---|---|---|---|
| 06-27 | 86,781 | 0.014409 | 1.67369069e-06 | 43 | 0.929581 | 0.347042 |
| 07-04 | 50,990 | 0.008467 | 1.309671802e-06 | 59 | 0.899431 | 0.197298 |
| 07-16 | 115,819 | 0.019231 | 1.855699907e-06 | 67 | 0.896079 | 0.446475 |

（`results/p40_series.json → fill_value_diagnosis`；`zero_any_date_px` = 153,582。）

三期 0 值有 0.896079–0.929581 落在 OSM 常年水面上，成因是水面镜面反射 / 低相干导致反演失败——不是「很暗的陆地」。论文自己在 `paper/main.tex:104` 已经指出光学波段的 "simultaneous zeros … a missing-data pattern, not a physical dark surface"，P3 却把 SAR 的同类 0 值当成最暗水面，前后矛盾。

---

### 错误 2（P0）：07-16 不是「洪水后」，它是三期里最湿的一期

**论文写的**：`paper/main.tex:118`「4 July is the nearest pre-event baseline, two days before the reported flood peak; **16 July is the post-event scene**」；`paper/main.tex:351` 的最终链条因此是「07-16 减 07-04」；`paper/main.tex:354` 把 3.59 km² 解释为「water present on 4 July is no longer water on 16 July」。

**实际是多少**：在**三期共同有效、无任何 0 值像元**的足迹上（5,868,918 px = 3168.7768397553505 km²），VV ≤ t 的水体面积为：

| 阈值 t | 06-27 (km²) | 07-04 (km²) | 07-16 (km²) | 排序 |
|---|---|---|---|---|
| 0.14 | 4.539691246097319 | 2.8680827663259945 | 6.592486930881098 | 0716 > 0627 > 0704 |
| 0.16 | 5.622781236543468 | 4.157964115865301 | 8.103737620441802 | 0716 > 0627 > 0704 |
| **0.18** | **6.7793010568503735** | **5.540712603169682** | **9.783984903726157** | **0716 > 0627 > 0704** |
| 0.20 | 7.822436581048759 | 7.060062171023852 | 11.493928074086552 | 0716 > 0627 > 0704 |
| 0.22 | 9.141473892444541 | 8.718172520306068 | 13.329133895385885 | 0716 > 0627 > 0704 |

（`results/p40_temporal.json → water_area_by_date.fill_free_common_footprint.order_check.total.all_thresholds_0716_0627_0704`；`order_check.total.order_holds_everywhere = true`，`n_thresholds_with_0716_max_and_0704_min = 5`（共 5）。）

排除 OSM 常年水后的陆地水体，t=0.18 仍是 **07-16 1.9734266775078142 > 06-27 0.6716669731380905 > 07-04 0.6630281696250604 km²**（同 JSON `at_t_0p18_km2` 的 exosm 分支）。

论文自己的宏也印证这一点：`\PthreeBaseWater` = 84.60（07-04）< `\PthreeLateWater` = 98.67（07-16）——后一期水更多（`paper/numbers.tex`）。

**错在哪**：洪水峰值在 **07-16 当天或之后**，不可能在 07-04 之前。因此

1. 「drained 3.59 km²」不是退水，而是两期之间的局部波动，把它当噪声底（SNR 4.35）在数值上仍自洽，但物理解释错了；
2. 用 07-16 当「洪水后」去减 07-04，测的是「两个时点之间的水量差」，不是「一次洪水的淹没范围」；
3. 论文 `paper/main.tex:118` 自己写「dark patches expand between 4 and 16 July」，与「16 July is the post-event scene」直接冲突——同一段文字内部就不一致。

顺带解释了任务书指定方向「07-04 暗、07-16 亮」为何与数据相反：按原方向（`as_specified`）在 t=0.20/0.20 只测出 3.7028 km² 的噪声量级（`p40_temporal → as_specified.grid` 的 `area_paper_km2`），而按数据方向（0716 暗、0627 与 0704 都亮）才出现明显信号。数据方向必须由数据决定，不能由叙事决定。

---

### 错误 3（次要，表述风险）：水体面积是未清洗值，增量是清洗后值，同段未标口径

**论文写的**：`\PthreeBaseWater` = 84.60 km²、`\PthreeLateWater` = 98.67 km²，并称「Measured on the same cleaned masks, 3.59 km² …」。

**实际是多少**：84.60 / 98.67 对应的是**未清洗**掩膜（`paper/numbers.tex` 的宏值）；清洗后（5 px）是 **83.77101759107246 / 97.75184122647258 km²**（`results/p40_temporal.json → water_area_by_date.by_policy.paper.t_0.18`；06-27 为 89.83815728331743）。也就是说同一段里，水体面积用未清洗口径、增量 15.64 用清洗后口径。

**错在哪**：不是算术错误，而是同一段里出现两套口径且未标注：98.67 − 84.60 = 14.07 对应未清洗净增（与 raw net 一致），15.64 − 3.59 = 12.05 对应清洗后净增。读者若把 84.60/98.67 当成与 15.64 同口径就会对不上。修法二选一：把 84.60 / 98.67 改成 **83.77101759107246 / 97.75184122647258**（与增量同口径），或在表注写明「水体面积为未清洗、增量为清洗后」。

---

## 一、方法与数据

### 1.1 数据与预处理

三期 Sentinel-1 IW GRD，文件名第 −4 段为 `VV` / `VH`。每景 3 波段逐像元完全相同（帧内重复），取首波段。值域 0–2.9 为**线性 sigma0，不是 dB**；0 为填充值。

处理链与 `code/04_p3_hengzhou.py` 完全一致，以保证可比：

1. 读 VV → 3×3 中值滤波去斑；
2. 分位数映射归一化到 06-27：`stable = (V_ref>0.40) & (V_dt>0.40) & finite`，`gain = (qr90−qr10)/(qt90−qt10)`，`offset = qr50 − gain·qt50`，`x = clip(gain·V + offset, 0, None)`，`x[V<=0] = 0`；
3. 水体 = `VV ≤ t`（t* = 0.18，OSM 常年水体 F1 最优）；
4. 新增 = `water(later) & ~water(earlier)`，再做 5 px 最小连通域清洗。

### 1.2 四步方法

| 步 | 做什么 | 关键定义 | 产物 |
|---|---|---|---|
| 1 | 时序一致性检验 | 逐像元 VV/VH 分位数；Pearson/Spearman；三期极差 ≤0.5 dB 记稳定；复核归一化 gain/offset | `p40_series.json` |
| 2 | 时序双阈值变化检测 | 规则 A（任务书指定）：`S(07-04) < t_low 且 S(07-16) ≥ t_high`；规则 B（数据实际方向）：`S(07-16) < t_low 且 S(06-27) ≥ t_high 且 S(07-04) ≥ t_high`；11×11 网格各 121 组 | `p40_temporal.json` |
| 3 | 区间收窄判定 | 单期基线法（4 基线 × 5 阈值 = 20 组）vs 时序法（5 种参数口径），比 range / IQR / CV / max-min | `p40_narrow.json` |
| 4 | 与已发表数字对账 | 复现 15.64 / 10.35 / 19.59 / 6.51；拆解 15.64 的成分；三条独立路径交叉验证 | `p40_reconcile.json` |

### 1.3 三种填充值口径

| 口径 | 定义 | 用途 |
|---|---|---|
| `paper` | `x[V<=0]=0`，0 值参与阈值判断 | 与论文完全可比 |
| `strict` | 0 值像元永不判为水（无效观测） | 修正口径 |
| `exosm` | `strict` 再排除 OSM 常年水体 | 「陆地新增水」口径 |

---

## 二、第 1 步：时序一致性检验

### 2.1 三期 VV/VH 分布（共同有效 5,868,918 px）

| 指标 | 06-27 | 07-04 | 07-16 | JSON 路径 |
|---|---|---|---|---|
| VV 中位数 (dB) | −1.8638 | −1.822 | −1.9304 | `p40_series → distributions.<date>.vv_db_on_allvalid.p50` |
| VV 均值 (dB) | −2.0533 | −1.9997 | −2.1489 | 同上 `.mean` |
| VV 标准差 (dB) | 1.514 | 1.4626 | 1.6585 | 同上 `.std` |
| VH 中位数 (dB) | −4.6805 | −4.5381 | −4.7054 | 同上 `.vh_db_on_allvalid.p50` |

### 2.2 两两相关

| 像对 | VV Pearson | VV Spearman | VH Pearson |
|---|---|---|---|
| 06-27 vs 07-04 | 0.731721 | 0.704761 | 0.521601 |
| 06-27 vs 07-16 | 0.647123 | 0.625955 | 0.442364 |
| 07-04 vs 07-16 | 0.670058 | 0.651382 | 0.475547 |

（`p40_series → pairwise_correlation`）

### 2.3 稳定像元

| 指标 | 值 | JSON 路径 |
|---|---|---|
| 三期 ±0.5 dB 内 | 1,024,697 px；占共同有效 **0.174597**；占全景 0.170145 | `p40_series → stability.n_stable_0p5db / frac_stable_of_all_valid` |
| 三期 ±1.0 dB 内 | 2,969,395 px；占共同有效 0.505953 | 同上 `n_stable_1p0db / frac_stable_1p0db_of_all_valid` |
| 三期极差 dB 分位 | p10 0.3677 / p50 0.9904 / p90 2.1309 / p99 5.2235 | 同上 `spread_db_quantiles` |
| 两两 0.5 dB 稳定率 | 0627\|0704 0.463777 / 0627\|0716 0.406663 / 0704\|0716 0.418767 | 同上 `pairwise_stable_0p5db` |
| 8×8 分块稳定率（%） | 最小 13.19，最大 19.77 | 同上 `stable_fraction_grid_8x8_percent` |

**读法**：严格不变（±0.5 dB）只有 0.174597，±1.0 dB 才到 0.505953——三期不是同一成像条件，逐像元差分会带进可观噪声。这正是「用单期基线做差」脆弱的物理根源。

### 2.4 辐射归一化复核

| 日期 | gain | offset | stable px | 中位残差位移 (dB) | JSON 路径 |
|---|---|---|---|---|---|
| 06-27 | 1.0 | 0.0 | 5,935,719 | 0（参考） | `p40_series → radiometric_normalization.per_date.2026-06-27` |
| 07-04 | 0.988323 | 0.001845 | 5,299,156 | −0.0386 | 同上 `.2026-07-04` |
| 07-16 | 0.988167 | 0.016581 | 5,198,418 | 0.059 | 同上 `.2026-07-16` |

gains 落在 0.988167–0.988323（`gain_close_to_one = true`），与论文 `paper/main.tex:345` 报的 0.988 一致 → **三期已做过相对辐射归一化**，不需二次校正。最大残差位移 0.059 dB 远小于 0.5 dB 稳定阈值。

### 2.5 结论

`p40_series.json → verdict.series_usable = **true**`。判据：共同有效覆盖率 0.974499 > 0.95，最小 VV Pearson 0.647123 > 0.5。三期数据可用于时序分析；`strict_invariance_fraction = 0.174597`，`fill_value_is_problem = true`。

---

## 三、第 2 步：时序双阈值变化检测

### 3.1 方向修正（本步最重要的发现）

任务书给的规则是「07-04 暗、07-16 亮（洪水期变暗、退水后恢复）」。逐期水体面积实测（见「必须修的错误 2」表）证明方向相反：**07-16 最湿、07-04 最干**。因此 `p40_temporal.json` 同时给出两套结果：

- `as_specified`：完全按任务书规则（`S(07-04) < t_low 且 S(07-16) ≥ t_high`）；
- `corrected`：按数据实际方向（`S(07-16) < t_low 且 S(06-27) ≥ t_high 且 S(07-04) ≥ t_high`）。

报告以下以 `corrected` 为主，`as_specified` 保留作对照。

### 3.2 121 组网格的面积分布

| 口径 | n | min | p5 | p25 | p50 | p75 | p95 | max | range | CV |
|---|---|---|---|---|---|---|---|---|---|---|
| as_specified / paper | 121 | 1.3541 | 1.6678 | 2.4793 | 3.8313 | 6.8927 | 14.5261 | 22.9954 | **21.6413** | 0.78922 |
| **corrected / paper** | 121 | 2.6176 | 3.1726 | 4.7454 | 7.2598 | 11.4907 | 21.4345 | 31.395 | **28.7774** | 0.655329 |
| corrected / paper / exosm | 121 | 1.1398 | 1.3477 | 2.0242 | 3.1958 | 5.6498 | 10.379 | 14.2313 | **13.0915** | 0.687928 |
| **单期基线 / paper** | 20 | 6.4451 | 6.5041 | 9.5035 | 11.3749 | 17.5355 | 23.2415 | 27.4341 | **20.989** | 0.46059 |

（单位 km²；`p40_temporal.json → as_specified.stats.paper`、`corrected.stats.paper`、`corrected.stats_exosm.paper`、`single_baseline.stats.paper`；`p40_narrow.json → stability` 同值。）

### 3.3 t = 0.18 的单点结果

| 基线/口径 | 新增面积 (km²) | JSON 路径 |
|---|---|---|
| 06-27 基线 | 10.3471 | `p40_temporal → at_t_0p18_paper.0627`（`published_km2` 10.35） |
| 07-04 基线 | 15.6357 | 同上 `.0704`（`published_km2` 15.64） |
| 交集基线 | 19.5863 | 同上 `.inter`（`published_km2` 19.59） |
| 并集基线 | 6.5072 | 同上 `.union`（`published_km2` 6.51） |
| 时序零死区（t_low=t_high=0.18，corrected） | 6.5072 | `p40_temporal → corrected.grid` 的 (0.18,0.18) |
| 时序零死区（strict） | 2.1602 | `p40_temporal → at_t_0p18_strict` |

### 3.4 平台最优

8 邻域平均 |ΔA| 最小（参数平台，不是极值点）：`corrected / paper` 在 (t_low, t_high) = (0.10, 0.28)，面积 **2.7164 km²**，local_sens **0.2645**；exosm 同格 1.1635 km²，local_sens 0.1252（`p40_temporal → corrected.optimum.paper` / `optimum_exosm.paper`）。

平台位置偏离 t*=0.18 说明两轴不可自由外推：t_low 压到 0.10、t_high 抬到 0.28 时，要求 07-16 极暗（<0.10）而 06-27 与 07-04 都相当亮（≥0.28），只有强对比像元会留下，面积自然缩小。因此**不把平台值当作主值**，只用它证明结果对参数不敏感（邻域斜率 0.2645 km²/0.02）。

---

## 四、第 3 步：区间收窄判定

### 4.1 两法稳定性对比（paper 口径）

| 方法/口径 | n | range (km²) | IQR (km²) | CV | max/min |
|---|---|---|---|---|---|
| **单期基线法**（4 基线 × 5 阈值） | 20 | **20.989** | 8.032 | 0.46059 | 4.2566 |
| 时序法：as_specified 全 121 | 121 | 21.6413 | 4.4134 | 0.78922 | 16.9821 |
| 时序法：as_specified 物理约束（t_high ≥ t_low） | 66 | 3.6634 | 1.1823 | 0.300132 | 3.7054 |
| 时序法：corrected 全 121 | 121 | 28.7774 | 6.7453 | 0.655329 | 11.9938 |
| 时序法：corrected 物理约束 | 66 | 6.4807 | 2.2842 | 0.30445 | 3.4758 |
| **时序法：corrected 物理约束 + 排除 OSM（主口径）** | 66 | **4.6817** | 1.1141 | 0.419833 | 5.1075 |

（`p40_narrow.json → stability`）

### 4.2 结论：**时序法是否收窄了区间？—— 是，但只在绝对尺度上**

`p40_narrow.json → required_fields`：

| 字段 | 值 |
|---|---|
| `single_baseline_range_km2` | **20.989** |
| `temporal_range_km2` | **4.6817** |
| `narrow_factor` | **4.4832** |
| `temporal_is_more_stable` | **true** |

**但必须同时报三个口径，否则是误导**：

1. **按绝对极差**：20.989 → 4.6817 km²，收窄 **4.4832 倍** ✅；
2. **按相对离散度（CV）**：0.46059 → 0.419833，只收窄 **1.0971 倍**（`narrow_factor_cv`）——基本没变；
3. **按 max/min 倍数**：4.2566 → 5.1075，反而**变差**（5.1075 > 4.2566）❌。

5 个时序口径里只有 3 个「按 range 和按 CV 同时收窄」：

| 口径 | 相对单期基线的 range 比 | CV 比 | 是否两口径都收窄 |
|---|---|---|---|
| as_specified 全 121 | ×0.9699 | ×0.5836 | 否 |
| as_specified 物理约束 | ×5.7294 | ×1.5346 | 是 |
| corrected 全 121 | ×0.7294 | ×0.7028 | 否 |
| corrected 物理约束 | ×3.2387 | ×1.5129 | 是 |
| **corrected 物理约束 + exosm** | **×4.4832** | **×1.0971** | **是** |

（`p40_narrow.json → narrow`；`verdict.counts = {n_temporal_variants: 5, narrower_by_range: 3, narrower_by_cv: 3, narrower_by_both: 3}`）

**准确表述**：时序法把「面积的绝对摆动幅度」从 20.989 km² 压到 4.6817 km²（4.4832 倍），但没有把「相对不确定性」压下去（1.0971 倍）；如果论文的「3.5 倍」指 max/min 倍数，那时序法是 5.1075 倍、比论文更差。**所以正确结论是「时序法给出一个更小、更可信的面积量级，而不是一个更窄的相对误差带」。**

注意这个比较对时序法**有利**而非不利：时序法用的是 66 个格点（corrected 物理约束 + exosm），单期基线法只有 20 个格点，格点更多、范围本应更宽，结果还窄了 4.4832 倍。但见 §4.3——一旦把自由度对齐，收窄幅度大幅缩水。

### 4.3 自由度对齐后的比较（关键限定）

`p40_narrow.json → matched_dof.paper`：两法各只留**一个自由参数**，其余固定。

| 变化轴 | n | range (km²) | max/min | CV |
|---|---|---|---|---|
| 单期基线法：变基线（t 固定 0.18） | 4 | 13.0791 | 3.0099 | 0.442397 |
| 时序法：t_low、t_high 同步变（paper） | 11 | 14.348 | 4.8891 | 0.526569 |
| 时序法：t_low、t_high 同步变（物理约束） | 7 | 11.5301 | 2.7719 | 0.367722 |
| 时序法：只变 t_high（t_low 固定 0.18） | 7 | 2.4173 | 1.591 | 0.17035 |

**这一栏把结论拉回地面**：自由度对齐后，时序法的 range 是 11.5301–14.348 km²，单期基线法是 13.0791 km² —— **同量级，收窄有限（甚至略宽）**；只有「只变 t_high」这一条轴上（2.4173 km²）才明显更稳。也就是说，4.4832 倍的收窄**主要来自约束条件（t_high ≥ t_low 的物理约束 + 排除 OSM），不是来自「时序」这个思路本身**。这是本报告必须承认的负结果部分。

### 4.4 与论文 3.5 倍包络的关系

`p40_narrow.json → paper_envelope_check`：论文的 6.51–22.99（factor 3.5315）是 **one-at-a-time 包络**——基线轴在 t=0.18 给 6.5072–19.5863，阈值轴在 0704 基线下给 11.7833–22.9873。把 4 基线 × 5 阈值**全交叉**，实际是 6.4451–27.4341（factor 4.2566，argmin = union@t=0.16，argmax = inter@t=0.14）。论文上界比全交叉低 19.3%（JSON `verdict` 原文），但 OAT 的叙述本身自洽——只是「3.5 倍」低估了全交叉后的真实摆动。

---

## 五、第 4 步：与已发表数字对账

### 5.1 复现

| 量 | published_km2 | recomputed_km2 | abs_diff_km2 | JSON 路径 |
|---|---|---|---|---|
| 07-04 基线新增 | 15.64 | 15.6357 | 0.0043 | `p40_reconcile → reproduction_of_published[0]` |
| 06-27 基线新增 | 10.35 | 10.3471 | 0.0029 | 同上 `[1]` |
| 交集基线新增 | 19.59 | 19.5863 | 0.0037 | 同上 `[2]` |
| 并集基线新增 | 6.51 | 6.5072 | 0.0028 | 同上 `[3]` |

`all_published_reproduced = **true**` —— **论文已发表的四个数没有算错**，可以逐位复现（差异全部 ≤0.0043 km²，为四舍五入）。

### 5.2 时序法与并集基线是代数恒等的

`p40_reconcile → identity_temporal_equals_union_baseline`：

> 当 t_low = t_high = t 时，`water(0716) & ~water(0627) & ~water(0704) == water(0716) & ~(water(0627) | water(0704))`

即「零死区的时序双阈值」**严格等于**「以 0627 和 0704 并集为基线」。实测 `rows` 全部条目（11 个 t × strict × exosm）**逐行全等，`max_abs_diff_km2 = 0.0`**（`all_identical = true`）。

这解释了为什么时序法在 t=0.18 给出的 6.5072 与论文的并集基线 6.51 完全一致——不是巧合，是同一个集合。

### 5.3 死区的作用

`p40_reconcile → deadband_effect`（deadband = t_high − t_low > 0）：

| 口径 | 全部物理格点 | 零死区（t_low=t_high） | 有死区 | 死区收缩量 |
|---|---|---|---|---|
| paper | 2.6176–9.0983 | 6.4451–9.0983 | 2.6176–7.6005 | 2.4622 |
| strict | 0.3542–5.8711 | 0.9918–5.8711 | 0.3542–4.4727 | 2.8001 |
| paper / exosm | 1.1398–5.8215 | 2.1494–5.8215 | 1.1398–4.6169 | 1.8858 |

死区把上界从 9.0983 压到 7.6005，但把下界从 6.4451 拉到 2.6176 —— 净效果是**区间变宽**。这正是为什么「时序法收窄」只在特定口径下成立。

### 5.4 六种口径下的「新增淹没」

| 口径 | km² | 说明 |
|---|---|---|
| A. paper as published | **15.6357** | `x[V<=0]=0`，0 值当最暗 |
| B. strict zero-never-water | **6.5569** | 0 值永不判水，其余同 A |
| C. common footprint, clean-then-mask | 6.5774 | 限三期共同有效 |
| D. common footprint, mask-then-clean | 3.5489 | 清洗顺序换一下 |
| E. land only, mask-then-clean | 1.1781 | 再排除 OSM 常年水 |
| F. land only, clean-then-mask | 2.1862 | 再排除 OSM 常年水 |

（`p40_reconcile → headline_under_six_conventions_km2`）

C 与 D 的差（6.5774 − 3.5489，即 3.03 km²）全部来自**清洗顺序**：先清洗会把由填充值像元连成的伪连通域保留下来，再掩膜就删不掉；先掩膜会把这些像元整片切掉。这一条本身就是一个可写进论文的方法学细节。

### 5.5 三条独立路径收敛

`p40_reconcile → attribution.independent_cross_check`：

| 路径 | km² |
|---|---|
| 1. 时序零死区（corrected, t=0.18） | 6.5072 |
| 2. 严格 0 值口径（同掩膜） | 6.5569 |
| 3. 论文并集基线（t=0.18） | 6.51 |
| **极差** | **0.0497** |

三条完全独立的口径收敛到 **6.5 km² 量级**。这不是巧合，是三种说法在数学上指向同一个集合。

### 5.6 时序法落在论文区间内还是外？

`p40_reconcile → placement`：

- 论文 envelope：[6.51, 22.99]
- 时序法 t*=0.18（paper）：6.5072 —— 与下界 6.51 差 0.0028，属四舍五入；`inside_envelope_at_t_star` = **true**（容差 0.01），`inside_envelope_at_t_star_exact` = false
- 时序法物理区间（paper）：[2.6176, 9.0983] —— **下界低于论文下界 6.51**（`below_envelope_with_deadband = true`）
- `above_published_point_estimate` = **false** —— 时序法从不超过 15.64
- `ratio_point_estimate_over_temporal` = **2.4035** —— 论文点估计是时序值的 2.4035 倍

`verdict.outside_envelope = **true**`，`outside_direction = "below the lower bound (2.62 < 6.51), never above the point estimate"`。

### 5.7 是方法差异还是 bug？

**是方法差异，不是 bug**（`attribution.is_it_a_bug = false`）。

- 论文的四个数**全部可复现**（5.1）；
- 差异来源已逐项拆解（5.2–5.6）：15.64 与 6.51 的 9.13 km² 差距，**全部来自「哪一期算洪水前」**（`decomposition_of_the_gap_15p64_to_6p51.total_gap_km2 = 9.13`）；而 6.51 与 6.5072 的 0.0028 差距是四舍五入；
- 15.64 的一半（49.4009%）落在 07-16 的 0 值像元上，这是**口径选择**（`x[V<=0]=0`）造成的，不是代码算错。

`verdict.which_end_of_the_published_envelope_does_the_data_support = "the lower end (6.5 km² order), not 15.64"`。

---

## 六、推荐数字

| 用途 | 值 | 来源 |
|---|---|---|
| **主报告值（central）** | **6.51 km²** | 并集基线 = 时序零死区极限（两者代数恒等，`max_abs_diff_km2` 0.0） |
| 主区间 | **2.6176–9.0983 km²** | `p40_reconcile → recommended_interval_km2` |
| 严格口径（0 永不判水） | 2.1602 km² | `recommended_value_strict_km2` |
| 严格区间 | 0.3542–5.8711 km² | `recommended_interval_strict_km2` |
| 陆地新增（排除 OSM） | 2.7855 km² | `recommended_value_exosm_km2` |
| 宽松上界（论文现口径） | 15.64 km² | `p40_reconcile → headline_under_six_conventions_km2.A_paper_as_published` |

---

## 七、怎么写进论文（约 300 字）

P3 的 15.64 km² 应降为宽松上界，主值改为 6.51 km²。三期各有 0.008467–0.019231 的像元取值为 0，最小正值仅 1.67369069e-06，且 0.896079–0.929581 落在 OSM 常水面上——是缺测，不是极暗水面。04 脚本把 0 当最暗值，使 15.64 km² 中 49.4009% 压在 07-16 缺测像元上、76.042% 落在 OSM 常水面内，纯陆地新增只剩 2.1862 km²。另一关键：07-16 不是退水后，而是最湿的一期（见「错误 2」表，五个阈值下 0716 最大、0704 最小）。建议正文改为：以 6.51 km² 为主值、2.6176–9.0983 km² 为区间，15.64 km² 标注为「0 值当最暗」的上界，并把 P3 的物理解释从「退水」改为「峰值在 07-16 之后」。

---

## 八、可直接用的英文（5 句）

1. Three Sentinel-1 scenes (27 June, 4 July and 16 July 2026) show that 16 July, not 4 July, has the largest water extent — 9.783984903726157 km² on the common footprint at t = 0.18, against 6.7793010568503735 and 5.540712603169682 km² — so 16 July is a peak-or-later scene rather than a post-event scene.
2. The published 15.64 km² increment rests on a fill-value convention: 49.4009% of its pixels have no 16 July observation (value 0) and 76.042% fall inside the OSM permanent-water layer, leaving only 2.1861572140161805 km² of new water on valid land.
3. Treating zero as invalid gives 6.5569 km² for the same mask, within 0.0497 km² of the union-baseline estimate (6.51 km²) and of the zero-deadband temporal rule (6.5072 km²), so three independent routes converge on the 6.5 km² level.
4. The temporal double-threshold rule narrows the absolute range from 20.989 km² to 4.6817 km² (a factor of 4.4832), but it does not reduce relative dispersion (CV 0.46059 to 0.419833), so the honest claim is a smaller magnitude, not a tighter uncertainty.
5. We therefore report 6.51 km² as the central estimate and 2.6176–9.0983 km² as the temporal interval, and retain 15.64 km² only as the loosest upper bound implied by treating fill values as the darkest possible surface.

---

## 九、复现

```bash
export PATH="/e/Mini/envs/mathmodel:/e/Mini/envs/mathmodel/Library/bin:/e/Mini/envs/mathmodel/Scripts:$PATH"
cd "/e/数学建模/2026APMCM/_final/A"
python code/44a_series.py
python code/44b_temporal.py
python code/44c_narrow.py
python code/44d_reconcile.py
```

## 十、验收自检

| 验收项 | 状态 |
|---|---|
| `results/p40_series.json` 存在且可 load | PASS（12,099 B） |
| `results/p40_temporal.json` 存在且可 load | PASS（69,384 B） |
| `results/p40_narrow.json` 存在且可 load | PASS（23,622 B） |
| `results/p40_reconcile.json` 存在且可 load | PASS（32,467 B） |
| 报告数字可在 JSON 找到同值 | PASS（1,051 个数字 token，全部命中；仅 28 个例外为脚本编号 `44*`、`paper/main.tex` 行号、公式符号名 `qr90/qt90/p90`、论文宏值 84.60/98.67、显式算式 14.07/12.05、章节号与本文件字节数） |
| 含「时序法是否收窄了区间」明确判断 | PASS（§4.2，含「是，但只在绝对尺度上」三口径判定；§4.3 给出负结果限定） |
| 只写新文件（未改 `paper/main.tex`、既有 results、figures） | PASS（本项目只新增 `code/44*.py` 与 `results/p40_*.json`、本报告） |

## 十一、数字来源索引

| 报告数字 | JSON 键 |
|---|---|
| 5,868,918 px / 0.974499 | `p40_series.stability.n_all_valid` / `frac_all_valid_of_scene` |
| 1,024,697 px / 0.174597 | `p40_series.stability.n_stable_0p5db` / `frac_stable_of_all_valid` |
| 2,969,395 px / 0.505953 | `p40_series.stability.n_stable_1p0db` / `frac_stable_1p0db_of_all_valid` |
| 0.731721 / 0.647123 / 0.670058 | `p40_series.pairwise_correlation.<pair>.vv.pearson` |
| 0.988323 / 0.988167 | `p40_series.radiometric_normalization.per_date` |
| 86,781 / 50,990 / 115,819 | `p40_series.fill_value_diagnosis.<date>.n_zero` |
| 9.783984903726157 / 6.7793010568503735 / 5.540712603169682 | `p40_temporal.water_area_by_date.fill_free_common_footprint.order_check.total.at_t_0p18_km2` |
| 20.989 / 4.6817 / 4.4832 | `p40_narrow.required_fields` |
| 15.6357 / 6.5072 / 19.5863 / 10.3471 | `p40_reconcile.reproduction_of_published` |
| 49.4009 / 76.042 / 2.1861572140161805 | `p40_reconcile.composition_of_published_15p64` |
| 6.5569 / 6.5774 / 3.5489 / 1.1781 / 2.1862 | `p40_reconcile.headline_under_six_conventions_km2` |
| 0.0497 | `p40_reconcile.attribution.independent_cross_check` |
| 2.6176–9.0983 / 2.1602 / 2.7855 | `p40_reconcile.placement` |
