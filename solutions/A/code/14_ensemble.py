# -*- coding: utf-8 -*-
"""P1 post-hoc improvement: does combining the trained members beat any single model?

Nothing is retrained here. Every member already has a probability map on the same 261
validation patches (same spatial-block split), so averaging them is free and answers the
question a reviewer always asks: is the reported architecture comparison worth anything,
or would a plain ensemble have been better?

Three questions:
  1. seed ensemble   - the three seeds of one architecture
  2. architecture ensemble - every member of every architecture
  3. does a small-probability floor rescue the tiny-water patches?
"""
import os, sys, json, glob, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

from members import ACTIVE
MEMBERS = list(ACTIVE) + ["sar1_s2026", "opt6_s2026"]


def load(tag):
    z = np.load(os.path.join(common.WORK, f"p1_probs_{tag}.npz"))
    return z["probs"].astype(np.float32), z["val_idx"]


def summarise(probs, labels, name, extra=None):
    m = common.aggregate_metrics(probs, labels)
    rec = dict(name=name, agg_iou=m["agg_iou"], mean_iou=m["mean_iou"],
               median_iou=m["median_iou"], f1=m["f1"], brier=m["brier"],
               area_rel_err_mean=m["area_rel_err_mean"],
               area_rel_err_median=m["area_rel_err_median"],
               area_rel_err_p90=m["area_rel_err_p90"], total_bias=m["total_bias"],
               by_pos_rate=m["by_pos_rate"])
    if extra:
        rec.update(extra)
    return rec


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"])
    y = np.asarray(lab[va], np.uint8)

    avail, ref_idx = {}, None
    for t in MEMBERS:
        fp = os.path.join(common.WORK, f"p1_probs_{t}.npz")
        if not os.path.exists(fp):
            continue
        p, vi = load(t)
        if ref_idx is None:
            ref_idx = vi
        elif not np.array_equal(vi, ref_idx):
            print(f"[skip] {t}: val_idx differs"); continue
        avail[t] = p

    rows = []
    for t, p in avail.items():
        rows.append(summarise(p, y, t))

    # 1. seed ensembles within one architecture
    for arch in ("early7", "dual_concat", "dual_cross"):
        mem = [t for t in avail if t.startswith(arch + "_")]
        if len(mem) < 2:
            continue
        rows.append(summarise(np.mean([avail[t] for t in mem], 0), y,
                              f"ens_{arch}", dict(members=mem)))

    # 2. architecture ensemble: the three good architectures, all seeds
    good = [t for t in avail if t.split("_s")[0] in ("early7", "dual_concat", "dual_cross")]
    rows.append(summarise(np.mean([avail[t] for t in good], 0), y,
                          "ens_all_good", dict(members=good)))
    # 3. everything including the weak controls (they should drag it down)
    rows.append(summarise(np.mean(list(avail.values()), 0), y,
                          "ens_everything", dict(members=list(avail))))

    # 4. probability floor: does clipping the bottom of the distribution fix the
    #    tiny-water patches where a handful of false-positive pixels is a 100x area error?
    best = np.mean([avail[t] for t in good], 0)
    floors = []
    for fl in (0.0, 0.30, 0.35, 0.40, 0.45, 0.50):
        q = np.clip((best - fl) / max(1e-6, 1 - fl), 0, 1)
        m = common.aggregate_metrics(q, y)
        floors.append(dict(floor=fl, agg_iou=m["agg_iou"], mean_iou=m["mean_iou"],
                           area_rel_err_mean=m["area_rel_err_mean"],
                           area_rel_err_median=m["area_rel_err_median"],
                           total_bias=m["total_bias"], brier=m["brier"]))

    # 5. tiny-component removal on the ensemble, by connected-component size
    from scipy import ndimage
    comps = []
    for minpx in (0, 8, 16, 32, 64, 128):
        cleaned = np.zeros_like(best, dtype=np.float32)
        kept = 0
        for k in range(best.shape[0]):
            m = best[k] >= 0.5
            if not m.any():
                continue
            lb, n = ndimage.label(m)
            if n == 0:
                continue
            sizes = ndimage.sum(m, lb, range(1, n + 1))
            keep = np.isin(lb, np.nonzero(sizes >= minpx)[0] + 1)
            cleaned[k] = np.where(keep, best[k], 0.0)
            kept += int(keep.sum())
        mm = common.aggregate_metrics(cleaned, y)
        comps.append(dict(min_px=minpx, agg_iou=mm["agg_iou"], mean_iou=mm["mean_iou"],
                          area_rel_err_mean=mm["area_rel_err_mean"],
                          area_rel_err_median=mm["area_rel_err_median"],
                          total_bias=mm["total_bias"], brier=mm["brier"],
                          by_pos_rate=mm["by_pos_rate"]))

    out = dict(members=list(avail), single=rows, floors=floors, components=comps,
               n_val=int(len(va)), val_blocks=split["val_blocks"])
    common.jsave(out, "p1_ensemble.json")
    for r in rows:
        print(f"{r['name']:<22} aggIoU {r['agg_iou']:.4f}  meanIoU {r['mean_iou']:.4f}  "
              f"areaErr {r['area_rel_err_mean']:.3f}  bias {r['total_bias']:+.4f}  brier {r['brier']:.5f}")
    print("--- floor sweep on ens_all_good")
    for f in floors:
        print(f"  floor {f['floor']:.2f}  aggIoU {f['agg_iou']:.4f}  areaErr {f['area_rel_err_mean']:.3f}  bias {f['total_bias']:+.4f}")
    print("--- component filter on ens_all_good")
    for c in comps:
        print(f"  minpx {c['min_px']:>4}  aggIoU {c['agg_iou']:.4f}  areaErr {c['area_rel_err_mean']:.3f}  bias {c['total_bias']:+.4f}")


if __name__ == "__main__":
    main()
