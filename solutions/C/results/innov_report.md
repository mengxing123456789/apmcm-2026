# 创新点攻坚报告：四个方向的实测结论与取舍

> 生成脚本：`code/20_detectability.py`、`code/21_sdt_threshold.py`、`code/22_weights.py`、`code/23_behav_combo.py`
> 全部数字来自实跑，落盘于 `results/p20_*.json|csv`、`p21_*.json|csv`、`p22_*.json|csv`、`p23_*.json|csv`。
> 未改动 `paper/main.tex`，未覆盖任何既有 results。
> 环境：`python`（numpy 2.4.6 / scipy 1.17.1 / pandas 3.1.1 / statsmodels 0.15.0 / sklearn 1.9.1），seed 20261126。

---

## 0. 一句话结论

**四个方向全部跑通，没有一个是"做不成"。** 但四个的**性质完全不同**：

| 方向 | 性质 | 能不能写进论文 | 解决的评审问题 |
|---|---|---|---|
| 1 缺失当测量对象 | 原假设（SNR 驱动）**被数据否证**，但换来了更强的物理解释 | 能（需改写叙事） | F2 |
| 2 SDT 阈值锚 | 原假设（可识别性随距离下降）**被数据否证**，但产出三条可发表的定量结论 | 勉强 | J4 |
| 3 客观赋权 | 完全成功，且**机器精度级复现**了论文既有半径 | 能 | F6、F7 |
| 4 响应组合概率模型 | 完全成功，产出干净的"只在回放条件下耦合"结论 | 能 | J9、J10 |

**推荐方向 4 作为主创新，方向 3 作为必带的配套修复。** 理由见 §6。

---

## 1. 方向 1：把"缺失"当测量对象

### 1.1 结论

**部分成功，且成功的方式与预期不同。** 预期是"缺失由 SNR 决定"，实测是**缺失由叫声的频谱结构决定，与 SNR 代理变量无关**。这比原假设更强：它把数据缺陷变成了一个有物理机制的测量学结论。

### 1.2 关键数字

**(a) 缺失是确定性的，不是随机的**（`results/p20_detectability.json` → `assoc_F02` / `assoc_PulseRate` / `deterministic_rule`）

- `F02` 观测率：flat 0/44、mod 0/40、tv 24/24。χ²=108.00，df=2，p=3.53e-24，Cramér's V=**1.000**，最小期望频数 5.33。
- `PulseRate` 观测率：flat 0/44、mod 34/40 = 0.850 [0.709, 0.929]、tv 20/24 = 0.833 [0.641, 0.933]。χ²=74.27，df=2，p=7.47e-17，V=0.829，最小期望 12.00。
- 确定性规则 `F02_observed == (type=='tv')` 的准确率 **1.000（108/108）**；`PulseRate_observed == (type in {mod,tv})` 的准确率 **0.907（98/108）**，10 个例外全是 mod/tv 中 PulseRate 缺失的行。
- **后果**：对 `F02` 而言，检测概率模型是**完全分离的（separation）**，任何 logistic 系数不可识别。所以"用 logistic 回归估每类可测性"这个做法对 F02 在数学上不成立——这是必须在论文里写明的，而不是回避。

**(b) 检测概率只由叫声类型决定，SNR 代理变量全部不显著**（`p20_detectability.json` → `detection_model`，Firth 惩罚 logistic，n=108，观测 54）

| 项 | β | SE | z | p | OR |
|---|---|---|---|---|---|
| Intercept | −4.3175 | 1.3906 | −3.105 | 0.00190 | 0.0133 |
| type_mod | 5.8793 | 1.4565 | 4.037 | **5.42e-05** | 357.57 |
| type_tv | 5.6975 | 1.4905 | 3.823 | **1.32e-04** | 298.12 |
| z_Duration | 0.0672 | 0.3168 | 0.212 | 0.832 | 1.069 |
| z_Fpeak | −0.2497 | 0.3160 | −0.790 | 0.429 | 0.779 |

**Duration 与 Fpeak 都不预测可测性（p 均 > 0.42）。** 这直接否证了"SNR 越低越测不到"的机制假设。

**(c) 物理解释：用题目给的三个 WAV 实测**（`p20_detectability.json` → `wav_physics`，12 kHz 单声道）

| 叫声 | 时长 s | AM 速率 Hz | AM 深度 | AM 峰显著度 | 声带峰 Hz | 声带数 |
|---|---|---|---|---|---|---|
| flat | 1.211 | **6.60** | 0.915 | 52.01 | 213.87 / 325.20 | 2 |
| mod | 1.000 | **12.00** | 0.903 | 38.24 | 257.81 | 1 |
| tv | 1.000 | **112.00** | 0.920 | 24.08 | 249.02 / **281.25** / **319.34** | 3 |

- `F02` 需要一个**第二声带**：只有 tv 有两个基频（281.25 与 319.34 Hz，Δ=38.09 Hz），flat 与 mod 都只有一个。这就是 F02 只在 tv 出现的机械原因。
- `PulseRate` 需要一个落在 **5–150 Hz** 检测带内的干净 AM 峰：flat 在 6.6 Hz 但峰显著度被低频噪声淹没，mod 在 12 Hz，tv 在 **112 Hz 已贴到带边**——这解释了为什么 mod 的 PulseRate 观测率（0.850）略高于 tv（0.833）。
- **这是本方向最值钱的部分**：它不是统计论证，是把题目自带的音频当作测量对象，直接测出了检测器失效的物理条件。

**(d) 双声拍频假说：秩相关支持、线性不支持**（`p20_detectability.json` → `two_voice_beat`，n=20 同时有 F02 与 PulseRate 的 tv 行）

- dF = F02 − F01：均值 31.85 Hz，SD 9.73，范围 17–60。
- Pearson r(dF, PulseRate) = 0.2697，p=0.250（不显著）；**Spearman ρ = 0.4720，p=0.0356（显著）**。
- OLS 斜率 0.2599（SE 0.2188），R²=0.0727，p=0.250；mean|PulseRate − dF| = 7.66 Hz。
- 判读：只能说"秩上一致"，不能说"线性等于拍频"。n=20，必须标为 suggestive。

**(e) 可测性距离**（`p20_detectability.json` → `detectability`、`channel_contrast`）

判据：Fisher z 的跨重复 SD 池化为 σ_z，d'=k 对应 r_thr = tanh(k·σ_z)。各通道 σ_z（`p20_channel_sigma.csv`）：

| 叫声 | envelope | spectrogram | spectrum |
|---|---|---|---|
| flat | 0.2401 | 0.2356 | 0.3142 |
| mod | 0.1606 | 0.1966 | 0.2329 |
| tv | 0.1375 | 0.1563 | 0.1721 |

**通道可靠性排序在三个指标上一致：flat（最噪）> mod > tv（最稳）。** 双声叫是最可重复测量的。

反演结果（m，`p20_detectability.json` → `detectability`）：

| 叫声 | 通道 | d'=1 | d'=2 | 状态 |
|---|---|---|---|---|
| flat | spectrogram | **197.51** | **121.14** | ok |
| flat | envelope | **100.84** | **45.71** | ok |
| flat | spectrum | — | — | inversion_out_of_domain |
| mod | spectrogram | — | **100.43** | d'=1 threshold_below_asymptote |
| mod | spectrum | — | **121.78** | d'=1 threshold_below_asymptote |
| mod | envelope | — | — | 不可估 |
| tv | envelope | **108.67** | **168.99** | ok |
| tv | spectrogram / spectrum | — | — | threshold_below_asymptote |

**关键判读**：mod 与 tv 的拟合渐近线（base 0.146–0.371）**高于** d'=1 的判据（r_thr 0.137–0.228），意味着这两类叫声在 4–256 m 内**从未跌破 d'=1 的可测性门槛**——"可测性距离"对它们不存在（不是估不出，是物理上不跨越）。只有 flat 在 ~100–200 m 失去可测性。

**(f) 与 P2 保真度距离的一致性**

flat 的 d'=1 可测性距离（spectrogram 197.51 m / envelope 100.84 m）对比 P2 的 F=0.5 保真距离 **85.35 m [83.63, 87.40]**（`results/p2_threshold_ci_main.csv`）。envelope 通道的 100.84 m 与 85.35 m **同量级、偏长 18%**——即"还能被统计测量"的距离略远于"还能保持一半保真"的距离，方向合理（可测性是比保真更弱的门槛）。spectrogram 通道的 197.51 m 则远长，说明**频谱包络比时间包络更耐距离**，这是新信息。

### 1.3 能不能写进论文：**能，但必须改写叙事**

- **不能**按原计划写"我们建了 P(observed|type,SNR) 的检测概率模型"。这个模型对 F02 不可识别（108/108 确定性规则），对 PulseRate 的 SNR 项全部不显著。
- **能**写成：*缺失不是噪声，是检测器与叫声频谱结构不匹配的确定性签名；用题目自带音频实测出失效的物理条件（第二声带 / AM 落在 5–150 Hz 带内）；由此给出 flat 的可测性距离，并证明 mod 与 tv 在 4–256 m 内不跨越该门槛。*
- 直接回应 **F2**（"F02 与 PulseRate 没有描述统计、没有图、没有解释，而题目明确要求"）。这一条是本方向最硬的收益。

---

## 2. 方向 2：给 P2 阈值做 SDT 锚

### 2.1 结论

**原假设被数据否证，但否证本身产出了三条可发表的定量结论。** 预期"可识别性随距离下降，故 d'=1/d'=2 定义两个距离"——实测可识别性**随距离上升**，且复合 F **根本不是有效的识别统计量**。

### 2.2 关键数字

**(a) 可识别性 d' 随距离上升，不下降**（`results/p21_sdt.json` → `A_ident`、`I_calibration_and_monotonicity`；LDA 理想观察者，5 折分层 CV，每距离 n=650–900）

| 距离 m | flat | mod | tv |
|---|---|---|---|
| 4 | 1.717 | 0.039 | 1.449 |
| 8 | 0.353 | 1.052 | 0.734 |
| 16 | 1.578 | 0.863 | 1.282 |
| 32 | 1.673 | 0.485 | 0.987 |
| 64 | 3.247 | 1.122 | 0.750 |
| 128 | 2.832 | 0.964 | 2.252 |
| 256 | 1.680 | 1.429 | 2.252 |

- Spearman ρ(d', distance)：flat **+0.429**（p=0.337）、mod **+0.679**（p=0.094）、tv **+0.500**（p=0.253）。n=7 个距离，无一显著，但**三个符号全为正**。
- 近场（≤32 m）vs 远场（≥64 m）中位数：flat 1.625 vs 2.832（MWU p=0.114）、mod 0.674 vs 1.122（p=0.114）、tv 1.135 vs 2.252（p=0.400）。
- 机制：近场三类叫声都高度相关（天花板效应），相关向量几乎不含类型信息；远场三类**衰减速率不同**，这个差异本身就是判别信号。
- **后果**：d'=1 与 d'=2 在保真度轴上**没有任何下穿点**（`crossings_d_prime_1` = `[]`、`crossings_d_prime_2` = `[]`，三类全空）。"取 d'=1 对应的相关值作为阈值距离"这个操作在本数据上**无解**。

**(b) 固定 F=0.5 不是等证据判据——这是 J4 的定量证明**（`p21_sdt.json` → `D_anchors`，d'_fid = atanh(F)/σ_z(d)）

| 距离 m | flat | mod | tv |
|---|---|---|---|
| 4 | 1.631 | 3.281 | 2.976 |
| 8 | 1.924 | 2.727 | 3.221 |
| 16 | 2.957 | 2.102 | 3.375 |
| 32 | 1.952 | 4.321 | 4.310 |
| 64 | 5.016 | 3.886 | 5.324 |
| 128 | 7.317 | 3.471 | 9.036 |
| 256 | **10.094** | **11.363** | **12.320** |

**同一个 F=0.5，在 4 m 只承载 1.6σ 的证据，在 256 m 承载 10–12σ。** 这就是"阈值是拍的"的定量证据：它不是等证据线。评审 J4 的批评在数值上成立。

**(c) 机会水平判据 F\*(d)：数据驱动、非人为**（`p21_sdt.json` → `C_fcrit`、`G_chance_anchored`）

等错误率点（信号=真实类型，噪声=另两类）：

| 距离 m | flat | mod | tv |
|---|---|---|---|
| 4 | 0.8060 | 0.8040 | 0.7910 |
| 8 | 0.8333 | 0.8487 | 0.8277 |
| 16 | 0.7943 | 0.7760 | 0.7627 |
| 32 | 0.7367 | 0.7383 | 0.7290 |
| 64 | 0.6893 | 0.7373 | 0.7360 |
| 128 | 0.4567 | 0.5157 | 0.6227 |
| 256 | 0.2273 | 0.2403 | 0.2507 |

**(d) P2 的衰减曲线被独立验证**（`p21_sdt.json` → `I_calibration_and_monotonicity`）

近场（4–32 m）max|F_model − F\*| = flat **0.0230**、mod **0.0585**、tv **0.0779**；平均有符号偏差 +0.0099 / +0.0147 / −0.0278。
**P2 拟合的衰减曲线在近场与数据导出的机会判据吻合到 0.02–0.08 个 F 单位**——这独立于阈值选择，是对 P2 模型本身的验证，可用于反驳"阈值任意所以模型不可信"的连带批评。

**(e) 复合 F 不是有效的识别统计量**（`p21_sdt.json` → `J_f_validity`，AUC>0.5 掩码）

| 叫声 | 有效距离数 | 有效距离 | 识别视界 | AUC 范围 |
|---|---|---|---|---|
| flat | **3/7** | [4, 16, 32] | **32 m** | 0.019–0.781 |
| mod | **7/7** | 全部 | 无 | 0.540–0.767 |
| tv | **3/7** | [64, 128, 256] | 256 m | 0.179–0.893 |

flat 在 64–256 m 的 AUC 降到 **0.019–0.117**（**反向预测**：真类型的 F 反而更低），tv 在 4–32 m 的 AUC 为 0.179–0.397（同样反向）。**必须写明**：复合 F 是保真度指标，不是识别指标；用它做 ROC 会得到系统性错误的结论。

**(f) 与 P2 阈值的对照**（`p21_sdt.json` → `F_vs_p2`）

| 叫声 | P2 d30 | P2 d50 | P2 d70 | d' @ d50 |
|---|---|---|---|---|
| flat | 152.54 | 85.47 | 42.86 | 2.894 |
| mod | 227.99 | 147.87 | 82.17 | 3.479 |
| tv | 147.38 | 134.67 | 124.52 | 4.503 |

---

## 3. 方向 3：P4 权重的客观化

### 3.1 结论

**完全成功，且带一个机器精度级的验证闸门。** 客观赋权、权重不确定性传播、排序稳健性全部落地；同时用数值方式**证实**了评审 F6 的指控。

### 3.2 关键数字

**(a) 复现闸门**（`results/p22_weights.json` → `A_validation_vs_published`）

用 (w_F, w_P)=(0.5,0.5) 重算，复现论文既有 E=0.2 半径：flat **121.46**（论文 121.5）、mod **186.64**（186.6）、tv **145.02**（145.0），**max|diff| = 0.04 m**。权重机制锚定在真论文上，不是自造一套。

**(b) F6 被数值证实**（`p22_weights.json` → `A_formula_check`）

n=21 行上 **max|E − F·P·C| = 0.000e+00**，mean|dev| = 0.000e+00。
**论文报告的 w_F/w_P 从未进入被求值的公式。** 评审 F6（"权重是装饰性的"）在机器精度上成立。

**(c) 重新参数化（关键设计决定）**

`E_w = F^(2·w_F) · P^(2·w_P) · C`，总指数固定为 2，故 w_F=w_P=0.5 精确退化为论文的 E=F·P·C，而任何其他权重**真正改变曲线**。这是让权重非装饰化的唯一干净做法。

**(d) 两种客观赋权 + 与主观权重对比**（`p22_weights.json` → `B_weights`、`p22_ewm_critic.csv`）

决策矩阵 = 3 类型 × 7 距离，准则 F 与 P。两准则相关系数 **+0.8734**（强共线，这本身就是"任何凸权重都难撼动结果"的原因）。

| 方案 | w_F | w_P |
|---|---|---|
| 熵权法 | 0.5399 | 0.4601 |
| CRITIC | 0.6824 | 0.3176 |
| 等权 | 0.5000 | 0.5000 |
| 主观（flat） | 0.4535 | 0.5465 |
| 主观（mod） | 0.1254 | 0.8746 |
| 主观（tv） | 0.7035 | 0.2965 |

**(e) E=0.2 半径（m）与排序**（`p22_weights.json` → `C_radius_table`、`C_rank_table`、`C_rank_stable`）

| 方案 | flat | mod | tv | 排序 |
|---|---|---|---|---|
| CRITIC | 110.49 | 177.03 | 139.97 | mod>tv>flat |
| 熵权 | 118.64 | 184.24 | 143.31 | mod>tv>flat |
| 等权 | 121.46 | 186.64 | 145.02 | mod>tv>flat |
| 主观 | 125.15 | **224.12** | 139.65 | mod>tv>flat |

**四种方案的排序完全一致（`C_rank_stable` = true），六对 Spearman ρ 全为 +1.000（p=0.0000）。**
跨方案跨度（`C_radius_range_across_schemes`）：flat 110.49–125.15（**12.33%**）、mod 177.03–224.12（**24.40%**）、tv 139.65–145.02（**3.78%**）。

**(f) 权重不确定性传播**（`p22_weights.json` → `D_kappa`、`D_dirichlet`、`D_ordering_distribution`）

Dirichlet(κ=21.7254) 抽 1000 次（κ 由跨方案 w_F 的离散度 [0.5, 0.5399, 0.6824, 0.4275] 反推，SD=0.1073）：

| 叫声 | 中位 | 2.5% | 97.5% | min | max | 删失 |
|---|---|---|---|---|---|---|
| flat | 121.22 | 109.81 | 142.77 | 105.33 | 163.73 | 0 |
| mod | 186.80 | 176.01 | 202.87 | 171.57 | 212.15 | 0 |
| tv | 145.04 | 139.79 | 233.98 | 138.34 | 281.37 | 0 |

联合抽样排序：**mod>tv>flat 933 次（93.3%）**，tv>mod>flat **67 次（6.7%）**。`D_ordering_stable` = **false**。

**(g) F7 的解法**

主观权重给 mod **224.12 m**，三种客观方案只给 **177.03–184.24 m**——**主观赋权把 mod 的半径抬高了 20–27%**。而论文正文建议"远距离用 tv"，自己算出的半径却排 mod 第一。方向 3 把这句话变成可辩护的：**排序 mod>tv>flat 在四方案全成立、Dirichlet 抽样 93.3% 成立；幅度必须报区间（mod 177–224 m），不能报单点。**

---

## 4. 方向 4：响应组合的概率模型

### 4.1 结论

**完全成功，且产出本报告最干净的一条结构性结论**：三种行为在**对照条件下条件独立**（G²=1.00，p=0.317），在**回放条件下强烈耦合**（G²=36.95，p=1.85e-7）——回放诱导的不是三次独立的伯努利抽样，而是一个**协调展示（coordinated display）**。耦合主轴是抬头–发声：对数线性 G² 降幅 17.941 为三对最大（边际 OR 4.751；HU–AP 的边际 OR 5.816 更大，但那是未控制第三行为的边际量，两个判据必须分开陈述）。

### 4.2 关键数字

**(a) 结构零被量化**（`results/p23_behav_combo.json` → `A_structural_zeros`、`A_expected_counts`）

8 种组合中 **5 种对照格为 0**（HU0_AP1_VO0、HU0_AP1_VO1、HU1_AP0_VO1、HU1_AP1_VO0、HU1_AP1_VO1）；16 个格中 **6 个期望频数 < 5**，**最小期望 0.50**。原 χ²=98.83，df=7。→ 评审 J9 的批评在数值上成立。

**(b) 边际率**（`results/p23_marginals.csv`，n=139/臂，Wilson 95% CI）

| 臂 | HeadsUp | Approach | Vocal |
|---|---|---|---|
| call | 0.3957 [0.3182, 0.4787] | 0.1655 [0.1129, 0.2361] | 0.5468 [0.4639, 0.6272] |
| control | 0.0935 [0.0555, 0.1534] | **0/139** [0, 0.0269] | 0.0360 [0.0155, 0.0814] |

**(c) 行为对关联（Fisher 精确，`results/p23_pairs.csv`）**

| 臂 | 行为对 | OR | p |
|---|---|---|---|
| call | HU–AP | **5.816** | 0.0003 |
| call | HU–VO | **4.751** | 0.0001 |
| call | AP–VO | **4.917** | 0.0051 |
| control | 全部 | Haldane 校正后不可估 | 1.000 |

**call 臂三个行为对全部显著正关联（OR 4.75–5.82）；control 臂因结构零全部不可估。**

**(d) 条件独立检验（`results/p23_independence.csv`）**

对数线性模型 + **2000 次置换零分布**（保留边际、只摧毁关联，故对结构零有效）：

| 臂 | G²(独立) | df 名义→有效 | p 渐近 | p 置换 | 置换中位 | 置换 95% |
|---|---|---|---|---|---|---|
| call | **36.948** | 4→4 | **1.85e-07** | **< 0.0005** | 3.478 | 10.111 |
| control | **1.001** | 4→**1**（AP 恒为 0） | 0.317 | **0.700** | 1.001 | 3.552 |

**最强的行为对是 HU–VO（按对数线性 G² 判据）**：拟合 HU×VO 交互后 G² 从 36.948 降到 **19.007**（降幅 **17.941**）；HU×AP 降到 23.480，AP×VO 降到 27.500。→ **抬头与发声的交互是唯一能单独解释大部分偏离的二元结构。**

**注意：按边际 OR 判据结论不同**——HU–AP 的 OR=**5.816** 最大，HU–VO 是 4.751，AP–VO 是 4.917。两个判据不一致的原因是边际 OR 不控制第三个行为，而 G² 在给定另两个行为边际下评估。论文里必须写明用的是哪个判据，不能笼统说"最强绑定"。

**(e) 模型选择（`results/p23_model_selection.csv`）**

| 臂 | 模型 | 参数数 | loglik | AIC | BIC |
|---|---|---|---|---|---|
| call | 独立 | 3 | −251.398 | 508.795 | 517.599 |
| call | HU×VO | 5 | −242.427 | **494.854** | 509.526 |
| call | 饱和 | 7 | −232.924 | **479.847** | **500.389** |
| control | 独立 | 3 | −64.710 | **135.420** | **144.224** |
| control | HU×VO | 5 | −64.210 | 138.419 | 153.092 |
| control | 饱和 | 7 | −64.210 | 142.419 | 162.961 |

**call 臂：越复杂越好（AIC 479.85 < 494.85 < 508.80）。control 臂：越简单越好（AIC 135.42 < 138.42 < 142.42）。** 这是一条极强的对照证据。

**(f) J10：叫声类型是否抬高特定组合**（`results/p23_combo_models.csv`、`p23_combo_by_calltype.csv`）

call vs control，逐组合 Firth logistic（n=278，BH-FDR 校正，家族规模 8）：

| 组合 | OR | z | p | q_BH |
|---|---|---|---|---|
| HU0_AP0_VO0（无反应） | **0.0833** | −8.098 | <1e-15 | <1e-4 |
| HU0_AP0_VO1（只发声） | **6.529** | 3.880 | 0.0001 | **0.0004** |
| HU1_AP0_VO1（抬头+发声） | **71.31** | 2.969 | 0.0030 | **0.0080** |
| HU1_AP1_VO1（三者齐发） | **32.24** | 2.397 | 0.0165 | **0.0330** |
| HU0_AP1_VO0 | 3.022 | 0.673 | 0.501 | 0.573 |
| HU1_AP0_VO0（只抬头） | 0.760 | −0.637 | 0.524 | 0.524 |
| HU1_AP1_VO0 | 7.154 | 1.293 | 0.196 | 0.262 |
| HU0_AP1_VO1 | 11.409 | 1.637 | 0.102 | 0.163 |

**回放显著压低"完全无反应"（OR=0.083），显著抬高"只发声"（6.53）、"抬头+发声"（71.3）、"三者齐发"（32.2）。**
call 臂内看**叫声类型**效应（`p23_combo_by_calltype.csv`）：唯一名义显著是 tv vs flat 对 HU1_AP0_VO1 的 OR=**0.319**（p=0.0239），但 **BH 校正后 q=0.191 不显著**——即 **n=139 不足以支撑"哪种叫声抬高哪种组合"**。这一条必须如实写出，不能过度声称。

### 4.3 能不能写进论文：**能，直接替换现有 8 格卡方**

- 用 `p23_independence.csv` 的置换检验取代原 χ²（回应 **J9**）。
- 用 `p23_combo_models.csv` 的逐组合 Firth + FDR 取代"只做边际 McNemar"（回应 **J8/J10**）。
- 用 `p23_model_selection.csv` 的对照臂反证（AIC 135.42 独立最优 vs 479.85 饱和最优）支撑"回放诱导协调展示"这一新结论。
- 诚实边界：call 臂内按叫声类型分层的检验经 FDR 后全部不显著，n=139 是硬约束。

---

## 5. 四个方向的横向对比

| 维度 | 方向 1 | 方向 2 | 方向 3 | 方向 4 |
|---|---|---|---|---|
| 原假设是否成立 | ✗（SNR 机制被否证） | ✗（可识别性不随距离下降） | ✓ 完全成立 | ✓ 完全成立 |
| 是否产出新测量 | **是**（WAV 声学实测） | 否（再分析） | 否（再分析） | 否（再分析） |
| 是否有验证闸门 | 部分（规则准确率 1.000） | 是（近场校准 0.023–0.078） | **是（复现半径 max diff 0.04 m）** | 是（对照臂独立性） |
| 数字硬度 | 高 | 中（多处不可估） | **最高** | **最高** |
| 解决的评审级别 | F2 | J4 | **F6+F7** | J9+J10 |
| 模型风险 | 中（需改写叙事） | 高（原设计无解） | 低 | 低 |
| 小样本是否够 | n=108 够（确定性规则） | n=7 距离，功效不足 | n=21 格 + 1000 抽样，够 | n=139/臂，够（结构结论） |

---

## 6. 推荐：方向 4 为主创新，方向 3 为必带配套

### 6.1 为什么主创新是方向 4

1. **它是唯一一个"新模型 + 新结论 + 新机制解释"三合一的方向。** 现有论文只有一张 8 格卡方（V=0.596）和逐行为边际 McNemar；方向 4 给出的是**联合分布的结构**：对照条件下独立（G²=1.001，p=0.317，置换 p=0.700），回放条件下强耦合（G²=36.948，p=1.85e-7，置换 p<0.0005），耦合主轴是抬头–发声（对数线性 G² 降 17.941，三对中最大；边际 OR 4.751）。这是**关于行为组织方式的论断**，不是"再做一个检验"。
2. **它自带内部反证。** 模型选择的 AIC 在两个臂上给出**相反**的偏好（call 臂 479.85 饱和最优 vs control 臂 135.42 独立最优）。这种"同一套模型选择准则在两个条件下给出相反答案"的结构，是很难被审稿人质疑的强证据。
3. **它一次解决两条 J 级批评**（J9 结构零卡方无效、J10 未建模"哪种叫声抬高哪种组合"），且给出了 J10 的**诚实负结果**（FDR 后 q=0.191），这种主动报告功效不足的做法在评审里是加分项。
4. **它不改动论文的任何既有主结果。** 方向 4 是在 P3 的同一份数据上加一层，P3 的 McNemar OR=37.0、群大小 p=6.4e-7 全部保留。

### 6.2 为什么方向 3 必须同时进（而不是二选一）

方向 3 解决的是**两条 F 级（致命）批评**，数量上比方向 4 的 J 级更重要：

- **F6**：`max|E − F·P·C| = 0.000e+00`，权重确实没进公式。这是**机器精度级的自我否证**，如果不修，评审会认为作者没看懂自己的模型。
- **F7**：论文建议"远距离用 tv"，自己的半径却排 mod 第一（mod 186.6 > tv 145.0）。方向 3 给出可辩护表述：**排序 mod>tv>flat 在四方案一致、Dirichlet 93.3% 一致；幅度报区间 mod 177–224 m**。同时揭示主观赋权把 mod 抬高 20–27%。

**结论：方向 4 作为"新方法/新结论"写进正文核心；方向 3 作为"模型审计与稳健性"写进 P4 的模型评价小节。两者不冲突，且方向 3 的复现闸门（0.04 m）反过来给方向 4 的可信度背书。**

### 6.3 方向 1 与 2 的处理

- **方向 1 写进 P1（数据与测量）**，专门回应 F2。叙事必须是"确定性签名 + 音频实测物理解释"，不能写成"检测概率模型"。
- **方向 2 只取 (b) 与 (d) 两条**：(b) 固定 F=0.5 承载 1.6→12σ 的证据，定量回答 J4；(d) 近场校准 0.023–0.078 独立验证 P2 曲线。**(a) 与 (e) 作为"为什么不能这么做"的负面结果写进 limitations**——主动说明"复合 F 不是识别统计量（flat 在 64–256 m AUC 0.019–0.117 反向预测）"，比被审稿人发现要好。

---

## 7. LaTeX 段落草稿（英文，每段 150–250 词）

### 7.1 方向 1

```latex
\subsection{Missingness as a measurement signature}
Of the 108 recordings in Data01, the second formant $F_{02}$ is present only for
two-voice calls ($24/24$) and absent for all flat ($0/44$) and modulated ($0/40$)
calls ($\chi^2=108.00$, $\mathrm{df}=2$, $p=3.53\times10^{-24}$, Cram\'er's
$V=1.000$); the pulse rate is present for $34/40$ modulated and $20/24$ two-voice
calls but never for flat calls ($\chi^2=74.27$, $p=7.47\times10^{-17}$,
$V=0.829$). The rule ``$F_{02}$ observed iff two-voice'' reproduces all 108 rows,
so the missingness is deterministic rather than random and no detection-probability
model for $F_{02}$ is identifiable. A Firth-penalised logistic model of pulse-rate
observability (n=108) retains only call type (modulated OR $=357.6$, $p=5.4\times10^{-5}$;
two-voice OR $=298.1$, $p=1.3\times10^{-4}$), while duration ($p=0.832$) and peak
frequency ($p=0.429$) carry no signal, rejecting a signal-to-noise account.
Direct analysis of the three supplied exemplars identifies the mechanism: only the
two-voice call contains two fundamentals (281.25 and 319.34~Hz, $\Delta=38.09$~Hz),
which $F_{02}$ requires, and the pulse detector operates in a 5--150~Hz band in which
the exemplars peak at 6.6, 12.0 and 112.0~Hz. Missingness is therefore a detector
signature of call architecture, and it implies that the acoustic feature set is
censored by recording protocol rather than by propagation.
```

### 7.2 方向 2

```latex
\subsection{Why the fidelity threshold cannot be anchored in detectability}
A natural remedy for the arbitrary $F\in\{0.3,0.5,0.7\}$ ladder is to anchor it in
signal-detection theory, treating call-type identification as the detection task. We
implemented this with a linear discriminant ideal observer on the three-channel
correlation vector (5-fold stratified CV, $n=650$--$900$ per distance). Identification
sensitivity does not decay with distance: Spearman $\rho$ against distance is $+0.43$
(flat, $p=0.337$), $+0.68$ (modulated, $p=0.094$) and $+0.50$ (two-voice, $p=0.253$),
with near-field medians of $1.63/0.67/1.14$ rising to $2.83/1.12/2.25$ beyond 64~m.
No $d'=1$ or $d'=2$ crossing exists on the fidelity axis for any call type, so the
anchor is undefined. The analysis nevertheless yields two positive results. First,
a fixed $F=0.5$ is not a constant-evidence criterion: it carries $1.63$, $3.28$ and
$2.98$ standard units of evidence at 4~m but $10.09$, $11.36$ and $12.32$ at 256~m,
quantifying why the ladder cannot be defended as a psychophysical boundary. Second,
the fitted decay curves track the data-derived equal-error criterion within
$0.023$, $0.058$ and $0.078$ $F$-units over 4--32~m, validating the fitted models
independently of the threshold. Composite fidelity is not an identification
statistic: its AUC falls to $0.019$--$0.117$ for flat calls at 64--256~m.
```

### 7.3 方向 3

```latex
\subsection{Objective weighting and weight-uncertainty propagation}
The published weights $w_F,w_P$ do not enter the evaluated index: recomputing
$E=F\cdot P\cdot C$ on all 21 call-type--distance cells reproduces the reported
values with $\max|E-FPC|=0.000\times10^{0}$. We therefore re-parameterise the index
as $E_w=F^{2w_F}P^{2w_P}C$, which reduces exactly to $E=F\cdot P\cdot C$ at
$w_F=w_P=0.5$ (reproducing the published radii of 121.5, 186.6 and 145.0~m to within
0.04~m) while allowing any other weighting to move the curve. On a decision matrix of
three call types by seven distances with criteria $F$ and $P$ (mutual correlation
$+0.873$), entropy weighting gives $(0.540,0.460)$ and CRITIC gives $(0.682,0.318)$.
The $E=0.2$ radius is 110.5--125.1~m (flat), 177.0--224.1~m (modulated) and
139.6--145.0~m (two-voice); the ordering modulated $>$ two-voice $>$ flat is identical
under all four schemes (all pairwise Spearman $\rho=+1.000$). A Dirichlet perturbation
of the weight vector (1000 draws, $\kappa=21.73$) preserves that ordering in 93.3\% of
draws, with 95\% intervals of 109.8--142.8, 176.0--202.9 and 139.8--234.0~m. The
subjective weights inflate the modulated radius by 20--27\% relative to all objective
schemes, so radii should be reported as intervals rather than point estimates.
```

### 7.4 方向 4

```latex
\subsection{Response combinations as a joint distribution}
The eight observed behaviour combinations cannot be analysed by a contingency
$\chi^2$: five of eight cells contain no control trials and six of sixteen cells have
expected counts below five (minimum 0.50), so the asymptotic null is unattainable.
We instead fit log-linear models to the $2\times2\times2$ table of heads-up, approach
and vocalisation, testing mutual independence with a 2000-draw permutation null that
preserves the degenerate marginals. Under playback, mutual independence is rejected
($G^2=36.95$, $\mathrm{df}=4$, $p=1.85\times10^{-7}$; permutation $p<0.0005$). The
pairwise model that best explains the departure is heads-up by vocalisation ($G^2$
falls to 19.01, a drop of 17.94, the largest of the three pairs); we report this
log-linear criterion rather than the marginal odds ratios, which do not condition on
the third behaviour (heads-up by approach reaches 5.82 versus 4.75 for heads-up by
vocalisation). Under control, independence is not rejected
($G^2=1.00$, effective $\mathrm{df}=1$, $p=0.317$; permutation $p=0.700$). Model
selection reverses between arms: AIC prefers the saturated model under playback
(479.85 versus 508.80) and independence under control (135.42 versus 142.42). Per
combination Firth logistic models with Benjamini--Hochberg control show that playback
suppresses the null response (OR 0.083) and elevates vocalisation alone (6.53),
heads-up with vocalisation (71.3) and all three (32.2). Playback therefore evokes a
coordinated display rather than three independent behaviours.
```

---

## 8. 每个方向的图该画什么

| 方向 | 图的一句话描述 | 数据来源 |
|---|---|---|
| 1 | 左panel：三叫声 × 两特征的缺失率条形图（带 Wilson CI），右panel：三个 WAV 的功率谱叠加，标出 5–150 Hz 检测带与各叫声的 AM 峰位置 | `results/p20_detectability.json` → `missingness_table`、`wav_physics` |
| 1（备选） | 三叫声 × 三通道的"可测性距离"点图（d'=1 与 d'=2 两组，不可估者画成带叉的开放标记），横线标 P2 的 F=0.5 保真距离 | `results/p20_detectability.json` → `detectability`、`channel_contrast` + `results/p2_threshold_ci_main.csv` |
| 2 | 左panel：可识别 d' 与保真 d' 随距离的双轴折线（两类量走向相反）；右panel：固定 F=0.5 对应的证据量 d'_fid 随距离的上升曲线，标出 1.6σ→12σ | `results/p21_sdt.json` → `A_ident`、`D_anchors` |
| 2（备选） | 近场（4–32 m）拟合 F 曲线与经验机会判据 F\* 的对照散点 + 45° 线，附 max|dev| 标注 | `results/p21_fcrit.csv` + `results/p21_sdt.json` → `I_calibration_and_monotonicity` |
| 3 | 分组条形图：三叫声 × 四赋权方案的 E=0.2 半径，误差棒取 Dirichlet 2.5–97.5% 区间，排序在每个叫声内保持一致 | `results/p22_radius_by_scheme.csv` + `results/p22_dirichlet.csv` |
| 3（备选） | 权重单纯形上的扫描：w_F 从 0 到 1，三条半径曲线，竖直虚线标出四种方案的位置 | `results/p22_weights.json` → `C_radius_table`、`B_weights` |
| 4 | 左右双panel 对照：call 臂与 control 臂的 8 组合观测频数条形图（control 的结构零用空心柱标出），下方标注 G²、有效 df 与置换 p | `results/p23_behav_combo.json` → `A_combinations`、`D_independence` |
| 4（备选） | 逐组合 Firth OR 的森林图（call vs control），带 BH q 值与"无反应"组合的反向 OR | `results/p23_combo_models.csv` |

---

## 9. 如果四个都做不成——第五个方向

四个方向并非都失败（方向 3、4 完全成立），但若必须准备一个**全新的第五方向**，我推荐下面这个，因为它是本报告在做方向 2 时**意外发现、且已经验证可行**的：

### 方向 5：把"可识别性"从"保真度"里拆出来，建独立的可识别性地平线

**问题**：论文把"信号保真度 F"当作"能否识别叫声"的代理，但方向 2 的实测证明两者**解耦甚至反向**——flat 的 F 在 64 m 仍有 0.597（`results/p2_distance_summary.csv`），而用 F 做识别的 AUC 只有 **0.019**（`results/p21_sdt.json` → `J_f_validity`）；反过来 mod 的 F 在 64 m 有 0.767 而 AUC 0.767 有效。同一套 F 值，对 flat 是反向指标，对 mod 是有效指标。

**做法（已验证可行，非空想）**：
1. 用三通道相关**向量**（而非复合标量 F）做 3 类判别，5 折分层 CV，每距离 n=650–900 → 已在 `results/p21_dprime_ident.csv` 算出，AUC 最高 0.989（flat 64 m）、0.944（tv 128/256 m）。
2. 定义**可识别性地平线** D_ident = 使 CV 准确率首次跌破某个机会校正阈（如 3 类问题的 0.50 准确率，或 balanced accuracy 0.45）的距离；用 bootstrap 给 CI。
3. 与 P2 的保真距离 D_fid 并列，画成二维"决策地图"：横轴 D_fid，纵轴 D_ident，三类叫声落点不同象限。
4. 物理含义：**D_ident < D_fid 的叫声（如 flat）意味着"还能测量但已无法辨认"，这类叫声不应该被推荐用于远距离通信**；这直接改写论文 §4 的推荐逻辑，而不只是修数字。

**为什么这个方向值钱**：它把论文里被混用的两个概念（保真 vs 可识别）**在数学上分开**，并给出各自的度量与置信区间。评审 J4 的深层批评其实是"你的阈值和你的物理量没对齐"——方向 5 回答的正是这个。已完成的 `p21_dprime_ident.csv` 与 `J_f_validity` 表明数据完全支持，无需新数据。

**风险**：n=7 个距离点做"地平线"估计功效低（方向 2 里近/远场 MWU p=0.114–0.400），必须报 CI 并明确写"地平线是区间估计而非点估计"。

---

## 10. 复现顺序

```bash
cd solutions/C
export PATH="/e/Mini/envs/mathmodel:/e/Mini/envs/mathmodel/Library/bin:/e/Mini/envs/mathmodel/Scripts:$PATH"
/e/Mini/envs/mathmodel/python.exe code/20_detectability.py   # -> results/p20_*
/e/Mini/envs/mathmodel/python.exe code/21_sdt_threshold.py   # -> results/p21_*
/e/Mini/envs/mathmodel/python.exe code/22_weights.py         # -> results/p22_*
/e/Mini/envs/mathmodel/python.exe code/23_behav_combo.py     # -> results/p23_*
```

四个脚本互不依赖，均只读 `results/` 既有文件与 `common.DATA` 原始数据，不写任何既有文件。seed 固定 20261126。

---

## 11. 交付清单

| 文件 | 内容 |
|---|---|
| `code/20_detectability.py` | 方向 1：结构性缺失、WAV 物理、Firth 检测模型、通道可测性距离 |
| `code/21_sdt_threshold.py` | 方向 2：识别 d'、σ_z(d)、机会判据 F\*(d)、等证据判据、校准与 F 有效性 |
| `code/22_weights.py` | 方向 3：公式核查、熵权/CRITIC、四方案半径、Dirichlet 传播 |
| `code/23_behav_combo.py` | 方向 4：结构零量化、行为对 Fisher、对数线性+置换、逐组合 Firth+FDR、模型选择 |
| `results/p20_detectability.json`、`p20_channel_sigma.csv`、`p20_channel_fits.csv`、`p20_composite_sigma.csv` | 方向 1 全部数字 |
| `results/p21_sdt.json`、`p21_dprime_ident.csv`、`p21_sigma_z.csv`、`p21_fcrit.csv`、`p21_anchors.csv` | 方向 2 全部数字 |
| `results/p22_weights.json`、`p22_ewm_critic.csv`、`p22_radius_by_scheme.csv`、`p22_dirichlet.csv` | 方向 3 全部数字 |
| `results/p23_behav_combo.json`、`p23_marginals.csv`、`p23_pairs.csv`、`p23_independence.csv`、`p23_combo_models.csv`、`p23_combo_by_calltype.csv`、`p23_model_selection.csv` | 方向 4 全部数字 |
| `results/innov_report.md` | 本报告 |

**NOT-RUN 项**：无。四个方向全部实跑并落盘。

**已知限制（必须在论文里写明）**：
1. 方向 1 的 `F02` 检测概率模型因完全分离**不可识别**（108/108 确定性规则），只能报告规则准确率与 χ²，不能报告系数。
2. 方向 1 的双声拍频假说在 n=20 上只有秩相关显著（ρ=0.472，p=0.036），线性不显著（p=0.250），只能标为 suggestive。
3. 方向 1 的"可测性距离"对 mod 与 tv 的多数通道**不存在**（渐近线高于判据），这是结论不是缺失。
4. 方向 2 的 d'=1/d'=2 锚点在保真轴上**无交点**，原设计不可执行。
5. 方向 2 的复合 F 在 flat（64–256 m）与 tv（4–32 m）上 AUC<0.5，**不能用作识别统计量**。
6. 方向 3 的排序在 Dirichlet 抽样下 93.3% 稳定，**不是 100%**；幅度必须报区间。
7. 方向 4 的 call 臂内按叫声类型分层，BH 校正后**全部不显著**（最小 q=0.191），n=139 功效不足。
8. 方向 4 的 control 臂 `Approach` 恒为 0（0/139），独立性检验的有效 df 从 4 塌缩到 1，渐近 p 只在有效 df 上有效；置换 p 不受影响。
