# -*- coding: utf-8 -*-
"""Direction 1 -- missingness as a measurement object.

Three parts:
  A. Structural missingness: P(F02 observed | call type), P(PulseRate observed |
     call type) with Wilson CIs and exact tests against a random-missingness null.
  B. Measurement physics: analyse the three Supplementary5 WAVs to show WHY the
     two detectors switch off -- F02 needs a second voice, PulseRate needs an
     amplitude modulation inside the pulse band.
  C. Detection-probability model: Firth logistic P(PulseRate observed | call type,
     Duration, Fpeak), n = 108.
  D. Per-channel detectability distance: for each call type x each of the three
     propagation channels (spectrogram, spectrum, envelope) estimate the
     Fisher-z sampling sd sigma_z across the 300 replicates, convert to a
     d'=1 / d'=2 correlation threshold (r = tanh(k * sigma_z)), fit the same
     decay family P2 selected, and invert to a distance.

Output: results/p20_detectability.json
"""
import sys, io, wave, json
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy import stats, signal, optimize
from common import (DATA, RES, load01, load_corr_long, composite_F, DISTANCES,
                    save_json, wilson_ci, firth_logit)

CALLS = ["flat", "mod", "tv"]
rng = np.random.default_rng(20261126)
out = {}

# ============================================================ A. structural missingness
d1 = load01()
print("=" * 70)
print("A. STRUCTURAL MISSINGNESS  (Data01, n=%d)" % len(d1))

rows = []
for col in ["F02", "PulseRate"]:
    for c in CALLS:
        sub = d1[d1.CallType == c]
        k = int(sub[col].notna().sum()); n = int(len(sub))
        lo, hi = wilson_ci(k, n)
        rows.append(dict(feature=col, call_type=c, observed=k, n=n,
                         p=k / n, lo=lo, hi=hi))
miss_tab = pd.DataFrame(rows)
print(miss_tab.round(4).to_string(index=False))

# exact test: is missingness independent of call type?
for col in ["F02", "PulseRate"]:
    tab = pd.crosstab(d1.CallType, d1[col].notna())
    chi2, p, dof, exp = stats.chi2_contingency(tab)
    v = np.sqrt(chi2 / (len(d1) * (min(tab.shape) - 1)))
    print(f"  {col}: chi2={chi2:.4f} df={dof} p={p:.4e} CramerV={v:.4f} "
          f"min_expected={exp.min():.4f}")
    out[f"assoc_{col}"] = dict(chi2=float(chi2), p=float(p), dof=int(dof),
                               cramers_v=float(v), min_expected=float(exp.min()))

out["missingness_table"] = miss_tab.round(6).to_dict("records")

# how many of the 108 rows are explained by "call type alone"?
pred_F02 = d1.CallType.eq("tv")
pred_PR = d1.CallType.isin(["mod", "tv"])
obs_F02 = d1.F02.notna(); obs_PR = d1.PulseRate.notna()
print(f"  rule F02_obs == (type=='tv'):  accuracy = {(pred_F02 == obs_F02).mean():.4f} "
      f"({int((pred_F02 == obs_F02).sum())}/{len(d1)})")
print(f"  rule PR_obs  == (type in mod,tv): accuracy = {(pred_PR == obs_PR).mean():.4f} "
      f"({int((pred_PR == obs_PR).sum())}/{len(d1)})")
pat = (d1.F02.notna().astype(int).astype(str) + "/" +
       d1.PulseRate.notna().astype(int).astype(str))
pat_tab = pd.crosstab(d1.CallType, pat)
print("\n  joint (F02_obs/PulseRate_obs) pattern by call type:")
print(pat_tab.to_string())
out["deterministic_rule"] = dict(
    f02_rule_acc=float((pred_F02 == obs_F02).mean()),
    pr_rule_acc=float((pred_PR == obs_PR).mean()),
    both_rule_acc=float(((pred_F02 == obs_F02) & (pred_PR == obs_PR)).mean()),
    n_joint_patterns=int(pat.nunique()),
    joint_pattern_table=pat_tab.astype(int).to_dict())

# ============================================================ B. measurement physics
print("\n" + "=" * 70)
print("B. MEASUREMENT PHYSICS  (Supplementary5 WAVs)")

wavs = {p.name.lower(): p for p in DATA.glob("*.wav")}
def pick(tag):
    for k, v in wavs.items():
        if tag in k:
            return v
    raise FileNotFoundError(tag)

def analyse(path):
    with wave.open(str(path), "rb") as w:
        nch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nf)
    dt = {1: np.int8, 2: np.int16, 4: np.int32}[sw]
    x = np.frombuffer(raw, dtype=dt).astype(float)
    if nch > 1:
        x = x.reshape(-1, nch).mean(1)
    x = x / (np.abs(x).max() + 1e-12)
    # --- amplitude-modulation spectrum (this is what a PulseRate detector sees)
    env = np.abs(signal.hilbert(x))
    lo, hi = np.percentile(env, 5), np.percentile(env, 95)
    am_depth = float((hi - lo) / (hi + lo + 1e-12))
    fs_env = 500.0
    dec = max(1, int(round(sr / fs_env)))
    e = signal.resample_poly(env - env.mean(), 1, dec)
    fe, Pe = signal.welch(e, fs=sr / dec, nperseg=min(2048, len(e)))
    band = (fe > 5) & (fe < 150)          # the pulse-rate band used by Data01
    i = int(np.argmax(Pe[band]))
    am_rate = float(fe[band][i])
    am_share = float(Pe[band][i] / (Pe[band].sum() + 1e-15))
    # prominence of the AM peak relative to the median of the band (a detector needs a peak)
    am_prom = float(Pe[band][i] / (np.median(Pe[band]) + 1e-18))
    # --- spectrum: count distinct voice bands in the fundamental region
    f, P = signal.welch(x, fs=sr, nperseg=min(4096, len(x)))
    m2 = (f >= 180) & (f <= 420)
    f2, P2 = f[m2], P[m2]
    idx, props = signal.find_peaks(P2, prominence=P2.max() * 0.10)
    voices = [(float(f2[j]), float(P2[j] / P2.max())) for j in idx]
    voices.sort(key=lambda t: -t[1])
    # keep peaks that are local maxima separated by >15 Hz and carry >=10% of band max
    keep = []
    for hz, rp in voices:
        if all(abs(hz - h2) > 15 for h2, _ in keep):
            keep.append((hz, rp))
    keep = sorted(keep)[:4]
    return dict(duration_s=float(nf / sr), sr=int(sr),
                am_depth=am_depth, am_rate_hz=am_rate, am_peak_share=am_share,
                am_prominence=am_prom, voice_peaks_hz=[round(h, 2) for h, _ in keep],
                voice_rel=[round(r, 4) for _, r in keep], n_voice_bands=len(keep))

wav_res = {}
for tag in ["flat", "modulated", "two-voice"]:
    r = analyse(pick(tag))
    key = {"flat": "flat", "modulated": "mod", "two-voice": "tv"}[tag]
    wav_res[key] = r
    print(f"  {key:5s} dur={r['duration_s']:.3f}s AMrate={r['am_rate_hz']:7.2f} Hz "
          f"AMdepth={r['am_depth']:.4f} AMprom={r['am_prominence']:7.1f} "
          f"voice_bands={r['n_voice_bands']} {r['voice_peaks_hz']}")
out["wav_physics"] = wav_res

# does the observed PulseRate value match the WAV AM rate / the two-voice spacing?
tv_d = d1[(d1.CallType == "tv")].dropna(subset=["F02", "PulseRate"])
dF = (tv_d.F02 - tv_d.F01).values
pr = tv_d.PulseRate.values
r_p, p_p = stats.pearsonr(dF, pr)
rho_s, p_s = stats.spearmanr(dF, pr)
print(f"\n  tv: n={len(tv_d)}  PulseRate vs (F02-F01): Pearson r={r_p:.4f} p={p_p:.4e} | "
      f"Spearman rho={rho_s:.4f} p={p_s:.4e}")
print(f"      mean|PulseRate-(F02-F01)| = {np.abs(pr - dF).mean():.4f} Hz")
slope, icpt, rval, pval, se = stats.linregress(dF, pr)
print(f"      OLS slope={slope:.4f} (se {se:.4f}) intercept={icpt:.4f} R2={rval**2:.4f}")
out["two_voice_beat"] = dict(
    n=int(len(tv_d)), pearson_r=float(r_p), pearson_p=float(p_p),
    spearman_rho=float(rho_s), spearman_p=float(p_s),
    mean_abs_diff_hz=float(np.abs(pr - dF).mean()),
    dF_mean=float(dF.mean()), dF_sd=float(dF.std(ddof=1)),
    dF_min=float(dF.min()), dF_max=float(dF.max()),
    pr_mean=float(pr.mean()), pr_sd=float(pr.std(ddof=1)),
    ols_slope=float(slope), ols_se=float(se), ols_intercept=float(icpt),
    ols_r2=float(rval ** 2),
    ratio_mean=float((tv_d.F02 / tv_d.F01).mean()),
    ratio_sd=float((tv_d.F02 / tv_d.F01).std(ddof=1)),
    ratio_min=float((tv_d.F02 / tv_d.F01).min()),
    t_vs_1=dict(t=float(stats.ttest_1samp(tv_d.F02 / tv_d.F01, 1.0).statistic),
                p=float(stats.ttest_1samp(tv_d.F02 / tv_d.F01, 1.0).pvalue)))

# ============================================================ C. detection-probability model
print("\n" + "=" * 70)
print("C. DETECTION-PROBABILITY MODEL  P(PulseRate observed | ...)  n=108")
X = np.column_stack([
    np.ones(len(d1)),
    (d1.CallType == "mod").astype(float),
    (d1.CallType == "tv").astype(float),
    (d1.Duration - d1.Duration.mean()) / d1.Duration.std(ddof=0),
    (d1.Fpeak - d1.Fpeak.mean()) / d1.Fpeak.std(ddof=0),
])
names = ["Intercept", "type_mod", "type_tv", "z_Duration", "z_Fpeak"]
y = d1.PulseRate.notna().astype(float).values
beta, se, iters = firth_logit(X, y)
print(f"  Firth logistic, iters={iters}")
for nm, b, s in zip(names, beta, se):
    z = b / s if s > 0 else np.nan
    p = 2 * (1 - stats.norm.cdf(abs(z))) if np.isfinite(z) else np.nan
    print(f"    {nm:14s} b={b:9.4f} se={s:8.4f} z={z:7.3f} p={p:.4g} "
          f"OR={np.exp(b):10.4g}")
out["detection_model"] = dict(
    outcome="PulseRate_observed", n=int(len(d1)), n_observed=int(y.sum()),
    method="Firth penalised logistic", terms=names,
    beta=[float(v) for v in beta], se=[float(v) for v in se],
    OR=[float(np.exp(v)) for v in beta],
    z=[float(b / s) if s > 0 else None for b, s in zip(beta, se)],
    p=[float(2 * (1 - stats.norm.cdf(abs(b / s)))) if s > 0 else None
       for b, s in zip(beta, se)])
# same model for F02
yF = d1.F02.notna().astype(float).values
bF, sF, itF = firth_logit(X, yF)
print(f"\n  same for F02 observed (iters={itF}):")
for nm, b, s in zip(names, bF, sF):
    z = b / s if s > 0 else np.nan
    p = 2 * (1 - stats.norm.cdf(abs(z))) if np.isfinite(z) else np.nan
    print(f"    {nm:14s} b={b:12.4f} se={s:10.4f} z={z:9.3f} p={p:.4g}")
out["detection_model_F02"] = dict(
    outcome="F02_observed", n=int(len(d1)), n_observed=int(yF.sum()),
    terms=names, beta=[float(v) for v in bF], se=[float(v) for v in sF])

# ============================================================ D. per-channel detectability
print("\n" + "=" * 70)
print("D. PER-CHANNEL DETECTABILITY DISTANCE")
long = load_corr_long()
long["corr"] = long["corr"].astype(float)
long["z"] = np.arctanh(np.clip(long["corr"], -0.999999, 0.999999))

sig_rows = []
for c in CALLS:
    for m in ["spectrogram", "spectrum", "envelope"]:
        for d in DISTANCES:
            v = long[(long.call_type == c) & (long.metric == m) &
                     (long.distance == d)]["corr"].dropna().values
            if len(v) < 10:
                continue
            zz = np.arctanh(np.clip(v, -0.999999, 0.999999))
            sig_rows.append(dict(call_type=c, metric=m, distance=d, n=int(len(v)),
                                 mean_r=float(v.mean()), sd_r=float(v.std(ddof=1)),
                                 mean_z=float(zz.mean()), sd_z=float(zz.std(ddof=1))))
sig = pd.DataFrame(sig_rows)
print("  Fisher-z sampling sd by distance (pooled over the 7 distances):")
pool = sig.groupby(["call_type", "metric"]).apply(
    lambda g: pd.Series(dict(sd_z_pooled=float(np.sqrt(np.average(
        g.sd_z ** 2, weights=g.n))), mean_sd_z=float(g.sd_z.mean()),
        sd_sd_z=float(g.sd_z.std(ddof=1)), n_dist=int(len(g)))),
    include_groups=False).reset_index()
print(pool.round(5).to_string(index=False))
out["sigma_z"] = pool.round(8).to_dict("records")
sig.to_csv(RES / "p20_channel_sigma.csv", index=False, encoding="utf-8-sig")

# decay fits per (call_type, metric)
def hill4(d, L, d50, h, base):
    return base + (L - base) / (1.0 + (np.asarray(d, float) / d50) ** h)

def logit4(d, L, k, d0, base):
    return base + (L - base) / (1.0 + np.exp(np.clip(k * (np.asarray(d, float) - d0), -60, 60)))

BOUNDS = {"hill4": ([0.01, 0.5, 0.05, 0.0], [1.5, 5000.0, 40.0, 0.95]),
          "logit4": ([0.01, 1e-4, 0.5, 0.0], [1.5, 5.0, 5000.0, 0.95])}
P0 = {"hill4": [0.85, 120.0, 2.0, 0.10], "logit4": [0.80, 0.02, 130.0, 0.20]}

def fit_one(fam, d, r, w):
    """Multi-start least squares; returns best (params, rmse)."""
    f = hill4 if fam == "hill4" else logit4
    lo, hi = BOUNDS[fam]
    best = None
    starts = [list(P0[fam])]
    if fam == "logit4":
        starts += [[0.80, 0.005, 100.0, 0.10], [0.85, 0.05, 150.0, 0.30],
                   [0.90, 0.002, 200.0, 0.05]]
    else:
        starts += [[0.85, 80.0, 1.5, 0.05], [0.90, 200.0, 4.0, 0.15],
                   [0.80, 60.0, 3.0, 0.20]]
    for s in starts:
        s = np.clip(s, np.array(lo) + 1e-6, np.array(hi) - 1e-6)
        try:
            popt, _ = optimize.curve_fit(f, d, r, p0=s, sigma=1 / np.sqrt(w),
                                         maxfev=80000, bounds=(lo, hi))
        except Exception:
            continue
        rmse = float(np.sqrt(np.mean((f(d, *popt) - r) ** 2)))
        if best is None or rmse < best[1]:
            best = (popt, rmse)
    return best

def invert(fam, pars, r_thr):
    """Solve f(d)=r_thr. Returns (distance or None, reason).

    Every branch is guarded: a fitted family that is not strictly DECREASING in d has no
    interpretable crossing, and an algebraic root outside d>0 is not a distance. Without
    these guards a non-monotone fit silently yields a negative "distance".
    """
    L, b, cc, base = pars
    if fam == "hill4":
        d50, h = b, cc
        if not (np.isfinite(d50) and np.isfinite(h)) or h <= 0 or d50 <= 0:
            return None, "family_not_decreasing"
        if not np.isfinite(r_thr) or r_thr <= base:
            return None, "threshold_below_asymptote"
        if r_thr >= L:
            return None, "threshold_above_ceiling"
        ratio = (L - base) / (r_thr - base) - 1.0
        dd = float(d50 * ratio ** (1.0 / h))
        return (dd, "ok") if dd > 0 else (None, "inversion_out_of_domain")
    kk, d0 = b, cc
    if not (np.isfinite(kk) and np.isfinite(d0)) or kk <= 0:
        return None, "family_not_decreasing"
    if not np.isfinite(r_thr) or r_thr <= base:
        return None, "threshold_below_asymptote"
    if r_thr >= L:
        return None, "threshold_above_ceiling"
    arg = (L - base) / (r_thr - base) - 1.0
    if arg <= 0:
        return None, "threshold_above_ceiling"
    dd = float(d0 - np.log(arg) / kk)
    return (dd, "ok") if dd > 0 else (None, "inversion_out_of_domain")

fit_rows = []
for c in CALLS:
    for m in ["spectrogram", "spectrum", "envelope"]:
        g = sig[(sig.call_type == c) & (sig.metric == m)].sort_values("distance")
        d = g.distance.values.astype(float); r = g.mean_r.values
        w = g.n.values.astype(float)
        # choose family by which fits better (both tried, small-sample honest)
        cands = {}
        for fam in ["hill4", "logit4"]:
            b = fit_one(fam, d, r, w)
            if b is not None:
                cands[fam] = b
        if not cands:
            print("   fit failed entirely", c, m)
            continue
        fam = min(cands, key=lambda k: cands[k][1])
        popt, rmse = cands[fam]
        fit_rows.append(dict(call_type=c, metric=m, family=fam,
                             rmse=rmse, rmse_alt=cands[[k for k in cands if k != fam][0]][1],
                             **{f"p{i}": float(v) for i, v in enumerate(popt)}))
fits = pd.DataFrame(fit_rows)
print("\n  per-channel decay fits (p0=L, p1=d50 or k, p2=h or d0, p3=base):")
print(fits.round(4).to_string(index=False))
fits.to_csv(RES / "p20_channel_fits.csv", index=False, encoding="utf-8-sig")

# invert at d'=1 and d'=2
DET = []
for _, row in fits.iterrows():
    c, m, fam = row.call_type, row.metric, row.family
    sd_z = float(pool[(pool.call_type == c) & (pool.metric == m)].sd_z_pooled.iloc[0])
    pars = [row[f"p{i}"] for i in range(4)]
    for k, lbl in [(1.0, "dprime1"), (2.0, "dprime2")]:
        r_thr = float(np.tanh(k * sd_z))
        dd, why = invert(fam, pars, r_thr)
        DET.append(dict(call_type=c, metric=m, family=fam, anchor=lbl,
                        dprime=k, sd_z=sd_z, r_threshold=r_thr,
                        distance_m=dd, status=why,
                        in_range=bool(dd is not None and 4 <= dd <= 20000)))
det = pd.DataFrame(DET)
print("\n  detectability distances (m):")
print(det.pivot_table(index=["call_type", "metric"], columns="anchor",
                      values="distance_m").round(1).to_string())
print("\n  inversion status:")
print(det.groupby(["call_type", "anchor"])["status"].value_counts().to_string())
out["detectability"] = det.replace({np.nan: None}).to_dict("records")

# headline contrast: spectral (voice-count) vs temporal (pulse) channel
print("\n  === spectral vs temporal channel (d'=1) ===")
for c in CALLS:
    vals = {}
    for m in ["spectrogram", "spectrum", "envelope"]:
        v = det[(det.call_type == c) & (det.metric == m) &
                (det.anchor == "dprime1")].distance_m.iloc[0]
        vals[m] = None if v is None or not np.isfinite(v) else float(v)
    print(f"    {c:5s} spectrogram={vals['spectrogram']}  spectrum={vals['spectrum']}  "
          f"envelope={vals['envelope']}")
    out.setdefault("channel_contrast", {})[c] = vals

# composite (what P2 actually modelled) for reference
Fc = composite_F(long)
comp_rows = []
for c in CALLS:
    for d in DISTANCES:
        v = Fc[(Fc.call_type == c) & (Fc.distance == d)]["F"].dropna().values
        zz = np.arctanh(np.clip(v, -0.999999, 0.999999))
        comp_rows.append(dict(call_type=c, distance=d, n=int(len(v)),
                              mean_F=float(v.mean()), sd_F=float(v.std(ddof=1)),
                              sd_z=float(zz.std(ddof=1))))
comp = pd.DataFrame(comp_rows)
comp.to_csv(RES / "p20_composite_sigma.csv", index=False, encoding="utf-8-sig")
print("\n  composite F sigma_z by distance:")
print(comp.pivot(index="distance", columns="call_type", values="sd_z").round(5).to_string())
out["composite_sigma"] = comp.round(8).to_dict("records")
out["meta"] = dict(n_data01=int(len(d1)), n_corr_cells=int(len(long)),
                   n_reps_per_cell=int(long.groupby(["call_type", "metric", "distance"]).size().max()),
                   distances=DISTANCES, seed=20261126,
                   note="sigma_z is the across-replicate sd of atanh(r); it upper-bounds "
                        "the pure sampling sd, so the derived r thresholds are conservative.")

save_json(out, "p20_detectability.json")
print("\nD1 DONE ->", RES / "p20_detectability.json")
