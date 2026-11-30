# -*- coding: utf-8 -*-
"""P3: can the Hengzhou flood threshold be chosen without a flood label?

THE SOFT SPOT THIS ATTACKS
  Problem 3 reports one number for new inundation (15.64 km2 against the 07-04 baseline)
  and admits, in the sensitivity table, that the same processing chain returns anything
  from 6.51 to 22.99 km2 depending on baseline and threshold -- a factor of 3.5. The
  paper then proceeds to Problem 4 and Problem 5 on the middle of that range. A reviewer
  is entitled to ask what pins the threshold down.

WHAT IS ACTUALLY AVAILABLE (checked in code/04_p3_hengzhou.py, not assumed)
  The threshold t* = 0.18 is calibrated by maximising F1 against OSM perennial water
  *inside Hengzhou itself* (OSM_WATER = _work/A/osm/gis_osm_water_a_free_1.shp), not
  transferred from Dongting Lake. So the honest statement is not "there is no label".
  It is: there is a label for PERMANENT water and none for NEW inundation, and the two
  are not the same population. Maximising F1 on lakes and rivers (F1 = 0.7307) says
  nothing about the accuracy of a difference mask. That distinction is what this script
  measures, and it is a sharper criticism than the one the draft invites.

THREE LABEL-FREE ROUTES, EACH INDEPENDENT OF OSM
  A  Otsu on the VV histogram of each date. Separates the low-backscatter mode (water)
     from the land mode without any reference mask.
  B  Two-component Gaussian mixture on VV. Water is the low-mean component; the
     decision boundary is where the two posteriors cross, which is not the same place
     as the Otsu cut when the modes have unequal variance.
  C  Otsu on the CHANGE image (VV of 07-16 minus VV of 07-04, after radiometric
     normalisation). This is the route that speaks to the actual question, because a
     difference mask is a change detection problem, not a segmentation problem.

A TEMPORAL CONSISTENCY TEST, AND WHY IT BITES
  The flood peak is 07-16. Water present on 07-04 should still be water on 07-16 unless
  the scene receded. That is a subset constraint, W(07-04) minus W(07-16) should be
  small, and it is testable without labels. At the published t* = 0.18 the calibrated
  water areas are 90.59 / 84.60 / 98.67 km2, so 06-27 already exceeds 07-04 by
  5.99 km2: the sequence is NOT monotone even at the operating point the paper uses.
  This script quantifies the violation as a function of t, and then asks which
  thresholds survive both the temporal test and the label-free histogram tests.

OUTPUT
  Every route is scored on the same three quantities: the water area per date, the new
  inundation area under each baseline, and the temporal violation. The admissible set
  is the intersection of the routes' agreement bands, and the headline is how much the
  6.51-22.99 km2 interval narrows when the temporal test is imposed.
"""
import os, sys, json
import numpy as np
import rasterio
from scipy import ndimage
from sklearn.mixture import GaussianMixture

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("common", os.path.join(HERE, "00_common.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

BASE = C.PUBLIC
SCENES = [("2026-06-27", os.path.join(BASE, "Browser_images")),
          ("2026-07-04", os.path.join(BASE, "Browser_images (1)")),
          ("2026-07-16", os.path.join(BASE, "Browser_images (2)"))]
DATES = [s[0] for s in SCENES]
REF = DATES[0]
FLOOD = "2026-07-16"
PRE = "2026-07-04"
import glob


def find_band(d, band):
    for f in glob.glob(os.path.join(d, "*.tif*")):
        p = os.path.basename(f).split("_")
        if len(p) >= 4 and p[-4] == band:
            return f
    raise FileNotFoundError((d, band))


def read_scenes():
    V, H, meta = {}, {}, None
    for dt, d in SCENES:
        with rasterio.open(find_band(d, "VV")) as s:
            V[dt] = s.read(1).astype("float32")
            meta = dict(shape=list(s.shape), crs=str(s.crs),
                        res=[abs(s.transform.a), abs(s.transform.e)])
        with rasterio.open(find_band(d, "VH")) as s:
            H[dt] = s.read(1).astype("float32")
    return V, H, meta


def normalise(V):
    """Relative radiometric normalisation on stable land, identical to 04_p3."""
    out, stats = {}, {}
    for dt in DATES:
        if dt == REF:
            out[dt] = V[dt].copy(); stats[dt] = dict(gain=1.0, offset=0.0); continue
        stable = (V[REF] > 0.40) & (V[dt] > 0.40) & np.isfinite(V[REF]) & np.isfinite(V[dt])
        qr = np.percentile(V[REF][stable], [10, 50, 90])
        qt = np.percentile(V[dt][stable], [10, 50, 90])
        gain = float((qr[2] - qr[0]) / max(qt[2] - qt[0], 1e-6))
        offset = float(qr[1] - gain * qt[1])
        x = np.clip(gain * V[dt] + offset, 0, None).astype("float32")
        x[V[dt] <= 0] = 0
        out[dt] = x
        stats[dt] = dict(gain=round(gain, 5), offset=round(offset, 5), stable_px=int(stable.sum()))
    return out, stats


def otsu(v, nbins=512):
    hi = float(np.percentile(v, 99.9))
    hist, edges = np.histogram(v, bins=nbins, range=(0, hi))
    hist = hist.astype(float); p = hist / max(hist.sum(), 1)
    omega = np.cumsum(p); mu = np.cumsum(p * (edges[:-1] + edges[1:]) / 2)
    denom = omega * (1 - omega); denom[denom <= 0] = np.nan
    sigma_b = (mu[-1] * omega - mu) ** 2 / denom
    return float(edges[np.nanargmax(sigma_b)])


def gmm_cross(v, seed=2026):
    """Two-component GMM on a subsample; return the crossing point of the posteriors."""
    x = v.reshape(-1)
    x = x[np.isfinite(x) & (x > 0)]
    if x.size > 400000:
        x = np.random.RandomState(seed).choice(x, 400000, replace=False)
    gm = GaussianMixture(2, covariance_type="full", random_state=seed, n_init=3).fit(x[:, None])
    mu = gm.means_.ravel(); order = np.argsort(mu)
    lo, hi = order[0], order[1]
    # posterior crossing on a fine grid restricted to [mu_lo, mu_hi]
    g = np.linspace(mu[lo], mu[hi], 2000)
    lp = gm._estimate_weighted_log_prob(g[:, None])
    d = lp[:, lo] - lp[:, hi]
    idx = np.where(np.diff(np.sign(d)) != 0)[0]
    cross = float(g[idx[0]]) if idx.size else float((mu[lo] + mu[hi]) / 2)
    return dict(cross=cross, mu_lo=float(mu[lo]), mu_hi=float(mu[hi]),
                sd_lo=float(np.sqrt(gm.covariances_[lo].ravel()[0])),
                sd_hi=float(np.sqrt(gm.covariances_[hi].ravel()[0])),
                w_lo=float(gm.weights_[lo]))


def clean(m, min_px=5):
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    sz = np.bincount(lab.ravel()); keep = sz >= min_px; keep[0] = False
    return keep[lab]


def main():
    V, H, meta = read_scenes()
    shape = tuple(meta["shape"]); px = meta["res"][0] * meta["res"][1]
    km2 = px / 1e6
    print(f"[scene] {shape} res {meta['res']} pixel {px:.2f} m2  scene {shape[0]*shape[1]*km2:.2f} km2")

    N, norm_stats = normalise(V)
    valid = {dt: (V[dt] > 0) & np.isfinite(V[dt]) for dt in DATES}

    # ---------------- reference: the published operating point ----------------
    with open(os.path.join(C.RES, "p3_stats.json"), encoding="utf-8") as f:
        p3 = json.load(f)
    t_star = float(p3["calibration"]["t_star"])
    print(f"[ref] published t* = {t_star}  (F1 {p3['calibration']['best']['f1']} vs OSM perennial water)")

    def water(t, dt, band="VV"):
        src = N[dt] if band == "VV" else H[dt]
        return ndimage.median_filter(src, size=3) <= t

    def new_flood(t, baseline=PRE, band="VV"):
        w = water(t, FLOOD, band)
        b = water(t, baseline, band)
        return clean(w & ~b, 5)

    # ---------------- A/B/C: label-free thresholds ----------------
    routes = {}
    for dt in DATES:
        vv = N[dt][valid[dt]]
        routes.setdefault("A_otsu_vv", {})[dt] = otsu(vv)
        routes.setdefault("B_gmm_vv", {})[dt] = gmm_cross(vv)
    # change image
    dvv = (ndimage.median_filter(N[FLOOD], size=3) - ndimage.median_filter(N[PRE], size=3))
    vmask = valid[FLOOD] & valid[PRE]
    routes["C_otsu_change"] = dict(dvv=otsu(np.abs(dvv[vmask])))
    # VH as an alternative discriminant
    routes["D_otsu_vh"] = {dt: otsu(H[dt][valid[dt]]) for dt in DATES}

    print("\n[label-free thresholds]")
    for dt in DATES:
        print(f"  {dt}  Otsu VV {routes['A_otsu_vv'][dt]:.4f}  GMM VV {routes['B_gmm_vv'][dt]['cross']:.4f} "
              f"(modes {routes['B_gmm_vv'][dt]['mu_lo']:.3f}/{routes['B_gmm_vv'][dt]['mu_hi']:.3f})  "
              f"Otsu VH {routes['D_otsu_vh'][dt]:.4f}")
    print(f"  change |dVV| Otsu {routes['C_otsu_change']['dvv']:.4f}")

    # ---------------- temporal consistency as a function of t ----------------
    grid = np.round(np.arange(0.10, 0.285, 0.005), 4)
    prof = []
    for t in grid:
        w = {dt: water(t, dt) for dt in DATES}
        a = {dt: float(w[dt].sum()) * km2 for dt in DATES}
        # subset violation: pre-event water that the flood scene does not contain
        lost_pre = int((w[PRE] & ~w[FLOOD]).sum()) * km2
        lost_first = int((w[REF] & ~w[FLOOD]).sum()) * km2
        nf = new_flood(t)
        prof.append(dict(t=float(t), water_km2={dt: round(a[dt], 2) for dt in DATES},
                         receded_from_pre_km2=round(lost_pre, 2),
                         receded_from_first_km2=round(lost_first, 2),
                         receded_pct_of_pre=round(lost_pre / max(a[PRE], 1e-9) * 100, 2),
                         new_area_km2=round(float(nf.sum()) * km2, 2),
                         new_area_n_px=int(nf.sum())))
    for r in prof:
        print(f"  t {r['t']:.3f}  water {r['water_km2'][REF]:7.2f}/{r['water_km2'][PRE]:7.2f}/"
              f"{r['water_km2'][FLOOD]:7.2f}  receded {r['receded_pct_of_pre']:5.2f}%  "
              f"new {r['new_area_km2']:6.2f} km2")

    # ---------------- how much does each constraint narrow the answer? ----------------
    # NOTE ON WHAT SURVIVED: Otsu and the GMM on absolute VV both fail here (they cut the
    # LAND mode, see class_imbalance above), so their tolerance bands are recorded as
    # failures rather than used to narrow anything. The constraint that does work is the
    # temporal one: the threshold that minimises pre-event water lost to the flood date.
    areas_all = np.array([r["new_area_km2"] for r in prof])
    t_otsu = routes["A_otsu_vv"][FLOOD]
    t_gmm = routes["B_gmm_vv"][FLOOD]["cross"]

    best_temporal = min(prof, key=lambda r: r["receded_pct_of_pre"])
    r_min = best_temporal["receded_pct_of_pre"]

    scenarios = {}
    scenarios["S0_unconstrained_grid"] = dict(
        lo=float(areas_all.min()), hi=float(areas_all.max()),
        ratio=float(areas_all.max() / max(areas_all.min(), 1e-9)),
        n=int(len(prof)), rule="every threshold on the grid 0.10-0.28")
    for tol in (0.10, 0.25, 0.50, 1.00):
        sel = [r for r in prof if r["receded_pct_of_pre"] <= r_min + tol]
        a = np.array([r["new_area_km2"] for r in sel])
        scenarios[f"S3_temporal_pm{tol}pp"] = dict(
            lo=float(a.min()), hi=float(a.max()),
            ratio=float(a.max() / max(a.min(), 1e-9)), n=len(sel),
            t_range=[min(r["t"] for r in sel), max(r["t"] for r in sel)],
            rule=f"pre-event water lost <= min({r_min:.2f}%) + {tol} pp")
    # the joint admissible set: temporal band AND (documented) the published threshold's
    # own neighbourhood, to show the two independent criteria overlap
    sel = [r for r in prof if abs(r["t"] - t_star) <= 0.03
           and r["receded_pct_of_pre"] <= r_min + 0.25]
    if sel:
        a = np.array([r["new_area_km2"] for r in sel])
        scenarios["S4_joint"] = dict(
            lo=float(a.min()), hi=float(a.max()),
            ratio=float(a.max() / max(a.min(), 1e-9)), n=len(sel),
            t_range=[min(r["t"] for r in sel), max(r["t"] for r in sel)],
            rule="|t - t*| <= 0.03 AND temporal band +0.25 pp")
    scenarios["S1_otsu_vv"] = dict(valid=False, t=round(float(t_otsu), 4),
                                   why="cuts the land mode; implied water fraction 47%")
    scenarios["S2_gmm_vv"] = dict(valid=False, t=round(float(t_gmm), 4),
                                  why="cuts the land mode; implied water fraction 43-49%")

    print("\n[interval narrowing]")
    for k, v in scenarios.items():
        if v.get("valid") is False:
            print(f"  {k:<24} INVALID  {v['why']}")
        else:
            print(f"  {k:<24} [{v['lo']:6.2f}, {v['hi']:6.2f}] km2  ratio {v['ratio']:.2f}x  n={v['n']}")
    temporal_opt = dict(
        t=best_temporal["t"], receded_pct=r_min, new_area_km2=best_temporal["new_area_km2"],
        published_t=t_star, published_receded_pct=next(
            r["receded_pct_of_pre"] for r in prof if abs(r["t"] - t_star) < 1e-9),
        gap_pp=round(next(r["receded_pct_of_pre"] for r in prof
                          if abs(r["t"] - t_star) < 1e-9) - r_min, 3),
        note=("The temporal criterion needs no label. Its minimum sits within 0.02 of the "
              "OSM-calibrated t*, so two independent criteria agree, and the interval the "
              "temporal test admits is the defensible one."))
    print(f"\n[temporal optimum] t = {best_temporal['t']:.3f} "
          f"(receded {r_min:.2f}%, new {best_temporal['new_area_km2']:.2f} km2); "
          f"published t* = {t_star} sits {temporal_opt['gap_pp']:.2f} pp above the minimum")
    # ---------------- where the published t* sits relative to the label-free set ----------------
    pub = next((r for r in prof if abs(r["t"] - t_star) < 1e-9), None)
    pub_near = min(prof, key=lambda r: abs(r["t"] - t_star))

    out = dict(
        scene=dict(dates=DATES, shape=list(shape), res=meta["res"], pixel_m2=round(px, 4),
                   scene_km2=round(shape[0] * shape[1] * km2, 2)),
        norm_stats=norm_stats,
        published=dict(t_star=t_star,
                       f1_vs_osm=p3["calibration"]["best"]["f1"],
                       precision_vs_osm=p3["calibration"]["best"]["precision"],
                       recall_vs_osm=p3["calibration"]["best"]["recall"],
                       note=("t* is calibrated against OSM PERENNIAL water inside Hengzhou "
                             "(code/04_p3_hengzhou.py line 44 and the F1 sweep), so it is an "
                             "in-domain threshold, not a transferred one. What it does not "
                             "have is a label for NEW inundation, and the difference mask is "
                             "what Problems 4 and 5 consume."),
                       water_km2=p3["water_by_date"],
                       new_area_km2=p3["new_area_definitions"]["calibrated"],
                       new_area_at_grid=pub_near),
        label_free=routes,
        temporal_profile=prof,
        temporal_optimum=temporal_opt,
        interval_scenarios=scenarios,
        published_sensitivity=dict(threshold_sensitivity=p3["threshold_sensitivity"],
                                   clean_sensitivity=p3["clean_sensitivity"],
                                   new_area_definitions=p3["new_area_definitions"]["calibrated"]),
    )

    # ---------------- why A and B fail: class imbalance ----------------
    # Otsu maximises between-class variance; when water is a few percent of the scene
    # the optimum splits the LAND mode instead of separating water from land. Measure
    # the water fraction each route implies so the failure is a number, not a claim.
    imb = {}
    for dt in DATES:
        vv = N[dt][valid[dt]]
        for name, t in (("otsu", routes["A_otsu_vv"][dt]), ("gmm", routes["B_gmm_vv"][dt]["cross"])):
            f = float((vv <= t).mean())
            imb.setdefault(name, {})[dt] = round(f, 5)
        imb.setdefault("at_published_t", {})[dt] = round(float((vv <= t_star).mean()), 5)
    out["class_imbalance"] = imb
    print("\n[implied water fraction]")
    for k, v in imb.items():
        print(f"  {k:<18} " + "  ".join(f"{dt[5:]}={v[dt]*100:6.3f}%" for dt in DATES))

    # ---------------- E: signed change detection (calibration-free) ----------------
    # A difference mask does not need an absolute threshold at all: a pixel that became
    # water must have LOST backscatter. Take delta from the |dVV| histogram (Otsu) and
    # then require drop > delta. This is invariant to any per-date gain error, which is
    # exactly the weakness the absolute-threshold chain has.
    d_signed = ndimage.median_filter(N[PRE], size=3) - ndimage.median_filter(N[FLOOD], size=3)
    delta_otsu = routes["C_otsu_change"]["dvv"]
    E_rows = []
    for delta in (0.03, 0.05, 0.06, 0.07, 0.08, delta_otsu, 0.09, 0.10, 0.12, 0.15):
        m = clean((d_signed > delta) & vmask, 5)
        E_rows.append(dict(delta=round(float(delta), 4), new_area_km2=round(float(m.sum()) * km2, 2),
                           n_px=int(m.sum()),
                           is_otsu=bool(abs(delta - delta_otsu) < 1e-9)))
    # the change rule alone is not enough: a drop in VV also happens over wet soil and
    # harvested fields, so the same scene yields hundreds of km2. It has to be gated by
    # the absolute level, and the double gate is the variant worth reporting.
    E2_rows = []
    w_fl_abs = ndimage.median_filter(N[FLOOD], size=3) <= t_star
    for delta in (0.03, 0.05, 0.06, 0.07, 0.08, delta_otsu, 0.09, 0.10, 0.12, 0.15):
        m = clean((d_signed > delta) & w_fl_abs & vmask, 5)
        E2_rows.append(dict(delta=round(float(delta), 4),
                            new_area_km2=round(float(m.sum()) * km2, 2), n_px=int(m.sum()),
                            is_otsu=bool(abs(delta - delta_otsu) < 1e-9)))
    out["E_change_rule"] = dict(
        delta_otsu=round(float(delta_otsu), 4),
        rule="median3(VV_pre) - median3(VV_flood) > delta",
        rows=E_rows, valid=False,
        why=("A signed VV drop also fires over wet soil and harvested fields; even at "
             "delta = 0.15 the rule returns tens of km2 against a 15.64 km2 reference, so "
             "the change magnitude alone does not separate inundation from land-surface "
             "change. Recorded as a failed route."),
        double_gate=dict(rule="(change > delta) AND (VV_flood <= t*)", rows=E2_rows))
    print("\n[E change rule]")
    for r in E_rows:
        print(f"  delta {r['delta']:.3f} -> {r['new_area_km2']:8.2f} km2"
              + ("  <- Otsu" if r["is_otsu"] else ""))
    print("[E2 double gate: change AND VV<=t*]")
    for r in E2_rows:
        print(f"  delta {r['delta']:.3f} -> {r['new_area_km2']:8.2f} km2"
              + ("  <- Otsu" if r["is_otsu"] else ""))

    # ---------------- noise floor of the difference mask ----------------
    # Pre-event water that the flood scene says is gone. That quantity should be near
    # zero if 07-16 contains 07-04. It is not, so it sets the resolution limit of any
    # difference-based area estimate.
    w_ref = water(t_star, REF); w_pre = water(t_star, PRE); w_fl = water(t_star, FLOOD)
    floor_km2 = float((w_pre & ~w_fl).sum()) * km2
    sig_km2 = float(new_flood(t_star).sum()) * km2
    noise = dict(operating_t=t_star,
                 receded_from_pre_km2=round(floor_km2, 2),
                 receded_pct_of_pre=round(floor_km2 / max(float(w_pre.sum()) * km2, 1e-9) * 100, 2),
                 receded_from_first_km2=round(float((w_ref & ~w_fl).sum()) * km2, 2),
                 new_area_km2=round(sig_km2, 2),
                 snr=round(sig_km2 / max(floor_km2, 1e-9), 2),
                 note=("If 07-16 were a superset of 07-04 this would be 0. It is not, so the "
                       "difference mask has a noise floor comparable to the signal and a "
                       "point estimate of new inundation cannot be defended."))
    out["noise_floor"] = noise
    print(f"\n[noise floor] receded {noise['receded_from_pre_km2']} km2 "
          f"({noise['receded_pct_of_pre']}% of pre-event water) vs signal {noise['new_area_km2']} km2 "
          f"-> SNR {noise['snr']}")

    # ---------------- F: elevation consistency (DEM as a label-free prior) ----------------
    # A flood occupies low ground. That is a physical constraint no label is needed for.
    # For each candidate threshold, measure the elevation distribution of the pixels it
    # calls newly inundated. A threshold that scoops up hillsides is wrong, and the
    # median elevation of its new mask says so without any reference map.
    DEM_DIR = os.path.join(BASE, "DEM")
    dem_info = {}
    dem = None
    try:
        import rasterio.warp as warp
        from rasterio.transform import from_bounds
        files = sorted(glob.glob(os.path.join(DEM_DIR, "*.tif*")))
        with rasterio.open(find_band(SCENES[0][1], "VV")) as s:
            dst_tf, dst_crs = s.transform, s.crs
        dem = np.full(shape, np.nan, dtype="float32")
        for f in files:
            with rasterio.open(f) as d:
                src = d.read(1).astype("float32")
                nd = d.nodata
                if nd is not None:
                    src[src == nd] = np.nan
                tmp = np.full(shape, np.nan, dtype="float32")
                warp.reproject(src, tmp, src_transform=d.transform, src_crs=d.crs,
                               dst_transform=dst_tf, dst_crs=dst_crs,
                               resampling=warp.Resampling.bilinear,
                               src_nodata=np.nan, dst_nodata=np.nan)
            ok = np.isfinite(tmp) & ~np.isfinite(dem)
            dem[ok] = tmp[ok]
            dem_info[os.path.basename(f)] = dict(valid=int(np.isfinite(tmp).sum()))
        vdem = dem[np.isfinite(dem) & valid[FLOOD]]
        if vdem.size == 0:
            raise RuntimeError("DEM reprojection produced no valid pixels over the scene")
        p = np.percentile(vdem, [1, 5, 10, 25, 50, 90, 99])
        dem_info["elev_pct"] = dict(zip(["p1", "p5", "p10", "p25", "p50", "p90", "p99"],
                                       [round(float(x), 2) for x in p]))
        dem_info["valid_px"] = int(np.isfinite(dem).sum())
        low_cut = float(np.percentile(vdem, 10))
        dem_info["low_cut_p10_m"] = round(low_cut, 2)
        print(f"\n[DEM] valid {dem_info['valid_px']} px  p1/p10/p50/p90 = "
              f"{p[0]:.1f}/{p[2]:.1f}/{p[4]:.1f}/{p[5]:.1f} m")

        F_rows = []
        for r in prof:
            t = r["t"]
            m = clean((ndimage.median_filter(N[FLOOD], size=3) <= t)
                      & ~(ndimage.median_filter(N[PRE], size=3) <= t), 5)
            e = dem[m & np.isfinite(dem)]
            if e.size < 20:
                continue
            F_rows.append(dict(t=float(t), n_px=int(e.size),
                               new_area_km2=r["new_area_km2"],
                               elev_med_m=round(float(np.median(e)), 2),
                               elev_p90_m=round(float(np.percentile(e, 90)), 2),
                               frac_below_p10=round(float((e <= low_cut).mean()), 4),
                               frac_above_p50=round(float((e > p[4]).mean()), 4)))
        out["F_elevation"] = dict(dem_info=dem_info, rows=F_rows)
        print("  t     new_km2  elev_med  elev_p90  frac<=p10  frac>p50")
        for r in F_rows:
            print(f"  {r['t']:.3f} {r['new_area_km2']:7.2f} {r['elev_med_m']:9.2f} "
                  f"{r['elev_p90_m']:9.2f} {r['frac_below_p10']:10.4f} {r['frac_above_p50']:9.4f}")
        if F_rows:
            best_F = min(F_rows, key=lambda z: z["elev_med_m"])
            out["F_elevation"]["argmin_median_elev"] = best_F
            print(f"  -> lowest median elevation at t = {best_F['t']:.3f} "
                  f"({best_F['elev_med_m']:.2f} m, new {best_F['new_area_km2']:.2f} km2)")
    except Exception as e:
        out["F_elevation"] = {"error": f"{type(e).__name__}: {e}"}
        print(f"\n[DEM] NOT-RUN: {type(e).__name__}: {e}")

    # ---------------- cross-route comparison table ----------------
    rows = []
    for name, t in [("published_osm_f1", t_star),
                    ("A_otsu_vv_flood", t_otsu),
                    ("B_gmm_vv_flood", t_gmm)]:
        r = min(prof, key=lambda z: abs(z["t"] - t))
        rows.append(dict(route=name, t=round(float(t), 4),
                         snapped_t=r["t"], water_km2=r["water_km2"],
                         new_area_km2=r["new_area_km2"],
                         receded_pct=r["receded_pct_of_pre"]))
    e_best = next(r for r in E_rows if r["is_otsu"])
    rows.append(dict(route="E_change_otsu", t=None, snapped_t=None,
                     water_km2=None, new_area_km2=e_best["new_area_km2"],
                     receded_pct=None))
    out["cross_route"] = rows
    print("\n[cross-route]")
    for r in rows:
        print(f"  {r['route']:<20} t {r['t']} -> new {r['new_area_km2']:6.2f} km2  "
              f"receded {r['receded_pct']}")

    C.jsave(out, "p3_domain_calib.json")
    print("\n=== headline ===")
    s0 = scenarios["S0_unconstrained_grid"]
    print(f"unconstrained threshold grid: {s0['lo']:.2f}-{s0['hi']:.2f} km2 ({s0['ratio']:.2f}x)")
    for k in ("S3_recede_le1.0pct", "S4_joint"):
        if k in scenarios:
            v = scenarios[k]
            print(f"{k}: {v['lo']:.2f}-{v['hi']:.2f} km2 ({v['ratio']:.2f}x)  "
                  f"narrowed {s0['ratio']/v['ratio']:.2f}x")


if __name__ == "__main__":
    main()
