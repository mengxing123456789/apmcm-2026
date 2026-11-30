# APMCM 2026 A 题安全优化方案（不改主链版）

- 对象：`solutions/A`
- 当前稳定版：40 页 / body 25 / `gates` 14/14 PASS / `verify_numbers` 117/117
- 冻结快照：`solutions/A_frozen_20261128_2330`
- 冻结 PDF SHA256：`055A78246B9430BA25680975A6D9FB9C73912AA8945CD94710A41ACDF94F0107`
- 原则：**只做加法。不改 P1/P2 概率文件，不改任何已有 JSON，不改已有数字。**

---

## 1. 安全边界

### 绝对不动

- `paper/main.tex`（现有正文）
- `paper/main.pdf` 与 `submit/Aapmcm00000000.pdf`
- `work/p1_probs_*.npz`、`results/p1_ensemble*.json`
- `results/p2_grading.json`、`results/p3_stats.json`
- `results/p4_exposure.json`、`results/p5_opt.json`
- `code/01—06_*.py` 的现有逻辑与参数

### 新增文件命名（全部带 `_safe` 或 `award`，避免覆盖）

```text
paper/main_award.tex
figures/fig00_task_chain.pdf
figures/fig_uncertainty_cascade.pdf
tables/tab_uncertainty_budget.tex
tables/tab_p5_maprobust.tex
code/50_make_task_chain.py
code/51_make_uncertainty_cascade.py
code/27_p5_maprobust_award.py
results/p5_maprobust_award.json
review/17-safe-plan-2026-11-29.md
```

以上文件原先都不存在；新增不会触发旧稿的任何引用。

---

## 2. 安全任务清单

### 任务 A：全文框架图（最低风险，1 h）

**目的**：让评委第一眼看懂“五问是一条链”，不是五个散题。

- 新脚本 `code/50_make_task_chain.py`，读 `main.tex` 的节标题和 `numbers.tex` 的宏，画 5 个横向面板：
  - P1 概率场：数据 → 双分支 → 六模型集成 → `p_i, σ_i`
  - P2 四级强度：`S_i = p_i(0.4+0.6T_i)exp(-λσ_i)` → DP 阈值 → 四级面积
  - P3 横州迁移：伪 dB 诊断 → OSM 校准 → 15.64 / 6.51–22.99
  - P4 暴露：人口/建筑/道路/医院 → `E_c`
  - P5 选址：p-median → 10 站点 → 建议信
- 输出 `figures/fig00_task_chain.pdf`（矢量，serif）。
- 插入位置：`main_award.tex` §2.1 “Task Chain” 末，作为 Figure 1；正文加一句 “Figure 1 draws the object once.”
- **不改任何结果**；只新增图片和一句话。

**验收**：页面不超 25 页 body；图内无中文；图中数字全部来自 `numbers.tex` 宏，不手写。

---

### 任务 B：不确定性瀑布图 + 表（最低风险，2 h）

**目的**：把现有八条创新压成一条主线：不确定性是 P1→P5 的接口。

- 新脚本 `code/51_make_uncertainty_cascade.py`，只读：
  - `results/p1_conformal.json`
  - `results/p2_grading.json`
  - `results/p3_stats.json`
  - `results/p4_scenario.json`
  - `results/p5_sens.json`
- 画 4 个 panel：
  1. P1：patch 级 conformal 覆盖 0.8621、tiny 桶 0.3966；聚合 k=30 覆盖 1.000、相对宽度 0.8297。
  2. P2：CV 0.185→1.048；极强级消失概率 0.300。
  3. P3：基线 6.51–19.59、阈值 11.78–22.99、运营值 15.64。
  4. P4/P5：20 情景人口 1,250.7–2,302.4、面积 6.445–27.434；P5 地图敏感性站点重合 1/10。
- 生成 `figures/fig_uncertainty_cascade.pdf` 与 `tables/tab_uncertainty_budget.tex`（每行：阶段 / 输入不确定性 / 传递方式 / 输出区间 / 对下游影响）。
- 插入位置：`main_award.tex` §9 “Sensitivity Analysis” 末尾；加一段 120 词解释。
- **不改任何数字**；所有数字从 JSON 读，不手写。

**验收**：表格 5 行；图中不出现中文；新增内容 ≤1 页；`verify_numbers` 不变。

---

### 任务 C：P5 地图鲁棒性 stress test（中风险，2–3 h）

**目的**：回答“P3 的区间不确定性如何进入 P5”，但**不替换**现有主推荐。

- 新脚本 `code/27_p5_maprobust_award.py`：
  - 复制 `06_p5_opt.py` 的建网格、候选点、需求点逻辑，不改原文件；
  - 读 `results/p5_sens.json` 的三套 `flood_map` 方案（union / calibrated / intersection）作为参照；
  - 分别在三种 flood map 上解 p-median（P=10，同一 180 候选池，同一 300 需求点）；
  - 构造 3×3 的 `f1` 矩阵，计算每套方案相对该地图最优方案的 regret（%）；
  - 输出 `results/p5_maprobust_award.json`：每套方案的三地图 `f1`、worst regret、与主方案共享站点数。
- 生成 `tables/tab_p5_maprobust.tex`，插入 `main_award.tex` §8.5 “Robustness” 之后，标题写 “Map-robust stress test (not a replacement of the recommended plan)”。
- **主推荐仍是当前 `p5_opt.json` 的 10 站点**；只增加一段“如果地图换成 union，站点会变，说明灾后必须刷新地图”。不要改建议信里的站点表。

**验收**：`p5_opt.json` 不变；新 JSON 可复算；表内数字与 JSON 一致；正文不动原 P5 站点表。

---

### 任务 D（可选，时间够再做）：P4 医院可达性

**目的**：补“关键设施”维度，但不改 `E_c` 公式。

- 新脚本 `code/52_p4_access_award.py`：读 `results/p4_exposure.json` 的 `poi_counts` 与 `work/p4_grid.csv`，计算每个淹没格到最近医院（2 个 OSM 点）的欧氏距离；输出：
  - 淹没人口中位 / 90 分位到医院距离；
  - 10 km / 20 km 内覆盖的淹没人口比例；
  - `results/p4_access_award.json`、`tables/tab_p4_access.tex`。
- 插入 `main_award.tex` §7.4 后作为一段“Accessibility layer”，明确“不改 E_c，只作为补充”。
- 如果 OSM 只有 2 家医院且全部远离，结论写成“设施暴露为零，但可达性差距是主要风险”，不强行编造 shelter。

**验收**：`p4_exposure.json` 不变；新增表 3–4 行；不出现“shelter coverage”之类无数据结论。

---

### 任务 E：摘要 / 贡献段重写（纯文字，0.5 h）

- 在 `main_award.tex` 中只改 abstract 与 contributions，不改正文数字。
- 摘要结构：
  1. 问题 + 缺口（60 词内）；
  2. “We build a five-stage uncertainty-aware chain” + 三个数字：`\PoneEnsAllIoU`、`\PthreeBaseMin--\PthreeThrMax`、`\PfourDensity`；
  3. 政策含义 + 适用边界。
- 贡献段改成“一个框架 + 三个发现”，不再按 P1/P2/P3/P4 罗列方法。
- 不添加“first”“novel”之类无证据形容词；用数字和结果说话。

---

## 3. 执行顺序与时间

| 顺序 | 任务 | 预计 | 风险 |
|---|---|---|---|
| 1 | 任务 A 框架图 | 1 h | 低 |
| 2 | 任务 B 不确定性瀑布图/表 | 2 h | 低 |
| 3 | 任务 E 摘要/贡献段 | 0.5 h | 低 |
| 4 | 任务 C P5 地图鲁棒性（只做附录或正文一小段） | 2–3 h | 中 |
| 5 | 任务 D P4 可达性（可选） | 1–2 h | 中低 |
| 6 | 编译 + 三闸 + 打包 | 1 h | — |

合计约 7–9 小时；不影响原 `A` 目录。

---

## 4. 编译与验收

在 `paper` 目录：

```powershell
$env:PATH = '<miktex>\miktex\miktex\bin\x64;' + $env:PATH
xelatex -interaction=nonstopmode main_award.tex
xelatex -interaction=nonstopmode main_award.tex
```

然后：

```powershell
$PY = 'python'
& $PY code\check_paper.py --pdf paper\main_award.pdf
& $PY code\verify_numbers.py
```

必须满足：

- body 25 页以内（封面/目录 2 页，总页数 ≤40）；
- `check_paper` 的 figures/tables/references/equations 不下降；
- `verify_numbers` 117/117 仍一致；新增数字有 `_award` JSON 来源；
- `main_award.pdf` 无 undefined references、无 overfull >5 pt；
- 任何一项失败：删掉对应小节/图，保留原 `main.tex`。

**最终替换只在 2026-11-29 18:00 前做一次**：

1. 备份 `paper/main.tex` → `paper/main.tex.bak_20261129`；
2. 备份 `paper/main.pdf` → `paper/main.pdf.bak_20261129`；
3. 只有 `main_award.pdf` 通过全部验收，才把它复制为 `paper/main.pdf` 并同步 `submit/`；
4. 否则提交冻结版 `A_frozen_20261128_2330`。

---

## 5. 判断题：哪些“优化”不要做

| 不要做 | 原因 |
|---|---|
| 重训 P1 / 换六模型集成 | 会改 `p1_probs_*.npz`，P2–P5 全部数字失效，117 条 claims 需重跑 |
| 改 P2 概率场或阈值 | P2 四级面积、P4 暴露、P5 需求全部级联变化 |
| 把 P4 `E_c` 改成新公式 | 会改 `p4_exposure.json` 和 P5 需求，现有建议信无法复现 |
| 改 P3 15.64 主口径 | 摘要、P4/P5、建议信全部要改，风险最高 |
| 为了“创新”硬加未验证模型 | 评委会追问，且无法在 25 页内自洽 |

**结论**：安全冲奖版只做“框架图 + 不确定性瀑布图/表 + 摘要重写”，P5 地图鲁棒性作为可选的 stress test；P2 重训、P4 改指数、P3 改主口径一律不碰。这样即使新内容全部失败，原论文仍然完整可交。
