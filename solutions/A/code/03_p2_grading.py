# -*- coding: utf-8 -*-
"""P2: cost-sensitive optimal four-level inundation grading with uncertainty weighting.

Score  S = p * (0.4 + 0.6 T) * exp(-lambda * sigma)
Thresholds are chosen by dynamic programming minimizing an asymmetric cost matrix
(under-estimating a severe level is penalised; extremely-strong -> general costs
4x the reverse direction). 100 Monte-Carlo runs propagate probability, terrain
and threshold uncertainty.
"""
import os, sys, json, time, argparse
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from scipy import ndimage as ndi
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)
WORK, RES, FIG = common.WORK, common.RES, common.FIG
IDS = np.load(os.path.join(common.CACHE, "ids.npy"))
LBL0 = os.path.join(common.LBL_DIR, "label_1001.tif")
with rasterio.open(LBL0) as ds:
    T0 = ds.transform
PX_DEG = abs(T0.a)
_DEM_PATH = os.path.join(WORK, "dem_mosaic_3as.tif")
if not os.path.exists(_DEM_PATH):
    sys.exit("missing work/dem_mosaic_3as.tif: run code/00e_fetch_dem.py once, then "
             "code/00c_build_dem.py --region training --dem data/aux/dem_tiles")
DEM = rasterio.open(_DEM_PATH)
DEM_ARR = DEM.read(1); DEM_NODATA = -32767.0

def patch_table():
    fp = os.path.join(WORK, "patch_bbox.npz")
    if os.path.exists(fp):
        z = np.load(fp); return z["left"], z["top"], z["a"], z["e"]
    left = np.zeros(1000); top = np.zeros(1000); a = np.zeros(1000); e = np.zeros(1000)
    for k in range(1000):
        with rasterio.open(os.path.join(common.LBL_DIR, f"label_{1001+k}.tif")) as ds:
            t = ds.transform
            left[k], top[k], a[k], e[k] = t.c, t.f, t.a, t.e
    np.savez(fp, left=left, top=top, a=a, e=e)
    return left, top, a, e

LEFT, TOP, AA, EE = patch_table()

def dem_features(i):
    left, top, a, e = LEFT[i], TOP[i], AA[i], EE[i]
    right, bottom = left + 256 * a, top + 256 * e
    win = from_bounds(left, bottom, right, top, DEM.transform)
    h = max(2, int(round(win.height))); w = max(2, int(round(win.width)))
    sub = DEM.read(1, window=win, out_shape=(h, w), boundless=True, fill_value=DEM_NODATA,
                   resampling=rasterio.enums.Resampling.bilinear).astype(np.float32)
    sub[sub <= DEM_NODATA + 1] = np.nan
    if np.all(np.isnan(sub)):
        return np.zeros((256, 256), np.float32), np.zeros((256, 256), np.float32)
    if np.any(np.isnan(sub)):
        sub = np.where(np.isnan(sub), np.nanmedian(sub), sub)
    lat = (top + bottom) / 2
    dy = abs(e) * 111320.0; dx = abs(a) * 111320.0 * np.cos(np.deg2rad(lat))
    gy, gx = np.gradient(sub, dy, dx)
    slope = np.rad2deg(np.arctan(np.hypot(gx, gy)))
    k = max(3, int(round(600.0 / max(dx, dy))));  k += (k % 2 == 0)
    relief = sub - ndi.minimum_filter(sub, size=k, mode="nearest")
    s2 = ndi.zoom(slope, (256 / slope.shape[0], 256 / slope.shape[1]), order=1)[:256, :256]
    r2 = ndi.zoom(relief, (256 / relief.shape[0], 256 / relief.shape[1]), order=1)[:256, :256]
    return s2.astype(np.float32), r2.astype(np.float32)

def terrain_factor(slope, relief):
    Ts = 1 / (1 + np.exp(np.clip((slope - 6.0) / 2.5, -50, 50)))
    Th = 1 / (1 + np.exp(np.clip((relief - 4.0) / 2.0, -50, 50)))
    return (Ts * Th).astype(np.float32)

def grade_of(S, thr):
    g = np.zeros_like(S, np.int8)
    g[S >= thr[0]] = 1; g[S >= thr[1]] = 2; g[S >= thr[2]] = 3; g[S >= thr[3]] = 4
    return g

def cost_matrix():
    # C[assigned, reference]; under-estimation weights grow with severity
    w_under = np.array([0.0, 1.0, 1.5, 4.0])
    C = np.zeros((4, 4))
    for a in range(4):
        for k in range(4):
            d = abs(a - k)
            C[a, k] = d * d * (w_under[k] if a < k else 1.0)
    return C

def dp_thresholds(S, ref_grade, bins=800):
    """Minimise sum C[assigned(bin), ref] over a monotone 4-segment partition of the flood domain."""
    mask = (S >= 0.5) & (ref_grade >= 1)
    edges = np.linspace(0.5, 1.0, bins + 1)
    idx = np.clip(np.digitize(S[mask], edges) - 1, 0, bins - 1)
    rg = ref_grade[mask]
    cnt = np.zeros((bins, 4))
    for k in range(4):
        m = rg == (k + 1)
        cnt[:, k] = np.bincount(idx[m], minlength=bins)
    C = cost_matrix()
    # cost per bin if assigned grade g
    wc = cnt @ C.T   # (bins,4): cost of assigning each bin to grade g
    pref = np.vstack([np.zeros((1, 4)), np.cumsum(wc, axis=0)])  # (bins+1,4)
    INF = 1e18
    dp = np.full((5, bins + 1), INF); back = np.zeros((5, bins + 1), int)
    dp[0, 0] = 0
    for j in range(1, 5):
        g = j - 1
        for b in range(1, bins + 1):
            vals = dp[j - 1, :b] + (pref[b, g] - pref[:b, g])
            a = int(np.argmin(vals)); dp[j, b] = vals[a]; back[j, b] = a
    cuts = [bins]
    b = bins
    for j in range(4, 0, -1):
        b = back[j, b]; cuts.append(b)
    cuts = sorted(cuts)[:-1] if len(cuts) > 4 else sorted(cuts)
    # cuts are boundaries in bin index for grades 1..4 (3 internal cuts)
    cuts = [c for c in cuts if 0 < c < bins][:3]
    while len(cuts) < 3:
        cuts.append(bins - 1)
    thr = [0.5] + [float(edges[c]) for c in sorted(cuts)]
    for i in range(1, 4):
        thr[i] = max(thr[i], thr[i - 1] + 1e-4)
    return thr, float(dp[4, bins])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", default="early7_s2026_v3,early7_s2027_v3,early7_s2028_v3,dual_cross_s2026_v3,dual_cross_s2027_v3,dual_cross_s2028_v3")
    ap.add_argument("--mc", type=int, default=100)
    args = ap.parse_args()
    t0 = time.time()
    tags = args.tags.split(",")
    files = [os.path.join(WORK, f"p1_probs_{t}.npz") for t in tags]
    for f in files:
        if not os.path.exists(f): raise SystemExit(f"missing {f}")
    zs = [np.load(f) for f in files]
    vidx = zs[0]["val_idx"]
    for z in zs[1:]: assert np.array_equal(z["val_idx"], vidx)
    p_seeds = np.stack([z["probs"].astype(np.float32) for z in zs])          # (S,N,H,W)
    s_seeds = np.stack([z["std"].astype(np.float32) for z in zs])
    p_mean = p_seeds.mean(0)
    sigma = np.sqrt((s_seeds ** 2 + (p_seeds - p_mean) ** 2).mean(0))
    print("[p2] probs", p_mean.shape, "sigma mean", float(sigma.mean()), flush=True)

    slope = np.zeros_like(p_mean); relief = np.zeros_like(p_mean)
    for k, i in enumerate(vidx):
        slope[k], relief[k] = dem_features(int(i))
        if k % 40 == 0: print("  dem", k, round(time.time() - t0, 1), flush=True)
    T = terrain_factor(slope, relief)
    y = np.asarray(np.load(os.path.join(common.CACHE, "label.npy"))[vidx], np.uint8)

    # lambda selection on validation IoU at 0.5
    lam_rows = []
    best = (-1, 0.0)
    for lam in [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0]:
        S = p_mean * (0.4 + 0.6 * T) * np.exp(-lam * sigma)
        m = common.metrics_binary(S, y, 0.5)
        lam_rows.append(dict(lam=lam, iou=m["iou"], f1=m["f1"], precision=m["precision"], recall=m["recall"]))
        if m["iou"] > best[0]: best = (m["iou"], lam)
    # accuracy-constrained risk aversion: largest lambda whose validation IoU is
    # within 0.025 of the lambda=0 optimum.  An unconstrained IoU rule always
    # returns zero and would make the uncertainty term decorative.
    tol = 0.025
    cands = [r for r in lam_rows if r["iou"] >= best[0] - tol]
    lam = max(cands, key=lambda r: r["lam"])["lam"]
    S = p_mean * (0.4 + 0.6 * T) * np.exp(-lam * sigma)
    S_ref = p_mean * (0.4 + 0.6 * T)
    print("[p2] lambda", lam, "iou", best[0], flush=True)

    # reference pseudo-grades from full-information score
    cand = S_ref >= 0.5
    q = np.percentile(S_ref[cand], [50, 75, 90])
    ref = np.zeros_like(S_ref, np.int8)
    ref[cand] = 1
    ref[S_ref >= q[0]] = 2; ref[S_ref >= q[1]] = 3; ref[S_ref >= q[2]] = 4
    thr, dpcost = dp_thresholds(S, ref)
    thr_q = [0.5] + [float(x) for x in q]
    print("[p2] thresholds DP", thr, "quantile", thr_q, flush=True)
    g0 = grade_of(S, thr)
    gq = grade_of(S, thr_q)

    names = ["none", "general", "relatively strong", "strong", "extremely strong"]
    px = (PX_DEG * 111320.0) * (PX_DEG * 111320.0 * np.cos(np.deg2rad(23.0))) / 1e6  # km2 per pixel
    area = {names[g]: float((g0 == g).sum() * px) for g in range(5)}
    area_q = {names[g]: float((gq == g).sum() * px) for g in range(5)}
    flip_dp = float((g0 != gq).mean())

    # Monte Carlo
    rng = np.random.default_rng(20261126)
    flip = np.zeros_like(g0, np.int16)
    areas = {n: [] for n in names}
    for it in range(args.mc):
        p2 = np.clip(p_mean + rng.normal(0, 1, p_mean.shape).astype(np.float32) * sigma, 0, 1)
        sl2 = slope * (1 + rng.normal(0, 0.15)); re2 = relief * (1 + rng.normal(0, 0.15))
        T2 = terrain_factor(np.clip(sl2, 0, None), np.clip(re2, 0, None))
        S2 = p2 * (0.4 + 0.6 * T2) * np.exp(-lam * sigma)
        th2 = sorted(np.clip([t * (1 + rng.normal(0, 0.05)) for t in thr], 0.02, 0.995))
        g2 = grade_of(S2, th2)
        flip += (g2 != g0)
        for gi, n in enumerate(names):
            areas[n].append(float((g2 == gi).sum() * px))
        if it % 20 == 0: print("  mc", it, round(time.time() - t0, 1), flush=True)
    flip_rate = flip / args.mc
    stat = {}
    for n in names:
        a = np.array(areas[n])
        stat[n] = dict(mean=float(a.mean()), std=float(a.std()),
                       cv=float(a.std() / a.mean()) if a.mean() > 1e-9 else None,
                       p05=float(np.percentile(a, 5)), p95=float(np.percentile(a, 95)),
                       p_disappear=float((a < 0.01).mean()), base=float(area[n]))
    flood = g0 > 0
    out = dict(tags=tags, n_patches=int(len(vidx)), mc=args.mc, lambda_selected=lam,
               lambda_rule="largest lambda with validation IoU within 0.025 of the lambda=0 optimum",
               lambda_grid=lam_rows, thresholds=thr, thresholds_quantile=thr_q,
               dp_cost=dpcost, cost_matrix=cost_matrix().tolist(),
               cost_note="C[a,k]=|a-k|^2*w, w_under=[0,1,1.5,4]; C[general,extremely strong]=36 vs C[extremely strong,general]=9 (4x)",
               area_km2=area, area_quantile_km2=area_q, dp_vs_quantile_flip=flip_dp,
               mean_flip_all=float(flip_rate.mean()),
               mean_flip_flood=float(flip_rate[flood].mean()) if flood.any() else None,
               flip_by_grade={names[g]: (float(flip_rate[g0 == g].mean()) if (g0 == g).any() else None) for g in range(5)},
               area_mc=stat,
               terrain=dict(slope_mean=float(slope[flood].mean()), slope_p90=float(np.percentile(slope[flood], 90)),
                            relief_mean=float(relief[flood].mean()), T_mean=float(T[flood].mean())),
               sigma_stats=dict(mean=float(sigma.mean()), p90=float(np.percentile(sigma, 90)), max=float(sigma.max())),
               elapsed_s=round(time.time() - t0, 1))
    common.jsave(out, "p2_grading.json")
    np.savez_compressed(os.path.join(WORK, "p2_fields.npz"), S=S.astype(np.float16), sigma=sigma.astype(np.float16),
                        grade=g0, slope=slope.astype(np.float16), relief=relief.astype(np.float16),
                        val_idx=vidx)
    print(json.dumps({k: out[k] for k in ("thresholds", "area_km2", "mean_flip_all", "mean_flip_flood",
                                          "lambda_selected")}, ensure_ascii=False, indent=2), flush=True)

if __name__ == "__main__":
    main()
