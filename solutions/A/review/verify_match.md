# A 题提交件与支撑材料一致性审计

- 审计对象：`solutions/A\submit\Aapmcm00000000.pdf`、`Aapmcm00000000fj.zip`；附加 `Aapmcm00000000ai.pdf`、`Aapmcm00000000cns.pdf`
- 审计方式：只读打开被审文件；本报告是唯一写入
- 审计时间：2026-11-29
- 总体判定：**FAIL**
  - 第 1 项 Figure/Table 对账：**PASS**
  - 第 2 项 `\input` / `\includegraphics` 路径：**PASS**
  - 第 3 项 118/118 与 10 个关键数字：**PASS**（工具 118/118；抽样 10/10 可溯源）
  - 第 4 项 AI 说明与承诺书：**PASS**（规定字段全部命中）
  - 第 5 项 四个提交文件名：**PASS**
  - 第 6 项 跨文档数字一致性：**FAIL**（论文写 117，ledger/审计写 118；摘要词数 436 与最终 PDF 443 不一致）

---

## 0. 方法与证据口径

- PDF 解析：PyMuPDF（`python`），按物理页读取文本、字体、图像块与页面几何。
- 图/表编号：只统计 **9 pt TimesNewRomanPS-BoldMT** 的图注/表注行，要求行首匹配 `Figure N` 或 `Table N`；正文中的 “Figure 5 shows…” 不计。
- 图表文件：按 `paper/main.tex` 的 `\includegraphics` 与 `\input` 路径，在 zip 解压目录中逐项验证；同时检查 `figures/*.pdf` 的页数与可解析性。
- 数字：在 zip 解压目录运行 `tools/numbers_check.py paper --json ...`，再对 10 个摘要/正文数字逐项回到 `results/*.json` 的原生键。
- 词数：`check_paper.py` 的口径是**整页第 1 页**正则 `[A-Za-z][A-Za-z\-']+`；另给“仅摘要正文”的字母词与空白分词两个口径，避免单一口径误导。
- 文件指纹：见第 5 节；PDF 与 zip 的 sha256 均重新计算。

版本锚点（关键）：

| 文件 | mtime | 说明 |
|---|---|---|
| `submit/Aapmcm00000000.pdf` | 2026-11-29 18:09:08 | 正式提交论文，40 页 |
| `submit/Aapmcm00000000fj.zip` | 2026-11-29 18:34:46 | 正式支撑包，195 条目 |
| `submit/Aapmcm00000000ai.pdf` | 2026-11-29 17:34:02 | AI 说明，2 页 |
| `submit/Aapmcm00000000cns.pdf` | 2026-11-29 18:34:47 | 承诺书扫描，1 页 |
| `paper/main.tex`（项目目录） | 2026-11-29 18:39:04 | 提交后又被修改为 118 |
| `paper/main.pdf`（项目目录） | 2026-11-29 18:39:15 | 提交后重编译版本，非提交件 |

---

## 1. Figure / Table 编号、标题与文件对账 — PASS

### 1.1 图：13/13 有对应文件

PDF 物理页为页码；标题取图注首句（完整图注见 PDF）。

| PDF 图号 | PDF 页 | 标题（图注首句/主题） | zip 内文件 | 存在 | 可解析 |
|---:|---:|---|---|---|---|
| 1 | 5 | Spatial block split；训练/留出 patch 与每 patch 水体占比 | `figures/fig11_p1_split.pdf` | 是 | 1 页 |
| 2 | 6 | Sentinel-1 VV backscatter over Hengzhou on three dates | `figures/fig01_study_area.pdf` | 是 | 1 页 |
| 3 | 8 | Overall pipeline；双编码器三尺度双向交叉注意力 | `figures/fig02_pipeline.pdf` | 是 | 1 页 |
| 4 | 9 | Training curves；三个 seed 的验证 IoU | `figures/fig07_p1_training.pdf` | 是 | 1 页 |
| 5 | 10 | Problem 1 metric comparison | `figures/fig08_p1_metrics.pdf` | 是 | 1 页 |
| 6 | 11 | Qualitative validation examples | `figures/fig09_p1_qualitative.pdf` | 是 | 1 页 |
| 7 | 14 | Predictive uncertainty and calibration | `figures/fig10_p1_uncertainty.pdf` | 是 | 1 页 |
| 8 | 17 | Problem 2 grading map and its uncertainty | `figures/fig12_p2_grading.pdf` | 是 | 1 页 |
| 9 | 19 | Hengzhou water maps（central sub-area） | `figures/fig03_p3_water_maps.pdf` | 是 | 1 页 |
| 10 | 19 | Problem 3 sensitivity | `figures/fig04_p3_sensitivity.pdf` | 是 | 1 页 |
| 11 | 22 | Problem 4 exposure | `figures/fig05_p4_exposure.pdf` | 是 | 1 页 |
| 12 | 24 | Problem 5 Pareto front and recommended sites | `figures/fig06_p5_pareto.pdf` | 是 | 1 页 |
| 13 | 29（A-2） | The five-stage task chain | `figures/fig00_task_chain.pdf` | 是 | 1 页 |

结论：PDF 中图号 1–13 连续、无重复；`figures/` 恰好 13 个 PDF，全部被 `\includegraphics` 引用，全部存在且为 1 页可解析 PDF。**13/13 PASS**。

补充事实：Figure 13 位于附录 A-2，正文（Page 1–25）为 12 幅图。若按“正文图数”计是 12；按全篇计是 13。后文第 6 节会再说明这个口径。

### 1.2 表：23/23 有对应来源

| PDF 表号 | PDF 页 | 标题（表注首句/主题） | LaTeX 来源 | 存在 |
|---:|---:|---|---|---|
| 1 | 7 | Principal notation | `paper/main.tex` 内联（`main.tex:235`） | 是 |
| 2 | 9 | Problem 1 model comparison on held-out validation | `tables/tab_p1.tex` | 是 |
| 3 | 11 | P1 error by land cover | `tables/tab_p1_landcover.tex` | 是 |
| 4 | 12 | P1 area-error by true-positive-rate bucket | `tables/tab_p1_buckets.tex` | 是 |
| 5 | 12 | P1 interventions / six checkpoints | `tables/tab_p1_ens.tex` | 是 |
| 6 | 15 | P2 grading rule on three probability fields | `tables/tab_p2_fusion.tex` | 是 |
| 7 | 16 | P2 grade areas, thresholds, Monte-Carlo | `tables/tab_p2.tex` | 是 |
| 8 | 18 | P3 alternative pre-event baselines | `tables/tab_p3.tex` | 是 |
| 9 | 22 | P4 exposure totals | `tables/tab_p4.tex` | 是 |
| 10 | 23 | Ten recommended supply sites | `tables/tab_p5_sites.tex` | 是 |
| 11 | 24 | P5 Pareto-efficient station plans P=10 | `tables/tab_p5.tex` | 是 |
| 12 | 25 | P5 population / exposure-weighted plans | `tables/tab_p5_exposure.tex` | 是 |
| 13 | 28 | Repetitive tool tasks with AI assistant | `paper/ai_usage_section.tex` | 是 |
| 14 | 29 | P3 thresholds on three Sentinel-1 scenes | `tables/tab_p3_censored.tex` | 是 |
| 15 | 30 | Uncertainty budget across five stages | `tables/tab_uncertainty_budget.tex` | 是 |
| 16 | 30 | P5 map-robustness stress test | `tables/tab_p5_maprobust.tex` | 是 |
| 17 | 30 | Data dictionary part A | `tables/tab_data_dict.tex`（float 1） | 是 |
| 18 | 31 | Data dictionary part B | `tables/tab_data_dict.tex`（float 2） | 是 |
| 19 | 31 | Training/solver settings part A | `tables/tab_hyper.tex`（float 1） | 是 |
| 20 | 32 | Training/solver settings part B | `tables/tab_hyper.tex`（float 2） | 是 |
| 21 | 33 | What each problem reports / checks A | `tables/tab_validation.tex`（float 1） | 是 |
| 22 | 33 | What each problem reports / checks B | `tables/tab_validation.tex`（float 2） | 是 |
| 23 | 37–40 | Key numerical claims and source files | `paper/main.tex` 内联 longtable（`main.tex:739`） | 是 |

计数核对：

- `tables/*.tex` 共 19 个文件；其中 17 个被 `main.tex` 引用，产生 20 个 table float（14 个单 float + `tab_data_dict`、`tab_hyper`、`tab_validation` 各 2 个 float）。
- `paper/ai_usage_section.tex` 产生 Table 13（1 个 float）。
- `paper/main.tex` 内联 Table 1 与 Table 23（2 个 float）。
- 合计 20 + 1 + 2 = **23**，与 PDF 表号 1–23 一一对应。
- 另有两个 `tables/*.tex` 未被 `main.tex` 引用：`tables/tab_ledger.tex`（与内联 Table 23 同为 118 行 claim 表的副本）、`tables/tab_p3_thr.tex`（P3 阈值/去斑敏感性表，PDF 中未单独排为一张表）。它们不造成“PDF 表缺来源”，但属于支撑包中的未引用文件。

结论：**23/23 PASS**。PDF 表号连续、无重复；每张表都有可指认的 LaTeX 来源。

---

## 2. `paper/main.tex` 的 `\input` / `\includegraphics` 路径 — PASS

在 zip 解压目录中，`paper/main.tex` 的相对路径以 `paper/` 为基准解析；`../tables/` 与 `../figures/` 均指向解压根下的同级目录。

### 2.1 `\input`：19/19 存在

| # | 路径 | 存在 |
|---:|---|---|
| 1 | `numbers.tex` | 是 |
| 2 | `ai_usage_section.tex` | 是 |
| 3 | `../tables/tab_p1.tex` | 是 |
| 4 | `../tables/tab_p1_landcover.tex` | 是 |
| 5 | `../tables/tab_p1_buckets.tex` | 是 |
| 6 | `../tables/tab_p1_ens.tex` | 是 |
| 7 | `../tables/tab_p2_fusion.tex` | 是 |
| 8 | `../tables/tab_p2.tex` | 是 |
| 9 | `../tables/tab_p3.tex` | 是 |
| 10 | `../tables/tab_p4.tex` | 是 |
| 11 | `../tables/tab_p5_sites.tex` | 是 |
| 12 | `../tables/tab_p5.tex` | 是 |
| 13 | `../tables/tab_p5_exposure.tex` | 是 |
| 14 | `../tables/tab_p3_censored.tex` | 是 |
| 15 | `../tables/tab_uncertainty_budget.tex` | 是 |
| 16 | `../tables/tab_p5_maprobust.tex` | 是 |
| 17 | `../tables/tab_data_dict.tex` | 是 |
| 18 | `../tables/tab_hyper.tex` | 是 |
| 19 | `../tables/tab_validation.tex` | 是 |

### 2.2 `\includegraphics`：13/13 存在

| # | 路径 | 存在 |
|---:|---|---|
| 1 | `../figures/fig11_p1_split.pdf` | 是 |
| 2 | `../figures/fig01_study_area.pdf` | 是 |
| 3 | `../figures/fig02_pipeline.pdf` | 是 |
| 4 | `../figures/fig07_p1_training.pdf` | 是 |
| 5 | `../figures/fig08_p1_metrics.pdf` | 是 |
| 6 | `../figures/fig09_p1_qualitative.pdf` | 是 |
| 7 | `../figures/fig10_p1_uncertainty.pdf` | 是 |
| 8 | `../figures/fig12_p2_grading.pdf` | 是 |
| 9 | `../figures/fig03_p3_water_maps.pdf` | 是 |
| 10 | `../figures/fig04_p3_sensitivity.pdf` | 是 |
| 11 | `../figures/fig05_p4_exposure.pdf` | 是 |
| 12 | `../figures/fig06_p5_pareto.pdf` | 是 |
| 13 | `../figures/fig00_task_chain.pdf` | 是 |

### 2.3 代码清单：2/2 存在

- `../code/01_p1_train.py`
- `../code/03_p2_grading.py`

结论：未发现任何缺失路径。**PASS**。

---

## 3. 数字对账：`numbers_check.py` 118/118，抽样 10/10 可溯源 — PASS（带口径说明）

### 3.1 工具结果

在 zip 解压目录执行：

```bash
python tools/numbers_check.py paper --json /tmp/numbers_check.json
```

结果：

- 退出码 0
- `118/118 claims consistent`
- 118 行 `[ OK ]`
- `0 [FAIL]`

`results/numbers_check.json` 是 118 条记录，全部 `"ok": true`；`results/number_ledger.json` 的 `claims` 长度为 118。`REPRODUCTION_AUDIT.md:79` 也写 “118/118 claims consistent, 0 missing and 0 mismatched”。

工具口径（重要）：

- 展开 `main.tex` 的一层 `\input`，去掉注释；
- 对 ledger 的每个 `tex` 字面量，检查它出现在展开后的 `main.tex` 中；
- 再把 `src:path` 的 JSON 值与 `tex` 按最后一位小数的半单位比较。

因此，118/118 证明“每个 ledger 值都能在展开后的正文中找到，且与指定 JSON 相符”；它**不**证明同一数字的所有出现处都一致，也不替代人工抽样。下面的 10 项抽样就是补这个缺口。

### 3.2 10 个关键数字逐项回源

| # | 论文宏/位置 | 论文值 | `results/*.json` 路径 | JSON 实际值 | 判定 |
|---:|---|---:|---|---:|---|
| 1 | `\PoneEnsAllIoU`（摘要/P1） | 0.8413 | `results/p1_ensemble.json` → `single[name=ens_all_good].agg_iou` | 0.8413476561538296 | PASS |
| 2 | `\PoneEnsAllBrier`（摘要/P1） | 0.0186 | 同上 → `.brier` | 0.018626831640521514 | PASS |
| 3 | `\PoneSarIoU`（摘要/Table 2） | 0.5681 | `results/p1_metrics_sar1_s2026.json` → `agg_iou` | 0.5681436716354693 | PASS |
| 4 | `\PoneOptIoU`（摘要/Table 2） | 0.3642 | `results/p1_metrics_opt6_s2026.json` → `agg_iou` | 0.36421476944456344 | PASS |
| 5 | `\PtwoTone`（P2 阈值） | 0.5000 | `results/p2_grading.json` → `thresholds[0]` | 0.5 | PASS |
| 6 | `\PtwoExtCV`（P2 极端强） | 1.048 | `results/p2_grading.json` → `area_mc["extremely strong"].cv` | 1.048083816107317 | PASS |
| 7 | `\PthreeArea`（P3 新增淹没） | 15.64 | `results/p3_stats.json` → `main.area_km2` | 15.64 | PASS |
| 8 | `\PthreePrec`（P3 校准） | 0.8137 | `results/p3_stats.json` → `calibration.best.precision` | 0.8137 | PASS |
| 9 | `\PfourPop`（P4 暴露人口） | 1,906 | `results/p4_exposure.json` → `exposure.population` | 1906.0 | PASS |
| 10 | `\PfiveExactDist`（P5 推荐方案） | 7.749 | `results/p5_opt.json` → `pareto[0].total_dist` | 7748905.7681861995（/1e6 = 7.748905768） | PASS |

其余抽查也一致：P3 场景 3251.7 km²、baseline 84.6、比例 0.4808%、包络 6.51–22.99；P4 总面积 1,024,802 m²、设施 17,780 m²、道路 0.05 km、密度比 0.387；P5 推荐方案 7.799 million、max_zone 7.896→7.90、max_regret 0.010426→1.04%；P2 MC=100、n_patches=261、thresholds `[0.5, 0.72, 0.828125, 0.854375]`、general 59.82、extremely strong 15.77、CV 0.185/1.048、`p_disappear` 0.3。

结论：工具 **118/118 PASS**；人工抽样 **10/10 PASS**。但论文正文的“117 claims”与这 118 条不一致，见第 6 节。

---

## 4. AI 说明 PDF 与承诺书 PDF — PASS（规定字段）

### 4.1 `Aapmcm00000000ai.pdf`

| 检查项 | 要求 | 实测 | 判定 |
|---|---|---|---|
| 页数 | 2 | 2 | PASS |
| Team # | apmcm00000000 | p1 “Team # apmcm00000000” | PASS |
| Problem | A | p1 “2026 APMCM, Problem A” | PASS |
| 日期 | 2026-11-29 | p1 “2026-11-29” | PASS |
| 标题/性质 | AI 使用说明 | “Report on the Use of AI Tools”；声明是论文 Appendix 13.1 的独立版 | PASS |

其他事实：

- 元数据标题 `Report on the Use of AI Tools — Aapmcm00000000`，作者 `Team # apmcm00000000`，创建时间 `D:20261129173402+08'00'`。
- p1 工具表：DSH agent、XeLaTeX 25.12、Python 3.11.18。
- p1 核验表写：“Numeric claims re-derived from results/*.json — 118 claims, 0 mismatches”；“Figures re-rendered from source data — 12 figures, 0 orphaned”；“Body page count 25 pages (limit 25)”；0 Chinese chars；0 PII。
- p2 为责任声明；无图像。
- 与论文的 Appendix 13.1 标题一致（论文 PDF p28 为 `13.1 Report on the Use of AI Tools`）。

注意：AI 报告的 “12 figures” 与全篇 13 幅（正文 12 + 附录 Figure 13）存在口径差；若它指正文图数则一致，若指全篇则少 1。其 “118 claims” 与 ledger/审计一致，但与提交论文的 “117” 不一致。规定字段本身全部 PASS。

### 4.2 `Aapmcm00000000cns.pdf`

| 检查项 | 要求 | 实测 | 判定 |
|---|---|---|---|
| 页数 | 1 | 1 | PASS |
| Team # | apmcm00000000 | 页面 “Team control number: apmcm00000000” | PASS |
| Problem | A | “Problem chosen (A, B, C or D): A” | PASS |
| 学校 | [University] | “School: [University]” | PASS |
| 姓名 | [Author Name] | “Member name (Handwriting signature): 1. [Author Name]”，手写草书 | PASS |
| 手写签名图像 | 存在 | 整页扫描图内可见手写签名；无独立签名图像对象 | PASS |
| 页面图像覆盖率 | >80% | 100%（唯一图像 bbox = 页面 mediabox） | PASS |

几何与对象证据：

- 页面 595.2 × 841.9 pt。
- 文本字符数 0（整页是扫描图，不是可选中文本）。
- 恰有 1 个图像 xref：2480 × 3508，DeviceGray JPEG。
- 图像块 bbox = `(0, 0, 595.2, 841.9)`，覆盖率 = 1.0。
- 渲染目视：日期 “November 29, 2026”；team adviser 栏空白；只填了 Member 1。

注意：签名是整页扫描图的一部分，不是单独的 `Form XObject`/第二个图像对象；如果验收脚本要求“独立签名图像对象”，本件不满足；如果要求“手写签名可见”，本件满足。按题面“手写签名图像存在（页面图像覆盖率 >80%）”，判 PASS。

---

## 5. 提交文件名与目录清单 — PASS

`submit/` 目录只有 4 个文件，无额外文件、无隐藏文件：

| 文件名 | 字节数 | mtime | sha256 |
|---|---:|---|---|
| `Aapmcm00000000.pdf` | 2,038,969 | 2026-11-29 18:09:08 | `f9bb2cc483eededf23ec412aaec356bf17489f4438c363b6627e24a7fbd8704d` |
| `Aapmcm00000000ai.pdf` | 22,744 | 2026-11-29 17:34:02 | `c59c0b69aae4ba05779bf560a3487e9b3d97135f710585453125f9fcf847e5dd` |
| `Aapmcm00000000cns.pdf` | 431,193 | 2026-11-29 18:34:47 | `5202baf5dd450263e1235339787353aa00f48e972fabfa8106dbed15b2251ea7` |
| `Aapmcm00000000fj.zip` | 2,446,952 | 2026-11-29 18:34:46 | `a66dbd6823d67b18b05dea4b7666a728e3b2865adb2b2522781d8ed125c240d4` |

四个名字与要求严格一致：

- `Aapmcm00000000.pdf`
- `Aapmcm00000000cns.pdf`
- `Aapmcm00000000ai.pdf`
- `Aapmcm00000000fj.zip`

结论：**PASS**。

---

## 6. 论文与支撑材料的数字一致性 — FAIL

### 6.1 总表

| 指标 | 论文/提交件声明 | zip/审计声明 | 本次实测 | 判定 |
|---|---|---|---:|---|
| 摘要词数 | `gates.json` 436；最终 PDF 无自报词数 | `gates.json` 436；`check_paper.json` 443 | 整页 443；摘要正文 417 字母词 / 497 空白 token | **FAIL** |
| 正文页数 | 25 | 25 | 25（Page 1–25 of 25） | PASS |
| 图数 | 13 | 13 | 13（正文 12 + 附录 1） | PASS |
| 表数 | 23 | 23 | 23（17 个 `tables/*.tex` 产生 20 个 float + ai_usage 1 + 内联 2） | PASS |
| 数字断言数 | **117** | **118/118** | ledger 118；Table 23 118 行；工具 118/118 | **FAIL** |

### 6.2 硬不一致 A：论文写 117，ledger/审计写 118

证据链：

1. 提交 PDF 第 1 页摘要最后一句（p1 第 42 行）：
   > `... all 117 numeric claims trace to released result files.`
2. zip 内 `paper/main.tex:116`：
   > `... all 117 numeric claims trace to released result files.`
3. zip 内 `results/number_ledger.json`：`claims` 数组长度 **118**；最后四条为 115–118（`p5e_pop_dist`、`p5e_exp_dist`、`p5e_pop_cov`、`p5e_exp_cov`）。
4. zip 内 `results/numbers_check.json`：**118** 条记录，全部 `ok: true`；工具输出 **118/118**。
5. 提交 PDF 的 Table 23（pp37–40）有 **118** 个 `.json` 来源行（35+41+27+15）；源码 longtable 有 120 行（含 2 行重复表头），即 **118** 条数据行。
6. `REPRODUCTION_AUDIT.md:8`：**118/118 numeric claims verified**；`:44` 和 `:79` 同。
7. AI 说明 PDF：**118 claims, 0 mismatches**。

版本差：

- 项目目录 `paper/main.tex:116`（mtime 18:39:04）已经改成 `all 118 numeric claims...`。
- 项目目录 `paper/main.pdf`（mtime 18:39:15）第 1 页也是 118。
- 但正式提交 PDF 是 18:09:08，zip 是 18:34:46；两者仍是 117。
- 逐行 diff：zip 的 `paper/main.tex` 与项目 `paper/main.tex` **只差这一行**（`@@ -116 +116 @@`，117→118）。
- 逐行 diff：提交 PDF 第 1 页与项目 `paper/main.pdf` 第 1 页 **只差这一句**（p1 第 42 行，117→118）。
- 两个 PDF 的 sha256 不同：提交 `f9bb...`，项目 `8f72...`。

结论：**正式提交件比项目最新源落后一次编辑**；论文自报 117，但它自己的 Table 23、ledger、`numbers_check`、审计和 AI 说明都是 118。按提交件判定为 **FAIL**。

### 6.3 硬不一致 B：436 词不是最终 PDF 的词数

证据链：

1. zip 内 `results/gates.json`（条目时间 2026-11-29 14:18:26，文件 4,150 B）：
   > `[ OK ] C1 摘要页 summary page words=436 target 300-400`
   同文件末尾：`words=8400 abstract=436 nums=545`。
2. zip 内 `results/check_paper.json`（条目时间 2026-11-29 18:34:46，文件 42,706 B）：
   - `abstract_words: 443`
   - `body_words: 8474`
   - `distinct_numbers: 550`
   - `figures: 13`
   - `tables: 23`
3. 直接对提交 PDF 复算：
   - 整页第 1 页，`check_paper.py:107` 的正则 `[A-Za-z][A-Za-z\-']+`：**443**
   - 仅摘要正文（第 6–41 行，去掉标题/Team/Keywords）：**417** 个字母词
   - 摘要正文按去连字符后的空白分词：**497** 个 token（含数字/公式 token）
4. `check_paper.py` 的口径：
   - `:31` `TARGET["abstract_words"] = (300, 400)`
   - `:107` `abstract_words = len(re.findall(r"[A-Za-z][A-Za-z\-']+", summary_text))`，`summary_text = doc[0].get_text()`，即**整页第 1 页**
   - `:148` 判定条件是 `m["pages"] >= 1 and m["abstract_words"] > 150`，**没有执行 300–400 上限**
   - `:149` 输出仍写 `target 300-400`

结论：

- **436 只出现在 14:18 的 `gates.json` / `gates_new.json`**；同包 18:34 的 `check_paper.json` 已经是 443。436 不可由最终 PDF 复现，来自**过期门禁输出**。
- 443（整页）和 417（摘要正文）都超过 300–400 的 soft target；但 C1 只判 `>150`，所以 `[OK]` 不代表 300–400 达标。
- 按“摘要 436 词”核对最终提交件：**FAIL**。

### 6.4 已核对为一致的项

- **正文 25 页**：PDF p3–p27 页脚 `Page 1 of 25` … `Page 25 of 25`；`check_paper.json` `body_pages=25`；`gates.json` C3 `body=25 (limit 25)`；`main.tex` `\bodypages{25}`。PASS。
- **13 图**：PDF 图注 1–13 连续；`figures/` 13 个 PDF；`check_paper.json figures=13`；`REPRODUCTION_AUDIT.md:7` 13 figures。PASS（正文 12 + 附录 Figure 13）。
- **23 表**：PDF 表注 1–23 连续；20 个表文件 float + `ai_usage_section` 1 + 内联 2 = 23；`check_paper.json tables=23`；`REPRODUCTION_AUDIT.md:7–8` 23 table floats。PASS。
- **118/118 工具结果**：见第 3 节，PASS；但论文文字写 117，所以“论文声明”这一层 FAIL。

### 6.5 其他需要标注的口径问题（非缺件）

这些不是“文件缺失”，但会影响读者把图、表、正文数字对上：

1. **Figure 5 与 Table 2 的 seed 口径不同**
   - Figure 5 的柱值：EF-7ch 0.827、SAR 0.568、Optical 0.364、Dual-C 0.828、Dual-X 0.828。
   - `code/09_figures_p1p2.py` 的 `TAGS` 是 `["early7_s2026","sar1_s2026","opt6_s2026","dual_concat_s2026","dual_cross_s2026"]`，即**单 seed 2026**。
   - Table 2 是三个 seed 的均值：Early fusion 0.8265±0.0047、Dual concat 0.8268±0.0041、Dual cross 0.8187±0.0098。
   - 正文（PDF p8）写 “Table 2 and Figure 5 report ... mean aggregate IoU is 0.8265, 0.8268 and 0.8187 over three seeds each”；Figure 5 的 Dual-X 柱是 0.828，而表均值是 0.8187（差 0.0093，约 0.95 个标准差）。图注没有写“seed 2026”。
   - 判定：数值都能回源，不是编造；但**图/表口径未标注**，按正文读会以为图也是三 seed 均值。建议图注加 “seed 2026” 或改为三 seed 均值。

2. **“architecture-family spread 4.11 points” 与 Table 2 的 0.81 points 不是同一口径**
   - 摘要与正文写 “spread across architecture families is 4.11 points”。
   - `PoneArchRangePct = 4.11` 可回源：fusion checkpoint 最大值 0.8371037（`dual_cross_s2027_v3`）− 最小值 0.7960090（`dual_cross_s2026_v3`）= 0.0410947 ≈ 4.11 points。
   - Table 2 的三个 family means 是 0.8265、0.8268、0.8187，极差 0.0081 = **0.81 points**。
   - 判定：4.11 是 **checkpoint 级极差**，不是 family mean 极差；“architecture families” 的措辞会让读者对不上 Table 2。建议改为 “checkpoint-level spread” 或同时给 0.81。

3. **AI 说明的 “12 figures” 与全篇 13 幅**
   - 全篇 13 = 正文 12 + 附录 Figure 13。
   - AI 说明写 “12 figures, 0 orphaned”；若按正文计一致，若按全篇计少 1。报告未标口径。
   - 这不是规定字段的失败项，但属于支撑文档内部的计数口径差。

4. **两个未引用的表文件**
   - `tables/tab_ledger.tex`：118 行 claim 表的完整 longtable 副本，未被 `main.tex` `\input`；PDF 的 Table 23 是 `main.tex` 内联版本。
   - `tables/tab_p3_thr.tex`：P3 阈值/去斑敏感性表，未被 `main.tex` `\input`，PDF 中没有单独的表号。
   - 两者都不造成 PDF 表缺来源；但“19 个 table 文件全部进入 23 个 float”的说法不准确：实际是 17 个 `tables/*.tex` + `ai_usage_section.tex` + 2 个内联 float。

5. **README/审计的 354 宏**
   - `README.md:73` 写 “354 macros used by the manuscript”；`REPRODUCTION_AUDIT.md:42` 写 “354 macros written”。`paper/numbers.tex` 实际有 **355** 个 `\newcommand`（0 个 `\renewcommand`）。若 354 指“被引用宏”，需另给口径；按“写入的宏定义数”是 355，差 1。

---

## 7. 复现命令（只读）

```bash
# 1) 解压到临时目录（只读核对用）
python - <<'PY'
import zipfile
zipfile.ZipFile(r"submit/Aapmcm00000000fj.zip").extractall(r"/tmp/apmcm_zip")
PY

# 2) 118/118
python tools/numbers_check.py paper --json /tmp/numbers_check.json

# 3) 论文指标
python /path/to/check_paper.py submit/Aapmcm00000000.pdf --json /tmp/check_paper.json

# 4) PDF 文本/图注/表注
python - <<'PY'
import pymupdf, re
d = pymupdf.open(r"submit/Aapmcm00000000.pdf")
for i, p in enumerate(d):
    for b in p.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            t = "".join(s["text"] for s in l["spans"]).strip()
            if re.match(r"^(Figure|Table)\s+\d+\b", t) and "Bold" in l["spans"][0]["font"]:
                print(i + 1, t[:100])
PY
```

---

## 8. 最终结论

**FAIL。**

不是因为文件缺失：13/13 图、23/23 表、19/19 `\input`、13/13 `\includegraphics`、2/2 代码清单都在，118/118 工具核验和 10/10 人工抽样也能回源。

FAIL 的原因是正式提交件与自己的支撑材料在**两个可数事实上对不上**：

1. 提交 PDF 第 1 页与 zip `paper/main.tex:116` 写 **117 claims**；同包 ledger、Table 23、`numbers_check`、`REPRODUCTION_AUDIT.md`、AI 说明都写 **118**。项目目录 18:39 的源已改为 118，但 18:09 的提交 PDF 和 18:34 的 zip 没有同步。
2. 支撑包内 `results/gates.json` / `gates_new.json`（均 14:18）写 **abstract=436**；同包 `results/check_paper.json`（18:34）和最终 PDF 复算都是 **443**（整页）/ **417**（摘要正文）。436 来自过期门禁输出；且 443/417 都超过 `check_paper.py` 自己标的 300–400 soft target，C1 只判 `>150`，`[OK]` 只表示超过 150，不表示 300–400 达标。

两项修正并重新打包/重编译后，才可判 PASS；当前判 FAIL。
