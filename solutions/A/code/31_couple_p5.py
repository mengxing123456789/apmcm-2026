# -*- coding: utf-8 -*-
"""P5 grade coupling: does passing P2's four-level grade into the demand model
change where the ten rescue stations go?

Question this script answers
----------------------------
Review comment F6 says P2's grade enters no line of P5 code: demand is
`w = pop * (1 + 2 * flood_binary)`, so a cell that is barely wet and a cell
that is under two metres of water carry the same weight.  This script replaces
the binary with the graded severity and asks whether siting changes at all.

Design
------
Three demand systems share one geometry (same 300 demand points, same 180
candidates, same circuity-1.3 distance matrix, same four zones), so the only
thing that moves is the weight vector:

    W0  w = pop                          (no flood information at all)
    W1  w = pop * (1 + 2 * flood_binary) (status quo, P5 as published)
    W2  w = pop * (1 + 2 * grade/4)      (P2 grade, area-mean per 1-km cell)

`grade/4` maps the four levels onto (0.25, 0.5, 0.75, 1.0).  Because grade is
defined only on the P3 flood mask, a cell with no flooded pixel has grade 0 and
therefore receives weight `pop`, exactly as the binary version does; the two
systems differ only in how much extra weight the flooded cells get.

Two confounds are separated on purpose:

  (i)  fixed geometry -- demand points, candidates and the distance matrix are
       built once from W1 and reused, so a difference in the optimum is caused
       by the weights alone.  This is the primary comparison.
  (ii) full rebuild -- the whole pipeline including the KMeans demand
       aggregation is re-run under W2, so the demand points themselves move.
       Reported as a robustness row.

A third control answers the question a reviewer will actually ask: every one of
the three optimal site sets is evaluated under all three weight systems.  If a
set that is optimal for W2 is also near-optimal for W1, the coupling did not
matter; if the cross-evaluation gap is large, it did.

Siting difference is measured by coordinate matching with a 0.02 degree
tolerance (max of |dlon|, |dlat|), never by cell index.

Everything numeric is written to results/p5_grade.json.
"""
import os
import sys
import json
import math
import glob
from importlib import import_module

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling, transform as wtransform
from sklearn.cluster import KMeans
import pulp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
C = import_module('00_common')

DEM = os.path.join(C.WORK, 'dem_hengzhou_3as.tif')
FIELDS = os.path.join(C.WORK, 'couple_hz_fields.npz')
OUT = os.path.join(C.RES, 'p5_grade.json')
SCENE_DIR = os.path.join(C.PUBLIC, "Browser_images (1)")


def hav(lon1, lat1, lon2, lat2):
    R = 6371.0
    p1, p2 = np.radians(lat1)[:, None], np.radians(lat2)[None, :]
    dp = p2 - p1
    dl = np.radians(lon2)[None, :] - np.radians(lon1)[:, None]
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def grade_of(S, thr):
    g = np.zeros_like(S, np.int8)
    g[S >= thr[0]] = 1
    g[S >= thr[1]] = 2
    g[S >= thr[2]] = 3
    g[S >= thr[3]] = 4
    return g


def cell_grade(nx, ny, thr, shape, cell):
    """Area-mean and majority grade per 1-km cell, harmonised transfer."""
    z = np.load(FIELDS)
    S, flood = z['S'].astype('float32'), z['flood'].astype(bool)

    z2 = np.load(os.path.join(C.WORK, 'p2_fields.npz'))
    S2 = z2['S'].astype('float32')
    fl2 = z2['grade'] > 0
    qs = np.linspace(0, 100, 201)
    q_hz = np.maximum.accumulate(np.percentile(S[flood], qs) + np.arange(201) * 1e-7)
    q_p1 = np.maximum.accumulate(np.percentile(S2[fl2], qs) + np.arange(201) * 1e-7)
    g = grade_of(np.interp(S, q_hz, q_p1).astype('float32'), thr)

    n = nx * ny
    cnt = np.bincount(cell[flood].ravel(), minlength=n).astype('float64')
    gsum = np.bincount(cell[flood].ravel(), weights=g[flood].astype('float64'), minlength=n)
    gmean = gsum / np.maximum(cnt, 1)
    # dominant (plurality) grade per cell -- argmax of the five level counts.
    # A "levels with >50% of pixels" test would return 0 for every split cell,
    # which is wrong here because the harmonised field contains no grade-0 pixel.
    flat = cell[flood].ravel(); gv = g[flood].ravel()
    counts = np.zeros((5, n), dtype='float64')
    for k in range(5):
        counts[k] = np.bincount(flat[gv == k], minlength=n)
    maj = np.argmax(counts, axis=0).astype(np.int8)
    return gmean, maj, g, flood


def build_geometry(nx, ny):
    """Demand points, candidates, distance matrix -- verbatim from 06_p5_opt.py."""
    f = [x for x in glob.glob(os.path.join(SCENE_DIR, '*.tif*'))
         if os.path.basename(x).split('_')[-4] == 'VV'][0]
    with rasterio.open(f) as s:
        left, bottom, right, top = s.bounds
        resx, resy = s.transform.a, -s.transform.e
        crs = s.crs
    xs = left + (np.arange(nx) + 0.5) * 1000
    ys = bottom + (np.arange(ny) + 0.5) * 1000
    gx, gy = np.meshgrid(xs, ys)
    lon, lat = wtransform(crs, 'EPSG:4326', gx.ravel().tolist(), gy.ravel().tolist())
    lon = np.asarray(lon); lat = np.asarray(lat)

    z = np.load(os.path.join(C.WORK, 'pop_window.npz'))
    pop_src = z['pop'].astype('float32')
    a, b, c, dd, e, ff = [float(v) for v in z['wtr']]
    shape = (int(round((top - bottom) / resy)), int(round((right - left) / resx)))
    pop = np.zeros(shape, dtype='float32')
    reproject(source=pop_src, destination=pop,
              src_transform=rasterio.transform.Affine(a, b, c, dd, e, ff), src_crs='EPSG:4326',
              dst_transform=rasterio.transform.from_origin(left, top, resx, resy), dst_crs=crs,
              resampling=Resampling.average)
    src_area = abs(a * e) * 111320.0 * 111320.0 * math.cos(math.radians(22.7))
    px = resx * resy
    pop *= (px / src_area) * (1.003 ** 6)

    cols = np.arange(shape[1]); rows = np.arange(shape[0])
    pxs = left + (cols + 0.5) * resx; pys = top - (rows + 0.5) * resy
    ci = np.clip(((pxs - left) // 1000).astype(int), 0, nx - 1)
    cj = np.clip(((pys - bottom) // 1000).astype(int), 0, ny - 1)
    cell = np.zeros(shape, dtype='int64'); cell[:, :] = cj[:, None] * nx + ci[None, :]
    pop_cell = np.bincount(cell.ravel(), weights=pop.ravel(), minlength=nx * ny)

    with rasterio.open(DEM) as s:
        dem = s.read(1).astype('float32'); dem[dem == s.nodata] = np.nan
        dy = abs(s.transform.e) * 111320.0
        dxv = abs(s.transform.a) * 111320.0 * math.cos(math.radians(23))
        gyv, gxv = np.gradient(dem)
        slope = np.degrees(np.arctan(np.sqrt((gxv / dxv) ** 2 + (gyv / dy) ** 2)))
        rr = np.clip(((s.bounds.top - gy.ravel()) / abs(s.transform.e)).astype(int), 0, s.height - 1)
        cc = np.clip(((gx.ravel() - s.bounds.left) / s.transform.a).astype(int), 0, s.width - 1)
        slope_cell = slope[rr, cc]
    slope_cell = np.nan_to_num(slope_cell, nan=90)
    return dict(lon=lon, lat=lat, pop_cell=pop_cell, slope_cell=slope_cell,
                cell=cell, shape=shape, bounds=(left, bottom, right, top))


def make_centres(lon, lat, w, nx, ny, seed=2026, kd=None):
    mask = w > 0
    idx = np.where(mask)[0]
    k = min(300, len(idx)) if kd is None else kd
    km = KMeans(n_clusters=k, random_state=seed, n_init=4).fit(np.c_[lon[idx], lat[idx]], sample_weight=w[idx])
    dlon = np.array([np.average(lon[idx][km.labels_ == q], weights=w[idx][km.labels_ == q]) for q in range(k)])
    dlat = np.array([np.average(lat[idx][km.labels_ == q], weights=w[idx][km.labels_ == q]) for q in range(k)])
    return dlon, dlat, km.labels_, idx


def assign_dw(labels, idx, w, k):
    return np.array([w[idx][labels == q].sum() for q in range(k)])


def candidates(lon, lat, flood_cell, slope_cell, pop_cell):
    cand = np.where((flood_cell < 0.05) & (slope_cell < 15) & (pop_cell < 8000))[0]
    fl = np.where(flood_cell > 0)[0]
    clon = np.average(lon[fl], weights=flood_cell[fl])
    clat = np.average(lat[fl], weights=flood_cell[fl])
    dcf = hav(lon[cand], lat[cand], np.array([clon]), np.array([clat])).ravel()
    cand = cand[(dcf > 1.0) & (dcf < 30.0)]
    kc = min(180, len(cand))
    kmc = KMeans(n_clusters=kc, random_state=2027, n_init=4).fit(np.c_[lon[cand], lat[cand]])
    csel = []
    for q in range(kc):
        members = cand[kmc.labels_ == q]
        if len(members) == 0:
            continue
        ctr = kmc.cluster_centers_[q]
        j = members[np.argmin((lon[members] - ctr[0]) ** 2 + (lat[members] - ctr[1]) ** 2)]
        csel.append(j)
    csel = np.array(sorted(set(csel)))
    return csel, clon, clat, lon[csel], lat[csel]


def solve_pmedian(D, dw, p=10, time_limit=150):
    nD, nC = D.shape
    prob = pulp.LpProblem('pmed_couple', pulp.LpMinimize)
    y = [pulp.LpVariable(f'y{j}', cat='Binary') for j in range(nC)]
    x = [[pulp.LpVariable(f'x{i}_{j}', cat='Binary') for j in range(nC)] for i in range(nD)]
    prob += pulp.lpSum(D[i, j] * dw[i] * x[i][j] for i in range(nD) for j in range(nC))
    for i in range(nD):
        prob += pulp.lpSum(x[i][j] for j in range(nC)) == 1
    for i in range(nD):
        for j in range(nC):
            prob += x[i][j] <= y[j]
    prob += pulp.lpSum(y) == p
    prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=time_limit))
    st = pulp.LpStatus[prob.status]
    if st == 'Optimal':
        sel = [j for j in range(nC) if y[j].value() > 0.5]
        return st, sel
    return st, None


def evaluate(D, dw, zone, zones, sel):
    dmin = D[:, sel].min(axis=1)
    f1 = float((dw * dmin).sum())
    cov = {int(z): float(dw[(zone == z) & (dmin <= 10)].sum() / max(dw[zone == z].sum(), 1e-9)) for z in zones}
    zmean = {int(z): float((dw[zone == z] * dmin[zone == z]).sum() / max(dw[zone == z].sum(), 1e-9)) for z in zones}
    return dict(total_dist=round(f1, 3),
                mean_dist_km=round(f1 / float(dw.sum()), 6),
                coverage=round(float((dw * (dmin <= 10)).sum() / dw.sum()), 4),
                min_zone_cov=round(min(cov.values()), 4),
                max_zone_dist=round(max(zmean.values()), 4),
                zone_cov={str(k): round(v, 4) for k, v in cov.items()},
                zone_mean_dist={str(k): round(v, 4) for k, v in zmean.items()},
                demand_total=round(float(dw.sum()), 1))


def match_sites(A, B, tol=0.02):
    """Greedy nearest-coordinate matching, tolerance in degrees."""
    A = np.asarray(A); B = np.asarray(B)
    used = set(); pairs = []
    for i in range(len(A)):
        best, bj = 1e9, None
        for j in range(len(B)):
            if j in used:
                continue
            d = max(abs(A[i][0] - B[j][0]), abs(A[i][1] - B[j][1]))
            if d < best:
                best, bj = d, j
        if bj is not None:
            used.add(bj)
            pairs.append((i, bj, float(best)))
    same = sum(1 for _, _, d in pairs if d <= tol)
    return dict(matched_same=same, moved=len(A) - same,
                pairs=[dict(a=int(i), b=int(j), d_deg=round(d, 5), same=bool(d <= tol)) for i, j, d in pairs],
                max_shift_deg=round(max(d for _, _, d in pairs), 5),
                mean_shift_deg=round(float(np.mean([d for _, _, d in pairs])), 5))


def main():
    p4 = json.load(open(os.path.join(C.RES, 'p4_exposure.json'), encoding='utf-8'))
    p2 = json.load(open(os.path.join(C.RES, 'p2_grading.json'), encoding='utf-8'))
    p5 = json.load(open(os.path.join(C.RES, 'p5_opt.json'), encoding='utf-8'))
    thr = [float(v) for v in p2['thresholds']]
    nx, ny = p4['scene']['grid']

    G = build_geometry(nx, ny)
    lon, lat, pop_cell, slope_cell = G['lon'], G['lat'], G['pop_cell'], G['slope_cell']
    n = nx * ny

    grid = pd.read_csv(os.path.join(C.WORK, 'p4_grid.csv'))
    gc = grid.cell.values.astype(int)
    flood_cell = np.zeros(n); inten_cell = np.zeros(n)
    flood_cell[gc] = grid.flood_km2.values
    inten_cell[gc] = grid.intensity.values

    gmean, gmaj, g_field, flood_mask = cell_grade(nx, ny, thr, G['shape'], G['cell'])
    # Comparable normalisation.  The published binary weight is
    #     w = pop * (1 + 2 * flood_km2)
    # and flood_km2 is the *flooded area fraction* of the 1-km cell (0..1), not a
    # 0/1 indicator.  A grade-based weight is only comparable if it carries the
    # same area support, so the grade of a cell is the area-weighted mean grade
    # over the whole cell: mean-over-flooded-pixels x flooded fraction.  Written
    # as grade/4 it lands in [0,1] and is bounded above by flood_km2, exactly as
    # the binary term is.  Using the unweighted mean grade would hand a cell that
    # is 2% flooded but grade 3 a weight of 2.5 against the binary version's 1.04,
    # i.e. it would confound severity with extent and inflate total demand.
    gnorm = gmean * np.clip(flood_cell, 0, 1) / 4.0
    gnorm_raw = gmean / 4.0  # literal "grade/4", kept as a documented variant

    # ---- the demand systems ----
    w0 = pop_cell.copy()
    w1 = pop_cell * (1.0 + 2.0 * np.clip(flood_cell, 0, 1))
    w2 = pop_cell * (1.0 + 2.0 * gnorm)
    w3 = pop_cell * (1.0 + 2.0 * gnorm_raw)  # literal grade/4, area-blind
    for wv in (w0, w1, w2, w3):
        wv[pop_cell <= 20] = 0.0

    # fidelity: reproduce P5's own demand total from w1
    kd = 300
    dlon, dlat, labels, didx = make_centres(lon, lat, w1, nx, ny)
    dw1 = assign_dw(labels, didx, w1, len(dlon))
    assert abs(dw1.sum() - p5['settings']['demand_total']) <= 5, (dw1.sum(), p5['settings']['demand_total'])
    dw0 = assign_dw(labels, didx, w0, len(dlon))
    dw2 = assign_dw(labels, didx, w2, len(dlon))
    dw3 = assign_dw(labels, didx, w3, len(dlon))

    fl = np.where(flood_cell > 0)[0]
    clon = np.average(lon[fl], weights=flood_cell[fl]); clat = np.average(lat[fl], weights=flood_cell[fl])
    zone = (dlon >= clon).astype(int) * 2 + (dlat >= clat).astype(int)
    zones = np.unique(zone)

    csel, clon, clat, clon2, clat2 = candidates(lon, lat, flood_cell, slope_cell, pop_cell)
    D = np.maximum(hav(np.array(dlon), np.array(dlat), clon2, clat2) * 1.3, 0.05)

    W = {'W0_none': dw0, 'W1_binary': dw1, 'W2_grade': dw2, 'W3_grade_area_blind': dw3}
    sol = {}
    for tag, dw in W.items():
        st, sel = solve_pmedian(D, dw, 10)
        sol[tag] = dict(status=st, sidx=sel)
        print(tag, st, 'sel' if sel else None)

    # ---- full rebuild under W2 (demand points themselves move) ----
    # NB: the rebuilt demand vector is named dw_rebuild, not dw3 -- dw3 is the
    # fixed-geometry W3 (area-blind grade) vector and must stay intact.
    dlon3, dlat3, labels3, didx3 = make_centres(lon, lat, w2, nx, ny)
    dw_rebuild = assign_dw(labels3, didx3, w2, len(dlon3))
    zone3 = (dlon3 >= clon).astype(int) * 2 + (dlat3 >= clat).astype(int)
    zones3 = np.unique(zone3)
    D3 = np.maximum(hav(np.array(dlon3), np.array(dlat3), clon2, clat2) * 1.3, 0.05)
    st3, sel3 = solve_pmedian(D3, dw_rebuild, 10)

    # ---- how much severity weighting would it take to move a site? ----
    # A negative result is only informative if we can say where the boundary is.
    # Sweep the strength of the flood bonus with the functional form fixed,
    #     w = pop * (1 + lambda * term),  term in {flood_km2, grade_area_norm}
    # and record when the optimal site set first changes.  lambda=2 recovers the
    # published weight (W1) and the grade weight (W2).
    lam_sweep = {}
    for term_name, term in (('binary_extent', np.clip(flood_cell, 0, 1)), ('grade_norm', gnorm)):
        rows = []
        base = None
        for lam in (0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0):
            wv = pop_cell * (1.0 + lam * term)
            wv[pop_cell <= 20] = 0.0
            dwv = assign_dw(labels, didx, wv, len(dlon))
            st, sel = solve_pmedian(D, dwv, 10)
            if sel is None:
                rows.append(dict(lam=lam, status=st))
                continue
            if base is None:
                base = sorted(sel)
            ev = evaluate(D, dwv, zone, zones, sel)
            rows.append(dict(lam=lam, status=st, sites=sorted(int(csel[j]) for j in sel),
                             same_as_lam0=(sorted(sel) == base),
                             total_dist=ev['total_dist'], mean_dist_km=ev['mean_dist_km'],
                             coverage=ev['coverage'], min_zone_cov=ev['min_zone_cov'],
                             demand_total=ev['demand_total']))
        first = next((r['lam'] for r in rows if r.get('same_as_lam0') is False), None)
        lam_sweep[term_name] = dict(rows=rows, first_change_lam=first,
                                    note='lambda=2 is the published weight strength; '
                                         'first_change_lam=None means the site set never changed over the swept range')

    # a different functional form: only the top two grades get the bonus
    w_top = pop_cell * (1.0 + 2.0 * (gmaj >= 3))
    w_top[pop_cell <= 20] = 0.0
    dw_top = assign_dw(labels, didx, w_top, len(dlon))
    st_top, sel_top = solve_pmedian(D, dw_top, 10)
    top_only = dict(status=st_top,
                    sites=sorted(int(csel[j]) for j in sel_top) if sel_top else None,
                    same_as_W1=(sorted(sel_top) == sorted(sol['W1_binary']['sidx'])
                                if (sel_top and sol['W1_binary']['sidx']) else None),
                    objective=evaluate(D, dw_top, zone, zones, sel_top) if sel_top else None,
                    demand_total=round(float(dw_top.sum()), 1),
                    n_cells_affected=int(((gmaj >= 3) & (pop_cell > 20)).sum()))

    # ---- cross-evaluation: each optimal set scored under every weight system ----
    cross = {}
    for sol_tag, s in sol.items():
        if s['sidx'] is None:
            continue
        cross[sol_tag] = {}
        for w_tag, dw in W.items():
            cross[sol_tag][w_tag] = evaluate(D, dw, zone, zones, s['sidx'])

    # ---- site coordinates and movement ----
    sites = {}
    for tag, s in sol.items():
        if s['sidx'] is None:
            sites[tag] = None
            continue
        sites[tag] = [dict(lon=round(float(clon2[j]), 5), lat=round(float(clat2[j]), 5),
                           cand_index=int(csel[j])) for j in s['sidx']]

    move = {}
    for a, b, name in (('W1_binary', 'W2_grade', 'W1_vs_W2'),
                       ('W1_binary', 'W0_none', 'W1_vs_W0'),
                       ('W0_none', 'W2_grade', 'W0_vs_W2'),
                       ('W1_binary', 'W3_grade_area_blind', 'W1_vs_W3'),
                       ('W2_grade', 'W3_grade_area_blind', 'W2_vs_W3')):
        if sites.get(a) and sites.get(b):
            move[name] = match_sites([(d['lon'], d['lat']) for d in sites[a]],
                                     [(d['lon'], d['lat']) for d in sites[b]], 0.02)
    # overlap of the site index sets (an index-based view, for transparency)
    ov = {}
    tags = [t for t in sol if sol[t]['sidx'] is not None]
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            a, b = set(sol[tags[i]]['sidx']), set(sol[tags[j]]['sidx'])
            ov[f'{tags[i]}_vs_{tags[j]}'] = dict(same_index=len(a & b), of=len(a))

    # ---- effect sizes ----
    def delta(t1, t2, key):
        a = cross[t1][t1][key]; b = cross[t2][t2][key]
        return round(b - a, 6), round((b - a) / max(abs(a), 1e-9) * 100, 3)

    eff = {}
    for pair in (('W1_binary', 'W2_grade'), ('W0_none', 'W1_binary'), ('W0_none', 'W2_grade'),
                 ('W1_binary', 'W3_grade_area_blind')):
        if pair[0] in cross and pair[1] in cross:
            eff[f'{pair[0]}->{pair[1]}'] = {
                k: dict(abs=delta(pair[0], pair[1], k)[0], pct=delta(pair[0], pair[1], k)[1])
                for k in ('total_dist', 'mean_dist_km', 'coverage', 'min_zone_cov', 'max_zone_dist')}

    # a per-site view: which of the ten sites carry how much demand under each system
    site_demand = {}
    if sites.get('W1_binary'):
        for tag, dw in W.items():
            if sol[tag]['sidx'] is None:
                continue
            dmin = D[:, sol[tag]['sidx']].min(axis=1)
            assign = np.argmin(D[:, sol[tag]['sidx']], axis=1)
            per = [round(float(dw[assign == q].sum()), 1) for q in range(len(sol[tag]['sidx']))]
            site_demand[tag] = dict(demand_per_site=per,
                                    share=[round(v / max(sum(per), 1e-9), 4) for v in per])

    out = dict(
        question='does passing P2 grade into P5 change where the ten stations go?',
        design=dict(primary='fixed geometry (same 300 demand points, 180 candidates, distance matrix)',
                    secondary='full rebuild under W2, demand points re-clustered',
                    weights=dict(W0_none='pop',
                                 W1_binary='pop*(1+2*flood_km2), flood_km2 = flooded area fraction of the 1-km cell (the published weight)',
                                 W2_grade='pop*(1+2*(grade_area_mean/4)*flood_km2), grade on the P2 four-level scale -- area-weighted so its support matches W1',
                                 W3_grade_area_blind='pop*(1+2*(grade_area_mean/4)) -- literal "grade/4" without the extent factor, documented variant that confounds severity with extent'),
                    tolerance_deg=0.02),
        settings=dict(P=10, demand_points=int(len(dlon)), candidates=int(len(csel)), zones=int(len(zones)),
                      circuity=1.3, coverage_radius_km=10, grade_levels=4),
        demand=dict(
            W0_total=round(float(dw0.sum()), 1), W1_total=round(float(dw1.sum()), 1),
            W2_total=round(float(dw2.sum()), 1), W3_total=round(float(dw3.sum()), 1),
            w1_over_w0=round(float(dw1.sum() / dw0.sum()), 4),
            w2_over_w0=round(float(dw2.sum() / dw0.sum()), 4),
            w3_over_w0=round(float(dw3.sum() / dw0.sum()), 4),
            flooded_cells=dict(
                none=int(((flood_cell > 0) & (gmaj == 0)).sum()),
                general=int(((flood_cell > 0) & (gmaj == 1)).sum()),
                relatively_strong=int(((flood_cell > 0) & (gmaj == 2)).sum()),
                strong=int(((flood_cell > 0) & (gmaj == 3)).sum()),
                extremely_strong=int(((flood_cell > 0) & (gmaj == 4)).sum())),
            grade_norm_mean_on_flooded=round(float(gnorm[flood_cell > 0].mean()), 4),
            grade_norm_max=round(float(gnorm.max()), 4),
            grade_norm_raw_max=round(float(gnorm_raw.max()), 4),
            pop_on_flooded_cells=round(float(pop_cell[flood_cell > 0].sum()), 1),
            pop_total=round(float(pop_cell.sum()), 1)),
        solutions={t: dict(status=sol[t]['status'], sites=sites[t],
                           objective=cross.get(t, {}).get(t, {})) for t in sol},
        cross_evaluation=cross,
        effect_sizes=eff,
        site_movement=move,
        site_index_overlap=ov,
        site_demand=site_demand,
        lambda_sweep=lam_sweep,
        top_two_grades_only=top_only,
        full_rebuild=dict(status=st3, demand_total=round(float(dw_rebuild.sum()), 1),
                          sites=[dict(lon=round(float(clon2[j]), 5), lat=round(float(clat2[j]), 5)) for j in (sel3 or [])],
                          objective=(evaluate(D3, dw_rebuild, zone3, zones3, sel3) if sel3 else None),
                          movement_vs_W1=(match_sites(
                              [(d['lon'], d['lat']) for d in sites['W1_binary']],
                              [(round(float(clon2[j]), 5), round(float(clat2[j]), 5)) for j in sel3], 0.02)
                              if (sel3 and sites.get('W1_binary')) else None)),
    )
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(json.dumps(dict(demand=out['demand'], effect_sizes=eff,
                          site_movement={k: {kk: vv for kk, vv in v.items() if kk != 'pairs'}
                                         for k, v in move.items()},
                          index_overlap=ov), indent=2, ensure_ascii=False))
    for t in sol:
        if cross.get(t):
            print(t, cross[t][t])


if __name__ == '__main__':
    main()
