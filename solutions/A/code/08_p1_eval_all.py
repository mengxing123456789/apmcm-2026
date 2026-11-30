# -*- coding: utf-8 -*-
"""Run P1 evaluation for all variants and build the comparison table."""
import os, sys, json, subprocess, csv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
PY = sys.executable
EVAL = os.path.join(HERE, "02_p1_eval.py")

RUNS = [
    ("early7_s2026", "early7", 1),
    ("early7_s2027", "early7", 1),
    ("early7_s2028", "early7", 1),
    ("sar1_s2026", "sar1", 1),
    ("opt6_s2026", "opt6", 1),
    ("dual_concat_s2026", "dual_concat", 1),
    ("dual_concat_s2027", "dual_concat", 1),
    ("dual_concat_s2028", "dual_concat", 1),
    ("dual_cross_s2026", "dual_cross", 30),
    ("dual_cross_s2027", "dual_cross", 30),
    ("dual_cross_s2028", "dual_cross", 30),
]


def main():
    only = sys.argv[1:] or None
    for tag, variant, mc in RUNS:
        if only and tag not in only:
            continue
        fp = os.path.join(C.RES, f"p1_metrics_{tag}.json")
        if os.path.exists(fp) and not only:
            continue
        cmd = [PY, EVAL, "--tag", tag, "--variant", variant, "--mc", str(mc)]
        print("RUN", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(r.stdout[-800:], r.stderr[-800:], flush=True)
        if r.returncode != 0:
            raise SystemExit(f"eval failed {tag}: {r.returncode}")
    # table
    rows = []
    for tag, variant, mc in RUNS:
        fp = os.path.join(C.RES, f"p1_metrics_{tag}.json")
        if not os.path.exists(fp):
            continue
        m = json.load(open(fp, encoding="utf-8"))
        tr = json.load(open(os.path.join(C.RES, f"p1_train_{tag}.json"), encoding="utf-8"))
        rows.append(dict(model=tag, variant=variant, params=tr.get("params"), mc=m.get("mc_passes"),
                         agg_iou=m["agg_iou"], mean_iou=m["mean_iou"], median_iou=m["median_iou"],
                         f1=m["f1"], precision=m["precision"], recall=m["recall"],
                         area_rel_err_mean=m["area_rel_err_mean"], area_rel_err_median=m["area_rel_err_median"],
                         area_rel_err_p90=m["area_rel_err_p90"], total_bias=m["total_bias"], brier=m["brier"],
                         area_true_total=m["area_true_total"], area_pred_total=m["area_pred_total"]))
    if rows:
        with open(os.path.join(C.RES, "eval_table.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        json.dump(rows, open(os.path.join(C.RES, "eval_table.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
