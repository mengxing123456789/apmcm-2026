# A 题评审报告

评审对象：`solutions/A\paper\main.tex`（当前 523 行，mtime 2026-11-26 17:51）与 `main.pdf`（28 页；正文 23 页，附录 3 页）。数字抽查以 `results/*.json`、`tables/*.tex`、`code/*.py` 为准。以下行号均为当前 `main.tex` 行号。

## 0. 总体判断（档次 + 一句话理由 + 上一档差什么）

**档位：三等（偏下）。** 论文有完整的“识别—分级—迁移—暴露—选址”叙事、诚实的逐图 IoU 讨论和不错的写作，但存在一个把面积误差整体缩小 100 倍的量纲错误、P2 用同一分数造伪标签再分级、P3 没有回答“净增量”、P5 的需求人口与 P4 暴露人口不是同一口径，以及多处“写了但没跑”的敏感性声明；这些是评委会直接抓的事实问题。

**上一档差什么：** 从“成功参赛”到“三等”，只差修掉 F1（面积误差 100×）、F4（净增量）、F5（P5 需求口径）、F9（未运行的敏感性声明）和 F14/F15（页眉、重复参考文献、正文零引用）；从“三等”到“二等”，还要补 P1 的地表覆盖分层、P2 的独立真值/全场景分级、P5 的站点坐标表；从“二等”到“一等”，需要把 P2 真正落到 3,251.7 km² 研究区、把 P5 的欧氏距离换成路网距离并把洪水图 3.5× 的不确定性传进选址。

## 1. F 级（致命）

- [F1] 位置：P1 L216/L220、Table 9 L512/L518/L519、`tables/tab_p1.tex` ｜ 问题：面积相对误差把无量纲比值当成百分数，整体缩小 100 倍。`p1_area_estimator.json` 的 `hard_t0.60.area_rel_err_mean=76.695`、`calibrated_soft=63.361`、`area_rel_err_p90=3.3447`，按定义 `(Â−A)/A` 都是比值；若写成百分数应是 **7,669.5%、6,336.1%、334.5%**，论文却写 76.7%、63.4%、3.34%。`tab_p1.tex` 的 Area err. 2.391 同样是 239.1%，不是 2.391%。 ｜ 扣分理由：P1 的核心指标之一直接错两个数量级；评委按表复算会认为作者没有读懂自己的结果文件。 ｜ 改法：把表头改成 `ARE (×)` 并按比值报告，或统一乘 100 写成 7,669%/6,336%/334%；同时把“mean”换成“median |ARE|”（校准后约 2.08%，硬阈值 1.41%），并在表下注明“mean 被 58 个 <1% 稀疏 patch 拉高，median 才有代表性”。

- [F2] 位置：P2 L270、`tables/tab_p2.tex`、`results/p2_grading.json` ｜ 问题：P2 的四级面积不是研究区面积，而是 261 个验证 patch 的汇总；`p2_grading.json` 的 `n_patches=261`，`area_km2.none=1239.4928`，四级合计 115.985 km²，总计 1,355.48 km²，不是 3,251.7 km²。论文只写“four grade areas are 56.43/28.21/16.66/14.69 km²”，没有交代分母；也没有给出任务要求的“新增淹没面积占研究区总面积的比例”，`tab_p2.tex` 没有 proportion 列。 ｜ 扣分理由：P2 明确要求以“新增淹没面积及其占研究区总面积比例”为核心指标并给出面积/比例阈值，当前只给了 score 阈值（0.5/0.705/0.81/0.835），没有面积或比例阈值，属于题面某问没有按口径回答。 ｜ 改法：二选一——(a) 把 P2 重跑到 Hengzhou 全场景（当前 261 个 patch 合计只有 1,355.48 km²，占 3,251.7 km² 的 41.7%，所以**不能**用 patch 面积除以场景面积得到占比，必须全场景重跑），给出四级面积占场景的百分比，并加 proportion 列与面积阈值（如 <10、10–25、25–50、>50 km²）；(b) 若坚持 patch 级，把标题改成“validation-patch grade areas (total 1,355.48 km²)”，加一行“these are not study-area shares”，并补全场景分级图；不能继续用“four grade areas”暗示研究区。

- [F3] 位置：P2 L267、`code/03_p2_grading.py` L162-171 ｜ 问题：参考等级是伪标签。代码先算 `S_ref=p_mean*(0.4+0.6*T)`，再取 `S_ref>=0.5` 像素的 50/75/90 分位 `q`，用 `ref[S_ref>=q[0]]=2 ...` 造出“reference grades”；随后又在同一个 `S` 上用 DP 选阈值。也就是说，所谓“真值”和“预测分数”来自同一张概率图，DP 只是在恢复这条分数的分位切点，不是在与独立洪水强度对比。论文 L267 只写“reference grades are quantiles of the unpenalised score”，没有说这是伪标签。 ｜ 扣分理由：P2 的分级精度、代价矩阵和 CV 都建立在自己造的真值上，方法在该数据上不成立；`area_quantile_km2.extreme=0.676` 与 DP 的 14.69 km² 相差 21.7 倍，也说明分级边界对定义极不稳定。 ｜ 改法：把“reference grades”改成“pseudo-grades from the same score”，明确写出循环性；补一个独立验证——100 个手工标注 patch，或用 P3 的二值洪水掩膜 + HAND/地形独立定义强度等级，报告混淆矩阵；若做不到，删掉“cost-optimal”精度宣称，只保留“a reproducible partition of the score axis”。

- [F4] 位置：P3 L301、`results/p3_stats.json` ｜ 问题：题面要求“新增淹没面积、淹没面积净增量、新增比例”三个量，论文只给了新增 15.64 km² 和占场景 0.4808%，没有“净增量”。按同一份结果文件复算：16 July 水体 98.67 − 4 July 水体 84.60 = **14.07 km²**；而 15.64 + 84.60 − 98.67 = **1.57 km²**，说明有约 1.57 km² 的 4 July 水体在 16 July 消失，两期水掩膜不是嵌套的。论文既没有报 14.07，也没有解释 1.57。 ｜ 扣分理由：这是 P3 的必答项，且 15.64 与 14.07 的差会被评委当成算术矛盾；净增量缺失会让“新增比例”也用错分母。 ｜ 改法：在 L301 后加一句“Gross new area is 15.64 km²; net increase is 98.67−84.60=14.07 km² (0.433% of scene); 1.57 km² of 4 July water is absent on 16 July, so the two masks are non-nested.” 在摘要、建议信和 Table 9 同步加入 14.07/0.433%；并补一张 4 July/16 July/新增/消失的四色图。

- [F5] 位置：P5 L73、L344、`code/06_p5_opt.py` L88-91、`results/p5_opt.json` ｜ 问题：论文 L73 写“Problem 5 uses the exposed population as demand”，L344 写“300 demand points aggregated from the population raster”，但代码的需求权重是 `w = pop_cell * (1 + 2*clip(flood_cell,0,1))`，`dem_mask=pop>20`，即对**全域人口**按淹没面积比例最高放大 3 倍，不是 P4 的 1,906 暴露人口。`p5_opt.json` 的 `demand_total=1,031,737`，而 P4 暴露人口只有 1,906，相差 541 倍。 ｜ 扣分理由：P5 要求“识别与评估结果必须直接进入救援决策”，当前需求估计不是 P4 的暴露结果；P4 的 1,906 与 P5 的 1.03M 两个口径同时出现，评委无法判断选址到底服务谁。 ｜ 改法：二选一并全文统一——(a) 真的用 P4 的 1,906 暴露人口做需求（300 个点或逐格），把 `demand_total` 改成 1,906，重跑并更新覆盖/距离；(b) 若坚持“全域人口加权”，把 L73/L344/摘要改成“district population weighted by flood fraction”，加一张表列出 `demand_total=1,031,737`、其中暴露人口 1,906 的占比 0.18%，并说明为什么服务全域而不是只服务暴露人口；不能再写“uses the exposed population as demand”。

- [F6] 位置：L414、`code/05_p4_exposure.py` L101-128、`code/06_p5_opt.py` L88-91 ｜ 问题：L414 声称“the same probability field, its variance and its grade map feed the exposure and siting models”，但 P4 的 `intensity` 是 `drop=(vv0−vv1)/max(vv0)` 的像元级 VV 跌幅，不是 P2 的等级图；P5 的需求是 `pop*(1+2*flood)`，也没有 grade 变量。P2 的四级结果没有进入 P4/P5 的任何一行代码。 ｜ 扣分理由：这是全文“端到端链条”的核心卖点，但实际是断的；P2 因此成为孤岛，P5 也没有消费 P2 的不确定性。 ｜ 改法：要么真的把 `grade` 传下去——`I_c` 用面积加权的 P2 grade，P4 增加“各等级暴露人口/建筑”表，P5 的需求按 grade 加权；要么删掉 L414 的“grade map feed”表述，改成“P2 is a standalone classification; P4/P5 use the binary P3 mask and VV intensity”，并在 P2 小结明确“not used downstream”。

- [F7] 位置：P5 L371、L374、`results/p5_opt.json` `pareto` ｜ 问题：论文两次说 `f1` 与 `f2` “positively correlated”，但表里 exact 是 `f1=7.7489M, f2=8.038`，fair4 是 `f1=7.9336M, f2=7.790`：`f1` 增加 2.4% 时 `f2` 下降 3.1%，这是负相关/权衡，不是正相关。 ｜ 扣分理由：如果真“正相关”，最小化 f1 就会同时最小化 f2，Pareto 前沿没有存在理由；这句话直接否定了自己的双目标叙事。 ｜ 改法：把两处“positively correlated”改成“negatively correlated (a trade-off)”；把“naive weighted sum produces only three non-dominated points”改成“because the two objectives conflict, the weighted sum collapses to a few points”，并保留 5 个非支配点的表。

- [F8] 位置：P4 L345、`results/p4_exposure.json` ｜ 问题：论文写“616 of the 3,251 grid cells”，但 3,251.7 是 km²，不是格数；结果文件的 `grid=[59,56]`，总格数 3,304，`flooded_cells=616`。616/3,304=18.64%，不是 616/3,251=18.95%。 ｜ 扣分理由：把面积当格数是明显的事实错误；P4 的“淹没格比例”因此不可复现。 ｜ 改法：改成“616 of the 3,304 1-km cells (18.6%); the 3,251.7 km² scene is covered by a 59×56 grid whose edge cells are partially outside”，并在 `tab_p4.tex` 增加 `total cells=3,304` 一行。

- [F9] 位置：P4 L316、L342、Sensitivity L410-411、`results/p4_exposure.json`、`code/05_p4_exposure.py` ｜ 问题：论文声称跑了三个不存在的敏感性实验：L316“1.5 percent annual growth sensitivity was run”，L342“equal weights changes top-ten ranking by at most two positions”，L410-411“Problem 4 varies the exposure weights”。但 `p4_exposure.json` 没有 `weight_sensitivity` 字段，`05_p4_exposure.py` 只有 `GROWTH=0.003` 的人口年增长常数，没有 growth/weight 敏感性代码或结果；`MODELING_REPORT.md` L156 还声称该字段存在。 ｜ 扣分理由：这是“写了但没跑”的编造性声明，比缺实验更严重；评委只要打开 JSON 就能发现。 ｜ 改法：删掉这三句，或真的补跑：加 `weight_sensitivity`（至少 4 组权重：0.4/0.3/0.15/0.15、等权、人口优先、建筑优先）并报告 top-10 重合数；加 1.5% 增长率的情景表；把 `MODELING_REPORT` 的字段声明同步修正。

- [F10] 位置：P1 L172、`tables/tab_p1.tex`、`figures/fig08_p1_metrics.pdf` ｜ 问题：L172 说“Per-image IoU, precision, recall, F1, area relative error and its median and 90th percentile ... are also reported”，但 `tab_p1.tex` 只有 Params/Seeds/Agg IoU/Mean IoU/Area err./Bias 六列，没有 precision/recall/F1，也没有 median/p90；`fig08` 的图注只写“Aggregated IoU, mean per-image IoU and area relative error”。这些指标只在 `eval_table.json` 里，正文没有表。 ｜ 扣分理由：声称报告但没报告，属于可复现性缺陷；P1 的 FP/FN 论证（L226）因此没有数字支撑。 ｜ 改法：在 `tab_p1.tex` 增加 Precision/Recall/F1 三列，另加一张 `tab_p1_area.tex` 列 median/p90 ARE；或把 L172 改成“archived in `eval_table.json` and summarized in Fig. 8”，并把 Fig. 8 的 caption 改成实际画了什么。

- [F11] 位置：P5 L400、`tables/tab_p5.tex` ｜ 问题：建议信写“ten forward supply sites at the locations listed in Table~\ref{tab:p5}”，但 `tab_p5.tex` 只有 Model/Total distance/Worst-zone distance/Coverage/Min coverage/Max regret 六列，没有任何站点坐标；`p5_opt.json` 里有 `recommended.sites` 和 `lon/lat` 十组，正文没有落表。 ｜ 扣分理由：应急建议信不给坐标，等于不可执行；这是 P5 从“模型”到“决策”的最后一公里。 ｜ 改法：新增 10 行表：`site, lon, lat, zone, population served, distance to nearest demand`，或加一张站点地图；把信里的“Table~\ref{tab:p5}”改成新表标签；同时在表注写明坐标系 EPSG:4326。

- [F12] 位置：P1 全章（L139-240）、`code/01_p1_train.py`、全项目检索 ｜ 问题：题面 P1 明确要求“Analyze how false positives and false negatives under different land-cover conditions affect the estimation of newly inundated area, and investigate the key factors”，但论文只按“正例率”分了五个桶（L206-209），没有任何地表覆盖分层；全项目检索 `land.?cover|WorldCover|forest|urban|crop|agricultur` 在 code 里只命中 `09_figures_p1p2.py:192` 的 “crop” 注释，正文只有 agricultural/urban 的定性词。 ｜ 扣分理由：P1 的一个明确子问题没有回答；正例率不是地表覆盖，不能替代。 ｜ 改法：用 ESA WorldCover 或 OSM 土地覆盖把 261 个 patch 分层（urban/cropland/vegetation/water），每层报 FP 率、FN 率、ARE 中位数；加一张 `tab_p1_landcover.tex`；若数据不可得，用 NDVI/VV 纹理做代理并明确写“land-cover proxy, not a true layer”，但仍要给出分层结果。

- [F13] 位置：P2 L282 ｜ 问题：论文写“the latter is four to seven times higher”，但 `p2_grading.json` 的 `mean_flip_all=0.03891`、`mean_flip_flood=0.39276`，比值是 **10.1 倍**，不是 4–7 倍。 ｜ 扣分理由：直接的数字错误，且是 P2 不确定性论证的关键句。 ｜ 改法：改成“about ten times higher (10.1×)”，或如果“4–7×”指某个 grade 的局部比值，就把分子分母写清楚并给该 grade 的数值。

- [F14] 位置：L19、PDF 第 1 页与每页页眉 ｜ 问题：`\renewcommand{\team}{Team Aapmcm00000000}` 让每页页眉变成 `Team Aapmcm00000000`，队号前多一个 `A`；官方规范要求 `Team apmcm00000000`。第 1 页字段写的是 `Team Number:`，规范要求 `Team Control Number:`。 ｜ 扣分理由：格式违规，属于“会掉档”的硬伤；评委第一页就能看到。 ｜ 改法：把 L19 改成 `\renewcommand{\team}{Team apmcm00000000}`（或删掉自定义 `\team`，用模板默认）；第 1 页把 `Team Number:` 改成 `Team Control Number:`；重编译后用 `pdftotext` 检查每页页眉。

- [F15] 位置：L423、L424-437、PDF 第 24 页 ｜ 问题：`main.tex` 先写 `\section{References}`，再 `\begin{thebibliography}`，模板又自动生成一个 References 标题，PDF 出现连续 `XII. References` 与 `XIII. References` 两个标题；12 条 `\bibitem` 在正文中没有一条 `\cite`，引用与正文完全脱节。 ｜ 扣分理由：格式上重复标题；内容上“参考文献 ≥10 且正文按引用次序”不成立，12 条文献等于装饰。 ｜ 改法：删掉 L423 的 `\section{References}`，只保留 `thebibliography`（或改用 `\bibliography`）；在 Introduction/Related Work/Method 首次提到 U-Net、Transformer、MC dropout、p-median、GHSL、WorldPop 等处插入 `\cite{ref2}`…`\cite{ref12}`，确保 12 条都被引用且按顺序出现。

## 2. J 级（严重）

- [J1] 位置：P1 L142、`code/01_p1_train.py` L42-48 ｜ 问题：论文写“four-stage convolutional pyramid with widths 24, 48, 96, 192 and 256”，四 stage 却列五个宽度；代码实际是 `e1-e5` 五级编码器。 ｜ 扣分理由：架构描述与代码不一致，复现者会搭错。 ｜ 改法：改成“five-stage encoder with widths 24/48/96/192/256”或“four downsampling stages and five feature levels”；同步改 `MODELING_REPORT.md` L48。

- [J2] 位置：P1 `tab_p1.tex`、L195、L207 ｜ 问题：主表只报 mean ARE 和 total bias，没有 median、p90、绝对面积误差（km²）；而 P1 要求“estimation error of newly inundated area, relative area error, spatial overlap”三项并重。现在 median/p90 只在 bucket 表和正文散句里，读者无法从主表判断尾部。 ｜ 扣分理由：主结果表没有把题面要求的三类指标并列，评委需要翻三处才能拼出结论。 ｜ 改法：把 `tab_p1.tex` 扩成 9 列：Agg IoU、Mean IoU、median ARE、p90 ARE、MAE km²、total bias、Brier、Params、Seeds；把 bucket 表保留为分解。

- [J3] 位置：P1 L207、L216、L220 ｜ 问题：mean ARE 2.35 vs 1.63 被当作模型比较，但这个 mean 由 58 个 <1% 水 patch 主导；论文自己说“a handful of such tiles can move the mean by an order of magnitude”，却仍在主表/正文用 mean 做结论。ensemble 的 mean ARE 2.35 反而比 best single 1.63 差，说明 mean 不是可靠排序指标。 ｜ 扣分理由：口径与结论冲突；读者会问“ensemble 到底改善了没有”。 ｜ 改法：把 median |ARE| 和 WMAPE 作为 headline；mean 只放在“被稀疏 patch 主导”的脚注；明确写“ensemble improves aggregate IoU and WMAPE but worsens mean ARE because of sparse tiles”，不要暗示全面改善。

- [J4] 位置：P1 L226 ｜ 问题：L226 称 cross-attention “reduces false positives relative to SAR-only without a large recall loss”，但正文没有 precision/recall 表；`p1_metrics` 显示 cross 三个 seed 的 recall 是 .9147/.8778/.9314，均值 .9080，early 是 .9241，SAR 是 .9162，cross 的 recall 实际低于两者。 ｜ 扣分理由：定性结论与可用数字相反/至少不支撑；FP 减少没有 precision 数字。 ｜ 改法：加 precision/recall 表，并把句子改成“cross-attention raises precision relative to SAR-only (0.8978 vs 0.5993 on seed 2026) at a small recall cost (0.9147 vs 0.9162), but not relative to early fusion (0.9241)”；如果不想承认 recall 下降，就删掉“without a large recall loss”。

- [J5] 位置：P1 L175 ｜ 问题：用 3 个 seed 做 Welch 检验，报“p>0.28”，并据此说三融合“statistically indistinguishable”。n=3 的 Welch 检验几乎没有功效，p>0.28 不能证明等价；而且 SAR/optical 只有 1 个 seed，无法与 3-seed 融合模型做同等比较。 ｜ 扣分理由：统计推断过度；评委可质疑“不显著”只是样本太小。 ｜ 改法：报告每个架构的 seed 范围/均值±SD（已有），加 bootstrap 95% CI；把“statistically indistinguishable”改成“differences are smaller than seed-to-seed variation (range 0.008–0.022)”；不要用 p 值做等价性结论。

- [J6] 位置：P1 L211-226、`p1_ensemble.json`/`p1_adaptive.json` ｜ 问题：ensemble 的 9 个成员、floor 0–0.5、global threshold 0.55、hysteresis 0.5/0.8、adaptive 规则全部在同一个 261-patch 验证集上选择并报告；没有嵌套验证或独立校准集，决策规则的 IoU 0.8413 是乐观的。 ｜ 扣分理由：P1 的方法选择与评估共用同一批数据，0.8413 不能作为泛化估计。 ｜ 改法：在 739 个训练块内再分 train/calibration，或对 261 个 patch 做 5-fold 交叉验证选规则、留一折报告；至少加一句“rules selected on the same 261 patches; the 0.8413 is an in-sample selection score”。

- [J7] 位置：P2 L258-261、`code/03_p2_grading.py` L76-83 ｜ 问题：代价公式 `C(a,k)=w_under(a)|a−k|²` 只对“低估”加权；按此式，truth=general(a=1)、pred=extreme(k=4) 时 `w_under(1)=0`，代价应为 0，但正文说反向是 9。代码实际用 `C[assigned,reference]=d²*(w_under[reference] if assigned<reference else 1.0)`，即高估时乘 1.0，所以矩阵 C[4,1]=9 是对的；公式漏了 else 分支。 ｜ 扣分理由：公式与代码/文字不一致，复现者按公式会得到 0，代价矩阵无法重建。 ｜ 改法：把公式改成 `C(a,k)=[w_under(a) if k<a else 1]·|a−k|²`（a=reference, k=predicted），或写成 `w(a,k)=w_under(a) 1{k<a}+1{k≥a}`；在公式下注明“over-estimation uses unit weight”。

- [J8] 位置：P2 `tab_p2.tex`、L270 ｜ 问题：表里只有四级面积/CV/p05/p95/P(disappear)，没有 `none` 类、总面积、各级占比；读者看不出 1,239.49 km²（91.4%）是 none，也看不出四级合计 115.99 km² 与 1,355.48 km² 的关系。 ｜ 扣分理由：分级表不完整，P2 的“面积”无法与 P3 的 15.64/3,251.7 对接。 ｜ 改法：加 `none` 行、`total` 行、`share of patch area` 列；表注写“261 validation patches, total 1,355.48 km²; not the 3,251.7 km² study area”。

- [J9] 位置：P3 L310-311、`p3_stats.json` ｜ 问题：论文把“defensible range”定为 6.51–22.99 km²，但 `p3_stats` 还有 zero 规则 42.09 km²、lowq 规则 27.93 km²；这两个都高于上界 22.99，却被排除在“defensible”之外，正文没有说明为什么。 ｜ 扣分理由：区间选择看起来是挑对自己有利的端点；评委可质疑“42.09 为什么不可辩护”。 ｜ 改法：加一段“we exclude the zero-threshold rule (42.09) because it classifies wet soil as water; lowq (27.93) is excluded because it retains 30% more speckle”，或把区间扩到 6.51–42.09 并说明上限；不能只写“defensible”不给判据。

- [J10] 位置：P3 L295、`p3_stats.calibration` ｜ 问题：F1 在 t=0.18 与 t=0.19 都是 0.7307，是一个平台；论文只报 t*=0.18，没有给 F1 的置信区间或阈值平台宽度。 ｜ 扣分理由：阈值选择看起来精确到 0.01，实际是平的；P3 的“calibrated”说服力被高估。 ｜ 改法：加一句“F1 is flat at 0.7307 over t=0.18–0.19; we take the lower edge to avoid over-reading”，并用 bootstrap 给 F1 的 95% CI（按像素/按 patch 均可）。

- [J11] 位置：P4 L338、`code/05_p4_exposure.py` L101-107 ｜ 问题：正文写 `I_c=max(0,1−median VVpost/median VVpre)`，代码是 `drop=(vv0−vv1)/max(vv0,1e-3)`，再对淹没像元取均值；一个是“中位数之比”，一个是“像元相对跌幅的均值”，两者不等价。 ｜ 扣分理由：P4 的 intensity 无法从正文复现，`mean_intensity=0.74` 的来源不清。 ｜ 改法：把正文改成代码实际公式 `I_c=mean_{(i∈flood)} max(0,(VV_pre−VV_post)/VV_pre)`；或改代码用 median ratio 并重跑；二者选一，不能并存。

- [J12] 位置：P4 L338、`code/05_p4_exposure.py` L120-128 ｜ 问题：正文说“tilde denotes min–max normalisation”，代码 `rank()` 用的是 `argsort(argsort(v))/(n−1)` 百分位秩，而且只在 `flood_area>0` 的 616 个格内排名；`E_c` 是“淹没格内相对排名”，不是全域 min–max。 ｜ 扣分理由：归一化口径与正文不符；权重 0.40/0.30/0.15/0.15 也没有敏感性。 ｜ 改法：把正文改成“percentile rank among flooded cells”；补 `weight_sensitivity`（等权、人口优先、建筑优先、道路优先）并报告 top-10 格重合数；如果不想补，删掉 L342 的“equal weights”声明。

- [J13] 位置：P4 L326-345 ｜ 问题：P4 要求“population, buildings, roads, hospitals, shelters, terrain”，论文用了人口/建筑/道路/医院/避难所，但没有用 terrain；P2 的 slope/relief 只用于分级，P4 的 `E_c` 没有地形项。 ｜ 扣分理由：P4 的数据清单缺一项，且地形是洪水暴露的重要解释变量。 ｜ 改法：在 P4 加 `slope`/`elevation` 层（可从 P2 的 DEM 直接聚合到 1 km），把 `E_c` 扩成五项或至少做“低洼格 vs 高地格”的暴露对比；若数据不可得，明确写“terrain omitted because …”，不要静默跳过。

- [J14] 位置：P5 L359、`p5_opt.json.efficiency_curve` ｜ 问题：P=10 没有论证；`efficiency_curve` 显示 P=12 的 total 7.5059M、P=15 6.6604M、P=20 5.7639M，均优于 P=10 的 8.2618M，说明“10 个站点”不是效率最优，也不是资源约束推出来的。 ｜ 扣分理由：P5 的资源约束没有定义；读者会问“为什么不是 12 或 15 个”。 ｜ 改法：加一张 `P vs total distance vs cost` 曲线，给出每站点年运营成本或预算上限，明确“10 is the budget-feasible point”；若没有成本数据，至少写“P=10 chosen for comparability with the county’s ten existing warehouses”，并给来源。

- [J15] 位置：P5 L344、L359、`p5_opt.json.settings` ｜ 问题：300 个 KMeans 需求点、4 个象限、10 km 覆盖半径、1.3 绕行系数都是固定值，没有敏感性；需求点聚合会抹平散居村落，4 个象限是任意分区。 ｜ 扣分理由：P5 的结论对这些超参数是否稳定没有证据。 ｜ 改法：至少做三组：K=100/300/500、半径 5/10/15 km、circuity 1.2/1.3/1.5；报 total distance 和 worst-zone distance 的变化范围；把 4 象限改成“4 个行政片区”并给来源。

- [J16] 位置：P5 L385-392、`p5_opt.json` ｜ 问题：鲁棒性只扰动需求（30 个 lognormal 情景），没有把 P3 的 3.5× 洪水面积不确定性传进选址；论文在 L392 把这件事推给“operational phase”。 ｜ 扣分理由：P5 的卖点是“robust”，但最大的不确定性（淹没范围 6.51–22.99）没有进入模型；这与 P2/P3 的 uncertainty 叙事不一致。 ｜ 改法：加一组“flood upper bound 22.99 km²”情景：重算暴露人口/候选格，重跑 p-median，报站点迁移数和 total distance 变化；至少给一个“upper-bound site set”表。

- [J17] 位置：P5 L371-374、`p5_opt.json.alpha_sweep` ｜ 问题：`alpha_sweep` 11 个点全部 `nondominated:false`，但正文说“naive weighted sum produces only three non-dominated points”，最终 5 个点来自“fairness swap”；swap 的接受规则只用一句“reduce f2 per unit f1 increase”描述，没有伪代码/参数，无法复现。 ｜ 扣分理由：Pareto 前沿的生成过程不透明；5 个点看起来是调出来的。 ｜ 改法：加 10 行伪代码：初始 exact、邻域单点交换、接受条件 `Δf2/Δf1 < −ε`、去重、非支配过滤；给 `ε` 和最大迭代数；把 alpha_sweep 的 11 个点放进附录表，标明全部被支配。

- [J18] 位置：P1 L216、`tab_p1_ens.tex` ｜ 问题：ensemble 的 mean ARE 2.35 比 best single 1.63 差，但正文把它写成“ensemble improves the aggregate error as well as the aggregate IoU”，只在括号里提 mean 更差；读者会误以为全面改善。 ｜ 扣分理由：结论超出证据；mean 和 WMAPE 给出相反排序，必须明说。 ｜ 改法：改成“the ensemble improves aggregate IoU (0.8370 vs 0.8312) and WMAPE (0.0793 vs 0.0818), but worsens mean ARE (2.35 vs 1.63) because of the sparse tail; we therefore recommend WMAPE/median for model selection”。

- [J19] 位置：摘要 L27-39 ｜ 问题：摘要没有逐问报数到 2025 一等奖的水平：P1 只报 cross 0.8187、SAR 0.5681、optical 0.3642，没有报 early 0.8265/concat 0.8268，也没有报 area error；P2 只报阈值和 CV，没有报四级面积/占比；P4 没有报医院/避难所；P5 没有报站点数/最差区覆盖。 ｜ 扣分理由：2025 四篇一等奖摘要都是逐问给具体数字；当前摘要读起来像“方法介绍”，不像“结果摘要”。 ｜ 改法：按 `Problem 1: ... 0.8265/0.8268/0.8187, mean IoU 0.5471/0.5409, median ARE 1.4–2.1%`、`Problem 2: ... 56.43/28.21/16.66/14.69 km², CV 0.199–0.860`、`Problem 4: ... 1,906/17,780 m²/0.05 km, 2 hospitals outside`、`Problem 5: ... 10 sites, 7.749/7.799M, 7.90 km, 72.9%` 重写；控制 300–400 词。

- [J20] 位置：P4 L329 ｜ 问题：论文写“two hospitals fall inside the Hengzhou bounding box”，但两家医院坐标 109.29987/22.41043、109.28349/22.42499 都在场景南界 22.4536°N 之外；它们落在 OSM 查询框（22.40–23.00）内，但不在 3,251.7 km² 场景内。 ｜ 扣分理由：`bbox` 与 `scene` 混用；读者会以为医院在淹没区附近。 ｜ 改法：改成“two hospitals fall inside the OSM query box but outside the 3,251.7 km² scene; neither is in the inundation”，并在 `tab_p4.tex` 加一行“hospitals in scene = 0”。

- [J21] 位置：P1 L197、`fig09_p1_qualitative` 图注 ｜ 问题：正文说稀疏 patch“reference water covers about 1.2 percent”，但图注四例的水占比是 0.69、0.45、0.15、0.02（即 0.02–0.69%），没有 1.2%；如果 1.2% 是四例均值，也不是 1.2。 ｜ 扣分理由：文字与图注数字不一致，属于可核对的硬伤。 ｜ 改法：把正文改成“the four shown patches span 0.02–0.69% water”，或把“about 1.2 percent”改成“about 0.3 percent (mean of the four)”并给计算式；不要保留两个不同数。

- [J22] 位置：P1 `tab_p1.tex`、Table 9 L465 ｜ 问题：`tab_p1.tex` 的 Area err. 没有单位；Table 9 L465 写“mean area error 2.286”也没有单位，而 L512/L518/L519 又写“percent”。同一张表里 2.286、2.00、63.4 三个数，前两个是比值、后两个被标成 percent，口径混乱。 ｜ 扣分理由：读者无法判断 2.286 是 2.286% 还是 228.6%。 ｜ 改法：全表统一加单位列：`ARE (×)` 或 `ARE (%)`；2.286 写成 228.6%（若按比值）或 2.286%（若已乘 100）；与 F1 一起改。

## 3. K 级（中等）

- [K1] 位置：P1 L216、`numbers.tex` `\PoneEnsGain` ｜ 问题：`0.8370−0.8312=0.0058`，即 0.58 个百分点，论文写 0.57；差 0.01 pp，属舍入/取 seed 不一致。 ｜ 扣分理由：小数字不一致，评委会觉得表没有对齐。 ｜ 改法：统一用 `0.8370−0.8312=0.0058` 写 0.58 pp，或把 best single 精确值写出来再算。

- [K2] 位置：P1 L218、`numbers.tex` `\PoneAdaptGain` ｜ 问题：`0.83890−0.83878=0.00012`，即 0.012 个百分点；论文写“only 0.12 thousandths of a point”，单位非标准、且把 0.012 pp 说成 0.12 千分点，读者无法判断量级。 ｜ 扣分理由：读者不知道 0.12 是 pp、千分点还是比值。 ｜ 改法：写“0.0001 (0.01 pp) above the global rule”，并删掉“thousandths”这种非标准单位。

- [K3] 位置：P3 L295 ｜ 问题：OSM 永久水体 125.51 km²，而 4 July 基线水体 84.60 km²；两者差 40.91 km²，正文没有解释（OSM 含坑塘/季节性水体/不同年份）。 ｜ 扣分理由：读者会怀疑阈值校准的“永久水”与“4 July 水”不是同一对象。 ｜ 改法：加一句“OSM includes ponds and seasonal water; the 40.9 km² difference is expected and is why we calibrate the boundary, not the area”。

- [K4] 位置：P4 L345、`results/p4_grid.csv` ｜ 问题：道路暴露 0.05 km 来自 616 个淹没格中唯一一个 `road_km=0.0469` 的格（cell 2815, 109.39292/22.88014）；正文没有说明“只有一个格有路”，读者会以为道路网络普遍受影响。 ｜ 扣分理由：0.05 km 这个数看起来像“道路几乎没暴露”，但没有解释，容易被误读。 ｜ 改法：加一句“only one of the 616 flooded cells contains an OSM road segment (46.9 m); OSM road completeness in rural Hengzhou is the limiting factor”。

- [K5] 位置：P5 L400 ｜ 问题：信里写“serves 72.9 percent of the population within 10 km”，但 `coverage=0.7293` 是需求加权覆盖（`demand_total=1,031,737`），不是“人口”字面；如果按 1,906 暴露人口算，覆盖率会不同。 ｜ 扣分理由：口径不清；与 F5 叠加会误导。 ｜ 改法：写“serves 72.9% of the weighted demand (district population × flood factor) within 10 km”，并给暴露人口的覆盖率（若可算）。

- [K6] 位置：P5 L400 ｜ 问题：信里说“pre-positioning ... at the three sites closest to the river corridor”，但 `tab_p5.tex`/正文没有给站点到河道的距离排序，读者无法知道哪三个。 ｜ 扣分理由：建议信的具体动作无法执行。 ｜ 改法：加一列 `distance_to_river_km` 或在图中标出三个河岸站点；否则删掉“three sites”改为“the sites nearest the central corridor”。

- [K7] 位置：References L425 ｜ 问题：`ref1` Weiss 2020 没有页码/文章号；`ref7` Maybeck 1979 是书但未给出版社地址以外的版本信息；12 条中多条格式不统一。 ｜ 扣分理由：参考文献格式扣印象分。 ｜ 改法：按 GB/T 7714 或 IEEE 统一补页码/DOI/出版地；至少给 `ref1` 补 volume/article number。

- [K8] 位置：`results/check_paper.json` 与当前 PDF ｜ 问题：`check_paper.json` 仍写 pages 27/body 22，当前 PDF 是 28 页/body 23；这是内部台账过期，不是论文正文，但会被后续 gate 误用。 ｜ 扣分理由：交付前自检数据不一致。 ｜ 改法：重跑 `check_paper`/`gates`，把 `pages=28, body_pages=23` 写回；在 `review` 里注明以 PDF 实测为准。

- [K9] 位置：Sensitivity L410-411 ｜ 问题：说“Problem 1 varies the architecture, seed and augmentation”，但 P1 实际只做了 TTA（test-time augmentation），没有训练期 augmentation 的消融；这句把 TTA 当成 augmentation 敏感性。 ｜ 扣分理由：术语混用，读者会以为跑了 augmentation 消融。 ｜ 改法：改成“Problem 1 varies architecture and seed; test-time augmentation is reported as a negative result”，不要写“varies augmentation”。

- [K10] 位置：P2 L270、`tab_p2.tex` ｜ 问题：`PtwoTone=0.5000` 等四个阈值写到小数点后四位，但分数是概率，0.5000 的有效数字过多；同时 grade 名称 `relatively strong` 与表头缩写 `Rel.` 不统一。 ｜ 扣分理由：精度暗示过强，术语不统一。 ｜ 改法：写 0.50/0.705/0.81/0.835（按有效数字），表头统一用 `General / Relatively strong / Strong / Extremely strong`。

## 4. Z 级（增强）

- [Z1] 位置：P1 L206-209 ｜ 问题：目前只有正例率分桶，没有地表覆盖分层。 ｜ 改法：用 ESA WorldCover 10 m 或 OSM 土地覆盖把 261 patch 分成 urban/cropland/vegetation/water 四层，每层给 FP/FN/ARE 中位数，补 `tab_p1_landcover.tex`；这会直接回应 P1 的“different land-cover conditions”。

- [Z2] 位置：P1 `tab_p1.tex` ｜ 问题：缺绝对面积误差（km²）和 median/p90。 ｜ 改法：加 `MAE_km2`、`median |ARE|`、`p90 |ARE|` 三列；对 58 个稀疏 patch 单独给一行，形成“主表 + 稀疏表”两级证据。

- [Z3] 位置：P1 L211-226 ｜ 问题：决策规则在同一验证集上选、同一验证集上报。 ｜ 改法：在 739 个训练块内做 5-fold 选规则，261 个验证块只评估一次；或把 261 块分 calibration/test 两半，报 test 的 IoU/ARE。

- [Z4] 位置：P2 L267 ｜ 问题：参考等级是伪标签。 ｜ 改法：请 2–3 名标注者对 100 个 patch 按“无/一般/较强/强/极强”独立标注，算 Cohen's kappa；或用 HAND + 淹没深度独立定义等级，和 DP 结果做混淆矩阵。

- [Z5] 位置：P3 L301 ｜ 问题：没有净增量和“消失水体”。 ｜ 改法：加一张四色图（4 July 水、16 July 水、新增、消失）和一张表：gross new 15.64、lost 1.57、net 14.07、gross share 0.481%、net share 0.433%。

- [Z6] 位置：P4 L338-342 ｜ 问题：权重和归一化没有敏感性。 ｜ 改法：补 4 组权重（等权、人口优先、建筑优先、道路优先）× 2 种归一化（min–max、percentile rank），报 top-10 格重合数和 `E_c` 排名变化；这会直接支撑“composite index”的合理性。

- [Z7] 位置：P5 L400 ｜ 问题：站点只有指标没有坐标/地图。 ｜ 改法：加 10 行站点表（lon/lat/zone/pop served/distance）和一张 Hengzhou 底图上的站点图；如果可能，用 OSM 路网最短路替换欧氏×1.3，至少给“路网距离 vs 欧氏距离”的相关系数。

- [Z8] 位置：P5 L385-392 ｜ 问题：鲁棒性只扰动需求。 ｜ 改法：把 P3 的 6.51/15.64/22.99 三个洪水情景分别生成暴露人口和候选格，重跑 P=10，报站点迁移数和 total distance 区间；这会真正把 P3 的不确定性传进 P5。

- [Z9] 位置：摘要 L27-39 ｜ 问题：P1 未报 early/concat 和面积误差，P2 未报四级面积/占比，P4 未报医院/避难所，P5 未报站点数/最差区覆盖。 ｜ 改法：按 `Problem 1: ...` 到 `Problem 5: ...` 逐段报数，每段 2–3 个数字；参考 2025 A 题一等奖摘要的“逐问报数”写法，控制在 300–400 词。

- [Z10] 位置：P1/P2/P3 图 ｜ 问题：图多为点估计，没有不确定性带。 ｜ 改法：在 P1 的 IoU/ARE 图加 seed 范围，在 P2 的 grade area 图加 p05–p95，在 P3 的阈值曲线加 bootstrap 带；让“uncertainty”在图上可见，而不是只在表里。

- [Z11] 位置：Appendix L444-523 ｜ 问题：只列了两段代码前 35–40 行，无法复现完整流程。 ｜ 改法：给一个 `run_all.sh`/`run_all.ps1` 和 `requirements.txt`，列出从 `data/` 到 `results/` 的命令顺序；在附录写“one command reproduces Tables 1–9”。

- [Z12] 位置：P4 L329 ｜ 问题：医院/避难所数据只有“OSM 查询”一句，没有查询日期、覆盖完整性。 ｜ 改法：补“OSM extract date 2026-07-20; hospitals can be cross-checked against the county health bureau; shelters are under-tagged”,并给一个“if two hospitals are just outside the scene, exposure is unchanged”的敏感性句。

## 5. 数字对账表（正文值 / 结果文件值 / 是否一致）

| 正文声明（行号） | 正文值 | 结果文件值 | 是否一致 |
|---|---|---|---|
| P1 early7 聚合 IoU（L175） | 0.8265 | `eval_table.json` 0.82655（3 seed 均值） | 一致（舍入） |
| P1 dual_concat 聚合 IoU（L175） | 0.8268 | 0.82682 | 一致 |
| P1 dual_cross 聚合 IoU（L175） | 0.8187 | 0.81870 | 一致 |
| P1 SAR-only（L193） | 0.5681 | 0.568144 | 一致 |
| P1 optical-only（L193） | 0.3642 | 0.364215 | 一致 |
| P1 cross mean IoU（L195） | 0.5409 | 0.54093 | 一致 |
| P1 cross Brier（L218） | 0.0227 | 0.02274 | 一致 |
| P1 mean ARE（L216/L220） | 2.35 / 1.63 | 2.3489 / 1.631（比值） | **不一致（若按百分数；实际 235%/163%）** |
| P1 hard ARE（L220） | 76.7% | 76.695（比值 = 7,669.5%） | **不一致（100×）** |
| P1 calibrated ARE（L220） | 63.4% | 63.361（比值 = 6,336.1%） | **不一致（100×）** |
| P1 calibrated p90 ARE（L220） | 3.34% | 3.3447（比值 = 334.5%） | **不一致（100×）** |
| P2 阈值（L270） | 0.5/0.705/0.81/0.835 | 0.5/0.705/0.81/0.835 | 一致 |
| P2 四级面积（L270） | 56.43/28.21/16.66/14.69 | 56.4274/28.2083/16.6591/14.6902 | 一致（但分母是 1,355.48，不是 3,251.7） |
| P2 CV（L282） | 0.199→0.860 | 0.19886→0.85999 | 一致 |
| P2 flip（L282） | 3.89% / 39.28% | 0.03891 / 0.39276 | 一致 |
| P3 新增面积（L301） | 15.64 | 15.64 | 一致 |
| P3 4 July / 16 July 水体（L301） | 84.60 / 98.67 | 84.60 / 98.67 | 一致 |
| P3 净增量（题面要求） | 未报 | 98.67−84.60=14.07；另有 1.57 km² 消失 | **缺失/不一致** |
| P4 淹没格（L345） | 616 of 3,251 | 616 / 3,304 格 | **不一致（分母）** |
| P4 暴露人口/建筑/道路（L345） | 1,906 / 17,780 / 0.05 | 1,906 / 17,780 / 0.05 | 一致 |
| P4 密度 121.9/315.2/0.387（L345） | 121.9 / 315.2 / 0.387 | 121.9 / 315.2 / 0.387 | 一致 |
| P5 exact（L359） | 7.749M / 8.04 / 0.7318 | 7,748,905.8 / 8.038 / 0.73177 | 一致 |
| P5 recommended（L374） | 7.799M / 7.90 / 0.7293 | 7,798,640.6 / 7.896 / 0.72934 | 一致 |
| P5 max regret（L390） | 1.04% | 0.01043 | 一致 |
| P5 需求人口（L73/L344） | 1,906（文字） | `demand_total=1,031,737`；权重 `pop*(1+2*flood)` | **不一致（541×）** |
| 正文页数/总页数 | 23 页正文 / 28 页 PDF | `check_paper` 旧值 22/27；PDF 实测 23/28 | 正文一致；内部台账过期 |
| 参考文献数 | 12 条 | `thebibliography` 12 条；正文 `\cite` 0 次 | 数量一致，**引用不一致** |

## 6. 逐问完成度打分（P1–P5，每问 1–5 分 + 一句理由）

| 问 | 分数 | 一句理由 |
|---|---:|---|
| P1 | **3/5** | 架构、空间块划分、逐图 IoU 的诚实讨论是亮点；但面积误差整体错 100×，没有地表覆盖 FP/FN 分析，主表缺 median/p90/绝对误差，precision/recall 只在 JSON 里。 |
| P2 | **2/5** | DP + 非对称代价 + MC 的框架完整，极重级 p05=0/消失概率也写了；但分级在 261 个 patch 上做，参考等级是同一分数的伪标签，阈值是 score 不是面积/比例，四级结果没有进入 P4/P5。 |
| P3 | **3/5** | 迁移链、辐射一致性检查、OSM 校准和 6.51–22.99 区间都做得不错；但题面要求的“净增量”缺失，1.57 km² 消失水体没有解释，区间排除了 42.09/27.93 却未说明理由。 |
| P4 | **3/5** | 数据层、1 km 网格、密度比 0.387 和医院/避难所的 limitation 写得诚实；但 616/3,251 的分母错，intensity 公式与代码不一致，没有地形，权重/归一化没有敏感性。 |
| P5 | **2/5** | p-median、5 点 Pareto、30 情景鲁棒性和 1.04% regret 是完整的一套；但需求人口不是 P4 的 1,906 而是 1.03M 全域人口，f1/f2 符号说反，站点坐标没给，洪水图不确定性没进选址。 |

**一句话结论：** 这是一篇“有想法、有工作量、但关键数字和链条没对齐”的稿子；把 F1/F4/F5/F9/F14/F15 当作提交前必须修的六件事，先保三等，再用 Z1/Z4/Z7/Z8 冲二等。
