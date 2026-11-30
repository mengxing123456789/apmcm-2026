# -*- coding: utf-8 -*-
"""00_audit.py — Data audit for 2026 APMCM Problem C.

Produces results/audit.json: file inventory (sha256), structural facts, per-column
missingness, the Data01 missingness-by-call-type table (the core of P1), Data02 design
balance, and the correlation-file independence diagnostics.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy import stats
from common import (DATA, RES, load01, load02, load_corr_long, save_json, save_csv,
                    cramers_v, sha256)

out = {}

# ---------------------------------------------------------------- file inventory
files = sorted([p for p in DATA.iterdir() if p.is_file()])
inv = []
for p in files:
    inv.append(dict(name=p.name, bytes=p.stat().st_size, sha256=sha256(p)))
out["files"] = inv
print("files:", len(inv))

# ---------------------------------------------------------------- Data01
d1 = load01()
out["data01_shape"] = list(d1.shape)
out["data01_n_by_calltype"] = d1.CallType.value_counts().to_dict()
out["data01_locations"] = d1.Location.value_counts().to_dict()
out["data01_dates"] = [str(d1.Date.min().date()), str(d1.Date.max().date())]
out["data01_n_dates"] = int(d1.Date.nunique())

num_cols = ["Duration", "F01", "F02", "Fpeak", "Q25", "Q50", "Q75", "PulseRate"]
miss = []
for c in num_cols:
    miss.append(dict(column=c, missing=int(d1[c].isna().sum()), total=len(d1),
                     pct=float(d1[c].isna().mean() * 100),
                     nunique=int(d1[c].nunique()),
                     min=float(d1[c].min()), max=float(d1[c].max()),
                     median=float(d1[c].median())))
out["data01_missing_overall"] = miss

byct = []
for ct in ["flat", "mod", "tv"]:
    s = d1[d1.CallType == ct]
    row = dict(call_type=ct, n=len(s))
    for c in num_cols:
        row[f"miss_{c}"] = int(s[c].isna().sum())
        row[f"med_{c}"] = float(s[c].median()) if s[c].notna().any() else None
    byct.append(row)
out["data01_missing_by_calltype"] = byct
print(pd.DataFrame(byct).to_string(index=False))

# missing-pattern combinations
pat = d1[["F02", "PulseRate", "CallType"]].copy()
pat["F02"] = pat.F02.isna().astype(int); pat["PulseRate"] = pat.PulseRate.isna().astype(int)
pat["pattern"] = pat.F02.astype(str) + pat.PulseRate.astype(str)
out["data01_missing_patterns"] = (pat.groupby(["pattern", "CallType"]).size()
                                  .reset_index(name="n").to_dict("records"))
out["data01_pattern_counts"] = pat.pattern.value_counts().to_dict()

# chi-square / Fisher for missingness vs call type, plus Cramer's V
for c in ["F02", "PulseRate"]:
    tab = pd.crosstab(d1.CallType, d1[c].isna())
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    out[f"data01_missing_test_{c}"] = dict(chi2=float(chi2), df=int(dof), p=float(p),
                                           cramers_v=cramers_v(tab.values),
                                           table=tab.to_dict())
    print(c, "chi2", round(chi2, 2), "p", p, "V", round(cramers_v(tab.values), 3))

# phi between the two missing indicators
m1 = d1.F02.isna().astype(int); m2 = d1.PulseRate.isna().astype(int)
phi = float(np.corrcoef(m1, m2)[0, 1])
out["data01_missing_phi"] = phi
out["data01_both_missing"] = int(((m1 == 1) & (m2 == 1)).sum())
out["data01_f02_missing_pulse_observed"] = int(((m1 == 1) & (m2 == 0)).sum())

# derived features (definition used throughout)
d1["B"] = d1.Q75 - d1.Q25
d1["Bowley"] = (d1.Q75 + d1.Q25 - 2 * d1.Q50) / d1.B.replace(0, np.nan)
d1["Centroid"] = (d1.Q25 + d1.Q50 + d1.Q75) / 3.0
out["data01_derived_ranges"] = {
    c: dict(min=float(d1[c].min()), max=float(d1[c].max()), median=float(d1[c].median()))
    for c in ["B", "Bowley", "Centroid"]}
out["data01_negative_B"] = int((d1.B <= 0).sum())
out["data01_bowley_extreme"] = int((d1.Bowley.abs() > 1).sum())
save_csv(d1, "p1_data01_derived.csv")

# ---------------------------------------------------------------- Data02
d2 = load02()
out["data02_shape"] = list(d2.shape)
out["data02_n_exp"] = int(d2.expID.nunique())
out["data02_type_counts"] = d2.Type.value_counts().to_dict()
out["data02_calltype_counts"] = d2.CallType.value_counts().to_dict()
out["data02_context_counts"] = d2.Context.value_counts().to_dict()
out["data02_distance_counts"] = {str(k): int(v) for k, v in d2.Distance.value_counts().sort_index().items()}
out["data02_ntrack"] = int(d2.PlaybackTrack.nunique())
out["data02_dates"] = [str(d2.Date.min().date()), str(d2.Date.max().date())]
out["data02_ndates"] = int(d2.Date.nunique())
# group sizes per experiment (matches Supplementary 1: N=139 tested groups)
gs = d2.groupby("expID").Npenguins.first()
out["group_size_distribution"] = {str(k): int(v) for k, v in gs.value_counts().sort_index().items()}
out["group_size_summary"] = dict(n=int(len(gs)), mean=float(gs.mean()), sd=float(gs.std(ddof=1)),
                                 median=float(gs.median()), q25=float(gs.quantile(.25)),
                                 q75=float(gs.quantile(.75)), min=int(gs.min()), max=int(gs.max()),
                                 total=int(gs.sum()))
print("group size:", out["group_size_summary"])

# per-exp consistency of predictors
chk = d2.groupby("expID").agg(n=("Type", "size"), ncall=("Type", lambda s: (s == "call").sum()),
                              nctl=("Type", lambda s: (s == "control").sum()),
                              ndist=("Distance", "nunique"), nnp=("Npenguins", "nunique"),
                              nctx=("Context", "nunique"), ntrk=("PlaybackTrack", "nunique"))
out["data02_pair_check"] = dict(all_two=bool((chk.n == 2).all()), all_one_each=bool(((chk.ncall == 1) & (chk.nctl == 1)).all()),
                                all_same_np=bool((chk.nnp == 1).all()), all_same_ctx=bool((chk.nctx == 1).all()))
# distance recorded per call vs control row: 90/139 pairs differ (a data-quality fact used in P3 sensitivity)
pd_dist = d2.pivot_table(index="expID", columns="Type", values="Distance", aggfunc="first")
pd_dist["diff"] = pd_dist["call"] - pd_dist["control"]
out["data02_pair_distance"] = dict(n_pairs=int(len(pd_dist)),
                                   n_mismatch=int((pd_dist["diff"] != 0).sum()),
                                   pct_mismatch=float((pd_dist["diff"] != 0).mean() * 100),
                                   median_abs_diff=float(pd_dist["diff"].abs().median()),
                                   max_abs_diff=float(pd_dist["diff"].abs().max()),
                                   diff_counts={str(int(k)): int(v) for k, v in pd_dist["diff"].value_counts().sort_index().items()})
print("pair distance mismatch:", out["data02_pair_distance"])
np_dist = d2.pivot_table(index="expID", columns="Type", values="Npenguins", aggfunc="first")
out["data02_pair_np_mismatch"] = int((np_dist["call"] != np_dist["control"]).sum())

resp_cols = ["ResponseYesNo", "HeadsUpYesNo", "ApproachYesNo", "VocalYesNo",
             "HeadsUpLatency", "HeadsUpDuration", "ApproachLatency", "ApproachDuration",
             "ApproachRelDist", "VocalLatency", "VocalNcalls", "VocalRelNCalls"]
mrows = []
for c in resp_cols:
    mrows.append(dict(column=c, missing=int(d2[c].isna().sum()), total=len(d2),
                      pct=float(d2[c].isna().mean() * 100)))
out["data02_missing"] = mrows
print(pd.DataFrame(mrows).to_string(index=False))

# response rates, raw
out["data02_response_by_type"] = {
    t: dict(n=int((d2.Type == t).sum()), yes=int(d2[d2.Type == t].ResponseYesNo.sum()),
            rate=float(d2[d2.Type == t].ResponseYesNo.mean()))
    for t in ["call", "control"]}
out["data02_response_by_calltype"] = {
    ct: dict(n=int((d2.CallType == ct).sum()), yes=int(d2[d2.CallType == ct].ResponseYesNo.sum()),
             rate=float(d2[d2.CallType == ct].ResponseYesNo.mean()))
    for ct in ["control", "flat", "mod", "tv"]}
print("response:", out["data02_response_by_type"])

# distance / group-size confounding: correlation between Distance and Npenguins
out["data02_corr_distance_np"] = float(np.corrcoef(d2.Distance, d2.Npenguins)[0, 1])
out["data02_distance_median"] = float(d2.Distance.median())
out["data02_distance_iqr"] = [float(d2.Distance.quantile(.25)), float(d2.Distance.quantile(.75))]
# share of trials at <=100 m
out["data02_share_le100"] = float((d2.Distance <= 100).mean())
# playback track balance
tr = d2.groupby("PlaybackTrack").agg(n=("Type", "size"), ctype=("CallType", "first"))
out["data02_track_counts"] = tr.n.describe().to_dict()
out["data02_track_calltypes"] = tr.ctype.value_counts().to_dict()

# ---------------------------------------------------------------- correlation data
long = load_corr_long()
out["corr_shape"] = list(long.shape)
out["corr_missing_total"] = int(long["corr"].isna().sum())
out["corr_missing_by_metric"] = long.groupby("metric")["corr"].apply(lambda s: int(s.isna().sum())).to_dict()
out["corr_missing_by_calltype"] = long.groupby("call_type")["corr"].apply(lambda s: int(s.isna().sum())).to_dict()
out["corr_missing_by_distance"] = {str(k): int(v) for k, v in long.groupby("distance")["corr"].apply(lambda s: s.isna().sum()).items()}
out["corr_range"] = [float(long["corr"].min()), float(long["corr"].max())]

# column correlation structure: are the 300 rows repeated measures of the same items?
struct = []
for (ct, metric), grp in long.groupby(["call_type", "metric"]):
    wide = grp.pivot_table(index="rep", columns="distance", values="corr")
    r48 = wide[4].corr(wide[8]); r4_256 = wide[4].corr(wide[256])
    # lag-1 autocorrelation of the row means across 'rep'
    rowmean = wide.mean(axis=1)
    ac1 = rowmean.autocorr(1)
    struct.append(dict(call_type=ct, metric=metric, r_4_8=float(r48), r_4_256=float(r4_256),
                       lag1_rowmean=float(ac1)))
out["corr_structure"] = struct
print(pd.DataFrame(struct).round(3).to_string(index=False))

# empirical means per distance (already useful for sanity)
emp = long.groupby(["call_type", "metric", "distance"])["corr"].agg(["mean", "std", "count"]).reset_index()
save_csv(emp, "p2_empirical_means.csv")
out["corr_n_per_cell"] = sorted(set(emp["count"].tolist()))

# Data01 derived summary per call type
der = []
for ct in ["flat", "mod", "tv"]:
    s = d1[d1.CallType == ct]
    der.append(dict(call_type=ct, n=len(s), B_median=float(s.B.median()), B_iqr=float(s.B.quantile(.75) - s.B.quantile(.25)),
                    bowley_median=float(s.Bowley.median()), centroid_median=float(s.Centroid.median())))
out["data01_derived_by_calltype"] = der
print(pd.DataFrame(der).round(2).to_string(index=False))

save_json(out, "audit.json")
print("AUDIT DONE")


