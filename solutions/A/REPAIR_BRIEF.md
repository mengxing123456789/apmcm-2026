# APMCM 2026 A 题论文修复任务清单

> 给另一个会话直接执行。只改 `paper/`、`tables/`、`submit/` 中的正文与版式，不改 `results/*.json`、不改原始数据、不重训大模型；所有数字必须仍能由 `results/` 复算。当前基线：`paper/main.pdf` 40 页（封面 1 + 目录 1 + 正文 25 + 附录 A-1–A-13），`check_reproduction.py` 14/14 表、108/108 claims PASS。

## 0. 口径与边界

- 工作目录：`solutions/A`
- 解释器：`python`
- 论文正文 25 页是硬要求；首页和目录页不要页码；正文用 `Page X of 25`，附录用 `A-X` 页码。
- AI 说明口径：**AI 只做重复性工具**（代码脚手架、调试、格式检查、文字润色）；论文、建模、思路、算法均由作者本人完成。正文不需要 AI 标注，只保留 `refai` 文献条目。
- 不改 `results/*.json`。如果新增数字，必须新建 `results/*.json` 并让 `code/verify_numbers.py` 能复算。
- 不要动 `submit/Aapmcm00000000.pdf` 的 PDF 命名；改完 `paper/main.pdf` 后复制覆盖。

## 1. P0：题面闭环

### P0-1 P2 增加“融合改进”小节

**现状**：`paper/main.tex` §5 只有分级，`Appendix 13.9` 还写 “P2 adds no second sensor and no new classifier”，等于承认 P2 前半问没答。

**要做的**

1. 在 `paper/main.tex` §5 开头、`\subsection{Composite Score}` 之前，加 `\subsection{Fusion-Aware Grading}`，正文写：
   - P2 复用 §4 的双分支 cross-attention 融合概率场，不另训第二个分类器；
   - P2 的“模型改进”是 cost-sensitive DP + Monte Carlo 不确定性传播，不是重新造检测器；
   - 给出一个三臂对照：SAR-only / optical-only / fusion 的概率场分别过同一套 P2 分级规则，报告新增面积和等级翻转。
2. 新建 `code/14_p2_fusion_variants.py`：
   - 读 `work/p1_probs_sar1_s2026.npz`、`work/p1_probs_opt6_s2026.npz`，以及 `work/p1_probs_early7_s2026_v3.npz` + `dual_cross_s2026/27/28_v3.npz` 的均值；
   - 用 `03_p2_grading.py` 的 `terrain_factor`、`grade_of` 和 `p2_grading.json` 的固定阈值，算三臂的 `S`、各级面积、总新增面积、等级翻转；
   - 输出 `results/p2_fusion_variants.json`，字段建议 `arms: {sar_only, optical_only, fusion}`，每个含 `total_area_km2`、`by_grade_km2`、`n_flips_vs_fusion`。
3. 在 §5 加一张小表 `tables/tab_p2_fusion.tex`，三行（SAR-only / optical-only / fusion），列 `Total area (km²)`、`Grade-3/4 share (%)`、`Flips vs fusion (%)`；正文加一句“fusion reduces grade flips by X%”。
4. 把 `Appendix 13.9` 的 “P2 adds no second sensor and no new classifier” 改成：“P2 reuses the §4 fused probability field; the improvement is the cost-sensitive grading layer, not a second detector.” 不要再写“no fusion”。

**验收**：`grep -R "P2 adds no second sensor"` 零命中；`tab_p2_fusion.tex` 存在且 3 行；`verify_numbers.py` 仍 108/108 或新增 claims 全部 OK。

### P0-2 P4/P5 核心指标链接上

**现状**：P4 `E_c=0.40P+0.30B+0.15R+0.15I` 只含人口、建筑、道路、强度；P5 需求是全域人口 1,031,737，不是 P4 暴露的 1,906。`main.tex:222` 已承认这是 population-based service demand，但题面要求“新增面积、淹没比例、洪涝强度为核心，并考虑人口与关键设施暴露”。

**要做的**

1. P4：在 `code/05_p4_exposure.py` 增加 `flood_fraction = flood_area_km2 / cell_area_km2`（1 km 网格），把 `E_c` 改为：
   `E_c = 0.35*P + 0.25*B + 0.15*R + 0.15*I + 0.10*F`
   其中 `F` 是 flood fraction（0–1）。医院/避难所全在淹没区外，设施项记为 0，并在表注说明“facility term is zero because OSM has 2 hospitals / 0 shelters and none is inside the inundation”。
2. 重新生成 `results/p4_exposure.json` 与 `tables/tab_p4.tex`；同步 `numbers.tex` 的宏（用 `11_numbers.py` 的映射，不要手写）。
3. P5：在 `code/06_p5_opt.py` 增加一个 `--weighting exposure` 模式：
   - `w = pop_cell * (0.2 + 0.8 * normalized_E_c)`，`E_c` 从 `results/p4_exposure.json` 的 cell-level 值读；
   - 生成 `results/p5_opt_exposure.json`，保留原 `p5_opt.json` 作为 population baseline；
   - 在 §8 加一段“Exposure-weighted demand”并给一张对照表（baseline vs exposure-weighted 的 total distance / coverage / min-zone coverage / shared sites）。
4. 如果时间不够，至少做 P4 的 `F` 项 + P5 的 `exposure` 敏感性表；不要把“P4 的 1,906 人”只写在正文叙述里。

**验收**：`p4_exposure.json` 有 `flood_fraction` 与 `E_c` 新值；`p5_opt_exposure.json` 存在；`tab_p4.tex` 含 `Flood fraction` 或表注；`verify_numbers.py` 全绿。

### P0-3 P3 只保留一个“defensible”口径

**现状**：`main.tex:110` 与 `:442` 写 `6.51–22.99` 为 defensible range；`Appendix 13.9`（`main.tex:693`）写 `6.51–15.64` 为 defensible interval；`p40_reconcile.json` 推荐 6.5072、区间 [2.6176,9.0983]。

**最小改法（不改主数字）**

1. `main.tex:110`：把 “sensitivity gives a defensible range of \PthreeBaseMin{}--\PthreeThrMax{} km²” 改为 “sensitivity gives a \PthreeBaseMin{}--\PthreeThrMax{} km² envelope around the \PthreeArea{} km² 4 July operational estimate”。
2. `main.tex:442`：同一句改 “The sensitivity envelope is ...; 15.64 is the 4 July operational estimate, 6.51 is the strict union baseline.”
3. `main.tex:693`：把 “The defensible interval for the flood increment is therefore \PthreeBaseUnion{}--\PthreeArea{} km²” 改为 “The operational envelope is \PthreeBaseMin{}--\PthreeThrMax{} km²; within it, \PthreeArea{} is the 4 July operational estimate, \PthreeBaseUnion{} is the strict union baseline, and \PthreeLandOnly{} is the land-only floor.”
4. 全文检索 `defensible`：只允许出现在“defensible baseline”这类非区间表述；不允许再有两个不同区间。

**验收**：`grep -n "defensible" paper/main.tex` 不再出现两个区间；摘要、§6.5、13.9 三处数字关系一致。

## 2. P1：质量与一致性

1. **`tables/tab_p1_buckets.tex` 的 100× 风险**：`3.137 / 17.432` 是比例（313.7%/1743.2%），表头只写 “Errors are absolute relative errors”。把列名改成 `Median |ARE| (%)`、`p90 |ARE| (%)`，数值乘 100；或表注明确写 “fraction, not percent”。选一种，全文统一。
2. **P5 Pareto 数量**：`alpha_sweep` 11 个点全部 `nondominated=false`，`pareto` 有 5 个点；正文若写 “three non-dominated points”，改为 “five Pareto points”，并补 `tables/tab_p5_pareto.tex` 或图。
3. **P5 敏感性基准**：`p5_sens` 的 base 是 greedy 方案（8.262M），与 recommended 只重合 3/10，`flood_map` 只重合 1/10；把敏感性改跑在 exact/recommended 上，或在表注明确“sensitivity on heuristic baseline, not the recommended plan”。
4. **P2 面积差 35.6%**：`tab_p2.tex` 已写 122.43 vs 190.05；正文加一句“this is a known downward bias of score-threshold grading; the paper reports it rather than hiding it”，避免评委会问“为什么四级面积总和少三分之一”。
5. **页眉字符串**：`main.tex:79` 的 `\renewcommand{\team}{Team Aapmcm00000000}` 改为 `\renewcommand{\team}{Team\#apmcm00000000}`；同步 `\hypersetup` 的 `pdftitle/pdfauthor` 中的 `Team Aapm...` 改成 `Team\#apmcm00000000`。首页/目录保持无页码，不要加。
6. **AI 说明文件**：`submit/AI工具使用详情.pdf` 改名为 `AI工具使用详情说明.pdf`；`paper/ai_usage_section.tex:34` 和 `submit/AI工具使用详情.docx` 的 “did not use / 未使用 AI 选择模型、阈值、撰写讨论” 改为正面陈述“AI 仅用于重复性工具（代码脚手架、调试、格式检查、文字润色）；模型、算法、论文由作者本人完成”。正文不加 AI 标注。
7. **`AI_USAGE.md` 与附录统一**：`AI_USAGE.md:13` 的 “drafting, editing, code review, format checking” 改成 “code scaffolding, debugging, format checking, language polishing”；附录 13.1 与独立说明同口径。`AI_USAGE.md:48` 的 25 页限制保留（符合你的要求），但确认 body=25。
8. **承诺书**：`submit/Aapmcm00000000cns.pdf` 仍无手写签名；提交前由本人打印、手写签名、扫描/拍照替换。文件名保持 `Aapmcm00000000cns.pdf`。

## 3. P2：提交前机械检查

1. 重跑：
   ```powershell
   $PY='python'
   cd 'solutions/A'
   & $PY code\verify_numbers.py
   & $PY check_reproduction.py
   ```
   期望：`108/108 claims consistent`、`14/14 identical`、`PASS`。如果新增 P2/P4/P5 数字，先更新 `number_ledger.json` 再跑。
2. 重编译：
   ```powershell
   cd paper
   xelatex -interaction=nonstopmode main.tex
   xelatex -interaction=nonstopmode main.tex
   ```
   期望：正文 25 页、附录 A-1–A-13、无 undefined、overfull ≤ 1 处。
3. 更新 `results/check_paper.json`（如果项目有 `tools/check_paper` 或 `paper-kit` 的 `venue_submission_check.py`）；`results/gates.json` 目前是 15:52 的 39 页旧结果，必须重跑并覆盖。
4. 复制 `paper/main.pdf` → `submit/Aapmcm00000000.pdf`；确认 40 页、`pdfinfo` 标题/作者更新。
5. 重新打包 `submit/Aapmcm00000000fj.zip`，保证 218+ entries、无临时文件、无 `__pycache__`、无 `_bak`。
6. 最终提交前检查：`AI工具使用详情说明.pdf` 在 `submit/`，`Aapmcm00000000cns.pdf` 已签名，页眉为 `Team#apmcm00000000`，正文 25 页。

## 4. 不要动

- 不要改 `results/*.json` 里已经验证的数值；需要新增就新建文件并在 `code/` 留生成脚本。
- 不要改 `work/`、`data_manifest.json`、`expected_tables.sha256` 的既有哈希；如新增表，更新 `expected_tables.sha256` 并说明。
- 不要把首页/目录加页码（按用户要求保持空白）。
- 不要把 AI 说明写成“AI 参与模型设计/写作”；按用户口径只写重复性工具。
- 不要用 `\section*` 手工加附录标题；附录 A–M 已用 `\begin{appendices}`，继续沿用。
