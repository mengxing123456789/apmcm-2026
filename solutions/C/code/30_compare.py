# -*- coding: utf-8 -*-
"""30_compare.py — Step 3: simulated vs observed fidelity, point by point.

Reads  results/p30_sim.json   (variants A_freefield / B_duct / C_hybrid / D_paramfree)
       results/p2_results.json, results/p2_empirical_means.csv, results/p2_distance_summary.csv,
       results/p2_threshold_ci_main.csv
Writes results/p30_compare.json

Everything is computed on the same seven distances and the same three channels that
code/common.py defines, with the composite being the ARITHMETIC mean of the three.
"""
import sys, io, json, warnings
warnings.filterwarnings("ignore")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
DIST = [4, 8, 16, 32, 64, 128, 256]
CALLS = ["flat", "mod", "tv"]
CH = ["spec", "amp", "env"]


def stats(sim, obs):
    s = np.asarray(sim, float); o = np.asarray(obs, float)
    d = s - o
    r = float(np.corrcoef(s, o)[0, 1]) if s.std() > 0 and o.std() > 0 else float("nan")
    return dict(rmse=float(np.sqrt((d ** 2).mean())), bias=float(d.mean()),
                pearson_r=r, max_abs_delta=float(np.abs(d).max()),
                mae=float(np.abs(d).mean()))


def d_at(curve, thr):
    """Last crossing of F >= thr on a log-distance grid (linear interpolation)."""
    d = np.array([float(k) for k in curve.keys()])
    f = np.array([curve[k] for k in d])
    o = np.argsort(d); d, f = d[o], f[o]
    for i in range(len(d) - 1, 0, -1):
        if f[i] < thr <= f[i - 1]:
            x0, x1 = np.log10(d[i - 1]), np.log10(d[i])
            y0, y1 = f[i - 1], f[i]
            return float(10 ** (x0 + (thr - y0) * (x1 - x0) / (y1 - y0)))
    return float("nan")


def main():
    sim = json.load(open(RES / "p30_sim.json", encoding="utf-8"))
    p2 = json.load(open(RES / "p2_results.json", encoding="utf-8"))
    ci = pd.read_csv(RES / "p2_threshold_ci_main.csv")

    obs = {}
    for c in CALLS:
        obs[c] = {ch: [] for ch in CH}
        obs[c]["composite"] = []
        for d in DIST:
            v = sim["sim"][c][str(d)]
            obs[c]["composite"].append(v["composite"])  # placeholder, replaced below
    # observed values come from the measured tables, not from the simulation
    emp = pd.read_csv(RES / "p2_empirical_means.csv")
    dsum = pd.read_csv(RES / "p2_distance_summary.csv")
    key = {"spectrogram": "spec", "spectrum": "amp", "envelope": "env"}
    for c in CALLS:
        for ch in CH:
            obs[c][ch] = []
        obs[c]["composite"] = []
        for d in DIST:
            for mm, short in key.items():
                q = emp[(emp["call_type"] == c) & (emp["metric"] == mm) & (emp["distance"] == d)]
                obs[c][short].append(float(q["mean"].iloc[0]))
            q = dsum[(dsum["call_type"] == c) & (dsum["distance"] == d)]
            obs[c]["composite"].append(float(q["mean"].iloc[0]))

    def curve(variant, c, ch="composite"):
        return {d: variant[c][str(d)][ch] for d in DIST}

    out = dict(schema="p30_compare/1",
               primary_variant="C_hybrid",
               composite_definition="arithmetic mean of spectrogram, spectrum, envelope",
               distances=DIST,
               per_call={}, ordering={}, residual_diagnosis={}, variants={})

    # ---------------- per call, primary variant
    for c in CALLS:
        s_c = [sim["sim"][c][str(d)]["composite"] for d in DIST]
        o_c = obs[c]["composite"]
        rec = dict(sim=[round(x, 6) for x in s_c], obs=[round(x, 6) for x in o_c],
                   composite=stats(s_c, o_c),
                   sim_drop_4_to_256=float(s_c[0] - s_c[-1]),
                   obs_drop_4_to_256=float(o_c[0] - o_c[-1]),
                   channels={})
        for ch in CH:
            s = [sim["sim"][c][str(d)][ch] for d in DIST]
            rec["channels"][ch] = dict(sim=[round(x, 6) for x in s],
                                       obs=[round(x, 6) for x in obs[c][ch]],
                                       **stats(s, obs[c][ch]))
        rec["d50_sim"] = d_at(curve(sim["sim"], c), 0.5)
        q = ci[(ci["call_type"] == c) & (ci["threshold"] == "d50")]
        rec["d50_obs"] = float(q["median"].iloc[0]) if len(q) else float("nan")
        rec["d50_diff_m"] = float(rec["d50_sim"] - rec["d50_obs"])
        out["per_call"][c] = rec

    # ---------------- ordering tests
    def order_desc(d):
        return [k for k, _ in sorted(d.items(), key=lambda z: -z[1])]

    lvl = {c: sim["sim"][c]["256"]["composite"] for c in CALLS}
    lvl_o = {c: obs[c]["composite"][-1] for c in CALLS}
    drop = {c: sim["sim"][c]["4"]["composite"] - sim["sim"][c]["256"]["composite"] for c in CALLS}
    drop_o = {c: obs[c]["composite"][0] - obs[c]["composite"][-1] for c in CALLS}
    d50 = {c: out["per_call"][c]["d50_sim"] for c in CALLS}
    d50_o = {c: out["per_call"][c]["d50_obs"] for c in CALLS}
    out["ordering"] = dict(
        level_at_256m=dict(sim={k: round(v, 4) for k, v in lvl.items()},
                           obs={k: round(v, 4) for k, v in lvl_o.items()},
                           sim_order=order_desc(lvl), obs_order=order_desc(lvl_o),
                           reproduces=order_desc(lvl) == order_desc(lvl_o)),
        drop_4_to_256m=dict(sim={k: round(v, 4) for k, v in drop.items()},
                            obs={k: round(v, 4) for k, v in drop_o.items()},
                            sim_order=order_desc(drop), obs_order=order_desc(drop_o),
                            reproduces=order_desc(drop) == order_desc(drop_o)),
        d50=dict(sim={k: round(v, 2) for k, v in d50.items()},
                 obs={k: round(v, 2) for k, v in d50_o.items()},
                 sim_order=order_desc(d50), obs_order=order_desc(d50_o),
                 reproduces=order_desc(d50) == order_desc(d50_o)),
    )
    out["ordering"]["n_reproduced"] = int(sum(
        out["ordering"][k]["reproduces"] for k in ("level_at_256m", "drop_4_to_256m", "d50")))

    def _rank(x):
        o = np.argsort(np.argsort(x)).astype(float)
        return o

    def _spear(a, b):
        return float(np.corrcoef(_rank(a), _rank(b))[0, 1])

    # partial-agreement detail: the headline claim in the paper is "mod is the most
    # durable, flat the fastest decaying", so those two facts are tested separately.
    det = {}
    for key, sd, od in (("level_at_256m", lvl, lvl_o), ("drop_4_to_256m", drop, drop_o),
                        ("d50", d50, d50_o)):
        sv = np.array([sd[c] for c in CALLS]); ov = np.array([od[c] for c in CALLS])
        det[key] = dict(
            spearman=_spear(sv, ov),
            flat_is_extreme_sim=bool(np.argmin(sv) == CALLS.index("flat") or
                                     np.argmax(sv) == CALLS.index("flat")),
            flat_is_extreme_obs=bool(np.argmin(ov) == CALLS.index("flat") or
                                     np.argmax(ov) == CALLS.index("flat")),
            mod_vs_tv_sim={c: round(sd[c], 4) for c in ("mod", "tv")},
            mod_vs_tv_obs={c: round(od[c], 4) for c in ("mod", "tv")},
            mod_tv_order_matches=bool((sd["mod"] > sd["tv"]) == (od["mod"] > od["tv"])),
        )
    det["flat_fastest_decay"] = dict(
        sim=bool(drop["flat"] == max(drop.values())),
        obs=bool(drop_o["flat"] == max(drop_o.values())),
        reproduces=bool((drop["flat"] == max(drop.values())) == (drop_o["flat"] == max(drop_o.values()))),
    )
    det["mod_most_durable"] = dict(
        sim=bool(d50["mod"] == max(d50.values())),
        obs=bool(d50_o["mod"] == max(d50_o.values())),
        reproduces=bool((d50["mod"] == max(d50.values())) == (d50_o["mod"] == max(d50_o.values()))),
    )
    out["ordering"]["detail"] = det

    # ---------------- residual diagnosis in three distance bands
    bands = dict(near=(4, 16), mid=(16, 64), far=(64, 256))
    for name, (lo, hi) in bands.items():
        res = []
        for c in CALLS:
            for i, d in enumerate(DIST):
                if lo <= d <= hi:
                    res.append(sim["sim"][c][str(d)]["composite"] - obs[c]["composite"][i])
        res = np.array(res)
        out["residual_diagnosis"][name] = dict(bias=float(res.mean()), rmse=float(np.sqrt((res ** 2).mean())),
                                               n=int(res.size))
    for c in CALLS:
        out["residual_diagnosis"].setdefault("per_call", {})[c] = {
            "near_bias": float(np.mean([sim["sim"][c][str(d)]["composite"] - obs[c]["composite"][i]
                                        for i, d in enumerate(DIST) if d <= 16])),
            "mid_bias": float(np.mean([sim["sim"][c][str(d)]["composite"] - obs[c]["composite"][i]
                                       for i, d in enumerate(DIST) if 16 < d <= 64])),
            "far_bias": float(np.mean([sim["sim"][c][str(d)]["composite"] - obs[c]["composite"][i]
                                       for i, d in enumerate(DIST) if d > 64])),
        }

    # ---------------- every variant against the same observed points
    for v in ["A_freefield", "B_duct", "C_hybrid", "D_paramfree", "E_no_variability"]:
        sv = sim["variants"][v]
        r = {}
        allsim, allobs = [], []
        for c in CALLS:
            s = [sv[c][str(d)]["composite"] for d in DIST]
            allsim += s; allobs += obs[c]["composite"]
            r[c] = stats(s, obs[c]["composite"])
        r["pooled"] = stats(allsim, allobs)
        r["curves"] = {c: [round(sv[c][str(d)]["composite"], 4) for d in DIST] for c in CALLS}
        out["variants"][v] = r

    # ---------------- headline
    pc = out["per_call"]
    out["headline"] = dict(
        primary_composite_rmse=float(np.sqrt(np.mean(
            [pc[c]["composite"]["rmse"] ** 2 for c in CALLS]))),
        primary_composite_bias=float(np.mean([pc[c]["composite"]["bias"] for c in CALLS])),
        best_call=min(CALLS, key=lambda c: pc[c]["composite"]["rmse"]),
        worst_call=max(CALLS, key=lambda c: pc[c]["composite"]["rmse"]),
    )

    (RES / "p30_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("composite rmse:", {c: round(pc[c]["composite"]["rmse"], 4) for c in CALLS})
    print("composite bias:", {c: round(pc[c]["composite"]["bias"], 4) for c in CALLS})
    print("pearson r     :", {c: round(pc[c]["composite"]["pearson_r"], 4) for c in CALLS})
    print("max|delta|    :", {c: round(pc[c]["composite"]["max_abs_delta"], 4) for c in CALLS})
    for ch in CH:
        print("  ch %-4s rmse %s" % (ch, {c: round(pc[c]["channels"][ch]["rmse"], 3) for c in CALLS}))
    print("ordering:", {k: (out["ordering"][k]["sim_order"], out["ordering"][k]["obs_order"],
                            out["ordering"][k]["reproduces"])
                        for k in ("level_at_256m", "drop_4_to_256m", "d50")})
    print("residual:", {k: {kk: round(vv, 3) for kk, vv in v.items() if kk != "n"}
                        for k, v in out["residual_diagnosis"].items() if k != "per_call"})
    print("variant pooled rmse:", {v: round(out["variants"][v]["pooled"]["rmse"], 4)
                                   for v in out["variants"]})
    print("wrote", (RES / "p30_compare.json").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
