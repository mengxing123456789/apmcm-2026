# -*- coding: utf-8 -*-
"""P1: dual-branch multi-scale cross-attention flood segmentation.

Variants
  sar1        : single encoder, SAR only (1 ch)
  opt6        : single encoder, optical 6 ch (B,G,R,NIR,NDWI,NDVI)
  early7      : single encoder, early fusion of SAR + optical 6 (7 ch)
  dual_concat : two encoders, multi-scale concatenation fusion (no attention)
  dual_cross  : two encoders, 3-scale bidirectional cross-attention (proposed)
"""
import os, sys, json, time, argparse, math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "00_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)
ROOT, WORK, RES = common.ROOT, common.WORK, common.RES

torch.backends.cudnn.benchmark = True
torch.backends.cuda.matmul.allow_tf32 = True


def conv_bn(cin, cout):
    return nn.Sequential(nn.Conv2d(cin, cout, 3, padding=1, bias=False),
                         nn.BatchNorm2d(cout), nn.ReLU(inplace=True))


class DoubleConv(nn.Module):
    def __init__(self, cin, cout):
        super().__init__()
        self.net = nn.Sequential(conv_bn(cin, cout), conv_bn(cout, cout))
    def forward(self, x): return self.net(x)


class Encoder(nn.Module):
    def __init__(self, cin, widths=(24, 48, 96, 192, 256)):
        super().__init__()
        self.e1 = DoubleConv(cin, widths[0])
        self.e2 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(widths[0], widths[1]))
        self.e3 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(widths[1], widths[2]))
        self.e4 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(widths[2], widths[3]))
        self.e5 = nn.Sequential(nn.MaxPool2d(2), DoubleConv(widths[3], widths[4]))
    def forward(self, x):
        e1 = self.e1(x); e2 = self.e2(e1); e3 = self.e3(e2); e4 = self.e4(e3); e5 = self.e5(e4)
        return [e1, e2, e3, e4, e5]


class CrossAttn(nn.Module):
    """Bidirectional cross-attention: query from one branch, key/value from the other.
    Key/value maps are average-pooled by kv_stride to bound memory at high resolution."""
    def __init__(self, dim, heads=4, kv_stride=1):
        super().__init__()
        assert dim % heads == 0
        self.heads = heads; self.d = dim // heads; self.kv_stride = kv_stride
        self.nq = nn.GroupNorm(8, dim); self.nk = nn.GroupNorm(8, dim)
        self.q = nn.Conv2d(dim, dim, 1); self.kv = nn.Conv2d(dim, 2 * dim, 1)
        self.proj = nn.Conv2d(dim, dim, 1)
    def forward(self, a, b):
        B, C, H, W = a.shape
        q = self.q(self.nq(a)).reshape(B, self.heads, self.d, H * W).transpose(2, 3)  # B,h,N,d
        bb = F.avg_pool2d(b, self.kv_stride) if self.kv_stride > 1 else b
        kv = self.kv(self.nk(bb))
        k, v = kv.chunk(2, dim=1)
        h2, w2 = k.shape[-2:]
        k = k.reshape(B, self.heads, self.d, h2 * w2).transpose(2, 3)
        v = v.reshape(B, self.heads, self.d, h2 * w2).transpose(2, 3)
        att = torch.softmax(q @ k.transpose(-2, -1) / math.sqrt(self.d), dim=-1)
        out = (att @ v).transpose(2, 3).reshape(B, C, H, W)
        return a + self.proj(out)


class Fusion(nn.Module):
    def __init__(self, dims=(96, 192, 256), mode="cross"):
        super().__init__()
        self.mode = mode
        if mode == "cross":
            self.ab = nn.ModuleList([CrossAttn(d, 4, s) for d, s in zip(dims, (8, 4, 1))])
            self.ba = nn.ModuleList([CrossAttn(d, 4, s) for d, s in zip(dims, (8, 4, 1))])
            self.fuse = nn.ModuleList([nn.Conv2d(2 * d, d, 1) for d in dims])
        else:
            self.fuse = nn.ModuleList([nn.Conv2d(2 * d, d, 1) for d in dims])
    def forward(self, fa, fb):
        outs = []
        for i, (a, b) in enumerate(zip(fa, fb)):
            if self.mode == "cross":
                a2 = self.ab[i](a, b); b2 = self.ba[i](b, a)
                outs.append(self.fuse[i](torch.cat([a2, b2], 1)))
            else:
                outs.append(self.fuse[i](torch.cat([a, b], 1)))
        return outs


class Up(nn.Module):
    def __init__(self, cin, cskip, cout):
        super().__init__()
        self.up = nn.ConvTranspose2d(cin, cout, 2, stride=2)
        self.conv = DoubleConv(cout + cskip, cout)
    def forward(self, x, skip):
        x = self.up(x)
        if x.shape[-2:] != skip.shape[-2:]:
            x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
        return self.conv(torch.cat([x, skip], 1))


class Net(nn.Module):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant
        w = (24, 48, 96, 192, 256)
        if variant == "sar1":
            self.enc = Encoder(1, w); self.dec = self._mkdec(w)
        elif variant == "opt6":
            self.enc = Encoder(6, w); self.dec = self._mkdec(w)
        elif variant == "early7":
            self.enc = Encoder(7, w); self.dec = self._mkdec(w)
        elif variant in ("dual_concat", "dual_cross"):
            self.enc_s = Encoder(1, w); self.enc_o = Encoder(6, w)
            self.fuse = Fusion((96, 192, 256), mode="cross" if variant == "dual_cross" else "concat")
            self.dec = self._mkdec(w)
        else:
            raise ValueError(variant)
        self.head = nn.Conv2d(w[0], 1, 1)
        self.drop = nn.Dropout2d(0.2)

    def _mkdec(self, w):
        return nn.ModuleList([
            Up(w[4], w[3], 128), Up(128, w[2], 64), Up(64, w[1], 32), Up(32, w[0], 24)])

    def forward(self, xs, xo=None):
        if self.variant in ("sar1", "opt6", "early7"):
            feats = self.enc(xs)
            d = feats[4]
            for i, up in enumerate(self.dec):
                d = up(d, feats[3 - i])
        else:
            fs = self.enc_s(xs); fo = self.enc_o(xo)
            fused = self.fuse(fs[2:], fo[2:])  # scales e3,e4,e5
            feats = [fs[0], fs[1], fused[0], fused[1], fused[2]]
            d = feats[4]
            for i, up in enumerate(self.dec):
                d = up(d, feats[3 - i])
        d = self.drop(d)
        return self.head(d)


class FloodDS(Dataset):
    def __init__(self, sar, opt, lab, idx, stats, variant, train=True):
        self.sar, self.opt, self.lab, self.idx = sar, opt, lab, idx
        self.stats, self.variant, self.train = stats, variant, train
    def __len__(self): return len(self.idx)
    def __getitem__(self, i):
        k = int(self.idx[i])
        s = np.asarray(self.sar[k], np.float32) / 255.0
        o = np.asarray(self.opt[k], np.float32) / 255.0
        if o.ndim == 3 and o.shape[0] == 4:
            o = o.transpose(1, 2, 0)
        b, g, r, nir = o[..., 0], o[..., 1], o[..., 2], o[..., 3]
        ndwi = (g - nir) / (g + nir + 1e-6); ndvi = (nir - r) / (nir + r + 1e-6)
        o6 = np.stack([b, g, r, nir, ndwi, ndvi], -1)
        s = (s - self.stats["sar_mean"]) / self.stats["sar_std"]
        o6 = (o6 - np.array(self.stats["opt_mean"], np.float32)) / np.array(self.stats["opt_std"], np.float32)
        y = np.asarray(self.lab[k], np.float32)
        if self.train:
            kk = np.random.randint(0, 8)
            if self.variant in ("sar1", "opt6", "early7"):
                if self.variant == "sar1": x = s[..., None]
                elif self.variant == "opt6": x = o6
                else: x = np.concatenate([s[..., None], o6], -1)
                x, y = common.dihedral(x, y, kk)
                return torch.from_numpy(x).permute(2, 0, 1), torch.from_numpy(y)[None]
            else:
                s3, y = common.dihedral(s[..., None], y, kk)
                o6, _ = common.dihedral(o6, y, kk)
                return torch.from_numpy(s3).permute(2, 0, 1), torch.from_numpy(o6).permute(2, 0, 1), torch.from_numpy(y)[None]
        if self.variant in ("sar1", "opt6", "early7"):
            if self.variant == "sar1": x = s[..., None]
            elif self.variant == "opt6": x = o6
            else: x = np.concatenate([s[..., None], o6], -1)
            return torch.from_numpy(x).permute(2, 0, 1), torch.from_numpy(y)[None]
        return (torch.from_numpy(s[..., None]).permute(2, 0, 1),
                torch.from_numpy(o6).permute(2, 0, 1), torch.from_numpy(y)[None])


def dice_loss(logits, y):
    p = torch.sigmoid(logits)
    num = 2 * (p * y).sum(dim=(1, 2, 3)) + 1.0
    den = p.sum(dim=(1, 2, 3)) + y.sum(dim=(1, 2, 3)) + 1.0
    return 1 - (num / den).mean()


def evaluate(model, loader, device, thr=0.5):
    model.eval()
    inter = union = 0; tp = fp = fn = 0
    with torch.no_grad():
        for batch in loader:
            if len(batch) == 3: xs, xo, y = batch; xs, xo, y = xs.to(device), xo.to(device), y.to(device)
            else: xs, y = batch; xs, y = xs.to(device), y.to(device); xo = None
            logit = model(xs, xo)
            p = (torch.sigmoid(logit) >= thr).float()
            inter += float((p * y).sum()); union += float(((p + y) > 0).sum())
            tp += float((p * y).sum()); fp += float((p * (1 - y)).sum()); fn += float(((1 - p) * y).sum())
    iou = inter / (union + 1e-9)
    f1 = 2 * tp / (2 * tp + fp + fn + 1e-9)
    return float(iou), float(f1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=6e-4)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    tag = args.tag or f"{args.variant}_s{args.seed}"
    torch.manual_seed(args.seed); np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    sar, opt, lab, ids = common.load_cache()
    split = common.split_train_val()
    tr_idx, va_idx = split["train_idx"], split["val_idx"]
    if args.smoke:
        tr_idx, va_idx = tr_idx[:32], va_idx[:16]; args.epochs = 1
    stats = None
    # channel statistics from training patches
    stf = os.path.join(WORK, "chan_stats.json")
    if os.path.exists(stf):
        with open(stf) as f: stats = json.load(f)
    else:
        s, o, stats = common.make_inputs(sar, opt, np.array(tr_idx))
        with open(stf, "w") as f: json.dump(stats, f)
    ds_tr = FloodDS(sar, opt, lab, tr_idx, stats, args.variant, True)
    ds_va = FloodDS(sar, opt, lab, va_idx, stats, args.variant, False)
    dl_tr = DataLoader(ds_tr, batch_size=args.batch, shuffle=True, num_workers=0, drop_last=True)
    dl_va = DataLoader(ds_va, batch_size=args.batch, shuffle=False, num_workers=0)

    model = Net(args.variant).to(device)
    nparam = sum(p.numel() for p in model.parameters())
    optm = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optm, T_max=args.epochs, eta_min=args.lr * 0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    bce = nn.BCEWithLogitsLoss()
    best = -1; best_ep = -1; bad = 0
    logf = open(os.path.join(WORK, f"train_{tag}.jsonl"), "w", encoding="utf-8")
    t0 = time.time()
    print(f"[train] {tag} variant={args.variant} params={nparam/1e6:.2f}M train={len(tr_idx)} val={len(va_idx)}", flush=True)
    for ep in range(1, args.epochs + 1):
        model.train(); tot = 0; n = 0
        for batch in dl_tr:
            if len(batch) == 3: xs, xo, y = batch; xs, xo, y = xs.to(device), xo.to(device), y.to(device)
            else: xs, y = batch; xs, y = xs.to(device), y.to(device); xo = None
            optm.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                logit = model(xs, xo)
                loss = bce(logit, y) + dice_loss(logit, y)
            scaler.scale(loss).backward(); scaler.step(optm); scaler.update()
            tot += float(loss); n += 1
        sched.step()
        viou, vf1 = evaluate(model, dl_va, device)
        rec = dict(epoch=ep, loss=tot / max(n, 1), val_iou=viou, val_f1=vf1, lr=sched.get_last_lr()[0], t=round(time.time() - t0, 1))
        print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
        if viou > best:
            best, best_ep, bad = viou, ep, 0
            torch.save(model.state_dict(), os.path.join(WORK, f"p1_{tag}_best.pt"))
        else:
            bad += 1
            if bad >= 10: break
    logf.close()
    out = dict(tag=tag, variant=args.variant, seed=args.seed, params=nparam, best_val_iou=best,
               best_epoch=best_ep, epochs_run=ep, train_s=round(time.time() - t0, 1),
               split=dict(n_train=len(tr_idx), n_val=len(va_idx), val_blocks=split["val_blocks"]))
    common.jsave(out, f"p1_train_{tag}.json")
    print("[train] done", json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
