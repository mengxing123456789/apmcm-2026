# -*- coding: utf-8 -*-
"""30_source.py — Step 1: build the source-signal model from the three official WAVs.

Reads the three Supplementary5 recordings (flat / modulated / two-voice), measures
sampling rate, duration, level, harmonic structure, AM rate and the -3 dB band,
and writes results/p30_source.json.  No plotting, no side effects outside results/.
"""
import sys, io, os, glob, json, warnings
warnings.filterwarnings("ignore")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy import signal

ROOT = Path(r"solutions/C")
DATA = Path(r"<workspace>\2026apmcm官方文件\2026 APMCM Problems\2026 APMCM Problem C\date")
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)

INT16_FS = 32768.0


def tag(name):
    n = name.lower()
    if "flat" in n:
        return "flat"
    if "modulated" in n:
        return "mod"
    if "two-voice" in n or "two_voice" in n:
        return "tv"
    return "?"


def read_wav(p):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sr, x = wavfile.read(str(p))
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sr, x.astype(np.float64)


def hps_f0(x, sr, fmin=80.0, fmax=500.0, nfft=32768):
    """Harmonic product spectrum f0 estimate on the most energetic 4096-sample block."""
    fr = 4096
    n = len(x) // fr
    if n < 1:
        seg = x
    else:
        r = np.array([np.sqrt((x[i * fr:(i + 1) * fr] ** 2).mean()) for i in range(n)])
        i0 = int(np.argmax(r))
        seg = x[i0 * fr:(i0 + 1) * fr]
    seg = seg - seg.mean()
    F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=nfft))
    df = sr / nfft
    best, bestf = -np.inf, np.nan
    for f0 in np.arange(fmin, fmax, 0.25):
        s, cnt = 0.0, 0
        for h in range(1, 7):
            idx = int(round(f0 * h / df))
            if 0 < idx < len(F):
                s += 20 * np.log10(F[idx] + 1e-12)
                cnt += 1
        if cnt >= 4 and s > best:
            best, bestf = s, f0
    return float(bestf)


def harmonics(x, sr, f0, fmax=2000.0, tol_hz=12.0):
    """Peaks of the long-term spectrum that sit on an integer multiple of f0."""
    f, P = signal.welch(x, fs=sr, nperseg=4096, noverlap=3072, nfft=16384)
    Ps = signal.savgol_filter(P, 31, 2)
    m = (f >= 40) & (f <= fmax)
    ff, PP = f[m], Ps[m]
    idx, _ = signal.find_peaks(PP, prominence=PP.max() * 0.02)
    out = []
    for j in idx:
        fr_ = float(ff[j])
        h = fr_ / f0 if f0 > 0 else np.nan
        if np.isfinite(h) and abs(fr_ - round(h) * f0) <= tol_hz and 1 <= round(h) <= 12:
            out.append(dict(hz=round(fr_, 2), harmonic=int(round(h)),
                            rel_db=round(float(10 * np.log10(PP[j] / PP.max() + 1e-18)), 2)))
    out.sort(key=lambda r: -r["rel_db"])
    return out[:8]


def band3db(x, sr):
    f, P = signal.welch(x, fs=sr, nperseg=4096, noverlap=3072, nfft=16384)
    Ps = signal.savgol_filter(P, 51, 2)
    m = (f >= 40) & (f <= 6000)
    ff, PP = f[m], Ps[m]
    half = PP.max() / 2.0
    above = ff[PP >= half]
    return float(above.min()), float(above.max()), float(ff[np.argmax(PP)])


def am_analysis(x, sr, band_lo, band_hi):
    """Envelope-modulation analysis of the band-passed call.

    Uses the squared envelope decimated to 2 kHz.  A 1-150 Hz search on the raw
    envelope is dominated by DC leakage (it returns 1-1.7 Hz for every call),
    so the search band here is 8-70 Hz and the dominant line is reported with
    its prominence over the local median.  The autocorrelation of the 8-70 Hz
    band-limited squared envelope gives an independent rate estimate.
    """
    lo = max(30.0, band_lo * 0.6)
    hi = min(sr / 2 * 0.9, band_hi * 1.5)
    if hi <= lo * 1.2:
        lo, hi = 100.0, 2000.0
    sos = signal.butter(4, [lo, hi], btype="band", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos, x)
    env = np.abs(signal.hilbert(y))
    fs_env = 2000.0
    dec = max(1, int(round(sr / fs_env)))
    e = signal.resample_poly(env ** 2, 1, dec)
    fsr = sr / dec
    e = e - e.mean()
    nper = int(min(2048, max(64, len(e) // 2)))
    fe, Pe = signal.welch(e, fs=fsr, nperseg=nper,
                          noverlap=int(nper * 0.75), nfft=8192)
    m = (fe >= 8.0) & (fe <= 70.0)
    fb, Pb = fe[m], Pe[m]
    i = int(np.argmax(Pb))
    prom = float(Pb[i] / (np.median(Pb) + 1e-30))
    order = np.argsort(Pb)[::-1][:3]
    lines = sorted(float(fb[j]) for j in order)
    sos2 = signal.butter(4, [8.0, 70.0], btype="band", fs=fsr, output="sos")
    eb = signal.sosfiltfilt(sos2, e)
    ac = np.correlate(eb, eb, "full")[len(eb) - 1:]
    ac = ac / (ac[0] + 1e-30)
    lo_l, hi_l = int(fsr / 70.0), int(fsr / 8.0)
    seg = ac[lo_l:hi_l]
    j = int(np.argmax(seg)) + lo_l
    act = env > 0.2 * env.max()
    ev = env[act]
    depth = float((np.percentile(ev, 95) - np.percentile(ev, 5)) /
                  (np.percentile(ev, 95) + np.percentile(ev, 5) + 1e-15))
    share = float(Pb[i] / (Pb.sum() + 1e-30))
    return dict(am_hz=round(float(fb[i]), 2), am_hz_ac=round(float(fsr / j), 2),
                am_prominence=round(prom, 2),
                am_lines_hz=[round(v, 2) for v in lines],
                am_depth=round(depth, 3), am_peak_share=round(share, 4),
                am_band_lo_hz=round(lo, 1), am_band_hi_hz=round(hi, 1))


def main():
    wavs = sorted(DATA.glob("*.wav"))
    if len(wavs) != 3:
        print("WARN: found %d wav files" % len(wavs))
    out = {"source": "Supplementary5 audio recordings (3 WAV)",
           "data_dir": str(DATA), "n_wav": len(wavs),
           "method": dict(
               f0="harmonic product spectrum on the most energetic 4096-sample block, 80-500 Hz",
               harmonics="Welch long-term spectrum, peaks within 12 Hz of an integer multiple of f0",
               band="welch PSD, -3 dB edges around the spectral peak, 40-6000 Hz",
               am=("squared envelope decimated to 2 kHz; Welch PSD searched over 8-70 Hz "
                   "(a 1-150 Hz search returns 1-1.7 Hz DC leakage and is not used); "
                   "cross-checked by the autocorrelation of the 8-70 Hz band-limited envelope"),
               noise="RMS of the quietest 20 % of 20 ms frames, relative to the peak"),
           "calls": {}}
    for p in wavs:
        k = tag(p.name)
        sr, x = read_wav(p)
        peak = float(np.abs(x).max())
        xn = x / (peak + 1e-12)
        rms = float(np.sqrt((xn ** 2).mean()))
        f0 = hps_f0(xn, sr)
        h = harmonics(xn, sr, f0)
        lo, hi, fpk = band3db(xn, sr)
        am = am_analysis(xn, sr, lo, hi)
        # noise floor from the quietest 20 % of 20-ms frames
        fr = int(0.02 * sr)
        n = len(xn) // fr
        r = np.sqrt((xn[:n * fr].reshape(n, fr) ** 2).mean(axis=1))
        thr = np.percentile(r, 20)
        q = r <= thr
        quiet_rms = float(np.sqrt((r[q] ** 2).mean()))
        rec = dict(
            file=p.name, fs=int(sr), n_samples=int(len(x)), dur_s=round(len(x) / sr, 4),
            peak_dbfs=round(20 * np.log10(peak / INT16_FS), 2),
            rms_dbfs=round(20 * np.log10(rms * peak / INT16_FS), 2),
            rms_rel_peak_db=round(20 * np.log10(rms), 2),
            f0_hz=round(f0, 2),
            harmonics_hz=[hh["hz"] for hh in h],
            harmonics_rel_db=[hh["rel_db"] for hh in h],
            harmonics_h=[hh["harmonic"] for hh in h],
            band_lo_hz=round(lo, 1), band_hi_hz=round(hi, 1),
            bw_3db_hz=round(hi - lo, 1), f_peak_hz=round(fpk, 1),
            noise_rms_rel_peak_db=round(20 * np.log10(quiet_rms + 1e-15), 2),
        )
        rec.update(am)
        # compact synthesis recipe: the harmonics used to rebuild the call
        rec["synth_harmonics"] = [
            dict(hz=hh["hz"], rel_db=hh["rel_db"], amp_rel=round(float(10 ** (hh["rel_db"] / 20.0)), 5))
            for hh in h]
        out["calls"][k] = rec
        print(k, json.dumps(rec, ensure_ascii=False)[:400])
    with open(RES / "p30_source.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[saved]", RES / "p30_source.json")


if __name__ == "__main__":
    main()
