# -*- coding: utf-8 -*-
"""P1: does a loss change (Tversky, FP- or FN-weighted) add anything to the ensemble?

v1 members were trained with BCE + Dice and batches shuffled uniformly.
v2 members used Tversky with beta=0.7 (false negatives weighted) and water-weighted
batches.  v3 members used Tversky with alpha=0.7 (false positives weighted), because the
measured failure on sparse patches is over-prediction (area bias +43.97 on patches under
1 percent water), not under-prediction.

Nothing is retrained here: every member already has a probability map on the same 261
validation patches, so averaging is free.  The question is whether mixing losses
decorrelates errors enough to beat the nine-checkpoint ensemble of v1.
"""
import os, sys, json, glob, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)

V1 = ["early7_s2026", "early7_s2027", "early7_s2028",
      "dual_concat_s2026", "dual_concat_s2027", "dual_concat_s2028",
      "dual_cross_s2026", "dual_cross_s2027", "dual_cross_s2028"]
V2 = ["early7_s2026_v2", "early7_s2027_v2", "early7_s2028_v2"]
V3 = ["early7_s2026_v3", "early7_s2027_v3", "early7_s2028_v3",
      "dual_cross_s2026_v3", "dual_cross_s2027_v3", "dual_cross_s2028_v3"]


def load(tag):
    z = np.load(os.path.join(common.WORK, f"p1_probs_{tag}.npz"))
    return z["probs"].astype(np.float32), z["val_idx"]


def summarise(probs, labels, name, extra=None):
    m = common.aggregate_metrics(probs, labels)
    tiny = [b for b in m["by_pos_rate"] if b["lo"] == 0.0]
    rec = dict(name=name,
               agg_iou=m["agg_iou"], mean_iou=m["mean_iou"], median_iou=m["median_iou"],
               f1=m["f1"], brier=m["brier"],
               area_rel_err_mean=m["area_rel_err_mean"],
               area_rel_err_median=m["area_rel_err_median"],
               area_rel_err_p90=m["area_rel_err_p90"],
               total_bias=m["total_bias"],
               tiny_iou=tiny[0]["mean_iou"] if tiny else None,
               tiny_bias=tiny[0]["total_bias"] if tiny else None,
               tiny_n=tiny[0]["n"] if tiny else None,
               by_pos_rate=m["by_pos_rate"])
    if extra:
        rec.update(extra)
    return rec


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"])
    y = np.asarray(lab[va], np.uint8)

    P, order = {}, []
    for t in V1 + V2 + V3:
        fp = os.path.join(common.WORK, f"p1_probs_{t}.npz")
        if os.path.exists(fp):
            p, vi = load(t)
            if p.shape != y.shape:
                raise SystemExit(f"{t}: probs shape {p.shape} != labels {y.shape}")
            if not np.array_equal(np.asarray(vi), va):
                raise SystemExit(f"{t}: validation index order differs from the current split")
            if True:
                P[t] = p
                order.append(t)
    print(f"[ens] available members: {len(order)}", flush=True)

    rows = [summarise(P[t], y, t) for t in order]

    def avg(tags, name):
        stack = np.stack([P[t] for t in tags if t in P])
        return summarise(stack.mean(0), y, name, dict(members=list(tags)))

    have_v1 = [t for t in V1 if t in P]
    have_v2 = [t for t in V2 if t in P]
    have_v3 = [t for t in V3 if t in P]

    combos = {}
    if len(have_v1) >= 2:
        combos["ens_v1_nine"] = avg(have_v1, "ens_v1_nine")
    if len(have_v3) >= 2:
        combos["ens_v3_all"] = avg(have_v3, "ens_v3_all")
    if have_v2:
        combos["ens_v2_all"] = avg(have_v2, "ens_v2_all")
    if have_v1 and have_v3:
        combos["ens_v1_plus_v3"] = avg(have_v1 + have_v3, "ens_v1_plus_v3")
    if have_v1 and have_v3:
        # one seed of each architecture per loss family, to keep the classes balanced
        pick = [t for t in have_v1 if t.endswith("_s2026")] + [t for t in have_v3 if t.endswith("_s2026_v3")]
        combos["ens_balanced_2026"] = avg(pick, "ens_balanced_2026")
    if have_v1 and have_v2 and have_v3:
        combos["ens_all_three_losses"] = avg(have_v1 + have_v2 + have_v3, "ens_all_three_losses")

    rows.extend(combos.values())
    rows.sort(key=lambda r: -r["agg_iou"])
    best_agg = rows[0]
    best_tiny = max(rows, key=lambda r: (r["tiny_iou"] or -1))

    out = dict(members=order, rows=rows,
               best_by_agg=dict(name=best_agg["name"], agg_iou=best_agg["agg_iou"],
                                tiny_iou=best_agg["tiny_iou"], mean_iou=best_agg["mean_iou"]),
               best_by_tiny=dict(name=best_tiny["name"], agg_iou=best_tiny["agg_iou"],
                                 tiny_iou=best_tiny["tiny_iou"], mean_iou=best_tiny["mean_iou"]),
               note="same 261 validation patches, same spatial-block split, thr=0.5")
    common.jsave(out, "p1_ensemble_v3.json")
    for r in rows:
        print(f"{r['name']:24s} agg {r['agg_iou']:.4f} mean {r['mean_iou']:.4f} "
              f"tiny {(r['tiny_iou'] or 0):.4f} tinyBias {(r['tiny_bias'] or 0):+.2f} "
              f"brier {r['brier']:.5f}", flush=True)
    print("[ens] best_by_agg", json.dumps(out["best_by_agg"]), flush=True)
    print("[ens] best_by_tiny", json.dumps(out["best_by_tiny"]), flush=True)


if __name__ == "__main__":
    main()