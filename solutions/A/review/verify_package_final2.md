# final2 提交包独立复核

- 审计对象：`solutions/A\submit\Aapmcm00000000fj.zip`
- 包时间戳：2026-11-29 21:11:44
- 审计方式：只读；解压与编译均在 `<workspace>/2026APMCM\_repro\audit_pkg_final2`，未改动 `submit` 目录
- 审计时间：2026-11-29 21:16–21:25
- 结论：**FAIL**。6 项中 4 PASS（第 2、3、4、5 项）、2 FAIL（第 1、6 项）。功能复现全过；包卫生与文档一致性未过。

## 1. 逐项结论

| # | 检查项 | 结果 | 关键事实 |
|---|---|---|---|
| 1 | zip 条目、目录分布、卫生、绝对路径 | **FAIL** | 188 entries / 4,512,310 B；`results` 82；`results/check_paper.json` 42,699 B 仍在；3 处 `<python>` 硬编码已消失；无重名、零字节、缓存文件 |
| 2 | 解压、README、requirements、manifest、expected、reproduce、cfg | **PASS** | 188/188；README 83 行；requirements 346 B；manifest 1,106 B；expected 17 行；reproduce.ps1 6,022 B；cfg 3,135 B |
| 3 | `check_reproduction.py` | **PASS** | tables 17/17 identical；numbers 118/118 consistent；PASS；RC 0 |
| 4 | XeLaTeX 两遍 | **PASS** | RC 0/0；40 页；0 硬错误；3 个 ignored；0 overfull；19 underfull；cfg 存在 |
| 5 | `code/*.py` 编译与目录计数 | **PASS** | 61/61 py_compile；zip 计数 61/82/17/13/5/1 |
| 6 | 复现文档与行数 | **FAIL** | `results/REPRODUCTION_REPORT.md` 不存在；根报告 30 行；审计 83 行；178/13-17 等口径不一致 |

## 2. zip 条目与卫生

### 2.1 总体

- zip 文件：2,436,601 B
- 条目：188 个，全部是文件，0 个目录条目
- 解压总字节：4,512,310 B
- zip 内 comp_size 合计：2,412,557 B
- `testzip()`：None（CRC 全通过）

### 2.2 顶层分布

| 顶层 | 文件数 | 解压字节 |
|---|---:|---:|
| 根目录 | 9 | 29,302 |
| `code/` | 61 | 565,812 |
| `results/` | 82 | 1,956,238 |
| `tables/` | 17 | 17,762 |
| `figures/` | 13 | 1,806,674 |
| `paper/` | 5 | 127,683 |
| `tools/` | 1 | 8,839 |
| **合计** | **188** | **4,512,310** |

### 2.3 命名与内容卫生

- 无 `__pycache__`、`.bak`、`_tmp`、`.pyc` 条目。
- 无零字节文件。
- 无重名条目；无内容完全相同的重复文件对。
- 未命中 `<workspace>`、`C:\Users`、`<python>` 真实硬编码。
- `reproduce.ps1:27` 仍有帮助占位符 `C:\path\to\python.exe`；`REPRODUCTION_AUDIT.md:21` 仍有文档示例 `E:\...`。两者不是执行路径。
- 3 处旧 `python` 已消失：`code/run_p1.py:4` 与 `code/08_p1_eval_all.py:9` 改为 `sys.executable`；`reproduce.ps1` 改为探测 `python`。

### 2.4 QA 文件残留

lead 说 4 个 QA 文件已移动到 `review/qa/`。实际是 3 个移走、1 个残留：

- 已不在 zip：`results/fig_qa.json`、`results/gates.json`、`results/numbers_check.json`
- 仍在 zip：`results/check_paper.json` 42,699 B
- 外部 `solutions/A\review\qa\check_paper.json` 与 zip 内该文件字节相同，SHA256 均为 `4175f1476ebf2f82695ddf7ea53afa195b4f1b4962b8e98d35fa193b94b0bf37`
- `review/qa/` 确实已有全部四个文件；zip 内这一份是复制后未删的副本
- `results` 为 82 个文件；上一包 85 个，只少了上述 3 个
- `results/check_paper.json` 内含 `pages=40`、`figures=13`、`tables=23`；但 zip 内没有 `check_paper.py`，`tools/` 只有 `numbers_check.py`

### 2.5 表格目录

- zip 内 `tables/` 17 个 `.tex`，与 `expected_tables.sha256` 的 17 行一致。
- `tab_ledger.tex`（12,698 B）和 `tab_p3_thr.tex`（519 B）已不在 zip；它们位于 `solutions/A\tables\_provenance`。
- `paper/main.tex` 的 17 个 `\input{tables/...}` 目标全部存在；编译通过。

## 3. 解压与必需文件

解压到 `<workspace>/2026APMCM\_repro\audit_pkg_final2`：188/188 个文件存在，逐个字节数与 zip 记录一致，CRC 全通过。

必需文件：

| 文件 | 大小 | 行数/说明 |
|---|---:|---|
| `README.md` | 4,234 B | 83 行 |
| `requirements.txt` | 346 B | 14 行 |
| `data_manifest.json` | 1,106 B | 37 行；键 `labels/sar/optical/public/aux` |
| `expected_tables.sha256` | 1,423 B | 17 行，17 个唯一表名 |
| `reproduce.ps1` | 6,022 B | 121 行 |
| `paper/apmcmthesis.cfg` | 3,135 B | 存在 |

`README.md` 首 20 行：

```text
 1: Supporting material — APMCM 2026 Problem A
 2: ==========================================
 3:
 4: Paper: Aapmcm00000000.pdf
 5: Team: apmcm00000000
 6:
 7: What is here
 8: ------------
 9: code/       every script that produced a number, table or figure in the paper
10: results/    the JSON/CSV written by those scripts; the paper quotes these values
11: tables/     LaTeX table sources used by paper/main.tex
12: figures/    the plotted PDFs used by paper/main.tex
13: paper/      paper/main.tex, its class and configuration, numbers.tex and the AI statement
14: tools/      numbers_check.py, the independent claim checker
15: verify_inputs.py       checks the five input folders against data_manifest.json
16: check_reproduction.py  checks regenerated tables and every numeric claim
17: reproduce.ps1          staged reproduction driver (Windows PowerShell)
18: requirements.txt       Python packages and versions
19: data_manifest.json     file counts, byte totals and tree hashes for the five inputs
20: expected_tables.sha256 hashes of the 17 shipped table files (CRLF normalised)
```

## 4. `check_reproduction.py`

在解压目录运行：

```text
python check_reproduction.py
```

结果：

```text
tables: 17/17 identical
numbers: 118/118 claims consistent
verdict: PASS (table_mismatch=0, numbers_ok=True)
```

- 退出码：0
- 表哈希：17/17 与 `expected_tables.sha256` 一致
- 数字声明：118/118 与 `results/number_ledger.json` 一致

## 5. XeLaTeX 两遍编译

在 `paper/` 下运行两遍，`TMP`/`TEMP`/`TMPDIR` 均指向 `paper\_tmp`：

- 第一遍 RC：0
- 第二遍 RC：0
- 页数：40
- 以 `!` 开头的硬错误：0
- `ignored error: Infinite glue shrinkage found in box being split`：3 条（非致命，两遍均出现）
- `Warning` 行：185
- Underfull box：19
- Overfull box：0
- 第二遍 undefined references：0
- `main.pdf`：2,039,182 B
- `paper/apmcmthesis.cfg`：存在，3,135 B

PDF 对照：

- 提交的 `Aapmcm00000000.pdf`：40 页，2,039,182 B，SHA256 `00fd2c69c76c1f9e2f76c1d507aa06d6684601ac2628eab4e041e88fc1c2d65a`
- 本包编译的 `paper/main.pdf`：40 页，2,039,182 B，SHA256 `ac4ab32971846eefc7f06405b581df38685682f82d5c89f45793c49d6cf00be2`
- 40 页文本逐页 SHA 相同（汇总 `b54b4a6d...`）
- 40 页 72 dpi 渲染逐页像素差均为空
- 差异来自 PDF `creationDate`：提交版 21:12:31，本包编译版 21:17:58

因此 lead 所称“SHA 相同”未复现；**内容相同、字节不同**。

## 6. 代码编译与目录计数

- `code/*.py`：61 个，`py_compile` 61/61 通过，0 失败。
- zip 内目录计数：`code` 61、`results` 82、`tables` 17、`figures` 13、`paper` 5、`tools` 1。
- 解压后编译产生 61 个 `.pyc`，`code/` 变为 122 个文件（61 `.py` + 61 `.pyc`）；这是审计副产物，zip 内没有 `.pyc`。
- 编译后 `paper/` 变为 12 个文件（新增 `.aux/.log/.out/.pdf/.toc` 等）；zip 内仍是 5 个。

## 7. 复现文档与计数一致性

### 7.1 文件存在性

- `results/REPRODUCTION_REPORT.md`：**不存在**
- `REPRODUCTION_REPORT.md`（根目录）：存在，30 行，3,745 B
- `REPRODUCTION_AUDIT.md`（根目录）：存在，83 行，7,308 B
- `README.md`：83 行，4,234 B

### 7.2 审计文档口径

`REPRODUCTION_AUDIT.md:7` 写：

> about 2.4 MB (debug/QA scratch files excluded); 13 figures and 23 table floats (17 shipped tables/*.tex files; three files each hold two floats); 118/118 numeric claims verified.

但 `results/check_paper.json` 仍在包内，故“debug/QA scratch files excluded”与事实不符。

`REPRODUCTION_AUDIT.md:12` 写：

> 178 entries, 4,229,787 B uncompressed: code/ (52 .py), results/ (82 JSON/CSV in the shipped package; the first extraction had 113 files), figures/ (12 PDF at first extraction; the final package carries 13 ...), one 6-line README.md.

这里的 82 是当前 `results/` 数，但 178 entries、4,229,787 B、52 `.py`、12 PDF、6-line README 都是旧包/首次解压的数字，与当前 188 entries、4,512,310 B、61 `.py`、13 PDF、83 行 README 不一致；段落没有清楚标成“历史包”。

`REPRODUCTION_AUDIT.md:83` 写：

> `check_paper.py` reads the same counts from the compiled PDF.

zip 内没有 `check_paper.py`，只有 `results/check_paper.json`；该脚本不在包内，读者无法按文档复跑这一步。

### 7.3 17 张表的比对口径

- `README.md:72` 写：`13/17 shipped tables byte-identical`
- `REPRODUCTION_REPORT.md:29` 写：`13 张完全一致；3 张因重训随机性不同...；tab_ledger ... 已移出随包清单`
- 13 + 3 = 16；`tab_ledger` 不在当前 17 张随包表内，因此至少还有 1 张随包表没有被归类。
- `REPRODUCTION_REPORT.md:28` 把 `tab_p3_thr.tex` 列为“全部字节相同”，但该文件不在 zip 内；它在 `solutions/A\tables\_provenance`。

### 7.4 已确认正确的计数

- 355 个 `\newcommand`，225 个被引用，130 个未引用；`README.md:73` 与审计一致。
- 23 个 table float 确认：`paper/main.tex` 内 `table` + `longtable` 2 个、AI 声明表 1 个、17 个 table 输入文件贡献 20 个（`tab_data_dict.tex`、`tab_hyper.tex`、`tab_validation.tex` 各 2 个），合计 23。
- 13 张 figure PDF 确认。

### 7.5 次要事实

`reproduce.ps1:4` 注释写“six ensemble members”，但 `$trainConfigs` 实际列出 15 项；`README.md:72` 又写“15 members”。这是注释/文档不一致，不影响脚本执行。

## 8. 前次 FAIL 项是否消失

| 前次 FAIL 项 | 本次事实 | 判定 |
|---|---|---|
| 3 处 `python` 硬编码 | `run_p1.py:4`、`08_p1_eval_all.py:9` 改为 `sys.executable`；`reproduce.ps1` 探测 `python`；全包无 `<python>` | **已消失** |
| 4 个 QA 文件残留 | 3 个已移走；`results/check_paper.json` 仍在，且与 `review/qa/` 副本字节相同 | **未完全消失** |
| `tables` 19→17、`expected_tables` 17 | `tables` 17、`expected_tables` 17 行；`tab_ledger`/`tab_p3_thr` 已移出 zip | **已消失** |
| README/审计计数更新为 17 表、355 宏/225 引用 | 17 表、355/225 已写入；但 `13/17` 与报告“13 一致 + 3 不同”不闭合；审计仍留 178 等旧计数 | **部分消失** |
| `results/REPRODUCTION_REPORT.md` 不存在 | 仍不存在；仅根目录 `REPRODUCTION_REPORT.md` 30 行 | **未消失** |
| 提交 PDF 与包编译 PDF SHA 相同 | 字节 SHA 不同（`00fd...` vs `ac4a...`）；文本与渲染像素相同，差异仅 creationDate | **未复现该声明** |

## 9. 最终判定

**FAIL**：4 PASS / 2 FAIL。

- **功能复现通过**：解压完整；`check_reproduction` 17/17 + 118/118；XeLaTeX 两遍 0 硬错误、40 页；61/61 脚本可编译。
- **包卫生未过**：`results/check_paper.json` 是上一轮明确要求移走的 QA 文件，当前仍在；`results` 82 而非清理后的 81。
- **文档一致性未过**：`results/REPRODUCTION_REPORT.md` 仍缺；审计文档仍含“QA 已排除”的失实表述、旧包 178 entries 等未标注的历史数字，以及不存在的 `check_paper.py` 引用；`13/17` 与报告“13 一致 + 3 不同”不闭合，且报告引用了不在包内的 `tab_p3_thr.tex`。

`submit` 目录未被本次审计修改。