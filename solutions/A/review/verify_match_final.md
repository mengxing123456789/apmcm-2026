# A 题最终提交件与支撑材料一致性复核（第二轮）

- 审计对象：`solutions/A\submit\Aapmcm00000000.pdf`、`Aapmcm00000000fj.zip`；附加 `Aapmcm00000000ai.pdf`、`Aapmcm00000000cns.pdf`
- 审计方式：只读打开；解压到临时目录；本报告是唯一写入
- 复核时间：2026-11-29
- 总体判定：**PASS（本轮请求的六项匹配检查全部通过）**，附 3 条非阻断注记

## 0. 结论摘要

| 项 | 结果 | 关键事实 |
|---|---|---|
| 1. Figure/Table 对账 | **PASS** | PDF 13 图、23 表，编号连续；13/13 图文件、23/23 表来源存在 |
| 2. `\input` / `\includegraphics` | **PASS** | 19/19 `\input`、13/13 `\includegraphics`、2/2 `\lstinputlisting` 全部存在 |
| 3. 118/118 与关键数字 | **PASS** | `numbers_check` 118/118，0 FAIL；抽 10 个关键数字 10/10 可回源 |
| 4. AI 说明 / 承诺书 | **PASS** | AI 2 页、13 figures、118 claims；CNS 1 页、签名页图像覆盖 100% |
| 5. 四个提交文件名 | **PASS** | `submit/` 恰为要求的 4 个文件，无多余项 |
| 6. 跨文档数字一致性 | **PASS** | 118/118；摘要 449 在 PDF/gates/check_paper 三处一致；25 页、13 图、23 表一致 |

上一轮两处硬不一致均已消失：

1. **117 → 118**：PDF 第 1 页末句、zip `paper/main.tex:116` 均为 `118 numeric claims`；ledger、Table 23、`numbers_check`、AI 说明、`REPRODUCTION_AUDIT.md` 也均为 118。
2. **436 → 449**：`results/gates.json`、`results/check_paper.json`、PDF 复算三处均为 **449**；`gates_new.json` 已不存在，包内无 436 残留。

## 1. 对象、时间戳与哈希

`submit/` 只有 4 个文件：

| 文件 | 字节 | mtime | SHA-256 |
|---|---:|---|---|
| `Aapmcm00000000.pdf` | 2,039,182 | 2026-11-29 20:53:06 | `1451f9d7b82bce97d54f13f88bd15be1ccd3626ad45ea6cdc589292e1bd75c24` |
| `Aapmcm00000000ai.pdf` | 22,744 | 2026-11-29 19:13:33 | `3a5193b8ff3aaf569544eafc08174deae782e4e72e186f1e7dc2b273d2ebe588` |
| `Aapmcm00000000cns.pdf` | 431,193 | 2026-11-29 20:53:06 | `5202baf5dd450263e1235339787353aa00f48e972fabfa8106dbed15b2251ea7` |
| `Aapmcm00000000fj.zip` | 2,445,302 | 2026-11-29 20:53:06 | `9ce3099ba80a161f4dd757fc8b3c270e281f1557e92b05a93cbc4b291ba0bc33` |

zip：`testzip() = None`；193 个文件条目，无目录条目；无绝对路径、无 `..`、无反斜杠路径；`results/gates_new.json` 不存在。上一包的 195 条为历史值，本包 193 条；差额来自删除 `gates_new.json` 与 `fig12_pass.json` 两个 QA 输出。

PDF 元数据：40 页；标题 `2026 APMCM Problem A — Team # apmcm00000000`；作者 `Team # apmcm00000000`；创建时间 `D:20261129202931+08'00'`。正文页码 1–25，共 25 页；前置 2 页（摘要页、目录页）；附录 A-1–A-13，13 页。

## 2. 第 1 项：Figure / Table 对账

### 2.1 计数

用 9.0 pt 粗体题注行统计，PDF 中：

- Figure 编号：1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13，共 **13** 个，无缺号、无重号。
- Table 编号：1–23，共 **23** 个，无缺号、无重号。
- `check_paper.json` 与 `gates.json` 的 `figures=13`、`tables=23` 与 PDF 一致。

### 2.2 图号 → 源文件

`main.tex` 的 13 个 `\includegraphics` 按出现顺序对应 Figure 1–13：

| PDF 图号 | 源文件 | PDF 物理页 | 标题（截断） |
|---:|---|---:|---|
| 1 | `figures/fig11_p1_split.pdf` | 5 | Spatial block split |
| 2 | `figures/fig01_study_area.pdf` | 6 | Sentinel-1 VV backscatter over Hengzhou |
| 3 | `figures/fig02_pipeline.pdf` | 8 | Overall pipeline |
| 4 | `figures/fig07_p1_training.pdf` | 9 | Training curves |
| 5 | `figures/fig08_p1_metrics.pdf` | 10 | Problem 1 metric comparison |
| 6 | `figures/fig09_p1_qualitative.pdf` | 11 | Qualitative validation examples |
| 7 | `figures/fig10_p1_uncertainty.pdf` | 14 | Predictive uncertainty and calibration |
| 8 | `figures/fig12_p2_grading.pdf` | 17 | Problem 2 grading map and uncertainty |
| 9 | `figures/fig03_p3_water_maps.pdf` | 19 | Hengzhou water maps |
| 10 | `figures/fig04_p3_sensitivity.pdf` | 19 | Problem 3 sensitivity |
| 11 | `figures/fig05_p4_exposure.pdf` | 22 | Problem 4 exposure |
| 12 | `figures/fig06_p5_pareto.pdf` | 24 | Problem 5 Pareto front and recommended sites |
| 13 | `figures/fig00_task_chain.pdf` | 29 | The five-stage task chain |

13 个文件全部存在；均为 1 页 PDF；大小 35–755 KB；文本层可读。

### 2.3 表号 → 源文件

| PDF 表号 | 源文件 | PDF 物理页 | 标题（截断） |
|---:|---|---:|---|
| 1 | `paper/main.tex` 内联 `table` | 7 | Principal notation |
| 2 | `tables/tab_p1.tex` | 9 | Problem 1 model comparison |
| 3 | `tables/tab_p1_landcover.tex` | 11 | Problem 1 error by land cover |
| 4 | `tables/tab_p1_buckets.tex` | 12 | Problem 1 area-error decomposition |
| 5 | `tables/tab_p1_ens.tex` | 12 | Interventions on six checkpoints |
| 6 | `tables/tab_p2_fusion.tex` | 15 | Grading rule on three probability fields |
| 7 | `tables/tab_p2.tex` | 16 | Problem 2 grade areas and uncertainty |
| 8 | `tables/tab_p3.tex` | 18 | Problem 3 new-inundation estimate |
| 9 | `tables/tab_p4.tex` | 22 | Problem 4 exposure totals |
| 10 | `tables/tab_p5_sites.tex` | 23 | Ten recommended supply sites |
| 11 | `tables/tab_p5.tex` | 24 | Problem 5 Pareto-efficient plans |
| 12 | `tables/tab_p5_exposure.tex` | 25 | Population vs exposure-weighted demand plans |
| 13 | `paper/ai_usage_section.tex` | 28 | Repetitive tool tasks with AI assistant |
| 14 | `tables/tab_p3_censored.tex` | 29 | Water/non-water thresholds on three scenes |
| 15 | `tables/tab_uncertainty_budget.tex` | 30 | Uncertainty budget across five stages |
| 16 | `tables/tab_p5_maprobust.tex` | 30 | Map-robustness stress test |
| 17 | `tables/tab_data_dict.tex`（第 1 个 float） | 30 | Data dictionary part A |
| 18 | `tables/tab_data_dict.tex`（第 2 个 float） | 31 | Data dictionary part B |
| 19 | `tables/tab_hyper.tex`（第 1 个 float） | 31 | Training/solver settings part A |
| 20 | `tables/tab_hyper.tex`（第 2 个 float） | 32 | Training/solver settings part B |
| 21 | `tables/tab_validation.tex`（第 1 个 float） | 33 | What each problem reports and checks, part A |
| 22 | `tables/tab_validation.tex`（第 2 个 float） | 33 | What each problem reports and checks, part B |
| 23 | `paper/main.tex` 内联 `longtable` | 37–40 | Key numerical claims and their source files |

计数关系：17 个被 `\input` 的表文件产生 20 个 table float；`ai_usage_section.tex` 1 个；`main.tex` 内联 Table 1 与 Table 23 共 2 个；合计 **23**。`tab_data_dict.tex`、`tab_hyper.tex`、`tab_validation.tex` 各含 2 个 float；`tab_p1.tex` 等各 1 个。

Table 23 在 PDF 第 37–40 页，正文中出现 **118** 个 `.json` 来源行（35 + 41 + 27 + 15），与 118 条 ledger 一致。

## 3. 第 2 项：`main.tex` 路径

`paper/main.tex` 中：

- `\input{...}`：**19/19** 存在。
- `\includegraphics{...}`：**13/13** 存在。
- `\lstinputlisting{...}`：**2/2** 存在（`../code/01_p1_train.py`、`../code/03_p2_grading.py`）。

19 个 `\input` 为：

`numbers.tex`、`../tables/tab_p1.tex`、`tab_p1_landcover.tex`、`tab_p1_buckets.tex`、`tab_p1_ens.tex`、`tab_p2_fusion.tex`、`tab_p2.tex`、`tab_p3.tex`、`tab_p4.tex`、`tab_p5_sites.tex`、`tab_p5.tex`、`tab_p5_exposure.tex`、`ai_usage_section.tex`、`tab_p3_censored.tex`、`tab_uncertainty_budget.tex`、`tab_p5_maprobust.tex`、`tab_data_dict.tex`、`tab_hyper.tex`、`tab_validation.tex`。

在解压包的 `paper/` 目录下按相对路径解析，19/19 命中；`../tables/` 与 `../figures/` 均存在。缺失项：**0**。

## 4. 第 3 项：118/118 与 10 个关键数字

### 4.1 工具核验

在解压包根目录执行：

```text
python tools/numbers_check.py paper
```

结果：

```text
118/118 claims consistent
```

`results/numbers_check.json`：118 条，`ok=true` 118 条，`ok=false` 0 条。
`results/number_ledger.json`：118 条 claim。
`paper/main.tex:116`：`all 118 numeric claims trace to released result files`。
PDF 第 1 页：`all 118 numeric claims trace to released result files`。

### 4.2 抽 10 个关键数字

| # | 论文宏 / 位置 | 论文值 | 结果文件与路径 | 实际值 | 结果 |
|---:|---|---:|---|---:|---|
| 1 | `PoneEnsAllIoU` | 0.8413 | `results/p1_ensemble.json` `single[name=ens_all_good].agg_iou` | 0.8413476561538296 | PASS |
| 2 | `PoneEnsAllBrier` | 0.0186 | 同上 `.brier` | 0.018626831640521514 | PASS |
| 3 | `PoneSarIoU` | 0.5681 | `results/p1_metrics_sar1_s2026.json` `agg_iou` | 0.5681436716354693 | PASS |
| 4 | `PoneOptIoU` | 0.3642 | `results/p1_metrics_opt6_s2026.json` `agg_iou` | 0.36421476944456344 | PASS |
| 5 | `PtwoTone` | 0.5000 | `results/p2_grading.json` `thresholds[0]` | 0.5 | PASS |
| 6 | `PtwoExtCV` | 1.048 | `results/p2_grading.json` `area_mc["extremely strong"].cv` | 1.048083816107317 | PASS |
| 7 | `PthreeArea` | 15.64 | `results/p3_stats.json` `main.area_km2` | 15.64 | PASS |
| 8 | `PthreePrec` | 0.8137 | `results/p3_stats.json` `calibration.best.precision` | 0.8137 | PASS |
| 9 | `PfourPop` | 1,906 | `results/p4_exposure.json` `exposure.population` | 1906.0 | PASS |
| 10 | `PfiveExactDist` | 7.749 | `results/p5_opt.json` `pareto[0].total_dist` | 7748905.7681861995 / 1e6 = 7.748905768 | PASS |

10/10 可回源。

## 5. 第 4 项：AI 说明与承诺书

### 5.1 `Aapmcm00000000ai.pdf`

- 页数：**2**。
- 标题：`Report on the Use of AI Tools — Aapmcm00000000`。
- 正文：`Team # apmcm00000000`、`2026 APMCM, Problem A`、`2026-11-29`。
- 工具：DeepSeek Harness（DSH）、XeLaTeX 25.12、Python 3.11.18。
- 核验表：`118 claims, 0 mismatches`；`13 figures, 0 orphaned`；`25 pages (limit 25)`；`0` 中文字符；`0` PII。
- 无图片对象。

规定字段全部命中。上一轮的 `12 figures` 已改为 **13 figures**。

### 5.2 `Aapmcm00000000cns.pdf`

- 页数：**1**。
- 页面：595.2 × 841.9 pt；文本层 0 字符；恰好 1 张 2480 × 3508 `DeviceGray` JPEG。
- 图像块 bbox：`(0, 0, 595.2, 841.9)`；覆盖面积比 **1.0**（>80%）。
- 页面内容：`2026 APMCM Control Sheet`；Problem Chosen **A**；Team **apmcm00000000**；School **[University]**；Member 1 **[Author Name]** 手写签名；日期 **November 29, 2026**；指导教师栏空白。
- 签名位于整页扫描图内，不是独立的第二个图像对象；图像覆盖满页，满足“手写签名图像存在”的检查。

## 6. 第 5 项：提交文件名

`submit/` 目录恰有 4 个文件：

```text
Aapmcm00000000.pdf
Aapmcm00000000ai.pdf
Aapmcm00000000cns.pdf
Aapmcm00000000fj.zip
```

名称逐字符匹配要求；无多余文件、无隐藏文件。

## 7. 第 6 项：跨文档计数

| 指标 | PDF | `gates.json` | `check_paper.json` | AI 说明 | 支撑文档 | 结果 |
|---|---:|---:|---:|---:|---|---|
| 正文页数 | 25 | 25 | 25 | 25 | `main.tex` `\bodypages{25}` | 一致 |
| 图数 | 13 | 13 | 13 | 13 | README/audit 13 | 一致 |
| 表数 | 23 | 23 | 23 | — | audit 23 floats | 一致 |
| claims | 118 | 118/118 | — | 118 | ledger/audit 118 | 一致 |
| 摘要词数 | 449 | 449 | 449 | — | — | 一致 |

PDF 第 1 页整页按 `check_paper.py` 的正则 `[A-Za-z][A-Za-z\-']+` 复算为 **449**；摘要正文（去掉标题、Team、Problem、Keywords）为 **426** 个字母词；去连字符后按空白切分为 **503** 个 token。`gates.json` 与 `check_paper.json` 均记录 449，三处一致。

`gates.json` 的 C1 输出仍写 `target 300-400`，但实际条件是 `m["abstract_words"] > 150`（`check_paper.py:148`），所以 449 被标记为 `[OK]`。449 超过其自称的 300–400 soft target；这是门禁阈值与目标文案不一致，属于非阻断注记，不影响本轮“三处词数一致”的结论。

## 8. 未被正文引用的两个表文件

`tables/` 共 19 个 `.tex`；`main.tex` 只引用其中 17 个。未被引用的两个文件仍存在：

### `tables/tab_ledger.tex`

- 由 `code/12_ledger.py:219` 生成。
- 完整 `longtable`，120 行（含 2 行重复表头），即 118 条 claim；标题与 Table 23 相同。
- `paper/main.tex:739` 已内联同一张 `longtable`；`tab_ledger.tex` 是独立副本，未通过 `\input` 进入正文。
- `expected_tables.sha256` 将其列为 19 张表之一，哈希校验通过。
- 性质：**生成产物 / 冗余副本**，不是缺失表。

### `tables/tab_p3_thr.tex`

- 由 `code/10_tables.py:128-139` 生成。
- 标题：`Problem 3 threshold and despeckle sensitivity around the calibrated operating point`。
- 9 行（表头 + 8 行数据）；未被任何 `.tex` 引用，PDF 中没有对应表号。
- `expected_tables.sha256` 将其列为 19 张表之一，哈希校验通过。
- 性质：**生成产物 / 未排入论文的候选表**，不是缺失表。

因此，`REPRODUCTION_AUDIT.md` 的“19 `tables/*.tex` files, several split into two floats”与 23 个表 float 的关系需要更精确表述：23 个 float = 17 个被引用表文件产生的 20 个 + `ai_usage_section.tex` 1 个 + `main.tex` 内联 2 个；另外 2 个表文件不参与编译。论文本身的 23 个表号不受影响。

## 9. 其他事实与注记

1. **Figure 5 口径已标注**：新 PDF 的 Figure 5 题注已写明 `Values are one checkpoint per architecture (seed 2026); Table 2 reports three-seed means`。上一轮“图 5 单 seed 未标注”的问题已消失。
2. **摘要 0.77 的表述**：`paper/numbers.tex:85` 的 `\PoneArchMeanGapPct` 为 0.77；`code/11_numbers.py:93-94` 用 `p1_ensemble.json` 的 `single` 分组计算，实际只有 `early7` 与 `dual_cross` 两组 v3 均值（0.829233 与 0.821494，差 0.007739）。Table 2 的三个 v1 均值 0.8265 / 0.8268 / 0.8187 的极差为 **0.81**，不是 0.77。0.77 有脚本来源，但“three architecture means”与 Table 2 的三组均值口径不一致；建议改写为“early7 与 dual_cross 的 v3 均值相差 0.77”或统一用 Table 2 的 0.81。此项不影响 118/118 与四项计数。
3. **`gates.json` 的 figure QA**：其 `figures` 段仍写 `12 figures: 12 pass`，是对 12 张栅格图的视觉抽检子集；论文、`check_paper.json`、AI 说明均为 13 张（含 `fig00_task_chain.pdf` 与 `fig02_pipeline.pdf` 两张示意图）。不是缺图。`gates.json` 的 `pack` 预览只列 PDF/CNS/zip 三件，AI PDF 为单独文件，未列入该预览。

## 10. 最终判定

- 第 1–6 项：**PASS**。
- 上一轮两处硬不一致：**均已消失**。
- 提交件层面：**PASS**。
- 非阻断注记：摘要 449 超过 300–400 soft target（C1 只判 `>150`）；摘要 0.77 的“three architecture means”与 Table 2 的 0.81 口径不一致；两个表文件为生成但未引用的冗余产物。

本轮只读核对未修改任何提交文件；本报告为唯一写入。
