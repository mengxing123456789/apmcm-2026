# -*- coding: utf-8 -*-
"""33_snr_law.py — is the fitted fidelity curve the correlation law of signal plus noise?

For a received signal that is the emitted call plus additive noise, the normalized
correlation between emission and reception is F = SNR/(1+SNR).  With geometric spreading
and a fixed noise floor, SNR = A/d^h, so F(d) = A/(A+d^h).  That is the Hill family with
the ceiling fixed at one and the floor fixed at zero.  This script fits the constrained
law, reports how much LODO RMSE it costs against the free Hill fit, and inverts A for the
distance at which the signal and the noise have equal power.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from common import (RES, load_corr_long, composite_F, save_json, save_csv,
                    hill4, inv_hill4)

warnings.filterwarnings("ignore")
DIST = np.array([4, 8, 16, 32, 64, 128, 256], float)
CALLS = ["flat", "mod", "tv"]

w = composite_F(load_corr_long())
w = w[w.F.notna()].copy()


def snr_law(d, A, h):
    return A / (A + np.power(d, h))


def fit_law(d, y, se):
    wts = 1.0 / np.maximum(se, 1e-4) ** 2
    best = None
    for A0 in (1.0, 100.0, 1e4):
        for h0 in (1.0, 2.0, 4.0):
            r = least_squares(lambda p: np.sqrt(wts) * (snr_law(d, *p) - y),
                              [A0, h0], bounds=([1e-3, 0.05], [1e12, 20.0]), max_nfev=6000)
            if best is None or r.cost < best.cost:
                best = r
    return best.x if best is not None and np.all(np.isfinite(best.x)) else None


def fit_free(d, y, se):
    wts = 1.0 / np.maximum(se, 1e-4) ** 2
    best = None
    for p0 in ([0.95, 100.0, 2.0, 0.05], [1.0, 150.0, 3.0, 0.0]):
        r = least_squares(lambda p: np.sqrt(wts) * (hill4(d, *p) - y), p0,
                          bounds=([0.3, 1.0, 0.1, 0.0], [1.3, 2000.0, 12.0, 0.6]),
                          max_nfev=6000)
        if best is None or r.cost < best.cost:
            best = r
    return best.x if best is not None else None


def rmse(y, yhat):
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


rows = []
for ct in CALLS:
    sub = w[w.call_type == ct]
    y = np.array([sub.F[sub.distance == d].mean() for d in DIST])
    se = np.array([sub.F[sub.distance == d].std(ddof=1) / np.sqrt((sub.distance == d).sum())
                   for d in DIST])
    p_law = fit_law(DIST, y, se)
    p_free = fit_free(DIST, y, se)
    if p_law is None or p_free is None:
        print(ct, "fit failed")
        continue
    r_law, r_free = rmse(y, snr_law(DIST, *p_law)), rmse(y, hill4(DIST, *p_free))

    # leave-one-distance-out for both laws
    lodo_law, lodo_free = [], []
    for k in range(len(DIST)):
        m = np.arange(len(DIST)) != k
        pl = fit_law(DIST[m], y[m], se[m])
        pf = fit_free(DIST[m], y[m], se[m])
        if pl is not None:
            lodo_law.append((snr_law(DIST[k], *pl) - y[k]) ** 2)
        if pf is not None:
            lodo_free.append((hill4(DIST[k], *pf) - y[k]) ** 2)
    A, h = p_law
    rows.append(dict(
        call_type=ct,
        A=float(A), h=float(h),
        d_noise_parity=float(np.power(A, 1.0 / h)),
        law_rmse=float(r_law), free_rmse=float(r_free),
        law_lodo_rmse=float(np.sqrt(np.mean(lodo_law))),
        free_lodo_rmse=float(np.sqrt(np.mean(lodo_free))),
        ceiling_free=float(p_free[0]), floor_free=float(p_free[3]),
        d50_free=float(p_free[1]), d50_law=float(np.power(A, 1.0 / h) * (1.0 / 1.0) ** (1 / h)),
        pred4_law=float(snr_law(4.0, A, h)), pred256_law=float(snr_law(256.0, A, h)),
        obs4=float(y[0]), obs256=float(y[-1]),
    ))
    print(ct, "A=%.4g h=%.3f  lawLODO=%.4f freeLODO=%.4f" %
          (A, h, rows[-1]["law_lodo_rmse"], rows[-1]["free_lodo_rmse"]))

df = pd.DataFrame(rows)
save_csv(df, "p2_snr_law.csv")
save_json(dict(
    note="F(d)=A/(A+d^h) is the correlation of a call plus a noise floor under geometric "
         "spreading; it is the Hill family with ceiling one and floor zero. d_parity is the "
         "distance at which signal and noise have equal power.",
    rows=rows,
    mean_law_lodo=float(df.law_lodo_rmse.mean()),
    mean_free_lodo=float(df.free_lodo_rmse.mean()),
    worst_cell_gap=float((df.law_lodo_rmse - df.free_lodo_rmse).max()),
), "p2_snr_law.json")
print("wrote results/p2_snr_law.json")
print(df.round(4).to_string(index=False))
