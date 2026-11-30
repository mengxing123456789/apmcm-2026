# Portability notes

- 论文与复现脚本使用**相对路径**；`solutions/A/code/00_common.py` 以
  `os.path.dirname(os.path.dirname(__file__))` 定位工程根。
- 数据目录可用 `APMCM_DATA`、`APMCM_DEM`、`APMCM_PUBLIC` 等环境变量覆盖；见
  `solutions/A/README_src.md` 与 `solutions/A/data_manifest.json`。
- `skills/` 里的技能是为作者工作区写的；`mathmodeling` 的 `mmkit.paths.find_paper()`
  支持 `MM_PAPER` 环境变量或当前目录向上查找 `main.tex`。若换工作区，优先设
  `MM_PAPER=<paper-dir>`，不要改脚本。
- `skills/paper-kit/` 已把原商业软件的环境变量改为 `PAPERKIT_*`，并把绝对路径改为
  相对路径；`INSTALL_NOTE.md` 记录了来源与中性化范围。
- `official/` 只保留题面、规范与模板；原始附件数据、DEM 瓦片、训练权重不在仓库内，
  避免超过 GitHub 单文件限制与赛题 20 MB 支撑包上限。
