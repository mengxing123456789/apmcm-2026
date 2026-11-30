# -*- coding: utf-8 -*-
"""Two sensitivities the siting model has to answer.

J15 -- the model carries three arbitrary numbers: the demand aggregation is a
K-means over weighted cells, the coverage radius is 10 km, and every great-circle
distance is multiplied by a circuity factor of 1.3. None of them was justified, so
this script re-solves the p-median under alternatives and reports how far the
chosen sites move.

J16 -- the flood map itself is uncertain by a factor of 3.5 between defensible
baselines (6.51 to 22.99 km2, from p3_results.json). The siting model consumes
that map, so the flood bonus is rescaled with it, which changes which cells carry
demand weight.

The data pipeline below mirrors 06_p5_opt.py exactly -- same population window,
same DEM, same candidate rules -- so the numbers are comparable to the ones in
the paper. Only the swept parameter changes between runs.
"""
import os, sys, json, math, glob
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, transform as wtransform, Resampling
from sklearn.cluster import KMeans
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
C = import_module("00_common")

DEM = os.path.join(C.WORK, "dem_hengzhou_3as.tif")
P4 = os.path.join(C.RES, "p4_exposure.json")
P3 = os.path.join(C.RES, "p3_stats.json")
OUT = os.path.join(C.RES, "p5_sens.json")
OPT = os.path.join(C.RES, "p5_opt.json")


def hav(lon1, lat1, lon2, lat2):
    R = 6371.0
    p1, p2 = np.radians(lat1)[:, None], np.radians(lat2)[None, :]
    dp = p2 - p1
    dl = np.radians(lon2)[None, :] - np.radians(lon1)[:, None]
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def prep(flood_scale=1.0):
    """Everything that does not depend on the swept parameter, computed once."""
    p4 = json.load(open(P4, encoding="utf-8"))
    nx, ny = p4["scene"]["grid"]
    d = os.path.join(C.PUBLIC, "Browser_images (1)")
    f = [x for x in glob.glob(os.path.join(d, "*.tif*")) if os.path.basename(x).split("_")[-4] == "VV"][0]
    with rasterio.open(f) as s:
        left, bottom, right, top = s.bounds
        resx, resy = s.transform.a, -s.transform.e
        crs = s.crs
    xs = left + (np.arange(nx) + 0.5) * 1000
    ys = bottom + (np.arange(ny) + 0.5) * 1000
    gx, gy = np.meshgrid(xs, ys)
    lon, lat = wtransform(crs, "EPSG:4326", gx.ravel().tolist(), gy.ravel().tolist())
    lon = np.asarray(lon); lat = np.asarray(lat)

    z = np.load(os.path.join(C.WORK, "pop_window.npz"))
    pop_src = z["pop"].astype("float32"); a, b, c, dd, e, ff = [float(v) for v in z["wtr"]]
    shape = (int(round((top - bottom) / resy)), int(round((right - left) / resx)))
    pop = np.zeros(shape, dtype="float32")
    reproject(source=pop_src, destination=pop,
              src_transform=rasterio.transform.Affine(a, b, c, dd, e, ff), src_crs="EPSG:4326",
              dst_transform=rasterio.transform.from_origin(left, top, resx, resy), dst_crs=crs,
              resampling=Resampling.average)
    src_area = abs(a * e) * 111320.0 * 111320.0 * math.cos(math.radians(22.7))
    px = resx * resy
    pop *= (px / src_area) * (1.003 ** 6)

    cols = np.arange(shape[1]); rows = np.arange(shape[0])
    pxs = left + (cols + 0.5) * resx; pys = top - (rows + 0.5) * resy
    ci = np.clip(((pxs - left) // 1000).astype(int), 0, nx - 1)
    cj = np.clip(((pys - bottom) // 1000).astype(int), 0, ny - 1)
    cell = np.zeros(shape, dtype="int64"); cell[:, :] = cj[:, None] * nx + ci[None, :]
    pop_cell = np.bincount(cell.ravel(), weights=pop.ravel(), minlength=nx * ny)

    grid = pd.read_csv(os.path.join(C.WORK, "p4_grid.csv"))
    flood_cell = np.zeros(nx * ny)
    flood_cell[grid.cell.values.astype(int)] = grid.flood_km2.values
    # rescaling the flood term is how a different baseline enters the demand weight
    flood_cell = np.clip(flood_cell * flood_scale, 0, 1)

    with rasterio.open(DEM) as s:
        dem = s.read(1).astype("float32"); dem[dem == s.nodata] = np.nan
        dy = abs(s.transform.e) * 111320.0
        dxv = abs(s.transform.a) * 111320.0 * math.cos(math.radians(23))
        gyv, gxv = np.gradient(dem)
        slope = np.degrees(np.arctan(np.sqrt((gxv / dxv) ** 2 + (gyv / dy) ** 2)))
        rr = np.clip(((s.bounds.top - gy.ravel()) / abs(s.transform.e)).astype(int), 0, s.height - 1)
        cc = np.clip(((gx.ravel() - s.bounds.left) / s.transform.a).astype(int), 0, s.width - 1)
        slope_cell = slope[rr, cc]
    slope_cell = np.nan_to_num(slope_cell, nan=90)

    dem_mask = pop_cell > 20
    w = pop_cell * (1.0 + 2.0 * flood_cell)
    w[~dem_mask] = 0
    return dict(lon=lon, lat=lat, pop_cell=pop_cell, flood_cell=flood_cell,
                slope_cell=slope_cell, w=w, nx=nx, ny=ny)


def build(ctx, n_demand, circuity):
    lon, lat, w = ctx["lon"], ctx["lat"], ctx["w"]
    flood_cell, slope_cell, pop_cell = ctx["flood_cell"], ctx["slope_cell"], ctx["pop_cell"]
    idx = np.where(w > 0)[0]
    kd = min(n_demand, len(idx))
    km = KMeans(n_clusters=kd, random_state=2026, n_init=4).fit(np.c_[lon[idx], lat[idx]], sample_weight=w[idx])
    dlon = np.array([np.average(lon[idx][km.labels_ == k], weights=w[idx][km.labels_ == k]) for k in range(kd)])
    dlat = np.array([np.average(lat[idx][km.labels_ == k], weights=w[idx][km.labels_ == k]) for k in range(kd)])
    dw = np.array([w[idx][km.labels_ == k].sum() for k in range(kd)])

    fl = np.where(flood_cell > 0)[0]
    clon = np.average(lon[fl], weights=flood_cell[fl]); clat = np.average(lat[fl], weights=flood_cell[fl])
    zone = (dlon >= clon).astype(int) * 2 + (dlat >= clat).astype(int)

    cand = np.where((flood_cell < 0.05) & (slope_cell < 15) & (pop_cell < 8000))[0]
    dcf = hav(lon[cand], lat[cand], np.array([clon]), np.array([clat])).ravel()
    cand = cand[(dcf > 1.0) & (dcf < 30.0)]
    kc = min(180, len(cand))
    kmc = KMeans(n_clusters=kc, random_state=2027, n_init=4).fit(np.c_[lon[cand], lat[cand]])
    csel = []
    for k in range(kc):
        members = cand[kmc.labels_ == k]
        if len(members) == 0:
            continue
        ctr = kmc.cluster_centers_[k]
        j = members[np.argmin((lon[members] - ctr[0]) ** 2 + (lat[members] - ctr[1]) ** 2)]
        csel.append(j)
    csel = np.array(sorted(set(csel)))
    D = hav(np.array(dlon), np.array(dlat), lon[csel], lat[csel]) * circuity
    D = np.maximum(D, 0.05)
    return dw, D, zone, dlon, dlat, csel


def greedy(dw, D, zone, P=10, lon=None, lat=None, csel=None):
    """Pure distance greedy, the same rule that produces the paper's alpha=0 arm."""
    zones = np.unique(zone)
    dmin = np.full(len(dw), 1e6); sel = []
    for _ in range(P):
        gains = [(dw * np.maximum(0, dmin - D[:, j])).sum() for j in range(D.shape[1])]
        j = int(np.argmax(gains))
        if j in sel:
            break
        sel.append(j); dmin = np.minimum(dmin, D[:, j])
    dmin = D[:, sel].min(axis=1)
    cov = {int(z): float(dw[(zone == z) & (dmin <= 10)].sum() / max(dw[zone == z].sum(), 1e-9)) for z in zones}
    slon = [round(float(lon[csel[j]]), 4) for j in sel] if (lon is not None and csel is not None) else []
    slat = [round(float(lat[csel[j]]), 4) for j in sel] if (lat is not None and csel is not None) else []
    return dict(sites=[int(s) for s in sel], site_lon=slon, site_lat=slat,
                total_dist=float((dw * dmin).sum()),
                mean_dist_km=float((dw * dmin).sum() / dw.sum()),
                coverage=float((dw * (dmin <= 10)).sum() / dw.sum()),
                min_zone_cov=float(min(cov.values())))


def shared(pts, ref_lon, ref_lat, tol=0.02):
    """Count reference sites that a re-solve reproduces, comparing coordinates.

    The paper's plan is stored as global grid-cell ids and this script works in
    candidate-list indices, so the two cannot be intersected as sets. Coordinates
    are the only common key; 0.02 degrees is about 2 km, which is the resolution
    at which two "same" sites are actually the same place.
    """
    n = 0
    for lo, la in zip(ref_lon, ref_lat):
        for x, y in pts:
            if abs(x - lo) <= tol and abs(y - la) <= tol:
                n += 1
                break
    return n


def main():
    opt = json.load(open(OPT, encoding="utf-8"))
    ref_lon = opt["recommended"]["lon"]
    ref_lat = opt["recommended"]["lat"]

    ctx = prep(1.0)
    dw0, D0, z0, dlon0, dlat0, csel0 = build(ctx, 300, 1.3)
    base = greedy(dw0, D0, z0, lon=ctx["lon"], lat=ctx["lat"], csel=csel0)
    base["label"] = "base (300 points, circuity 1.3)"
    # Two references. The paper's recommended plan is a fairness compromise (alpha > 0),
    # so it is not supposed to equal the distance-greedy plan; the stability question is
    # whether the ALTERNATIVES move relative to the same solver's base run.
    base["shared_vs_paper"] = shared(list(zip(base["site_lon"], base["site_lat"])), ref_lon, ref_lat)
    print(f"{base['label']:<28} mean {base['mean_dist_km']:.3f}  cov {base['coverage']:.4f}  "
          f"minzone {base['min_zone_cov']:.4f}  vs-paper {base['shared_vs_paper']}/10")

    rows = [base]
    for label, n_demand, circ in [("demand points 150", 150, 1.3),
                                  ("demand points 600", 600, 1.3),
                                  ("circuity 1.1", 300, 1.1),
                                  ("circuity 1.5", 300, 1.5),
                                  ("circuity 1.8", 300, 1.8)]:
        dw, D, zone, _dl, _da, csel = build(ctx, n_demand, circ)
        r = greedy(dw, D, zone, lon=ctx["lon"], lat=ctx["lat"], csel=csel)
        r["label"] = label
        r["shared_vs_base"] = shared(list(zip(r["site_lon"], r["site_lat"])),
                                     base["site_lon"], base["site_lat"])
        r["shared_vs_paper"] = shared(list(zip(r["site_lon"], r["site_lat"])), ref_lon, ref_lat)
        rows.append(r)
        print(f"{label:<28} mean {r['mean_dist_km']:.3f}  cov {r['coverage']:.4f}  "
              f"minzone {r['min_zone_cov']:.4f}  vs-base {r['shared_vs_base']}/10  "
              f"vs-paper {r['shared_vs_paper']}/10")

    p3 = json.load(open(P3, encoding="utf-8"))
    bs = p3["baseline_sensitivity"]
    scen = []
    for label, scale in [("flood baseline union (0.416x)", 0.416),
                         ("flood baseline calibrated (1.0x)", 1.0),
                         ("flood baseline intersection (1.253x)", 1.253)]:
        ctx2 = prep(scale)
        dw, D, zone, *_ = build(ctx2, 300, 1.3)
        r = greedy(dw, D, zone, lon=ctx["lon"], lat=ctx["lat"], csel=csel)
        r["label"] = label
        r["shared_vs_base"] = shared(list(zip(r["site_lon"], r["site_lat"])),
                                     base["site_lon"], base["site_lat"])
        r["shared_vs_paper"] = shared(list(zip(r["site_lon"], r["site_lat"])), ref_lon, ref_lat)
        scen.append(r)
        print(f"{label:<28} mean {r['mean_dist_km']:.3f}  cov {r['coverage']:.4f}  "
              f"minzone {r['min_zone_cov']:.4f}  vs-base {r['shared_vs_base']}/10  "
              f"vs-paper {r['shared_vs_paper']}/10")

    allr = rows + scen
    out = dict(reference_lon=ref_lon, reference_lat=ref_lat,
               parameter=rows, flood_map=scen,
               min_shared_vs_base=min(r.get("shared_vs_base", 10) for r in allr),
               max_shared_vs_base=max(r.get("shared_vs_base", 10) for r in allr),
               min_shared_vs_paper=min(r["shared_vs_paper"] for r in allr),
               max_shared_vs_paper=max(r["shared_vs_paper"] for r in allr),
               mean_minzone_min=min(r["min_zone_cov"] for r in allr),
               mean_minzone_max=max(r["min_zone_cov"] for r in allr),
               p3_baselines={k: bs[k]["area_km2"] for k in ("union", "2026-07-04", "inter")},
               note=("shared_sites counts how many of the ten recommended sites survive a re-solve under "
                     "the alternative; it is the stability measure for the plan."))
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"vs base greedy {out['min_shared_vs_base']}..{out['max_shared_vs_base']} of 10; "
          f"vs paper plan {out['min_shared_vs_paper']}..{out['max_shared_vs_paper']} of 10; "
          f"worst-zone coverage {out['mean_minzone_min']:.4f}..{out['mean_minzone_max']:.4f}")


if __name__ == "__main__":
    main()
