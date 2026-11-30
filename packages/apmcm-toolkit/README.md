# `apmcm-toolkit` — 离线核对器的可安装包装

这是一个**很薄的 Python 包**，不是把 61 个脚本塞进 wheel。它只做一件事：
从任意目录找到本仓库的 `solutions/A/check_reproduction.py`，用当前 Python 跑它。

```powershell
python -m pip install packages/apmcm-toolkit/dist/apmcm_toolkit-1.0.0-py3-none-any.whl
cd solutions/A
apmcm-check
```

它会输出 `tables: 17/17`、`numbers: 118/118`、`verdict: PASS`。
`--repo` 可指定仓库根；`APMCM_REPO` 也可。没有原始数据也能跑（只读冻结结果）。

为什么不做成“完整 Python 包”：数据约 1 GB、权重 15 个 18–22 MB，塞进 wheel 既超
PyPI 限制也没有意义；真正需要环境时用 `packages/apmcm-repro/Dockerfile`。
