# -*- coding: utf-8 -*-
"""44_common.py — 三期 Sentinel-1 时序分析的共享载入 / 归一化 / 掩膜工具。

只读原始 GeoTIFF，不改动任何已有产物。口径对齐 code/04_p3_hengzhou.py：
  - VV 单极化，3x3 中值滤波去斑
  - 相对归一化到 2026-06-27（stable 像元分位数映射）
  - 水体阈值 T_STAR = 0.18（对 OSM 常年水体 F1 最优）
  - clean_mask：最小 MIN_PX 像元连通域
新增（本轮引入，不改旧口径）：
  - NODATA 判据：像元值 == 0 视为填充值（实测正最小值 1.7e-06，
    0 与正最小值之间是断崖，且 0 值像元 90% 落在 OSM 常年水面上）
"""
import os
import glob

import numpy as np
import rasterio
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
WORK = os.path.join(ROOT, "work")

DATA = os.environ.get("APMCM_DATA", os.path.join(ROOT, "data"))
BASE = os.environ.get("APMCM_PUBLIC", os.path.join(DATA, "public"))
DIRS = {
    "2026-06-27": "Browser_images",
    "2026-07-04": "Browser_images (1)",
    "2026-07-16": "Browser_images (2)",
}
DATES = ["2026-06-27", "2026-07-04", "2026-07-16"]
SHORT = {"2026-06-27": "0627", "2026-07-04": "0704", "2026-07-16": "0716"}
REF = "2026-06-27"
T_STAR = 0.18
MIN_PX = 5


def _band(d, b):
    """按文件名第 -4 段（VV / VH）定位波段文件。"""
    for f in sorted(glob.glob(os.path.join(BASE, d, "*.tif*"))):
        p = os.path.basename(f).split("_")
        if len(p) >= 4 and p[-4] == b:
            return f
    raise FileNotFoundError("band %s not found in %s" % (b, d))


def load():
    """读三期 VV/VH 与像元面积（m^2）。"""
    V, H, px = {}, {}, None
    for dt in DATES:
        with rasterio.open(_band(DIRS[dt], "VV")) as s:
            V[dt] = s.read(1).astype("f4")
            tr = s.transform
        with rasterio.open(_band(DIRS[dt], "VH")) as s:
            H[dt] = s.read(1).astype("f4")
        if px is None:
            px = abs(tr.a) * abs(tr.e)
    return V, H, float(px)


def valid(V):
    """有效像元：值 > 0。0 是填充值，不是「极暗」。"""
    return {dt: (V[dt] > 0) for dt in DATES}


def normalize(V, ref=REF):
    """相对归一化到 ref 期（与 04_p3_hengzhou.py 完全同口径）。"""
    N, info = {}, {}
    for dt in DATES:
        if dt == ref:
            N[dt] = V[dt].copy()
            info[dt] = {"gain": 1.0, "offset": 0.0, "stable_px": int((V[dt] > 0).sum())}
            continue
        st = (V[ref] > 0.40) & (V[dt] > 0.40)
        qr = np.percentile(V[ref][st], [10, 50, 90])
        qt = np.percentile(V[dt][st], [10, 50, 90])
        g = float((qr[2] - qr[0]) / max(qt[2] - qt[0], 1e-6))
        o = float(qr[1] - g * qt[1])
        x = np.clip(g * V[dt] + o, 0, None).astype("f4")
        x[V[dt] <= 0] = 0.0
        N[dt] = x
        info[dt] = {"gain": round(g, 6), "offset": round(o, 6), "stable_px": int(st.sum())}
    return N, info


def smooth(N):
    """3x3 中值滤波（与论文同口径）。"""
    return {dt: ndimage.median_filter(N[dt], size=3) for dt in DATES}


def clean(m, n=MIN_PX):
    """去掉小于 n 像元的连通域。"""
    lab, k = ndimage.label(m)
    if k == 0:
        return m
    sz = np.bincount(lab.ravel())
    keep = sz >= n
    keep[0] = False
    return keep[lab]


def km2(n, px):
    return float(n) * px / 1e6


def px2km2(px):
    return px / 1e6


def write_json(name, obj):
    import json
    os.makedirs(RES, exist_ok=True)
    p = os.path.join(RES, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=False)
    return p
