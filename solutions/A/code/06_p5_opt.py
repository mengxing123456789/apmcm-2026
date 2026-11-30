# -*- coding: utf-8 -*-
"""P5: robust bi-objective p-median for emergency rescue station siting.

Objectives: (1) minimise total population-weighted travel distance (efficiency);
(2) minimise the worst zone's population-weighted mean distance (equity).
The two objectives are genuinely conflicting: the distance-optimal solution
clusters stations in the dense river valley, leaving the worst quadrant far away.
Robustness: 30 demand scenarios (lognormal sigma=0.15, clipped to [0.7,1.4]).
"""
import os, sys, json, math, argparse
import numpy as np, pandas as pd, rasterio
from sklearn.cluster import KMeans
from importlib import import_module
sys.path.insert(0, os.path.dirname(__file__))
C = import_module('00_common')
import pulp

DEM = os.environ.get('APMCM_DEM_FILE', os.path.join(C.WORK, 'dem_hengzhou_3as.tif'))
P4 = os.path.join(C.RES, 'p4_exposure.json')
OUT = os.environ.get('APMCM_P5_OUT')
if not OUT:
    OUT = os.path.join(C.RES, 'p5_opt_exposure.json' if '--weighting' in sys.argv and 'exposure' in sys.argv else 'p5_opt.json')
RNG = np.random.default_rng(20261126)


def hav(lon1, lat1, lon2, lat2):
    R = 6371.0
    p1, p2 = np.radians(lat1)[:, None], np.radians(lat2)[None, :]
    dp = p2 - p1
    dl = np.radians(lon2)[None, :] - np.radians(lon1)[:, None]
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weighting', choices=['population', 'exposure'], default='population')
    args = ap.parse_args()
    p4 = json.load(open(P4, encoding='utf-8'))
    nx, ny = p4['scene']['grid']
    import glob
    d = os.path.join(C.PUBLIC, "Browser_images (1)")
    f = [x for x in glob.glob(os.path.join(d, '*.tif*')) if os.path.basename(x).split('_')[-4] == 'VV'][0]
    with rasterio.open(f) as s:
        left, bottom, right, top = s.bounds
        resx, resy = s.transform.a, -s.transform.e
        crs = s.crs
    xs = left + (np.arange(nx) + 0.5) * 1000
    ys = bottom + (np.arange(ny) + 0.5) * 1000
    gx, gy = np.meshgrid(xs, ys)
    from rasterio.warp import transform as wtransform
    lon, lat = wtransform(crs, 'EPSG:4326', gx.ravel().tolist(), gy.ravel().tolist())
    lon = np.asarray(lon); lat = np.asarray(lat)

    # population per cell from pop_window (same as P4)
    z = np.load(os.path.join(C.WORK, 'pop_window.npz'))
    pop_src = z['pop'].astype('float32'); a, b, c, dd, e, ff = [float(v) for v in z['wtr']]
    from rasterio.warp import reproject, Resampling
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

    grid = pd.read_csv(os.path.join(C.WORK, 'p4_grid.csv'))
    flood_cell = np.zeros(nx * ny)
    flood_cell[grid.cell.values.astype(int)] = grid.flood_km2.values
    inten_cell = np.zeros(nx * ny)
    inten_cell[grid.cell.values.astype(int)] = grid.intensity.values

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

    dem_mask = pop_cell > 20
    if args.weighting == 'exposure':
        ec_cell = np.zeros(nx * ny)
        ec_cell[grid.cell.values.astype(int)] = grid.score.values
        ec_max = float(np.nanmax(ec_cell)) if np.nanmax(ec_cell) > 0 else 1.0
        w = pop_cell * (0.2 + 0.8 * np.clip(ec_cell / ec_max, 0, 1))
    else:
        w = pop_cell * (1.0 + 2.0 * np.clip(flood_cell, 0, 1))
    w[~dem_mask] = 0
    idx = np.where(w > 0)[0]
    pts = np.c_[lon[idx], lat[idx]]
    kd = min(300, len(idx))
    km = KMeans(n_clusters=kd, random_state=2026, n_init=4).fit(pts, sample_weight=w[idx])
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
        if len(members) == 0: continue
        ctr = kmc.cluster_centers_[k]
        j = members[np.argmin((lon[members] - ctr[0]) ** 2 + (lat[members] - ctr[1]) ** 2)]
        csel.append(j)
    csel = np.array(sorted(set(csel)))
    clon2, clat2 = lon[csel], lat[csel]

    D = hav(np.array(dlon), np.array(dlat), clon2, clat2) * 1.3
    D = np.maximum(D, 0.05)
    zones = np.unique(zone)

    def evaluate(sel):
        dmin = D[:, sel].min(axis=1)
        f1 = float((dw * dmin).sum())
        cov = {int(z): float(dw[(zone == z) & (dmin <= 10)].sum() / dw[zone == z].sum()) for z in zones}
        zone_mean = {int(z): float((dw[zone == z] * dmin[zone == z]).sum() / dw[zone == z].sum()) for z in zones}
        return f1, min(cov.values()), float((dw * (dmin <= 10)).sum() / dw.sum()), cov, max(zone_mean.values()), zone_mean

    def greedy(alpha, p=10, f1ref=1.0, mzdref=1.0):
        dmin = np.full(len(dw), 1e6); sel = []
        for _ in range(p):
            best, bj = 1e18, None
            for j in range(len(csel)):
                if j in sel: continue
                nd = np.minimum(dmin, D[:, j])
                f1 = (dw * nd).sum()
                mzd = max((dw[zone == z] * nd[zone == z]).sum() / dw[zone == z].sum() for z in zones)
                sc = (1 - alpha) * f1 / f1ref + alpha * mzd / mzdref
                if sc < best: best, bj = sc, j
            sel.append(bj); dmin = np.minimum(dmin, D[:, bj])
        return sel

    # reference: pure-distance greedy (alpha=0)
    sel0 = greedy(0.0)
    f1ref, _, _, _, mzdref, _ = evaluate(sel0)
    f1ref = max(f1ref, 1.0); mzdref = max(mzdref, 1e-6)

    # full alpha sweep: 11 solutions, dominated ones kept for the figure
    sweep = []
    seen = set()
    for alpha in np.linspace(0, 1, 11):
        sel = tuple(sorted(greedy(float(alpha), f1ref=f1ref, mzdref=mzdref)))
        f1, mincov, cov, zc, mzd, zm = evaluate(list(sel))
        sweep.append(dict(alpha=round(float(alpha), 2), sites=[int(csel[j]) for j in sel],
                          sidx=[int(j) for j in sel], total_dist=f1, max_zone_dist=mzd,
                          mean_dist_km=f1 / float(dw.sum()), min_zone_cov=mincov, coverage=cov,
                          zone_cov={str(k): round(v, 4) for k, v in zc.items()},
                          zone_mean_dist={str(k): round(v, 4) for k, v in zm.items()},
                          lon=[round(float(clon2[j]), 5) for j in sel],
                          lat=[round(float(clat2[j]), 5) for j in sel],
                          duplicate=sel in seen))
        seen.add(sel)
    # Pareto filter in (total_dist, max_zone_dist): both minimised
    nd = []
    for i, a in enumerate(sweep):
        dom = any((b['total_dist'] <= a['total_dist'] and b['max_zone_dist'] <= a['max_zone_dist'] and
                   (b['total_dist'] < a['total_dist'] or b['max_zone_dist'] < a['max_zone_dist']))
                  for j, b in enumerate(sweep) if j != i)
        if not dom: nd.append(a)
    pareto = sorted(nd, key=lambda x: x['total_dist'])
    pkeys = {tuple(sorted(a['sites'])) for a in pareto}
    for a in sweep:
        a['nondominated'] = tuple(sorted(a['sites'])) in pkeys

    # robustness: 30 demand scenarios
    scen = np.exp(RNG.normal(0, 0.15, size=(30, len(dw))))
    scen = np.clip(scen, 0.7, 1.4)
    best_per_scen = []
    for s in range(30):
        wS = dw * scen[s]
        vals = [float((wS * D[:, a['sidx']].min(axis=1)).sum()) for a in pareto]
        best_per_scen.append(min(vals))
    for a in pareto:
        vals, covs = [], []
        for s in range(30):
            wS = dw * scen[s]
            dmin = D[:, a['sidx']].min(axis=1)
            vals.append(float((wS * dmin).sum()))
            covs.append(min(wS[(zone == z) & (dmin <= 10)].sum() / wS[zone == z].sum() for z in zones))
        vals = np.array(vals); covs = np.array(covs)
        a['robust'] = dict(cvar90=float(np.mean(np.sort(vals)[-3:])), p05=float(np.percentile(vals, 5)),
                           p95=float(np.percentile(vals, 95)), worst_min_cov=float(covs.min()),
                           mean_min_cov=float(covs.mean()),
                           max_regret=float(np.max(vals / np.array(best_per_scen) - 1)))

    # efficiency curve P=5..20 (pure distance greedy)
    curve = []
    for P in (5, 8, 10, 12, 15, 20):
        dmin = np.full(len(dw), 1e6); sel = []
        for _ in range(P):
            gains = [(dw * np.maximum(0, dmin - D[:, j])).sum() for j in range(len(csel))]
            j = int(np.argmax(gains)); sel.append(j); dmin = np.minimum(dmin, D[:, j])
        f1, mc, cv, _, mzd, _ = evaluate(sel)
        curve.append(dict(P=P, total_dist=f1, mean_dist_km=float(f1 / dw.sum()), coverage=cv,
                          min_zone_cov=mc, max_zone_dist=mzd))

    # exact MILP check at P=10 (CBC, 120 s)
    exact = None
    try:
        nD, nC = D.shape
        prob = pulp.LpProblem('pmed', pulp.LpMinimize)
        y = [pulp.LpVariable(f'y{j}', cat='Binary') for j in range(nC)]
        x = [[pulp.LpVariable(f'x{i}_{j}', cat='Binary') for j in range(nC)] for i in range(nD)]
        prob += pulp.lpSum(D[i, j] * dw[i] * x[i][j] for i in range(nD) for j in range(nC))
        for i in range(nD): prob += pulp.lpSum(x[i][j] for j in range(nC)) == 1
        for i in range(nD):
            for j in range(nC): prob += x[i][j] <= y[j]
        prob += pulp.lpSum(y) == 10
        prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=120))
        if pulp.LpStatus[prob.status] == 'Optimal':
            sel = [j for j in range(nC) if y[j].value() > 0.5]
            f1, mc, cv, _, mzd, _ = evaluate(sel)
            exact = dict(status=pulp.LpStatus[prob.status], total_dist=f1, max_zone_dist=mzd,
                         min_zone_cov=mc, coverage=cv,
                         sites=[int(csel[j]) for j in sel], sidx=[int(j) for j in sel],
                         lon=[round(float(clon2[j]), 5) for j in sel],
                         lat=[round(float(clat2[j]), 5) for j in sel])
        else:
            exact = dict(status=pulp.LpStatus[prob.status])
    except Exception as ex:
        exact = dict(status='error', message=str(ex))

    # ---- fairness path: start from the exact distance-optimal solution and
    # repeatedly exchange one open/closed site for the largest reduction in the
    # worst-zone mean distance per unit of total-distance increase.  This traces
    # the efficiency-equity trade-off beyond the coarse alpha grid.
    pool = list(sweep)
    if exact and exact.get('status') == 'Optimal':
        pool.append(dict(alpha=None, tag='exact', sites=exact['sites'], sidx=exact['sidx'],
                         total_dist=exact['total_dist'], max_zone_dist=exact['max_zone_dist'],
                         min_zone_cov=exact['min_zone_cov'], coverage=exact['coverage'],
                         mean_dist_km=exact['total_dist'] / float(dw.sum()),
                         lon=exact['lon'], lat=exact['lat']))
        cur = list(exact['sidx'])
        seen_path = {tuple(sorted(cur))}
        for it in range(20):
            cf1, cmc, ccv, _, cmzd, _ = evaluate(cur)
            best = None
            for j in cur:
                for k in range(len(csel)):
                    if k in cur: continue
                    cand = [x for x in cur if x != j] + [k]
                    nf1, nmc, ncv, _, nmzd, _ = evaluate(cand)
                    if nmzd < cmzd - 0.01:
                        ratio = (nf1 - cf1) / max(cf1, 1.0) / (cmzd - nmzd)
                        if best is None or ratio < best[0]:
                            best = (ratio, cand, nf1, nmc, ncv, nmzd)
            if best is None:
                break
            _, cur, nf1, nmc, ncv, nmzd = best
            key = tuple(sorted(cur))
            if key in seen_path:
                break
            seen_path.add(key)
            pool.append(dict(alpha=None, tag=f'fair{it+1}', sites=[int(csel[j]) for j in cur],
                             sidx=[int(j) for j in cur], total_dist=nf1, max_zone_dist=nmzd,
                             min_zone_cov=nmc, coverage=ncv, mean_dist_km=nf1 / float(dw.sum()),
                             lon=[round(float(clon2[j]), 5) for j in cur],
                             lat=[round(float(clat2[j]), 5) for j in cur]))
    # final Pareto filter on (total distance, worst-zone mean distance), deduped by site set
    keep = []
    for i, a in enumerate(pool):
        dom = any((b['total_dist'] <= a['total_dist'] and b['max_zone_dist'] <= a['max_zone_dist'] and
                   (b['total_dist'] < a['total_dist'] or b['max_zone_dist'] < a['max_zone_dist']))
                  for j, b in enumerate(pool) if j != i)
        if not dom:
            keep.append(a)
    ded = {}
    for a in keep:
        k = tuple(sorted(a['sites']))
        if k not in ded or a['total_dist'] < ded[k]['total_dist']:
            ded[k] = a
    pareto = sorted(ded.values(), key=lambda x: x['total_dist'])
    pkeys = {tuple(sorted(a['sites'])) for a in pareto}
    for a in sweep:
        a['nondominated'] = tuple(sorted(a['sites'])) in pkeys

    # robustness for the final Pareto set (overwrite earlier values)
    best_per_scen2 = []
    for s in range(30):
        wS = dw * scen[s]
        vals = [float((wS * D[:, a['sidx']].min(axis=1)).sum()) for a in pareto]
        best_per_scen2.append(min(vals))
    for a in pareto:
        vals, covs = [], []
        for s in range(30):
            wS = dw * scen[s]
            dmin = D[:, a['sidx']].min(axis=1)
            vals.append(float((wS * dmin).sum()))
            covs.append(min(wS[(zone == z) & (dmin <= 10)].sum() / wS[zone == z].sum() for z in zones))
        vals = np.array(vals); covs = np.array(covs)
        a['robust'] = dict(cvar90=float(np.mean(np.sort(vals)[-3:])), p05=float(np.percentile(vals, 5)),
                           p95=float(np.percentile(vals, 95)), worst_min_cov=float(covs.min()),
                           mean_min_cov=float(covs.mean()),
                           max_regret=float(np.max(vals / np.array(best_per_scen2) - 1)))

    # recommended: knee closest to the ideal point in the normalised (dist, max_zone_dist) plane
    if pareto:
        dminv = min(a['total_dist'] for a in pareto); dmaxv = max(a['total_dist'] for a in pareto)
        mminv = min(a['max_zone_dist'] for a in pareto); mmaxv = max(a['max_zone_dist'] for a in pareto)
        rec = min(pareto, key=lambda a: ((a['total_dist'] - dminv) / max(dmaxv - dminv, 1e-9) +
                                         (a['max_zone_dist'] - mminv) / max(mmaxv - mminv, 1e-9)))
    else:
        rec = sweep[0]
    out = dict(
        settings=dict(P=10, demand_points=int(len(dw)), candidates=int(len(csel)), zones=len(zones),
                      circuity=1.3, coverage_radius_km=10, scenarios=30, demand_total=round(float(dw.sum()), 0),
                      weighting=args.weighting,
                      objective='min total distance; min worst-zone mean distance'),
        efficiency_curve=curve, alpha_sweep=sweep, pareto=pareto, exact_pmedian=exact,
        recommended=dict(alpha=rec['alpha'], sites=rec['sites'], lon=rec['lon'], lat=rec['lat'],
                         total_dist=rec['total_dist'], max_zone_dist=rec['max_zone_dist'],
                         mean_dist_km=rec['total_dist'] / float(dw.sum()),
                         coverage=rec['coverage'], min_zone_cov=rec['min_zone_cov'], robust=rec.get('robust', {})),
    )
    json.dump(out, open(OUT, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ('settings', 'efficiency_curve', 'recommended', 'exact_pmedian')}, indent=2, ensure_ascii=False))
    print('alpha points', len(sweep), 'pareto points', len(pareto))


if __name__ == '__main__':
    main()
