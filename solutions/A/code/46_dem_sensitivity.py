"""P5: does rebuilding the DEM from the official tiles move the slope cut?

The submitted package depends on work/dem_hengzhou_3as.tif, a mosaic built by hand.
code/00c_build_dem.py can rebuild it from the official 1-arc-second Copernicus tiles,
but the rebuild is not bit-identical (mean |dz| 2.2 m over the scene).  The siting model
only consumes the DEM through one threshold, slope < 15 degrees, so the question is
whether that threshold changes anywhere near the published solution.

Writes results/p5_dem_sens.json.
"""
import json
import math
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

A = os.path.join(C.WORK, "dem_hengzhou_3as.tif")
B = os.path.join(C.WORK, "dem_hengzhou_rebuilt.tif")


def slope_of(path):
    with rasterio.open(path) as s:
        dem = s.read(1).astype("float32")
        dem[dem == s.nodata] = np.nan
        dy = abs(s.transform.e) * 111320.0
        dx = abs(s.transform.a) * 111320.0 * math.cos(math.radians(23))
        gy, gx = np.gradient(dem)
        sl = np.degrees(np.arctan(np.sqrt((gx / dx) ** 2 + (gy / dy) ** 2)))
        return sl, s.bounds, s.transform


def main():
    sa, ba, ta = slope_of(A)
    sb, bb, tb = slope_of(B)
    if sa.shape != sb.shape:
        print("shapes differ", sa.shape, sb.shape, file=sys.stderr)
        return 2
    m = np.isfinite(sa) & np.isfinite(sb)
    d = np.abs(sa[m] - sb[m])
    cross = ((sa[m] < 15) != (sb[m] < 15))
    out = {
        "dem_a": os.path.basename(A),
        "dem_b": os.path.basename(B),
        "cells": int(m.sum()),
        "slope_diff_deg": {
            "mean": round(float(d.mean()), 4),
            "p95": round(float(np.percentile(d, 95)), 4),
            "max": round(float(d.max()), 4),
        },
        "cells_crossing_15deg": int(cross.sum()),
        "cells_crossing_15deg_pct": round(float(cross.mean() * 100), 4),
        "sites": [],
    }
    with open(os.path.join(C.RES, "p5_opt.json"), encoding="utf-8") as f:
        p5 = json.load(f)
    rec = p5["recommended"]
    lons = rec["lon"] if isinstance(rec["lon"], (list, tuple)) else [rec["lon"]]
    lats = rec["lat"] if isinstance(rec["lat"], (list, tuple)) else [rec["lat"]]
    with rasterio.open(A) as s:
        for lon, lat in zip(lons, lats):
            r = int((s.bounds.top - lat) / abs(s.transform.e))
            c = int((lon - s.bounds.left) / s.transform.a)
            r = min(max(r, 1), s.height - 2)
            c = min(max(c, 1), s.width - 2)
            out["sites"].append({
                "lon": round(lon, 4), "lat": round(lat, 4),
                "slope_a": round(float(sa[r, c]), 2),
                "slope_b": round(float(sb[r, c]), 2),
            })
    slopes = [max(x["slope_a"], x["slope_b"]) for x in out["sites"]]
    out["max_slope_at_sites"] = round(max(slopes), 2)
    # Decisive test: rerun the optimiser with the rebuilt DEM and compare solutions.
    rb = os.path.join(C.RES, "p5_opt_dem_rebuilt.json")
    if os.path.exists(rb):
        rebuilt = json.load(open(rb, encoding="utf-8"))
        sa = set(p5["recommended"]["sites"])
        sb = set(rebuilt["recommended"]["sites"])
        out["optimiser"] = {
            "published_sites": sorted(sa),
            "rebuilt_sites": sorted(sb),
            "overlap": len(sa & sb),
            "moved": len(sa ^ sb),
            "published_total_dist": p5["recommended"]["total_dist"],
            "rebuilt_total_dist": rebuilt["recommended"]["total_dist"],
        }
        out["verdict"] = ("site set unchanged under the rebuilt DEM"
                          if not (sa ^ sb) else "site set changes under the rebuilt DEM")
    else:
        out["verdict"] = ("a site sits near the cut; rerun the optimiser"
                          if max(slopes) >= 10 else "no site is within 5 degrees of the cut")
    os.makedirs(C.RES, exist_ok=True)
    with open(os.path.join(C.RES, "p5_dem_sens.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
