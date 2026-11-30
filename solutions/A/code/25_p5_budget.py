# -*- coding: utf-8 -*-
"""Why ten sites and not five or twenty?

The efficiency curve in p5_opt.json already reports cost and coverage for six
budgets. A reviewer is entitled to ask how P = 10 was chosen, and "it looked like
a knee" is not an answer. This script turns the curve into two explicit rules and
records which one the paper uses:

  1. marginal return per additional site, between consecutive budgets;
  2. the smallest budget at which every demand zone reaches at least half of its
     population within the 10 km coverage radius.

Rule 2 is the one we adopt, because the objective is explicitly a fairness
objective: a plan that leaves one zone at 5 percent coverage is not a smaller
version of the ten-site plan, it is a different and worse plan.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(HERE), "results")

with open(os.path.join(RES, "p5_opt.json"), encoding="utf-8") as f:
    opt = json.load(f)

curve = sorted(opt["efficiency_curve"], key=lambda r: r["P"])
rows = []
for i, r in enumerate(curve):
    row = dict(P=r["P"], total_dist=r["total_dist"], mean_dist_km=r["mean_dist_km"],
               coverage=r["coverage"], min_zone_cov=r["min_zone_cov"],
               max_zone_dist=r["max_zone_dist"])
    if i:
        p = curve[i - 1]
        dP = r["P"] - p["P"]
        row["d_dist_per_site"] = (p["total_dist"] - r["total_dist"]) / dP
        row["d_cov_per_site"] = (r["coverage"] - p["coverage"]) / dP
        row["d_minzone_per_site"] = (r["min_zone_cov"] - p["min_zone_cov"]) / dP
    rows.append(row)

# rule 2: smallest budget whose worst zone still reaches half its population at 10 km
half = [r for r in rows if r["min_zone_cov"] >= 0.5]
rule2 = half[0]["P"] if half else None
below = [r for r in rows if r["min_zone_cov"] < 0.5]
worst_below = min(below, key=lambda r: r["min_zone_cov"]) if below else None

# what the next budget buys: from the adopted P to the next one on the curve
adopted = [r for r in rows if r["P"] == 10]
nxt = [r for r in rows if r["P"] > 10]
prev = [r for r in rows if r["P"] < 10]

out = dict(
    rows=rows,
    rule="smallest budget whose every demand zone reaches at least half of its population within the 10 km radius",
    rule_budget=rule2,
    adopted_budget=10,
    min_zone_at_adopted=adopted[0]["min_zone_cov"] if adopted else None,
    worst_below_half=dict(P=worst_below["P"], min_zone_cov=worst_below["min_zone_cov"]) if worst_below else None,
    next_budget=dict(P=nxt[0]["P"], d_dist=nxt[0]["total_dist"] - adopted[0]["total_dist"],
                     d_cov=nxt[0]["coverage"] - adopted[0]["coverage"],
                     d_minzone=nxt[0]["min_zone_cov"] - adopted[0]["min_zone_cov"]) if (nxt and adopted) else None,
    prev_budget=dict(P=prev[-1]["P"], d_dist=adopted[0]["total_dist"] - prev[-1]["total_dist"],
                     d_cov=adopted[0]["coverage"] - prev[-1]["coverage"],
                     d_minzone=adopted[0]["min_zone_cov"] - prev[-1]["min_zone_cov"]) if (prev and adopted) else None,
)

with open(os.path.join(RES, "p5_budget.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print(f"{'P':>3} {'dist(M)':>9} {'mean km':>8} {'cov':>6} {'minzone':>8} {'dDist/site':>11} {'dMinzone/site':>14}")
for r in rows:
    print(f"{r['P']:>3} {r['total_dist']/1e6:>9.3f} {r['mean_dist_km']:>8.3f} {r['coverage']:>6.3f} "
          f"{r['min_zone_cov']:>8.4f} {r.get('d_dist_per_site', 0)/1e6:>11.3f} {r.get('d_minzone_per_site', 0):>14.4f}")
print(f"rule 2 -> smallest budget with every zone >= 0.5 : P = {rule2}")
print(f"adopted P = 10, min zone coverage = {out['min_zone_at_adopted']:.4f}")
