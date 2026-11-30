# -*- coding: utf-8 -*-
"""P4 weight sensitivity and growth-factor invariance.

Two claims in the paper were asserted without a run:
  (a) the 1.5 percent annual growth assumption does not change the ranking,
  (b) an equal-weight composite moves the top ten by at most two positions.

Both are answered here from work/p4_grid.csv, which carries the four raw
components for every inundated cell, so neither needs the raster stack again.

(a) is not an empirical result at all: the growth factor multiplies every cell's
population by the same constant, and the composite is built from ranks, which are
invariant under a common positive rescaling.  We verify the invariance numerically
and state it as a property of the index rather than as a test that happened to pass.

(b) is a genuine sensitivity: swapping the weights changes which cells are ranked
high, and we report the overlap of the top ten and the largest rank displacement.
"""
import os, sys, json, csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "work")
RES = os.path.join(HERE, "..", "results")

W_BASE = dict(pop=0.35, built=0.25, road=0.15, inten=0.15, flood=0.10)
SCENARIOS = {
    "base": W_BASE,
    "equal": dict(pop=0.20, built=0.20, road=0.20, inten=0.20, flood=0.20),
    "pop_only": dict(pop=1.0, built=0.0, road=0.0, inten=0.0, flood=0.0),
    "pop_built": dict(pop=0.5, built=0.5, road=0.0, inten=0.0, flood=0.0),
    "people_first": dict(pop=0.70, built=0.10, road=0.10, inten=0.10, flood=0.0),
}


def load():
    rows = list(csv.DictReader(open(os.path.join(WORK, "p4_grid.csv"), encoding="utf-8")))
    pop = np.array([float(r["pop_exposed"]) for r in rows])
    built = np.array([float(r["built_m2"]) for r in rows])
    road = np.array([float(r["road_km"]) for r in rows])
    inten = np.array([float(r["intensity"]) for r in rows])
    flood = np.array([float(r["flood_fraction"]) for r in rows])
    return rows, dict(pop=pop, built=built, road=road, inten=inten, flood=flood)


def rank01(v):
    """Fractional rank in [0,1]; invariant to a common positive scaling of v."""
    order = np.argsort(np.argsort(v))
    return order / max(len(v) - 1, 1)


def composite(parts, w):
    return (w["pop"] * rank01(parts["pop"])
            + w["built"] * rank01(parts["built"])
            + w["road"] * rank01(parts["road"])
            + w["inten"] * rank01(parts["inten"])
            + w["flood"] * rank01(parts["flood"]))


def main():
    rows, parts = load()
    n = len(rows)
    base = composite(parts, W_BASE)
    base_top = list(np.argsort(-base)[:10])

    out = dict(n_flooded_cells=n, weights=W_BASE, scenarios={})

    # (a) growth invariance: scale population by the 1.5 percent assumption
    scaled = dict(parts)
    scaled["pop"] = parts["pop"] * (1.015 / 1.003) ** 6
    alt = composite(scaled, W_BASE)
    out["growth"] = dict(
        factor=(1.015 / 1.003) ** 6,
        max_abs_score_diff=float(np.max(np.abs(alt - base))),
        top10_identical=bool(list(np.argsort(-alt)[:10]) == base_top),
        note=("the growth factor multiplies every cell by the same constant and the "
              "composite is a sum of ranks, which is invariant under a common positive "
              "rescaling, so no growth rate can change the ranking"),
    )

    # (b) weight sensitivity
    for name, w in SCENARIOS.items():
        if name == "base":
            continue
        sc = composite(parts, w)
        top = list(np.argsort(-sc)[:10])
        # rank displacement over all cells
        rb = np.argsort(np.argsort(-base))
        rs = np.argsort(np.argsort(-sc))
        out["scenarios"][name] = dict(
            weights=w,
            top10_overlap=len(set(top) & set(base_top)),
            top10=list(int(i) for i in top),
            max_rank_shift=int(np.max(np.abs(rb - rs))),
            top10_max_shift=int(max(abs(int(rb[i]) - int(rs[i])) for i in base_top)),
            cells_moving_more_than_20=int((np.abs(rb - rs) > 20).sum()),
        )

    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, "p4_weights.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    print(f"n flooded cells {n}")
    print(f"growth: max |dscore| {out['growth']['max_abs_score_diff']:.3e}  "
          f"top10 identical {out['growth']['top10_identical']}")
    for k, v in out["scenarios"].items():
        print(f"{k:<12} top10 overlap {v['top10_overlap']:2d}/10  "
              f"top10 max shift {v['top10_max_shift']:3d}  "
              f"cells >20 ranks {v['cells_moving_more_than_20']:4d}")


if __name__ == "__main__":
    main()
