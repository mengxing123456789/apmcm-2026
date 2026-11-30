# -*- coding: utf-8 -*-
"""P4 (innovation): exposure as an interval, not a point.

The published exposure figure (1,906 persons) is a single number computed from one
flood mask. That mask is the product of two arbitrary choices: the VV threshold
(t* = 0.18) and the pre-flood baseline scene (2026-07-04). Both choices move the
flooded area by a factor of several, so a point estimate of exposure is not
defensible on its own.

This script builds a scenario set from those two choices, recomputes exposure for
every cell of the set, and reports

  (a) the exposure interval (population, built-up surface),
  (b) the robust core: cells flooded under every scenario,
  (c) how many people a dispatch policy based only on the robust core would miss.

Everything is recomputed from the raw Sentinel-1 scenes so the scenario grid is
exact rather than interpolated from the published sensitivity table.
"""
import os, sys, json, glob, itertools
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling, transform_bounds, transform as wtransform
from rasterio.features import rasterize
from scipy import ndimage
import shapefile
sys.path.insert(0, os.path.dirname(__file__))
from importlib import import_module
C = import_module('00_common')

BASE = C.PUBLIC
SCENES = {'2026-06-27': os.path.join(BASE, 'Browser_images'),
          '2026-07-04': os.path.join(BASE, 'Browser_images (1)'),
          '2026-07-16': os.path.join(BASE, 'Browser_images (2)')}
FIRST, PRE, FLOOD = '2026-06-27', '2026-07-04', '2026-07-16'
GHSL = os.path.join(C.AUX, "ghsl", "GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R7_C29.tif")
POPW = os.path.join(C.WORK, 'pop_window.npz')
OSM = os.path.join(C.AUX, "osm")
GROWTH = 0.003
THRESHOLDS = [0.14, 0.16, 0.18, 0.20, 0.22]
BASELINES = ['pre', 'first', 'union', 'inter']
MIN_PX = 5


def find_band(d, band):
    for f in glob.glob(os.path.join(d, '*.tif*')):
        p = os.path.basename(f).split('_')
        if len(p) >= 4 and p[-4] == band:
            return f
    raise FileNotFoundError((d, band))


def read_scenes():
    V = {}
    for dt, d in SCENES.items():
        with rasterio.open(find_band(d, 'VV')) as s:
            V[dt] = s.read(1).astype('float32')
            if dt == PRE:
                shape, transform, crs = s.shape, s.transform, s.crs
                bounds = (s.bounds.left, s.bounds.bottom, s.bounds.right, s.bounds.top)
    return V, shape, transform, crs, bounds


def normalise(V):
    """Relative radiometric normalisation onto the first scene.

    Identical rule to `04_p3_hengzhou.py`: a gain AND an offset fitted on stable land
    (VV > 0.40 in both scenes) by matching the 10/50/90 percentiles. The offset matters:
    with gain alone the published chain does not reproduce its own 15.64 km2 at t = 0.18.
    """
    ref = V[FIRST]                      # percentile fit on the RAW scene, as in 04
    out = {FIRST: ndimage.median_filter(ref, 3)}
    gains = {}
    for dt in (PRE, FLOOD):
        img = V[dt]
        stable = (ref > 0.40) & (img > 0.40) & np.isfinite(ref) & np.isfinite(img)
        qr = np.percentile(ref[stable], [10, 50, 90])
        qt = np.percentile(img[stable], [10, 50, 90])
        gain = float((qr[2] - qr[0]) / max(qt[2] - qt[0], 1e-6))
        offset = float(qr[1] - gain * qt[1])
        x = np.clip(gain * img + offset, 0, None).astype('float32')
        x[img <= 0] = 0
        out[dt] = ndimage.median_filter(x, 3)
        gains[dt] = dict(gain=round(gain, 5), offset=round(offset, 5),
                         stable_px=int(stable.sum()))
    return out, gains


def clean(m, min_px=MIN_PX):
    """Remove components smaller than min_px. 4-connectivity, as in 04_p3_hengzhou.py."""
    lb, n = ndimage.label(m)
    if n == 0:
        return m
    sz = np.bincount(lb.ravel())
    keep = sz >= min_px
    keep[0] = False
    return keep[lb]


def main():
    V, shape, transform, crs, bounds = read_scenes()
    left, bottom, right, top = bounds
    resx, resy = abs(transform.a), abs(transform.e)
    px = resx * resy
    km2 = px / 1e6
    scene_km2 = shape[0] * shape[1] * km2

    N, gains = normalise(V)
    print(f"[norm] gains {gains}")

    # ---- exposure layers (identical recipe to 05_p4_exposure.py) ----
    b = transform_bounds(crs, 'ESRI:54009', left, bottom, right, top)
    with rasterio.open(GHSL) as src:
        from rasterio.windows import from_bounds
        win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
        arr = src.read(1, window=win).astype('float32')
        arr[arr == src.nodata] = 0
        str_ = src.window_transform(win)
        scrs = src.crs
    built = np.zeros(shape, dtype='float32')
    reproject(source=arr, destination=built, src_transform=str_, src_crs=scrs,
              dst_transform=transform, dst_crs=crs, resampling=Resampling.average)
    built *= px / 10000.0
    built = np.clip(built, 0, px)

    z = np.load(POPW)
    pop_src = z['pop'].astype('float32')
    a_, bb_, c_, d_, e_, f_ = [float(v) for v in z['wtr']]
    pop_tr = rasterio.transform.Affine(a_, bb_, c_, d_, e_, f_)
    pop = np.zeros(shape, dtype='float32')
    reproject(source=pop_src, destination=pop, src_transform=pop_tr, src_crs='EPSG:4326',
              dst_transform=transform, dst_crs=crs, resampling=Resampling.average)
    src_px_area = abs(a_ * e_) * 111320.0 * 111320.0 * np.cos(np.deg2rad(22.7))
    pop *= (px / src_px_area) * ((1 + GROWTH) ** 6)
    pop_total = float(pop.sum())
    built_total = float(built.sum())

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
        if pts[:, 0].max() < 108.9 or pts[:, 0].min() > 109.65:
            continue
        if pts[:, 1].max() < 22.35 or pts[:, 1].min() > 23.05:
            continue
        xs, ys = wtransform('EPSG:4326', 'EPSG:32649', pts[:, 0].tolist(), pts[:, 1].tolist())
        geoms.append(({'type': 'LineString', 'coordinates': list(zip(xs, ys))}, 1))
    road = rasterize(geoms, out_shape=shape, transform=transform, fill=0,
                     dtype='uint8').astype(bool)
    road_km_total = road.sum() * resx / 1000.0

    # ---- 1-km decision grid ----
    cols = np.arange(shape[1]); rows = np.arange(shape[0])
    xs = left + (cols + 0.5) * resx
    ys = top - (rows + 0.5) * resy
    nx = int(np.ceil((right - left) / 1000.0)); ny = int(np.ceil((top - bottom) / 1000.0))
    ci = np.clip(((xs - left) // 1000).astype(int), 0, nx - 1)
    cj = np.clip(((ys - bottom) // 1000).astype(int), 0, ny - 1)
    cell = (cj[:, None] * nx + ci[None, :]).astype('int32')
    ncell = nx * ny

    def agg(v):
        return np.bincount(cell.ravel(), weights=v.ravel(), minlength=ncell)

    pop_cell = agg(pop)
    built_cell = agg(built)

    # ---- scenario grid ----
    def water(dt, t):
        return N[dt] <= t

    # ---- reproduction check: the published chain at t = 0.18 must give 15.64 km2 ----
    repro = clean(water(FLOOD, 0.18) & ~water(PRE, 0.18))
    repro_km2 = float(repro.sum()) * km2
    print(f"[repro] t0.18 baseline=07-04 -> {repro_km2:.2f} km2 (published 15.64)")
    assert abs(repro_km2 - 15.64) < 0.6, (
        f"chain does not reproduce the published 15.64 km2 (got {repro_km2:.2f}); "
        "the scenario grid would not be comparable")

    masks = {}
    rows_out = []
    pop_cell_sc = []          # per-scenario, pixel-weighted exposed population per cell
    built_cell_sc = []
    for t, bl in itertools.product(THRESHOLDS, BASELINES):
        wf = water(FLOOD, t)
        wpre = water(PRE, t)
        wfirst = water(FIRST, t)
        if bl == 'pre':
            base = wpre
        elif bl == 'first':
            base = wfirst
        elif bl == 'union':
            base = wpre | wfirst
        else:
            base = wpre & wfirst
        m = clean(wf & ~base)
        key = f"t{t:.2f}_{bl}"
        masks[key] = m
        pop_cell_sc.append(agg(pop * m))
        built_cell_sc.append(agg(built * m))
        rows_out.append(dict(
            scenario=key, threshold=t, baseline=bl,
            flood_km2=round(float(m.sum()) * km2, 3),
            pop=round(float((pop * m).sum()), 1),
            built_m2=round(float((built * m).sum()), 0),
            road_km=round(float((road & m).sum()) * resx / 1000.0, 3),
            cells=int((agg(m.astype('float32')) > 0).sum())))
        print(f"[scenario] {key:<16} {rows_out[-1]['flood_km2']:8.2f} km2  "
              f"pop {rows_out[-1]['pop']:9.1f}  cells {rows_out[-1]['cells']:4d}")

    pops = np.array([r['pop'] for r in rows_out])
    areas = np.array([r['flood_km2'] for r in rows_out])
    builts = np.array([r['built_m2'] for r in rows_out])

    # ---- robust core: flooded under every scenario ----
    core = np.ones(shape, dtype=bool)
    union = np.zeros(shape, dtype=bool)
    for m in masks.values():
        core &= m
        union |= m
    core_pop = float((pop * core).sum())
    core_built = float((built * core).sum())
    core_km2 = float(core.sum()) * km2

    # per-scenario shortfall against the core (what a core-only dispatch would miss)
    missed = []
    for r in rows_out:
        missed.append(dict(scenario=r['scenario'], pop=r['pop'],
                           missed_pop=round(r['pop'] - core_pop, 1),
                           missed_share=round((r['pop'] - core_pop) / max(r['pop'], 1e-9), 4)))
    miss_vals = np.array([m['missed_pop'] for m in missed])

    # coverage of the union: how much of the worst-case exposed population the core reaches
    union_pop = float((pop * union).sum())

    out = dict(
        design=dict(
            thresholds=THRESHOLDS, baselines=BASELINES,
            baseline_meaning={'pre': 'flood-dated water not present on 2026-07-04',
                              'first': 'flood-dated water not present on 2026-06-27',
                              'union': 'water absent from both earlier scenes (strictest)',
                              'inter': 'water absent from at least one earlier scene (loosest)'},
            n_scenarios=len(rows_out), min_component_px=MIN_PX,
            note=("Every scenario is recomputed from the raw Sentinel-1 VV scenes with the "
                  "same de-speckle, normalisation and small-component filter as the published "
                  "chain, so the scenario grid is exact rather than interpolated from the "
                  "published sensitivity table.")),
        layers=dict(pop_total=round(pop_total, 0), built_total_m2=round(built_total, 0),
                    road_km_total=round(float(road_km_total), 2), scene_km2=round(scene_km2, 2),
                    grid=[nx, ny], cell_km2=1.0),
        radiometry=dict(gains=gains),
        scenarios=rows_out,
        interval=dict(
            pop_min=round(float(pops.min()), 1), pop_max=round(float(pops.max()), 1),
            pop_ratio=round(float(pops.max() / max(pops.min(), 1e-9)), 3),
            area_min=round(float(areas.min()), 3), area_max=round(float(areas.max()), 3),
            area_ratio=round(float(areas.max() / max(areas.min(), 1e-9)), 3),
            built_min_m2=round(float(builts.min()), 0), built_max_m2=round(float(builts.max()), 0),
            built_ratio=round(float(builts.max() / max(builts.min(), 1e-9)), 3)),
        published_point=dict(pop=1906, area_km2=15.64,
                             source='results/p4_exposure.json',
                             note='the paper reports this single value; it is one cell of the grid above'),
        robust_core=dict(
            km2=round(core_km2, 3),
            share_of_union_pct=round(core_km2 / max(float(union.sum()) * km2, 1e-9) * 100, 2),
            share_of_mean_scenario_pct=round(core_km2 / max(float(areas.mean()), 1e-9) * 100, 2),
            pop=round(core_pop, 1), built_m2=round(core_built, 0),
            pop_share_of_union_pct=round(core_pop / max(union_pop, 1e-9) * 100, 2),
            cells=int((agg(core.astype('float32')) > 0).sum())),
        core_only_dispatch=dict(
            union_pop=round(union_pop, 1),
            missed_pop_min=round(float(miss_vals.min()), 1),
            missed_pop_max=round(float(miss_vals.max()), 1),
            missed_pop_median=round(float(np.median(miss_vals)), 1),
            missed_share_max=round(float(max(m['missed_share'] for m in missed)), 4),
            rows=missed),
    )

    # ---- grid-level views: the decision unit is a 1-km cell, not a pixel ----
    cell_area = agg(np.ones(shape, 'float32')) * km2          # km2 of scene inside each cell
    cnt = np.zeros(ncell, dtype='int32')                      # how many scenarios flood the cell
    area_min_cell = np.full(ncell, np.inf)
    area_max_cell = np.zeros(ncell)
    for m in masks.values():
        a_c = agg(m.astype('float32')) * km2
        cnt += (a_c > 0)
        area_min_cell = np.minimum(area_min_cell, a_c)
        area_max_cell = np.maximum(area_max_cell, a_c)
    area_min_cell[~np.isfinite(area_min_cell)] = 0.0
    n_sc = len(masks)
    core_cells = cnt == n_sc
    any_cells = cnt > 0
    # A cell can be "touched by the flood in every scenario" and still be useless as a
    # dispatch target, if each scenario only clips its edge. So the stability requirement
    # is swept: a cell qualifies at level a if at least `a` km2 of it is flooded in EVERY
    # scenario. Reporting the whole sweep avoids picking a threshold by taste.
    stab = []
    for a in (0.0, 0.05, 0.10, 0.20, 0.30, 0.50, 0.75):
        sel = core_cells & (area_min_cell >= a)
        stab.append(dict(min_area_km2=a, cells=int(sel.sum()),
                         share_of_any_pct=round(float(sel.sum())
                                                / max(int(any_cells.sum()), 1) * 100, 2),
                         pop=round(float(pop_cell[sel].sum()), 1),
                         pop_share_of_any_pct=round(float(pop_cell[sel].sum())
                                                    / max(float(pop_cell[any_cells].sum()), 1e-9) * 100, 2),
                         built_m2=round(float(built_cell[sel].sum()), 0)))
    out['grid_core'] = dict(
        n_scenarios=n_sc, cells_core=int(core_cells.sum()), cells_any=int(any_cells.sum()),
        core_share_pct=round(float(core_cells.sum()) / max(int(any_cells.sum()), 1) * 100, 2),
        pop_in_core_cells=round(float(pop_cell[core_cells].sum()), 1),
        pop_in_any_cells=round(float(pop_cell[any_cells].sum()), 1),
        pop_core_share_pct=round(float(pop_cell[core_cells].sum())
                                 / max(float(pop_cell[any_cells].sum()), 1e-9) * 100, 2),
        stability_sweep=stab,
        note=('decision-unit view. cells_core = the 1-km cell is touched by the flood in '
              'every one of the scenarios. stability_sweep then requires at least '
              'min_area_km2 of the cell to be flooded in every scenario, which removes cells '
              'that one scenario merely clips at the edge.'))

    # population inside cells that only ONE scenario floods: the part of the exposure
    # that no amount of averaging can defend
    only_one = cnt == 1
    out['fragile_cells'] = dict(
        cells=int(only_one.sum()),
        pop=round(float(pop_cell[only_one].sum()), 1),
        pop_share_of_any_pct=round(float(pop_cell[only_one].sum())
                                   / max(float(pop_cell[any_cells].sum()), 1e-9) * 100, 2),
        built_m2=round(float(built_cell[only_one].sum()), 0),
        mean_area_min_km2=round(float(area_min_cell[only_one].mean()) if only_one.any() else 0.0, 4),
        note='cells flooded by exactly one of the scenarios; the exposure there is not reproducible')

    # how many scenarios does a cell need before it is worth dispatching to?
    sweep = []
    for k in range(1, n_sc + 1):
        sel = cnt >= k
        if not sel.any():
            continue
        sweep.append(dict(min_scenarios=k, cells=int(sel.sum()),
                          pop=round(float(pop_cell[sel].sum()), 1),
                          pop_share_pct=round(float(pop_cell[sel].sum())
                                              / max(float(pop_cell[any_cells].sum()), 1e-9) * 100, 2),
                          built_m2=round(float(built_cell[sel].sum()), 0),
                          mean_area_min_km2=round(float(area_min_cell[sel].mean()), 3)))
    out['scenario_count_sweep'] = sweep

    # ---- per-cell exposure spread: is the exposure of a cell stable across scenarios? ----
    # The point estimate hides this: a cell can show 40 people in one scenario and 0 in
    # another. This is the number a dispatch planner actually needs, because a cell whose
    # exposure swings is a cell whose priority cannot be ranked.
    Psc = np.vstack(pop_cell_sc)                     # (n_sc, ncell)
    Bsc = np.vstack(built_cell_sc)
    p_min = Psc.min(0); p_max = Psc.max(0); p_med = np.median(Psc, 0)
    ratio = np.where(p_min > 1.0, p_max / np.maximum(p_min, 1e-9), np.inf)
    spread = []
    for lim in (1.05, 1.2, 1.5, 2.0, 3.0, np.inf):
        sel = any_cells & (ratio <= lim)
        spread.append(dict(max_ratio=("inf" if not np.isfinite(lim) else lim),
                           cells=int(sel.sum()),
                           share_of_any_pct=round(float(sel.sum())
                                                  / max(int(any_cells.sum()), 1) * 100, 2),
                           pop_median_sum=round(float(p_med[sel].sum()), 1),
                           pop_max_sum=round(float(p_max[sel].sum()), 1)))
    out['cell_exposure_spread'] = dict(
        rows=spread,
        pop_any_max_sum=round(float(p_max[any_cells].sum()), 1),
        pop_any_median_sum=round(float(p_med[any_cells].sum()), 1),
        median_ratio_where_any=round(float(np.median(ratio[any_cells & np.isfinite(ratio)])), 3)
        if (any_cells & np.isfinite(ratio)).any() else None,
        note=('per-cell exposure across the 20 scenarios. max_ratio = max/min of the exposed '
              'population of a cell; cells whose min is below 1 person are counted as inf.'))

    with open(os.path.join(C.RES, 'p4_scenario.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print("\n=== interval ===")
    print(json.dumps(out['interval'], indent=1))
    print("\n=== robust core ===")
    print(json.dumps(out['robust_core'], indent=1))
    print("\n=== core-only dispatch ===")
    print(json.dumps({k: v for k, v in out['core_only_dispatch'].items() if k != 'rows'}, indent=1))
    print("\n=== grid core ===")
    print(json.dumps(out['grid_core'], indent=1))


if __name__ == '__main__':
    main()
