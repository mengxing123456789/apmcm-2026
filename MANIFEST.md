# MANIFEST · 每个目录与关键文件到底装了什么

这份文件是根 README 的展开版。根 README 给“怎么用”，这里给“每个位置具体是什么”。计数为 2026-11-30 的实际值；生僻文件不逐个列，但每个目录的作用、关键文件的内容、以及它们之间的依赖都写清楚。

## 根目录

| 文件 | 具体内容 |
|---|---|
| `README.md` | 仓库入口：结果表、复现命令、数据/权重边界、复用顺序。 |
| `MANIFEST.md` | 本文件：逐目录与关键文件的说明。 |
| `NOTICE.md` | 第三方版权：官方题面/模板、22 篇优秀论文、技能副本各自的许可与来源。 |
| `LICENSE` | 原创代码与文档的 MIT 许可。 |
| `.gitignore` | 排除 data/work/models/cache、权重、栅格、LaTeX 中间件、`_tmp`、`.bak`；保留 `paper-kit` 必需的 `.pyc`。 |
| `.gitattributes` | 文本换行与二进制标记；避免 Windows CRLF 污染复现哈希。 |
| `release/` | v1.0.0 的四个提交件、SHA256 与 Release 说明；上传 GitHub Release 时直接拖这一目录。 |
| `packages/` | `apmcm-repro` 容器环境（TeX Live + Python）与 GHCR 发布说明；不是论文代码。 |
| `past-problems/` | 2015–2026 官方题面 PDF 32 份、题面文本 35 份、14 个原始归档的清单（归档本体不入库）。 |
| `award-papers/` | 2022–2025 优秀论文 PDF 22 篇（92.6 MB）与对应抽取文本 22 份（2.0 MB）。 |

## `solutions/A/` — 最终提交的 A 题（256 个文件，13.9 MB）

| 位置 | 具体内容 |
|---|---|
| `paper/main.tex` | 论文唯一源文件：摘要、五问正文、附录 A–B、AI 声明、参考文献；所有数字用 `numbers.tex` 的宏。 |
| `paper/main.pdf` | 40 页编译结果：摘要 1 + 目录 1 + 正文 25 + 附录 13；与 `submit/` 的 PDF 同内容。 |
| `paper/apmcmthesis.cls` / `.cfg` | 官方模板与它的配置；`.cfg` 被 cls 在 `\AtBeginDocument` 读取，**必须随包**，否则干净环境编不了。 |
| `paper/numbers.tex` | `code/11_numbers.py` 生成的 355 个 `\newcommand`；正文不写死数字。 |
| `paper/ai_usage_section.tex` | 论文附录 13.1 的 AI 使用声明（与独立 AI 说明同口径）。 |
| `code/`（61 个 .py） | 见下方“code 分组”。所有路径相对 `solutions/A/`，无绝对路径。 |
| `results/`（85 个） | 论文数字的唯一来源。`p1_*` 分割/集成、`p2_*` 分级/融合、`p3_*` 横州/分解、`p4_*` 暴露/情景、`p5_*` 选址/敏感性、`number_ledger.json` 118 条台账、`gates.json` 四段闸门。 |
| `tables/`（17 个 .tex） | 由 `code/10_tables.py` 等生成；`_provenance/` 记录每张表的生成脚本。`expected_tables.sha256` 对 17 张表做 CRLF 归一哈希。 |
| `figures/`（13 图 × PDF/PNG） | 11 张数据图 + `fig00_task_chain`（链路示意）+ `fig02_pipeline`（网络结构示意）；每张都有 PDF 与 PNG。 |
| `submit/`（恰好 4 件） | `Aapmcm00000000.pdf`（论文）、`Aapmcm00000000cns.pdf`（手签承诺书）、`Aapmcm00000000ai.pdf`（AI 说明）、`Aapmcm00000000fj.zip`（支撑材料）。 |
| `review/`（21 份） | 真实评审记录：综合审计、合规审计、两轮 REPAIR、独立 verify_match / verify_package / verify_package_final3。不是装饰，里面保留了已知失败与修复顺序。 |
| `reproduce.ps1` | 分阶段执行器：先 `Set-Location` 到本目录；默认跑数据校验/cache/表/数字/台账，`-Full` 才训练 15 个成员；每阶段失败即停。 |
| `verify_inputs.py` | 按 `data_manifest.json` 校验五个数据目录的文件数、字节数、tree hash；`--strict` 时 hash 不符即失败。 |
| `check_reproduction.py` | 对 17 张表做 CRLF 归一哈希比对，再调 `code/verify_numbers.py` 核 118 条数字；输出 `tables: 17/17` / `numbers: 118/118` / `verdict: PASS`。 |
| `data_manifest.json` | 五类外部输入的文件数、字节数、tree hash：labels / SAR / optical / public / aux。 |
| `requirements.txt` | Python 3.11.18 与 12 个包的精确版本（numpy/scipy/pandas/scikit-learn/statsmodels/matplotlib/rasterio/pyshp/pymupdf/torch/pulp 等）。 |
| `REPRODUCTION_AUDIT.md` | 包内容、缺失依赖、每步产物、残余风险；含“权重不随包”的客观原因。 |
| `REPRODUCTION_REPORT.md` | 完全重训对账：P3–P5 逐字节一致；P1 IoU +0.0033、P2 面积 +2.9%、P2 DP cost −15.2% 按**单次重训差异**报告，不称统计波动。 |
| `MODELING_REPORT.md` | 五问的建模决策、失败实验、取舍（例如为什么 P2 的 score threshold 不是面积阈值）。 |
| `INNOVATION.md` | 八条创新点及其实测证据与对应图表。 |
| `AI_USAGE.md` / `.pdf` / `.tex` | AI 工具清单、分工、关键提示词/回复、118 claims 的核验口径；PDF 2 页。 |
| `README_src.md` | 支撑包内的 README 源（`pack_submit.py` 会原样放入 zip）。 |
| `refs/official_standard.json` | 官方/优秀论文的图表与字数基准；`review_check` 的 R-V07 用它。 |

### `code/` 分组（按执行顺序，不是按字母）

| 组 | 脚本 | 做什么 |
|---|---|---|
| 数据构建 | `00a_build_cache.py` | 读 3000 个 GeoTIFF，写 `work/cache/{sar,opt,label,ids}.npy`；没有它后续全部 `FileNotFoundError`。 |
| 数据构建 | `00b_audit.py` | 检查 cache 形状、标签分布、split 是否泄漏。 |
| 数据构建 | `00c_build_dem.py` | 用 `rasterio.merge` + 重采样拼 Copernicus DEM（training / hengzhou 两区）。 |
| 数据构建 | `00d_build_pop.py` | 从 WorldPop 栅格按 S1 bbox 取窗口，写 `work/pop_window.npz`。 |
| 数据构建 | `00e_fetch_dem.py` | 从 Copernicus S3 下载训练区 10 张瓦片；只在缺 DEM 时需要。 |
| P1 训练 | `01_p1_train.py` | v1 训练（BCE+Dice），三架构 × 三 seed。 |
| P1 训练 | `01b_p1_train_v2.py` | v3 训练（Tversky α=0.7、β=0.3 罚误检 + 含水加权）。 |
| P1 评测 | `02_p1_eval.py` / `08_p1_eval_all.py` | 逐成员概率图 `p1_probs_<tag>.npz` 与全量指标。 |
| P1 集成 | `14_ensemble.py` / `14b_ensemble_v3.py` | 写论文用的 `p1_ensemble.json`（六成员）与 v3 对照。 |
| P2 | `03_p2_grading.py` | 地形修正 + 800 等频分箱 DP 分级；默认 tags 是六个 v3 成员。 |
| P2 融合 | `14_p2_fusion_variants.py` | 单 SAR / 单光学 / 融合三臂同阈值对照；`flips vs fusion` 证明融合必要。 |
| P3 | `04_p3_hengzhou.py` | 横州迁移、阈值标定、raw/cleaned 两层账。 |
| P3 分解 | `45_p3_decompose.py` | 六种面积口径与 OSM 重叠分解；`refutation` 解释零值不是缺测。 |
| P4 | `05_p4_exposure.py` | 五项暴露指数 `E_c=0.35P+0.25B+0.15R+0.15I+0.10F`；输出 `p4_exposure.json` 与 `p4_grid.csv`。 |
| P5 | `06_p5_opt.py` | 精确 p-median + 公平交换 + 曝光加权；`--weighting exposure` 是第二套需求。 |
| P5 敏感性 | `26_p5_sens.py` / `46_dem_sensitivity.py` | circuity/洪水基线需求敏感性；DEM 重建后**重跑优化器**比站点集合。 |
| 图表 | `07_figures.py` / `09_figures_p1p2.py` / `09b_fig_qualitative.py` | 13 张图；`figstyle.py` 统一 415 pt 版心、字号、CJK 守卫。 |
| 附录图 | `50_make_task_chain.py` / `51_make_uncertainty_cascade.py` | 链路图与不确定性预算表。 |
| 表/数字 | `10_tables.py` / `20_tab_ens.py` / `11_numbers.py` / `12_ledger.py` | 生成 17 张表、355 个宏、118 条台账；数字只在 results 里改。 |
| 核查 | `code/verify_numbers.py` | 薄适配器：调用 `tools/numbers_check.py` 核 `paper/` 与 `results/number_ledger.json`。 |

## `solutions/C/` — 备选 C 题（193 个文件，10.3 MB）

| 位置 | 具体内容 |
|---|---|
| `paper/` | C 稿（44 页，正文 23 页）；四个分析小节与联合分布/赋权实验。 |
| `experiments/paper_A`、`paper_B`、`paper_C` | 三次换思路草稿的 tex 与 pdf；保留失败版本，便于比较“为什么最后选 A 不选 C”。 |
| `code/`（31 个） | 声学数据缺失、传播模型、SDT、响应组合、客观赋权、分层模型、δ 相关损失。 |
| `results/`（116 个） | C 的全部结果 JSON/CSV；`number_ledger.json` 是 C 的台账。 |
| `submit/` | C 的三件套（未提交）；保留是为了对照 A/C 的取舍。 |

## `official/`、`past-problems/`、`award-papers/`

| 位置 | 具体内容 |
|---|---|
| `official/problem_A–D.pdf` | 2026 年四道题面；A 是最终选题。 |
| `official/…Essay format…pdf` | 页数、字体、命名、页眉、参考文献格式的官方原文；本仓库所有格式判据以此为准。 |
| `official/latex_template/` | 官方 `apmcmthesis.cls/.cfg`、demo `main.tex`、`ControlSheet.tex`；`main.tex` 是版式基线，不是我们的论文。 |
| `past-problems/<year>/` | 从 14 个官方归档中只抽出的**题面 PDF**（32 份），不含大数据附件；`statements/` 是 35 份题面文本，便于 `grep`。 |
| `past-problems/manifest.json` | 14 个归档的文件名、字节数；归档本体因 128 MB 单文件超 GitHub 限制未入库。 |
| `award-papers/<year>/` | 2022–2025 年 A–E 题优秀论文 PDF 22 篇；`text/` 是同文抽取文本，便于检索。 |

## `skills/`（223 个文件，2.9 MB）

| 技能 | 本次实际用途 |
|---|---|
| `mathmodeling/` | 主工作台：656 行 RULES、八步流水线、20 道闸门、13+13 人评审 brief、`mmkit` 检查器。 |
| `paper-kit/` | 从商业建模软件明文层迁移出的 42 个离线检查/导出脚本；含 10 家期刊格式与 40 套竞赛流水线。 |
| `academic-figure-skill/` | Nature/Cell/Science 配图规范：一图一信息、2–4 语义色、矢量、4 遍 QA。 |
| `paper-figures-captions/` | 图型选择、图注/表注、架构图提示词。 |
| `paper-language-pass/` | 最小干预润色、长短调整、逻辑红线、去 AI 味。 |
| `paper-results-review/` | 结果段写作、审稿人视角问题清单。 |
| `paper-cn2en-draft/` | 中文草稿转英文学术段落。 |
| `contracts/` | 任务契约与交付约定。 |

## `docs/`（10 份，各自不同）

| 文件 | 具体回答什么 |
|---|---|
| `PLAYBOOK.md` | 从读题到提交的 0–8 步；每步产物、判据、常见返工。 |
| `RULES.md`（在 skills/mathmodeling 内） | 656 行硬判据：R-E 环境、R-M 建模、R-W 写作、R-V 验收。 |
| `RUNBOOK.md`（在 skills/mathmodeling 内） | 每一步的具体命令与预期输出。 |
| `TIMELINE.md` | 这次比赛的真实时间线：哪天做了什么、哪次返工、为什么。 |
| `MODEX_LESSONS.md` | 商业建模软件逆向得到的可复用结论，以及哪些不能复用（授权门槛/加密技能）。 |
| `PORTABILITY.md` | 为什么仓库能脱离原机器：相对路径、环境变量、数据清单、权重边界。 |
| `ISOLATION.md` | 如何把技能/工具限制在工作区，不污染全局。 |
| `REPO_LAYOUT.md` | 目录职责与命名约定。 |
| `DIRECTORY_GUIDE.md` | 历史工作区的逐目录说明；与本仓库结构对应关系。 |
| `EXCLUDED_LARGE_FILES.md` | 哪些大文件被排除、为什么、从哪里获取。 |
| `REUSE_CHECKLIST.md` | 下一届开赛前 20 分钟的自检清单。 |

## `pitfalls/`（16 个文件，1.9 MB）

| 文件 | 内容 |
|---|---|
| `01-env.md` | 环境与工具链 21 条：Python/MiKTeX/PowerShell 编码、路径、`os.environ`、BOM。 |
| `02-modeling.md` | 建模与数据 46 条：归一化口径、网格边界、记账、抽样盒、指标单位。 |
| `03-writing.md` | 写作与格式 15 条：摘要、假设、参考文献、压页、图表编号。 |
| `04-award-patterns.md` | 从 16 篇一等奖反推的五族骨架、摘要四槽位、17 条反模式。 |
| `*.json` | 与 md 一一对应的可检索条目。 |
| `_work/` | 生成上述 md/json 的中间脚本与摘句，保留以便复算。 |

## `release/` 与 `packages/`

| 位置 | 具体内容 |
|---|---|
| `release/v1.0.0/` | 四个提交件副本（论文/承诺书/AI 说明/支撑 zip）、`SHA256SUMS.txt`、`RELEASE_NOTES.md`。 |
| `release/README.md` | GitHub Release 的创建步骤、tag 名、资产顺序、正文模板。 |
| `packages/apmcm-repro/Dockerfile` | `python:3.11-slim` + TeX Live（xelatex/中文）+ `solutions/A/requirements.txt`；用于 GHCR 镜像。 |
| `packages/apmcm-repro/README.md` | 构建、打 tag、推 GHCR 的命令；说明镜像只提供环境，数据/权重仍需外挂。 |

## 依赖关系（最短路径）

1. `solutions/A/data/` → `00a_build_cache.py` → `work/cache/*.npy`；
2. cache → `01/01b` 训练 → `02_p1_eval.py` → 15 个 `p1_probs_*.npz`；
3. 概率图 → `14_ensemble.py` → `p1_ensemble.json` → `03_p2_grading.py` → `p2_grading.json`；
4. `p3/p4/p5` 依次消费上游 JSON；`10_tables.py`/`11_numbers.py`/`12_ledger.py` 只读 results；
5. `paper/main.tex` 只读 `numbers.tex` 与 `tables/*.tex`；`numbers_check` 反向核对 118 条。

任何一步改了 `results/`，必须重跑 `11_numbers.py`、`12_ledger.py`、`check_reproduction.py`，否则论文与台账会分叉。
