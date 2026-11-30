# -*- coding: utf-8 -*-
"""P2 fusion-aware grading: same cost-sensitive rule applied to SAR-only,
optical-only and fused probability fields.  No new detector is trained."""
import os, sys, json
import numpy as np, rasterio
from importlib import import_module
sys.path.insert(0, os.path.dirname(__file__))
C = import_module('00_common')
import importlib.util
spec = importlib.util.spec_from_file_location('g03', os.path.join(os.path.dirname(__file__), '03_p2_grading.py'))
g03 = importlib.util.module_from_spec(spec); spec.loader.exec_module(g03)

def load(tag):
    return np.load(os.path.join(C.WORK, f'p1_probs_{tag}.npz'))

def grade_stats(probs, std, T, thr, lam, px):
    S = probs * (0.4 + 0.6 * T) * np.exp(-lam * std)
    g = g03.grade_of(S, thr)
    names = ['none', 'general', 'relatively strong', 'strong', 'extremely strong']
    area = {names[k]: float((g == k).sum() * px) for k in range(5)}
    return g, area

def main():
    j = json.load(open(os.path.join(C.RES, 'p2_grading.json'), encoding='utf-8'))
    thr, lam = j['thresholds'], j['lambda_selected']
    fld = np.load(os.path.join(C.WORK, 'p2_fields.npz'))
    T = None
    # reconstruct terrain factor from stored slope/relief
    T = g03.terrain_factor(fld['slope'].astype('float32'), fld['relief'].astype('float32'))
    vidx = fld['val_idx']
    with rasterio.open(os.path.join(C.LBL_DIR, 'label_1001.tif')) as ds:
        t = ds.transform
    px = (abs(t.a) * 111320.0) * (abs(t.e) * 111320.0 * np.cos(np.deg2rad(23.0))) / 1e6

    sar = load('sar1_s2026'); opt = load('opt6_s2026')
    tags = ['early7_s2026_v3','early7_s2027_v3','early7_s2028_v3',
            'dual_cross_s2026_v3','dual_cross_s2027_v3','dual_cross_s2028_v3']
    zs = [load(t) for t in tags]
    for z in zs + [sar, opt]:
        assert np.array_equal(z['val_idx'], vidx), 'val_idx mismatch'
    ps = np.stack([z['probs'].astype('float32') for z in zs])
    ss = np.stack([z['std'].astype('float32') for z in zs])
    pm = ps.mean(0)
    sig = np.sqrt((ss ** 2 + (ps - pm) ** 2).mean(0))

    arms = {}
    arms['sar_only'] = dict(probs=sar['probs'].astype('float32'), std=sar['std'].astype('float32'))
    arms['optical_only'] = dict(probs=opt['probs'].astype('float32'), std=opt['std'].astype('float32'))
    arms['fusion'] = dict(probs=pm, std=sig)

    gs = {}
    out = {'thresholds': thr, 'lambda': lam, 'n_patches': int(len(vidx)), 'arms': {}}
    for k, a in arms.items():
        g, area = grade_stats(a['probs'], a['std'], T, thr, lam, px)
        gs[k] = g
        out['arms'][k] = dict(total_area_km2=round(sum(v for n, v in area.items() if n != 'none'), 2),
                              by_grade_km2={n: round(v, 2) for n, v in area.items()},
                              grade34_share_pct=round(100.0 * (area['strong'] + area['extremely strong']) / max(sum(v for n, v in area.items() if n != 'none'), 1e-9), 2))
    gf = gs['fusion']
    for k, g in gs.items():
        out['arms'][k]['flips_vs_fusion_pct'] = round(float((g != gf).mean() * 100), 2)
        out['arms'][k]['flips_vs_fusion_flood_pct'] = round(float(((g != gf) & (gf > 0)).sum() / max((gf > 0).sum(), 1) * 100), 2)
    out['interpretation'] = ('All three arms use the same thresholds and the same terrain factor; '
                             'only the probability field changes.  Fusion lowers grade flips against '
                             'the fused reference by construction and is compared here for area stability.')
    json.dump(out, open(os.path.join(C.RES, 'p2_fusion_variants.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
