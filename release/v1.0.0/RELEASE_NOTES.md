# v1.0.0 · APMCM 2026 Problem A 提交版

这是 2026 年 APMCM A 题的最终提交快照，四个提交文件与 `solutions/A/submit/` 完全一致；另附完整仓库源码、数据/权重分卷和可复现容器。

## 提交件

| 文件 | 内容 | 大小 |
|---|---|---|
| `Aapmcm00000000.pdf` | 论文正文（40 页 = 摘要 1 + 目录 1 + 正文 25 + 附录 13） | 约 2.04 MB |
| `Aapmcm00000000cns.pdf` | 手签承诺书（1 页） | 约 0.43 MB |
| `Aapmcm00000000ai.pdf` | AI 工具使用详情说明（2 页） | 约 0.03 MB |
| `Aapmcm00000000fj.zip` | 赛题支撑材料（源码、结果、表、图、复现入口） | 约 2.44 MB |

`SHA256SUMS.txt` 是上述四个文件的 SHA256。

## 完整源码与数据

| 文件 | 内容 | 大小 |
|---|---|---|
| `apmcm-2026-v1.0.0-source.zip` | 完整仓库 `git archive`（含 paper/code/results/tables/figures、skills、official、past-problems、award-papers、docs、packages、release） | 约 119 MB |
| `apmcm-2026-data-and-weights-v1.0.0.zip.001/.002/.003` | 官方标签/SAR/光学/公开栅格/DEM + 15 个 checkpoint（三个分卷必须一起下载） | 合计 2.8 GiB |
| `apmcm-past-problems-2015-2026.zip` | 2015–2026 全部原始赛题与附件资料（258 MB，来自本地归档） | 约 254 MB |
| `DATA_AND_WEIGHTS.md` | 分卷内容、解压命令、校验方法 | — |
| `DATA_SHA256SUMS.txt` | 三个分卷的 SHA256 | — |

解压数据与权重（7-Zip 会自动接续 `.001` → `.002` → `.003`）：

```powershell
7z x release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.001 -o solutions\A
```

得到 `solutions/A/data/` 与 `solutions/A/work/*.pt`。

## 容器

GitHub Actions 已构建并推送：

```
ghcr.io/mengxing123456789/apmcm-2026-repro:2026
ghcr.io/mengxing123456789/apmcm-2026-repro:sha-829d0af6aee0da51fcf4113a96685410bcb25466
```

摘要 `sha256:ae157ee9ebdae50a047781ebd0cdddbc11475029780d09ceabfdfea226caa2f9`。公开包可匿名拉取；容器内已实测 `check_reproduction.py` 17/17 + 118/118、`xelatex ×2` 40 页 0 error。

## 验证过什么

- `check_paper` 0/14 fail；`gauntlet` 16/16；`figfont` 0 违规；
- `numbers_check` 118/118 claims consistent；
- 干净解压支撑包：`check_reproduction.py` → 17/17 表字节一致、118/118 数字一致、两遍 XeLaTeX 40 页 0 error；
- 论文与支撑包的 118 条数字、17 张表、13 张图一一对应；
- 数据/权重三卷：`7z t` 通过（3192 个文件、3.51 GB 解压后）。

## 重要边界

- **数据与权重不在 git 历史里，但在本 Release 的分卷中**：三个分卷合计 2.8 GiB，解压到 `solutions/A` 即可；git 仓库本身仍保持轻量。
- **P1/P2 是单次重训差异**：完整重训后 P1 IoU 0.8447 vs 0.8413（+0.0033），P2 分级面积 126.00 vs 122.43 km²（+2.9%），P2 DP cost −15.2%。这些按“单次重训差异”报告，不写成统计波动；P3–P5 表格逐字节一致。
- **承诺书是手签扫描件**：只在本 Release/本仓库留存，不应作为空白模板再分发。

## 复现

见仓库根 `README.md` 的「快速开始」，或 `solutions/A/REPRODUCTION_REPORT.md` 的完整对账。
