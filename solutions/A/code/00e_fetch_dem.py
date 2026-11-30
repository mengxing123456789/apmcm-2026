# -*- coding: utf-8 -*-
"""Download the Copernicus DSM COG tiles used by the training-region DEM mosaic.

The 10 tiles covering N28/N29 x E112..E116 are public (AWS Open Data, no key).
They are ~45 MB each, so they are not shipped inside the 20 MB submission zip;
this script fetches them once into data/aux/dem_tiles, after which
`00c_build_dem.py --region training --dem data/aux/dem_tiles` rebuilds the mosaic.

The Hengzhou tiles (N22/N23 x E108/E109) are already in data/public/DEM.
"""
import os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "aux", "dem_tiles")
BASE = "https://copernicus-dem-30m.s3.amazonaws.com"

TILES = [(28, 112), (28, 113), (28, 114), (28, 115), (28, 116),
         (29, 112), (29, 113), (29, 114), (29, 115), (29, 116)]


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for lat, lon in TILES:
        name = f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"
        path = os.path.join(OUT, name + ".tif")
        if os.path.exists(path) and os.path.getsize(path) > 1_000_000:
            print(f"exists: {name}")
            continue
        url = f"{BASE}/{name}/{name}.tif"
        print(f"downloading {name} ...", flush=True)
        tmp = path + ".part"
        urllib.request.urlretrieve(url, tmp)
        os.replace(tmp, path)
        print(f"  {os.path.getsize(path)/1e6:.1f} MB")
    print(f"DEM tiles in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
