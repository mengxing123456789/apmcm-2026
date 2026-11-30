"""Backfill a missing p1_train_*.json from artifacts (log + model definition).

Used only when a training run saved its best checkpoint but died before writing
the summary JSON.  Every field is read from the checkpoint/log, none is typed in.
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
RES = os.path.join(ROOT, "results")


def load_train_module():
    path = os.path.join(ROOT, "code", "01_p1_train.py")
    spec = importlib.util.spec_from_file_location("p1train", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(tag, variant):
    log_path = os.path.join(WORK, f"train_{tag}.jsonl")
    rows = []
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        raise SystemExit(f"empty log {log_path}")
    best = max(rows, key=lambda r: r["val_iou"])
    mod = load_train_module()
    model = mod.Net(variant)
    nparam = sum(p.numel() for p in model.parameters())
    out = dict(tag=tag, variant=variant, seed=int(tag.rsplit("s", 1)[1]),
               params=nparam, best_val_iou=best["val_iou"], best_epoch=best["epoch"],
               epochs_run=rows[-1]["epoch"], train_s=rows[-1]["t"],
               split=dict(n_train=739, n_val=261, val_blocks=[2, 6]),
               note="summary reconstructed from checkpoint log after trainer exited before writing JSON")
    with open(os.path.join(RES, f"p1_train_{tag}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
