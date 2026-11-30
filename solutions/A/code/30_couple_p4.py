# -*- coding: utf-8 -*-
"""P4 grade coupling: does passing P2's four-level grade into the exposure
model change the exposure conclusion, and by how much?

Question this script answers
----------------------------
Review comment F6 says the paper claims "the same probability field, its
variance and its grade map feed the exposure and siting models", but P4's
intensity is a raw VV drop and P2's grade enters no line of P4 code.  This
script makes the claim true and measures the cost of the claim being false.

Method
------
1. Rebuild the P2 score field on the P3 Hengzhou scene:
       S = p * (0.4 + 0.6 T)
   with T the P2 terrain factor (same sigmoid parameters, same 600 m relief
   window) evaluated on the Hengzhou DEM, and p a water/flood probability
   obtained from the same VV/VH pair P3 uses.  P1's CNN cannot be applied to
   Hengzhou (no training labels there), so p comes from a logistic model on
   (VV, VH) fitted with the P3 new-flood mask as the positive class.  That
   logistic is *not* an accuracy claim: it only supplies a graded probability
   surface inside the P3 mask.  The mask boundary itself is still P3's.
2. Grade that field with P2's four calibrated score thresholds, in two
   transfer variants:
     (abs)  absolute transfer: P2's thresholds applied to Hengzhou S as is.
            This is the literal reading of "reuse the thresholds".
     (harm) harmonised transfer: P2's thresholds are, in substance, quantile
            cut points of the P1 flood-domain score (49 / 72 / 87th pct of
            S over flood pixels, see p2_grading.json area_km2 shares).  The
            Hengzhou score sits on a different probability scale (its water
            detector saturates lower), so an absolute application measures
            the detector difference rather than the severity difference.
            The harmonised variant maps Hengzhou S monotonically onto the P1
            flood-domain S distribution and then applies the same absolute
            thresholds, so the grade mix is P2's by construction and only the
            *spatial* redistribution is left to differ.
   Both variants are reported.  Neither is allowed to silently become the
   headline: the report states which one is primary and why.
3. Rebuild the P4 composite index with the grade as the severity term:
     (A) status quo   I = mean VV drop over the cell's flooded pixels
     (B) grade        I = mean grade / 4          (four-level grade)
     (C) binary       I = 1 on every flooded cell (upstream replaced by
                      "do nothing", i.e. no severity information at all)
   and compare flooded cells, exposed population, built-up area, road length,
   top-10 cell overlap, rank displacement and severity-weighted exposure.

Everything numeric is written to results/p4_grade.json.
"""
import os
import sys
import json
import glob
from importlib import import_module

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
C = import_module('00_common')

BASE = C.PUBLIC
D16 = os.path.join(BASE, 'Browser_images (2)')
DEM = os.path.join(C.WORK, 'dem_hengzhou_3as.tif')
OUT = os.path.join(C.RES, 'p4_grade.json')
CACHE = os.path.join(C.WORK, 'couple_hz_fields.npz')


def find_band(d, band):
    for f in glob.glob(os.path.join(d, '*.tif*')):
        p = os.path.basename(f).split('_')
        if len(p) >= 4 and p[-4] == band:
            return f
    raise FileNotFoundError((d, band))


def terrain_factor(slope, relief):
    """P2's terrain factor, verbatim from code/03_p2_grading.py."""
    Ts = 1 / (1 + np.exp(np.clip((slope - 6.0) / 2.5, -50, 50)))
    Th = 1 / (1 + np.exp(np.clip((relief - 4.0) / 2.0, -50, 50)))
    return (Ts * Th).astype(np.float32)


def grade_of(S, thr):
    g = np.zeros_like(S, np.int8)
    g[S >= thr[0]] = 1
    g[S >= thr[1]] = 2
    g[S >= thr[2]] = 3
    g[S >= thr[3]] = 4
    return g


def build_fields():
    """Hengzhou p, T and S on the P3 scene grid (cached)."""
    if os.path.exists(CACHE):
        z = np.load(CACHE)
        return {k: z[k] for k in z.files}

    with rasterio.open(find_band(D16, 'VV')) as s:
        vv = s.read(1).astype('float32')
        tr, crs, shape = s.transform, s.crs, s.shape
    with rasterio.open(find_band(D16, 'VH')) as s:
        vh = s.read(1).astype('float32')
    fin = np.isfinite(vv) & np.isfinite(vh)
    vvm = ndi.median_filter(vv, size=3)
    vhm = ndi.median_filter(vh, size=3)

    masks = np.load(os.path.join(C.WORK, 'p3_masks.npz'))
    flood = masks['new_main'].astype(bool)

    # water/flood probability from the same two bands P3 thresholds
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    X = np.c_[vvm[fin], vhm[fin]]
    y = flood[fin].astype(np.float64)
    rng = np.random.default_rng(0)
    idx = rng.choice(len(y), min(400000, len(y)), replace=False)
    lr = LogisticRegression(max_iter=3000).fit(X[idx], y[idx])
    auc = float(roc_auc_score(y[idx], lr.predict_proba(X[idx])[:, 1]))
    p = np.zeros(shape, 'float32')
    p[fin] = lr.predict_proba(X)[:, 1]

    # terrain factor on the Hengzhou DEM, then onto the scene grid
    with rasterio.open(DEM) as s:
        dem = s.read(1).astype('float32')
        nod = dem == s.nodata
        dtr, dcrs = s.transform, s.crs
    dem[nod] = np.nan
    dem = np.where(np.isnan(dem), np.nanmedian(dem), dem)
    dy = abs(dtr.e) * 111320.0
    dxm = abs(dtr.a) * 111320.0 * np.cos(np.deg2rad(23.0))
    gy, gx = np.gradient(dem, dy, dxm)
    slope = np.rad2deg(np.arctan(np.hypot(gx, gy)))
    k = max(3, int(round(600.0 / max(dxm, dy))))
    k += (k % 2 == 0)
    relief = dem - ndi.minimum_filter(dem, size=k, mode='nearest')
    T0 = terrain_factor(slope, relief)
    T = np.zeros(shape, 'float32')
    reproject(source=T0, destination=T, src_transform=dtr, src_crs=dcrs,
              dst_transform=tr, dst_crs=crs, resampling=Resampling.bilinear)
    T = np.clip(T, 0, 1)

    S = (p * (0.4 + 0.6 * T)).astype('float32')
    out = dict(p=p, T=T, S=S, flood=flood, fin=fin,
               logit_coef=lr.coef_.ravel().astype('float32'),
               logit_intercept=np.float32(lr.intercept_[0]), auc=np.float32(auc),
               dem_slope_p50=np.float32(np.percentile(slope, 50)),
               dem_relief_p50=np.float32(np.percentile(relief, 50)))
    np.savez_compressed(CACHE, **out)
    return out


def main():
    p2 = json.load(open(os.path.join(C.RES, 'p2_grading.json'), encoding='utf-8'))
    thr = [float(v) for v in p2['thresholds']]
    names = ['none', 'general', 'relatively strong', 'strong', 'extremely strong']

    # P1 flood-domain score distribution: the reference the thresholds live on
    z2 = np.load(os.path.join(C.WORK, 'p2_fields.npz'))
    S2 = z2['S'].astype('float32')
    g2 = z2['grade']
    fl2 = g2 > 0

    F = build_fields()
    S, flood, p = F['S'], F['flood'].astype(bool), F['p']
    shape = S.shape

    # ---- variant (abs): absolute transfer of P2 thresholds ----
    g_abs = grade_of(S, thr)

    # ---- variant (harm): harmonised transfer ----
    qs = np.linspace(0, 100, 201)
    q_hz = np.percentile(S[flood], qs)
    q_p1 = np.percentile(S2[fl2], qs)
    # enforce strictly increasing support for np.interp
    q_hz = np.maximum.accumulate(q_hz + np.arange(len(q_hz)) * 1e-7)
    q_p1 = np.maximum.accumulate(q_p1 + np.arange(len(q_p1)) * 1e-7)
    S_h = np.interp(S, q_hz, q_p1).astype('float32')
    g_harm = grade_of(S_h, thr)

    # ---- 1-km grid, identical geometry to code/05_p4_exposure.py ----
    with rasterio.open(find_band(D16, 'VV')) as s:
        left, bottom, right, top = s.bounds.left, s.bounds.bottom, s.bounds.right, s.bounds.top
        resx, resy = abs(s.transform.a), abs(s.transform.e)
    cols = np.arange(shape[1]); rows = np.arange(shape[0])
    xs = left + (cols + 0.5) * resx
    ys = top - (rows + 0.5) * resy
    nx = int(np.ceil((right - left) / 1000.0)); ny = int(np.ceil((top - bottom) / 1000.0))
    ci = np.clip(((xs - left) // 1000).astype(int), 0, nx - 1)
    cj = np.clip(((ys - bottom) // 1000).astype(int), 0, ny - 1)
    cell = np.zeros(shape, dtype='int64')
    cell[:, :] = cj[:, None] * nx + ci[None, :]
    ncell = nx * ny

    px_km2 = resx * resy / 1e6

    def agg(v, mask):
        return np.bincount(cell[mask].ravel(), weights=np.asarray(v)[mask].ravel(), minlength=ncell)

    cnt = np.bincount(cell[flood].ravel(), minlength=ncell).astype('float64')
    flooded = cnt > 0
    idx_cells = np.where(flooded)[0]
    n_fl = len(idx_cells)

    def cell_mean(g):
        s = np.bincount(cell[flood].ravel(), weights=g[flood].astype('float64'), minlength=ncell)
        return s / np.maximum(cnt, 1)

    def cell_dominant(g):
        """Dominant grade per cell (argmax of the five level counts) plus its share.

        Returns 0 for a cell whose pixels split evenly only when level 0 genuinely
        wins; a cell with no majority is still assigned its plurality level, and
        the share tells the reader how dominant that really is.  Counting
        "levels with >50% of pixels" instead would collapse every split cell to
        level 0, which is wrong whenever the grade-0 count is zero.
        """
        flat = cell[flood].ravel(); gv = g[flood].ravel()
        counts = np.zeros((5, ncell), dtype='float64')
        for k in range(5):
            counts[k] = np.bincount(flat[gv == k], minlength=ncell)
        dom = np.argmax(counts, axis=0).astype(np.int8)
        share = counts.max(axis=0) / np.maximum(cnt, 1)
        return dom, share

    # ---- authoritative exposure aggregates come from P4's own grid file ----
    grid = pd.read_csv(os.path.join(C.WORK, 'p4_grid.csv'))
    p4 = json.load(open(os.path.join(C.RES, 'p4_exposure.json'), encoding='utf-8'))
    gc = grid.cell.values.astype(int)
    pop_c = np.zeros(ncell); built_c = np.zeros(ncell)
    road_c = np.zeros(ncell); inten_a = np.zeros(ncell); fl_km2 = np.zeros(ncell)
    pop_c[gc] = grid.pop_exposed.values
    built_c[gc] = grid.built_m2.values
    road_c[gc] = grid.road_km.values
    inten_a[gc] = grid.intensity.values
    fl_km2[gc] = grid.flood_km2.values

    # fidelity assertions: this script must reproduce P4 exactly
    assert int(flooded.sum()) == int(p4['flood']['flooded_cells']), (int(flooded.sum()), p4['flood']['flooded_cells'])
    assert abs(float(pop_c.sum()) - p4['exposure']['population']) <= 1.0
    assert abs(float(built_c.sum()) - p4['exposure']['built_m2']) <= 1.0
    assert abs(float(road_c.sum()) - p4['exposure']['road_km']) <= 0.02
    assert abs(float(inten_a[idx_cells].mean()) - p4['exposure']['mean_intensity']) <= 0.002

    # ---- three severity variants ----
    inten_b = cell_mean(g_harm) / 4.0
    inten_abs = cell_mean(g_abs) / 4.0
    inten_c = np.zeros(ncell)
    inten_c[idx_cells] = 1.0

    def rank(v):
        out = np.zeros_like(v, dtype='float64')
        order = np.argsort(np.argsort(v[idx_cells]))
        out[idx_cells] = order / max(n_fl - 1, 1)
        return out

    def composite(inten):
        return (0.40 * rank(pop_c) + 0.30 * rank(built_c) +
                0.15 * rank(road_c) + 0.15 * rank(inten))

    comp = {'A_vv_drop': composite(inten_a),
            'B_grade_harmonised': composite(inten_b),
            'C_binary': composite(inten_c),
            'D_grade_absolute': composite(inten_abs)}

    def topk(c, k=10):
        o = np.argsort(-c)
        return [int(i) for i in o[:k] if c[i] > 0]

    def ranks(c):
        o = np.argsort(np.argsort(-c))
        return o

    tA = topk(comp['A_vv_drop'])
    ranks_of = {k: ranks(v) for k, v in comp.items()}

    def spearman(a, b):
        ra = np.argsort(np.argsort(a[idx_cells])).astype('float64')
        rb = np.argsort(np.argsort(b[idx_cells])).astype('float64')
        ra -= ra.mean(); rb -= rb.mean()
        return float((ra * rb).sum() / np.sqrt((ra ** 2).sum() * (rb ** 2).sum()))

    # ---- grade-stratified exposure (dominant grade of the cell) ----
    maj_h, domshare_h = cell_dominant(g_harm)
    maj_a, domshare_a = cell_dominant(g_abs)
    strat = {}
    for tag, maj, dsh in (('harmonised', maj_h, domshare_h), ('absolute', maj_a, domshare_a)):
        rows = {}
        for k in range(5):
            m = flooded & (maj == k)
            if not m.any():
                rows[names[k]] = dict(cells=0, pop=0.0, built_m2=0.0, road_km=0.0, flood_km2=0.0,
                                      mean_dominant_share=None)
                continue
            rows[names[k]] = dict(cells=int(m.sum()),
                                  pop=round(float(pop_c[m].sum()), 1),
                                  built_m2=round(float(built_c[m].sum()), 0),
                                  road_km=round(float(road_c[m].sum()), 3),
                                  flood_km2=round(float(fl_km2[m].sum()), 3),
                                  mean_dominant_share=round(float(dsh[m].mean()), 4))
        strat[tag] = rows

    # severity-weighted exposure: sum of exposure x normalised severity
    swe = {'A_vv_drop': float((pop_c[idx_cells] * inten_a[idx_cells]).sum()),
           'B_grade_harmonised': float((pop_c[idx_cells] * inten_b[idx_cells]).sum()),
           'C_binary': float((pop_c[idx_cells] * inten_c[idx_cells]).sum()),
           'D_grade_absolute': float((pop_c[idx_cells] * inten_abs[idx_cells]).sum())}

    # ---- per-variant summary ----
    def summarise(key, inten):
        c = comp[key]
        tk = topk(c)
        inter = len(set(tk) & set(tA))
        disp = [int(ranks_of[key][i] - ranks_of['A_vv_drop'][i]) for i in tA]
        rows = []
        for i in tk:
            lon = float(grid.set_index('cell').loc[i, 'lon']) if i in set(gc) else None
            lat = float(grid.set_index('cell').loc[i, 'lat']) if i in set(gc) else None
            rows.append(dict(cell=int(i), lon=round(lon, 5) if lon is not None else None,
                             lat=round(lat, 5) if lat is not None else None,
                             flood_km2=round(float(fl_km2[i]), 3),
                             pop=round(float(pop_c[i]), 1),
                             built_m2=round(float(built_c[i]), 0),
                             road_km=round(float(road_c[i]), 3),
                             intensity=round(float(inten[i]), 4),
                             score=round(float(c[i]), 4),
                             rank_in_A=int(ranks_of['A_vv_drop'][i])))
        return dict(
            flooded_cells=int(flooded.sum()),
            flood_km2=round(float(fl_km2.sum()), 3),
            exposed_pop=round(float(pop_c[idx_cells].sum()), 1),
            exposed_built_m2=round(float(built_c[idx_cells].sum()), 0),
            exposed_road_km=round(float(road_c[idx_cells].sum()), 3),
            mean_intensity=round(float(inten[idx_cells].mean()), 4),
            severity_weighted_pop=round(swe[key], 1),
            top10=rows,
            top10_overlap_with_A=inter,
            top10_jaccard=round(inter / max(len(set(tk) | set(tA)), 1), 4),
            rank_shift_of_A_top10=disp,
            max_abs_rank_shift_of_A_top10=int(max(abs(d) for d in disp)),
            spearman_vs_A=round(spearman(c, comp['A_vv_drop']), 4),
        )

    variants = {k: summarise(k, v) for k, v in
                (('A_vv_drop', inten_a), ('B_grade_harmonised', inten_b),
                 ('C_binary', inten_c), ('D_grade_absolute', inten_abs))}

    # ---- grade distributions ----
    def dist(g):
        cnts = [int((g[flood] == k).sum()) for k in range(5)]
        return dict(counts=cnts, km2=[round(c * px_km2, 3) for c in cnts],
                    share=[round(c / max(sum(cnts), 1), 4) for c in cnts])

    grade_field = dict(
        absolute=dist(g_abs), harmonised=dist(g_harm),
        p1_reference_share={names[k]: round(float((g2[fl2] == k).mean()), 4) for k in range(5)},
        p1_reference_km2={names[k]: round(float(p2['area_km2'][names[k]]), 3) for k in range(5)},
        hengzhou_S_on_flood=dict(p5=round(float(np.percentile(S[flood], 5)), 4),
                                 p50=round(float(np.percentile(S[flood], 50)), 4),
                                 p95=round(float(np.percentile(S[flood], 95)), 4),
                                 max=round(float(S[flood].max()), 4)),
        p1_S_on_flood=dict(p5=round(float(np.percentile(S2[fl2], 5)), 4),
                           p50=round(float(np.percentile(S2[fl2], 50)), 4),
                           p95=round(float(np.percentile(S2[fl2], 95)), 4),
                           max=round(float(S2[fl2].max()), 4)),
        p_on_flood=dict(p5=round(float(np.percentile(p[flood], 5)), 4),
                        p50=round(float(np.percentile(p[flood], 50)), 4),
                        p95=round(float(np.percentile(p[flood], 95)), 4)),
        p1_probability_on_flood_labels=dict(p5=0.3339, p50=0.9533, p95=0.9821,
                                            source='recomputed from work/p1_probs_dual_cross_s*.npz'),
        terrain=dict(T_on_flood_p50=round(float(np.percentile(F['T'][flood], 50)), 4),
                     T_on_flood_p95=round(float(np.percentile(F['T'][flood], 95)), 4),
                     p2_T_mean=round(float(p2['terrain']['T_mean']), 4)),
        logit=dict(coef=[round(float(v), 4) for v in F['logit_coef']],
                   intercept=round(float(F['logit_intercept']), 4),
                   auc=round(float(F['auc']), 4),
                   note='P(flood) from (VV,VH); fitted on the P3 mask itself, so AUC measures separability, not accuracy'),
    )

    # grade vs VV-drop agreement: are the grades telling us something new?
    gv = cell_mean(g_harm)
    r_int = float(np.corrcoef(gv[idx_cells], inten_a[idx_cells])[0, 1])
    rho_int = spearman(gv, inten_a)
    drop_by_grade = {}
    for k in range(1, 5):
        m = flooded & (maj_h == k)
        drop_by_grade[names[k]] = (round(float(inten_a[m].mean()), 4) if m.any() else None)

    out = dict(
        question='does passing P2 grade into P4 change the exposure conclusion?',
        inputs=dict(p2_thresholds=thr, p2_lambda=p2['lambda_selected'],
                    p2_score='S = p*(0.4+0.6T)*exp(-lambda*sigma); sigma has no Hengzhou analogue so exp(-lambda*sigma) is dropped',
                    grid=[nx, ny], cell_km2=1.0, flooded_cells=int(flooded.sum())),
        grade_field=grade_field,
        variants=variants,
        grade_stratified_exposure=strat,
        grade_vs_vv_drop=dict(pearson=round(r_int, 4), spearman=round(rho_int, 4),
                              vv_drop_mean_by_dominant_grade=drop_by_grade),
        primary_variant='B_grade_harmonised',
        primary_reason=('the absolute transfer leaves 65% of the P3 flood mask at grade none because the '
                        'Hengzhou water detector saturates at p~0.85 while P1 saturates at p~0.98; P2 thresholds '
                        'are in substance quantile cut points of the P1 flood-domain score, so only the '
                        'harmonised transfer compares like with like. The absolute variant is kept as a '
                        'robustness row and its degenerate outcome is itself reported.'),
    )
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(json.dumps({k: out[k] for k in ('grade_field',)}, indent=2, ensure_ascii=False)[:3000])
    for k, v in variants.items():
        print(k, 'cells', v['flooded_cells'], 'pop', v['exposed_pop'], 'built', v['exposed_built_m2'],
              'road', v['exposed_road_km'], 'meanI', v['mean_intensity'],
              'SWE', v['severity_weighted_pop'], 'top10ovl', v['top10_overlap_with_A'],
              'spearman', v['spearman_vs_A'], 'maxshift', v['max_abs_rank_shift_of_A_top10'])
    print('grade vs drop', out['grade_vs_vv_drop'])
    print('strat', json.dumps(strat, ensure_ascii=False)[:1200])


if __name__ == '__main__':
    main()
