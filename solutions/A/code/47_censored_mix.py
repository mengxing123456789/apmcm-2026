# -*- coding: utf-8 -*-
"""P3: left-censored two-component normal-mixture threshold (label-free).

WHY THIS EXISTS
---------------
The three Sentinel-1 products are display-stretched linear gamma0, clipped at
zero: every backscatter darker than the display floor sits at exactly 0.  We
showed elsewhere (``45_p3_decompose.py``) that those zeros are open water, not
missing data -- they are 200x more frequent inside OSM perennial water than
outside.  A clip spike is nevertheless fatal to Otsu: the mass at the boundary
pulls the threshold onto the spike, which is why Otsu classifies 23-26 % of the
scene as water.

The honest estimator for a clipped product is a mixture in which the clipped
value enters as *probability mass* rather than as a point density (left
censoring at c = 0):

    l(pi, mu_w, s_w, mu_l, s_l) = sum_{x_k > c} log[ pi phi(x_k; mu_w, s_w)
                                                  + (1-pi) phi(x_k; mu_l, s_l) ]
                                + n_c log[ pi Phi(c; mu_w, s_w)
                                         + (1-pi) Phi(c; mu_l, s_l) ],

and the water threshold is the minimum-error point T between the two means,
where the weighted densities cross:

    pi phi(T; mu_w, s_w) = (1 - pi) phi(T; mu_l, s_l),   mu_w < T < mu_l.

This is *label free*: OSM is not used to fit it, so agreement with the
OSM-calibrated headline (t* = 0.18) is an independent check rather than a
restatement.  Nothing here replaces the headline; the script only reports.

Output: results/p3_censored.json
"""
import os
import sys
import json
import numpy as np
from importlib import import_module
from scipy.stats import norm
from scipy.optimize import minimize
from rasterio.features import rasterize
import rasterio

sys.path.insert(0, os.path.dirname(__file__))
C = import_module('00_common')
P3 = import_module('04_p3_hengzhou')

DATES = P3.DATES
T_STAR = 0.18          # OSM-calibrated headline threshold (04_p3_hengzhou.py)
CLIP = 0.0             # display floor


def _nll(theta, x, n_clip):
    pi, mu_w, s_w, mu_l, s_l = theta
    if not (0.0 < pi < 1.0):
        return 1e12
    if s_w <= 1e-3 or s_l <= 1e-3:
        return 1e12
    if not (1e-3 < mu_w < mu_l < 3.0):
        return 1e12
    pw = norm.pdf(x, mu_w, s_w)
    pl = norm.pdf(x, mu_l, s_l)
    ll = np.log(np.maximum(pi * pw + (1.0 - pi) * pl, 1e-300)).sum()
    cw = norm.cdf(CLIP, mu_w, s_w)
    cl = norm.cdf(CLIP, mu_l, s_l)
    ll += n_clip * np.log(max(pi * cw + (1.0 - pi) * cl, 1e-300))
    return -ll


def _crossing(theta):
    """Minimum-error threshold: weighted densities equal, between the means."""
    pi, mu_w, s_w, mu_l, s_l = theta
    # The water component is broader than the land component (s_w > s_l), so the
    # root of pi*phi_w = (1-pi)*phi_l that separates the two modes sits *below*
    # mu_w, not between the means.  Scan the whole plausible range and take the
    # first sign change.
    lo = max(1e-4, mu_w - 8.0 * s_w)
    hi = min(3.0, mu_l + 4.0 * s_l)
    # f(T) = log[pi phi_w] - log[(1-pi) phi_l] is monotone increasing on
    # (mu_w, mu_l) because the water component dominates near mu_w.
    def f(t):
        return (np.log(pi) - np.log1p(-pi)
                + norm.logpdf(t, mu_w, s_w) - norm.logpdf(t, mu_l, s_l))
    grid = np.linspace(lo, hi, 400)
    vals = f(grid)
    idx = np.nonzero(np.sign(vals[:-1]) * np.sign(vals[1:]) <= 0)[0]
    if idx.size == 0:
        return float("nan")
    k = int(idx[0])
    a, b = float(grid[k]), float(grid[k + 1])
    for _ in range(200):
        mid = 0.5 * (a + b)
        if f(mid) < 0:
            a = mid
        else:
            b = mid
    return 0.5 * (a + b)


def fit_scene(v):
    x = v[np.isfinite(v)].ravel()
    n_clip_true = int((x <= CLIP).sum())
    n_total_true = int(x.size)
    n_clip = n_clip_true
    xa = x[x > CLIP]
    n_above = xa.size
    if xa.size > 60000:                       # subsample for speed
        rs = np.random.RandomState(2026)
        xa = xa[rs.choice(xa.size, 60000, replace=False)]
        n_clip = int(round(n_clip * xa.size / n_above))   # keep the mass ratio
    med = float(np.median(xa))
    q01, q05, q10, q50, q90 = np.percentile(xa, [1, 5, 10, 50, 90])
    # Water is the dark mode: initialise it *below* the tenth percentile, or the
    # optimiser parks it on the land peak (v ~ 0.6) and the weighted densities
    # never cross.
    best = None
    for pi0 in (0.03, 0.08, 0.2, 0.4):
        for mw0 in (max(q01, 1e-2), max(q05, 2e-2), max(q10, 5e-2)):
            for sw0 in (0.05, 0.15, 0.35):
                th0 = np.array([pi0, mw0, sw0, max(q50, mw0 + 0.05), 0.1])
                r = minimize(_nll, th0, args=(xa, n_clip), method="Nelder-Mead",
                             options=dict(maxiter=3000, xatol=1e-5, fatol=1e-7))
                if best is None or r.fun < best.fun:
                    best = r
    theta = best.x
    t = _crossing(theta)
    return dict(theta=[float(z) for z in theta], nll=float(best.fun),
                n_clip=n_clip_true, n_total=n_total_true,
                clip_share_pct=100.0 * n_clip_true / n_total_true,
                threshold=float(t),
                threshold_db=float(20.0 * (t - 1.0)),
                mu_w_db=float(20.0 * (theta[1] - 1.0)),
                mu_l_db=float(20.0 * (theta[3] - 1.0)),
                median_db=float(20.0 * (med - 1.0)))


def otsu(v):
    x = v[np.isfinite(v)].ravel()
    hist, edges = np.histogram(x, bins=512, range=(float(x.min()), float(x.max())))
    p = hist / hist.sum()
    centres = 0.5 * (edges[:-1] + edges[1:])
    w0 = np.cumsum(p)
    m0 = np.cumsum(p * centres)
    mt = m0[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        sb = (mt * w0 - m0) ** 2 / (w0 * (1 - w0))
    sb = np.nan_to_num(sb)
    return float(centres[int(np.argmax(sb))])


def main():
    V, H, meta = P3.read_scenes()
    shape = tuple(meta["shape"])
    px_km2 = meta["res"][0] * meta["res"][1] / 1e6
    with rasterio.open(P3.find_band(P3.SCENES[0][1], "VV")) as s:
        transform, bounds = s.transform, s.bounds
    osm = P3.osm_water_mask(shape, transform,
                            (bounds.left, bounds.bottom, bounds.right, bounds.top),
                            os.path.join(C.WORK, "p3_osm_water.npz"))

    out = {"dates": {}, "t_star": T_STAR, "note": __doc__.strip().splitlines()[0]}
    for dt in DATES:
        v = V[dt]
        fit = fit_scene(v)
        fit["otsu"] = otsu(v)
        for label, t in (("t_star", T_STAR), ("mixture", fit["threshold"]), ("otsu", fit["otsu"])):
            w = (v <= t)
            fit[f"water_km2_{label}"] = float(w.sum() * px_km2)
            fit[f"water_share_pct_{label}"] = float(100.0 * w.mean())
        if osm is not None:
            for label, t in (("t_star", T_STAR), ("mixture", fit["threshold"]), ("otsu", fit["otsu"])):
                w = (v <= t)
                tp = float((w & osm).sum())
                fp = float((w & ~osm).sum())
                fn = float((~w & osm).sum())
                prec = tp / max(tp + fp, 1e-9)
                rec = tp / max(tp + fn, 1e-9)
                fit[f"osm_{label}"] = dict(
                    precision=prec, recall=rec,
                    f1=2 * prec * rec / max(prec + rec, 1e-9),
                    iou=tp / max(tp + fp + fn, 1e-9))
        out["dates"][dt] = fit
        print(f"[{dt}] clip {fit['clip_share_pct']:.2f} %  T_mix {fit['threshold']:.4f} "
              f"({fit['threshold_db']:.2f} dB)  T_otsu {fit['otsu']:.4f}  "
              f"water {fit['water_km2_mixture']:.2f} vs {fit['water_km2_t_star']:.2f} km2")

    # new-flood area under the mixture rule, same 07-16 minus 07-04 convention
    def mask(dt, t):
        return V[dt] <= t
    tm = {dt: out["dates"][dt]["threshold"] for dt in DATES}
    res = {}
    for name, th in (("mixture", tm), ("t_star", {d: T_STAR for d in DATES})):
        late, early = "2026-07-16", "2026-07-04"
        # 5-pixel connected-component cleanup, same as the headline pipeline
        from scipy import ndimage
        new = mask(late, th[late]) & ~mask(early, th[early])
        lab, n = ndimage.label(new)
        if n:
            sizes = ndimage.sum(new, lab, range(1, n + 1))
            keep = np.isin(lab, np.nonzero(sizes >= 5)[0] + 1)
            new = keep
        res[name] = float(new.sum() * px_km2)
    out["new_flood_km2"] = res
    out["agreement_pct"] = float(100.0 * abs(res["mixture"] - res["t_star"]) / max(res["t_star"], 1e-9))
    print(f"new flood: mixture {res['mixture']:.2f} km2 vs t* {res['t_star']:.2f} km2 "
          f"({out['agreement_pct']:.1f} % apart)")

    path = os.path.join(C.RES, "p3_censored.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("wrote", path)


if __name__ == "__main__":
    main()
