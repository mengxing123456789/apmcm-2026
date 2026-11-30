# 复现边界：哪些能开箱跑，哪些必须有数据

这份文档回答一个问题：**只拿到这个仓库，能跑到哪一步？** 结论先说：

- 论文、表格、118 条数字台账 → **可以只读核对**；
- 从原始 GeoTIFF 重新训练、重新算全部数字 → **必须有官方数据**，仓库里没有（体积/版权）。

## 1. 干净 clone 实测（本机，2026-11-30）

```text
git clone <repo>  → 875 tracked files
cd solutions/A
python check_reproduction.py
  tables: 17/17 identical
  numbers: 118/118 claims consistent
  verdict: PASS

cd paper && xelatex main.tex && xelatex main.tex
  40 pages, 0 error, 0 overfull, 59 outline entries
```

这一步不需要 `data/`、不需要 `work/`、不需要 GPU。它验证的是：**仓库里的表格与论文数字，和 `results/*.json` 里的冻结结果一致**。

## 2. 哪些阶段无数据可跑

| 命令 | 结果 | 说明 |
|---|---|---|
| `check_reproduction.py` | ✅ PASS | 只读比对 17 张表与 118 条数字 |
| `-Stage 00_verify_inputs` | ❌ 预期 FAIL | 五个数据目录必须齐；这是刻意设计，不静默跳过 |
| `-Stage 12_tables` | ⚠️ 部分 | `tab_p1_buckets` 依赖 `work/cache/label.npy`，缺数据会 skip，其余表可重建 |
| `-Stage 13_numbers` | ❌ 失败 | `code/11_numbers.py` 需要 `label.npy` 重算 P1 分桶宏 |
| `-Stage 14_ledger` | ⚠️ 会改写 | 会重写 `tab_ledger.tex` 与 `main.tex`；只读核验请用 `check_reproduction.py` |
| 编译 `paper/` | ✅ | 只需要仓库内 `tables/`、`figures/`、`paper/` |

## 3. 有数据时的完整链

数据与 15 个 checkpoint 在 Release 的 `apmcm-2026-data-and-weights-v1.0.0.zip.001/.002/.003`
里（2.8 GiB）。从仓库根目录解压：

```powershell
7z x release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.001 -o solutions\A
```

得到 `solutions/A/data/` 与 `solutions/A/work/*.pt`。`solutions/A/data/` 需要五个目录（或用 `APMCM_DATA`）：

```text
label information/          1000 个 label_*.tif
post-disaster SAR images/   1000 个 after_gf3_hh_*.TIF
pre-disaster optical images/1000 个 before_s2_*.TIF
public/                     官方公开数据（DEM/WorldPop/GHSL/OSM）
aux/dem_tiles/              10 张 Copernicus DEM 训练区瓦片
```

然后：

```powershell
cd solutions/A
python code/00e_fetch_dem.py                 # 只下载 DEM 瓦片
powershell -File .\reproduce.ps1 -Stage 00_verify_inputs
powershell -File .\reproduce.ps1 -Full -Python .\.venv\Scripts\python.exe
```

`-Full` 会训练 15 个成员（v1 九 + v3 六），约 2 小时 RTX 4060 Laptop，然后跑 eval/ensemble/grading/transfer/exposure/siting/figures/tables/numbers/ledger/verify。

## 4. 复现结果的诚实边界

本机用官方数据 + 独立解压的最终 zip 跑过完整链（`_repro/FULL_FINAL`）：

- **P3–P5**：与提交版一致，相关表逐字节相同；
- **P1**：集成 agg 0.8447 vs 提交 0.8413（+0.0033），Brier 0.01804 vs 0.01863；重训随机性；
- **P2**：DP cost 156,699.5 vs 184,863.0（−15.2%）、分级面积 126.00 vs 122.43 km²（+2.9%）；这是**单次重训差异**，不写成“统计波动”；
- **表**：19 个表文件里 15 个逐字节相同，差异集中在 `tab_p1`、`tab_p1_buckets`、`tab_p2`、`tab_ledger`（都依赖重训结果）。

完整对账见 `solutions/A/REPRODUCTION_REPORT.md` 与 `solutions/A/REPRODUCTION_AUDIT.md`。

## 5. 已知不能声称的事

- 不能声称“任意机器一键复现全部数字”：训练在 GPU 上非确定，P1/P2 必然有差异；
- 不能声称“仓库自带数据”：官方 SAR/光学/标签约 1 GB、15 个 checkpoint 各 18–22 MB，均超出支撑包 20 MB 上限；
- 不能声称“Docker 镜像已发布”：`packages/apmcm-repro/Dockerfile` 已提供，但未 build/push 到 GHCR。
