# APMCM 2026 A 题 合规 / 版式 / 复现审计记录

- 审计对象：`solutions/A`
- 审计方式：只读检查 `main.tex`、`main.pdf`、`apmcmthesis.cls`、`ai_usage_section.tex`、`AI_USAGE.md/.tex/.pdf`、`tables/`、`code/`、`submit/`；PDF 使用 PyMuPDF 提取文本核对。
- 审计时未修改论文任何源文件；本文件为审计记录。
- 分级口径：P0 = 资格/硬性合规风险；P1 = 影响可信度或必须修改；P2 = 文字/版式小错或提示。

## 0. 结论总览

| # | 审计项 | 判定 | 级别 | 最小修复 |
|---|---|---|---|---|
| 1.1 | 正文逐处标注 AI 生成内容 | 不成立 | **P0** | 在受 AI 影响段落逐处加脚注/边注，写明工具、版本、对应交互编号 |
| 1.2 | 参考文献列出 AI 工具 | 不成立 | **P0** | 在 `thebibliography` 增加 DeepSeek Harness 条目，补版本、开发机构、使用日期 |
| 1.3 | 单独提交“AI工具使用详情”PDF | 需核查（本地缺失/内容不完整） | **P0（条件）** | 将附录 13.1 连同完整表 11 导出为 `AI工具使用详情.pdf`，放入 `submit/` 并单独上传 |
| 1.4 | `ai_usage_section.tex` 声明范围 | 需核查 | **P1** | 缩小“所有建模决策均为作者”的表述，或补充 AI 仅提供候选/草稿、作者复核的说明 |
| 1.5 | `AI_USAGE.md` 口径 | 不成立 / 不一致 | **P1/P2** | 与附录 13.1 统一工具角色、交互记录、核验数字 |
| 2 | PDF 页眉队名 | 成立（仅目录页无页眉） | P2 | 无必须修改；若要求每页页眉，目录页加 `\thispagestyle{frontmatterstyle}` |
| 3 | PDF 页数与结构 | 成立 | P2（通过） | 无 |
| 4 | Table 12 水面积表注 | 成立（表注缺失） | **P1** | 增加 raw VV、未中值滤波、未清理、未归一化的表注 |
| 5.1 | p22 Figure 12 图例 Domianted | 不成立（当前版本未发现） | P2 | 无；如需保留，核对旧版图源 |
| 5.2 | “256×256pixels” | 成立 | P2 | `\PatchSize$\times$\PatchSize pixels` 改为 `\PatchSize$\times$\PatchSize{} pixels` |
| 5.3 | §4.1 “four-stage … 24,48,96,192,256” | 成立 | P2 | 改为 five-stage，或删除 256 与 fifth stage 的表述 |
| 5.4 | `main.tex:476` 悬空句 | 成立 | P2 | 将句号改为逗号并并入前句，写成 `change, where $m_i=1$ ...` |

---

## 1. 官方 AI 规定与资格风险

依据：[APMCM 2026 官方通知](https://m.saikr.com/contest/notice_detail/50212)第 2、6、7、8(3) 条。

### 1.1 正文逐处 AI 标注：不成立 — P0

`solutions/A\paper\main.tex` 全文未发现 AI 生成内容标注；唯一的 AI 说明位于附录 13.1：`main.tex:639-640` 引入 `ai_usage_section.tex`，PDF 第 28 页（A-1）显示“13.1 Report on Use of AI Tools”。这不属于第 6 条要求的“正文相应位置”。

**证据：**

- `paper\main.tex:639`：`\section{Appendix}`
- `paper\main.tex:640`：`\input{ai_usage_section.tex}`
- PDF p28（A-1）：“XIII. Appendix / 13.1 Report on Use of AI Tools”
- `paper\ai_usage_section.tex:18-27`：表 11 明确列出 AI 参与的五次交互，包括“Draft a PyTorch Dataset and training loop…”、“Suggest metrics beyond pixel accuracy…”、“Rewrite this methods paragraph…”。

**最小修复：** 在受 AI 影响的段落逐处加脚注/边注（至少覆盖表 11 第 1、3、4 行对应成果所在段落），写明“AI-assisted: DeepSeek Harness, 2026-11 build，对应附录表 11 第 N 行”；仅靠附录 13.1 不满足第 6 条。

### 1.2 参考文献 AI 工具条目：不成立 — P0

`main.tex:608-633` 的 `thebibliography` 共 12 条 `\bibitem`，逐条检查均无 DeepSeek Harness 或其他 AI 工具；官方要求的“[编号]工具名称，版本/型号，开发机构/公司，使用日期”格式未出现。

**证据：**

- `paper\main.tex:608`：`\begin{thebibliography}{99}`
- `paper\main.tex:609-631`：12 条 `\bibitem`（ref7、ref1、ref6、ref5、ref2、ref3、ref4、ref12、ref11、ref8、ref10、ref9）
- `paper\main.tex:633`：`\end{thebibliography}`
- 全文无 `DeepSeek` / `AI` 工具 bibitem。

**最小修复：** 增加一条（示例，开发机构按实际填写）：

```latex
\bibitem{ai-tool} DeepSeek Harness (DSH), 2026-11 build, [开发机构/公司], 2026-11-27.
```

并在正文引用该条目。

### 1.3 单独提交“AI工具使用详情”PDF：需核查（条件性 P0）

`solutions/A\AI_USAGE.pdf` 存在，2 页，标题为“Report on the Use of AI Tools — Aapmcm00000000”，文件名不是“AI工具使用详情”。`submit` 目录仅有 `Aapmcm00000000.pdf`、`Aapmcm00000000cns.pdf`、`Aapmcm00000000fj.zip`、`README.md`；压缩包内也没有 `AI_USAGE.pdf` 或同名中文说明。若赛方要求随包单独上传，当前交付包缺失；若已通过其他入口上传，则需核查上传状态。

**证据：**

- `solutions/A\AI_USAGE.pdf`：2 页，标题“Report on the Use of AI Tools — Aapmcm00000000”
- `solutions/A\AI_USAGE.tex:18-19`：自称“standalone version of the report that also appears as Appendix 13.1”
- `submit\` 目录文件：`Aapmcm00000000.pdf`、`Aapmcm00000000cns.pdf`、`Aapmcm00000000fj.zip`、`README.md`
- `submit\Aapmcm00000000fj.zip` 条目中无 `AI_USAGE.pdf` / `AI工具使用详情`

**独立 PDF 内容完整性：不成立 — P0（若作为第 7 条所指文件）。** `AI_USAGE.pdf` 第 1–2 页没有附录 13.1 表 11 中的五条关键提示词与回复、采纳内容及人工修改记录；仅列了 Language editing、Code review、Format checking、Figure review 四类概括。按第 7 条“关键交互记录（重要提示词与回复）、采纳内容和人工修改情况”的要求，内容不完整。

**最小修复：** 将 `ai_usage_section.tex` 连同表 11 的完整五条提示词/回复导出为 `AI工具使用详情.pdf`（补开发机构、精确版本/日期），放入 `submit/` 根目录，并在赛方独立入口上传。

### 1.4 `paper/ai_usage_section.tex` 声明范围：需核查 — P1

`ai_usage_section.tex:7` 称 AI 仅用于“implementation, debugging and language editing”，并称“Every modelling decision... is ours”。但 `:18-27` 表 11 明确列出：AI “Draft a PyTorch Dataset and training loop…”、诊断 Monte Carlo dropout 方差为零、“Suggest metrics beyond pixel accuracy…”、“Rewrite this methods paragraph…”。其中指标建议涉及结果分析口径，训练循环代码属于实现环节，与“所有核心决策均为作者独立完成”的表述存在张力，需核查第 2 条“核心模型/算法/结果分析独立完成”的实质符合性。

**证据：**

- `paper\ai_usage_section.tex:7`：使用范围表述及“Every modelling decision... is ours”
- `paper\ai_usage_section.tex:18-27`：表 11 五次交互
- `paper\ai_usage_section.tex:34`：称未用 AI 生成结果、选模型、选阈值或写讨论

**最小修复：** 将“Every modelling decision... is ours”改为与表 11 一致的分工描述：AI 提供代码草稿、诊断建议、候选指标与文字润色，最终模型选择、指标取舍、数值生成与结果解释由作者复核并负责；不要使用排除一切 AI 参与的绝对表述。

### 1.5 `AI_USAGE.md` 口径：不成立 / 不一致 — P1/P2

`AI_USAGE.md:6-7` 自称是附录 13.1 的独立版本；但 `:13` 的工具表写“drafting, editing, code review, format checking”，`:21-30` 的实际工作清单只有 Language editing、Code review、Format checking、Figure review，未出现 drafting，且附录 `ai_usage_section.tex:7` 写的是 implementation/debugging/language editing，三处范围不一致。另 `AI_USAGE.md:45` 写“90 claims, 0 mismatches”，`submit/README.md:47` 写“108/108 claims consistent”，需核查是否为不同统计口径；若是同一核验，则数字矛盾。

**证据：**

- `AI_USAGE.md:6-7`：自称独立版本
- `AI_USAGE.md:13`：role 字段“drafting, editing, code review, format checking”
- `AI_USAGE.md:21-30`：实际清单无 drafting、无 debugging
- `AI_USAGE.md:45`：`90 claims, 0 mismatches`
- `submit\README.md:47`：`108/108 claims consistent`

**最小修复：** 以附录 13.1 为唯一基准重写 `AI_USAGE.md`：删除或补充“drafting”，统一为 implementation/debugging/language editing/code review/format checking；补充表 11 的五条关键提示词与回复；将 90/108 的统计口径写清，若同一核验则统一数字。

**资格风险判断：存在明确 P0 风险。** 至少第 6 条的正文标注与参考文献 AI 条目两项均缺失；按第 8(3) 条“不符合要求视为违规、取消评奖资格”的口径，属于资格性风险，不是普通版式问题。

---

## 2. 页眉队名

**成立（错误串已消除）— P2（仅目录页无页眉）**

- `paper\main.tex:74`：`pdfauthor={Team Aapmcm00000000}`。
- `paper\main.tex:79`：`\renewcommand{\team}{Team Aapmcm00000000}`，覆盖模板默认值。
- `paper\apmcmthesis.cls:137`：默认值确为 `\newcommand{\team}{Team \#\ \tzmcm@tokens@baominghao}`，若未覆盖会生成“Team # …”；当前已被 `main.tex:79` 覆盖。
- PDF 实测：39 页中 38 页含“Team Aapmcm00000000”；检索“Team#”与“Team #”均为 0 次。唯一无该页眉的是 PDF 第 2 页目录页，原因是 `main.tex:94` 将 `plain` 样式清空（`\fancypagestyle{plain}{\fancyhf{}}`）。这不是错误队名；若赛规要求目录页也必须有页眉，可作为 P2 补页眉。

**最小修复：** 无必须修改。若要求每页均有页眉，可在目录页后加 `\thispagestyle{frontmatterstyle}`，或在 `main.tex:94` 恢复 `plain` 的左页眉 `\lhead{\small \team}`。

---

## 3. PDF 页数与结构

**成立 — P2（通过）**

- PDF 总页数：39 页。
- 结构：PDF p1 封面 1 页；p2 目录 1 页；p3–p27 正文 Page 1–25；p28–p39 附录 A-1–A-12。
- 正文页码连续：B1–B25 全部正确，无跳页。
- 附录页码连续：A1–A12 全部正确，无跳页。
- `paper\main.tex:83` 的 `\bodypages{25}` 与正文实际 25 页一致。

**最小修复：** 无。

---

## 4. Table 12 与正文水面积口径

**成立（缺少 raw/unfiltered 表注）— P1**

- `tables\tab_p3_censored.tex:3` 的 caption 仅说明“Water area is over the whole scene...”，未注明水面积使用的是**未做 3×3 中值滤波、未做组件清理、未做分位数归一化的原始 VV**。
- Table 12 数值：`tables\tab_p3_censored.tex:10`、`:14`、`:18` 分别为 **102.3 / 93.2 / 116.1 km²**。
- 正文/Table 11 数值：`tables\tab_p3.tex:10-11` 为 **90.59 / 84.60 km²**；`main.tex:421`、`main.tex:430` 使用 **84.60 / 98.67 km²**。
- 代码证据：
  - `code\47_censored_mix.py:166-168`：`w = (v <= t)`，直接使用原始 `v` 计算 `water_km2_*`，无中值滤波。
  - `code\04_p3_hengzhou.py:166-170`：先 `ndimage.median_filter(vv, size=3)`，再 `m3 = vvf <= t_star`，正文水面积基于滤波后的 VV。
- 差值：102.3−90.59=+11.7 km²（+12.9%）；93.2−84.60=+8.6 km²（+10.2%）；116.1−98.67=+17.4 km²（+17.7%）。表注缺失会让读者误以为 Table 12 与正文使用同一处理链，属于实质口径问题。

**最小修复：** 在 `tables\tab_p3_censored.tex:3` 的 caption 增加一句：

> Water areas in this table are computed on raw VV before the 3×3 median filter, component cleanup, and quantile normalization used for Table 11; the values are therefore not directly comparable with the cleaned water areas in the main text.

---

## 5. 排版与文字错误

### 5.1 “Domianted”：不成立 — P2（当前版本未发现）

当前 `paper\main.tex:518-519` 的 Figure 12 是 Problem 5 Pareto 图；`figures\fig06_p5_pareto.pdf` 第 1 页图例为“Dominated setting / Non-dominated setting”。`main.pdf` 与 `submit\Aapmcm00000000.pdf` 全文检索“Domianted”均为 0 次。该条可能对应旧版图或上一轮清单，当前交付物无需处理。

**最小修复：** 无；如仍要保留该检查项，核对旧版图源并确认已替换。

### 5.2 “256×256pixels”：成立 — P2

`paper\main.tex:176` 写作 `\PatchSize$\times$\PatchSize pixels`，编译后实际为“256×256pixels”（缺少空格）；位于 **PDF 第 4 页 / 正文 Page 2**，不是 p6。应改为“256×256 pixels”。附录 A-4 的第 31 页已有正确写法“256×256 pixels”。

**证据：**

- `paper\main.tex:176`：`\PatchSize$\times$\PatchSize pixels`
- PDF p4 / 正文 Page 2：“1000 labelled patches of 256×256pixels.”
- PDF p31 / A-4：“256×256 pixels, no overlap; 739 training and ...”

**最小修复：** 将 `\PatchSize$\times$\PatchSize pixels` 改为 `\PatchSize$\times$\PatchSize{} pixels` 或 `\PatchSize$\times$\PatchSize\ pixels`。

### 5.3 §4.1 “four-stage … 24,48,96,192,256”：成立 — P2

`paper\main.tex:261` 写“four-stage convolutional pyramid with widths 24, 48, 96, 192 and 256”，同时后文又说“third, fourth and fifth stages”。四阶段却列五个宽度并出现第五阶段，文字自相矛盾。代码 `code\01_p1_train.py:42-48` 实际为 `e1`–`e5` 五个阶段，宽度确为 24/48/96/192/256；应改为“five-stage”或删除 256 与“fifth stage”的表述。

**证据：**

- `paper\main.tex:261`：four-stage 与五个宽度、fifth stage
- `code\01_p1_train.py:42-48`：`widths=(24,48,96,192,256)`，`e1`–`e5` 五个阶段

**最小修复：** 将 `four-stage` 改为 `five-stage`，保留 `third, fourth and fifth stages` 与五个宽度；或在模型代码改为四阶段后同步修改文字。

### 5.4 `main.tex:476` 悬空句：成立 — P2

`paper\main.tex:476` 以“with $m_i=1$ inside the mapped inundation.”开头，位于公式（473）后的句号之后；PDF 第 20 页 / 正文 Page 18 实测为“change. with mi = 1 inside the mapped inundation.”，属于小写起句的句子片段，建议并入上一句或补全主语/定义。

**证据：**

- `paper\main.tex:475-476`：`... the ratio is a within-cell change.` 后接 `with $m_i=1$ inside the mapped inundation.`
- PDF p20 / 正文 Page 18：“change. with mi = 1 inside the mapped inundation.”

**最小修复：** 将 `change.` 后的句号改为逗号，写成 `change, where $m_i=1$ inside the mapped inundation.`（或等价合并句）。

---

## 6. 总体判断

- **P0（资格/硬性合规）：** 正文 AI 标注缺失；参考文献 AI 工具条目缺失；独立 AI 工具使用详情 PDF 未随交付包提供且内容不完整（条件性 P0）。
- **P1（必须修改/可信度）：** `ai_usage_section.tex` 声明范围过宽；Table 12 缺少 raw/unfiltered 表注。
- **P2（文字/版式）：** 页眉目录页无页眉提示；“256×256pixels”；“four-stage”与五阶段不一致；`main.tex:476` 悬空句；“Domianted”当前版本不成立。

**结论：当前版本存在明确资格风险，提交前至少应先完成 P0 三项修复；P1 两项应同步修复。**
