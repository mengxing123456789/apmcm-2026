# -*- coding: utf-8 -*-
"""P1 test-time augmentation: eight dihedral views of every validation patch.

The network was trained with random dihedral augmentation, so it is not exactly
equivariant; averaging the eight views is therefore a real (if modest) variance reduction
and costs inference only. This is measured on the same held-out blocks as everything else,
so the gain - if any - is directly comparable to the single-view numbers.
"""
import os, sys, json
import numpy as np
import torch
from torch.utils.data import DataLoader
import importlib.util as iu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
def _load(name, fn):
    s = iu.spec_from_file_location(name, os.path.join(HERE, fn))
    m = iu.module_from_spec(s); s.loader.exec_module(m); return m
common = _load("common", "00_common.py")
t1 = _load("p1train", "01_p1_train.py")

from members import ACTIVE as GOOD  # checkpoint set, see members.py


def tta_probs(model, loader, device, variant):
    """Average the sigmoid over the 8 dihedral views, undoing each transform afterwards."""
    model.eval()
    acc, n = None, 0
    for batch in loader:
        if len(batch) == 3:
            xs, xo, _ = batch; xs, xo = xs.to(device), xo.to(device)
        else:
            xs, _ = batch; xs, xo = xs.to(device), None
        s = torch.zeros_like(xs[:, :1])
        for k in range(8):
            a = torch.rot90(xs, k % 4, dims=(2, 3))
            if k >= 4:
                a = torch.flip(a, dims=(3,))
            b = None
            if xo is not None:
                b = torch.rot90(xo, k % 4, dims=(2, 3))
                if k >= 4:
                    b = torch.flip(b, dims=(3,))
            with torch.no_grad():
                p = torch.sigmoid(model(a, b))
            p = torch.rot90(p, -(k % 4), dims=(2, 3))
            if k >= 4:
                p = torch.flip(p, dims=(3,))
            s = s + p
        s = s / 8.0
        acc = s.cpu().numpy()[:, 0] if acc is None else np.concatenate([acc, s.cpu().numpy()[:, 0]], 0)
        n += 1
    return acc


def main():
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = np.array(split["val_idx"])
    y = np.asarray(lab[va], np.uint8)
    with open(os.path.join(common.WORK, "chan_stats.json")) as f:
        stats = json.load(f)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    out = {}
    per_member = {}
    for tag in GOOD:
        variant = tag.split("_s")[0]
        cache = os.path.join(common.WORK, f"p1_tta_{tag}.npz")
        if os.path.exists(cache):
            p = np.load(cache)["probs"].astype(np.float32)
        else:
            ds = t1.FloodDS(sar, opt, lab, va, stats, variant, False)
            dl = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)
            model = t1.Net(variant).to(device)
            model.load_state_dict(torch.load(os.path.join(common.WORK, f"p1_{tag}_best.pt"),
                                             map_location=device))
            p = tta_probs(model, dl, device, variant)
            np.savez_compressed(cache, probs=p.astype(np.float16))
        per_member[tag] = p
        m = common.aggregate_metrics(p, y)
        base = np.load(os.path.join(common.WORK, f"p1_probs_{tag}.npz"))["probs"].astype(np.float32)
        mb = common.aggregate_metrics(base, y)
        out[tag] = dict(single=dict(agg_iou=mb["agg_iou"], mean_iou=mb["mean_iou"],
                                    area_rel_err_mean=mb["area_rel_err_mean"], brier=mb["brier"]),
                        tta=dict(agg_iou=m["agg_iou"], mean_iou=m["mean_iou"],
                                 area_rel_err_mean=m["area_rel_err_mean"], brier=m["brier"]))
        print(f"{tag:<20} single {mb['agg_iou']:.4f}/{mb['mean_iou']:.4f}  "
              f"tta {m['agg_iou']:.4f}/{m['mean_iou']:.4f}  brier {mb['brier']:.5f}->{m['brier']:.5f}",
              flush=True)

    P = np.mean(list(per_member.values()), 0)
    m = common.aggregate_metrics(P, y)
    out["ens_tta"] = dict(agg_iou=m["agg_iou"], mean_iou=m["mean_iou"], median_iou=m["median_iou"],
                          f1=m["f1"], brier=m["brier"], area_rel_err_mean=m["area_rel_err_mean"],
                          area_rel_err_median=m["area_rel_err_median"],
                          area_rel_err_p90=m["area_rel_err_p90"], total_bias=m["total_bias"],
                          by_pos_rate=m["by_pos_rate"])
    print(f"ens_tta              aggIoU {m['agg_iou']:.4f}  meanIoU {m['mean_iou']:.4f}  "
          f"areaErr {m['area_rel_err_mean']:.3f}  bias {m['total_bias']:+.4f}  brier {m['brier']:.5f}")
    np.savez_compressed(os.path.join(common.WORK, "p1_probs_ens_tta.npz"), probs=P.astype(np.float16))
    common.jsave(out, "p1_tta.json")


if __name__ == "__main__":
    main()
