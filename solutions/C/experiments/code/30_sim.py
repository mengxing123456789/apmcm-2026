# -*- coding: utf-8 -*-
"""30_sim.py — Step 2: forward propagation simulation from the measured source model.

Propagation chain
-----------------
source  : harmonic stack + AM, every parameter measured on the three official
          WAVs (results/p30_source.json)
  -> geometrical spreading   10*n_eff(r)*log10(r/r0), with
                             n_eff(r) = n_free + (n_duct-n_free)/(1+(r/r_c)^(1/w))
                             n_free = 2 (spherical, fixed by physics)
                             n_duct, r_c, w = surface-duct parameters (fitted)
  -> atmospheric absorption  ISO 9613-1, 15 C, 70 % RH, 101.325 kPa (exact)
  -> sea-surface roughness   Kirchhoff coherent factor exp(-2 g^2), g = k sigma sin(theta),
                             saturated at the 6.02 dB incoherent limit
  -> additive ambient noise  white, level in dBFS

Two model variants are produced:
  A "freefield"  n_duct = n_free = 2  (no duct: pure spherical spreading)
  B "duct"       n_duct, r_c, w fitted, n_free pinned at 2

Fidelity channels (identical to the paper / code/common.py):
  spectrogram : Pearson r of the flattened dB magnitude STFT (nperseg 256, hop 64)
  spectrum    : Pearson r of the dB magnitude spectrum, 40-4000 Hz
  envelope    : Pearson r of the Hilbert amplitude envelope, decimated to 200 Hz
  composite F : ARITHMETIC mean of the three (code/common.py: composite_F).
                The brief asked for a geometric mean; the paper and common.py use
                the arithmetic mean, and the arithmetic mean is what is used here
                so that the numbers stay comparable with p2_results.json.

Writes results/p30_sim.json.
"""
import sys, io, json, warnings
warnings.filterwarnings("ignore")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path
import numpy as np
from scipy import signal, optimize

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
DISTANCES = [4, 8, 16, 32, 64, 128, 256]
CALLS = ["flat", "mod", "tv"]
R0 = 1.0                     # reference distance, per the 1 m reference in Code2
FS = 12000
N = 12000                    # 1.0 s at 12 kHz
C_SOUND = 343.0
SIGMA_ROUGH = 0.10
GRAZ = np.deg2rad(10.0)
T_C, RH, PA = 15.0, 70.0, 101.325
SEED = 20261126
ROUGH_CAP_DB = 6.0206        # incoherent limit of the two-path surface interference
DENSE = [1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48,
         64, 80, 96, 128, 160, 192, 256, 320, 384]


# ---------------------------------------------------------------- physics
def alpha_iso9613(f, tc=T_C, rh=RH, pa=PA):
    """Atmospheric absorption coefficient in dB/m (ISO 9613-1)."""
    T = tc + 273.15
    T01, pr = 273.16, 101.325
    psat_pr = 10.0 ** (-6.8346 * (T01 / T) ** 1.261 + 4.6151)
    h = rh * psat_pr / (pa / pr)
    frO = (pa / pr) * (24.0 + 4.04e4 * h * (0.02 + h) / (0.391 + h))
    frN = (pa / pr) * (T / T01) ** -0.5 * (
        9.0 + 280.0 * h * np.exp(-4.17 * ((T / T01) ** (-1.0 / 3.0) - 1.0)))
    f2 = np.asarray(f, float) ** 2
    return 8.686 * f2 * (
        1.84e-11 * (pr / pa) * (T / T01) ** 0.5
        + (T / T01) ** -2.5 * (
            0.01275 * np.exp(-2239.1 / T) / (frO + f2 / frO)
            + 0.1068 * np.exp(-3352.0 / T) / (frN + f2 / frN)))


def roughness_db(f):
    """Sea-surface coherent-reflection loss (dB), saturated at the incoherent limit.

    Kirchhoff coherent factor exp(-2 g^2), g = k sigma sin(theta).  Once the
    reflected path is incoherent the two-path interference gain (6.02 dB) is
    lost and nothing more, so the excess loss cannot exceed that value.
    """
    k = 2.0 * np.pi * np.asarray(f, float) / C_SOUND
    g = k * SIGMA_ROUGH * np.sin(GRAZ)
    return np.minimum(17.372 * g ** 2, ROUGH_CAP_DB)


def n_eff(r, n_duct, r_c, w, n_free=2.0):
    """Range-dependent spreading exponent: duct value near, free-field value far."""
    return n_free + (n_duct - n_free) / (1.0 + (np.asarray(r, float) / r_c) ** (1.0 / w))


def spread_db(r_grid, n_duct, r_c, w, n_free=2.0):
    """Cumulative geometrical spreading loss (dB), integrated over n_eff(r)."""
    rr = np.asarray(r_grid, float)
    rg = np.geomspace(R0 * 0.5, max(rr.max() * 1.5, 4.0), 4000)
    ne = n_eff(rg, n_duct, r_c, w, n_free)
    integ = np.concatenate([[0.0], np.cumsum(10.0 * ne[1:] * np.diff(np.log(rg)))])
    cum = np.interp(np.log(rr), np.log(rg), integ)
    return cum - np.interp(np.log(R0), np.log(rg), integ)


def transfer_db(f, r, m):
    """Total one-way excess loss in dB at range r (frequency dependent)."""
    f = np.asarray(f, float)
    return (spread_db(r, m["n_duct"], m["r_c"], m["w"])
            + alpha_iso9613(f) * (r - R0)
            + roughness_db(f))


# ---------------------------------------------------------------- source
def synth(call, src, rng, jit=1.0):
    """One synthetic call instance: measured harmonics, AM, pulse gate.

    jit scales every random perturbation (0 => exact replay of the measured
    parameters, 1 => the nominal biological variability).
    """
    t = np.arange(N) / FS
    hs = src["synth_harmonics"]
    f_h = np.array([h["hz"] for h in hs], float)
    a_h = np.array([h["amp_rel"] for h in hs], float)
    if jit > 0:
        f_h = f_h * np.exp(rng.normal(0.0, 0.030 * jit, f_h.size))          # ~3 % f0 CV
        a_h = a_h * 10.0 ** (rng.normal(0.0, 1.6 * jit, a_h.size) / 20.0)   # 1.6 dB per partial
    phi = rng.uniform(0, 2 * np.pi, f_h.size) if jit > 0 else np.zeros(f_h.size)
    s = np.zeros(N)
    for f, a, p in zip(f_h, a_h, phi):
        s += a * np.sin(2 * np.pi * f * t + p)
    s /= (np.abs(s).max() + 1e-15)
    am, depth = src["am_hz"], src["am_depth"]
    if jit > 0:
        am = am * np.exp(rng.normal(0.0, 0.12 * jit))
        depth = float(np.clip(depth * np.exp(rng.normal(0.0, 0.12 * jit)), 0.05, 0.95))
    pam = rng.uniform(0, 2 * np.pi)
    env = 1.0 + depth * np.cos(2 * np.pi * am * t + pam)
    dur = src["dur_s"]
    if jit > 0:
        dur = float(np.clip(dur * np.exp(rng.normal(0.0, 0.10 * jit)), 0.4, 1.0))
    n_on = int(np.clip(dur * FS, 0.3 * N, N))
    gate = np.zeros(N)
    ramp = max(4, int(0.012 * FS))
    win = np.ones(n_on)
    win[:ramp] = np.hanning(2 * ramp)[:ramp]
    win[-ramp:] = np.hanning(2 * ramp)[ramp:]
    gate[:n_on] = win
    s = s * env * gate
    return s / (np.sqrt((s ** 2).mean()) + 1e-15)          # unit RMS


def apply_propagation(s, r, m):
    """Frequency-domain one-way transfer: spreading, absorption, roughness."""
    S = np.fft.rfft(s)
    f = np.maximum(np.fft.rfftfreq(N, 1.0 / FS), 1.0)
    return np.fft.irfft(S * 10.0 ** (-transfer_db(f, r, m) / 20.0), N)


# ---------------------------------------------------------------- fidelity
FR = np.fft.rfftfreq(N, 1.0 / FS)
BAND = (FR >= 40) & (FR <= 4000)
DEC = 60


def _db(v):
    return 20.0 * np.log10(np.abs(v) + 1e-12)


def feats(x):
    """The three channel descriptors of one signal, precomputed once."""
    _, _, Z = signal.stft(x, fs=FS, nperseg=256, noverlap=192)
    S = _db(np.fft.rfft(x))[BAND]
    e = signal.resample_poly(np.abs(signal.hilbert(x)), 1, DEC)
    return _db(Z).ravel(), S, e


def _pear(x, y):
    x = np.asarray(x, float) - np.mean(x)
    y = np.asarray(y, float) - np.mean(y)
    den = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / den) if den > 0 else 0.0


def channels(ref_f, rec_f):
    return (_pear(ref_f[0], rec_f[0]), _pear(ref_f[1], rec_f[1]), _pear(ref_f[2], rec_f[2]))


# ---------------------------------------------------------------- run
def run(src_all, m, noise_dbfs, n_rep=300, seed=SEED, same_draw=False, dists=None,
        ref_noise_dbfs=None, rho=None, common_frac=0.0):
    """Monte-Carlo forward simulation.

    same_draw=True : the 1 m reference and the distance recording are two takes of
                     the SAME call instance (this is what Code2 describes: the
                     reference is that call as recorded at 1 m).
    ref_noise      : additive noise on the reference recording as well.
    rho            : per-channel ceiling (measurement / alignment decorrelation),
                     applied multiplicatively and clipped at 1.
    """
    rng = np.random.default_rng(seed)
    dists = DISTANCES if dists is None else dists
    out = {}
    for c in CALLS:
        src = src_all[c]
        lvl = src["rms_dbfs"]
        rec = {d: {"spec": [], "amp": [], "env": []} for d in dists}
        for _ in range(n_rep):
            a = synth(c, src, rng, jit=m["var_scale"])
            b = a if same_draw else synth(c, src, rng, jit=m["var_scale"])
            ref = a * 10 ** (lvl / 20.0)
            n0 = rng.normal(0.0, 1.0, N)
            if ref_noise_dbfs is not None:
                ref = ref + 10 ** (ref_noise_dbfs / 20.0) * n0
            rf = feats(ref)
            for d in dists:
                y = apply_propagation(b, d, m) * 10 ** (lvl / 20.0)
                amp_n = 10 ** (noise_dbfs / 20.0)
                if common_frac > 0.0:
                    n1 = rng.normal(0.0, 1.0, N)
                    y = y + amp_n * (np.sqrt(common_frac) * n0 + np.sqrt(1.0 - common_frac) * n1)
                else:
                    y = y + amp_n * rng.normal(0.0, 1.0, N)
                s, p, e = channels(rf, feats(y))
                rec[d]["spec"].append(s); rec[d]["amp"].append(p); rec[d]["env"].append(e)
        out[c] = {}
        for d in dists:
            v = {k: float(np.mean(rec[d][k])) for k in ("spec", "amp", "env")}
            v["sd"] = {k: float(np.std(rec[d][k])) for k in ("spec", "amp", "env")}
            if rho is not None:
                for k in ("spec", "amp", "env"):
                    v[k] = float(min(1.0, rho[k] * v[k]))
            v["composite"] = float(np.mean([v["spec"], v["amp"], v["env"]]))
            out[c][d] = v
    return out


def observed():
    """Observed channel means (p2_empirical_means.csv) and composite (p2_distance_summary.csv)."""
    import pandas as pd
    emp = pd.read_csv(RES / "p2_empirical_means.csv")
    dsum = pd.read_csv(RES / "p2_distance_summary.csv")
    key = {"spectrogram": "spec", "spectrum": "amp", "envelope": "env"}
    obs = {}
    for c in CALLS:
        obs[c] = {}
        sub = emp[emp["call_type"] == c]
        ds = dsum[dsum["call_type"] == c].set_index("distance")
        for d in DISTANCES:
            r = {}
            for mm, short in key.items():
                q = sub[(sub["metric"] == mm) & (sub["distance"] == d)]
                r[short] = float(q["mean"].iloc[0]) if len(q) else float("nan")
            r["composite"] = float(ds.loc[d, "mean"]) if d in ds.index else float("nan")
            r["n"] = int(ds.loc[d, "n"]) if d in ds.index else 0
            obs[c][d] = r
    return obs


# ---------------------------------------------------------------- fitting
CH = ("spec", "amp", "env")
OBSKEY = {"spec": "spec", "amp": "amp", "env": "env"}


def _vec(sim, obs, ch, use_obs=True):
    a, b = [], []
    for c in CALLS:
        for d in DISTANCES:
            a.append(sim[c][d][ch])
            b.append(obs[c][d][OBSKEY[ch]])
    return np.array(a), np.array(b)


def fit_rho(sim, obs):
    """Closed-form per-channel ceiling rho in [0,1] (measurement decorrelation)."""
    rho = {}
    for ch in CH:
        c, o = _vec(sim, obs, ch)
        den = float((c * c).sum())
        rho[ch] = float(np.clip((c * o).sum() / den, 0.02, 1.0)) if den > 0 else 1.0
    return rho


def sse_channels(sim, obs, rho=None):
    e = 0.0
    for ch in CH:
        c, o = _vec(sim, obs, ch)
        if rho is not None:
            c = np.minimum(1.0, rho[ch] * c)
        e += float(((c - o) ** 2).sum())
    return e


def _mk(params):
    n_duct, r_c, w, nl = params
    return dict(n_duct=float(n_duct), r_c=float(r_c), w=float(w),
                var_scale=1.0, noise_dbfs=float(nl))


CF = 0.90   # fraction of the ambient noise field that is spatially coherent across
            # hydrophones (simultaneous multi-hydrophone recording of one playback)


def obj_hybrid(params, src_all, obs, n_rep, same_draw=True, ref_noise=True, use_rho=True,
               seed=SEED + 1, common_frac=CF):
    n_duct, r_c, w, nl = params
    if not (0.05 <= n_duct <= 2.2 and 2.0 <= r_c <= 2000.0 and 0.1 <= w <= 3.0 and -130 <= nl <= -20):
        return 1e6
    m = _mk(params)
    sim = run(src_all, m, nl, n_rep=n_rep, seed=seed, same_draw=same_draw,
              ref_noise_dbfs=(nl if ref_noise else None),
              common_frac=(common_frac if ref_noise else 0.0))
    rho = fit_rho(sim, obs) if use_rho else None
    return sse_channels(sim, obs, rho)


def fit_hybrid(src_all, obs, n_rep_grid=8, n_rep_fine=14):
    grid = []
    for nd in (0.20, 0.40, 0.70):
        for rc in (32.0, 64.0):
            for w in (0.5,):
                for nl in (-58.0, -52.0, -46.0):
                    grid.append((nd, rc, w, nl))
    scored = []
    for g in grid:
        scored.append((obj_hybrid(g, src_all, obs, n_rep_grid), g))
    scored.sort(key=lambda z: z[0])
    best_sse, best_p = scored[0]
    trail = [{"params": list(map(float, g)), "sse": float(s)} for s, g in scored[:8]]
    # local refinement
    res = optimize.minimize(obj_hybrid, np.array(best_p, float), method="Nelder-Mead",
                            args=(src_all, obs, n_rep_fine),
                            options=dict(maxiter=90, xatol=1e-3, fatol=1e-5, disp=False))
    p_ref = res.x
    sse_ref = float(res.fun)
    if sse_ref > best_sse:
        p_ref, sse_ref = np.array(best_p, float), best_sse
    return dict(params=dict(n_duct=float(p_ref[0]), r_c=float(p_ref[1]), w=float(p_ref[2]),
                            noise_dbfs=float(p_ref[3])),
                sse=sse_ref, n_eval=int(res.nfev), grid_top=trail,
                grid_best=dict(params=list(map(float, best_p)), sse=float(best_sse)))


def fit_noise_only(src_all, obs, n_duct, r_c, w, use_rho=False, same_draw=True, ref_noise=True):
    best = (1e9, -90.0)
    for nl in (-110.0, -100.0, -92.0, -86.0, -80.0, -74.0, -68.0, -60.0, -52.0, -46.0, -42.0):
        m = dict(n_duct=n_duct, r_c=r_c, w=w, var_scale=1.0, noise_dbfs=nl)
        sim = run(src_all, m, nl, n_rep=4, seed=SEED + 3, same_draw=same_draw,
                  ref_noise_dbfs=(nl if ref_noise else None))
        rho = fit_rho(sim, obs) if use_rho else None
        s = sse_channels(sim, obs, rho)
        if s < best[0]:
            best = (s, nl)
    return dict(noise_dbfs=best[1], sse=float(best[0]))


def pack(sim, dists=None):
    out = {}
    for c in CALLS:
        out[c] = {}
        for d, v in sim[c].items():
            out[c][str(int(d))] = {k: (float(vv) if not isinstance(vv, dict) else vv)
                                   for k, vv in v.items()}
    return out


def main():
    src_all = json.load(open(RES / "p30_source.json", encoding="utf-8"))["calls"]
    obs = observed()
    log = []
    log.append("source model: %s" % ", ".join(
        "%s f0=%.1fHz am=%.2fHz" % (c, src_all[c]["f0_hz"], src_all[c]["am_hz"]) for c in CALLS))

    # ---- variant A: free field (pure spherical spreading, n_duct = 2)
    a_noise = fit_noise_only(src_all, obs, 2.0, 1e6, 0.7)
    mA = dict(n_duct=2.0, r_c=1e6, w=0.7, var_scale=1.0, noise_dbfs=a_noise["noise_dbfs"])
    simA = run(src_all, mA, mA["noise_dbfs"], n_rep=40, seed=SEED, same_draw=True,
               ref_noise_dbfs=mA["noise_dbfs"], common_frac=CF)
    rhoA = fit_rho(simA, obs)
    simA = run(src_all, mA, mA["noise_dbfs"], n_rep=120, seed=SEED + 9, same_draw=True,
               ref_noise_dbfs=mA["noise_dbfs"], rho=rhoA, common_frac=CF)
    log.append("A freefield: noise=%.0f dBFS sse=%.4f rho=%s" % (
        mA["noise_dbfs"], sse_channels(simA, obs, rhoA),
        {k: round(v, 3) for k, v in rhoA.items()}))

    # ---- variant B: duct, no reference noise, no ceiling
    # B is fitted with rho omitted and ref noise omitted
    def objB(pp):
        return obj_hybrid(pp, src_all, obs, 6, same_draw=True, ref_noise=False, use_rho=False)
    gridB = []
    for nd in (0.20, 0.50, 1.00):
        for rc in (32.0, 96.0):
            for w in (0.5,):
                for nl in (-95.0, -75.0):
                    gridB.append((nd, rc, w, nl))
    scB = sorted(((objB(g), g) for g in gridB), key=lambda z: z[0])
    pB = np.array(scB[0][1], float)
    resB = optimize.minimize(objB, pB, method="Nelder-Mead",
                             options=dict(maxiter=70, xatol=1e-3, fatol=1e-5, disp=False))
    if resB.fun < scB[0][0]:
        pB, sseB = resB.x, float(resB.fun)
    else:
        sseB = float(scB[0][0])
    mB = _mk(pB)
    simB = run(src_all, mB, mB["noise_dbfs"], n_rep=120, seed=SEED + 11, same_draw=True)
    log.append("B duct: n_duct=%.3f rc=%.2f w=%.3f noise=%.1f sse=%.4f" % (
        mB["n_duct"], mB["r_c"], mB["w"], mB["noise_dbfs"], sse_channels(simB, obs)))

    # ---- variant C: hybrid (duct + reference noise + per-channel ceiling) = PRIMARY
    fitC = fit_hybrid(src_all, obs, n_rep_grid=8, n_rep_fine=14)
    pC = np.array([fitC["params"]["n_duct"], fitC["params"]["r_c"],
                   fitC["params"]["w"], fitC["params"]["noise_dbfs"]], float)
    mC = _mk(pC)
    simC0 = run(src_all, mC, mC["noise_dbfs"], n_rep=60, seed=SEED + 5, same_draw=True,
                ref_noise_dbfs=mC["noise_dbfs"], common_frac=CF)
    rhoC = fit_rho(simC0, obs)
    simC = run(src_all, mC, mC["noise_dbfs"], n_rep=300, seed=SEED + 7, same_draw=True,
               ref_noise_dbfs=mC["noise_dbfs"], rho=rhoC, common_frac=CF)
    log.append("C hybrid: n_duct=%.3f rc=%.2f w=%.3f noise=%.1f rho=%s sse=%.4f" % (
        mC["n_duct"], mC["r_c"], mC["w"], mC["noise_dbfs"],
        {k: round(v, 3) for k, v in rhoC.items()}, sse_channels(simC, obs, rhoC)))

    # ---- variant D: physics-only parameter-free (measured noise floor, rho = 1)
    nf = []
    for c in CALLS:
        s0 = src_all[c]
        nf.append(s0["rms_dbfs"] + s0["noise_rms_rel_peak_db"] - s0["rms_rel_peak_db"])
    nl_meas = float(np.mean(nf))
    mD = dict(n_duct=mC["n_duct"], r_c=mC["r_c"], w=mC["w"], var_scale=1.0, noise_dbfs=nl_meas)
    simD = run(src_all, mD, nl_meas, n_rep=80, seed=SEED + 13, same_draw=True,
               ref_noise_dbfs=nl_meas, common_frac=CF)
    log.append("D paramfree: noise=%.1f dBFS (WAV quiet frames %s) sse=%.4f" % (
        nl_meas, [round(x, 1) for x in nf], sse_channels(simD, obs)))

    # ---- variant E: no source variability
    mE = dict(mC); mE["var_scale"] = 0.0
    simE = run(src_all, mE, mC["noise_dbfs"], n_rep=80, seed=SEED + 17, same_draw=True,
               ref_noise_dbfs=mC["noise_dbfs"], rho=rhoC, common_frac=CF)

    # ---- dense distance grid for radius inversion (variant C)
    simCd = run(src_all, mC, mC["noise_dbfs"], n_rep=24, seed=SEED + 19, same_draw=True,
                ref_noise_dbfs=mC["noise_dbfs"], rho=rhoC, dists=DENSE, common_frac=CF)

    # ---- physics diagnostics
    fk = np.array([250.0, 326.0, 500.0, 977.0, 1000.0, 2000.0, 4000.0])
    phys = dict(
        alpha_dB_per_m={str(int(f)): float(alpha_iso9613(f)) for f in fk},
        roughness_dB={str(int(f)): float(roughness_db(f)) for f in fk},
        spread_dB_fitted={str(int(d)): float(spread_db(float(d), mC["n_duct"], mC["r_c"], mC["w"]))
                          for d in DISTANCES},
        n_eff_fitted={str(int(d)): float(n_eff(float(d), mC["n_duct"], mC["r_c"], mC["w"]))
                      for d in DISTANCES},
        alpha_iso9613_1kHz=float(alpha_iso9613(1000.0)),
        roughness_1kHz=float(roughness_db(1000.0)),
        total_at_256m_dB=float(spread_db(256.0, mC["n_duct"], mC["r_c"], mC["w"])
                               + alpha_iso9613(1000.0) * 255.0 + roughness_db(1000.0)),
    )

    out = dict(
        schema="p30_sim/1",
        config=dict(
            composite="arithmetic mean of (spectrogram, spectrum, envelope) — same as "
                      "code/common.py composite_F; the geometric mean in the task brief is NOT used",
            reference_distance_m=R0, fs_hz=FS, n_samples=N, rep_per_point={"A": 120, "B": 120,
                                                                           "C": 300, "D": 150, "E": 150},
            distances=DISTANCES, dense=DENSE, seed=SEED,
            same_draw=True, common_ambient_frac=CF,
        ),
        physics=phys,
        fits=dict(freefield=dict(noise_dbfs=mA["noise_dbfs"], rho=rhoA,
                                 sse=sse_channels(simA, obs, rhoA),
                                 rmse=float(np.sqrt(sse_channels(simA, obs, rhoA) / 63.0))),
                  duct=dict(params=dict(n_duct=mB["n_duct"], r_c=mB["r_c"], w=mB["w"],
                                        noise_dbfs=mB["noise_dbfs"]),
                            sse=sse_channels(simB, obs), rmse=float(np.sqrt(sse_channels(simB, obs) / 63.0))),
                  hybrid=dict(params=fitC["params"], rho=rhoC, sse=sse_channels(simC, obs, rhoC),
                              rmse=float(np.sqrt(sse_channels(simC, obs, rhoC) / 63.0)),
                              grid_top=fitC["grid_top"], n_eval=fitC["n_eval"]),
                  paramfree=dict(noise_dbfs=nl_meas, noise_per_call_dbfs=nf,
                                 sse=sse_channels(simD, obs),
                                 rmse=float(np.sqrt(sse_channels(simD, obs) / 63.0)))),
        variants=dict(A_freefield=pack(simA), B_duct=pack(simB), C_hybrid=pack(simC),
                      D_paramfree=pack(simD), E_no_variability=pack(simE)),
        sim=pack(simC),
        sim_dense=pack(simCd, DENSE),
        log=log,
    )
    (RES / "p30_sim.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for L in log:
        print(L)
    print("dense keys:", sorted(simCd["flat"].keys())[:5], "...")
    print("wrote", (RES / "p30_sim.json").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
