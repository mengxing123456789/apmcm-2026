# APMCM 2026 A 题论文第二轮修复清单

> 给另一个会话直接执行。只改 `paper/`、`tables/`、`submit/` 的正文/附件，以及 `code/21_p4_weights.py` 与它生成的 `results/p4_weights.json`；不改 P1/P2/P3/P5 的既有结果，不重训模型，不改原始数据。
>
> 当前基线：`paper/main.pdf` / `submit/Aapmcm00000000.pdf`，40 页 = 封面 1 + 目录 1 + 正文 25 + 附录 A-1–A-13；`check_paper.json`：body 25、figures 12、tables 18、references 13；`verify_numbers.py` 117/117。按本清单修改后，正文必须仍是 25 页。

---

## 0. 一句话

这一版只差两处会被评委复算的硬伤：**P2 代价公式**与**P4 五项指数的旧四项权重敏感性**。按下面步骤改完即可提交；不要动 P1/P2/P3/P5 的数值结论。

---

## 1. P0-A：P2 代价公式（`paper/main.tex`）

### 1.1 现状

`paper/main.tex:385`：

```tex
Let $a$ be the reference grade and $k$ the predicted grade, with $a,k\in\{1,2,3,4\}$ from general to extremely strong.
```

`paper/main.tex:387-388`：

```tex
C(a,k)=w_{\mathrm{under}}(a)\,|a-k|^2,\qquad
w_{\mathrm{under}}=(0,\,1,\,1.5,\,4),
```

按这组定义，`a=1`（reference=general）时 `w_under(a)=0`，所以反向代价是 0，不是 `:390` 写的 9。

`code/03_p2_grading.py` 的 `cost_matrix()` 实际是：

```python
C[a,k] = d*d * (w_under[k] if a < k else 1.0)
```

其中 `a = assigned (predicted)`、`k = reference`；所以 `C[general, extremely strong] = 4×3² = 36`，`C[extremely strong, general] = 1×3² = 9` 是对的。

### 1.2 改成

把 `:385` 改成：

```tex
Let $a$ be the assigned (predicted) grade and $k$ the reference grade, with $a,k\in\{1,2,3,4\}$ from general to extremely strong.
```

把 `:387-388` 改成：

```tex
C(a,k)=|a-k|^2\cdot\bigl(w_{\mathrm{under}}(k)\ \text{if }a<k\text{ else }1\bigr),
\qquad w_{\mathrm{under}}=(0,\,1,\,1.5,\,4),
```

`:390` 的“36 vs 9”不用改，改完后正好与代码及 `results/p2_grading.json` 的 `cost_matrix` 一致。

### 1.3 验收

- `grep -n "w_{\\\\mathrm{under}}(a)" paper/main.tex` 零命中。
- `grep -n "assigned (predicted)" paper/main.tex` 命中。
- 人工复算：`C(1,4)=36`，`C(4,1)=9`。

---

## 2. P0-B：P4 五项指数与旧四项权重（`paper/main.tex` + `code/21_p4_weights.py`）

### 2.1 文字修改

`paper/main.tex:472`：

```tex
A composite index combines four normalised components:
```

改成：

```tex
A composite index combines five normalised components:
```

`paper/main.tex:476` 的：

```tex
... so a component measured in people, in square metres, in kilometres of road and in decibels enter on a common scale.
```

改成：

```tex
... so a component measured in people, in square metres, in kilometres of road, in decibels, and a flooded fraction enter on a common scale.
```

并在 `Eq. (10)` 后补一句定义（可直接放在 `:476` 句首）：

```tex
Here $F_c$ is the flooded share of cell $c$; the other four terms are the percentile ranks of population, built-up surface, road length and relative VV drop.
```

`paper/main.tex:482` 整句删除：

```tex
The index excludes flood fraction, slope and facilities; see Appendix~\ref{app:recon}.
```

`paper/main.tex:707` 与 `:709` 是两段几乎重复的“five terms are…”段落。保留 `:709`（它定义了 `F_c`，并说明医院/避难所为何为零），删除 `:707` 整段：

```tex
\paragraph{What the index does and does not include.} The five terms are ... 
```

如果删除后附录 13.9 显得突兀，可把 `:709` 的段名改为 `What the index does and does not include`，但正文只保留一段。

### 2.2 重写 `code/21_p4_weights.py`

当前文件仍是四项：

```python
W_BASE = dict(pop=0.40, built=0.30, road=0.15, inten=0.15)
```

改为五项：

```python
W_BASE = dict(pop=0.35, built=0.25, road=0.15, inten=0.15, flood=0.10)
SCENARIOS = {
    "base": W_BASE,
    "equal": dict(pop=0.20, built=0.20, road=0.20, inten=0.20, flood=0.20),
    "pop_only": dict(pop=1.0, built=0.0, road=0.0, inten=0.0, flood=0.0),
    "pop_built": dict(pop=0.5, built=0.5, road=0.0, inten=0.0, flood=0.0),
    "people_first": dict(pop=0.70, built=0.10, road=0.10, inten=0.10, flood=0.0),
}
```

`load()` 增加：

```python
flood = np.array([float(r["flood_fraction"]) for r in rows])
return rows, dict(pop=pop, built=built, road=road, inten=inten, flood=flood)
```

`composite()` 增加第五项：

```python
def composite(parts, w):
    return (w["pop"] * rank01(parts["pop"])
            + w["built"] * rank01(parts["built"])
            + w["road"] * rank01(parts["road"])
            + w["inten"] * rank01(parts["inten"])
            + w["flood"] * rank01(parts["flood"]))
```

`growth` 只缩放 `pop`，不用改；`out["weights"]` 自然变成五项。

### 2.3 重跑并刷新宏

在 `solutions/A` 下：

```powershell
$PY = 'python'
& $PY code\21_p4_weights.py
& $PY code\11_numbers.py
```

`11_numbers.py` 会从新的 `results/p4_weights.json` 自动重写：

```text
\PfourEqOverlap
\PfourEqShift
\PfourEqCells
\PfourPopOnlyOverlap
```

按当前 `work/p4_grid.csv` 616 个淹没格、同一 `rank01` 复算，预期是：

| 宏 | 旧值（四项） | 新值（五项） |
|---|---:|---:|
| `PfourEqOverlap` | 7 | **8** |
| `PfourEqShift` | 18 | **6** |
| `PfourEqCells` | 389 | **390** |
| `PfourPopOnlyOverlap` | 1 | **0** |

不要手改 `numbers.tex`；必须让 `11_numbers.py` 生成。

### 2.4 验收

- `results/p4_weights.json` 的 `weights` 有 5 个键：`pop/built/road/inten/flood`。
- `paper/numbers.tex` 的四个宏等于上表新值。
- `grep -n "four normalised" paper/main.tex` 零命中。
- `grep -n "excludes flood fraction" paper/main.tex` 零命中。
- `grep -c "five terms are" paper/main.tex` 为 1（不是 2）。

---

## 3. P1：AI 说明与页眉（形式项）

### 3.1 `submit/AI工具使用详情说明.docx`

1. 第二段 `Team Aapmcm00000000` → `Team#apmcm00000000`。
2. 第 4 节表格最后一行：

```text
Body page count within the official limit — 25 pages (limit 25, excludes summary and contents)
```

改成：

```text
Body page count (team target) — 25 pages (excludes summary and contents)
```

3. 用 Word 或 LibreOffice 重新导出为 `submit/AI工具使用详情说明.pdf`，文件名保持完全一致（不要叫 `AI工具使用详情.pdf`）。

### 3.2 `AI_USAGE.md:48`

把“`Body page count within official limit 25 pages (limit 25)`”改成“`Body page count (team target): 25 pages; APMCM rules set no page cap`”。

### 3.3 `paper/main.tex:166`

AI 脚注：

```tex
AI tools were used for language editing and code drafting; ...
```

改成：

```tex
AI tools were used for code scaffolding, debugging, format checking and language polishing; ...
```

`paper/ai_usage_section.tex` 已经是这个口径，不用改。

### 3.4 不要做

- 不要在正文逐节加 AI 标注；按用户口径，AI 只做重复性工具。
- 不要改 `refai` 文献条目。
- 不要动 `AI_USAGE.pdf`（根目录旧版）与 `AI_USAGE.tex`；它们不是提交件，避免混用。

---

## 4. 重编译与提交件

```powershell
$PY = 'python'
$env:PATH = '<miktex>\miktex\miktex\bin\x64;' + $env:PATH
cd 'solutions/A\paper'
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
Copy-Item main.pdf '..\submit\Aapmcm00000000.pdf' -Force
```

然后：

```powershell
cd 'solutions/A'
& $PY code\verify_numbers.py
```

**验收门槛**：

- `main.pdf` = **40 页**：封面 1 + 目录 1 + 正文 25 + 附录 A-1–A-13；
- `results/check_paper.json`：`body_pages=25`、`total_pages=40`、`figures=12`、`tables=18`、`references=13`；
- `verify_numbers.py`：117/117；
- `main.log` 无 undefined reference/citation；
- `submit/Aapmcm00000000.pdf` 与 `paper/main.pdf` 字节一致（除 PDF 元数据外）；
- `submit/AI工具使用详情说明.pdf` 首行 `Team#apmcm00000000`；
- `submit/Aapmcm00000000fj.zip` 若包含 paper 源码，重新打包；若只含代码/结果，可不动。

最后重跑 21:33 版本对应的 `check_paper` / `gates`，不要提交 `gates.json` 里 15:52 的 39 页旧结果。

---

## 5. 不要改的部分

- P1 的 six-member、all-water/all-dry 基线、`tab_p1_ens` 的百分比：已经对了。
- P2 的融合对照表 `tab_p2_fusion.tex`：不要改数值。
- P3 的 `15.64 / 6.51 / 1.80 / 6.51–22.99` 四数口径：不要改。
- P5 的 `tab_p5_exposure`：不要改数值。
- `submit/Aapmcm00000000cns.pdf` 的签名：按用户“一个人、签名先不管”的口径暂不处理；若提交前有时间，再补手写签名扫描件。

---

## 6. 完成后回报

回报四项即可：

1. P2 公式改动后的两行文本；
2. `p4_weights.json` 的新 `weights` 与四个宏新值；
3. `main.pdf` 页数与 `verify_numbers` 结果；
4. 哪些文件被修改（完整路径）。
