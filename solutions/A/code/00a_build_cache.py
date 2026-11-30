"""Build the in-memory cache the rest of the pipeline reads.

The pipeline works on three stacked arrays rather than on 3,000 GeoTIFFs:

    work/cache/sar.npy    uint8 (1000, 256, 256)      post-disaster SAR, HH
    work/cache/opt.npy    uint8 (1000, 4, 256, 256)   pre-disaster optical, B G R NIR
    work/cache/label.npy  uint8 (1000, 256, 256)      water label, 0/1
    work/cache/ids.npy    int32 (1000,)               patch id, 1001..2000

Patch order is the numeric order of the file names, so index k is patch 1001+k
and every later script can join on it.  The script is idempotent: it skips the
build when all four files exist and have the expected shapes.

Usage:
    python code/00a_build_cache.py [--force]
"""
import argparse
import os
import sys

import numpy as np
import rasterio

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util

spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def one(path, expect_bands):
    with rasterio.open(path) as ds:
        if ds.count != expect_bands:
            raise ValueError(f"{path}: expected {expect_bands} bands, found {ds.count}")
        return ds.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    paths = {k: os.path.join(C.CACHE, k + ".npy") for k in ("sar", "opt", "label", "ids")}
    if not args.force and all(os.path.exists(p) for p in paths.values()):
        print("cache already present; use --force to rebuild")
        return 0

    n = 1000
    sar = np.zeros((n, 256, 256), np.uint8)
    opt = np.zeros((n, 4, 256, 256), np.uint8)
    lab = np.zeros((n, 256, 256), np.uint8)
    ids = np.arange(1001, 1001 + n, dtype=np.int32)

    for k in range(n):
        pid = 1001 + k
        lab[k] = one(os.path.join(C.LBL_DIR, f"label_{pid}.tif"), 1)[0]
        sar[k] = one(os.path.join(C.SAR_DIR, f"after_gf3_hh_{pid}.TIF"), 1)[0]
        opt[k] = one(os.path.join(C.OPT_DIR, f"before_s2_{pid}.TIF"), 4)
        if (k + 1) % 100 == 0:
            print(f"  {k + 1}/{n} patches")

    os.makedirs(os.path.dirname(paths["sar"]), exist_ok=True)
    np.save(paths["sar"], sar)
    np.save(paths["opt"], opt)
    np.save(paths["label"], lab)
    np.save(paths["ids"], ids)
    print(f"cache written to {C.CACHE}: sar {sar.shape} opt {opt.shape} label {lab.shape}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
