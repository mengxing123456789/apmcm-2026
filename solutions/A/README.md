# A 题：洪水遥感监测与应急资源配置（最终提交）

2026 APMCM Problem A。目标是从 Sentinel-1 / Sentinel-2 / 公开地理数据，完成
「像素级洪水识别 → 严重度分级 → 跨域迁移 → 网格暴露 → 双目标选址 → 建议信」的完整链路。

## 结论

| 问题 | 主结果 | 独立校验 |
|---|---|---|
| P1 洪水识别 | 六成员集成，agg IoU 0.8413；1600 个真实水像元处 IoU 穿 0.5 | 261 个留出 patch、空间块协议 |
| P2 严重度分级 | 四级面积 122.43 km²（score threshold，不是面积阈值） | 20 个情景、单传感器对照（翻转 68–69% 淹没像元） |
| P3 横州迁移 | 15.64 km²（4 July 业务估计）；敏感性包络 6.51–22.99 km² | raw/cleaned 两层账、六个基线、land-only |
| P4 暴露 | 616 个受淹格、1,906 人、17,780 m² 建筑 | 20 情景区间、DEM 重建敏感性 |
| P5 选址 | 精确 p-median 10 站；人均 7.56 km | 五种需求权重、曝光加权、地图鲁棒性 |

## 目录

```text
paper/        main.tex / main.pdf / cls / cfg / numbers.tex / AI 附录
code/         61 个 Python 脚本（从 cache 构建到台账、图表、合规）
results/      85 个 JSON/CSV：论文每个数字的来源，以及训练/审计中间量
tables/       17 个生成的 LaTeX 表（另有 _provenance/ 记录生成脚本）
figures/      13 张图的 PDF 与对应 PNG 预览（共 26 个文件）
submit/       最终四件（论文、承诺书、AI 说明、支撑材料）
review/       综合审计、复审报告
reproduce.ps1 / requirements.txt / data_manifest.json / expected_tables.sha256
```

## 复现

```powershell
cd solutions/A
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# 数据放在 solutions/A/data/；或用 APMCM_DATA 指向别处
.\.venv\Scripts\python.exe code\00e_fetch_dem.py  # 首次下载 10 张训练区 DEM（约 450 MB）
powershell -ExecutionPolicy Bypass -File .\reproduce.ps1 -Python .\.venv\Scripts\python.exe
powershell -ExecutionPolicy Bypass -File .\reproduce.ps1 -Python .\.venv\Scripts\python.exe -Full
.\.venv\Scripts\python.exe check_reproduction.py
cd paper; xelatex main.tex; xelatex main.tex
```

`reproduce.ps1` 会先切换到本目录，因此数据放在 `solutions/A/data/`，不是仓库根目录的 `data/`；`APMCM_DATA` 可覆盖。`-Full` 训练 15 个成员（v1 九 + v3 六），约 2 小时。

干净解压最终支撑包后，`check_reproduction.py` 应输出 `17/17 tables`、`118/118 numbers`、
`verdict PASS`。`tools/numbers_check.py` 必须随包存在；缺它时脚本会打印空的 `numbers:`，不是数字本身有问题。

## 关键文档

- `MODELING_REPORT.md`：五问的建模过程、失败实验、取舍。
- `INNOVATION.md`：八条创新点与证据。
- `REPRODUCTION_REPORT.md`：完整重训的对账（P3–P5 一致；P1/P2 为单次重训差异）。
- `REPRODUCTION_AUDIT.md`：包内容、缺失依赖、每步产物。
- `AI_USAGE.pdf`：AI 工具清单、分工、关键提示词与回复。

## 数据与权重

不随仓库发布。获取方式见 `data_manifest.json`；权重需按 `-Full` 重训，单个 18–22 MB，
超过赛题支撑包 20 MB 上限，所以提交包里只有代码、结果与可复现入口。
