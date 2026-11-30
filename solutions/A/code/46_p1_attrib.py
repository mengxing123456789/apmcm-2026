# -*- coding: utf-8 -*-
"""Where does the area error come from, and what predicts it?

Two questions the bucket table cannot answer:

  1. Attribution.  The net area bias is a difference of two large numbers.  Report the
     two contributions separately (commission adds area, omission removes it) and their
     share of the net, per water-fraction bucket.  A pipeline that over-predicts by 3
     percent could be adding 40 and removing 37.
  2. Predictability.  If error were explained by how much water a patch holds, the water
     fraction would be the whole story.  Test shape instead: perimeter per unit area
     (fragmentation) against per-patch IoU, and the share of commission error that sits
     within two pixels of a true water boundary rather than in the interior.

Reads the adopted ensemble from members.ACTIVE, so a retrain updates it.
"""
import os, sys, json
import numpy as np
from scipy import ndimage
from scipy.stats import spearmanr
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
from members import ACTIVE

THR = 0.5
BUCKETS = [(0.0, 0.01), (0.01, 0.05), (0.05, 0.20), (0.20, 0.50), (0.50, 1.01)]


def load():
    probs, idx = [], None
    for tag in ACTIVE:
        z = np.load(os.path.join(C.WORK, f"p1_probs_{tag}.npz"))
        p = z["probs"].astype(np.float32)
        if idx is None:
            idx = z["val_idx"]
        elif not np.array_equal(idx, z["val_idx"]):
            raise SystemExit(f"val_idx mismatch at {tag}")
        probs.append(p)
    return np.mean(probs, 0), idx


def perimeter(m):
    """Boundary length in pixels: pixels that have at least one 4-neighbour outside."""
    er = ndimage.binary_erosion(m, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]),
                                border_value=0)
    return int((m & ~er).sum())


def main():
    probs, idx = load()
    _, _, lab, _ = C.load_cache(False)
    y = np.asarray(lab[idx]).astype(bool)
    mask = probs >= THR
    n = y.shape[0]

    # ---- 1. attribution -----------------------------------------------------
    per = []
    for k in range(n):
        t = int(y[k].sum()); m_ = mask[k]
        fp = int((m_ & ~y[k]).sum()); fn = int((~m_ & y[k]).sum())
        per.append(dict(i=k, true=t, fp=fp, fn=fn, pred=int(m_.sum())))

    def agg(rows):
        T = sum(r["true"] for r in rows) or 1
        FP = sum(r["fp"] for r in rows); FN = sum(r["fn"] for r in rows)
        return dict(n=len(rows), true=T, fp=FP, fn=FN,
                    commission_pct=100.0 * FP / T, omission_pct=100.0 * FN / T,
                    net_pct=100.0 * (FP - FN) / T,
                    commission_share_of_gross=100.0 * FP / max(1, FP + FN))

    buckets = []
    rate = y.reshape(n, -1).mean(axis=1)
    for lo, hi in BUCKETS:
        sel = [r for r, rr in zip(per, rate) if lo <= rr < hi]
        if sel:
            b = agg(sel); b.update(lo=lo, hi=hi); buckets.append(b)
    total = agg(per)

    # ---- 2. predictability --------------------------------------------------
    iou, frag, per_px, comps, are = [], [], [], [], []
    for k, r in enumerate(per):
        m_ = mask[k].astype(np.uint8); t_ = y[k].astype(np.uint8)
        inter = int((m_ & t_).sum()); union = int((m_ | t_).sum())
        iou.append(inter / union if union else 1.0)
        P = perimeter(m_)
        A = max(1, int(m_.sum()))
        frag.append(P / np.sqrt(A))
        per_px.append(P)
        comps.append(ndimage.label(m_)[1])
        are.append(abs(r["pred"] - r["true"]) / r["true"] if r["true"] else np.nan)

    def rho(a, b, label):
        a = np.asarray(a, float); b = np.asarray(b, float)
        ok = np.isfinite(a) & np.isfinite(b)
        r, p = spearmanr(a[ok], b[ok])
        return dict(pair=label, rho=round(float(r), 4), p=float(f"{p:.3g}"), n=int(ok.sum()))

    corr = [rho(frag, iou, "fragmentation vs per-patch IoU"),
            rho(frag, are, "fragmentation vs |relative area error|"),
            rho(per_px, are, "perimeter (px) vs |relative area error|"),
            rho(comps, iou, "component count vs per-patch IoU"),
            rho(rate, iou, "water fraction vs per-patch IoU")]

    # boundary-localisation of commission error
    near_fp = fp_all = 0
    near_fn = fn_all = 0
    for k in range(n):
        t_ = y[k]
        if not t_.any():
            continue
        band = ndimage.binary_dilation(t_, iterations=2) & ~ndimage.binary_erosion(t_, iterations=2)
        fp = mask[k] & ~t_
        fn = ~mask[k] & t_
        fp_all += int(fp.sum()); near_fp += int((fp & band).sum())
        fn_all += int(fn.sum()); near_fn += int((fn & band).sum())
    edge = dict(fp_total=fp_all, fp_within_2px=near_fp,
                fp_within_2px_pct=round(100.0 * near_fp / max(1, fp_all), 1),
                fn_total=fn_all, fn_within_2px=near_fn,
                fn_within_2px_pct=round(100.0 * near_fn / max(1, fn_all), 1),
                band_note="band = true-water boundary dilate(2) minus erode(2)")

    # ---- 3. attribution by land-cover class (same rule as 23_landcover.py) ----
    sar, opt, _, _ = C.load_cache(False)
    # the cache is channels-first: (n, 4, 256, 256) in B, G, R, NIR order.
    O = np.asarray(opt[idx]).astype(np.float32) / 255.0
    blue, g, r, nir = O[:, 0], O[:, 1], O[:, 2], O[:, 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        ndwi = np.where((g + nir) > 1e-6, (g - nir) / (g + nir), 0.0).reshape(n, -1).mean(1)
        ndvi = np.where((nir + r) > 1e-6, (nir - r) / (nir + r), 0.0).reshape(n, -1).mean(1)
    cls = np.where(ndwi > 0.0, "water", np.where(ndvi > 0.30, "vegetation", "built_bare"))
    by_cls = []
    for name in ("water", "vegetation", "built_bare"):
        sel = [k for k in range(n) if cls[k] == name]
        if not sel:
            continue
        rows = [per[k] for k in sel]
        b = agg(rows)
        b["cls"] = name
        b["omission_share_of_gross"] = 100.0 * b["fn"] / max(1, b["fp"] + b["fn"])
        by_cls.append(b)
    cls_tot = dict(fp=sum(b["fp"] for b in by_cls), fn=sum(b["fn"] for b in by_cls))
    for b in by_cls:
        b["share_of_all_fp_pct"] = round(100.0 * b["fp"] / max(1, cls_tot["fp"]), 1)
        b["share_of_all_fn_pct"] = round(100.0 * b["fn"] / max(1, cls_tot["fn"]), 1)

    out = dict(threshold=THR, members=list(ACTIVE), n_val=n, by_class=by_cls,
               total=total, buckets=buckets, correlations=corr, boundary=edge)
    C.jsave(out, "p1_attrib.json")
    print(json.dumps(dict(total=total, edge=edge), ensure_ascii=False, indent=1))
    for b in buckets:
        print(f"  {b['lo']:.2f}-{b['hi']:.2f} n={b['n']:3d} comm {b['commission_pct']:7.1f}% "
              f"omis {b['omission_pct']:7.1f}% net {b['net_pct']:+7.1f}% "
              f"comm_share {b['commission_share_of_gross']:.1f}%")
    for c in corr:
        print(f"  {c['pair']:<45} rho {c['rho']:+.4f} p={c['p']} n={c['n']}")
    for b in by_cls:
        print(f"  {b['cls']:<11} n={b['n']:3d} comm {b['commission_pct']:7.1f}% omis {b['omission_pct']:7.1f}% "
              f"net {b['net_pct']:+7.1f}%  share FP {b['share_of_all_fp_pct']:5.1f}%  share FN {b['share_of_all_fn_pct']:5.1f}%")


if __name__ == "__main__":
    main()
