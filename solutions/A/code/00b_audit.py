# -*- coding: utf-8 -*-
"""Audit the cached dataset and write results/data_audit.json (all paper data facts)."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

sar, opt, lab, ids = C.load_cache()
pos = (lab > 0).reshape(len(lab), -1).mean(1)
sat = (sar >= 255)
flood = lab > 0
out = dict(
    n_patches=int(len(lab)), patch_size=int(lab.shape[1]), n_channels_sar=int(sar.shape[1]) if sar.ndim == 4 else 1,
    n_channels_optical=int(opt.shape[1]), ids=[int(ids.min()), int(ids.max())],
    positive_rate=dict(mean=float(pos.mean()), median=float(np.median(pos)), p95=float(np.percentile(pos, 95)),
                       min=float(pos.min()), max=float(pos.max())),
    all_negative=int((pos == 0).sum()), above_99=int((pos > 0.99).sum()),
    sar_saturated=dict(overall_pct=float(sat.mean() * 100),
                       flood_pct=float(sat[flood].mean() * 100) if flood.any() else None,
                       nonflood_pct=float(sat[~flood].mean() * 100)),
    sar_zero_pct=float((sar == 0).mean() * 100),
    optical_zero_pct=float((opt == 0).all(axis=1).mean() * 100) if opt.ndim == 4 else None,
    label_values=[int(x) for x in np.unique(lab)],
    split={k: (v if not isinstance(v, list) else len(v)) for k, v in C.split_train_val().items() if k != "val_idx"},
)
C.jsave(out, "data_audit.json")
print(json.dumps(out, indent=2, ensure_ascii=False))
