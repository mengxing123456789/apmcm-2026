# A 题支撑材料独立复现报告
日期：2026-11-29  
复现目录：`_repro/FULL_FINAL`（从 `submit/Aapmcm00000000fj.zip` 解压到空目录，仅以官方三套数据 + 公开数据 + `_work/A` 为输入）
## 1. 环境与输入
- Python 3.11.18（venv），torch 2.14.1+cu126，RTX 4060 Laptop 8 GB，MiKTeX 25.12 / XeLaTeX。
- `verify_inputs.py --strict`：labels 1000 文件 / 66,010,930 B；SAR 1000 / 65,950,000 B；光学 1000 / 262,730,000 B；public 10 / 906,641,114 B；aux 111 / 519,303,704 B。**5/5 目录文件数、字节数与 tree-hash 全部匹配。**
- 额外补齐 `data/aux/dem_tiles`（Copernicus DEM 10 张 N28/N29×E112–E116），`00c_build_dem.py --region training` 生成 `work/dem_mosaic_3as.tif`（6000×2400，valid 100%）。
## 2. 全流程执行
- `reproduce.ps1 -Full` 从零训练 **15 个成员**：v1 九成员（early7 / dual_concat / dual_cross × 2026/2027/2028，BCE+Dice）+ v3 六成员（early7 / dual_cross × 2026/2027/2028，Tversky α=0.7 β=0.3），随后 eval → ensemble → grading → transfer → exposure → siting → figures → tables → numbers → ledger → verify。
- 日志最后一行 `All requested stages finished`，`RC=0`；总训练约 2 小时。
- 干净解压包后 `paper/` 连续两次 XeLaTeX：0 error、0 overfull、40 页。
## 3. 复现发现的脚本缺陷（已修复并重新入包）
1. `reproduce.ps1` 的 `05_ensemble` 只跑 `14b_ensemble_v3.py`，它只写 `results/p1_ensemble_v3.json`；论文的 `p1_ensemble.json` 由 `14_ensemble.py` 生成，而该脚本从未被调用。→ 新增 `05b_ensemble_paper = code\14_ensemble.py`。
2. `03_p2_grading.py` 的 `--tags` 默认是 v1 的 `dual_cross_s2026/27/28`，论文 P2 用的是六个 v3 成员。→ 默认值改为 `early7_s2026_v3,early7_s2027_v3,early7_s2028_v3,dual_cross_s2026_v3,dual_cross_s2027_v3,dual_cross_s2028_v3`。

修复后按论文配置重跑 P1 集成、P2 分级、表格、数字、台账与核对：`118/118 claims consistent`。
## 4. 与已提交结果的对账
| 指标 | 已提交 | 独立重跑 | 差异 |
|---|---|---|---|
| P1 六成员集成 aggregate IoU | 0.8413 | 0.8447 | +0.0033 |
| P1 六成员集成 mean image IoU | 0.5678 | 0.5703 | +0.0025 |
| P1 六成员集成 Brier | 0.01863 | 0.01804 | -0.00059 |
| P2 DP cost | 184863.0 | 156699.5 | -15.2% |
| P2 阈值 | [0.5, 0.72, 0.828125, 0.854375] | [0.5, 0.7275, 0.829375, 0.864375] | — |
| P2 四级面积合计 (km²) | 122.43 | 126.00 | +3.57 (+2.9%) |
| P2 参考洪水内平均翻转率 | 0.3321 | 0.3239 | -0.0082 |

- **P3（横州迁移）、P4（暴露）、P5（选址）全部关键结果与已提交一致**：`tab_p3.tex` / `tab_p3_censored.tex` / `tab_p4.tex` / `tab_p5.tex` / `tab_p5_sites.tex` / `tab_p5_exposure.tex` / `tab_p5_maprobust.tex` 全部字节相同；P4/P5 的数值未因 P1/P2 重训而改变。
- 随包 17 张表逐字节比对：**14 张完全一致**；3 张因重训随机性不同——`tab_p1.tex`（三个架构的 seed 均值）、`tab_p1_buckets.tex`（按水占比分桶的误差）、`tab_p2.tex`（P2 阈值与分级面积）；`tab_ledger` 为内联台账的副本，已移出随包清单。
- 结论：P3–P5 结论完全可复现；P1 集成与 P2 分级受重训随机性影响，只能称“统计意义上可复现”，不能称逐位可复现。P1 IoU +0.0033、P2 分级面积 +2.9% 属单次重训差异。**P2 DP cost −15.2% 不能写成“统计波动”，本报告也没有 3 个 seed 的分布来支持这个说法，因此明确按“单次重训差异”报告**；若要把它写成统计结论，需要额外跑 3 个完整 seed 并给出分布，当前包内只有一次重训。
