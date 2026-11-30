# -*- coding: utf-8 -*-
"""P4: 1-km grid exposure assessment for the Hengzhou flood.

Data: P3 flood mask (2026-07-16 vs 2026-07-04), GHSL built-up surface 2020
(100 m, m2 per cell), WorldPop 2020 (90 m, persons per cell), OSM roads/POIs.
"""
import os, sys, json, glob
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling, transform_bounds, transform as wtransform
from rasterio.features import rasterize
import shapefile
sys.path.insert(0, os.path.dirname(__file__))
from importlib import import_module
C = import_module('00_common')

GHSL = os.path.join(C.AUX, "ghsl", "GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R7_C29.tif")
POPW = os.path.join(C.WORK, 'pop_window.npz')
OSM = os.path.join(C.AUX, "osm")
SCENE_DIR = C.PUBLIC
DATE_DIRS = {'2026-07-04': os.path.join(SCENE_DIR, 'Browser_images (1)'),
             '2026-07-16': os.path.join(SCENE_DIR, 'Browser_images (2)')}
GROWTH = 0.003  # annual population growth assumption 2020-2026


def find_band(d, band):
    for f in glob.glob(os.path.join(d, '*.tif*')):
        p = os.path.basename(f).split('_')
        if len(p) >= 4 and p[-4] == band:
            return f
    raise FileNotFoundError((d, band))


def main():
    masks = np.load(os.path.join(C.WORK, 'p3_masks.npz'))
    flood = masks['new_main'].astype(bool)
    with rasterio.open(find_band(DATE_DIRS['2026-07-04'], 'VV')) as s:
        shape, transform, crs = s.shape, s.transform, s.crs
        left, bottom, right, top = s.bounds.left, s.bounds.bottom, s.bounds.right, s.bounds.top
    resx, resy = abs(transform.a), abs(transform.e)
    px = resx * resy
    scene_km2 = shape[0] * shape[1] * px / 1e6

    # ---- GHSL built-up (m2 per target pixel) ----
    b = transform_bounds(crs, 'ESRI:54009', left, bottom, right, top)
    with rasterio.open(GHSL) as src:
        from rasterio.windows import from_bounds
        win = from_bounds(*b, transform=src.transform)
        win = win.round_offsets().round_lengths()
        src_arr = src.read(1, window=win).astype('float32')
        src_arr[src_arr == src.nodata] = 0
        src_tr = src.window_transform(win)
        src_crs = src.crs
    built = np.zeros(shape, dtype='float32')
    reproject(source=src_arr, destination=built, src_transform=src_tr, src_crs=src_crs,
              dst_transform=transform, dst_crs=crs, resampling=Resampling.average)
    built *= px / 10000.0   # m2 per 100m cell -> m2 per 23m pixel
    built = np.clip(built, 0, px)

    # ---- WorldPop ----
    z = np.load(POPW)
    pop_src = z['pop'].astype('float32')
    a, bb, c, d, e, f = [float(v) for v in z['wtr']]
    pop_tr = rasterio.transform.Affine(a, bb, c, d, e, f)
    pop = np.zeros(shape, dtype='float32')
    reproject(source=pop_src, destination=pop, src_transform=pop_tr, src_crs='EPSG:4326',
              dst_transform=transform, dst_crs=crs, resampling=Resampling.average)
    # source pixel area vs target pixel area (persons per source cell -> per target pixel)
    src_px_area = abs(a * e) * 111320.0 * 111320.0 * np.cos(np.deg2rad(22.7))
    pop *= (px / src_px_area) * ((1 + GROWTH) ** 6)

    # ---- road mask ----
    road = np.zeros(shape, dtype='uint8')
    sf = shapefile.Reader(os.path.join(OSM, 'gis_osm_roads_free_1.shp'))
    geoms = []
    for i in range(len(sf)):
        try:
            sp = sf.shape(i)
        except Exception:
            continue
        if not sp.points:
            continue
        pts = np.asarray(sp.points, dtype=float)
        if pts[:, 0].max() < 108.9 or pts[:, 0].min() > 109.65 or pts[:, 1].max() < 22.35 or pts[:, 1].min() > 23.05:
            continue
        xs, ys = wtransform('EPSG:4326', 'EPSG:32649', pts[:, 0].tolist(), pts[:, 1].tolist())
        geoms.append(({'type': 'LineString', 'coordinates': list(zip(xs, ys))}, 1))
    road = rasterize(geoms, out_shape=shape, transform=transform, fill=0, dtype='uint8').astype(bool)
    road_km_total = road.sum() * resx / 1000.0

    # ---- 1-km grid aggregation ----
    cols = np.arange(shape[1]); rows = np.arange(shape[0])
    xs = left + (cols + 0.5) * resx
    ys = top - (rows + 0.5) * resy
    nx = int(np.ceil((right - left) / 1000.0)); ny = int(np.ceil((top - bottom) / 1000.0))
    ci = np.clip(((xs - left) // 1000).astype(int), 0, nx - 1)
    cj = np.clip(((ys - bottom) // 1000).astype(int), 0, ny - 1)
    cell = np.zeros(shape, dtype='int32')
    cell[:, :] = cj[:, None] * nx + ci[None, :]

    # intensity: relative VV drop on flooded pixels
    with rasterio.open(find_band(DATE_DIRS['2026-07-04'], 'VV')) as s:
        vv0 = s.read(1).astype('float32')
    with rasterio.open(find_band(DATE_DIRS['2026-07-16'], 'VV')) as s:
        vv1 = s.read(1).astype('float32')
    drop = np.clip((vv0 - vv1) / np.maximum(vv0, 1e-3), 0, 1).astype('float32')
    drop[~flood] = 0

    ncell = nx * ny
    def agg(v):
        return np.bincount(cell.ravel(), weights=v.ravel(), minlength=ncell)
    flood_area = agg(flood.astype('float32')) * px / 1e6
    pop_exp = agg(pop * flood)
    built_exp = agg(built * flood)
    road_exp = agg(road & flood) * resx / 1000.0
    inten = np.zeros(ncell); cnt = np.bincount(cell[flood].ravel(), minlength=ncell)
    np.add.at(inten, cell[flood].ravel(), drop[flood])
    inten = np.divide(inten, np.maximum(cnt, 1))

    # composite index among flooded cells
    valid = flood_area > 0
    def rank(v):
        out = np.zeros_like(v, dtype='float32')
        idx = np.where(valid)[0]
        order = np.argsort(np.argsort(v[idx]))
        out[idx] = order / max(len(idx) - 1, 1)
        return out
    flood_fraction = np.clip(flood_area, 0.0, 1.0)   # cell area is 1 km^2
    comp = (0.35 * rank(pop_exp) + 0.25 * rank(built_exp) + 0.15 * rank(road_exp)
            + 0.15 * rank(inten) + 0.10 * flood_fraction)
    comp[~valid] = 0

    # top cells with lon/lat
    top_idx = np.argsort(-comp)[:10]
    top_rows = []
    for k in top_idx:
        if comp[k] <= 0: continue
        cx = left + ((k % nx) + 0.5) * 1000
        cy = bottom + ((k // nx) + 0.5) * 1000
        lon, lat = wtransform('EPSG:32649', 'EPSG:4326', [cx], [cy])
        lon = float(np.asarray(lon).ravel()[0]); lat = float(np.asarray(lat).ravel()[0])
        top_rows.append(dict(cell=int(k), lon=round(lon, 5), lat=round(lat, 5),
                             flood_km2=round(float(flood_area[k]), 3), pop=round(float(pop_exp[k]), 1),
                             built_m2=round(float(built_exp[k]), 0), road_km=round(float(road_exp[k]), 3),
                             intensity=round(float(inten[k]), 3), flood_fraction=round(float(flood_fraction[k]), 4),
                             score=round(float(comp[k]), 3)))

    # ---- POIs ----
    poi = {'hospital': [], 'clinic': [], 'doctors': [], 'shelter': [], 'school': []}
    for fn in ['gis_osm_pois_free_1.shp', 'gis_osm_pois_a_free_1.shp']:
        sfp = shapefile.Reader(os.path.join(OSM, fn))
        for i in range(len(sfp)):
            try:
                sp = sfp.shape(i); rec = sfp.record(i)
            except Exception:
                continue
            if not sp.points: continue
            x, y = sp.points[0]
            if not (108.95 <= x <= 109.60 and 22.40 <= y <= 23.00): continue
            fc = str(rec.as_dict().get('fclass', ''))
            if fc in poi:
                # locate in mask
                xx, yy = wtransform('EPSG:4326', 'EPSG:32649', [x], [y])
                x0 = float(np.asarray(xx).ravel()[0]); y0 = float(np.asarray(yy).ravel()[0])
                cc = int((x0 - left) // resx); rr = int((top - y0) // resy)
                inside = 0 <= rr < shape[0] and 0 <= cc < shape[1] and flood[rr, cc]
                poi[fc].append(dict(name=str(rec.as_dict().get('name', '')), lon=round(float(x), 5),
                                    lat=round(float(y), 5), in_flood=bool(inside)))

    out = dict(
        data=dict(ghsl='GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R7_C29.tif',
                  worldpop='chn_ppp_2020_UNadj_constrained.tif', growth_rate=GROWTH,
                  osm_roads='gis_osm_roads_free_1.shp', osm_pois='gis_osm_pois_*.shp'),
        scene=dict(km2=round(scene_km2, 2), grid=[nx, ny], cell_km2=1.0),
        flood=dict(area_km2=round(float(flood.sum()) * px / 1e6, 2),
                   flooded_cells=int(valid.sum()), share_pct=round(float(flood.sum()) * px / 1e6 / scene_km2 * 100, 4)),
        totals=dict(population=round(float(pop.sum()), 0), built_m2=round(float(built.sum()), 0),
                    road_km=round(float(road_km_total), 2),
                    pop_density_km2=round(float(pop.sum()) / scene_km2, 1)),
        exposure=dict(population=round(float(pop_exp.sum()), 0), built_m2=round(float(built_exp.sum()), 0),
                      built_share_pct=round(float(built_exp.sum()) / max(float(built.sum()), 1) * 100, 3),
                      road_km=round(float(road_exp.sum()), 2),
                      road_share_pct=round(float(road_exp.sum()) / max(float(road_km_total), 1) * 100, 3),
                      mean_intensity=round(float(inten[valid].mean()), 3) if valid.any() else 0,
                      mean_flood_fraction=round(float(flood_fraction[valid].mean()), 4) if valid.any() else 0,
                      mean_index=round(float(comp[valid].mean()), 4) if valid.any() else 0,
                      pop_density_flood=round(float(pop_exp.sum()) / max(float(flood.sum()) * px / 1e6, 1e-6), 1),
                      pop_density_scene=round(float(pop.sum()) / scene_km2, 1),
                      density_ratio=round((float(pop_exp.sum()) / max(float(flood.sum()) * px / 1e6, 1e-6)) /
                                          max(float(pop.sum()) / scene_km2, 1e-6), 3)),
        poi_counts={k: len(v) for k, v in poi.items()},
        poi_in_flood={k: int(sum(1 for z in v if z['in_flood'])) for k, v in poi.items()},
        poi_detail={k: v for k, v in poi.items() if k in ('hospital', 'clinic', 'doctors', 'shelter')},
        top_cells=top_rows,
    )
    with open(os.path.join(C.RES, 'p4_exposure.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    # grid CSV
    import csv
    with open(os.path.join(C.WORK, 'p4_grid.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['cell', 'row', 'col', 'lon', 'lat', 'flood_km2', 'pop_exposed', 'built_m2', 'road_km', 'intensity', 'flood_fraction', 'score'])
        for k in range(ncell):
            if flood_area[k] <= 0: continue
            cx = left + ((k % nx) + 0.5) * 1000; cy = bottom + ((k // nx) + 0.5) * 1000
            lon, lat = wtransform('EPSG:32649', 'EPSG:4326', [cx], [cy])
            lon = float(np.asarray(lon).ravel()[0]); lat = float(np.asarray(lat).ravel()[0])
            w.writerow([k, k // nx, k % nx, round(lon, 5), round(lat, 5),
                        round(float(flood_area[k]), 4), round(float(pop_exp[k]), 2), round(float(built_exp[k]), 1),
                        round(float(road_exp[k]), 4), round(float(inten[k]), 3), round(float(flood_fraction[k]), 4), round(float(comp[k]), 3)])
    print(json.dumps(out, indent=2, ensure_ascii=False)[:5000])


if __name__ == '__main__':
    main()
