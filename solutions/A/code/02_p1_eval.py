# -*- coding: utf-8 -*-
"""P1 evaluation: inference, MC-Dropout uncertainty, full metric table."""
import os, sys, json, argparse, time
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


def infer(model, loader, device, mc=1):
    model.eval()
    if mc > 1:
        for m in model.modules():
            if isinstance(m, torch.nn.Dropout2d):
                m.train()
    probs = []
    with torch.no_grad():
        for batch in loader:
            if len(batch) == 3: xs, xo, y = batch; xs, xo = xs.to(device), xo.to(device); xo = xo
            else: xs, y = batch; xs = xs.to(device); xo = None
            logit = model(xs, xo)
            probs.append(torch.sigmoid(logit).float().cpu())
    return torch.cat(probs).numpy()[:, 0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--variant", default=None)
    ap.add_argument("--mc", type=int, default=1)
    args = ap.parse_args()
    tag = args.tag
    variant = args.variant or tag.split("_s")[0]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    va = split["val_idx"]
    with open(os.path.join(common.WORK, "chan_stats.json")) as f:
        stats = json.load(f)
    ds = t1.FloodDS(sar, opt, lab, va, stats, variant, False)
    dl = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)
    model = t1.Net(variant).to(device)
    ck = os.path.join(common.WORK, f"p1_{tag}_best.pt")
    model.load_state_dict(torch.load(ck, map_location=device))
    t0 = time.time()
    if args.mc > 1:
        runs = []
        for k in range(args.mc):
            runs.append(infer(model, dl, device, mc=(2 if args.mc > 1 else 1)))
        runs = np.stack(runs)             # (M,N,H,W)
        mean = runs.mean(0); std = runs.std(0)
    else:
        mean = infer(model, dl, device, mc=1); std = np.zeros_like(mean)
    y = np.asarray(lab[va], np.uint8)
    met = common.aggregate_metrics(mean, y)
    met.update(dict(tag=tag, variant=variant, mc_passes=args.mc, infer_s=round(time.time() - t0, 1),
                    val_idx=[int(x) for x in va]))
    # threshold sweep
    sweep = []
    for thr in [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]:
        m = common.metrics_binary(mean, y, thr)
        m["thr"] = thr; sweep.append(m)
    met["threshold_sweep"] = sweep
    # reliability bins
    bins = np.arange(0, 1.01, 0.1); rel = []
    for i in range(10):
        m = (mean >= bins[i]) & (mean < bins[i + 1] if i < 9 else mean <= 1.0)
        if m.sum() > 0:
            rel.append(dict(lo=float(bins[i]), hi=float(bins[i + 1]), n=int(m.sum()),
                            mean_prob=float(mean[m].mean()), frac_pos=float(y[m].mean())))
    met["reliability"] = rel
    np.savez_compressed(os.path.join(common.WORK, f"p1_probs_{tag}.npz"),
                        probs=mean.astype(np.float16), std=std.astype(np.float16), val_idx=np.array(va))
    common.jsave(met, f"p1_metrics_{tag}.json")
    print(json.dumps({k: met[k] for k in ("tag", "agg_iou", "mean_iou", "median_iou", "f1", "precision",
                                          "recall", "area_rel_err_mean", "area_rel_err_median", "total_bias",
                                          "brier")}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
