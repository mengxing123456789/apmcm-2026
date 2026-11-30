# -*- coding: utf-8 -*-
"""Build work/pop_window.npz from the official WorldPop raster.

The submission pipeline consumes work/pop_window.npz in P4/P5 but the original
project had no builder script.  This recreates it from public data only.
"""
import os, sys, importlib.util
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

PUBLIC = C.PUBLIC
WP = os.path.join(PUBLIC, "WorldPop", "chn_ppp_2020_UNadj_constrained.tif")
OUT = os.path.join(C.WORK, "pop_window.npz")


def find_s1():
    root = os.path.join(PUBLIC, "Browser_images (1)")
    for name in sorted(os.listdir(root)):
        if name.lower().endswith((".tif", ".tiff")):
            return os.path.join(root, name)
    raise FileNotFoundError("no Sentinel-1 GeoTIFF in public/Browser_images (1)")


def main():
    if os.path.exists(OUT) and "--force" not in sys.argv:
        print("pop_window.npz exists; use --force to rebuild")
        return
    os.makedirs(C.WORK, exist_ok=True)
    s1 = find_s1()
    with rasterio.open(s1) as ds:
        b = ds.bounds; crs = ds.crs
    wgs = transform_bounds(crs, "EPSG:4326", b.left, b.bottom, b.right, b.top)
    with rasterio.open(WP) as wp:
        win = from_bounds(*wgs, wp.transform)
        pop = wp.read(1, window=win).astype(np.float64)
        wtr = wp.window_transform(win)
    pop[pop < 0] = 0
    np.savez(OUT, pop=pop, wtr=[wtr.a, wtr.b, wtr.c, wtr.d, wtr.e, wtr.f])
    print("[pop] built", OUT, pop.shape, "bbox", tuple(round(x, 5) for x in wgs))


if __name__ == "__main__":
    main()
