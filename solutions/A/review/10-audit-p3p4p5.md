# APMCM A 题 P3/P4/P5 对抗式审查

结论先行：P3 的问题是“主估计与项目自己的对账结论相反”；P4 的问题是“题面要求的核心指标没有进入指数”；P5 的问题是“需求人口不是 P4 暴露人口、预算规则用错曲线”。按可被评委当场击穿的程度排序如下。

## Critical

### C1. P3 仍把 15.64 km² 当主值，与 `p40_reconcile.json` 的 6.5072 km² 推荐值直接冲突

- **问题**：论文摘要、结果、建议信、结论都把 15.64 km² 写成“new inundation”；项目自己的 `p40_reconcile.json` 却明确推荐 6.5072 km²，并说数据支持的是“the lower end (6.5 km² order), not 15.64”。
- **证据**：`results/p40_reconcile.json:1126-1144` 的 `verdict.recommended_value_km2=6.5072`、`recommended_interval_km2=[2.6176,9.0983]`，原文 `"the lower end (6.5 km² order), not 15.64"`；`results/p3_decompose.json:117` 又写 `"published 15.64 stands. Do not adopt the 6.5/1.8 alternatives"`，两份对账相差 16 分钟、结论相反，论文没有裁决。正文仍见 `paper/main.tex:110`（摘要 15.64）、`:430`（结果 15.64）、`:558`（建议信 approximately 15.64）、`:602`（结论 15.64），而 `:442` 自己又说“interval, not the point estimate, is the deliverable”。
- **为什么会被评委抓**：评委只要把摘要和敏感性段对读，就会问“到底是 15.64 还是 6.5？”这不是精度争议，是主口径没有闭合；而且 `p4_scenario.json` 的 `t0.18_union` 显示 6.5 km² 情景下 P4 暴露人口是 1,442.4、建成区 10,479 m²、424 格，论文 P4 的 1,906/17,780/616 对应的是 15.64 情景。P3 主值一改，P4 摘要和 P5 的需求链也必须跟着改。
- **最小修复**：推荐把 **6.5072 km² 作为 strict union-baseline 主估计**（报告 2.62–9.10 km²），把 **15.64 km² 明确降级为“4 July operational upper estimate”**。摘要改为类似：“The strict union-baseline estimate is 6.51 km² (2.62–9.10); the 4 July operational upper estimate is 15.64 km².” 如果坚持 15.64 作为 operational 主值，则摘要、建议信、结论必须写成“15.64 upper operational estimate, lower bound 6.51”，并在正文解释 `p40` 的 6.5072 为什么不是主估计；现在两种写法都没有，属于硬伤。

### C2. P3 的 `84.60 + 15.64 − 3.59 = 96.65` 与 98.67 差 2.02，`98.67 − 84.60 = 14.07` 与 12.04 差 2.03；`main.tex:430` 的“same cleaned masks”口径错误

- **问题**：论文把未清洗水总量 84.60/98.67 与 5-px 清洗后的变化掩膜 15.64/3.59/12.04 放进同一个加减式，并声称都来自“same cleaned masks”。此外 `PthreeNoiseKm=6.55` 是 raw recession，`PthreeSnr=4.35` 却是 15.64/3.59 的 cleaned 口径；若按 6.55 算，SNR 应为 2.39，不是 4.35。
- **证据**：`paper/main.tex:430`；`paper/numbers.tex:224-228`（`PthreeNoiseKm=6.55`、`PthreeSnr=4.35`、`PthreeOutsideShare=24.0`）；`results/p3_stats.json` 的 `water_by_date.calibrated` 是 84.60/98.67（未清洗水掩膜）；`results/p3_domain_calib.json` 的 `reconcile_receded` 同时记录 raw `20.62/6.55/14.07` 与 cleaned `15.64/3.59/12.04`，并明确有 `SNR conservative 2.39`、`self_consistent_both_cleaned 4.35`。我实测 clean5 水总量为 83.772/97.753，差 13.981 km²，也不是 12.04；`code/04_p3_hengzhou.py:163-203` 的 `masks()` 只做 3×3 median、不清洗，`new_area()` 才对变化掩膜做 5-px 清洗。
- **为什么会被评委抓**：这是结果段里一行算术，评委用计算器就能击穿；更严重的是“same cleaned masks”把两个不同处理层级混成一个口径，导致净变化 12.04、SNR 4.35 都站不住。
- **最小修复**：把该段替换成明确的两层口径，例如：“The 4 July and 16 July water totals (84.60 and 98.67 km²) are raw 3×3-median totals. The gross/receded/net values are computed on 5-px cleaned change masks: gross 15.64, receded 3.59, net 12.04 km². The two sets are not additive; the raw-budget identity is 84.60 + 20.62 − 6.55 = 98.67 (net 14.07), while the cleaned-change identity is 15.64 − 3.59 = 12.04. The raw noise floor is 6.55 km² (SNR 2.39); the cleaned change-mask noise floor is 3.59 km² (SNR 4.35).” 表格也应按“raw water totals / raw change / cleaned change”三块列，不要混行。

### C3. P4 的 `E_c` 没有新增淹没面积、淹没比例、关键设施；题面明确要求的核心指标没有进入指数

- **问题**：`E_c=0.40P+0.30B+0.15R+0.15I` 只有人口、建成区、道路、VV 后向散射跌幅；`flood_area` 只用于 `valid=flood_area>0` 筛选“被淹格”，没有作为面积项或比例项进入模型。医院/避难所也没有进入指数：`poi_counts` 为 2 hospitals、0 shelters、0 clinics，`poi_in_flood` 全为 0；`main.tex:589` 还说“facility term”，但公式里没有这一项。
- **证据**：`paper/main.tex:467-469`；`code/05_p4_exposure.py:121-128`（`valid=flood_area>0`，`comp=0.40*rank(pop_exp)+0.30*rank(built_exp)+0.15*rank(road_exp)+0.15*rank(inten)`）；`results/p4_exposure.json:28-53`（exposure 与 `poi_counts`/`poi_in_flood`）；`results/p4_exposure.json` 的 `top_cells` 中 cell 3097 淹没面积仅 0.028 km²、得分 0.9555，cell 2931 仅 0.013 km²、得分 0.9025；616 个被淹格合计建成区仅 17,780 m²（约 29 m²/格）、道路仅 0.05 km，30%+15% 权重压在几乎为零的变量上。题面见 `problem_A.txt:135-137`。
- **为什么会被评委抓**：这是“模型没有回答题目”的结构性缺口，不是参数调优问题。评委可以直接问“新增淹没面积和淹没比例在哪里？医院、避难所怎么进入模型？”当前答案只能是“在筛选被淹格时用过”，这会被认定为答非所问；1.3%–2.8% 淹没比例的格子拿到最高分，也会让“核心指标”说法反向成立。
- **最小修复**：至少改成显式五项：`E_c = 0.25 \tilde{A}_c + 0.20 \tilde{F}_c + 0.20 \tilde{I}_c + 0.25 \tilde{P}_c + 0.10 \tilde{H}_c`，其中 `A` 为新增淹没面积、`F` 为淹没比例、`I` 为洪涝强度（优先用 P2 grade 或水深代理）、`P` 为人口、`H` 为关键设施（医院/避难所数量或最近距离；全 0 时明确写成“0 measured, data limitation”）。如果保留 B/R，可将 B/R 放入 H 或作为次级项，但 A/F/H 必须显式出现；同时删掉“facility term”这种没有公式支撑的表述。

### C4. P5 的需求是全域人口约 103 万，不是 P4 暴露人口 1,906；`main.tex:495` 也没有写 `1+2f` 加权

- **问题**：`06_p5_opt.py:88-94` 用 `dem_mask=pop_cell>20`、`w=pop_cell*(1+2*clip(flood_cell,0,1))`，`demand_total=1,031,737`；P4 暴露人口只有 1,906。`p5_grade.json` 的 W0 全域人口为 1,023,218.6，W1 加权后仅 1,031,736.6（+0.83%）。也就是说 P5 的需求几乎是全部 102 万居民，洪水权重只加了 0.83%，P4 的 1,906 没有进入模型。论文 `main.tex:222-224` 还写“Demand is proportional to exposed population”，与实际代码直接矛盾；`main.tex:495` 只说“300 demand points aggregated from the population raster”，没有给出 `1+2f` 公式。
- **证据**：`code/06_p5_opt.py:88-94`；`results/p5_opt.json:5-11` 的 `settings.demand_total=1031737.0`；`results/p4_exposure.json:28-37` 的 `exposure.population=1906`；`results/p5_grade.json:24-27` 的 `W0_total=1023218.6`、`W1_total=1031736.6`；`paper/main.tex:222-224`、`:495`。题面 `problem_A.txt:159-160` 明确要求“图像识别与灾害评估结果直接进入救援决策”。
- **为什么会被评委抓**：这是 P5 与 P4 的“断链”。评委可以追问：“你 P4 识别出的 1,906 个暴露人口在 P5 的哪里？”当前答案是没有；P5 即使完全不用 P3/P4 的暴露结果，只拿全域人口也能得到几乎一样的需求。这样“从图像到救援”的主线就不成立，P5 变成独立的 p-median 练习。
- **最小修复**：把 P5 主模型的需求改为 P4 的 `pop_exp`（按 1 km 格汇总，总和 1,906），或至少用 `w_i=pop_exp_i` 作为 primary、`pop_cell*(1+2f)` 作为 sensitivity；如果担心 1,906 太稀疏，就把 1 km 格作为需求点并用 `pop_exp` 平滑到邻近格，但总量必须能回到 1,906。论文 `main.tex:495` 要显式写出 `w_i=pop_exp_i`（或 `pop_exp_i(1+2f_i)`），并说明 P5 只消费 P4 暴露人口。若保留全域人口，必须改掉 `:222-224` 的假设，并承认 P5 不使用 P4 暴露结果，不能继续写“directly incorporated”。

### C5. P5 的预算规则用 greedy efficiency curve，而 exact p-median 在 P=10 已经全面支配它；`p5_budget.json` 与 `p5_opt.json` 不是同一目标

- **问题**：`p5_budget.json` 的 P=10 是 `8.26178M / coverage 0.71276 / min_zone_cov 0.54024`，正是 `p5_opt.efficiency_curve` 的 P=10；而 `p5_opt.exact_pmedian` 的 P=10 是 `7.7489M / 0.73177 / 0.64146`。exact 解在总距离、覆盖率、最差区覆盖三项上都优于 greedy，说明预算规则建立在一个被支配的曲线上。`p5_budget` 的 `rule_budget=10` 由 `25_p5_budget.py` 取 `efficiency_curve` 中第一个 `min_zone_cov>=0.5` 的 P 得到，不是 exact MILP 的预算。
- **证据**：`results/p5_budget.json:23-31`；`results/p5_opt.json:1210-1260`；`code/25_p5_budget.py`（`curve=sorted(opt["efficiency_curve"])`、`rule2=half[0]["P"]`）；`code/06_p5_opt.py:196-205`（`# efficiency curve P=5..20 (pure distance greedy)`）；`paper/main.tex:495` 与 `:510` 分别引用 efficiency curve 和 exact p-median。
- **为什么会被评委抓**：同一篇论文在同一个 P=10 上报了两套方案，且 exact 解更便宜、覆盖更高；评委会问“预算到底按哪套模型算？如果 exact P=10 已经更好，为什么还要用 greedy 曲线证明 P=10 是最小预算？”这会让 P5 的“budget is not a guess”变成自相矛盾。
- **最小修复**：对 P∈{5,8,10,12,15,20} 逐一求解 exact p-median，选“exact 解的 `min_zone_cov>=0.5` 的最小 P”作为预算；至少把 `p5_budget` 的 rule 改为与 `p5_opt.exact_pmedian` 同一 MILP。若 exact 计算量太大，就把 greedy 曲线明确标成“heuristic upper bound”，并报告 exact P=10 的 7.749M/0.7318/0.6415，不要把它当作预算依据。

## Major

### M1. P4 增长率有 0.3%、1.5%、1.0740、1.003 四套口径；实际进入计算的只有 0.3% 的 1.003^6

- **问题**：`05_p4_exposure.py:23,70` 只用 `GROWTH=0.003`，即 `1.003^6=1.0181`；`p4_weights.json:107-111` 的 `factor=1.0739663` 是 `(1.015/1.003)^6`，只是 1.5% 与 0.3% 的六年比值；`paper/numbers.tex:242` 的 `PfourGrowthFactor=1.0740` 被 `paper/main.tex:227` 叫作“growth factor”，`main.tex:462` 说“1.003 annual growth factor”，`:464` 又说“1.5 percent annual growth assumption”。1.5% 的六年绝对因子应为 1.015^6=1.0934，不是 1.0740。
- **证据**：`code/05_p4_exposure.py:23,70`；`results/p4_weights.json:107-111`；`paper/numbers.tex:242`；`paper/main.tex:226-228, 462-464`。
- **为什么会被评委抓**：同一节出现“0.3%”“1.5%”“1.0740”“1.003”四个数，读者无法判断 1,906 到底按哪个增长口径得到；而且 `PfourGrowthMaxDiff=0.0` 只说明“分数对共同缩放不变”，不说明人口计数不变。评委会认为增长率是事后拼出来的。
- **最小修复**：统一写成：“`pop_2026 = pop_2020 × 1.003^6 = 1.0181 × pop_2020`（0.3%/yr）。`1.0740 = (1.015/1.003)^6` 是 1.5%/yr 与 0.3%/yr 六年投影的比值，仅用于 rank-invariance 检查，不是实际人口因子；1.5%/yr 的绝对因子是 `1.015^6=1.0934`。排名不变，但人口计数会按所选因子缩放。” 删除或重命名 `PfourGrowthFactor` 的“growth factor”叫法。

### M2. P5 Pareto 点数自相矛盾：正文说“three non-dominated points”，实际 `alpha_sweep` 11 个点全部 `nondominated:false`

- **问题**：`main.tex:507` 写“naive weighted sum yields three non-dominated points”，但 `p5_opt.json` 的 `alpha_sweep` 11 个点全部 `nondominated: false`；最终 `pareto` 只有 5 个点，是 exact + fair1–fair4，`PfiveParetoN=5`，`main.tex:510` 也写 5。所谓“three”没有数据来源。
- **证据**：`paper/main.tex:507`、`:510`；`results/p5_opt.json:63` 的 `alpha_sweep`（11 项均 `nondominated:false`）；`results/p5_opt.json:883` 的 `pareto`；`paper/numbers.tex` 的 `PfiveParetoN=5`。
- **为什么会被评委抓**：这是可数的自相矛盾；评委只要问“哪三个是 non-dominated？”就会暴露 alpha sweep 全部被支配。
- **最小修复**：删除“three non-dominated points”，改成“the eleven alpha points are all dominated in the final (f1,f2) front; the reported front is the exact p-median plus four fairness-exchange points”。如果坚持“naive weighted sum”有 3 个点，需要列出这 3 个点和目标值，并与 `alpha_sweep` 区分开。

### M3. P5 的敏感性分析跑在 greedy 基准方案上，不是论文推荐的 exact/fair 方案；推荐方案与基准只重合 3/10

- **问题**：`p5_sens.json` 的 `parameter[0]` 是 base 300 points、`total_dist=8,261,779.69`，与 `p5_budget`/`efficiency_curve` 的 P=10 greedy 解完全一致；它的 `shared_vs_paper=3`，即和 `p5_opt.recommended` 只重合 3/10 个站点。`main.tex:550` 却写“The sites themselves are unchanged across all five sweeps”，这句话对 greedy base 成立，对推荐方案不成立；`flood_map` 的 union baseline 与推荐方案也只重合 1/10（`shared_vs_paper=1`）。
- **证据**：`results/p5_sens.json` 的 `parameter[0].total_dist=8261779.69`、`shared_vs_paper=3`，以及 `flood_map` 的 `shared_vs_paper=1`；`results/p5_opt.json:1265` 的 `recommended.sites=[248,1230,1683,1787,1989,2011,2783,2876,2920,147]`；`paper/main.tex:550`。
- **为什么会被评委抓**：论文把“greedy 基准方案”的稳健性结论写成了“推荐方案”的稳健性；评委对照站点表就能发现 10 个推荐站点只有 3 个在敏感性基准里。P5 的“robust”结论因此错位。
- **最小修复**：从 `p5_opt.recommended`（exact + fair2）重新跑 `p5_sens` 的五组参数和三种 flood baseline，报告 `shared_vs_recommended`；或者明确改写为“the greedy efficiency plan is stable, but the recommended exact/fair plan shares only 3/10 sites and its sensitivity remains to be tested”，不能把两者混写。

### M4. P4 的 20 情景结果是全篇最扎实的部分，但摘要和建议信只引用 1,906/17,780 点值，掩盖了 1.84×–4.26× 的区间

- **问题**：`main.tex:112` 摘要只写“Of 1,024,802 residents, 1,906 live in inundated cells”；`:558` 建议信也只写“About 1,906 residents and 17,780 m²”。但 `p4_scenario.json` 的 20 情景给出人口 1,250.7–2,302.4（1.841×）、建成区 9,211–22,005 m²（2.389×）、面积 6.445–27.434 km²（4.257×）；`t0.18_union` 是 1,442.4/10,479/424。P4 正文 `main.tex:481` 自己说“point estimate is one cell of that grid”。
- **证据**：`paper/main.tex:112`、`:481`、`:558`；`results/p4_scenario.json` 的 `interval` 与 `t0.18_union`；`results/p4_exposure.json:28-37`。
- **为什么会被评委抓**：P4 的摘要数字看起来精确，实际只是 20 格里的一格；而 P3 主值一改到 6.5，P4 点值就会落到 1,442 附近。评委会认为 P4 也在隐藏上游不确定性。
- **最小修复**：摘要和建议信至少写成“1,906 (20-scenario range 1,251–2,302; robust core 1,055)”或直接报核心值；建成区同理报 9,211–22,005 m²。P4 的 20 情景网格保留，它是论文的强项，不要只留一个点。

### M5. “grade reaches exposure”只在次级变体成立；主 `E_c` 没有 P2 grade，grade-to-siting 实际是 0/10

- **问题**：`main.tex:525-541` 说“the grade reaches exposure, while siting consumes only the extent”，但主 `E_c` 用的是 VV 后向散射跌幅 `I`，没有 P2 四级 grade；`p4_grade.json` 的 `A_vv_drop` top10 与 A 完全一致（10/10），`B_grade_harmonised` 才把 top10 降到 8/10、mean intensity .740→.340、severity-weighted population 1,559→702.4。`p5_grade.json` 的 W0/W1/W2/W3 四套需求下 exact p-median 10 站点完全相同；`couple_table.json` 的 L4 也是 0/10 move。
- **证据**：`paper/main.tex:525-541`；`results/p4_grade.json` 的 `A_vv_drop`/`B_grade_harmonised`；`results/p5_grade.json` 的 `W1_vs_W2.moved=0` 与四套 `sites`；`results/couple_table.json` 的 L4=0/10；`paper/main.tex:466-469` 的 `E_c` 无 grade。
- **为什么会被评委抓**：P2 的 grade 在 P4 主模型里没有位置，在 P5 里 0/10 不动；“grade reaches exposure”只是二级加权指标的结果，不是主暴露指数。评委可以说“P2 对最终选址是装饰性的”，而论文把它写成了贡献。
- **最小修复**：要么把 `I` 改为 P2 四级 grade 的面积加权均值（或 `I` 与 grade 的组合），让 grade 真正进入主 `E_c`；要么把结论降级为“P2 grade 只影响次级 severity-weighted exposure，不进入主 E_c，也不改变 P5 选址”，并把这个 null result 作为诚实发现写清楚，不再用“reaches exposure”这种强表述。

### M6. P3 的“defensible range 6.51–22.99”是单因素极值拼出的包络，不是联合情景

- **问题**：`main.tex:442` 把 baseline 最小值 6.51 与 threshold 最大值 22.99 组合成“defensible range”；但 `p3_stats.json` 的 `baseline sensitivity` 固定在 t=0.18，`threshold_sensitivity` 固定在 4 July baseline，二者不是同一个场景。`p4_scenario.json` 的联合 20 情景范围是 6.445–27.434，与 6.51–22.99 也不同。
- **证据**：`paper/main.tex:442`；`results/p3_stats.json` 的 `threshold_sensitivity`、`clean_sensitivity`；`results/p4_scenario.json` 的 `interval`。
- **为什么会被评委抓**：评委会问“什么配置同时给出 6.51 和 22.99？”当前答案是没有；把 one-at-a-time 的极值相乘/拼接成区间，容易被认为是为了制造“看起来稳健”的宽区间。
- **最小修复**：明确写成“one-at-a-time envelope: baseline 6.51–19.59, threshold 11.78–22.99, cleaning 10.54–20.62; the union of these one-factor ranges is 6.51–22.99, not a joint confidence interval”；或者直接引用 `p4_scenario` 的联合 20 情景 6.45–27.43 作为 P3/P4 共用区间。

### M7. P5 的 30 个需求情景是逐格独立抽样，letter 的“30 percent demand swing”与实际的聚合波动不匹配

- **问题**：`06_p5_opt.py:175-194` 用 `np.exp(RNG.normal(0,0.15,size=(30,len(dw))))` 对每个需求点独立抽样，再 clip 到 `[0.7,1.4]`；这是“每格 ±30% 独立噪声”，没有区域共同冲击。`main.tex:514` 的 p05/p95/CVaR 是 7.764/7.969/7.982M，相对 nominal 7.799M 只有约 −0.45%/+2.2%/+2.3% 的聚合变化；`main.tex:560` 却说“stable under a 30 percent demand swing”，容易被理解为整个需求面上下 30%。
- **证据**：`code/06_p5_opt.py:175-194`；`paper/main.tex:514`、`:560`；`results/p5_opt.json` 的 `recommended` 中 `p05=7764223.94`、`p95=7968547.04`、`cvar90=7981775.59`、`max_regret=0.010426`。
- **为什么会被评委抓**：独立同分布噪声会互相抵消，30% 的单元格波动在聚合目标上只剩 1%–2%；评委会说“你的稳健性来自平均，不是来自真实需求冲击”。而且 CVaR90 用 30 个样本的 top 3 估计，样本量偏小。
- **最小修复**：增加一个共同因子/区域 block 相关情景（例如全区共同乘子 lognormal σ=.15，再加 cell noise），报告“cell-level ±30%, aggregate p05–p95”；在正文写清“30 scenarios are independent cell-level draws; CVaR is a 30-draw estimate”，不要把“30 percent demand swing”当成整体需求变化。

## Minor

### N1. 数据台账把 `0.2396` 当成百分数，实际是 23.96%

- **问题**：`paper/main.tex:750` 写“P3 share of new mask outside mapped water (percent) & 0.2396”，但 `paper/numbers.tex:228` 的 `PthreeOutsideShare=24.0`，`p3_decompose.json` 的 `on_outside_share=0.2396` 是比例，不是百分数。
- **为什么会被评委抓**：同一张台账里 76.0 是百分数，0.2396 也是“percent”，数值差 100 倍；细心的评委会直接指出单位错误。
- **最小修复**：改为 `23.96`，或在表头写“share (fraction)”并保留 `0.2396`。

### N2. “stricter rule would halve the estimate”与 20-pixel 结果不符

- **问题**：`main.tex:430` 说更严格的 20-pixel 规则“would halve the estimate”；但 `p3_stats.json` 的 `clean_sensitivity` 是 clean5=15.64、clean20=10.54，相对 15.64 只下降 32.6%；只有相对 raw 20.62→10.54 才接近“halve”。
- **证据**：`paper/main.tex:430`；`results/p3_stats.json` 的 `clean_sensitivity`。
- **为什么会被评委抓**：同一段已有 15.64/10.54 两个数，评委一算就知道“halve”不是相对 15.64。
- **最小修复**：改成“the 20-pixel rule reduces the cleaned estimate from 15.64 to 10.54 km² (32.6%), or roughly halves the raw increment from 20.62 to 10.54 km²”。

### N3. `PfiveBonusBlind=11.94%` 的基准是 W0，不是 W1；正文“inflates total demand by 11.94%”需要注明基准

- **问题**：`p5_grade.json` 的 W3=1,145,412.9，相对 W0=1,023,218.6 为 +11.94%，相对 W1=1,031,736.6 为 +11.02%。论文 `main.tex:536-540` 说“area-blind grade term inflates total demand by 11.94%”，但没有写相对哪个基准。
- **证据**：`results/p5_grade.json:24-27`；`paper/main.tex:536-540`。
- **为什么会被评委抓**：同一段同时出现 `PfiveBonusBin=0.83%`（W1 vs W0）与 `PfiveBonusBlind=11.94%`，基准不写会让读者以为是相对 W1，数字对不上。
- **最小修复**：写明“relative to the no-flood-weight demand W0; relative to the published binary weight W1 it is 11.02%”。

## 距一等奖最缺的 3 件事

1. **一条统一、可追溯的主口径**：P3 先定 6.51 还是 15.64，再让 P4 的 1,906/1,442、P5 的 1,906/1,031,737 全部跟随同一口径；摘要、正文、建议信、结论、ledger 只允许一套主值，p40 与 p3_decompose 的冲突要在论文内裁决。当前是“多个模块各自报数”，不是一条决策链。
2. **把题面核心指标真正写进模型**：P4 必须显式出现新增淹没面积、淹没比例、洪涝强度、人口、关键设施；P5 的需求必须来自 P4 的暴露人口（或明确写出全域人口+洪水权重的替代口径，并承认不使用 P4 暴露结果）。现在 P4 的指数缺三项，P5 的需求是 103 万而不是 1,906，评委会认为“题面要求没有落地”。
3. **把预算、Pareto、鲁棒性统一到同一求解器和同一方案**：P5 的 budget 必须用 exact p-median 逐 P 求，不要用 greedy 曲线；Pareto 点数按实际 `alpha_sweep` 写；敏感性必须从 recommended exact/fair 方案重跑，而不是从 greedy 基准方案重跑；P4 的 20 情景区间要进摘要，P5 的 30 情景要加共同冲击并写清 CVaR 的 30 样本限制。这样 P5 才是“可执行的救援决策”，不是“优化结果展示”。

本次只读检查，未修改任何文件。
