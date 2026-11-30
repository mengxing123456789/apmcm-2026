# -*- coding: utf-8 -*-
"""Compare v1 and v2 checkpoints on the same validation split and the same
metric set (aggregate IoU, mean per-image IoU, tiny-water bucket).

v1 checkpoints: p1_<variant>_s<seed>_best.pt      (bce+dice, shuffled batches, agg-IoU selection)
v2 checkpoints: p1_<variant>_s<seed>_v2_best.pt   (bce+tversky, water-weighted batches, blended selection)
"""
import os, sys, json, glob
import numpy as np
import torch
from torch.utils.data import DataLoader
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


common = _load("common", "00_common.py")
t1 = _load("p1train", "01_p1_train.py")
t2 = _load("p1trainv2", "01b_p1_train_v2.py")
WORK, RES = common.WORK, common.RES


def run(tag, variant):
    ck = os.path.join(WORK, f"p1_{tag}_best.pt")
    if not os.path.exists(ck):
        return None
    device = "cuda" if torch.cuda.is_available() else "cpu"
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    with open(os.path.join(WORK, "chan_stats.json")) as f:
        stats = json.load(f)
    ds = t1.FloodDS(sar, opt, lab, split["val_idx"], stats, variant, False)
    dl = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)
    model = t1.Net(variant).to(device)
    model.load_state_dict(torch.load(ck, map_location=device))
    m = t2.evaluate_detailed(model, dl, device)
    m.update(tag=tag, variant=variant, ckpt=os.path.basename(ck))
    return m


def main():
    rows = []
    for variant in ("early7", "dual_cross", "dual_concat"):
        for seed in (2026, 2027, 2028):
            for suf in ("", "_v2"):
                tag = f"{variant}_s{seed}{suf}"
                r = run(tag, variant)
                if r:
                    rows.append(r)
                    print(json.dumps(r), flush=True)
    out = dict(rows=rows,
               note="same split (val_blocks from 00_common.split_train_val), same thr=0.5, same metric code")
    for variant in ("early7", "dual_cross", "dual_concat"):
        for suf, name in (("", "v1"), ("_v2", "v2")):
            sel = [r for r in rows if r["variant"] == variant and r["tag"].endswith(f"_s{r['tag'].split('_s')[1][:4]}{suf}")]
            sel = [r for r in rows if r["variant"] == variant and ((suf == "_v2") == r["tag"].endswith("_v2"))]
            if not sel:
                continue
            agg = [r["agg_iou"] for r in sel]; mean = [r["mean_iou"] for r in sel]
            tiny = [r["tiny_mean_iou"] for r in sel]
            out[f"{variant}_{name}"] = dict(n=len(sel),
                                            agg_mean=float(np.mean(agg)), agg_sd=float(np.std(agg)),
                                            mean_iou_mean=float(np.mean(mean)), mean_iou_sd=float(np.std(mean)),
                                            tiny_mean=float(np.nanmean(tiny)),
                                            tiny_bias_mean=float(np.nanmean([r["tiny_bias"] for r in sel])))
    common.jsave(out, "p1_v1_vs_v2.json")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
