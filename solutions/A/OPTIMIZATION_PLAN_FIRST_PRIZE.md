# APMCM 2026 A 题冲击一等奖优化方案

- 对象：`solutions/A`
- 当前版本：40 页，body 25 页，`gates` 14/14 PASS，`verify_numbers` 117/117。
- 原则：不改已通过的数据链；所有新增数字必须落 `results/*.json`，再由 `11_numbers.py` 进 `numbers.tex`，禁止手写。

---

## 0. 先说结论

当前版本已经是“完整、可提交、强二等奖以上”的工程稿，但还不是“评委一眼记住”的一等奖稿。差距不在工作量，而在**主线**：

- 现在像“五个问题各自做对 + 大量诚实 caveat”；
- 一等奖稿需要像“一个统一框架 + 三个可复述的发现 + 每个发现都有数字证据”。

最值得做的不是再加一个网络，而是把已有的八条创新压缩成三条主线，并补三个能直接支撑主线的实验/图表。

---

## 1. 三条主线（先定叙事，再改论文）

### 主线 A：不确定性不是附录，而是贯穿 P1→P5 的接口

一句话：**“我们不把洪水图当作 truth，而是把概率、方差、区间和情景集作为一等输入传给分级、暴露和选址。”**

证据已经在手：

- P1：`p1_conformal.json` 有 patch 级覆盖 0.8621、tiny 桶 0.3966、聚合 k=30 覆盖 1.000、相对宽度 0.8297；
- P2：`p2_grading.json` 的 CV 0.185→1.048、极强级消失概率 0.300；
- P3：`p3_stats.json` 的基线 6.51–19.59、阈值 11.78–22.99、运营值 15.64；
- P4：`p4_scenario.json` 的 20 情景人口 1,250.7–2,302.4、面积 6.445–27.434；
- P5：`p5_sens.json` 的 union/calibrated/intersection 三套站点，shared_vs_paper 只有 1/10。

要做的事：

1. 新增 **Figure `fig_uncertainty_cascade.pdf`**：四联图（P1 误差分布与 conformal 区间 → P2 等级 CV → P3 基线与阈值包络 → P4 暴露区间 / P5 站点重合）。
2. 新增 **Table `tab_uncertainty_budget.tex`**：每行一个阶段，列“输入不确定性 / 传递方式 / 输出区间 / 对下游的影响”。
3. 在 §2.1 末尾加一段 **“The error budget”**，明确“P3 的基线选择是最大单一误差源（3.5×），而不是辐射归一化（6.85%）”。
4. 把正文里分散的“we report rather than hiding”改写成“这是本方法的适用边界”，语气从防守改为定义边界。

优先级：**最高**。这是把现有工作变成“一个框架”的最短路径，不需要新数据。

### 主线 B：P2 不是“复用 P1”，而是“融合可用性 + 代价敏感分级”

一句话：**“在洪水场景里，光学可能被云遮住，SAR 可能被城市噪声污染；P2 研究的是融合在模态缺失时还能不能保住等级判断。”**

当前 `Fusion-Aware Grading` 已做单/双源对照，但读起来仍像“把 P1 概率场拿来做分级”。建议加一个 **可用性实验**，二选一：

**B1（低成本，推荐先做）——可靠性加权融合臂**

在 `code/14_p2_fusion_variants.py` 的 `arms` 里加第四个 arm：

```python
# 现有：sar_only / optical_only / fusion
# 新增 reliability：按逐像素方差做逆方差加权
ws = 1.0 / np.maximum(sar_std, 0.01) ** 2
wo = 1.0 / np.maximum(opt_std, 0.01) ** 2
p_rel = (ws * sar_probs + wo * opt_probs) / (ws + wo)
sig_rel = np.sqrt(1.0 / (ws + wo))
```

复算 AP/AUC/Brier/IoU、四级面积、grade-3/4 share、相对 fused 的 flip rate；写进 `p2_fusion_variants.json`。如果 reliability 没有赢，就把它作为**负结果**写清楚“简单均值已经接近最优，复杂门控没有带来可复现收益”。这也比现在只有三臂强。

**B2（更有创新，成本更高）——模态缺失压力测试**

在 `01_p1_train.py` 加 modality dropout：训练时以 0.3 概率丢光学、0.1 概率丢 SAR；评估四种条件（双模态 / 仅 SAR / 仅光学 / 缺失 30% 光学）。报告 IoU、Brier、面积误差。若“仅 SAR”仍能保持 0.75 以上，就把 P2 的叙事改成“SAR-first 的应急融合”，这对真实灾害更可信。

验收：新增 3–5 个 `verify_numbers` claims；正文加半页，不超页。

### 主线 C：P4/P5 不是“两个下游作业”，而是“从水到人再到站点”的决策闭环

一句话：**“淹没面积大不等于人口暴露大；暴露大不等于站点应该跟着水走。”**

当前 P4 的 `E_c=0.35P+0.25B+0.15R+0.15I+0.10F` 已有五项，P5 也有 exposure-weighted demand。还差两个“闭环”：

**C1（必做）——P5 地图鲁棒选址**

用 `p5_sens.json` 的三套 flood map（union / calibrated / intersection），各解一次 p-median；把三套方案互相评估，得到 3×3 的 `f1` 和 regret 矩阵；选 **minimax-regret** 方案。新增：

- `code/27_p5_maprobust.py`
- `results/p5_maprobust.json`
- `tables/tab_p5_maprobust.tex`
- 一段 §8.6 “Map-robust siting”

这会直接回答“P3 的区间不确定性到底怎么进 P5”，是当前论文最强的可加分点。

**C2（高价值，可选）——P4 医院可达性**

现有 P4 只数了 2 家医院、0 个避难所，且都不在淹没区；这不是“设施暴露”的完整回答。用 OSM 医院点计算每个 1 km 格到最近医院的距离，报告：

- 淹没人口中位/90 分位到医院距离；
- 10 km / 20 km 内覆盖的淹没人口比例；
- 若所有淹没人口都在 10 km 内，说明“设施暴露为零但可达性不差”，这本身是有政策价值的结论。

新增 `code/28_p4_access.py`、`fig_p4_access.pdf` 或并入 `fig05` 的一个 panel、`tab_p4_access.tex`。

---

## 2. 版式与叙事改造（1 天内完成）

1. **加一张“全文框架图”**：`fig00_task_chain.pdf`，放在 §2.1 开头，五列：P1 概率场 → P2 四级强度 → P3 横州迁移 → P4 暴露 → P5 选址；每列下面写“输入 / 输出 / 不确定性接口”。一等奖稿通常有一张读者 30 秒能看懂的图。
2. **摘要重写为“三段式”**：
   - 第一段：问题 + 现有方法缺口（不超过 60 词）；
   - 第二段：我们的框架（一句话）+ 三条数字（P1 0.8413 / P3 基线 3.5× / P4 0.387 密度悖论）；
   - 第三段：政策含义 + 适用边界。
   当前摘要 359 词、逐问罗列，信息密度高但没有“记忆点”。
3. **贡献段从四条改成“1 个框架 + 3 个发现”**：不要按 P1/P2/P3/P4 列，按“不确定性接口 / 基线主导 / 密度悖论”列，方法细节放到各节。
4. **表格减负**：正文保留 8–9 个关键表，把 `tab_p1_landcover`、`tab_p1_buckets`、`tab_p5_sites` 移到附录；用腾出的半页放框架图和 uncertainty cascade。
5. **图注统一“结论式”**：图注第一句写“这张图证明了什么”，第二句才是画了什么。当前部分图注仍是描述性。
6. **把“负结果”集中成一个小表**：形态学增强、TTA、conformal patch 级失效、grade→siting 零移动，放在 §9 末尾，标题 “What did not work, and why it matters”。一等奖评委喜欢看到边界，但不喜欢在正文各处被反复提醒。

---

## 3. 不建议做的事

- 不要为了“创新”硬加一个没有验证的复杂网络；当前 P1 的六模型集成已经足够，新增模型若没有稳定增益会反噬。
- 不要把 P3 的 15.64 改成 6.51 或反过来；正确做法是保留“operational estimate vs strict union”，并用 C1 的 map-robust 分析把选择变成决策问题。
- 不要删除负结果；它们是当前论文最像真实科研的部分。只要集中呈现，不要散落。
- 不要改已经通过的 `gates`/`verify_numbers` 口径；新增内容先在新脚本里跑通，再进 `numbers.tex`。

---

## 4. 两天执行顺序（可按 8–10 小时压缩）

### Day 1
1. 复制当前 `main.tex` 为 `main_award.tex` 备份；跑一次 `gates` 确认基线。
2. 做 C1（P5 map-robust）——预计 2–3 h，收益最大。
3. 做 B1（P2 reliability arm）——预计 1–2 h；若没增益，直接写负结果，不恋战。
4. 做 C2（P4 医院可达性）——预计 1–2 h；数据不够就只做“距离表”，不改 E_c。

### Day 2
5. 做主线 A 的 `fig_uncertainty_cascade` + `tab_uncertainty_budget`——预计 2 h。
6. 画 `fig00_task_chain`——预计 1 h。
7. 重写摘要、贡献段、图注；移 3 个表去附录；通读压缩正文——预计 2 h。
8. 编译 `xelatex` ×2 → `check_paper` → `gates` → `verify_numbers` → `package.py`；预计 1 h。

---

## 5. 验收标准

- 正文仍 ≤25 页（body 25；封面/目录 2 页；总页数不超过 40）。
- `gates.json` format 14/14 PASS；`verify_numbers.py` 全部 claims consistent。
- 新增图表在正文有 `\ref`，图注第一句是结论；没有“浮动到附录”的孤立图。
- 所有新增数字在 `results/*.json` 有键，`11_numbers.py` 能生成宏；正文不出现手写数字。
- `submit/AI工具使用详情说明.pdf` 文件名、Team 字段、正文 AI 脚注一致。
- 最终 `package.py` 产出的 PDF 与 `submit/Aapmcm00000000.pdf` 字节一致（或记录 sha256）。

---

## 6. 如果只能做三件事

按性价比排序：

1. **P5 map-robust siting**（C1）——把 P3 的区间变成 P5 的决策，是整篇论文最缺的闭环。
2. **Uncertainty cascade 图 + 表**（A）——把已有八条创新收成一条主线，评委 30 秒能记住。
3. **P2 可靠性/模态缺失实验**（B1 或 B2）——让 P2 不再像 P1 的附录，而是独立的方法贡献。

做完这三件，再改摘要和框架图；不需要重写全文。
