# -*- coding: utf-8 -*-
"""Why uncertainty-adaptive thresholding cannot work on this data.

Script 15 tried a threshold that shifts with the per-image mean posterior standard
deviation.  It moved the score by 0.0001, i.e. nothing.  This script records the reason:
the per-image mean standard deviation has almost no spread across the validation set, so
there is no signal for an adaptive rule to key on.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

from members import ACTIVE as GOOD  # checkpoint set, see members.py


def main():
    stds = []
    for tag in GOOD:
        z = np.load(os.path.join(C.WORK, f"p1_probs_{tag}.npz"))
        stds.append(z["std"].astype(np.float32))
    S = np.mean(stds, 0)                       # (n, H, W)
    u = S.reshape(S.shape[0], -1).mean(1)      # per-image mean std
    flat = S.reshape(-1)
    out = dict(
        n=int(S.shape[0]),
        per_image=dict(min=float(u.min()), median=float(np.median(u)), max=float(u.max()),
                       mean=float(u.mean()), sd=float(u.std(ddof=0)),
                       cv=float(u.std(ddof=0) / u.mean()),
                       ratio_max_min=float(u.max() / max(u.min(), 1e-9))),
        per_pixel=dict(p01=float(np.percentile(flat, 1)), p50=float(np.percentile(flat, 50)),
                       p99=float(np.percentile(flat, 99)), max=float(flat.max())),
        note="per-image mean posterior std spans a narrow band, so an uncertainty-adaptive "
             "threshold has no cross-image signal to key on; script 15 measured the resulting "
             "gain at 0.0001 IoU.")
    with open(os.path.join(C.RES, "p1_std.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
