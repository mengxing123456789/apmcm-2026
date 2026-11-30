# -*- coding: utf-8 -*-
"""Shared paths, data access, spatial block split and metrics for APMCM 2026 Problem A."""
import os, json, math, glob
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
CACHE = os.path.join(WORK, "cache")
RES = os.path.join(ROOT, "results")
FIG = os.path.join(ROOT, "figures")
PAPER = os.path.join(ROOT, "paper")
for _d in (WORK, RES, FIG, PAPER):
    os.makedirs(_d, exist_ok=True)

DATA = os.environ.get("APMCM_DATA", os.path.join(ROOT, "data"))
LBL_DIR = os.environ.get("APMCM_LBL", os.path.join(DATA, "label information"))
SAR_DIR = os.environ.get("APMCM_SAR", os.path.join(DATA, "post-disaster SAR images"))
OPT_DIR = os.environ.get("APMCM_OPT", os.path.join(DATA, "pre-disaster optical images"))

PUBLIC = os.environ.get("APMCM_PUBLIC", os.path.join(DATA, "public"))
AUX = os.environ.get("APMCM_AUX", os.path.join(DATA, "aux"))

def load_cache(mmap=True):
    mm = "r" if mmap else None
    sar = np.load(os.path.join(CACHE, "sar.npy"), mmap_mode=mm)
    opt = np.load(os.path.join(CACHE, "opt.npy"), mmap_mode=mm)
    lab = np.load(os.path.join(CACHE, "label.npy"), mmap_mode=mm)
    ids = np.load(os.path.join(CACHE, "ids.npy"))
    return sar, opt, lab, ids

def patch_centers():
    """Read each label GeoTIFF transform -> patch centre lon/lat (cached)."""
    fp = os.path.join(WORK, "patch_centers.npz")
    if os.path.exists(fp):
        z = np.load(fp)
        return z["lon"], z["lat"]
    lon = np.zeros(1000); lat = np.zeros(1000)
    for k in range(1000):
        f = os.path.join(LBL_DIR, f"label_{1001+k}.tif")
        import rasterio
        with rasterio.open(f) as ds:
            t = ds.transform
            lon[k] = t.c + 128 * t.a
            lat[k] = t.f + 128 * t.e
    np.savez(fp, lon=lon, lat=lat)
    return lon, lat

def spatial_blocks(n_clusters=10, seed=2026):
    """Agglomerative spatial block partition on patch centres (no labels used)."""
    fp = os.path.join(WORK, "spatial_blocks.npz")
    if os.path.exists(fp):
        z = np.load(fp)
        return z["block"], z["lon"], z["lat"]
    from sklearn.cluster import AgglomerativeClustering
    lon, lat = patch_centers()
    X = np.c_[lon * math.cos(math.radians(float(lat.mean()))), lat]
    Xs = (X - X.mean(0)) / X.std(0)
    ag = AgglomerativeClustering(n_clusters=n_clusters, linkage="ward")
    block = ag.fit_predict(Xs)
    np.savez(fp, block=block, lon=lon, lat=lat)
    return block, lon, lat

def split_train_val(n_val_blocks=2, seed=2026):
    """Hold out n_val_blocks entire spatial blocks as validation."""
    block, lon, lat = spatial_blocks()
    fp = os.path.join(WORK, "split.json")
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            return json.load(f)
    # deterministic: hold out the two blocks with largest distance from centroid
    cx, cy = lon.mean(), lat.mean()
    d = np.hypot((lon - cx) * math.cos(math.radians(cy)), lat - cy)
    order = np.argsort([d[block == b].mean() for b in range(block.max() + 1)])[::-1]
    val_blocks = sorted(order[:n_val_blocks].tolist())
    tr = np.where(~np.isin(block, val_blocks))[0].tolist()
    va = np.where(np.isin(block, val_blocks))[0].tolist()
    info = dict(val_blocks=val_blocks, train_idx=tr, val_idx=va,
                n_train=len(tr), n_val=len(va),
                block_sizes={int(b): int((block == b).sum()) for b in range(block.max() + 1)},
                method="AgglomerativeClustering(ward) on patch-centre lon/lat, 10 blocks, 2 held out")
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    return info

def make_inputs(sar, opt, idx, stats=None):
    """Build (sar_input, opt_input) float32 arrays for given indices."""
    s = np.asarray(sar[idx], dtype=np.float32) / 255.0
    o = np.asarray(opt[idx], dtype=np.float32) / 255.0  # (n,4,H,W) or (n,H,W,4)
    if o.ndim == 4:
        o = o.transpose(0, 2, 3, 1)
    b, g, r, nir = o[..., 0], o[..., 1], o[..., 2], o[..., 3]
    ndwi = (g - nir) / (g + nir + 1e-6)
    ndvi = (nir - r) / (nir + r + 1e-6)
    opt6 = np.stack([b, g, r, nir, ndwi, ndvi], axis=-1)
    if stats is None:
        stats = {}
        stats["sar_mean"] = float(s.mean()); stats["sar_std"] = float(s.std() + 1e-6)
        stats["opt_mean"] = opt6.reshape(-1, 6).mean(0).tolist()
        stats["opt_std"] = (opt6.reshape(-1, 6).std(0) + 1e-6).tolist()
    s = (s - stats["sar_mean"]) / stats["sar_std"]
    opt6 = (opt6 - np.array(stats["opt_mean"], np.float32)) / np.array(stats["opt_std"], np.float32)
    return s[..., None].astype(np.float32), opt6.astype(np.float32), stats

def make_early(sar, opt, idx, stats=None):
    s, o, st = make_inputs(sar, opt, idx, stats)
    x = np.concatenate([s, o], axis=-1)
    return x.astype(np.float32), st

def dihedral(x, y, k):
    """k in 0..7 dihedral transform applied identically to x and y (HWC / HW)."""
    if k & 1: x = x[:, ::-1]; y = y[:, ::-1]
    if k & 2: x = x[::-1, :]; y = y[::-1, :]
    if k & 4: x = np.transpose(x, (1, 0, 2)) if x.ndim == 3 else x.T
    if k & 4: y = np.transpose(y, (1, 0)) if y.ndim == 2 else y
    return np.ascontiguousarray(x), np.ascontiguousarray(y)

def metrics_binary(prob, y, thr=0.5):
    p = (prob >= thr)
    y = y.astype(bool)
    tp = int(np.logical_and(p, y).sum()); fp = int(np.logical_and(p, ~y).sum())
    fn = int(np.logical_and(~p, y).sum()); tn = int(np.logical_and(~p, ~y).sum())
    iou = tp / (tp + fp + fn + 1e-12)
    prec = tp / (tp + fp + 1e-12); rec = tp / (tp + fn + 1e-12)
    f1 = 2 * prec * rec / (prec + rec + 1e-12)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, iou=float(iou), precision=float(prec),
                recall=float(rec), f1=float(f1))

def aggregate_metrics(probs, labels, thr=0.5):
    """probs, labels: (N,H,W). Returns aggregate and per-image metrics."""
    probs = np.asarray(probs, np.float32); labels = np.asarray(labels, np.uint8)
    p = probs >= thr
    y = labels > 0
    tp = int(np.logical_and(p, y).sum()); fp = int(np.logical_and(p, ~y).sum())
    fn = int(np.logical_and(~p, y).sum())
    agg_iou = tp / (tp + fp + fn + 1e-12)
    prec = tp / (tp + fp + 1e-12); rec = tp / (tp + fn + 1e-12)
    f1 = 2 * prec * rec / (prec + rec + 1e-12)
    ious, f1s, area_true, area_pred, briers = [], [], [], [], []
    for k in range(len(probs)):
        m = metrics_binary(probs[k], labels[k], thr)
        ious.append(m["iou"]); f1s.append(m["f1"])
        area_true.append(float((labels[k] > 0).sum())); area_pred.append(float(p[k].sum()))
        briers.append(float(np.mean((probs[k] - labels[k]) ** 2)))
    area_true = np.array(area_true); area_pred = np.array(area_pred)
    rel_err = np.where(area_true > 0, (area_pred - area_true) / np.maximum(area_true, 1), np.nan)
    total_bias = float((area_pred.sum() - area_true.sum()) / max(area_true.sum(), 1))
    out = dict(agg_iou=float(agg_iou), mean_iou=float(np.mean(ious)),
               median_iou=float(np.median(ious)), f1=float(f1), precision=float(prec),
               recall=float(rec), mean_f1=float(np.mean(f1s)),
               area_rel_err_mean=float(np.nanmean(rel_err)),
               area_rel_err_median=float(np.nanmedian(rel_err)),
               area_rel_err_p25=float(np.nanpercentile(rel_err, 25)),
               area_rel_err_p75=float(np.nanpercentile(rel_err, 75)),
               area_rel_err_p90=float(np.nanpercentile(rel_err, 90)),
               total_bias=total_bias, brier=float(np.mean(briers)),
               area_true_total=float(area_true.sum()), area_pred_total=float(area_pred.sum()),
               n=len(probs))
    # positive-rate buckets
    pr = area_true / (probs.shape[1] * probs.shape[2])
    bins = [(0.0, 0.01), (0.01, 0.05), (0.05, 0.20), (0.20, 0.50), (0.50, 1.0)]
    bt = []
    for lo, hi in bins:
        m = (pr >= lo) & (pr < hi) if hi < 1 else (pr >= lo) & (pr <= hi)
        if m.sum() == 0: continue
        bt.append(dict(lo=lo, hi=hi, n=int(m.sum()), mean_iou=float(np.mean(np.array(ious)[m])),
                       mean_area_rel_err=float(np.nanmean(rel_err[m])),
                       median_area_rel_err=float(np.nanmedian(rel_err[m])),
                       total_bias=float((area_pred[m].sum() - area_true[m].sum()) / max(area_true[m].sum(), 1))))
    out["by_pos_rate"] = bt
    # tertiles of true area
    if np.sum(area_true > 0) >= 6:
        q = np.quantile(area_true[area_true > 0], [1/3, 2/3])
        tt = []
        for name, lo, hi in [("low", -1, q[0]), ("mid", q[0], q[1]), ("high", q[1], 1e18)]:
            m = (area_true > lo) & (area_true <= hi)
            if m.sum() == 0: continue
            tt.append(dict(tertile=name, n=int(m.sum()), mean_area_rel_err=float(np.nanmean(rel_err[m])),
                           total_bias=float((area_pred[m].sum() - area_true[m].sum()) / max(area_true[m].sum(), 1)),
                           mean_iou=float(np.mean(np.array(ious)[m]))))
        out["by_area_tertile"] = tt
    out["per_image"] = [dict(idx=int(i), iou=float(ious[i]), f1=float(f1s[i]),
                             area_true=float(area_true[i]), area_pred=float(area_pred[i]),
                             rel_err=float(rel_err[i]) if np.isfinite(rel_err[i]) else None)
                        for i in range(len(probs))]
    return out

def jsave(obj, name):
    fp = os.path.join(RES, name)
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return fp
