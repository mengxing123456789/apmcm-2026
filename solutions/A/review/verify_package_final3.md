# final3 提交包最终复核

- 审计对象：`solutions/A\submit\Aapmcm00000000fj.zip`
- 包时间戳：2026-11-29 21:33:22
- 审计方式：只读；解压与编译在 `<workspace>/2026APMCM\_repro\audit_pkg_final3`，未改动 `submit` 目录
- 审计时间：2026-11-29 21:35–21:38
- 结论：**PASS**。四项指定修复均已核对通过；功能复现与包卫生均通过。仅有一处文字说明差异（见 §5），不构成包内容或复现失败。

## 1. 四项修复核对

| 项 | 结果 | 证据 |
|---|---|---|
| QA 文件与 `results` 清理 | **PASS** | 4 个 QA 文件均不在 zip；`results` 81；`check_paper.json` 不存在；`tables` 17；`expected_tables.sha256` 17 |
| 审计文档历史计数 | **PASS（有一处文字说明差异）** | `REPRODUCTION_AUDIT.md:12` 已写“first extraction (2026-11-27) had 178 entries…”，明确标为历史；当前 `README.md` 实测 83 行 |
| 17 张表口径与 `tab_p3_thr` | **PASS** | `REPRODUCTION_REPORT.md:29` 改为“14 张完全一致；3 张不同”；`README.md:72` 为 `14/17`；第 28 行不再列 `tab_p3_thr` |
| 根目录唯一复现报告 | **PASS** | 根 `REPRODUCTION_REPORT.md` 30 行 / 3,726 B；`results/REPRODUCTION_REPORT.md` 不存在；`README.md:72` 指向根目录该文件 |

## 2. zip 条目与目录

- zip 文件：2,425,464 B
- 条目：187 个，全部是文件，0 个目录条目
- 解压总字节：4,469,627 B
- zip 内 comp_size 合计：2,401,544 B
- `testzip()`：None（CRC 全通过）

| 顶层 | 文件数 | 解压字节 |
|---|---:|---:|
| 根目录 | 9 | 29,318 |
| `code/` | 61 | 565,812 |
| `results/` | 81 | 1,913,539 |
| `tables/` | 17 | 17,762 |
| `figures/` | 13 | 1,806,674 |
| `paper/` | 5 | 127,683 |
| `tools/` | 1 | 8,839 |
| **合计** | **187** | **4,469,627** |

卫生检查：

- 无 `__pycache__`、`.bak`、`_tmp`、`.pyc` 条目。
- 无零字节文件。
- 无重名条目；无内容完全相同的重复文件对。
- 未命中 `<workspace>`、`C:\Users`、`<python>`。
- `reproduce.ps1` 中只剩帮助占位符 `C:\path\to\python.exe`；`REPRODUCTION_AUDIT.md:21` 的 `E:\...` 是文档示例，均不是执行路径。

## 3. QA 文件、results 与 tables

- `results/`：81 个文件。
- 4 个 QA 文件均不在 zip：`check_paper.json`、`fig_qa.json`、`gates.json`、`numbers_check.json`。
- `results/check_paper.json`：不存在。
- `results/REPRODUCTION_REPORT.md`：不存在（按 lead 说明，根目录报告是唯一副本）。
- `tables/`：17 个 `.tex`；`expected_tables.sha256` 17 行 / 17 个唯一表名。
- `tab_ledger.tex` 与 `tab_p3_thr.tex` 不在 zip；已位于 `solutions/A\tables\_provenance`。
- `paper/main.tex` 的 17 个 table 输入全部存在。

## 4. 解压与必需文件

解压到 `<workspace>/2026APMCM\_repro\audit_pkg_final3`：187/187 个文件存在，字节数与 zip 记录一致，CRC 全通过。

| 文件 | 大小 | 行数/说明 |
|---|---:|---|
| `README.md` | 4,234 B | 83 行 |
| `requirements.txt` | 346 B | 14 行 |
| `data_manifest.json` | 1,106 B | 37 行；键 `labels/sar/optical/public/aux` |
| `expected_tables.sha256` | 1,423 B | 17 行 |
| `reproduce.ps1` | 6,022 B | 121 行 |
| `paper/apmcmthesis.cfg` | 3,135 B | 存在 |
| `REPRODUCTION_AUDIT.md` | 7,343 B | 83 行 |
| `REPRODUCTION_REPORT.md` | 3,726 B | 30 行 |

`README.md` 中与本次核对相关的行：

- 第 20 行：`expected_tables.sha256 hashes of the 17 shipped table files`
- 第 72 行：`REPRODUCTION_REPORT.md independent full-run report (15 members, 14/17 shipped tables byte-identical)`
- 第 73 行：`paper/numbers.tex 355 macros defined; 225 referenced by the manuscript`
- 第 74 行：`tables/*.tex 17 shipped table sources`
- 第 75 行：`figures/*.pdf 13 figure PDFs`

## 5. 审计文档与报告

### 5.1 历史计数

`REPRODUCTION_AUDIT.md:12`：

> The first extraction (2026-11-27) had 178 entries / 4,229,787 B uncompressed: `code/` (52 `.py`), `results/` (82 JSON/CSV in the shipped package; the first extraction had 113 files), `figures/` (12 PDF at first extraction; the final package carries 13 ...), one 6-line `README.md`.

- 178 entries / 4,229,787 B / 52 `.py` / 12 PDF / 6-line README 已明确归入 2026-11-27 首提取，不再作为当前包数字。
- 当前包实测：187 entries / 4,469,627 B / 61 `.py` / 13 PDF / 83 行 README。
- 该历史段仍写 `results/` 82（当前 81）和 `one 6-line README`（当前 83 行），但均在该“first extraction (2026-11-27)”段落下，属于历史事实。
- lead 说“并注明当前 README 83 行”；审计文档没有逐字写这句话。当前 `README.md` 本身实测 83 行，且历史段没有声称当前 README 是 6 行。该差异属于文字说明，不影响当前包计数正确性。

### 5.2 QA 声明与 `check_paper.py`

- `REPRODUCTION_AUDIT.md:7` 写“debug/QA scratch files excluded”；当前 zip 内 4 个 QA 文件确实都不存在，声明与事实一致。
- `REPRODUCTION_AUDIT.md:83` 已改为“the compiled PDF and the manuscript give the same counts”，不再引用 `check_paper.py`；zip 内也确实没有该脚本。

### 5.3 17 张表口径

`REPRODUCTION_REPORT.md:29`：

> 随包 17 张表逐字节比对：14 张完全一致；3 张因重训随机性不同——`tab_p1.tex`、`tab_p1_buckets.tex`、`tab_p2.tex`；`tab_ledger` 为内联台账的副本，已移出随包清单。

- 14 + 3 = 17，与 `README.md:72` 的 `14/17` 一致。
- `REPRODUCTION_REPORT.md:28` 的 P3–P5 列表不再包含 `tab_p3_thr.tex`。
- `tab_p3_thr.tex` 不在 zip 内，已位于 `A\tables\_provenance`；报告不再把它称作随包表。

## 6. 功能复现

### 6.1 `check_reproduction.py`

在解压目录运行：

```text
tables: 17/17 identical
numbers: 118/118 claims consistent

verdict: PASS (table_mismatch=0, numbers_ok=True)
```

- 退出码：0
- 17 张表全部与 `expected_tables.sha256` 一致
- 118/118 个数字声明与 `results/number_ledger.json` 一致

### 6.2 XeLaTeX 两遍

在 `paper/` 下运行两遍，`TMP`/`TEMP`/`TMPDIR` 指向 `paper\_tmp`：

- 第一遍 RC：0
- 第二遍 RC：0
- 页数：40
- 以 `!` 开头的硬错误：0
- `ignored error: Infinite glue shrinkage found in box being split`：3 条（非致命）
- `Warning` 出现次数：184
- Underfull box：19
- Overfull box：0
- 第二遍 undefined references：0
- `main.pdf`：2,039,181 B
- `paper/apmcmthesis.cfg`：存在，3,135 B

PDF 对照：

- 提交 `Aapmcm00000000.pdf`：40 页，2,039,181 B，SHA256 `365497d65b9de350dcf53da3e49d66a58c8446f71e7e1a3c2130e5e86bebca9e`
- 本包编译 `paper/main.pdf`：40 页，2,039,181 B，SHA256 `9b26f659618ff8392df35d31b549cd98d443d886b2fdff88b5d0b2976f1dc993`
- 40 页文本逐页相同（汇总 SHA `3f23c222...`）
- 字节 SHA 不同；差异来自 PDF 元数据/生成时间，不影响页数与内容

### 6.3 Python 编译

- `code/*.py`：61 个，`py_compile` 61/61 通过，0 失败。
- 解压目录编译产生 `code/__pycache__/` 61 个 `.pyc`；zip 内没有 `__pycache__` 或 `.pyc`。
- zip 内 `paper/` 5 个文件；编译后新增 aux/log/out/pdf/toc 等，未回写 zip。

## 7. 结论

**PASS**。

- 第 1 项：QA 文件全部移出，`results` 81，`check_paper.json` 不存在；PASS。
- 第 2 项：178 entries 已标为 2026-11-27 首提取历史；当前 README 83 行；仅有“未逐字写当前 83 行”的文字说明差异，PASS。
- 第 3 项：报告改为 14 张一致 + 3 张不同，`README` 为 14/17，不再列 `tab_p3_thr`；PASS。
- 第 4 项：根目录 `REPRODUCTION_REPORT.md` 是唯一副本，`results/REPRODUCTION_REPORT.md` 不存在，README 已按根目录描述；PASS。
- 功能复现：`check_reproduction` 17/17 + 118/118 PASS；XeLaTeX 两遍 0 硬错误、40 页；61/61 脚本可编译。
- 未发现新的包卫生或复现问题。`submit` 目录未被本次审计修改。