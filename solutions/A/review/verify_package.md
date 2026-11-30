# 提交包独立审计报告（verify_package）

- 审计对象：`solutions/A\submit\Aapmcm00000000fj.zip`
- 审计时间：2026-11-29 18:37 起（UTC+8）
- 审计方式：只读打开 zip；解压副本写入 `<workspace>/2026APMCM\_repro\audit_pkg`（可删除重建）；提交目录只读，未写入。
- 工具：CPython 3.11.18（`python`）、MiKTeX-XeTeX 4.16（MiKTeX 25.12）、PyMuPDF。
- 判定口径：PASS = 该项未发现不符合项；FAIL = 该项发现至少一个不符合项，逐条列出。只报事实，不修改提交包。

## 结论总览

| # | 检查项 | 结果 | 关键数字 |
|---:|---|---|---|
| 1 | zip 条目、目录分布与卫生检查 | **FAIL** | 195 entries；4,565,806 B；1 处绝对路径字符串；1 对内容重复文件 |
| 2 | 解压与必需文件 | **PASS** | 195/195 CRC 对；4/4 必需文件存在 |
| 3 | `check_reproduction.py` | **PASS** | tables 19/19 identical；numbers 118/118 consistent；exit 0 |
| 4 | XeLaTeX 连编两遍 | **PASS** | RC 0 / 0；0 个 LaTeX error（3 条 TeX ignored error）；40 pages；`paper/apmcmthesis.cfg` 存在 |
| 5 | `code/*.py` 编译与目录计数 | **PASS** | 61/61 py_compile 通过；code/results/tables/figures/paper/tools = 61/87/19/13/5/1 |
| 6 | 复现文档 | **FAIL** | `results/REPRODUCTION_REPORT.md` 不存在；`REPRODUCTION_AUDIT.md` 存在，83 行 |

**汇总：4 项 PASS（2、3、4、5），2 项 FAIL（1、6）。**

---

## 1. zip 条目、目录分布与卫生检查

### 1.1 总量

| 指标 | 值 |
|---|---:|
| zip 文件大小 | 2,446,952 B |
| 条目总数 | 195 |
| 文件条目 | 195 |
| 目录条目 | 0 |
| 解压总字节（file_size 求和） | 4,565,806 B |
| 压缩后条目字节（compress_size 求和） | 2,422,076 B |
| 压缩比（解压/zip 文件） | 1.866 : 1 |
| `ZipFile.testzip()` | OK（无 CRC 错误） |

### 1.2 顶层目录分布

| 顶层 | 文件数 | 解压字节 |
|---|---:|---:|
| `<root>`（根目录散文件） | 9 | 29,410 |
| `code/` | 61 | 565,793 |
| `figures/` | 13 | 1,806,674 |
| `paper/` | 5 | 127,528 |
| `results/` | 87 | 1,996,583 |
| `tables/` | 19 | 30,979 |
| `tools/` | 1 | 8,839 |
| **合计** | **195** | **4,565,806** |

根目录 9 个文件：

| 文件 | 字节 |
|---|---:|
| `README.md` | 4,191 |
| `REPRODUCTION_AUDIT.md` | 7,221 |
| `REPRODUCTION_REPORT.md` | 3,773 |
| `check_reproduction.py` | 2,171 |
| `data_manifest.json` | 1,106 |
| `expected_tables.sha256` | 1,587 |
| `reproduce.ps1` | 6,068 |
| `requirements.txt` | 346 |
| `verify_inputs.py` | 2,947 |

扩展名分布：`.json` 87、`.py` 64、`.tex` 22、`.pdf` 13、`.md` 3、`.csv` 1、`.ps1` 1、`.txt` 1、`.sha256` 1、`.cls` 1、`.cfg` 1，共 195。

### 1.3 卫生检查

| 检查项 | 命中数 | 结果 |
|---|---:|---|
| 路径含 `__pycache__` | 0 | 清洁 |
| 路径含 `.bak` | 0 | 清洁 |
| 路径含 `_tmp` | 0 | 清洁 |
| 路径含 `.pyc` | 0 | 清洁 |
| 零字节文件 | 0 | 清洁 |
| 重复条目名（同一路径出现两次） | 0 | 清洁 |
| 条目名含绝对路径/盘符 | 0 | 清洁 |
| 内容完全相同的文件组 | 1 组（2 个文件） | **命中** |
| 内容含 `<workspace>` / `C:\Users` | 1 处 | **命中** |

**内容重复（MD5 相同，大小 26,241 B）：**

- `results/p5_opt.json`
- `results/p5_opt_dem_rebuilt.json`

二者字节完全相同，MD5 均为 `9e3bb86354141d2ecf17b0ade7b57d80`。除此之外未发现其他内容重复组。

**绝对路径字符串（1 处）：**

- `REPRODUCTION_REPORT.md:3`：复现目录：``<workspace>/2026APMCM\_repro\FULL_FINAL``（从 ``submit/Aapmcm00000000fj.zip`` 解压到空目录，仅以官方三套数据 + 公开数据 + ``_work/A`` 为输入）
- 未发现 `C:\Users` 或 `C:/Users`；未发现条目名（zip 内部路径）含 `<workspace>`。

**本项判定：FAIL。** 理由：绝对路径检查命中 1 处；另有 1 对内容完全相同文件。`__pycache__`、`.bak`、`_tmp`、`.pyc`、零字节文件、重复条目名均为 0。

---

## 2. 解压与必需文件

解压目标：`<workspace>/2026APMCM\_repro\audit_pkg`（先删除旧目录再新建）。解压后逐条比对 195 个条目的 CRC32 与字节数：

| 指标 | 值 |
|---|---:|
| 解压条目 | 195 |
| 缺失文件 | 0 |
| CRC/字节数不符 | 0 |
| 解压结果 | **成功（195/195 一致）** |

### 2.1 `README.md` 首 20 行

```text
Supporting material — APMCM 2026 Problem A
==========================================

Paper: Aapmcm00000000.pdf
Team: apmcm00000000

What is here
------------
code/       every script that produced a number, table or figure in the paper
results/    the JSON/CSV written by those scripts; the paper quotes these values
tables/     LaTeX table sources used by paper/main.tex
figures/    the plotted PDFs used by paper/main.tex
paper/      paper/main.tex, its class and configuration, numbers.tex and the AI statement
tools/      numbers_check.py, the independent claim checker
verify_inputs.py       checks the five input folders against data_manifest.json
check_reproduction.py  checks regenerated tables and every numeric claim
reproduce.ps1          staged reproduction driver (Windows PowerShell)
requirements.txt       Python packages and versions
data_manifest.json     file counts, byte totals and tree hashes for the five inputs
expected_tables.sha256 hashes of the 19 table files (CRLF normalised)
```

（`README.md` 共 83 行 / 4,191 B。）

### 2.2 必需文件

| 文件 | 存在 | 大小 | 备注 |
|---|---|---:|---|
| `requirements.txt` | 是 | 346 B | numpy/scipy/pandas/scikit-learn/statsmodels/matplotlib/rasterio/pyshp/pymupdf/torch/pulp，含版本 |
| `data_manifest.json` | 是 | 1,106 B | 可解析 JSON；5 个输入组：labels/sar/optical/public/aux |
| `expected_tables.sha256` | 是 | 1,587 B | 19 行、19 个唯一表名 |
| `reproduce.ps1` | 是 | 6,068 B | PowerShell 复现驱动 |

**本项判定：PASS。** 解压成功，195/195 CRC 一致；上述 4 个文件均存在。

---

## 3. `check_reproduction.py`

执行命令（工作目录为解压根目录）：

```powershell
& 'python' check_reproduction.py
```

输出（19 个表全部 `[ OK ]`，此处保留完整表清单）：

```text
[ OK ] tab_data_dict.tex
[ OK ] tab_hyper.tex
[ OK ] tab_ledger.tex
[ OK ] tab_p1.tex
[ OK ] tab_p1_buckets.tex
[ OK ] tab_p1_ens.tex
[ OK ] tab_p1_landcover.tex
[ OK ] tab_p2.tex
[ OK ] tab_p2_fusion.tex
[ OK ] tab_p3.tex
[ OK ] tab_p3_censored.tex
[ OK ] tab_p3_thr.tex
[ OK ] tab_p4.tex
[ OK ] tab_p5.tex
[ OK ] tab_p5_exposure.tex
[ OK ] tab_p5_maprobust.tex
[ OK ] tab_p5_sites.tex
[ OK ] tab_uncertainty_budget.tex
[ OK ] tab_validation.tex
tables: 19/19 identical
numbers: 118/118 claims consistent

verdict: PASS (table_mismatch=0, numbers_ok=True)
```

| 项 | 结果 |
|---|---|
| tables | 19/19 identical |
| numbers | 118/118 claims consistent |
| verdict | PASS |
| 退出码 | 0 |

**本项判定：PASS。** `expected_tables.sha256` 的 19 个表全部按 CRLF→LF 归一化后哈希一致；`code/verify_numbers.py` 报告 118/118 条数字声明一致。

---

## 4. XeLaTeX 连编两遍

执行目录：`<workspace>/2026APMCM\_repro\audit_pkg\paper`。环境变量 `TMP`、`TEMP`、`TMPDIR` 均指向 `paper\_tmp`；`PATH` 前置 `<miktex>\miktex\miktex\bin\x64`。

```powershell
$env:TMP  = '<workspace>/2026APMCM\_repro\audit_pkg\paper\_tmp'
$env:TEMP = $env:TMP
$env:TMPDIR = $env:TMP
xelatex -interaction=nonstopmode main.tex   # 第 1 遍
xelatex -interaction=nonstopmode main.tex   # 第 2 遍
```

| 指标 | 第 1 遍 | 第 2 遍 |
|---|---:|---:|
| 返回码（RC） | 0 | 0 |
| 以 `!` 开头的错误行 | 0 | 0 |
| `LaTeX Error` 出现次数 | 0 | 0 |
| `ignored error` 行数 | 3 | 3 |
| `Output written` 页数 | 40 | 40 |

- 最终 `paper/main.pdf`：**40 页 / 2,038,969 B**。
- `paper/apmcmthesis.cfg`：**存在**，3,135 B；同目录 `apmcmthesis.cls` 13,415 B。
- 日志统计：184 行含 `Warning`（主要是 `hyperref` 的 `Token not allowed in a PDF string`）；`undefined` 引用 0；`Overfull` 0；`Underfull` 19。
- 日志另有 3 行 `ignored error: Infinite glue shrinkage found in box being split`（出现在第 10–13 页附近）；TeX 标记为 ignored，未中断编译，RC 仍为 0。
- 交叉核对：提交目录的 `Aapmcm00000000.pdf` 也是 40 页 / 2,038,969 B；两者 SHA-256 不同（`f9bb2cc4…` vs `77493416…`），但页数与字节数一致。

**本项判定：PASS。** 两遍均 RC=0；0 个以 `!` 开头的 LaTeX 错误（另有 3 条 TeX `ignored error`，未中断）；40 页；`apmcmthesis.cfg` 存在。

---

## 5. `code/*.py` 编译与目录计数

### 5.1 py_compile

- `code/` 下 `.py` 文件：**61 个**；非 `.py` 文件：0 个。
- 逐个调用 `py_compile.compile(..., doraise=True)`：**61/61 通过，0 失败**。
- 说明：此项只验证语法编译，不验证第三方依赖导入或运行期行为。

### 5.2 目录文件数（按 zip 条目统计）

| 目录 | 文件数 | 构成 |
|---|---:|---|
| `code/` | 61 | 61 个 `.py` |
| `results/` | 87 | 86 个 `.json` + 1 个 `.csv` |
| `tables/` | 19 | 19 个 `.tex` |
| `figures/` | 13 | 13 个 `.pdf` |
| `paper/` | 5 | `main.tex`、`numbers.tex`、`ai_usage_section.tex`、`apmcmthesis.cls`、`apmcmthesis.cfg` |
| `tools/` | 1 | `numbers_check.py` |

注：编译后在解压副本的 `paper/` 下新增了 `main.aux`、`main.log`、`main.out`、`main.pdf`、`main.toc` 5 个构建产物，因此该副本当前为 10 个文件；**zip 包内 `paper/` 仍为 5 个文件**。

**本项判定：PASS。** 61 个 Python 文件全部通过语法编译；各目录文件数与 zip 清单一致。

---

## 6. 复现文档

| 文件 | 是否存在 | 行数 | 字节 |
|---|---|---:|---:|
| `results/REPRODUCTION_REPORT.md` | **否** | — | — |
| `REPRODUCTION_AUDIT.md`（根目录） | 是 | 83 | 7,221 |
| `REPRODUCTION_REPORT.md`（根目录，附加核查） | 是 | 30 | 3,773 |

行数口径：UTF-8 解码后 `splitlines()`；两个存在的文件均以换行结尾，因此与 LF 计数一致（83 / 30）。

`REPRODUCTION_AUDIT.md` 开头：

```text
# Reproduction audit — what breaks when the supporting zip is the only input

The audit started from `Aapmcm00000000fj.zip` alone, extracted into an empty folder, with
the official attachments linked read-only under `data/`. Every claim below was observed by
running the scripts, not by reading them.
```

**本项判定：FAIL。** 任务点名的 `results/REPRODUCTION_REPORT.md` 不存在；`REPRODUCTION_AUDIT.md` 存在，83 行。复现报告实际位于根目录 `REPRODUCTION_REPORT.md`（30 行），不在 `results/` 下。

附注（内容核对）：`REPRODUCTION_AUDIT.md` 第 7 行写 “Current package (2026-11-29): 195 entries”；第 12 行回顾 “178 entries, 4,229,787 B uncompressed”，并注明是 “at first extraction”。前者与当前 zip 的 195 entries 一致；后者是早期提取阶段的记录，与当前 4,565,806 B 不同，阅读时需区分。

---

## 7. 总体结论

- **PASS：** 第 2、3、4、5 项。
- **FAIL：** 第 1、6 项。
- 不影响复现的关键结果：`check_reproduction.py` 为 PASS（tables 19/19、numbers 118/118、exit 0）；XeLaTeX 两遍均 RC=0、0 个 LaTeX error（3 条 TeX ignored error）、40 页。
- 第 1 项的两处命中均为静态字符串/重复内容，未在本次执行链中造成失败；第 6 项是文档位置与任务点名路径不一致。
- 审计过程产生的证据文件：`<workspace>/2026APMCM\_repro\zip_audit.json`、`check_reproduction.txt`、`xelatex_pass1.txt`、`xelatex_pass2.txt`、`audit_pkg\paper\main.log`。

---

## 附录 A：zip 全部 195 个条目

按顶层分组；字节为解压后大小。

| # | 条目路径 | 解压字节 |
|---:|---|---:|
| | **<root>/** | |
| 1 | `README.md` | 4,191 |
| 2 | `REPRODUCTION_AUDIT.md` | 7,221 |
| 3 | `REPRODUCTION_REPORT.md` | 3,773 |
| 4 | `check_reproduction.py` | 2,171 |
| 5 | `data_manifest.json` | 1,106 |
| 6 | `expected_tables.sha256` | 1,587 |
| 7 | `reproduce.ps1` | 6,068 |
| 8 | `requirements.txt` | 346 |
| 9 | `verify_inputs.py` | 2,947 |
| | **code/** | |
| 10 | `code/00_common.py` | 9,676 |
| 11 | `code/00a_build_cache.py` | 2,613 |
| 12 | `code/00b_audit.py` | 1,609 |
| 13 | `code/00c_build_dem.py` | 3,787 |
| 14 | `code/00d_build_pop.py` | 1,790 |
| 15 | `code/00e_fetch_dem.py` | 1,521 |
| 16 | `code/01_p1_train.py` | 13,004 |
| 17 | `code/01b_p1_train_v2.py` | 8,063 |
| 18 | `code/01c_compare_v1v2.py` | 3,292 |
| 19 | `code/02_p1_eval.py` | 3,724 |
| 20 | `code/03_p2_grading.py` | 11,696 |
| 21 | `code/04_p3_hengzhou.py` | 16,727 |
| 22 | `code/05_p4_exposure.py` | 11,369 |
| 23 | `code/06_p5_opt.py` | 18,044 |
| 24 | `code/07_figures.py` | 15,713 |
| 25 | `code/08_p1_eval_all.py` | 2,945 |
| 26 | `code/09_figures_p1p2.py` | 20,130 |
| 27 | `code/09b_fig_qualitative.py` | 6,216 |
| 28 | `code/10_tables.py` | 13,369 |
| 29 | `code/11_numbers.py` | 25,947 |
| 30 | `code/12_ledger.py` | 19,851 |
| 31 | `code/13_backfill_train.py` | 1,888 |
| 32 | `code/14_ensemble.py` | 5,957 |
| 33 | `code/14_p2_fusion_variants.py` | 3,679 |
| 34 | `code/14b_ensemble_v3.py` | 5,531 |
| 35 | `code/15_adaptive.py` | 6,822 |
| 36 | `code/16_area_estimator.py` | 7,616 |
| 37 | `code/17_area_metrics.py` | 3,242 |
| 38 | `code/18_tta.py` | 4,894 |
| 39 | `code/19_std_diag.py` | 2,071 |
| 40 | `code/20_tab_ens.py` | 2,982 |
| 41 | `code/21_p4_weights.py` | 4,625 |
| 42 | `code/22_tab_sites.py` | 1,789 |
| 43 | `code/23_landcover.py` | 5,458 |
| 44 | `code/24_tab_landcover.py` | 1,687 |
| 45 | `code/25_p5_budget.py` | 3,690 |
| 46 | `code/26_p5_sens.py` | 12,636 |
| 47 | `code/27_p5_maprobust_award.py` | 1,643 |
| 48 | `code/30_couple_p4.py` | 20,382 |
| 49 | `code/31_couple_p5.py` | 24,580 |
| 50 | `code/32_couple_table.py` | 32,426 |
| 51 | `code/40_sparse.py` | 27,457 |
| 52 | `code/41_domain_calib.py` | 25,698 |
| 53 | `code/42_conformal.py` | 21,126 |
| 54 | `code/43_scenario.py` | 19,166 |
| 55 | `code/44_common.py` | 3,812 |
| 56 | `code/44a_series.py` | 11,176 |
| 57 | `code/44b_temporal.py` | 14,112 |
| 58 | `code/44c_narrow.py` | 16,441 |
| 59 | `code/44d_reconcile.py` | 16,270 |
| 60 | `code/45_p3_decompose.py` | 5,331 |
| 61 | `code/46_dem_sensitivity.py` | 4,337 |
| 62 | `code/46_p1_attrib.py` | 7,529 |
| 63 | `code/47_censored_mix.py` | 9,028 |
| 64 | `code/48_tab_censored.py` | 1,964 |
| 65 | `code/50_make_task_chain.py` | 3,087 |
| 66 | `code/51_make_uncertainty_cascade.py` | 3,313 |
| 67 | `code/figstyle.py` | 8,129 |
| 68 | `code/members.py` | 1,238 |
| 69 | `code/run_p1.py` | 1,177 |
| 70 | `code/verify_numbers.py` | 718 |
| | **figures/** | |
| 71 | `figures/fig00_task_chain.pdf` | 46,626 |
| 72 | `figures/fig01_study_area.pdf` | 178,585 |
| 73 | `figures/fig02_pipeline.pdf` | 35,304 |
| 74 | `figures/fig03_p3_water_maps.pdf` | 45,214 |
| 75 | `figures/fig04_p3_sensitivity.pdf` | 49,551 |
| 76 | `figures/fig05_p4_exposure.pdf` | 42,503 |
| 77 | `figures/fig06_p5_pareto.pdf` | 52,715 |
| 78 | `figures/fig07_p1_training.pdf` | 39,862 |
| 79 | `figures/fig08_p1_metrics.pdf` | 37,287 |
| 80 | `figures/fig09_p1_qualitative.pdf` | 414,786 |
| 81 | `figures/fig10_p1_uncertainty.pdf` | 34,906 |
| 82 | `figures/fig11_p1_split.pdf` | 74,916 |
| 83 | `figures/fig12_p2_grading.pdf` | 754,419 |
| | **paper/** | |
| 84 | `paper/ai_usage_section.tex` | 2,307 |
| 85 | `paper/apmcmthesis.cfg` | 3,135 |
| 86 | `paper/apmcmthesis.cls` | 13,415 |
| 87 | `paper/main.tex` | 96,037 |
| 88 | `paper/numbers.tex` | 12,634 |
| | **results/** | |
| 89 | `results/check_paper.json` | 42,706 |
| 90 | `results/couple_table.json` | 7,099 |
| 91 | `results/data_audit.json` | 1,015 |
| 92 | `results/eval_table.csv` | 3,123 |
| 93 | `results/eval_table.json` | 6,711 |
| 94 | `results/fig09_tiles.json` | 362 |
| 95 | `results/fig12_pass.json` | 149 |
| 96 | `results/fig_qa.json` | 1,778 |
| 97 | `results/gates.json` | 4,150 |
| 98 | `results/gates_new.json` | 3,241 |
| 99 | `results/number_ledger.json` | 15,829 |
| 100 | `results/numbers_check.json` | 21,882 |
| 101 | `results/p1_adaptive.json` | 90,253 |
| 102 | `results/p1_area_estimator.json` | 16,016 |
| 103 | `results/p1_area_metrics.json` | 2,638 |
| 104 | `results/p1_attrib.json` | 4,276 |
| 105 | `results/p1_conformal.json` | 12,005 |
| 106 | `results/p1_ensemble.json` | 35,845 |
| 107 | `results/p1_ensemble_repro.json` | 439 |
| 108 | `results/p1_ensemble_v3.json` | 48,187 |
| 109 | `results/p1_landcover.json` | 2,081 |
| 110 | `results/p1_metrics_dual_concat_s2026.json` | 59,443 |
| 111 | `results/p1_metrics_dual_concat_s2027.json` | 59,447 |
| 112 | `results/p1_metrics_dual_concat_s2028.json` | 59,432 |
| 113 | `results/p1_metrics_dual_cross_s2026.json` | 59,440 |
| 114 | `results/p1_metrics_dual_cross_s2026_v3.json` | 59,309 |
| 115 | `results/p1_metrics_dual_cross_s2027.json` | 59,374 |
| 116 | `results/p1_metrics_dual_cross_s2027_v3.json` | 59,377 |
| 117 | `results/p1_metrics_dual_cross_s2028.json` | 59,307 |
| 118 | `results/p1_metrics_dual_cross_s2028_v3.json` | 59,369 |
| 119 | `results/p1_metrics_early7_s2026.json` | 59,366 |
| 120 | `results/p1_metrics_early7_s2026_v2.json` | 59,342 |
| 121 | `results/p1_metrics_early7_s2026_v3.json` | 59,345 |
| 122 | `results/p1_metrics_early7_s2027.json` | 59,354 |
| 123 | `results/p1_metrics_early7_s2027_v2.json` | 59,352 |
| 124 | `results/p1_metrics_early7_s2027_v3.json` | 59,369 |
| 125 | `results/p1_metrics_early7_s2028.json` | 59,429 |
| 126 | `results/p1_metrics_early7_s2028_v2.json` | 59,322 |
| 127 | `results/p1_metrics_early7_s2028_v3.json` | 59,416 |
| 128 | `results/p1_metrics_opt6_s2026.json` | 58,983 |
| 129 | `results/p1_metrics_sar1_s2026.json` | 59,266 |
| 130 | `results/p1_sparse.json` | 98,551 |
| 131 | `results/p1_split_balance.json` | 273 |
| 132 | `results/p1_std.json` | 632 |
| 133 | `results/p1_train_dual_concat_s2026.json` | 311 |
| 134 | `results/p1_train_dual_concat_s2027.json` | 311 |
| 135 | `results/p1_train_dual_concat_s2028.json` | 311 |
| 136 | `results/p1_train_dual_cross_s2026.json` | 309 |
| 137 | `results/p1_train_dual_cross_s2026_v3.json` | 806 |
| 138 | `results/p1_train_dual_cross_s2027.json` | 307 |
| 139 | `results/p1_train_dual_cross_s2027_v3.json` | 810 |
| 140 | `results/p1_train_dual_cross_s2028.json` | 309 |
| 141 | `results/p1_train_dual_cross_s2028_v3.json` | 809 |
| 142 | `results/p1_train_early7_s2026.json` | 300 |
| 143 | `results/p1_train_early7_s2026_v2.json` | 800 |
| 144 | `results/p1_train_early7_s2026_v3.json` | 800 |
| 145 | `results/p1_train_early7_s2027.json` | 300 |
| 146 | `results/p1_train_early7_s2027_v2.json` | 798 |
| 147 | `results/p1_train_early7_s2027_v3.json` | 802 |
| 148 | `results/p1_train_early7_s2028.json` | 300 |
| 149 | `results/p1_train_early7_s2028_v2.json` | 798 |
| 150 | `results/p1_train_early7_s2028_v3.json` | 801 |
| 151 | `results/p1_train_opt6_s2026.json` | 297 |
| 152 | `results/p1_train_sar1_s2026.json` | 297 |
| 153 | `results/p1_tta.json` | 5,316 |
| 154 | `results/p2_fusion_variants.json` | 1,444 |
| 155 | `results/p2_grading.json` | 4,622 |
| 156 | `results/p3_censored.json` | 4,060 |
| 157 | `results/p3_decompose.json` | 3,458 |
| 158 | `results/p3_domain_calib.json` | 30,674 |
| 159 | `results/p3_stats.json` | 17,765 |
| 160 | `results/p40_narrow.json` | 23,622 |
| 161 | `results/p40_reconcile.json` | 32,467 |
| 162 | `results/p40_series.json` | 12,479 |
| 163 | `results/p40_temporal.json` | 69,384 |
| 164 | `results/p4_exposure.json` | 4,209 |
| 165 | `results/p4_grade.json` | 19,488 |
| 166 | `results/p4_scenario.json` | 16,692 |
| 167 | `results/p4_weights.json` | 1,955 |
| 168 | `results/p5_budget.json` | 2,741 |
| 169 | `results/p5_dem_sens.json` | 1,939 |
| 170 | `results/p5_exposure_compare.json` | 254 |
| 171 | `results/p5_grade.json` | 39,820 |
| 172 | `results/p5_opt.json` | 26,241 |
| 173 | `results/p5_opt_dem_rebuilt.json` | 26,241 |
| 174 | `results/p5_opt_exposure.json` | 26,227 |
| 175 | `results/p5_sens.json` | 8,626 |
| | **tables/** | |
| 176 | `tables/tab_data_dict.tex` | 2,055 |
| 177 | `tables/tab_hyper.tex` | 2,143 |
| 178 | `tables/tab_ledger.tex` | 12,698 |
| 179 | `tables/tab_p1.tex` | 1,265 |
| 180 | `tables/tab_p1_buckets.tex` | 664 |
| 181 | `tables/tab_p1_ens.tex` | 941 |
| 182 | `tables/tab_p1_landcover.tex` | 791 |
| 183 | `tables/tab_p2.tex` | 967 |
| 184 | `tables/tab_p2_fusion.tex` | 486 |
| 185 | `tables/tab_p3.tex` | 492 |
| 186 | `tables/tab_p3_censored.tex` | 1,290 |
| 187 | `tables/tab_p3_thr.tex` | 519 |
| 188 | `tables/tab_p4.tex` | 800 |
| 189 | `tables/tab_p5.tex` | 749 |
| 190 | `tables/tab_p5_exposure.tex` | 449 |
| 191 | `tables/tab_p5_maprobust.tex` | 766 |
| 192 | `tables/tab_p5_sites.tex` | 702 |
| 193 | `tables/tab_uncertainty_budget.tex` | 1,243 |
| 194 | `tables/tab_validation.tex` | 1,959 |
| | **tools/** | |
| 195 | `tools/numbers_check.py` | 8,839 |
