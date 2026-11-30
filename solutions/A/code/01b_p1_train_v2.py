# -*- coding: utf-8 -*-
"""P1 v2 training: Tversky (FN-weighted) loss + water-aware batch sampling +
per-image model selection.

Rationale (measured on v1): the v1 models optimise aggregate IoU, which is
dominated by patches whose water fraction is large.  On the 58 validation
patches whose true water fraction is below one percent, v1 reaches IoU 0.0104
with a positive area bias of 43.97x.  Aggregate IoU cannot see them because
they contribute under 0.2 percent of the pixels.

v2 changes three things and nothing else (same encoder/decoder, same spatial
split, same augmentation):
  1. loss      = BCE + Tversky(alpha=0.3, beta=0.7)  (beta weights false negatives)
  2. sampling  = WeightedRandomSampler, weight 1 + 4 * water fraction
  3. selection = 0.5 * aggregate IoU + 0.5 * mean per-image IoU
so that a checkpoint is not chosen for being good only on the easy patches.
"""
import os, sys, json, time, argparse
import numpy as np
import torch
import torch.nn as nn
import importlib.util
from torch.utils.data import DataLoader, WeightedRandomSampler

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


common = _load("common", "00_common.py")
t1 = _load("p1train", "01_p1_train.py")
WORK, RES = common.WORK, common.RES


def tversky_loss(logits, y, alpha=0.3, beta=0.7, eps=1.0):
    p = torch.sigmoid(logits)
    dims = (1, 2, 3)
    tp = (p * y).sum(dims)
    fp = (p * (1 - y)).sum(dims)
    fn = ((1 - p) * y).sum(dims)
    return 1 - ((tp + eps) / (tp + alpha * fp + beta * fn + eps)).mean()


@torch.no_grad()
def evaluate_detailed(model, loader, device, thr=0.5):
    """Aggregate IoU, mean per-image IoU and the tiny-water bucket."""
    model.eval()
    ious, areas_t, areas_p = [], [], []
    tp = fp = fn = 0
    for batch in loader:
        if len(batch) == 3:
            xs, xo, y = batch
            xs, xo, y = xs.to(device), xo.to(device), y.to(device)
        else:
            xs, y = batch
            xs, y = xs.to(device), y.to(device)
            xo = None
        p = (torch.sigmoid(model(xs, xo)) >= thr).float()
        tp += float((p * y).sum())
        fp += float((p * (1 - y)).sum())
        fn += float(((1 - p) * y).sum())
        for k in range(p.shape[0]):
            pk, yk = p[k, 0], y[k, 0]
            inter = float((pk * yk).sum())
            union = float(((pk + yk) > 0).sum())
            ious.append(inter / union if union > 0 else 1.0)
            areas_t.append(float(yk.sum()))
            areas_p.append(float(pk.sum()))
    ious = np.array(ious); at = np.array(areas_t); ap = np.array(areas_p)
    rel = np.where(at > 0, (ap - at) / np.maximum(at, 1), np.nan)
    tiny = at / (256.0 * 256.0) < 0.01
    out = dict(
        agg_iou=tp / (tp + fp + fn + 1e-9),
        mean_iou=float(ious.mean()),
        median_iou=float(np.median(ious)),
        tiny_n=int(tiny.sum()),
        tiny_mean_iou=float(ious[tiny].mean()) if tiny.sum() else float("nan"),
        tiny_bias=float((ap[tiny].sum() - at[tiny].sum()) / max(at[tiny].sum(), 1)) if tiny.sum() else float("nan"),
        bias=float((ap.sum() - at.sum()) / max(at.sum(), 1)),
        area_abs_rel_median=float(np.nanmedian(np.abs(rel))),
    )
    out["score"] = 0.5 * out["agg_iou"] + 0.5 * out["mean_iou"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=6e-4)
    ap.add_argument("--alpha", type=float, default=0.3)
    ap.add_argument("--beta", type=float, default=0.7)
    ap.add_argument("--oversample", type=float, default=4.0)
    ap.add_argument("--patience", type=int, default=12)
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    tag = args.tag or f"{args.variant}_s{args.seed}_v2"

    torch.manual_seed(args.seed); np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    tr_idx, va_idx = split["train_idx"], split["val_idx"]
    with open(os.path.join(WORK, "chan_stats.json")) as f:
        stats = json.load(f)

    # water-aware sampling weights (v1 used a plain shuffle)
    pos_rate = np.array([float((np.asarray(lab[int(k)]) > 0).mean()) for k in tr_idx], np.float32)
    w = 1.0 + args.oversample * pos_rate
    sampler = WeightedRandomSampler(torch.as_tensor(w, dtype=torch.double), num_samples=len(tr_idx), replacement=True)

    ds_tr = t1.FloodDS(sar, opt, lab, tr_idx, stats, args.variant, True)
    ds_va = t1.FloodDS(sar, opt, lab, va_idx, stats, args.variant, False)
    dl_tr = DataLoader(ds_tr, batch_size=args.batch, sampler=sampler, num_workers=0, drop_last=True)
    dl_va = DataLoader(ds_va, batch_size=8, shuffle=False, num_workers=0)

    model = t1.Net(args.variant).to(device)
    nparam = sum(p.numel() for p in model.parameters())
    optm = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optm, T_max=args.epochs, eta_min=args.lr * 0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    bce = nn.BCEWithLogitsLoss()

    logf = open(os.path.join(WORK, f"train_{tag}.jsonl"), "w", encoding="utf-8")
    t0 = time.time()
    best = -1.0; best_ep = -1; bad = 0; best_m = {}
    print(f"[v2] {tag} variant={args.variant} params={nparam/1e6:.2f}M train={len(tr_idx)} val={len(va_idx)} "
          f"alpha={args.alpha} beta={args.beta} over={args.oversample}", flush=True)
    ep = 0
    try:
        for ep in range(1, args.epochs + 1):
            model.train(); tot = 0.0; n = 0
            for batch in dl_tr:
                if len(batch) == 3:
                    xs, xo, y = batch
                    xs, xo, y = xs.to(device), xo.to(device), y.to(device)
                else:
                    xs, y = batch
                    xs, y = xs.to(device), y.to(device)
                    xo = None
                optm.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                    logit = model(xs, xo)
                    loss = bce(logit, y) + tversky_loss(logit, y, args.alpha, args.beta)
                scaler.scale(loss).backward(); scaler.step(optm); scaler.update()
                tot += float(loss); n += 1
            sched.step()
            m = evaluate_detailed(model, dl_va, device)
            rec = dict(epoch=ep, loss=tot / max(n, 1), t=round(time.time() - t0, 1), **m)
            print(json.dumps(rec), flush=True)
            logf.write(json.dumps(rec) + "\n"); logf.flush()
            if m["score"] > best:
                best, best_ep, bad, best_m = m["score"], ep, 0, dict(m)
                torch.save(model.state_dict(), os.path.join(WORK, f"p1_{tag}_best.pt"))
            else:
                bad += 1
                if bad >= args.patience:
                    print(f"[v2] early stop at {ep}", flush=True)
                    break
    finally:
        logf.close()

    out = dict(tag=tag, variant=args.variant, seed=args.seed, params=nparam,
               loss=f"bce+tversky(alpha={args.alpha},beta={args.beta})",
               sampling=f"WeightedRandomSampler 1+{args.oversample}*pos_rate",
               selection="0.5*agg_iou+0.5*mean_iou",
               best_score=best, best_epoch=best_ep, epochs_run=ep,
               best_metrics=best_m, train_s=round(time.time() - t0, 1),
               split=dict(n_train=len(tr_idx), n_val=len(va_idx), val_blocks=split["val_blocks"]))
    common.jsave(out, f"p1_train_{tag}.json")
    print("[v2] done", json.dumps({k: out[k] for k in ("tag", "best_score", "best_epoch", "epochs_run", "train_s")}), flush=True)


if __name__ == "__main__":
    main()
