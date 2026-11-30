# 提交包独立复核（最终包）

- 审计对象：`solutions/A\submit\Aapmcm00000000fj.zip`
- 包时间戳：2026-11-29 20:53:06
- 审计方式：只读检查提交目录；解压与编译全部在 `<workspace>/2026APMCM\_repro` 下完成
- 解压目录：`<workspace>/2026APMCM\_repro\audit_pkg_final`（全新目录）
- 结论：**FAIL**（6 项中 4 项 PASS，2 项 FAIL）

## 逐项结论

| # | 检查项 | 结果 | 关键数字 |
|---|---|---|---|
| 1 | zip 条目、目录分布、重复/绝对路径/调试文件 | **FAIL** | 193 entries；4,553,353 B；results=85（不是约 55）；3 个 `<python>` 硬编码；4 个 QA 文件仍在 |
| 2 | 全新解压与必需文件 | **PASS** | 193/193 CRC 与字节一致；README 83 行；requirements 346 B；manifest 1,106 B；sha256 19 行；ps1 6,068 B |
| 3 | `check_reproduction.py` | **PASS** | tables 19/19；numbers 118/118；verdict PASS；RC=0 |
| 4 | 干净解压后 XeLaTeX 两遍 | **PASS** | RC 0/0；40 页；0 个硬错误；3 个 ignored error；0 overfull；19 underfull |
| 5 | `code/*.py` 编译与目录计数 | **PASS** | 61/61 py_compile；code/results/tables/figures/paper/tools = 61/85/19/13/5/1 |
| 6 | 复现文档存在性与计数一致性 | **FAIL** | `results/REPRODUCTION_REPORT.md` 不存在；`REPRODUCTION_AUDIT` 的 QA 排除声明与实物不符 |

## 1. zip 条目与卫生检查

### 1.1 总量

| 项 | 实测 |
|---|---:|
| zip 文件大小 | 2,445,302 B |
| 条目总数 | 193 |
| 文件条目 | 193 |
| 目录条目 | 0 |
| 解压后总字节 | 4,553,353 B |
| `zipfile.testzip()` | `None`（无 CRC 错误） |

### 1.2 顶层目录分布

| 顶层 | 文件数 | 解压字节 |
|---|---:|---:|
| `<root>` | 9 | 29,350 |
| `code` | 61 | 565,793 |
| `results` | 85 | 1,984,035 |
| `tables` | 19 | 30,979 |
| `figures` | 13 | 1,806,674 |
| `paper` | 5 | 127,683 |
| `tools` | 1 | 8,839 |
| **合计** | **193** | **4,553,353** |

### 1.3 重复、空文件、调试文件

- 重复条目名：0。
- 大小写不敏感重名：0。
- 内容完全相同的重复文件（按 SHA-256 分组）：**0 对**。
- 零字节文件：0。
- `__pycache__`、`.bak`、`_tmp`、`.pyc`：0。
- `fig_qa_patch*`、`fix*`、`gates_new*`、`logs/`：0。
- **仍有 4 个 QA/检查产物留在 `results/`：**
  - `results/check_paper.json`（42,699 B，论文版面检查结果）
  - `results/fig_qa.json`（1,778 B，12 张图的视觉 QA 记录）
  - `results/gates.json`（4,137 B，format/numbers/figures/pack 门禁输出）
  - `results/numbers_check.json`（21,882 B，逐条数字核对输出）
- `results` 文件数：**85**，不是领队消息中的“约 55”。与上一包 87 相比只减少 2 个：`fig12_pass.json`、`gates_new.json`。
- `results/p5_opt.json`（21,671 B）与 `results/p5_opt_dem_rebuilt.json`（21,673 B）已不再完全相同，旧的字节重复已消除。

### 1.4 绝对路径字符串

精确扫描结果：

| 字符串 | 命中数 | 位置 |
|---|---:|---|
| `<workspace>` / `<workspace>` | 0 | — |
| `C:\Users` / `C:/Users` | 0 | — |
| `<python>` | 3 | `reproduce.ps1`、`code/08_p1_eval_all.py`、`code/run_p1.py` |
| 文档中的 `E:\...` 示例 | 1 | `REPRODUCTION_AUDIT.md:21`（描述旧缺陷的示例，不是具体用户路径） |

3 个 `<python>` 的具体位置：

- `reproduce.ps1:23`：`"python"`；这是候选列表的第一项，找不到时会回退到 `Get-Command python`，本机可用。
- `code/run_p1.py:4`：`PY = r"python"`；无回退。
- `code/08_p1_eval_all.py:9`：`PY = r"python"`；无回退；该脚本是 `reproduce.ps1` 的 `04_eval` 阶段，换机器或换 `-Python` 参数时仍会调用这个硬编码路径。

结论：用户点名的 `<workspace>`、`C:\Users` 已清零；但“绝对路径”并未完全清零，且其中一处位于实际会被调用的评估脚本中。

### 1.5 未被引用的表源

- `tables/tab_ledger.tex`（约 8 KB）没有被 `paper/main.tex` 或任何其他 `.tex` 通过 `\input` 引用。
- `paper/main.tex:739-870` 已内联同一张 `longtable`；`tab_ledger.tex` 与内联版本只差外层 `{\small ...}`，属于未使用的近似副本。
- `expected_tables.sha256` 仍把它列为 19 张表之一并通过校验，但它不进入编译后的论文。

## 2. 全新解压与必需文件

解压到 `<workspace>/2026APMCM\_repro\audit_pkg_final`，逐文件核对：

- 193/193 个文件存在，字节数全部一致。
- 193/193 个文件 CRC 全部一致。
- 解压失败/缺失文件：0。

必需文件：

| 文件 | 存在 | 字节 | 行数/说明 |
|---|---|---:|---|
| `README.md` | 是 | 4,191 | 83 行 |
| `requirements.txt` | 是 | 346 | 14 行 |
| `data_manifest.json` | 是 | 1,106 | 37 行；键 `labels/sar/optical/public/aux` |
| `expected_tables.sha256` | 是 | 1,587 | 19 行；19 个唯一表名 |
| `reproduce.ps1` | 是 | 6,068 | 122 行 |
| `paper/apmcmthesis.cfg` | 是 | 3,135 | 71 行 |

`paper/` 内 5 个文件：`main.tex`、`numbers.tex`、`apmcmthesis.cls`、`apmcmthesis.cfg`、`ai_usage_section.tex`。

`README.md` 前 20 行：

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
20: expected_tables.sha256 hashes of the 19 table files (CRLF normalised)
```

## 3. `check_reproduction.py`

执行命令（在解压包根目录）：

```text
python check_reproduction.py
```

结果：

```text
tables: 19/19 identical
numbers: 118/118 claims consistent

verdict: PASS (table_mismatch=0, numbers_ok=True)
```

退出码：**0**。

19 张表全部 `[ OK ]`；`code/verify_numbers.py` 输出 `118/118 claims consistent`。

## 4. 干净解压后的 XeLaTeX 两遍

- 工作目录：`...\audit_pkg_final\paper`
- 编译器：MiKTeX 25.12，XeTeX 4.16
- `TMP=TEMP=TMPDIR=paper\_tmp`
- 编译前删除 `main.aux/log/out/toc/pdf`，从干净状态开始。

| 项 | 结果 |
|---|---:|
| 第 1 遍 RC | 0 |
| 第 2 遍 RC | 0 |
| 页数 | 40 |
| 以 `!` 开头的硬错误 | 0 |
| `ignored error:`（Infinite glue shrinkage） | 3 |
| Overfull | 0 |
| Underfull | 19 |
| Undefined references | 0 |
| 含 `Warning` 的行 | 184 |
| 生成的 `main.pdf` | 2,039,182 B |

`paper/apmcmthesis.cfg`：存在，3,135 B。

提交目录的 `Aapmcm00000000.pdf` 也是 40 页、2,039,182 B；与本次干净编译的 PDF 字节数相同，SHA-256 不同（编译时间/内部 ID 差异）。两遍编译后 `Output written on main.pdf (40 pages).` 均出现。

## 5. `code/*.py` 编译与目录计数

- `code/*.py`：61 个。
- `py_compile` 通过：**61/61**。
- 失败：0。
- 目录文件数（zip 内）：

```text
code     61
results  85
tables   19
figures  13
paper     5
tools     1
```

说明：`paper` 的 5 个是 zip 内原始文件；编译后新增 `main.aux`、`main.log`、`main.out`、`main.pdf`、`main.toc` 等中间产物，不计入 zip 计数。全包 `.py` 共 64 个：`code/` 61 + 根目录 2 + `tools/` 1。

## 6. 复现文档与计数一致性

### 6.1 存在性与行数

| 文件 | 存在 | 字节 | 行数 |
|---|---|---:|---:|
| `results/REPRODUCTION_REPORT.md` | **否** | — | — |
| `REPRODUCTION_AUDIT.md`（根） | 是 | 7,207 | 83 |
| `REPRODUCTION_REPORT.md`（根） | 是 | 3,727 | 30 |

用户点名的 `results/REPRODUCTION_REPORT.md` 不存在；根目录另有一份 `REPRODUCTION_REPORT.md`。

### 6.2 README 计数

| README 声明 | 实物 | 判定 |
|---|---|---|
| 19 个 `tables/*.tex` | 19 个 | 数量一致 |
| 13 个 figure PDF（11 数据图 + 2 示意图） | 13 个 PDF；`fig00_task_chain`、`fig02_pipeline` 为示意图 | 数量一致 |
| `paper/numbers.tex` 355 个 macros “used by the manuscript” | 355 个 `\newcommand`；论文/表格中按名称引用 225 个，130 个未被引用 | 定义数一致；“used”表述不准确 |
| `REPRODUCTION_REPORT.md` 15/19 表逐字节一致 | 根报告确实写 15/19 | 一致 |
| `data_manifest.json` 五个输入目录 | 5 个键 | 一致 |

### 6.3 `REPRODUCTION_AUDIT.md` 计数

- “Current package (2026-11-29): about 2.4 MB；13 figures；23 table floats（19 个 `tables/*.tex`，several split into two floats）；118/118”：
  - 2.4 MB：实测 2,445,302 B，量级一致。
  - 13 figures：一致。
  - 23 table floats：编译源中确为 23 个（`main.tex` 1 个 `table` + 1 个内联 `longtable`；18 个被 `\input` 的表文件共 21 个 `table`）。数字一致，但解释不准确：
    - 不是“one file holds two floats”；实际有 3 个表文件各含 2 个 `table`：`tab_data_dict.tex`、`tab_hyper.tex`、`tab_validation.tex`。
    - `tab_ledger.tex` 是第 19 个表文件，但未被 `main.tex` 引用，不贡献编译后的 float；23 个 float 的来源不是“19 个文件直接相加”。
  - 118/118：`check_reproduction.py` 实测一致。
- “debug/QA scratch files excluded”：与实物不符。`results/` 仍有 `check_paper.json`、`fig_qa.json`、`gates.json`、`numbers_check.json` 四个 QA/检查产物。
- 第 1 节“178 entries, 4,229,787 B uncompressed: code/ (52 .py), results/ (113 JSON/CSV), figures/ (12 PDF at first extraction; final 13), one 6-line README.md”：
  - 这是旧包的首次解压快照，不是当前包：当前为 193 entries、4,553,353 B、61 个 `code/*.py`、85 个 results 文件、13 个 PDF、83 行 README。
  - 该节标题“What the submitted zip contained”容易被读成当前包；文中没有把它明确标成“旧包/已被最终包取代”。

## 7. 最终判定

- **PASS**：解压完整性、必需文件、`check_reproduction.py`（19/19 + 118/118）、干净 XeLaTeX（40 页、0 硬错误）、`py_compile`（61/61）。
- **FAIL**：
  1. `results` 仍为 85 个，不是约 55 个；仍有 4 个 QA/检查文件，`REPRODUCTION_AUDIT.md` 的“debug/QA scratch files excluded”不成立。
  2. 仍有 3 处 `python` 硬编码；其中 `code/08_p1_eval_all.py:9` 无回退，属于可移植性缺陷。
  3. `results/REPRODUCTION_REPORT.md` 不存在。
  4. `REPRODUCTION_AUDIT.md` 的 23 float 解释（“one file holds two floats”）与实物不符；第 1 节旧包计数未标为历史。
  5. `README.md` 的“355 macros used”与实测 225 个被引用不一致；`tab_ledger.tex` 未被引用。

> 本次只读审计未修改 `submit/` 下任何文件；解压、编译与日志均写入 `_repro/`，报告写入 `review/verify_package_final.md`。