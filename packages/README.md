# Packages · 可复现环境

这里放的是**环境包**，不是论文代码。GitHub 右侧栏的 Packages 需要一个可发布的制品；对本项目最合适的是容器镜像 `apmcm-repro`（TeX Live + Python），而不是把 61 个脚本硬塞成一个 Python 包。

## 为什么是容器

- 论文需要 XeLaTeX + 中文字体 + `tocloft`/`caption`/`booktabs` 等宏包；`python:3.11-slim` 镜像里没有。
- 复现脚本需要 numpy/scipy/pandas/scikit-learn/statsmodels/matplotlib/rasterio/pyshp/pymupdf/torch/pulp 的精确版本；`requirements.txt` 已锁定。
- 数据与权重不放进镜像（体积/版权），运行时用 `-v` 挂载 `solutions/A/data` 与 `work`。

## 目录

```text
packages/apmcm-repro/Dockerfile     # 环境定义
packages/apmcm-repro/README.md     # 构建、运行、推 GHCR 的命令
```

## 最短发布路径

```bash
# 在仓库根目录
docker build -f packages/apmcm-repro/Dockerfile -t ghcr.io/<你的用户名>/apmcm-repro:2026 .
echo $GITHUB_TOKEN | docker login ghcr.io -u <你的用户名> --password-stdin
docker push ghcr.io/<你的用户名>/apmcm-repro:2026
```

推完后仓库右侧 Packages 会出现 `apmcm-repro`；在包设置里把它关联到本仓库即可。

## 边界

- 镜像**不包含**官方数据、15 个 checkpoint、论文 PDF；这些走 Release 与 `data_manifest.json`。
- 镜像**不保证**能直接跑 `reproduce.ps1`（PowerShell 是 Windows 脚本）；容器内请用 `python code/*.py` 按 `RUNBOOK.md` 的顺序执行，或装 `pwsh` 后运行。
- 首次构建需要下载 TeX Live，时间取决于网络；镜像体积约 1–1.5 GB，适合 GHCR，不适合塞进 Release。
