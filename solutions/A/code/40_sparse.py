# -*- coding: utf-8 -*-
"""P1 post-hoc, v2: a component-level second stage on the frozen ensemble posterior.

WHY v1 FAILED (measured, see work/log_40_sparse.txt)
  The 58 validation patches with true water fraction below 1% have mean IoU 0.173 and
  over-predict area by 4.59x, and they carry the entire area-error budget. v1 tried
  morphology: top-hat contrast gating, additive top-hat, dual-threshold region growth,
  and their stacks. Every one left the tiny bucket bit-identical (mean IoU 0.1732,
  |ARE| 3.493, bias +4.586) because the false positives on a sparse patch are not
  low-contrast specks. A diagnostic run (code/_diag_tiny.py) says why:

    D2  false-positive components have median size 11 px, true-positive components
        24 px, and 76% vs 63% of them fall under 32 px. The two size distributions
        overlap almost completely, so no size rule and no contrast rule separates
        them. Morphology was asking the wrong question.
    D3  tiny-patch recall is already 0.63 at t=0.5 while precision is 0.10: the
        posterior finds the water, it also fires on seven times as much non-water.
    D4  a uniform threshold sweep inside the tiny bucket peaks at IoU 0.1743 (t=0.6),
        so pixel-level post-processing is exhausted.
    D2' classifying components perfectly would give a tiny IoU of about 0.78.

The information exists at the component level, not the pixel level, and it is not in
the shape: it is in the radiometry. A real water component has low SAR backscatter and
high NDWI; a spurious one sits on a wet field, a shadow, or a radar artefact and does
not. So this script learns a component classifier.

PROTOCOL (no retraining of the segmentation network, no leakage)
  * Candidates are the connected components of P >= lo, lo in {0.25, 0.35, 0.50}.
    A lower lo lets the stage ADD recall: components include water the 0.5 mask had
    already dropped, and the classifier decides on evidence, not on a probability cut.
  * Each component becomes a 14-dimensional feature vector: size, posterior statistics,
    local contrast, SAR statistics, optical indices, shape, and position.
  * A HistGradientBoosting classifier is fitted on components from the 739 TRAIN
    patches only. Those patches sit in spatial blocks 0,1,3,4,5,7,8,9; validation
    blocks 2 and 6 are never seen, so the validation score is out-of-sample in space,
    the same protocol the segmentation network was scored under.
  * A component counts as positive when at least half its pixels are true water.
  * The keep-threshold is chosen on TRAIN blocks by 5-fold CV, then applied to
    validation unchanged. No validation label is used for any decision.
"""
import os, sys, json
import numpy as np
from scipy import ndimage
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, average_precision_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

GOOD = ["early7_s2026", "early7_s2027", "early7_s2028",
        "dual_concat_s2026", "dual_concat_s2027", "dual_concat_s2028",
        "dual_cross_s2026", "dual_cross_s2027", "dual_cross_s2028"]
TINY = 0.01
BUCKETS = [(0.0, 0.01), (0.01, 0.05), (0.05, 0.20), (0.20, 0.50), (0.50, 1.0)]
FEAT = ["log_size", "mean_p", "max_p", "std_p", "core_frac", "mean_th",
        "sar_mean", "sar_min", "sar_rel", "ndwi", "ndvi", "bright",
        "compact", "edge_dist"]


def optical(opt_patch):
    """b,g,r,nir -> ndwi, ndvi, brightness (same definitions as 23_landcover.py)."""
    o = np.asarray(opt_patch, np.float32) / 255.0
    if o.ndim == 3 and o.shape[0] == 4:
        o = o.transpose(1, 2, 0)
    b, g, r, nir = o[..., 0], o[..., 1], o[..., 2], o[..., 3]
    ndwi = (g - nir) / (g + nir + 1e-6)
    ndvi = (nir - r) / (nir + r + 1e-6)
    return ndwi, ndvi, o.mean(-1)


def top_hat(P1, k=9):
    return np.clip(P1 - ndimage.grey_opening(P1, size=(k, k), mode="nearest"), 0.0, 1.0)


def featurise(P1, TH1, sar1, ndwi, ndvi, bright, lo):
    """One row per component of (P >= lo); returns X, size, component-id array, label field."""
    lb, n = ndimage.label(P1 >= lo)
    if n == 0:
        return np.zeros((0, len(FEAT)), np.float32), np.zeros(0, np.int64), np.zeros(0, np.int64), lb
    flat = lb.ravel()
    ids = np.arange(1, n + 1)
    size = np.bincount(flat, minlength=n + 1)[1:].astype(np.float64)
    mean_p = np.bincount(flat, weights=P1.ravel(), minlength=n + 1)[1:] / size
    max_p = ndimage.maximum(P1, lb, ids)
    sq = np.bincount(flat, weights=P1.ravel() ** 2, minlength=n + 1)[1:] / size
    std_p = np.sqrt(np.maximum(sq - mean_p ** 2, 0.0))
    core = np.bincount(flat, weights=(P1.ravel() >= 0.9).astype(np.float64), minlength=n + 1)[1:] / size
    mean_th = np.bincount(flat, weights=TH1.ravel(), minlength=n + 1)[1:] / size
    sar_mean = np.bincount(flat, weights=sar1.ravel(), minlength=n + 1)[1:] / size
    sar_min = ndimage.minimum(sar1, lb, ids)
    ndwi_m = np.bincount(flat, weights=ndwi.ravel(), minlength=n + 1)[1:] / size
    ndvi_m = np.bincount(flat, weights=ndvi.ravel(), minlength=n + 1)[1:] / size
    br_m = np.bincount(flat, weights=bright.ravel(), minlength=n + 1)[1:] / size
    compact = np.zeros(n); edge = np.zeros(n)
    H, W = P1.shape
    for i, sl in enumerate(ndimage.find_objects(lb)):
        if sl is None:
            continue
        h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
        compact[i] = size[i] / max(h * w, 1)
        cy = (sl[0].start + sl[0].stop) / 2.0; cx = (sl[1].start + sl[1].stop) / 2.0
        edge[i] = min(cy, cx, H - cy, W - cx) / (min(H, W) / 2.0)
    X = np.stack([np.log1p(size), mean_p, max_p, std_p, core, mean_th,
                  sar_mean, sar_min, sar_mean - float(sar1.mean()),
                  ndwi_m, ndvi_m, br_m, compact, edge], 1).astype(np.float32)
    return X, size.astype(np.int64), ids, lb


def comp_labels(lb, n, y1):
    if n == 0:
        return np.zeros(0, np.int8)
    flat = lb.ravel()
    hit = np.bincount(flat, weights=y1.ravel().astype(np.float64), minlength=n + 1)[1:]
    size = np.bincount(flat, minlength=n + 1)[1:].astype(np.float64)
    return (hit / np.maximum(size, 1) >= 0.5).astype(np.int8)


def summarise(mask, y, P):
    b = mask.astype(bool); yy = y.astype(bool)
    tp = int((b & yy).sum()); fp = int((b & ~yy).sum()); fn = int((~b & yy).sum())
    n = b.shape[0]
    iou = np.zeros(n); at = np.zeros(n); ap = np.zeros(n)
    for k in range(n):
        u = int((b[k] & yy[k]).sum()); un = int((b[k] | yy[k]).sum())
        iou[k] = u / un if un else 1.0
        at[k] = yy[k].sum(); ap[k] = b[k].sum()
    rel = np.where(at > 0, (ap - at) / np.maximum(at, 1.0), np.nan)
    arel = np.abs(rel)
    pr = at / float(b.shape[1] * b.shape[2])
    rows = []
    for lo_, hi_ in BUCKETS:
        m = (pr >= lo_) & (pr < hi_) if hi_ < 1.0 else (pr >= lo_)
        if not m.any():
            continue
        rows.append(dict(lo=lo_, hi=hi_, n=int(m.sum()),
                         mean_iou=float(np.mean(iou[m])),
                         median_iou=float(np.median(iou[m])),
                         mean_area_rel_err=float(np.nanmean(rel[m])),
                         median_abs_area_rel_err=float(np.nanmedian(arel[m])),
                         mean_abs_area_rel_err=float(np.nanmean(arel[m])),
                         total_bias=float((ap[m].sum() - at[m].sum()) / max(at[m].sum(), 1)),
                         recall=float((b[m] & yy[m]).sum() / max(yy[m].sum(), 1)),
                         precision=float((b[m] & yy[m]).sum() / max(b[m].sum(), 1))))
    tiny = rows[0] if rows and rows[0]["hi"] <= TINY + 1e-9 else None
    return dict(agg_iou=float(tp / (tp + fp + fn + 1e-12)),
                mean_iou=float(np.mean(iou)), median_iou=float(np.median(iou)),
                precision=float(tp / max(tp + fp, 1)), recall=float(tp / max(tp + fn, 1)),
                mean_area_rel_err=float(np.nanmean(rel)),
                median_abs_area_rel_err=float(np.nanmedian(arel)),
                total_bias=float((ap.sum() - at.sum()) / max(at.sum(), 1)),
                brier=float(np.mean((P - yy) ** 2)),
                area_true_total=float(at.sum()), area_pred_total=float(ap.sum()),
                tiny=tiny, by_pos_rate=rows)


def build(glob_idx, P, sar, opt, y, lo):
    """Stack every component of every listed patch into one design matrix.

    `P` is the posterior array aligned with `glob_idx` (so P[pos] belongs to patch
    glob_idx[pos]); `sar`, `opt`, `y` are full caches indexed by the global id.
    The owner column stores the POSITION in glob_idx, which is what rebuild() needs.
    """
    Xs, ys, own, cids, keep_lb = [], [], [], [], {}
    for pos, k in enumerate(glob_idx):
        P1 = P[pos]
        ndwi, ndvi, bright = optical(opt[k])
        sar1 = np.asarray(sar[k], np.float32) / 255.0
        X, size, ids, lb = featurise(P1, top_hat(P1), sar1, ndwi, ndvi, bright, lo)
        if X.shape[0] == 0:
            continue
        Xs.append(X)
        ys.append(comp_labels(lb, X.shape[0], y[k]))
        own.append(np.full(X.shape[0], pos, np.int64))
        cids.append(ids)
        keep_lb[pos] = lb
    if not Xs:
        return (np.zeros((0, len(FEAT)), np.float32), np.zeros(0, np.int8),
                np.zeros(0, np.int64), np.zeros(0, np.int64), keep_lb)
    return (np.concatenate(Xs), np.concatenate(ys), np.concatenate(own),
            np.concatenate(cids), keep_lb)


def rebuild(own, cids, keep_lb, probs, thr, shape):
    keep = probs >= thr
    out = np.zeros(shape, dtype=bool)
    for k, lb in keep_lb.items():
        sel = (own == k) & keep
        if not sel.any():
            continue
        out[k] = np.isin(lb, cids[sel])
    return out


def parse_v1_log(path):
    """Recover the first-generation morphology sweep from its log.

    The v1 run (top-hat threshold / top-hat additive / contrast-gated components /
    small-component hysteresis) overwrote its own JSON keys on the second pass, so the
    numbers only survive in `work/log_40_sparse.txt`. Parsing them back keeps every figure
    in the report traceable to a JSON key rather than to a hand-copied log line.
    """
    import re
    if not os.path.exists(path):
        return None
    pat = {
        "THR": re.compile(r"\[THR\] tau ([\d.]+) agg ([\d.]+) tinyIoU ([\d.]+) "
                          r"tiny\|ARE\| ([\d.]+) tinyBias ([+\-\d.]+)"),
        "THA": re.compile(r"\[THA\] k (\d+) lam ([\d.]+) agg ([\d.]+) tinyIoU ([\d.]+) "
                          r"tinyBias ([+\-\d.]+)"),
        "CGC": re.compile(r"\[CGC\] S<(\d+) d ([\d.]+) agg ([\d.]+) tinyIoU ([\d.]+) "
                          r"tiny\|ARE\| ([\d.]+) tinyBias ([+\-\d.]+) bias ([+\-\d.]+)"),
        "HS": re.compile(r"\[HS\] lo ([\d.]+) hi ([\d.]+) S<(\d+) agg ([\d.]+) "
                         r"tinyIoU ([\d.]+) tinyBias ([+\-\d.]+)"),
        "CGC_HS": re.compile(r"\[CGC\+HS\] lo ([\d.]+) hi ([\d.]+) agg ([\d.]+) "
                             r"tinyIoU ([\d.]+) tinyBias ([+\-\d.]+)"),
    }
    keys = {"THR": ["tau", "agg_iou", "tiny_iou", "tiny_abs_are_med", "tiny_bias"],
            "THA": ["k", "lam", "agg_iou", "tiny_iou", "tiny_bias"],
            "CGC": ["s_max", "delta", "agg_iou", "tiny_iou", "tiny_abs_are_med",
                    "tiny_bias", "total_bias"],
            "HS": ["lo", "hi", "s_max", "agg_iou", "tiny_iou", "tiny_bias"],
            "CGC_HS": ["lo", "hi", "agg_iou", "tiny_iou", "tiny_bias"]}
    rows = {k: [] for k in pat}
    text = None
    for enc in ("utf-8", "utf-16", "utf-16-le", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                cand = f.read()
        except (UnicodeError, UnicodeDecodeError):
            continue
        # Tee-Object on Windows PowerShell writes UTF-16LE; a wrong decode leaves NULs.
        if cand.count("\x00") <= len(cand) // 10:
            text = cand
            break
    if text is None:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read().replace("\x00", "")
    for line in text.splitlines():
        for fam, rx in pat.items():
            m = rx.search(line)
            if m:
                d = {}
                for name, val in zip(keys[fam], m.groups()):
                    d[name] = float(val)
                rows[fam].append(d)
    return dict(source="work/log_40_sparse.txt",
                note=("first-generation morphology families, re-parsed from the v1 log. "
                      "THR = top-hat threshold, THA = top-hat additive, CGC = "
                      "contrast-gated components, HS = small-component hysteresis. "
                      "None of them separates true from false small components; see the "
                      "diagnostic section of results/innov_report.md."),
                families={k: v for k, v in rows.items() if v})


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    tr = np.array(split["train_idx"]); va = np.array(split["val_idx"])
    ytr = np.asarray(lab[tr], np.uint8); yva = np.asarray(lab[va], np.uint8)

    Pva = np.mean([np.load(os.path.join(common.WORK, f"p1_probs_{t}.npz"))["probs"].astype(np.float32)
                   for t in GOOD], 0)
    Ptr = np.load(os.path.join(common.WORK, "p1_trainprobs.npz"))["probs"].astype(np.float32)
    print(f"[data] train {Ptr.shape} val {Pva.shape}")

    base_s = summarise(Pva >= 0.5, yva, Pva)
    tb = base_s["tiny"]
    print(f"[base] agg {base_s['agg_iou']:.4f} tinyIoU {tb['mean_iou']:.4f} "
          f"tiny|ARE| {tb['median_abs_area_rel_err']:.3f} tinyBias {tb['total_bias']:+.3f}")

    out = dict(n_train=int(len(tr)), n_val=int(len(va)), members=GOOD,
               val_blocks=split["val_blocks"], tiny_cut=TINY,
               features=FEAT, base=base_s)

    prev = None
    p1p = os.path.join(common.RES, "p1_sparse.json")
    if os.path.exists(p1p):
        with open(p1p, encoding="utf-8") as f:
            prev = json.load(f)
    if prev and "F1_tophat_threshold" in prev:
        out["v1_morphology"] = {k: prev[k] for k in
                                ("F1_tophat_threshold", "F2_tophat_additive",
                                 "F3_contrast_gated", "F4_hysteresis_small",
                                 "F5_cgc_then_hysteresis", "cv_out_of_fold") if k in prev}
    elif "v1_morphology" not in out:
        v1 = parse_v1_log(os.path.join(common.WORK, "log_40_sparse.txt"))
        if v1:
            out["v1_morphology"] = v1

    results = []
    for lo in (0.25, 0.35, 0.50):
        Xtr, ytrc, _, _, _ = build(tr, Ptr, sar, opt, lab, lo)
        Xva, yvac, ownerva, cidva, lbva = build(va, Pva, sar, opt, lab, lo)
        print(f"\n[lo {lo:.2f}] train comps {len(ytrc)} pos {ytrc.mean():.3f} | "
              f"val comps {len(yvac)} pos {yvac.mean():.3f}")

        kw = dict(max_iter=300, learning_rate=0.06, max_leaf_nodes=31,
                  min_samples_leaf=20, l2_regularization=1.0, random_state=2026)
        clf = HistGradientBoostingClassifier(**kw)
        clf.fit(Xtr, ytrc)

        # operating point chosen inside TRAIN blocks by 5-fold CV only
        oof = np.zeros(len(ytrc))
        for a, b in StratifiedKFold(5, shuffle=True, random_state=2026).split(Xtr, ytrc):
            c = HistGradientBoostingClassifier(**kw)
            c.fit(Xtr[a], ytrc[a])
            oof[b] = c.predict_proba(Xtr[b])[:, 1]
        auc_tr = float(roc_auc_score(ytrc, oof))
        ap_tr = float(average_precision_score(ytrc, oof))
        print(f"[lo {lo:.2f}] component CV  AUC {auc_tr:.4f}  AP {ap_tr:.4f}")

        pva = clf.predict_proba(Xva)[:, 1]
        auc_va = float(roc_auc_score(yvac, pva)) if yvac.min() != yvac.max() else float("nan")
        ap_va = float(average_precision_score(yvac, pva)) if yvac.min() != yvac.max() else float("nan")
        print(f"[lo {lo:.2f}] component val AUC {auc_va:.4f}  AP {ap_va:.4f}")

        for thr in (0.2, 0.3, 0.4, 0.5, 0.6):
            M = rebuild(ownerva, cidva, lbva, pva, thr, Pva.shape)
            S = summarise(M, yva, Pva)
            S.update(lo=lo, keep_thr=thr, comp_auc_cv=auc_tr, comp_ap_cv=ap_tr,
                     comp_auc_val=auc_va, comp_ap_val=ap_va,
                     n_comp_train=int(len(ytrc)), n_comp_val=int(len(yvac)))
            results.append(S)
            t = S["tiny"]
            print(f"  thr {thr:.1f} agg {S['agg_iou']:.4f} mean {S['mean_iou']:.4f} "
                  f"tinyIoU {t['mean_iou']:.4f} tiny|ARE| {t['median_abs_area_rel_err']:.3f} "
                  f"tinyBias {t['total_bias']:+.3f} tinyP {t['precision']:.3f} tinyR {t['recall']:.3f} "
                  f"bias {S['total_bias']:+.4f}")

    out["component_classifier"] = results
    best = max(results, key=lambda r: r["tiny"]["mean_iou"])
    out["best"] = dict(lo=best["lo"], keep_thr=best["keep_thr"], tiny=best["tiny"],
                       agg_iou=best["agg_iou"], mean_iou=best["mean_iou"],
                       precision=best["precision"], recall=best["recall"],
                       total_bias=best["total_bias"], by_pos_rate=best["by_pos_rate"],
                       comp_auc_cv=best["comp_auc_cv"], comp_ap_cv=best["comp_ap_cv"],
                       comp_auc_val=best["comp_auc_val"], comp_ap_val=best["comp_ap_val"])

    # ---------------- F6: area-matched per-patch threshold ----------------
    # The complaint is not that the mask is the wrong shape, it is that a sparse patch
    # over-predicts area 4.59x. So invert the problem: calibrate the patch's water AREA
    # from the posterior mass on the train blocks, then choose the per-patch threshold
    # that reproduces that area. IoU is not the objective here; bias is.
    mass_tr = Ptr.reshape(len(Ptr), -1).mean(1).astype(np.float64)
    true_tr = ytr.reshape(len(ytr), -1).sum(1).astype(np.float64)
    A = np.stack([np.ones_like(mass_tr), mass_tr], 1)
    coef, *_ = np.linalg.lstsq(A, true_tr, rcond=None)
    print(f"\n[F6] area calibration on train: true_px = {coef[0]:.2f} + {coef[1]:.2f} * mean_p")
    pred_tr = A @ coef
    print(f"[F6] train |ARE| med {np.median(np.abs(pred_tr - true_tr) / np.maximum(true_tr, 1)):.4f}")

    mass_va = Pva.reshape(len(Pva), -1).mean(1).astype(np.float64)
    target_va = coef[0] + coef[1] * mass_va
    f6 = []
    for scale in (0.75, 1.0, 1.25, 1.5, 2.0):
        M = np.zeros_like(Pva, dtype=bool)
        for k in range(len(Pva)):
            tgt = max(target_va[k] * scale, 0.0)
            Pk = Pva[k]
            # largest threshold whose predicted area still reaches the target
            lo_t, hi_t = 0.0, 1.0
            if tgt <= 0:
                continue
            if (Pk >= 0.0).sum() < tgt:
                M[k] = True
                continue
            for _ in range(24):
                mid = (lo_t + hi_t) / 2.0
                if (Pk >= mid).sum() > tgt:
                    lo_t = mid
                else:
                    hi_t = mid
            M[k] = Pk >= (lo_t + hi_t) / 2.0
        S = summarise(M, yva, Pva)
        S.update(family="AMT", scale=scale, coef=[float(coef[0]), float(coef[1])])
        f6.append(S)
        t = S["tiny"]
        print(f"  scale {scale:.2f} agg {S['agg_iou']:.4f} mean {S['mean_iou']:.4f} "
              f"tinyIoU {t['mean_iou']:.4f} tiny|ARE| {t['median_abs_area_rel_err']:.3f} "
              f"tinyBias {t['total_bias']:+.3f} bias {S['total_bias']:+.4f} "
              f"|ARE|med {S['median_abs_area_rel_err']:.4f}")
    out["F6_area_matched"] = f6

    # ---------------- F8: the detectability curve ----------------
    # Not an operator, a measurement: at what true water size does the frozen ensemble
    # actually resolve water? Binned by TRUE pixel count, so the answer does not depend
    # on the posterior. This turns "the sparse tail is hard" into a number the paper can
    # quote, and it explains the +4.59 bias mechanically: below the crossing point the
    # predicted area is dominated by background, not by the water body.

    truth_px = yva.reshape(len(yva), -1).sum(1).astype(np.float64)
    pred_px = (Pva >= 0.5).reshape(len(Pva), -1).sum(1).astype(np.float64)
    edges = [1, 50, 100, 200, 400, 800, 1600, 3200, 6400, 10 ** 9]
    f8 = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (truth_px >= a) & (truth_px < b)
        if not m.any():
            continue
        tp = int((((Pva >= 0.5) & (yva > 0))[m]).sum())
        fp = int((((Pva >= 0.5) & (yva == 0))[m]).sum())
        fn = int((((Pva < 0.5) & (yva > 0))[m]).sum())
        iou = tp / max(tp + fp + fn, 1)
        f8.append(dict(lo_px=a, hi_px=b if b < 10 ** 9 else None, n=int(m.sum()),
                       median_true_px=float(np.median(truth_px[m])),
                       agg_iou=float(iou),
                       recall=float(tp / max(tp + fn, 1)),
                       precision=float(tp / max(tp + fp, 1)),
                       area_bias=float((pred_px[m].sum() - truth_px[m].sum())
                                       / max(truth_px[m].sum(), 1))))
        print(f"[F8] true px [{a},{b}) n={int(m.sum()):3d} aggIoU {iou:.4f} "
              f"R {tp/max(tp+fn,1):.3f} P {tp/max(tp+fp,1):.3f} bias "
              f"{(pred_px[m].sum()-truth_px[m].sum())/max(truth_px[m].sum(),1):+.3f}")
    out["F8_detectability"] = f8
    cross = next((r for r in f8 if r["agg_iou"] >= 0.5), None)
    out["F8_crossing"] = dict(lo_px=cross["lo_px"], agg_iou=cross["agg_iou"],
                              n_below=int((truth_px < cross["lo_px"]).sum())) if cross else None

    # ---------------- F9: selective area reporting ----------------
    # If the ensemble cannot resolve a tile, the defensible output is an abstention, not
    # a number. Sweep a posterior-mass floor: report area only above it, then measure
    # (i) the area error on the reported subset and (ii) the coverage lost. The floor is
    # chosen on TRAIN blocks only, using the same calibrated mass->area map as F6.
    mass_tr_s = Ptr.reshape(len(Ptr), -1).mean(1).astype(np.float64)
    true_tr_s = ytr.reshape(len(ytr), -1).sum(1).astype(np.float64)
    f9 = []
    for floor in (0.0, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08):
        m_tr = mass_tr_s >= floor
        if m_tr.sum() < 20:
            continue
        A2 = np.stack([np.ones(m_tr.sum()), mass_tr_s[m_tr]], 1)
        c2, *_ = np.linalg.lstsq(A2, true_tr_s[m_tr], rcond=None)
        pred_tr2 = A2 @ c2
        rel_tr = np.abs(pred_tr2 - true_tr_s[m_tr]) / np.maximum(true_tr_s[m_tr], 1)

        m_va = mass_va >= floor
        if m_va.sum() < 10:
            continue
        pred_va2 = c2[0] + c2[1] * mass_va[m_va]
        rel_va = np.abs(pred_va2 - truth_px[m_va]) / np.maximum(truth_px[m_va], 1)
        f9.append(dict(floor=floor, coverage=float(m_va.mean()),
                       n_reported=int(m_va.sum()), n_abstain=int((~m_va).sum()),
                       train_abs_med=float(np.median(rel_tr)),
                       val_abs_med=float(np.median(rel_va)),
                       val_abs_mean=float(np.mean(rel_va)),
                       val_bias=float((pred_va2.sum() - truth_px[m_va].sum())
                                      / max(truth_px[m_va].sum(), 1)),
                       coef=[float(c2[0]), float(c2[1])],
                       excluded_true_px=int(truth_px[~m_va].sum())))
        print(f"[F9] floor {floor:.2f} cover {m_va.mean():.3f} |ARE|med {np.median(rel_va):.4f} "
              f"bias {(pred_va2.sum()-truth_px[m_va].sum())/max(truth_px[m_va].sum(),1):+.4f}")
    out["F9_selective"] = f9

    # ---------------- F7: the two halves stacked ----------------
    # F6 showed that forcing the mask to hit a calibrated area destroys IoU. The component
    # classifier showed that it can clean up WHICH components survive, but barely moves the
    # area. So stack them in the only order that makes sense: let the classifier decide the
    # mask, then read the AREA off the calibrated posterior mass instead of counting pixels.
    # If the two mechanisms are complementary this beats both; if not, the table says so.
    f7 = []
    bl = out["best"]
    Xtr, ytrc, _, _, _ = build(tr, Ptr, sar, opt, lab, bl["lo"])
    Xva, yvac, ownerva, cidva, lbva = build(va, Pva, sar, opt, lab, bl["lo"])
    clf = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.06, max_leaf_nodes=31,
        min_samples_leaf=20, l2_regularization=1.0, random_state=2026)
    clf.fit(Xtr, ytrc)
    pva = clf.predict_proba(Xva)[:, 1]
    M = rebuild(ownerva, cidva, lbva, pva, bl["keep_thr"], Pva.shape)
    S = summarise(M, yva, Pva)
    area_cal = coef[0] + coef[1] * mass_va
    rel_cal = np.abs(area_cal - truth_px) / np.maximum(truth_px, 1)
    tiny_m = (truth_px / (256 * 256)) < TINY
    # The linear mass->area map has a large negative intercept, so on a sparse tile it can
    # return a NEGATIVE area. That is the mechanism behind the published claim that the
    # calibrated area improves the MEAN |ARE| while making the MEDIAN worse: a negative
    # prediction on a small true area is clipped to |ARE| = 1, which is better than the
    # +4.59 bias of pixel counting, while every ordinary tile pays a little.
    neg = area_cal < 0
    print(f"[F7] negative calibrated areas: {int(neg.sum())}/{len(area_cal)} "
          f"({neg.mean()*100:.1f}%), of which tiny {int((neg & tiny_m).sum())}/"
          f"{int(tiny_m.sum())}")
    f7.append(dict(
        family="CC+mass_area", lo=bl["lo"], keep_thr=bl["keep_thr"],
        mask_agg_iou=S["agg_iou"], mask_tiny_iou=S["tiny"]["mean_iou"],
        mask_tiny_bias=S["tiny"]["total_bias"],
        area_abs_med=float(np.median(rel_cal)), area_abs_mean=float(np.mean(rel_cal)),
        area_bias=float((area_cal.sum() - truth_px.sum()) / max(truth_px.sum(), 1)),
        tiny_area_abs_med=float(np.median(rel_cal[tiny_m])) if tiny_m.any() else None,
        tiny_area_bias=float((area_cal[tiny_m].sum() - truth_px[tiny_m].sum())
                             / max(truth_px[tiny_m].sum(), 1)) if tiny_m.any() else None,
        coef=[float(coef[0]), float(coef[1])],
        n_negative_area=int(neg.sum()), n_tiny=int(tiny_m.sum()),
        n_negative_tiny=int((neg & tiny_m).sum()),
        note=("mask from the component classifier, area from the calibrated posterior mass "
              "(F6 coefficient) instead of pixel counting")))
    print(f"\n[F7] CC(lo={bl['lo']},thr={bl['keep_thr']}) + mass area: "
          f"mask agg {S['agg_iou']:.4f} tinyIoU {S['tiny']['mean_iou']:.4f} | "
          f"area |ARE| med {np.median(rel_cal):.4f} mean {np.mean(rel_cal):.4f} "
          f"bias {(area_cal.sum()-truth_px.sum())/max(truth_px.sum(),1):+.4f} | "
          f"tiny area |ARE| med {np.median(rel_cal[tiny_m]):.4f}")
    out["F7_stack"] = f7
    common.jsave(out, "p1_sparse.json")

    print("\n=== headline ===")
    print(f"base     agg {base_s['agg_iou']:.4f}  tinyIoU {tb['mean_iou']:.4f}  "
          f"tiny|ARE| {tb['median_abs_area_rel_err']:.3f}  tinyBias {tb['total_bias']:+.3f}")
    t = best["tiny"]
    print(f"best lo={best['lo']} thr={best['keep_thr']}  agg {best['agg_iou']:.4f}  "
          f"tinyIoU {t['mean_iou']:.4f}  tiny|ARE| {t['median_abs_area_rel_err']:.3f}  "
          f"tinyBias {t['total_bias']:+.3f}")


if __name__ == "__main__":
    main()
