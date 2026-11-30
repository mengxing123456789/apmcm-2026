"""Build the 3-arc-second DEM mosaics the later problems read.

The official attachments do not include a DEM.  We use the Copernicus DSM COG
1-arc-second tiles (public, free, no registration), which the paper's Data
Dictionary also lists.  Download the tiles covering the two regions and point
APMCM_DEM at the folder that holds them:

    region "training"  N28/N29 x E112..E116   -> work/dem_mosaic_3as.tif   (6000 x 2400)
    region "hengzhou"  N22/N23 x E108/E109    -> work/dem_hengzhou_3as.tif (2400 x 2400)

Usage:
    python code/00c_build_dem.py --region training
    python code/00c_build_dem.py --region hengzhou

The mosaic is written as float32 on the grid the rest of the pipeline expects,
with -32767 as the no-data value, so a rebuilt mosaic is drop-in compatible.
The tiles are 1 arc second; the mosaic is resampled to 3 arc seconds with
averaging, which is what a 100 m GHSL / 30 m Sentinel analysis needs.
"""
import argparse
import glob
import os
import sys

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util

spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

REGIONS = {
    # name: (left, top, width, height)
    "training": (111.99986111111112, 30.000138888888888, 6000, 2400),
    "hengzhou": (107.99986111111112, 24.000138888888888, 2400, 2400),
}
RES = 0.0008333333
NODATA = -32767.0


def build(region: str, dem_dir: str, force: bool) -> int:
    left, top, width, height = REGIONS[region]
    out = os.path.join(C.WORK, "dem_mosaic_3as.tif" if region == "training" else "dem_hengzhou_3as.tif")
    if os.path.exists(out) and not force:
        print(f"exists: {out} (use --force to rebuild)")
        return 0
    tiles = sorted(glob.glob(os.path.join(dem_dir, "*.tif")))
    if not tiles:
        print(f"no .tif tiles under {dem_dir}; set APMCM_DEM to the tile folder", file=sys.stderr)
        return 2
    right, bottom = left + width * RES, top - height * RES
    keep = []
    for t in tiles:
        with rasterio.open(t) as d:
            b = d.bounds
        if b.right > left and b.left < right and b.top > bottom and b.bottom < top:
            keep.append(t)
    if not keep:
        print(f"none of the {len(tiles)} tiles intersect {region} ({left},{bottom},{right},{top})", file=sys.stderr)
        return 2
    print(f"{region}: mosaicking {len(keep)} of {len(tiles)} tiles")
    src, src_transform = merge(keep, nodata=0)
    dst = np.full((height, width), NODATA, np.float32)
    transform = rasterio.transform.from_origin(left, top, RES, RES)
    reproject(src[0], dst, src_transform=src_transform, src_crs="EPSG:4326",
              dst_transform=transform, dst_crs="EPSG:4326",
              resampling=Resampling.average, src_nodata=0, dst_nodata=NODATA)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    profile = dict(driver="GTiff", height=height, width=width, count=1, dtype="float32",
                   crs="EPSG:4326", transform=transform, nodata=NODATA, compress="deflate")
    with rasterio.open(out, "w", **profile) as d:
        d.write(dst, 1)
    print(f"wrote {out}  {width}x{height}  valid={float((dst != NODATA).mean() * 100):.1f}%")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", choices=sorted(REGIONS), required=True)
    ap.add_argument("--dem", default=os.environ.get("APMCM_DEM", os.path.join(C.AUX, "dem")))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    return build(a.region, a.dem, a.force)


if __name__ == "__main__":
    sys.exit(main())
