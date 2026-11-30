# -*- coding: utf-8 -*-
"""P3: Hengzhou flood mapping with relative radiometric normalization.

HEADLINE PIPELINE (single source of truth for the reported new-flood area)
--------------------------------------------------------------------------
1. Read the VV band of each of the three Sentinel-1 scenes.  The products are
   display-stretched linear gamma0 (values 0-2.9), NOT dB despite the file
   name; the three bands inside each file are identical.
2. Speckle filter: 3x3 median filter on VV (and on the normalized VV).
3. Relative radiometric normalization: robust linear mapping of each scene to
   the 2026-06-27 reference, fitted on stable land (gain/offset reported in
   ``radiometry.norm_stats``).  The three scenes were already close (gain
   0.988), so normalization changes the new-flood area by < 2%.
4. Water rule: VV <= t_star with t_star = 0.18, calibrated on 2026-06-27
   against OSM perennial water polygons (the only available independent
   water reference).  VH is NOT used: adding VH raised the OSM water F1 by
   less than 0.01.  IMPORTANT: this calibration is valid for *water* only;
   it does not measure the accuracy of *new* flood, because OSM water does
   not contain the July flood.  New-flood uncertainty is reported separately
   by ``threshold_sensitivity`` and ``baseline_sensitivity``.
5. New flood = water(2026-07-16) & ~water(2026-07-04), then remove connected
   components smaller than 5 pixels.  The 2026-07-04 scene (2 days before the
   event) is the operational baseline; 06-27, intersection and union are
   definition-sensitivity envelopes, not alternative headlines.
6. ``main.area_km2`` is the ONLY headline number.  An assertion at the end of
   this script checks that it equals ``new_area_definitions.calibrated
   ['2026-07-04'].area_km2``; the two must never diverge in the JSON.
"""
import os, sys, json, glob
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform as wtransform
import shapefile
sys.path.insert(0, os.path.dirname(__file__))
from importlib import import_module
C = import_module('00_common')

BASE = C.PUBLIC
SCENES = [('2026-06-27', os.path.join(BASE, 'Browser_images')),
          ('2026-07-04', os.path.join(BASE, 'Browser_images (1)')),
          ('2026-07-16', os.path.join(BASE, 'Browser_images (2)'))]
DATES = [s[0] for s in SCENES]
OSM_WATER = os.path.join(C.AUX, "osm", "gis_osm_water_a_free_1.shp")


def find_band(d, band):
    for f in glob.glob(os.path.join(d, '*.tif*')):
        p = os.path.basename(f).split('_')
        if len(p) >= 4 and p[-4] == band:
            return f
    raise FileNotFoundError((d, band))


def read_scenes():
    V, H, meta = {}, {}, None
    for dt, d in SCENES:
        with rasterio.open(find_band(d, 'VV')) as s:
            V[dt] = s.read(1).astype('float32')
            meta = dict(shape=list(s.shape), crs=str(s.crs), res=[abs(s.transform.a), abs(s.transform.e)],
                        bounds=[s.bounds.left, s.bounds.bottom, s.bounds.right, s.bounds.top])
        with rasterio.open(find_band(d, 'VH')) as s:
            H[dt] = s.read(1).astype('float32')
    return V, H, meta


def osm_water_mask(shape, transform, bounds, cache):
    if os.path.exists(cache):
        z = np.load(cache)
        return z['m'].astype(bool)
    sf = shapefile.Reader(OSM_WATER)
    rings = []
    for i in range(len(sf)):
        try:
            sp = sf.shape(i)
        except Exception:
            continue
        if not sp.points:
            continue
        pts = np.asarray(sp.points, dtype=float)
        parts = list(sp.parts) + [len(pts)]
        for a, b in zip(parts[:-1], parts[1:]):
            if b - a >= 4:
                rings.append(pts[a:b])
    geoms = []
    for ring in rings:
        xs, ys = wtransform('EPSG:4326', 'EPSG:32649', ring[:, 0].tolist(), ring[:, 1].tolist())
        if max(xs) < bounds[0] or min(xs) > bounds[2] or max(ys) < bounds[1] or min(ys) > bounds[3]:
            continue
        geoms.append(({'type': 'Polygon', 'coordinates': [np.column_stack([xs, ys]).tolist()]}, 1))
    m = rasterize(geoms, out_shape=shape, transform=transform, fill=0, dtype='uint8').astype(bool)
    np.savez_compressed(cache, m=m)
    return m


def otsu(v):
    hist, edges = np.histogram(v, bins=256, range=(0, float(np.percentile(v, 99.9))))
    hist = hist.astype(float); p = hist / hist.sum()
    omega = np.cumsum(p); mu = np.cumsum(p * (edges[:-1] + edges[1:]) / 2)
    mu_t = mu[-1]
    denom = omega * (1 - omega)
    denom[denom <= 0] = np.nan
    sigma_b = (mu_t * omega - mu) ** 2 / denom
    return float(edges[np.nanargmax(sigma_b)])


def prf(pred, ref):
    tp = int((pred & ref).sum()); fp = int((pred & ~ref).sum()); fn = int((~pred & ref).sum())
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    return dict(precision=round(prec, 4), recall=round(rec, 4), f1=round(f1, 4), tp=tp, fp=fp, fn=fn)


def main():
    V, H, meta = read_scenes()
    shape = tuple(meta['shape']); px = meta['res'][0] * meta['res'][1]
    scene_km2 = shape[0] * shape[1] * px / 1e6
    with rasterio.open(find_band(SCENES[0][1], 'VV')) as s:
        transform, bounds = s.transform, s.bounds
    osm = osm_water_mask(shape, transform, (bounds.left, bounds.bottom, bounds.right, bounds.top),
                         os.path.join(C.WORK, 'p3_osm_water.npz'))

    # ---------- 1. radiometric consistency on stable land ----------
    ref = DATES[0]
    norm = {}
    norm_stats = {}
    for dt, d in SCENES:
        if dt == ref:
            norm[dt] = V[dt].copy(); norm_stats[dt] = dict(gain=1.0, offset=0.0)
            continue
        stable = (V[ref] > 0.40) & (V[dt] > 0.40) & np.isfinite(V[ref]) & np.isfinite(V[dt])
        qr = np.percentile(V[ref][stable], [10, 50, 90])
        qt = np.percentile(V[dt][stable], [10, 50, 90])
        gain = float((qr[2] - qr[0]) / max(qt[2] - qt[0], 1e-6))
        offset = float(qr[1] - gain * qt[1])
        x = np.clip(gain * V[dt] + offset, 0, None).astype('float32')
        x[V[dt] <= 0] = 0
        norm[dt] = x
        norm_stats[dt] = dict(gain=round(gain, 5), offset=round(offset, 5),
                              ref_q10_50_90=[round(float(v), 4) for v in qr],
                              raw_q10_50_90=[round(float(v), 4) for v in qt],
                              stable_px=int(stable.sum()))

    # ---------- 2. threshold calibration against OSM water (reference date) ----------
    cal = []
    for t in np.arange(0.02, 0.301, 0.01):
        m = norm[ref] <= t
        cal.append(dict(t=round(float(t), 3), **prf(m, osm)))
    best = max(cal, key=lambda z: z['f1'])
    t_star = best['t']
    # VH threshold search at fixed VV threshold
    vh_cal = []
    for th in np.arange(0.10, 0.801, 0.05):
        m = (norm[ref] <= t_star) & (H[ref] <= th)
        vh_cal.append(dict(th=round(float(th), 3), **prf(m, osm)))
    best_vh = max(vh_cal, key=lambda z: z['f1'])
    vh_used = best_vh['th'] if (best_vh['f1'] - best['f1']) > 0.01 else None
    if vh_used is None:
        best_vh = dict(th=None, f1=best['f1'], precision=best['precision'], recall=best['recall'])
    otsu_ref = otsu(V[ref][V[ref] > 0])

    # ---------- 3. water masks, three rules ----------
    def masks(vv, vh):
        from scipy import ndimage
        valid = (vv > 0) & np.isfinite(vv)
        vvf = ndimage.median_filter(vv, size=3)   # 3x3 SAR despeckle
        p2 = float(np.percentile(vvf[valid], 2))
        m1 = vvf <= 0.0                    # zero truncation
        m2 = vvf <= p2                     # low quantile
        m3 = vvf <= t_star                 # OSM-calibrated relative threshold
        if vh_used is not None:
            m3 = m3 & (vh <= vh_used)
        return valid, dict(zero=m1, lowq=m2, calibrated=m3), p2

    W_raw, W_norm, extra = {}, {}, {}
    for dt in DATES:
        valid, mm, p2 = masks(V[dt], H[dt])
        W_raw[dt] = mm
        _, mmn, p2n = masks(norm[dt], H[dt])
        W_norm[dt] = mmn
        extra[dt] = dict(p2_raw=round(p2, 4), p2_norm=round(p2n, 4),
                         water_km2={k: round(float(v.sum()) * px / 1e6, 2) for k, v in mmn.items()})

    # ---------- 4. baselines and new flood area ----------
    def new_area(method='calibrated', W=None, baseline='2026-07-04', clean=5):
        W = W or W_norm
        base = W[baseline][method]
        new = W['2026-07-16'][method] & ~base
        raw_px = int(new.sum())
        base_px = int(base.sum())
        if clean:
            from scipy import ndimage
            lab, n = ndimage.label(new)
            if n:
                sizes = np.bincount(lab.ravel()); keep = sizes >= clean; keep[0] = False
                new = keep[lab]
        cleaned_px = int(new.sum())
        return dict(area_km2=round(cleaned_px * px / 1e6, 2), raw_px=raw_px, cleaned_px=cleaned_px, n_px=cleaned_px,
                    baseline_date=baseline, baseline_px=base_px,
                    new_px_raw=raw_px, new_px_clean=cleaned_px,
                    t_star=float(t_star), vh_used=vh_used,
                    proportion_pct=round(cleaned_px * px / 1e6 / scene_km2 * 100, 4),
                    baseline_water_km2=round(base_px * px / 1e6, 2)), new

    def clean_mask(m, min_px=5):
        from scipy import ndimage
        lab, n = ndimage.label(m)
        if n == 0:
            return m
        sizes = np.bincount(lab.ravel()); keep = sizes >= min_px; keep[0] = False
        return keep[lab]

    defs = {}
    for method in ['zero', 'lowq', 'calibrated']:
        defs[method] = {}
        for b in ['2026-06-27', '2026-07-04', 'inter', 'union', 'osm']:
            if b == 'inter':
                base = W_norm['2026-06-27'][method] & W_norm['2026-07-04'][method]
                raw = W_norm['2026-07-16'][method] & ~base
                new = clean_mask(raw)
            elif b == 'union':
                base = W_norm['2026-06-27'][method] | W_norm['2026-07-04'][method]
                raw = W_norm['2026-07-16'][method] & ~base
                new = clean_mask(raw)
            elif b == 'osm':
                base = osm
                raw = W_norm['2026-07-16'][method] & ~osm
                new = clean_mask(raw)
            else:
                nd, new = new_area(method, W_norm, b, clean=5)
                defs[method][b] = nd
                continue
            defs[method][b] = dict(area_km2=round(float(new.sum()) * px / 1e6, 2), n_px=int(new.sum()),
                                   baseline_date=b, baseline_px=int(base.sum()),
                                   new_px_raw=int(raw.sum()), new_px_clean=int(new.sum()),
                                   t_star=float(t_star), vh_used=vh_used)

    # ratios relative to the headline estimate
    headline = defs['calibrated']['2026-07-04']['area_km2']
    for method in defs:
        for b in defs[method]:
            defs[method][b]['ratio_to_headline'] = round(defs[method][b]['area_km2'] / max(headline, 1e-9), 3)

    # main result with cleaning
    main_dict, main_mask = new_area('calibrated', W_norm, '2026-07-04', clean=5)
    _, main_mask_raw = new_area('calibrated', W_norm, '2026-07-04', clean=0)

    # single-headline assertion: the definition table and the main result are
    # produced by the same call chain and must agree exactly.
    d704 = defs['calibrated']['2026-07-04']
    assert d704['area_km2'] == main_dict['area_km2'], (d704, main_dict)
    assert d704['n_px'] == main_dict['cleaned_px'], (d704, main_dict)
    assert d704['baseline_px'] == main_dict['baseline_px'], (d704, main_dict)

    # threshold sensitivity around t*
    from scipy import ndimage
    clean_sens = []
    for c in (0, 5, 20):
        dd, _ = new_area('calibrated', W_norm, '2026-07-04', clean=c)
        clean_sens.append(dict(min_component_px=c, area_km2=dd['area_km2'], n_px=dd['cleaned_px'],
                               removed_pct=round((1 - dd['cleaned_px'] / max(dd['raw_px'], 1)) * 100, 2)))
    sens = []
    for t in sorted(set([round(t_star + d, 3) for d in (-0.04, -0.02, 0.0, 0.02, 0.04)])):
        m = ndimage.median_filter(norm['2026-07-16'], size=3) <= t
        base = ndimage.median_filter(norm['2026-07-04'], size=3) <= t
        new = clean_mask(m & ~base, 5)
        sens.append(dict(t=t, area_km2=round(float(new.sum()) * px / 1e6, 2)))

    # normalization effect: same calibrated rule on raw vs normalized
    norm_effect = {}
    for dt in ['2026-07-04', '2026-07-16']:
        w_raw = ndimage.median_filter(V[dt], size=3) <= t_star
        w_nrm = ndimage.median_filter(norm[dt], size=3) <= t_star
        norm_effect[dt] = dict(water_raw_km2=round(float(w_raw.sum()) * px / 1e6, 2),
                               water_norm_km2=round(float(w_nrm.sum()) * px / 1e6, 2),
                               changed_px=int((w_raw ^ w_nrm).sum()),
                               changed_pct=round(float((w_raw ^ w_nrm).sum()) / max(w_raw.sum(), 1) * 100, 3))
    new_raw = clean_mask((ndimage.median_filter(V['2026-07-16'], size=3) <= t_star) & ~(ndimage.median_filter(V['2026-07-04'], size=3) <= t_star), 5)
    new_nrm = clean_mask((ndimage.median_filter(norm['2026-07-16'], size=3) <= t_star) & ~(ndimage.median_filter(norm['2026-07-04'], size=3) <= t_star), 5)
    norm_effect['new_area_raw_km2'] = round(float(new_raw.sum()) * px / 1e6, 2)
    norm_effect['new_area_norm_km2'] = round(float(new_nrm.sum()) * px / 1e6, 2)

    # spatial distribution of main new mask
    from scipy import ndimage
    lab, nlab = ndimage.label(main_mask)
    comps = []
    if nlab:
        for i in range(1, nlab + 1):
            idx = np.where(lab == i)
            if len(idx[0]) < 20: continue
            rows, cols = idx
            comps.append(dict(px=int(len(rows)), km2=round(len(rows) * px / 1e6, 2),
                              centroid_rc=[round(float(rows.mean()), 1), round(float(cols.mean()), 1)]))
        comps.sort(key=lambda z: -z['km2'])
    # latitude/longitude of centroid
    rr, cc = np.where(main_mask)
    if len(rr):
        xs, ys = rasterio.transform.xy(transform, rr.mean(), cc.mean())
        cen_lon, cen_lat = wtransform('EPSG:32649', 'EPSG:4326', [xs], [ys])
        centroid = [round(float(cen_lon[0]), 5), round(float(cen_lat[0]), 5)]
        b2 = rasterio.transform.xy(transform, [rr.min(), rr.max()], [cc.min(), cc.max()])
        lons, lats = wtransform('EPSG:32649', 'EPSG:4326', list(b2[0]), list(b2[1]))
        new_bbox = [round(min(lons), 4), round(min(lats), 4), round(max(lons), 4), round(max(lats), 4)]
    else:
        centroid, new_bbox = None, None

    # ---------- 5. save ----------
    out = dict(
        scene=dict(dates=DATES, shape=list(shape), crs=meta['crs'], res_m=meta['res'],
                   scene_km2=round(scene_km2, 2), pixel_m2=round(px, 2)),
        radiometry=dict(note='values are display-stretched linear gamma0, not dB', norm_stats=norm_stats,
                        otsu_ref=round(otsu_ref, 4)),
        calibration=dict(t_star=t_star, best=best, curve=cal, vh_best=best_vh, vh_used=vh_used,
                         otsu_ref=round(otsu_ref, 4),
                         note='threshold calibrated on OSM perennial water only; F1=0.73 is water-mask accuracy, NOT new-flood accuracy'),
        water_by_date=extra,
        new_area_definitions=defs,
        baseline_sensitivity=defs['calibrated'],
        main=dict(method='calibrated (VV<=%.3f%s), baseline 2026-07-04, 3x3 median + 5-px min component' % (t_star, '' if vh_used is None else ', VH<=%.2f' % vh_used), **main_dict,
                  components_top10=comps[:10], n_components=len(comps), centroid_lonlat=centroid, bbox_lonlat=new_bbox),
        threshold_sensitivity=sens,
        clean_sensitivity=clean_sens,
        normalization_effect=norm_effect,
        osm_water_km2=round(float(osm.sum()) * px / 1e6, 2),
    )
    os.makedirs(C.RES, exist_ok=True)
    with open(os.path.join(C.RES, 'p3_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    np.savez_compressed(os.path.join(C.WORK, 'p3_masks.npz'),
                        **{f'water_{d}_{k}': v.astype('uint8') for d in DATES for k, v in W_norm[d].items()},
                        new_main=main_mask.astype('uint8'), osm=osm.astype('uint8'))
    print(json.dumps(out, indent=2, ensure_ascii=False)[:6000])


if __name__ == '__main__':
    main()
