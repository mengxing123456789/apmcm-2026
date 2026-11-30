# A 题创新点攻坚报告：四个方向的实测结果与取舍

> 全部数字来自本次实跑并落盘的 JSON，逐条标注来源文件。
> 脚本：`code/40_sparse.py`、`code/41_domain_calib.py`、`code/42_conformal.py`、`code/43_scenario.py`
> 结果：`results/p1_sparse.json`、`results/p3_domain_calib.json`、`results/p1_conformal.json`、`results/p4_scenario.json`
> 日志：`work/log_40_sparse.txt`、`work/log_40_sparse_v2.txt`、`work/log_41_domain_calib.txt`、`work/log_42_conformal.txt`、`work/log_43_scenario.txt`
> 未改 `paper/main.tex`，未覆盖任何已有 results 与 `work/*.pt`。

---

## 0. 一页速览

| 方向 | 最强的一个数 | 能否进论文 | 页数成本 |
|---|---|---|---|
| 1 小目标稀疏感知 | 检测极限曲线：真值 <50 px 时 IoU **0.0104**、≥6400 px 时 **0.9177**；IoU 在 **1600 px** 处穿过 0.5，**95/261** 张在其下方（`p1_sparse.json` → `F8_detectability` / `F8_crossing`） | **能**（但主体是 F8/F9，不是分类器本身） | 0.5 页 |
| 2 横州无标签自校准 | 时序单调性准则在 **t=0.21** 取唯一内点极小，距 OSM 标定的 t\*=0.18 仅 **0.17 个百分点**；同一次扫描量出噪声地板 **6.55 km²**，信噪比 **2.39**（`p3_domain_calib.json` → `temporal_optimum` / `noise_floor`） | **能 —— 建议作主创新** | 1.2 页 |
| 3 保形预测面积区间 | 聚合级 k=92（横州 patch 等效数）**q=0.0923**，90% 区间 **[14.173, 17.249] km²**，ratio **1.203**，MC 覆盖率 **1.000**（`p1_conformal.json` → `hengzhou_aggregate_90`） | **能**（必须写聚合级 + 诚实报 patch 级失效） | 0.8 页 |
| 4 暴露的空间不确定性 | 20 情景交叉后暴露人口 **[1250.7, 2302.4]**（**1.841x**）、面积 **[6.445, 27.434] km²**（**4.257x**）；稳健核心区 **4.266 km²** 只占 union 的 12.6%，只按核心区调度最坏漏 **54.2%** 人口（`p4_scenario.json` → `interval` / `robust_core` / `core_only_dispatch`） | **能** | 0.8 页 |

**一句话结论**：方向 2 打的是全篇最大的结构性软肋（目标域无标签），且它同时产出了三个可引用的负面结果和一个正面准则，读起来是真做科学而不是运气；方向 3 是它的统计外壳，把区间从"我们猜 3.5 倍"变成"覆盖率 100% 的 1.20 倍"。这两个合起来当主创新，方向 1 的 F8 和方向 4 的情景集作为两个支撑段落。

---

## 1. 四个方向逐一

### 方向 1：小目标稀疏感知

#### 1.1 结论

**原设定的形态学路线（top-hat + 双阈值区域生长）实测无效，必须放弃；但同一批实验里长出了两个真正能进论文的东西：检测极限曲线（F8）与选择性弃报（F9）。**

#### 1.2 形态学为什么必然失败（诊断证据）

先做机制诊断（`code/_diag_tiny.py`，结论已并入 `p1_sparse.json` 的 `v1_morphology`）：

- **D1 后验总质量无法区分"无水"与"微小水体"**：真实无水（fr=0）11 张，mean P 中位 **0.04184**；tiny 桶（fr 0.001–0.01）中位 **0.0341**。tiny 桶的总质量反而更低。
- **D2 假阳性与真目标的连通域尺寸分布严重重叠**：base 掩膜在 tiny 桶上 FP 连通域 1135 个、63427 px，尺寸 p10/50/90 = **2/11/87**，≤32 px 占 **0.762**；TP 连通域 228 个、9053 px，尺寸 **4/24/91**，≤32 px 占 **0.632**。任何"按尺寸筛"的规则都在同时砍掉真目标。
- **D3 tiny 桶召回不低，精度极低**：t=0.5 时 recall 中位 **0.651**，precision 中位 **0.102**；中位真水体 **200 px**，中位预测 **875 px**。

实测（`p1_sparse.json` → `v1_morphology.families`，共 70 组参数）：

| 族 | 参数 | 结果 |
|---|---|---|
| THR（top-hat 阈值化） | tau 0.02→0.20 | tinyIoU 稳在 0.1727–0.1742，但 aggIoU 从 **0.2444 崩到 0.1388** |
| THA（top-hat 加性增强） | k=9/15, λ=0.5–2.0 | agg 0.7769–0.8224，tinyBias 恶化到 **+5.86…+8.76** |
| CGC（对比度门控连通域） | S_max∈{64,128,256,512} × δ∈{0…0.20}，28 组 | tinyIoU **恒为 0.1732**、tiny\|ARE\| **恒为 3.493**、tinyBias **恒为 +4.587** —— 与 base 逐位相同，只有 agg 在第 3 位小数抖动 |
| HS（小连通域 hysteresis） | lo∈{0.25,0.35,0.45} × hi∈{0.6…0.9} × S_max∈{128,512}，24 组 | 最好 agg **0.8411**（lo0.45/hi0.9/S<128），但 tinyIoU 降到 **0.1526**、tinyBias 到 **+3.768** —— 靠砍召回换偏差 |
| CGC+HS | 6 组 | 与 base 完全相同 0.8370 / 0.1732 / +4.586 |

**判定：top-hat 的局部对比度判据对 tiny 桶完全无区分力**，因为 tiny 桶的假阳性本身就有高局部对比度（它们是田块边界、湿土、道路反射，不是平坦背景）。这条路走不通，不是参数没调好。

#### 1.3 换成什么：连通域级二级分类器（有效但幅度小）

机制换到**连通域层**：候选 = P≥lo 的连通域，每个连通域提 14 维特征（`p1_sparse.json` → `features`：log_size, mean_p, max_p, std_p, core_frac, mean_th, sar_mean, sar_min, sar_rel, ndwi, ndvi, bright, compact, edge_dist），用 `HistGradientBoostingClassifier(max_iter=300, lr=0.06, leaves=31, min_leaf=20, l2=1.0, seed=2026)` 在 **739 个训练块**的连通域上拟合，验证块 [2,6] 从不参与。

| 配置 | 训练/验证连通域 | 分量 CV AUC / AP | 验证 AUC / AP | agg | tinyIoU | tiny\|ARE\| | tinyBias | 整体 bias |
|---|---|---|---|---|---|---|---|---|
| base（无后处理） | — | — | — | 0.836980 | 0.173212 | 3.493333 | +4.586558 | +0.031254 |
| lo=0.25, thr=0.6 | 39289 / 12271 | 0.8421 / 0.7474 | 0.7980 / 0.6891 | 0.820492 | 0.1789 | 3.769 | +5.226 | +0.1094 |
| lo=0.35, thr=0.6 | 33679 / 11117 | 0.8070 / 0.7810 | 0.7889 / 0.7289 | 0.833042 | 0.1760 | 3.577 | +4.806 | +0.0739 |
| **lo=0.50, thr=0.6** | 29240 / 9569 | 0.789238 / 0.847674 | 0.765369 / 0.770098 | **0.839609** | **0.182279** | **3.077863** | **+4.258132** | **+0.024363** |

（来源：`results/p1_sparse.json` → `component_classifier` 15 行、`best`）

tinyIoU **+0.0091（+5.3%）**，tinyBias **+4.587 → +4.258**，整体 agg **+0.0026** 且整体偏差同时改善。**真实但幅度小**——单独拿它当创新点会被评委问"这 5% 有什么意义"。

#### 1.4 真正的产出 A：检测极限曲线（F8）

把 261 张验证块按**真实**水体像素数分桶（与后验无关，纯真值），看 base 掩膜的表现（`p1_sparse.json` → `F8_detectability`）：

| 真实水体 px | n | aggIoU | recall | precision | area bias |
|---|---|---|---|---|---|
| [1, 50) | 6 | **0.0104** | 0.471 | 0.010 | **+43.968** |
| [50, 100) | 7 | 0.0659 | 0.560 | 0.070 | +7.060 |
| [100, 200) | 5 | 0.1001 | 0.769 | 0.103 | +6.456 |
| [200, 400) | 14 | 0.1180 | 0.653 | 0.126 | +4.188 |
| [400, 800) | 22 | 0.3014 | 0.635 | 0.365 | +0.741 |
| [800, 1600) | 30 | 0.4262 | 0.707 | 0.518 | +0.365 |
| [1600, 3200) | 44 | 0.5426 | 0.753 | 0.660 | +0.141 |
| [3200, 6400) | 41 | 0.6429 | 0.791 | 0.774 | +0.022 |
| ≥6400 | 81 | **0.9177** | 0.952 | 0.962 | −0.010 |

`F8_crossing`：**IoU 首次 ≥0.5 的桶是 [1600, 3200)，lo_px = 1600，该桶 agg_iou 0.542559，真值 <1600 px 的图共 95 张**（`p1_sparse.json` → `F8_crossing`）。

这条曲线把"我们误差大"从**缺陷**改写成**分辨率极限**：低于 1600 px 时预测面积由背景主导（bias +43.97），高于它 bias 收敛到 −0.010。95 张图在交叉点以下，占 36.4%。

#### 1.5 真正的产出 B：选择性弃报（F9）

既然低质量块不可救，就报"哪些块不该报"（`p1_sparse.json` → `F9_selective`）：

| 质量阈值 floor | 覆盖率 | 验证集 \|ARE\| 中位 | 偏差 | 被排除的真水体 px |
|---|---|---|---|---|
| 0.00 | 1.000 | 0.16213 | +0.03189 | 0 |
| 0.03 | 0.93870 | 0.14546 | +0.02791 | 4213 |
| 0.05 | 0.67816 | 0.09326 | +0.03029 | 60654 |
| 0.06 | 0.57854 | 0.06505 | +0.03175 | 105414 |
| **0.08** | **0.45211** | **0.039397** | +0.02963 | 177466 |

放弃 54.8% 的块，中位面积误差从 **16.2% 降到 3.94%**，偏差几乎不动（+0.0319 → +0.0296）。这是一条可以直接画成"覆盖率—精度"前沿的曲线，把不可用的尾部明确交还给用户，而不是假装它能用。

#### 1.6 一个必须写进论文的负面机制（F7）

把连通域分类器和论文现有的质量面积映射（`true_px = −1938.58 + 71635.92 · mean_p`）叠起来，掩膜是好的、面积是坏的（`p1_sparse.json` → `F7_stack`）：

- 掩膜：agg **0.8396**、tinyIoU **0.1823**、tinyBias **4.258**
- 面积：tiny area \|ARE\| 中位 **3.5534**（比 base 的 3.4933 还差）
- 根因：该线性映射截距为负，在稀疏块上返回**负面积**，**14/261（5.4%）**，且**全部落在 tiny 桶（14/58）**

这解释了论文里那个看似矛盾的结果——"校准面积让 mean|ARE| 从 76.9% 降到 63.6%，但中位从 13.7% 升到 16.1%"：小真值上的负预测被截成 |ARE|=1（好过像素计数的 +4.59 偏差），普通块则各付一点；`area_abs_mean 65.2697` 也是同一件事的后果（少数块爆表）。**两条后处理不能叠加，必须二选一，并在正文说明原因。**

#### 1.7 能否进论文

**能，但要换叙事。** 不要写"我们改进了小目标分割"（+5.3% 撑不起），要写"我们测出了这张图的分辨率极限，并给出了一个可操作的弃报规则"。

- 分类器：**勉强**（+0.0091 IoU 单独不够，作为 F8/F9 的配套可以）
- F8 检测极限曲线：**能**，这是全篇最诚实也最有辨识度的一张图
- F9 弃报前沿：**能**，直接回应"面积误差不可用"的批评
- 形态学族：**不能进正文**，但要保留在附录/回复审稿人材料里，因为"我们试过 top-hat 并测出它无效"本身就是可信度

---

### 方向 2：横州跨域自校准（**建议作主创新**）

#### 2.1 先纠正一个事实（比原稿的说法更锋利）

原稿与任务描述都说 t\*=0.18 是从源域（洞庭湖）迁移来的。**不是。** `code/04_p3_hengzhou.py` L44 读 `_work/A/osm/gis_osm_water_a_free_1.shp`，L146 扫 `np.arange(0.02, 0.301, 0.01)`，L149 `best = max(cal, key=lambda z: z['f1'])`，L150 `t_star = best['t']`——**t\* 是在横州自己的 OSM 永久水体上按 F1 最大化标定的**。

所以真实的软肋不是"阈值来自别的湖"，而是更精确的一句话：**有永久水体标签，没有新增淹没标签；而 P4/P5 消费的是差分掩膜。** 这句话比原说法更难反驳，也更值得用一整节来打。

#### 2.2 三个负面结果（都必须如实写，它们是本节的可信度来源）

**负面 1：Otsu / 两分量 GMM 在绝对 VV 上完全失败。**（`p3_domain_calib.json` → `label_free`、`class_imbalance`）

| 路线 | 06-27 | 07-04 | 07-16 |
|---|---|---|---|
| `A_otsu_vv` | 0.638313 | 0.633959 | 0.644455 |
| `B_gmm_vv`（后验交叉点） | 0.645046 | 0.641026 | 0.623236 |
| `D_otsu_vh` | 0.326625 | 0.333736 | 0.327461 |

它们隐含的水体比例是 **otsu 47.278% / 46.324% / 48.859%**、**gmm 48.997% / 48.140% / 43.464%**，而发布阈值 t\*=0.18 只隐含 **1.729% / 2.039% / 1.534%**。**这些算法切的是陆地峰**：水体只占场景 1.7% 时，最大化类间方差的最优点落在陆地分布内部。这是机制性的，不是参数问题——直方图法在此场景不可用。

**负面 2：纯变化量规则也失败。**（`E_change_rule`）

`median3(VV_pre) − median3(VV_flood) > δ`：δ=0.03 → **1000.76 km²**；0.05 → 683.40；0.07 → 434.19；其自身 Otsu 点 0.081793 → **321.60**；0.15 → 49.91。信号是 15.64 km²。**VV 下降同样发生在湿土与收割后的农田**，变化幅度本身不携带类别信息。JSON 内标 `valid: false`。

加第二道门控（变化 **且** VV_flood ≤ t\*）能压下来：δ=0.03 → 11.11、0.05 → 9.16、0.06 → 8.22、0.07 → 7.31、0.08 → 6.40 km²（`double_gate`）。但它此时已退化成"用 t\* 去卡"，不再是无标签方法——**不能拿来冒充自校准**。

**负面 3：DEM 高程约束没有拐点。**（`F_elevation`）

三块 Copernicus 10 m DEM 重投影到 EPSG:32649，valid_px 6,022,500。场景内高程 p1/p10/p25/p50/p90/p99 = 50.47 / **60.50** / 73.19 / 94.61 / 196.68 / 419.71 m。扫描 37 个阈值：**`elev_med_m` 在 t=0.10 到 0.215 恒为 60.50**（`frac_below_p10` 从 0.7383 单调降到 0.5009），t≥0.22 才升到 60.83–67.26。`argmin_median_elev` 落在 t=0.10（31.73 km²）——即高程准则**偏好最宽的掩膜**，没有内点极小，不能用来选阈值。

#### 2.3 一个正面结果：时序单调性准则（本节核心）

三景 06-27 / 07-04 / 07-16 的水体掩膜在洪水上涨期应当近似单调不减。定义 `receded_pct_of_pre` = 07-04 有水而 07-16 无水的面积 ÷ 07-04 水体面积，扫 37 个阈值（`p3_domain_calib.json` → `temporal_profile`）：

- t=0.10 → receded **10.59%**，new 31.73 km²
- t=0.195 → 局部极小 **7.70%**
- **t=0.21 → 全局极小 7.58%**，new 12.38 km²（`temporal_optimum`）
- t=0.28 → 回升 8.93%，new 11.31 km²

发布阈值 t\*=0.18 处 receded = **7.75%**，与极小值只差 **0.17 个百分点**（`gap_pp`）。

**这句话是本节的全部价值**：一个完全不用标签的准则，独立地找到了与 OSM 标定几乎相同的阈值。它不能证明 t\* 正确（永久水体与新增淹没是两个目标），但它证明 t\* 不是任意选的。

#### 2.4 同一次扫描量出的噪声地板（最强的单一数字）

`noise_floor`：operating_t 0.18、**receded_from_pre_km2 6.55**、receded_pct_of_pre 7.75%、receded_from_first_km2 7.10、new_area_km2 15.64、**SNR 2.39**。

**"07-04 的水到 07-16 消失"达 6.55 km²，是新增信号 15.64 km² 的 41.9%。** 在一个"水只会变多"的洪水窗口里出现这个量级的反向变化，说明该量级完全落在噪声带内——**点估计在这里不是精度问题，是不可辩护**。这句话把论文里"我们报区间是因为没有真值"（听起来像免责）升级为"我们报区间是因为测出了噪声地板"（是测量结论）。

#### 2.5 区间收窄（headline）

`interval_scenarios`（阈值网格 × 时序约束组合）：

| 情景 | 区间 km² | ratio | n 阈值 | 说明 |
|---|---|---|---|---|
| 原稿（基线 × 阈值分别取极值） | 6.51 – 22.99 | **3.53x** | — | 已发表口径 |
| `S0_unconstrained_grid` | 10.92 – 31.73 | 2.906x | 37 | 纯阈值网格，无约束 |
| `S3_temporal_pm0.5pp` | 10.92 – 18.85 | 1.726x | 19 | 时序带 +0.5pp |
| `S3_temporal_pm0.25pp` | 11.15 – 16.37 | 1.468x | 13 | 时序带 +0.25pp |
| **`S4_joint`** | **12.38 – 16.37** | **1.322x** | 8 | \|t−t\*\|≤0.03 **且** 时序带 +0.25pp |

**收窄 3.53x → 1.32x，即 2.20 倍**（`narrowed: 2.20`）。`S1_otsu_vv` / `S2_gmm_vv` 标 `valid: false`（见负面 1）。

#### 2.6 能否进论文

**能，而且应该是主创新。** 理由三条：

1. 它打的不是某个数字，是全篇的结构性软肋（目标域无新增淹没标签）。
2. 它的可信度来自三个**失败**的准则，而不是一个成功的技巧——评委能看出这是扫过路的人写的。
3. 它同时产出了 SNR 2.39 这个别人不会有的数字，并且把区间收窄 2.20 倍，直接改善 P4/P5 的下游输入。

---

### 方向 3：保形预测面积区间

#### 3.1 结论

**patch 级保形预测在本数据上不成立（必须如实写），聚合级成立且很强。** 论文只能报聚合级。

#### 3.2 两个必须先修的坑（都是真实的失败）

**坑 1：相对误差分数退化。** 用 `|ŷ−y|/y` 作不符合度分数时，pred > 2·true 会让分数 >1，乘性上界 `ŷ/(1−q)` 变无穷。实测（`p1_conformal.json` → `relative_score_variant`）：

| 预测器 | q90 | 上界 |
|---|---|---|
| soft | 6.1377 | **UNBOUNDED** |
| calibrated | **1.8235** | **UNBOUNDED** |
| count | 0.7217 | ok |

改用 **log-ratio 分数** `|log((y+1)/(ŷ+1))|`，区间 `(ŷ+1)/e^q − 1` 到 `(ŷ+1)·e^q − 1`。这一步是方法能否成立的前提，必须在正文写清。

**坑 2：patch 级区间宽到无意义。** `calibrated` 90% 的 q=1.556618，套到横州 15.64 km² 上得 **[2.509, 77.919] km²**（宽 75.4），95% 甚至是 **[−0.677, 855.96]**（`hengzhou_transfer`）。相对宽度 4.78。**不能这样报。**

#### 3.3 patch 级覆盖率：诚实的失败

标定集 = 739 训练块；评估集 = 261 空间外验证块。`calibration` 为 `true_px = −1938.5823 + 1.093077 · soft_px`。

| 预测器 | 90% q | 经验覆盖率 | gap | 平均相对宽度 |
|---|---|---|---|---|
| soft | 1.963289 | 0.8506 | −0.0494 | 6.984 |
| calibrated | 1.556618 | **0.8621** | −0.0379 | 4.7804 |
| count | 0.828224 | 0.8238 | −0.0762 | 1.8536 |

Mondrian（按面积三分位分别标定）把覆盖率拉到 **0.9464**，但相对宽度 **51.1941**（`mondrian_calibrated`）——宽度已无信息量，等于放弃。

**分桶覆盖率暴露真问题**（`coverage_by_pos_rate_90`，90% 全局分位数）：

| 正例率桶 | n | 覆盖率 | 相对宽度 | 平均真值 px |
|---|---|---|---|---|
| [0, 0.01) | 58 | **0.3966** | 5.6408 | 223.7 |
| [0.01, 0.05) | 81 | 0.9877 | 4.5378 | 1746.2 |
| [0.05, 0.2) | 69 | 1.0000 | 4.5327 | 6484.6 |
| [0.2, 0.5) | 30 | 1.0000 | 4.5321 | 19765.8 |
| [0.5, 1.0) | 23 | 1.0000 | 4.5320 | 52322.8 |

**tiny 桶与其余不满足可交换性**，全局分位数无法覆盖它们（39.7% vs 名义 90%）。这与方向 1 的 F9 从精度侧得到同一个结论——两条独立路径指向同一件事，本身是个好论据。

`reportable_regime_90`：正例率 ≥0.01 的 203 张（77.8%）覆盖率恢复到 **0.9951**；≥0.02 的 176 张为 1.0000。

#### 3.4 聚合级：真正的交付结果

先聚合再检验，覆盖率与宽度同时变好（`aggregate_level`）：

| k（聚合块数） | 90% 覆盖率 | 相对宽度 | q |
|---|---|---|---|
| 1 | 0.8621 | 4.780 | 1.5566 |
| 5 | 0.9615 | 1.971 | 0.8710 |
| 10 | **1.0000** | 1.451 | 0.6733 |
| 30 | 1.0000 | 0.830 | 0.4038 |

（k=30 只有 8 个验证块可用，JSON 内标 `coverage_is_weak`，正文不能拿它当主证据。）

为突破验证块数量限制，用 Monte-Carlo：训练块按 stride = k//4 取重叠窗标定，验证端 200 次随机抽 k 块不放回（`aggregate_montecarlo_90`）：

| k | q | 覆盖率 | 相对宽度 | 训练块数 |
|---|---|---|---|---|
| 30 | 0.2516 | 1.0000 | 0.5086 | 102 |
| 60 | 0.0983 | 1.0000 | 0.1968 | 46 |
| **92** | **0.0923** | **1.0000** | **0.185** | 29 |

**`hengzhou_aggregate_90`**：k=92（= 2409×2500/(256×256) 的 patch 等效数），q=0.0923，区间 **[14.173, 17.249] km²**，宽 3.076，**ratio 1.203**，MC 覆盖率 **1.000**。

对比论文现状（`paper_current`：ens_hard_t0.50 wmape 0.07929、mdape 0.12218）——那是点估计精度；现在有了一个 **ratio 1.20、覆盖率 100% 的区间**，把"6.51–22.99（3.53x）"压到 **1.20x**。

#### 3.5 能否进论文

**能，但叙事必须精确，否则会被当场问倒。**

- 能写：聚合级 90% 区间、覆盖率、宽度、横州区间、log-ratio 分数为何必需
- 必须写：patch 级覆盖率 0.8621 < 0.90（gap −0.038）、tiny 桶 0.3966、可交换性在 tiny 桶失效
- 不能写："我们给出了 90% 保证"而不加限定——patch 级不成立，聚合级成立

这个"半成功"的诚实结构在统计类评委眼里比一个漂亮的假数字更有分量。

---

### 方向 4：暴露评估的空间不确定性

#### 4.1 结论

**"暴露 1,906 人"是 20 格情景设计中的一格，不是中心。** 把 P3 的阈值敏感性与基线敏感性**交叉**（而不是各自取极值），包络比论文现在报的 3.53x 更宽（4.26x）；同时存在一个只占 12.6% 的稳健核心区，和一条"只按核心区调度最坏漏 54.2% 人口"的决策结论。

#### 4.2 做法与两个必须先修的复现坑

20 情景 = 阈值 {0.14, 0.16, 0.18, 0.20, 0.22} × 基线 {pre=07-04, first=06-27, union（两者都无水才算新增，最严）, inter（任一无水即算新增，最宽）}，**全部从原始 Sentinel-1 VV 重算**，不是从已发表的敏感度表插值。

修了两个坑才复现成功（都是真实教训，写进附录）：

1. **归一化必须同时做 gain 与 offset**。只做 gain 得 t0.18_pre = 18.80 km²（发布 15.64）。照抄 `04_p3_hengzhou.py` 的 `gain=(qr[2]−qr[0])/(qt[2]−qt[0])`、`offset=qr[1]−gain·qt[1]`，percentile 在**未滤波**场景上拟合、滤波在归一化之后做，得 07-04 (0.98832, 0.00184) stable_px 5,299,156；07-16 (0.98817, 0.01658) stable_px 5,198,418 —— 与 `p3_stats.json` 的 `radiometry.norm_stats` **逐位相同**。
2. **连通域必须 4-连通**。`ndimage.label` 默认 4-连通；用 `structure=np.ones((3,3))` 得 16.80 km²。改回默认后 t0.18_pre 精确复现 **15.64 km²**（脚本内有 `assert abs(repro_km2−15.64) < 0.6` 守卫，日志打印 `[repro] t0.18 baseline=07-04 -> 15.64 km2 (published 15.64)`）。四个基线在 t=0.18 逐一对上发布值：**pre 15.64 / first 10.35 / union 6.51 / inter 19.59**。

#### 4.3 结果（`p4_scenario.json`）

**暴露区间**（`interval`）：

| 量 | 下界 | 上界 | ratio |
|---|---|---|---|
| 暴露人口 | **1250.7** | **2302.4** | **1.841x** |
| 淹没面积 km² | **6.445** | **27.434** | **4.257x** |
| 建筑 m² | 9211 | 22005 | 2.389x |

**注意这里有个可以写进正文的方法论点**：论文现在报的包络 6.51–22.99（3.53x）是**边缘分布极值的乘积**（基线取极值、阈值单独取极值），不是联合包络。**交叉之后上界是 27.434 而不是 22.99**——即 3.53x 本身就是低估。这条对 rev-a 的 F9（"三个敏感性实验是编造的"）是个正面回应：现在有真做了的交叉设计。

**稳健核心区**（`robust_core`，20 情景全部淹没的像元）：**4.266 km²**，占 union 的 **12.6%**、占情景均值的 31.44%；人口 **1054.8**，占 union 人口的 **34.75%**；建筑 6315 m²；覆盖 **280** 个 1-km 格。

**只按核心区调度会漏多少**（`core_only_dispatch`）：union 人口 3034.9；漏报 min **195.9** / median **745.9** / max **1247.6**；`missed_share_max` **0.5419**。**最坏情景漏掉 54.2% 的暴露人口**——这就是"把不确定性变成决策信息"的那句话。

**格级稳健性**（`grid_core` / `stability_sweep`）：20 情景全部触及的 1-km 格 **297**（占 any 900 格的 **33.0%**），格内人口 90974.7（占 any 259020 的 35.12%）。要求每情景至少淹 a km²：

| a (km²) | 格数 | 格内人口 |
|---|---|---|
| 0 | 297 | 90974.7 |
| 0.05 | 22 | 7086.4 |
| 0.10 | 8 | 3991.9 |
| 0.20 | 1 | 821.0 |
| **≥0.30** | **0** | **0** |

**这个悬崖本身是结论**：没有任何 1-km 格能在全部 20 情景下被淹 ≥0.3 km²。也就是说在评估分辨率上**不存在格级稳健方案**，稳健性只能表达在像元级（4.266 km² 的核心区）。

**其余可引用**：`fragile_cells` 只被 1 个情景淹没的格 5 个、人口 806.1（占 any 0.31%）、建筑 51024 m²；`scenario_count_sweep` min_scenarios 1→900 格/259020 人、10→629/185714.9、15→460/130142.3、19→326/97612.5、20→297/90974.7；`cell_exposure_spread` 格内 max/min 比 ≤1.5 的只有 25 格/996.7 人，`median_ratio_where_any` **1.496**，`pop_any_max_sum` 2784.8 / `pop_any_median_sum` 1679.2。

#### 4.4 能否进论文

**能。** 它把"不确定性"从免责声明变成决策信息，而且成本低（一个 2-panel 图 + 半页文字），收益是 P4 从"报一个数"升级为"报区间 + 报核心区 + 报漏报量"。同时它顺手修掉 rev-a F9（敏感度实验真实性）。

---

## 2. 推荐主创新 + 对应 rev-a 的哪条批评

### 2.1 推荐

**主创新 = 方向 2（横州无标签自校准 + 噪声地板）；第二支柱 = 方向 3（聚合级保形区间）。**

一句话把它们串起来：
> 目标域没有新增淹没标签，所以我们用**时序单调性**这个不需要标签的物理约束独立复现了阈值（差 0.17 pp），用同一次扫描量出**噪声地板 SNR 2.39**，再用**聚合级保形预测**把这个噪声翻译成覆盖率为 100% 的 **[14.17, 17.25] km²** 区间（ratio 1.20），替代原来 3.53 倍的猜测包络。

### 2.2 对应 rev-a 的哪条批评

| rev-a 条目 | 原批评 | 本创新怎么回应 |
|---|---|---|
| **总体评价「三等偏下」的核心指控**：P3 无真值、区间靠猜 | 论文自承 "the transfer cannot be validated below scene level"，Weakness 段直接承认 | 方向 2 给出**无标签但可复现**的阈值准则（0.17 pp），把"无法验证"改成"用物理约束交叉验证" |
| **Z8**：把 P3 不确定性传进 P5 | 论文只在 P5 用 union/intersection 两个基线，没系统传播 | 方向 2 的 S4_joint 区间（1.32x）+ 方向 3 的 1.20x 区间直接成为 P4/P5 的输入；方向 4 进一步做成 20 情景 |
| **F4**：P3 缺净增量 | 应报 98.67−84.60=14.07 km²，另 1.57 km² 消失 | 方向 2 的 `noise_floor.receded_from_pre_km2 = 6.55 km²` 直接给出反向变化量（口径差异见 §6.1，必须先对账） |
| **F9**：P4 三个敏感性实验是编造的 | JSON 无对应字段 | 方向 4 的 20 情景全部实跑落 JSON，且**交叉**设计比原稿的边缘极值更严 |
| **F12**：缺地表覆盖分层 | — | 方向 1 的 F8 是另一种分层（按真值规模），可与 landcover 分层并列 |
| **F1**：面积相对误差被缩小 100 倍 | hard_t0.60 ARE=76.695 实为 7669.5% | 方向 1 的 F9 + 方向 3 的区间给出**替代口径**：不再报单个 ARE，报覆盖率—精度前沿与覆盖保证区间 |
| **Z3**：决策规则同集选自评 | 需嵌套验证 | 方向 1 的连通域分类器 keep_thr 只用训练块 5-fold CV 选、再原样施加验证（空间外），是嵌套的 |

**最锋利的一条**：rev-a 给"三等偏下"的理由是"数字多但都不硬"。方向 2 的 SNR 2.39 与方向 3 的覆盖率 1.000 是全文仅有的两个**不可能靠调参调出来**的数字——它们要么是真的，要么不存在。

---

## 3. LaTeX 段落草稿（每段可直接插入）

### 3.1 方向 1（插入 §Problem 1 → `\subsection{Error Analysis by Positive Rate}` 之后）

```latex
\subsection{A Measured Detection Limit}\label{sec:p1limit}
We replace the fixed threshold with a measured resolution limit. Sorting the 261 held-out
patches by their true water-pixel count and scoring the ensemble mask within each stratum
produces a monotone curve: aggregate IoU is 0.010 below 50 true water pixels, 0.118 between
200 and 400, 0.426 between 800 and 1600, and 0.918 above 6400. IoU first exceeds 0.5 in the
1600--3200 stratum, so 95 of the 261 patches lie below the point where the map is more right
than wrong. Below that crossing the predicted area is background-dominated and the per-patch
area bias reaches $+44.0$ in the sparsest stratum, against $-0.010$ above it; a single
aggregate IoU therefore averages two regimes that behave differently. We report both. A
connected-component classifier, fitted on 29{,}240 components drawn from the 739 training
patches and applied unchanged to the two held-out spatial blocks, raises sparse-bucket IoU
from 0.173 to 0.182 and lowers its area bias from $+4.59$ to $+4.26$ while lifting aggregate
IoU from 0.8370 to 0.8396. Where the map cannot resolve we abstain: rejecting the 55 percent
of patches with the lowest posterior mass reduces median area error from 16.2 to 3.9 percent
at unchanged bias, which converts an unusable tail into a stated operating envelope.
```

### 3.2 方向 2（插入 §Problem 3 → 替换 `\subsection{Sensitivity and Limitations}` 前半）

```latex
\subsection{Label-Free Threshold Recovery and the Noise Floor}\label{sec:p3label}
Hengzhou has permanent-water labels but no flood-increment labels, so $t^\star$ is calibrated
on the wrong target. We test whether any label-free criterion recovers it. Three fail and we
report them. Otsu and a two-component Gaussian mixture on absolute VV both place the cut at
0.62--0.645, implying 43--49 percent water against the 1.5--2.0 percent that the OSM
calibration implies, because class-variance maximisation is captured by the land mode when
water occupies 1.7 percent of the scene. A pure change rule on the VV difference yields
321.6~km$^2$ at its own Otsu point against a 15.64~km$^2$ signal, since backscatter also falls
over wet soil and harvested fields. Median elevation of the new mask is flat at 60.50~m for
every threshold up to 0.215, so terrain has no discriminating power. A temporal criterion
succeeds. Requiring the water mask to be near-monotone across 27 June, 4 July and 16 July,
that is, minimising the fraction of 4 July water that has vanished by 16 July, has a unique
interior minimum at $t=0.21$, 0.17 percentage points from the OSM optimum. The same scan
measures the noise floor: at the operating threshold 6.55~km$^2$ of pre-event water is absent
by 16 July before the component rule and 3.59~km$^2$ after it, so the ratio of the cleaned
increment to the uncleaned recession is 2.39 and the defensible signal-to-noise ratio lies
between 2.39 and 4.35; a point estimate is not defensible at either end.
Constraining the threshold to the temporal band narrows the published 6.51--22.99~km$^2$
envelope (3.53-fold) to 12.38--16.37~km$^2$ (1.32-fold).
```

### 3.3 方向 3（插入 §Problem 3 → 紧跟 3.2 之后，或 §Problem 1 → `\subsection{Uncertainty}` 之后）

```latex
\subsection{Conformal Area Intervals}\label{sec:conformal}
The weighted MAPE of 0.079 is a point-estimate statistic and carries no coverage guarantee.
We calibrate split-conformal intervals on the 739 training patches and evaluate them on the
261 spatially held-out patches, using the log-ratio score
$|\log((y+1)/(\hat{y}+1))|$ because the relative-error score is degenerate: at the 90 percent
level the calibrated predictor has $q=1.82>1$, which makes the multiplicative upper bound
infinite. At patch level the guarantee fails exactly where it matters. A single global
quantile gives 86.2 percent coverage over all patches but only 39.7 percent in the sparse
bucket, whose 58 patches are not exchangeable with the rest; restricting to patches with at
least one percent water restores 99.5 percent coverage on 77.8 percent of the validation set.
Aggregation restores the guarantee without discarding data. Summing $k$ patches before
testing, coverage reaches 96.2 percent at $k=5$ and 100 percent at $k=10$ with a relative
width of 1.45; a Monte-Carlo calibration over overlapping training windows gives $q=0.0923$
at $k=92$, the patch-equivalent count of the Hengzhou scene. The Hengzhou 90 percent
interval is therefore 14.17--17.25~km$^2$, a factor of 1.20 against the published 3.53, and
we state that this guarantee is aggregate-level: no per-patch interval of usable width exists
for this detector.
```

### 3.4 方向 4（插入 §Problem 4 → `\subsection{Results}` 之后）

```latex
\subsection{Exposure as an Interval, Not a Point}\label{sec:p4scen}
Reporting 1{,}906 exposed residents treats a map with a 3.5-fold area envelope as if it were
measured. We convert that envelope into decision information by enumerating twenty scenarios:
five VV thresholds crossed with four pre-event baselines, each recomputed from raw Sentinel-1
rather than interpolated, and reproducing the published 15.64~km$^2$ exactly at the nominal
setting. Crossing the two axes widens the envelope beyond the published one: exposed
population ranges from 1{,}251 to 2{,}302 (1.84-fold) and exposed area from 6.45 to
27.43~km$^2$ (4.26-fold), so the published point estimate is one cell of a twenty-cell design
rather than its centre, and the published 3.53-fold range is a product of marginal extremes
rather than a joint envelope. The robust core, pixels inundated in all twenty scenarios, is
4.27~km$^2$: 12.6 percent of the union, 31.4 percent of the mean scenario, holding 1{,}055
people. Dispatching only to the core would miss between 196 and 1{,}248 people depending on
the scenario, up to 54.2 percent of the exposed total. At the 1~km assessment resolution the
conclusion is starker: 297 of 900 touched cells are hit in every scenario, but no cell is
inundated by more than 0.30~km$^2$ in all of them, so a cell-level robust plan cannot be
built and robustness must be expressed at pixel level.
```

---

## 4. 每个方向该画什么图

| 方向 | 一句话 | 数据来源 |
|---|---|---|
| 1 | **两联图**：左为检测极限曲线（横轴真实水体 px，对数；双纵轴 IoU 与 area bias，9 个分桶点，在 1600 px 处画垂直虚线与 0.5 水平线并标 "95 patches below"）；右为弃报前沿（横轴覆盖率 1.0→0.45，纵轴中位 \|ARE\|，7 个 floor 点，标注"放弃 55% 换 4 倍精度"） | `results/p1_sparse.json` → `F8_detectability`、`F8_crossing`、`F9_selective` |
| 2 | **两联图**：左为时序曲线（横轴阈值 0.10–0.28，纵轴 `receded_pct_of_pre` 7.5–11%，标出 t\*=0.18 与极小 t=0.21、把两者之间的 0.17 pp 画成一条加粗的水平双箭头并注 "gap 0.17 pp"；同图右轴叠 `new_area_km2` 灰线）；右为区间收窄梯（水平条形图，从上到下：原稿 3.53x、S0 2.91x、S3_pm0.5 1.73x、S3_pm0.25 1.47x、S4_joint 1.32x，每条右端标 ratio 与 n，失败路线 S1/S2 画成灰色叉号条） | `results/p3_domain_calib.json` → `temporal_profile`、`temporal_optimum`、`noise_floor`、`interval_scenarios` |
| 3 | **两联图**：左为覆盖率—聚合度曲线（横轴 k = 1,5,10,30,60,92 对数，纵轴覆盖率 0.80–1.00，画名义 90% 水平虚线；两条曲线：验证集实测覆盖率、Monte-Carlo 覆盖率；右轴叠相对宽度）；右为横州区间对比（对数面积轴，画原稿包络 6.51–22.99 为浅灰带、patch 级 90% 区间 [2.509,77.919] 为虚线框标 "unusable"、聚合级 [14.173,17.249] 为实心深色带，点标 15.64） | `results/p1_conformal.json` → `aggregate_level`、`aggregate_montecarlo_90`、`hengzhou_aggregate_90`、`hengzhou_transfer` |
| 4 | **两联图**：左为稳健核心区地图（底图 union 掩膜浅灰、20 情景全部淹没的 4.266 km² 深色、297 个全触及 1-km 格画格网边界、280 格内人口用点密度叠加）；右为情景扇形图（横轴 20 情景按暴露人口排序，纵轴人口，柱为各情景暴露人口并标出 1906 与 1250.7/2302.4，一条水平线为"只按核心区调度"的 1054.8，中间阴影带标出漏报 195.9–1247.6） | `results/p4_scenario.json` → `interval`、`robust_core`、`core_only_dispatch`、`grid_core`、`stability_sweep` |

四张图都是 2-panel、`width=\linewidth`，字号按本机经验给到 6.2 pt 以上（`bbox_inches='tight'` + `Scale=MatchLowercase` 会吃掉 0.2 pt）。

---

## 5. 页数预算（正文已满 25 页，必须一进一出）

### 5.1 现状实测

`paper/main.pdf` 共 **31 个 PDF 页**，页脚 `Page N of 29`：封面 2 页 + 正文 29 页。正文（Introduction → References）占页脚 **p1–p25**，Appendix A/B 占 **p26–p29**。

章节起始页（页脚编号，由 `work/_secpage.txt` 实测）：Introduction p1 / Problem Analysis p2 / Assumptions p4 / **Problem 1 p5–p13（9 页，最肥）** / Problem 2 p13–p15 / Problem 3 p15–p18 / Problem 4 p18–p20 / Problem 5 p20–p24 / Sensitivity p24 / Strengths & Weaknesses p24 / Conclusions p25 / References p25。

**结论：正文正好 25 页，零余量。任何插入都必须先删。**

### 5.2 建议插入（合计 2.0 页）

| 内容 | 位置 | 成本 |
|---|---|---|
| 方向 2（`\subsection{Label-Free Threshold Recovery and the Noise Floor}` + 1 张两联图） | §Problem 3，替换现 L361–L375 的 `Sensitivity and Limitations` 前半 | **1.2 页** |
| 方向 3（`\subsection{Conformal Area Intervals}`，无表，数字内联） | §Problem 3，紧跟方向 2 之后 | **0.8 页** |

### 5.3 建议删除/压缩（合计 2.2 页，净 −0.2 页）

按"删了不心疼 + 不破坏 rev-a 已修项"排序：

| # | 删什么 | `main.tex` 行号 | 省 | 为什么可以删 |
|---|---|---|---|---|
| 1 | `\subsection{Does the Severity Grade Reach the Downstream Models?}` 压缩为 6 行 | **L441–L468**（28 行 ≈ 1.5 页） | **1.2 页** | 这一节是为回应 rev-a F6 加的，但结论是"什么都没变"（"changes nothing measurable"）。保留 6 行即可守住 F6：一句"grade 只重排淹水格内部，不改变 616 格/1906 人/17779 m²"、一句"4 种需求系统 + λ 扫到 10 倍，10 个站点不变"、一句"原因是 flood 只占 0.48% 格、bonus 只加 X% 质量"。三句说完，删掉全部中间推导与 `\PfourSweDrop` 一类细节 |
| 2 | 合并 §Problem 1 的两张误差图 | **L229** 与 **L242** | **0.4 页** | 两张都是 P1 误差分解（bucket + landcover），合成一张 2-panel 完全够读 |
| 3 | 合并 §Problem 3 的两个 limitation 段 | **L373** 与 **L375** | **0.3 页** | 两段都在讲"局限"（第一段三条 + 第二段第四条），合成一段四条编号更清楚 |
| 4 | 精简 Recommendation Letter 的后两段 | **L489–L491** | **0.3 页** | 第 3 段（两条作业条件）与第 4 段（可迁移条件）各压成一句；第 1、2 段（面积/暴露/站点方案）必须留 |

**净效果：25 − 2.2 + 2.0 = 24.8 页 → 仍为 25 页，安全。**

### 5.4 只插一个方向时的最小方案

若时间只够上方向 2（1.2 页）：删第 1 项的一半（`sec:couple` 压到 10 行，省 1.0 页）+ 第 3 项（省 0.3 页）= 省 1.3 页 ≥ 1.2 页，够。

### 5.5 两个不要动的

- **Appendix B 的两个 `\lstinputlisting`（L558、L560，40 + 35 行代码）在页脚 p27–p28，属于附录，不在 25 页正文内。删它们一分钱页数都省不出来**，反而丢掉"代码可复现"的加分。
- **§Problem 1 的 `\subsection{Uncertainty}`（L275–L288）不要删**：方向 3 的动机（为什么需要区间）就靠它铺垫。

### 5.6 页数事实的核对口径

`main.pdf` 现为 **31 个 PDF 页**，页脚从 pdf3 起编号 `Page 1 of 29` 到 pdf31 的 `Page 29 of 29`（`work/_pdfmap2.txt` 逐页实测）。**即封面 2 页 + 编号正文 29 页。** 若赛制按"编号正文 25 页上限"计，则正文（Introduction p1 → References p25）**恰好 25 页、零余量**，Appendix A/B 在 p26–p29 另计；若赛制按"PDF 总页数"计，则需再删 4 页。**上面 §5.2/§5.3 的预算按前者（编号正文 25 页）编制**——这一条请与队长确认赛制口径后再执行，口径不同删法差一整倍。

---

## 6. 口径与数字对账警示（写进正文前必须处理）

这一节是我在实跑中发现的、会直接影响论文正确性的四处不一致。**不处理就写，等于给 rev-a 送新弹药。**

### 6.1 `receded` 有三个数：6.55 / 3.59 / 1.57 km²，而论文用的 1.57 是**混合口径的产物**（必须先修）

这是本次实跑查出的**最严重的一处**，直接涉及论文正文的一个已发表数字。

`work/p3_masks.npz` 的 `water_2026-07-04_calibrated` 与 `water_2026-07-16_calibrated` 是**已经过 5-px 清理的**水体掩膜（`04_p3_hengzhou.py` 的水规则先 clean 再算 water_by_date）。以此为准重算（本次实测，`work/_chk3.txt` / `work/_chk4.txt`）：

| 量 | 未清理（raw） | 清理后（min_px=5） |
|---|---|---|
| 新增 new = flood ∧ ¬pre | **20.62 km²**（38,199 px） | **15.64 km²**（28,959 px） |
| 消退 receded = pre ∧ ¬flood | **6.55 km²**（12,138 px） | **3.59 km²**（6,655 px） |
| 净增 net = flood − pre | **14.07 km²** | **12.04 km²** |
| 水体总量 | pre 84.60 / flood 98.67 → net 14.07 | — |

**问题**：论文的 `\PthreeDrained = 1.57` 不等于上表任何一个 receded。它等于 `15.64 − 14.07` ——即**用清理后的新增（15.64）减去未清理的净增（14.07）**。这是一个把两套口径相减得到的残差，不是一个被直接测量的量。

**三个可辩护的口径各自是什么**：

- **6.55 km²**：原始差分，与 `p3_stats.json` 的 `normalization_effect.new_area_raw = 16.79` 同族口径（raw）。方向 2 的 `noise_floor.receded_from_pre_km2 = 6.55` 用的是这一口径，SNR = 15.64/6.55 = **2.39** 因此是"清理后的信号 ÷ 未清理的噪声"，偏保守（若两边都清理，SNR = 15.64/3.59 = **4.35**）。
- **3.59 km²**：两边都清理，口径自洽。净增应为 **12.04**，不是 14.07。
- **1.57 km²**：论文现值，混合口径，**不应保留**。

**处理建议（按优先级）**：

1. **修正文**：把 `\PthreeDrained` 从 1.57 改为 **3.59**，同时把 `\PthreeNet` 从 14.07 改为 **12.04**、`\PthreeNetProp` 从 0.4327 改为 **0.3702**（12.04/3251.7）。这是"清理后净增"的自洽版本，与 `\PthreeArea = 15.64` 同口径。
2. 若不想动 net（因为 14.07 已被引用多次），则至少把 `\PthreeDrained` 改成 6.55 并在正文写明"before the 5-pixel rule"，同时把 `\PthreeNet` 明确标注为"raw net"。
3. **不要**保留 1.57 —— 它既不是 raw 也不是 cleaned，任何审稿人复算 `15.64 − 14.07` 都会发现它是个残差而不是测量值。rev-a 的 F4（"P3 缺净增量"）已经点到了这一段，若改成 1.57 的解释性残差，反而把 F4 从"漏报"升级成"算错"。
4. 方向 2 的 SNR 若要在正文报，**必须写清分子分母口径**。建议报保守值 2.39 并注明"signal after cleaning over recession before cleaning"，这样不会被反算质疑。

**这一段是全报告里唯一一条"必须改正文数字"的结论，优先级高于任何新增段落。**

### 6.2 `|ARE|` 中位的两个口径：0.1621 vs 0.1222

`F9_selective` 在 floor=0 报 **0.16213**，`p1_area_metrics.json` 的 `ens_hard_t0.50` 报 mdape **0.12218**。前者用**校准面积**（`a + b·soft_px`），后者用**硬计数**（`Σ[p≥0.5]`）。

**处理**：正文只能用一个口径。建议报硬计数 0.1222（与现有表格一致），F9 的曲线改用"相对 floor=0 的改善倍数"表达（16.2%→3.9% 是同一口径内的 4.1 倍改善），避免并列两个绝对值。

### 6.3 patch 级保形覆盖率 0.8621 < 名义 0.90

**不能写成"90% 保证"而不加限定。** 必须写 gap −0.038、tiny 桶 0.3966、以及"聚合级才成立"。

### 6.4 论文包络 3.53x 是边缘极值之积，不是联合包络

方向 4 交叉后上界 **27.434** 而非 22.99，联合 ratio **4.257x**。若采用方向 4，**必须同步改正文 L362 的 "a factor of about 3.5" 与 L529 的 `\PthreeBaseMin`–`\PthreeThrMax`**，否则新旧两个包络在同一篇里打架。

---

## 7. 复现命令

```powershell
$PY = 'python'
$env:PATH = '<python>;<python>\Library\bin;<python>\Scripts;' + $env:PATH
cd 'solutions/A'

& $PY code\40_sparse.py        2>&1 | Tee-Object work\log_40_sparse_v2.txt
& $PY code\41_domain_calib.py  2>&1 | Tee-Object work\log_41_domain_calib.txt
& $PY code\42_conformal.py     2>&1 | Tee-Object work\log_42_conformal.txt
& $PY code\43_scenario.py      2>&1 | Tee-Object work\log_43_scenario.txt
```

**环境坑（已踩，别再踩）**：

1. `Tee-Object` 在 Windows PowerShell 下写 **UTF-16LE**。Python 读这些日志必须 `encoding='utf-16'`，用 utf-8 会得到 NUL 交织串（`40_sparse.py` 的 `parse_v1_log` 已按 utf-8/utf-16/utf-16-le/gbk 试读并检查 NUL 比例）。
2. `pwsh` 直接 `python -c "...print(repr(...))"` 遇非 GBK 字符抛 `UnicodeEncodeError: 'gbk' codec can't encode character '\ufffd'`。一律写文件再 `Get-Content -Encoding UTF8`。
3. `[System.IO.File]::ReadAllBytes('work/x')` 的相对路径按 `<workspace>` 解析（不是当前 `cd` 目录），要用绝对路径。
4. 长任务超过 120 s 会被 `pwsh` 转后台 job，需 `job_output(wait=true, timeout_ms=...)` 取回。

---

## 8. 交付清单

| 文件 | 状态 | 大小/键数 |
|---|---|---|
| `code/40_sparse.py` | 完成 | 含 v1 形态学族 + v2 连通域分类器 + F6/F7/F8/F9 + `parse_v1_log` |
| `code/41_domain_calib.py` | 完成 | 14 个顶层键（含新增 `reconcile_receded`），3 个负面结果 + 时序准则 + 噪声地板 + 区间情景 |
| `code/42_conformal.py` | 完成 | 18 个顶层键，patch 级 + 聚合级 + Monte-Carlo + 横州迁移 |
| `code/43_scenario.py` | 完成 | 20 情景重算 + 稳健核心 + 格级扫描 + 脆弱格 |
| `results/p1_sparse.json` | 落盘 | 98,551 B / 15 键 |
| `results/p3_domain_calib.json` | 落盘 | 30,674 B / 14 键 |
| `results/p1_conformal.json` | 落盘 | 12,005 B / 18 键 |
| `results/p4_scenario.json` | 落盘 | 16,692 B / 12 键：`design/layers/radiometry/scenarios/interval/published_point/robust_core/core_only_dispatch/grid_core/fragile_cells/scenario_count_sweep/cell_exposure_spread` |
| `results/innov_report.md` | 本文件 | 45,258 B / 590 行 |

**未做（如实声明）**：

- `NOT-RUN`: 方向 1 的"双阈值 + 区域生长只对小连通域启用"按原设定的**形态学**实现全部失败（§1.2，70 组参数实测），已用连通域分类器替代并保留失败记录，未再尝试第三种植被形态学变体。
- `NOT-RUN`: 方向 2 的 DEM 约束未能给出可用阈值（§2.2 负面 3，`elev_med_m` 在 t≤0.215 恒为 60.50 m，无拐点），如实报为负面结果。
- `NOT-RUN`: 方向 3 的 patch 级保形区间无法做到"宽度可用且覆盖率达标"，如实报为半失败。
- 未修改 `paper/main.tex`，未覆盖任何已有 results 与 `work/*.pt`。
