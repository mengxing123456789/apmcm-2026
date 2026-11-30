# -*- coding: utf-8 -*-
"""Table for the ensemble / decision-rule / area-estimator experiments."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
OUT = os.path.join(os.path.dirname(HERE), "tables", "tab_p1_ens.tex")


def rd(n):
    return json.load(open(os.path.join(C.RES, n), encoding="utf-8"))


def main():
    ens = rd("p1_ensemble.json")
    sin = {r["name"]: r for r in ens["single"]}
    ad = rd("p1_adaptive.json")
    est = {r["name"]: r for r in rd("p1_area_estimator.json")["estimators"]}
    am = {r["name"]: r for r in rd("p1_area_metrics.json")["rows"]}
    gl = {r["t0"]: r for r in ad["global"]}
    hy = {(r["lo"], r["hi"]): r for r in ad["hysteresis"]}

    rows = []

    def row(name, d, extra=""):
        rows.append((name,
                     f"{d['agg_iou']:.4f}",
                     f"{d['mean_iou']:.4f}",
                     f"{d['area_rel_err_mean'] * 100:.1f}",
                     f"{d['total_bias']:+.4f}",
                     f"{d['brier']:.4f}",
                     extra))

    row("Best single model", sin[max((k for k in sin if not k.startswith("ens")),
                                     key=lambda k: sin[k]["agg_iou"])])
    row("Ensemble, six fusion models", sin["ens_all_good"])
    row("Ensemble, plus both ablations", sin["ens_everything"])
    row("Global threshold, 0.55", gl[0.55])
    row("Hysteresis, 0.5/0.8", hy[(0.5, 0.8)])
    row("Uncertainty-adaptive", max(ad["adaptive"], key=lambda r: r["agg_iou"]))
    row("Area from calibrated soft sum", {
        "agg_iou": float("nan"), "mean_iou": float("nan"),
        "area_rel_err_mean": est["calibrated_soft"]["area_rel_err_mean"],
        "total_bias": est["calibrated_soft"]["total_bias"],
        "brier": float("nan")})

    lines = [r"\begin{table}[H]", r"\centering", r"\small",
             r"\caption{Interventions that reuse the six trained checkpoints on the same 261 "
             r"validation patches. The last row estimates area from the probability map "
             r"instead of thresholding it, so IoU and the Brier score are not defined for it.}",
             r"\label{tab:p1ens}",
             r"\begin{tabular}{lccccc}", r"\toprule",
             r"Setting & Aggregate IoU & Mean IoU & Mean area error (\%) & Total bias & Brier \\",
             r"\midrule"]
    for name, iou, miou, err, bias, brier, _ in rows:
        def f(x):
            return "--" if x == "nan" else x
        lines.append(f"{name} & {f(iou)} & {f(miou)} & {err} & {bias} & {f(brier)} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    io_open = open(OUT, "w", encoding="utf-8", newline="\n")
    io_open.write("\n".join(lines))
    io_open.close()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
