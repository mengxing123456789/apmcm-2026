# APMCM 2026 · Problem A 复现仓库

2026 年第十六届 APMCM（亚太地区大学生数学建模竞赛）A 题的**可复用工作仓库**。它不是一份“获奖论文集”，而是一套能重新跑出论文数字的工程记录：题面、官方模板、最终论文、61 个计算脚本、85 个结果文件、17 张表、13 张图、118 条数字台账、评审记录、复现包，以及这次比赛真正踩过的坑。

最终提交的是 **A 题**（2026-11-30 09:00 截止）；C 题是另一条思路的备选稿，保留在 `solutions/C/`，未提交。数据与权重因体积/版权不随仓库发布，`solutions/A/data_manifest.json` 给出文件数、字节数与 tree hash。

## 这个仓库能做什么

| 目标 | 从哪里开始 |
|---|---|
| 看最终论文 | `solutions/A/submit/Aapmcm00000000.pdf`（40 页，正文 25 页） |
| 重跑论文里的每个数字 | `solutions/A/`，按下面「快速开始」 |
| 复用建模/写作流程 | `docs/PLAYBOOK.md` + `skills/mathmodeling/` |
| 避开我们踩过的坑 | `pitfalls/SUMMARY.md`（82 条编号坑位） |
| 做下一届 APMCM | `past-problems/`（2015–2026 题面）+ `award-papers/`（22 篇优秀论文） |
| 看这次到底怎么做出来的 | `docs/TIMELINE.md` + `solutions/A/review/` |

## 结果（A 题）

| 项目 | 数值 |
|---|---|
| 论文 | 40 页 = 摘要 1 + 目录 1 + 正文 25 + 附录 13；13 图 / 23 个 table float / 15 公式 / 13 文献 |
| 摘要 | 449 词，逐问起句 + 带单位结果 |
| 数字核验 | `numbers_check.py` 118/118 claims consistent |
| 格式/质检 | `check_paper` 0/14 fail；`gauntlet` 16/16；`figfont` 0 违规 |
| 复现（干净解压） | `check_reproduction.py` → 17/17 表字节一致、118/118 数字一致、两遍 XeLaTeX 40 页 0 error |
| 完整重训 | 15 个成员（v1 九 + v3 六），约 2 小时 RTX 4060 Laptop |

## 目录（每一项内容都不同）

```text
solutions/A/       A 题最终稿：paper / code / results / tables / figures / submit / review
solutions/C/       C 题备选稿 + 三次换思路实验（experiments/paper_A,B,C）
official/          2026 官方题面、Essay format、Control/Summary Sheet、LaTeX 模板（不含答案）
skills/            本次实际使用的 7 个技能原样副本（mathmodeling / paper-kit / 配图 / 语言 / 审稿）
docs/              10 份方法文档：PLAYBOOK、RULES、RUNBOOK、TIMELINE、MODEX_LESSONS、PORTABILITY 等
pitfalls/          82 条编号坑位（环境 / 建模 / 写作 / 一等奖手法）+ 可检索 JSON
past-problems/     2015–2026 官方题面 PDF（32 份）与 35 份题面文本、归档清单
award-papers/      2022–2025 优秀论文 PDF（22 篇）+ 同文 OCR/抽取文本（22 份）
release/           v1.0.0 发布资产与 Release 说明（四个提交件 + SHA256）
packages/          apmcm-2026-repro 容器环境定义（TeX Live + Python），可发 GHCR
MANIFEST.md        逐目录、逐关键文件的具体说明
```

`MANIFEST.md` 是这份 README 的展开版：每个目录有多少文件、每个关键文件解决什么问题，都写在那里；不要只看根目录这张表。

## 快速开始（从仓库根目录执行）

```powershell
cd solutions/A

# 1) Python 环境（CPU 即可；-Full 训练才需要 CUDA）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) 数据放到 solutions/A/data/（不是仓库根的 data/）：
#    data/label information/                 1000 个 label_*.tif
#    data/post-disaster SAR images/          1000 个 after_gf3_hh_*.TIF
#    data/pre-disaster optical images/       1000 个 before_s2_*.TIF
#    data/public/                            官方公开数据（DEM/WorldPop/GHSL/OSM）
#    data/aux/dem_tiles/                     10 张 Copernicus DEM 训练区瓦片（下面一行下载）
#    也可用环境变量 APMCM_DATA 指向别处。
.\.venv\Scripts\python.exe code\00e_fetch_dem.py

# 3) 先验证五个数据目录（缺一个就会在这里停止，不会假装跑完）
powershell -ExecutionPolicy Bypass -File .\reproduce.ps1 -Stage 00_verify_inputs -Python .\.venv\Scripts\python.exe

# 4) 完整重训 15 个成员（约 2 小时，RTX 4060 级）
powershell -ExecutionPolicy Bypass -File .\reproduce.ps1 -Python .\.venv\Scripts\python.exe -Full

# 5) 复现核验 + 编译
.\.venv\Scripts\python.exe check_reproduction.py
cd paper
xelatex main.tex
xelatex main.tex
```

没有原始数据时，**只能核对已冻结的产物，不能重算全部数字**：

```powershell
cd solutions/A
# 只读核验：不需要数据、不需要训练
python check_reproduction.py
# → tables 17/17 identical, numbers 118/118 claims consistent
```

| 阶段 | 无数据时 | 原因 |
|---|---|---|
| `check_reproduction.py` | ✅ 可跑 | 只比对 `tables/*.tex` 与 `paper/numbers.tex` |
| `-Stage 12_tables` | ⚠️ 部分 | 多数表可从 `results/` 重建；`tab_p1_buckets` 需要 `work/cache/label.npy`，缺数据会 skip |
| `-Stage 13_numbers` | ❌ 不可跑 | `11_numbers.py` 要从 `label.npy` 重算 P1 分桶宏 |
| `-Stage 14_ledger` | ⚠️ 可跑但会改写 | 会重写 `tab_ledger.tex` 与 `main.tex`；只读核验请用 `check_reproduction.py` |
| 编译 `paper/` | ✅ 可跑 | 论文只依赖 `tables/`、`figures/`、`paper/` 内文件 |

完整细节与实测记录见根目录 `REPRODUCIBILITY.md`。

两个常见误解：

- `reproduce.ps1` 会先 `Set-Location` 到 `solutions/A/`，所以数据必须在 `solutions/A/data/`；在仓库根建 `data/` 不会被它看到。用 `APMCM_DATA` 可覆盖。
- `check_reproduction.py` 需要 `solutions/A/tools/numbers_check.py`。这个文件在仓库里；若你复制时漏了 `tools/`，它会打印 `numbers:` 空并 FAIL，不是论文数字有问题。

## 数据与权重

不包含：官方 SAR/光学/标签（约 1 GB 级）、15 个训练 checkpoint（单个 18–22 MB，超过赛题支撑包 20 MB 上限）、DEM/WorldPop/GHSL 原始栅格。获取方式、文件数、字节数与 tree hash 见：

- **发布页附件** `apmcm-2026-data-and-weights-v1.0.0.zip.001/.002/.003`（2.8 GiB）：官方标签 / SAR / 光学 / 公开栅格 / DEM / 15 个 checkpoint，解压到 `solutions/A` 即可；见 `release/v1.0.0/DATA_AND_WEIGHTS.md`
- `solutions/A/data_manifest.json`
- `solutions/A/REPRODUCTION_AUDIT.md`
- `solutions/A/REPRODUCTION_REPORT.md`（P3–P5 逐字节一致；P1/P2 是单次重训差异，不写成“统计波动”）

## 容器镜像

GitHub Actions 每次 push `main` 会构建并推送 `ghcr.io/mengxing123456789/apmcm-2026-repro:2026`
（摘要 `sha256:34f816681b85b24e802248c22cab48ec49e3091d4bc1ec009932d276d12eb85f`）。
私有仓库需先 `docker login ghcr.io`。镜像内不含 CUDA/torch（训练在宿主 GPU），但包含
XeLaTeX + Microsoft 字体 + Python 检查链；容器内已实测 `check_reproduction.py` 17/17 + 118/118、
`xelatex ×2` 40 页 0 error。

## AI 使用

DeepSeek-V4-Pro、GLM-5.3、Kimi-K3.1-Pro 仅用于重复性工具工作：代码脚手架、调试、格式检查、文字润色；建模、算法、实验设计与论文写作由作者完成。完整工具清单、关键提示词与回复见 `solutions/A/AI_USAGE.pdf` 与 `solutions/A/AI_USAGE.md`，论文附录 13.1 为同口径摘要。

## 复用建议（下一届直接照这个顺序）

1. 读 `docs/PLAYBOOK.md` 的 0–8 步，不要先打开论文。
2. 把 `skills/mathmodeling/` 装回你的工作区，先跑 `RULES.md` 的检查器，再写正文。
3. 用 `past-problems/` 的题面做 1 小时预演；用 `award-papers/` 对账摘要与图表数量。
4. 新题按 `solutions/A/` 的目录结构建：`code/` 只放可重跑脚本，`results/` 只放 JSON，`tables/` 全部生成，`paper/` 不手改数字。
5. 提交前依次跑 `check_paper.py` → `numbers_check.py` → `gauntlet_check.py` → `pack_submit.py`，最后干净解压跑 `check_reproduction.py`。

## 版权

原创代码与文档 MIT（`LICENSE`）。`official/`、`past-problems/`、`award-papers/` 下的题面、模板、论文版权归 APMCM 组委会/原作者，仅作个人备赛留存；`skills/` 中第三方技能保留原始许可。详见 `NOTICE.md`。
