# -*- coding: utf-8 -*-
"""Common paths, data loaders and statistical helpers for the final 2026 APMCM Problem C build."""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
from scipy import stats

DATA = Path(r"<workspace>\2026apmcm官方文件\2026 APMCM Problems\2026 APMCM Problem C\date")
ROOT = Path(r"solutions/C")
RES = ROOT / "results"
FIG = ROOT / "figures"
WORK = ROOT / "work"
for _p in (RES, FIG, WORK):
    _p.mkdir(parents=True, exist_ok=True)

CALL_ORDER = ["flat", "mod", "tv"]


def load01():
    df = pd.read_csv(DATA / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv")
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    return df


def load02():
    df = pd.read_csv(DATA / "Data02_AfricanPenguins_playbacks_data.csv")
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    return df


CORR_FILES = {
    ("flat", "spectrogram"): "Data03_correlation1m_flat_call_spectrogram.csv",
    ("mod", "spectrogram"): "Data04_correlation1m_modulated_call_spectrogram.csv",
    ("tv", "spectrogram"): "Data05_correlation1m_twovoice_call_spectrogram.csv",
    ("flat", "spectrum"): "Data06_correlation1m_flat_call_amplitude_spectrum.csv",
    ("mod", "spectrum"): "Data07_correlation1m_modulated_call_amplitude_spectrum.csv",
    ("tv", "spectrum"): "Data08_correlation1m_twovoice_call_amplitude_spectrum.csv",
    ("flat", "envelope"): "Data09_correlation1m_flat_call_envelope.csv",
    ("mod", "envelope"): "Data10_correlation1m_modulated_call_envelope.csv",
    ("tv", "envelope"): "Data11_correlation1m_twovoice_call_envelope.csv",
}
DISTANCES = [4, 8, 16, 32, 64, 128, 256]


def load_corr_long():
    rows = []
    for (ctype, metric), fn in CORR_FILES.items():
        wide = pd.read_csv(DATA / fn)
        wide.columns = [str(c).strip() for c in wide.columns]
        for j, d in enumerate(DISTANCES):
            col = wide.columns[j]
            vals = pd.to_numeric(wide[col], errors="coerce")
            for i, v in enumerate(vals):
                rows.append(dict(call_type=ctype, metric=metric, distance=d, rep=i + 1, corr=v))
    return pd.DataFrame(rows)


def composite_F(long=None):
    """Equal-weight composite fidelity F = mean of the three correlation metrics."""
    if long is None:
        long = load_corr_long()
    w = long.pivot_table(index=["call_type", "distance", "rep"], columns="metric",
                         values="corr", dropna=False).reset_index()
    w["F"] = w[["spectrogram", "spectrum", "envelope"]].mean(axis=1, skipna=True)
    return w


def save_json(obj, name):
    path = RES / name
    def _default(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        return str(o)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_default)
    print(f"[saved] {path}")
    return path


def save_csv(df, name):
    path = RES / name
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"[saved] {path}")
    return path


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def cramers_v(tab):
    tab = np.asarray(tab, dtype=float)
    n = tab.sum()
    if n == 0:
        return float("nan")
    exp = tab.sum(1, keepdims=True) @ tab.sum(0, keepdims=True) / n
    mask = exp > 0
    chi2 = ((tab[mask] - exp[mask]) ** 2 / exp[mask]).sum()
    r, k = tab.shape
    return float(np.sqrt(chi2 / (n * (min(r, k) - 1))))


def wilson_ci(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(centre - half), float(centre + half))


def boot_ci(values, stat=np.mean, n_boot=2000, seed=20261126, alpha=0.05):
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) < 3:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    bs = np.array([stat(rng.choice(v, size=len(v), replace=True)) for _ in range(n_boot)])
    return (float(np.quantile(bs, alpha / 2)), float(np.quantile(bs, 1 - alpha / 2)))


def cles(x, y):
    """Common-language effect size P(X>Y)+0.5 P(X=Y), via Mann-Whitney U."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    x = x[np.isfinite(x)]; y = y[np.isfinite(y)]
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    u = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return float(u / (len(x) * len(y)))


def rank_biserial(x, y):
    """Rank-biserial r = 2*CLES-1 for independent samples (positive => x tends larger)."""
    c = cles(x, y)
    return float(2 * c - 1) if np.isfinite(c) else float("nan")


def bowley(q25, q50, q75):
    q25 = np.asarray(q25, float); q50 = np.asarray(q50, float); q75 = np.asarray(q75, float)
    den = q75 - q25
    with np.errstate(divide="ignore", invalid="ignore"):
        b = (q75 + q25 - 2 * q50) / den
    return b


def firth_logit(X, y, max_iter=300, tol=1e-9):
    """Firth penalised logistic regression (Jeffreys prior), IRLS with step halving."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    beta = np.zeros(X.shape[1])
    for it in range(max_iter):
        eta = np.clip(X @ beta, -30, 30)
        p = 1 / (1 + np.exp(-eta))
        W = np.maximum(p * (1 - p), 1e-8)
        XW = X * W[:, None]
        I = XW.T @ X
        Iinv = np.linalg.pinv(I)
        h = np.einsum("ij,jk,ik->i", XW, Iinv, X)
        U = X.T @ (y - p + h * (0.5 - p))
        delta = Iinv @ U
        step = 1.0
        for _ in range(25):
            bn = beta + step * delta
            if np.all(np.isfinite(bn)):
                beta = bn
                break
            step /= 2
        if np.max(np.abs(step * delta)) < tol:
            break
    eta = np.clip(X @ beta, -30, 30)
    p = 1 / (1 + np.exp(-eta))
    W = np.maximum(p * (1 - p), 1e-8)
    cov = np.linalg.pinv((X * W[:, None]).T @ X)
    se = np.sqrt(np.clip(np.diag(cov), 0, None))
    return beta, se, it + 1


def design_matrix(data, call_only=False, ref="control"):
    """Design matrix for the playback models: CallType + Context + Distance_z + Npenguins_z."""
    d = data.copy()
    parts = [np.ones((len(d), 1))]; names = ["Intercept"]
    if call_only:
        levels = [c for c in CALL_ORDER if c != "flat"]
        for lev in levels:
            parts.append((d["CallType"] == lev).astype(float).values[:, None]); names.append(f"CallType[{lev}]")
    else:
        for lev in CALL_ORDER:
            parts.append((d["CallType"] == lev).astype(float).values[:, None]); names.append(f"CallType[{lev}]")
    for lev in ["after", "searching"]:
        parts.append((d["Context"] == lev).astype(float).values[:, None]); names.append(f"Context[{lev}]")
    parts.append(d["Distance_c"].values[:, None]); names.append("Distance_z")
    parts.append(d["Npenguins_c"].values[:, None]); names.append("Npenguins_z")
    return np.hstack(parts), names


def firth_table(data, outcome, call_only=False):
    X, names = design_matrix(data, call_only=call_only)
    y = data[outcome].values.astype(float)
    beta, se, nit = firth_logit(X, y)
    z = beta / np.where(se > 0, se, np.nan)
    p = 2 * stats.norm.sf(np.abs(z))
    return pd.DataFrame([dict(term=nm, coef=float(b), se=float(s), z=float(zz), p=float(pp),
                              lo=float(b - 1.96 * s), hi=float(b + 1.96 * s), n=len(data),
                              events=int(y.sum()), iters=nit)
                         for nm, b, s, zz, pp in zip(names, beta, se, z, p)])


# ---------------- decay model families ----------------
def exp2(d, a, b):
    return a * np.exp(-d / b)


def power2(d, a, b):
    return a * np.power(d, -b)


def logit4(d, L, k, d0, base):
    return base + (L - base) / (1 + np.exp(k * (d - d0)))


def hill4(d, L, d50, h, base):
    return base + (L - base) / (1 + (d / d50) ** h)


def inv_exp2(p, thr):
    a, b = p
    return float(-b * np.log(thr / a)) if 0 < thr < a else float("nan")


def inv_power2(p, thr):
    a, b = p
    return float((thr / a) ** (-1.0 / b)) if 0 < thr < a else float("nan")


def inv_logit4(p, thr):
    L, k, d0, base = p
    if not (min(base, L) < thr < max(base, L)):
        return float("nan")
    return float(d0 + np.log((L - thr) / (thr - base)) / k)


def inv_hill4(p, thr):
    L, d50, h, base = p
    if not (min(base, L) < thr < max(base, L)):
        return float("nan")
    return float(d50 * ((L - thr) / (thr - base)) ** (1.0 / h))
