# -*- coding: utf-8 -*-
"""01_p1.py — P1: descriptive statistics, distributional tests with effect sizes,
and the missingness-mechanism audit with two side-by-side classifier arms.

Outputs: p1_descriptive.csv, p1_kruskal.csv, p1_dunn.csv, p1_mannwhitney.csv,
p1_classifier.csv, p1_importance.csv, p1_hierarchical.csv, p1_results.json
"""
import sys, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, recall_score, confusion_matrix
from sklearn.inspection import permutation_importance
from common import (RES, load01, save_json, save_csv, cramers_v, bowley,
                    cles, rank_biserial, boot_ci)

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261126)

d1 = load01()
d1["B"] = d1.Q75 - d1.Q25
d1["Bowley"] = bowley(d1.Q25, d1.Q50, d1.Q75)
d1["Centroid"] = (d1.Q25 + d1.Q50 + d1.Q75) / 3.0

VARS = ["Duration", "F01", "F02", "Fpeak", "Q25", "Q50", "Q75", "PulseRate", "B", "Bowley", "Centroid"]
out = {"n_total": int(len(d1)), "n_by_calltype": d1.CallType.value_counts().to_dict()}

# ---------------------------------------------------------------- 1. descriptives
rows = []
for ct in ["flat", "mod", "tv"]:
    s = d1[d1.CallType == ct]
    for v in VARS:
        x = s[v].dropna().astype(float)
        row = dict(call_type=ct, variable=v, n=int(len(x)), missing=int(s[v].isna().sum()),
                   mean=float(x.mean()) if len(x) else None, sd=float(x.std(ddof=1)) if len(x) > 1 else None,
                   median=float(x.median()) if len(x) else None,
                   q1=float(x.quantile(.25)) if len(x) else None,
                   q3=float(x.quantile(.75)) if len(x) else None,
                   iqr=float(x.quantile(.75) - x.quantile(.25)) if len(x) else None,
                   min=float(x.min()) if len(x) else None, max=float(x.max()) if len(x) else None,
                   bowley=float(bowley(x.quantile(.25), x.median(), x.quantile(.75))) if len(x) > 2 else None)
        rows.append(row)
desc = pd.DataFrame(rows)
save_csv(desc, "p1_descriptive.csv")
out["descriptives"] = desc.round(4).to_dict("records")

# pooled descriptive for reference
pool = []
for v in VARS:
    x = d1[v].dropna().astype(float)
    pool.append(dict(variable=v, n=len(x), missing=int(d1[v].isna().sum()), median=float(x.median()),
                     q1=float(x.quantile(.25)), q3=float(x.quantile(.75)), mean=float(x.mean()), sd=float(x.std(ddof=1))))
out["pooled"] = pool

# ---------------------------------------------------------------- 2. Kruskal-Wallis
kw_rows = []
for v in VARS:
    groups = [d1.loc[d1.CallType == ct, v].dropna().astype(float).values for ct in ["flat", "mod", "tv"]]
    if min(len(g) for g in groups) < 3:
        kw_rows.append(dict(variable=v, H=np.nan, df=2, p=np.nan, epsilon2=np.nan, N=int(sum(len(g) for g in groups)),
                            n_flat=len(groups[0]), n_mod=len(groups[1]), n_tv=len(groups[2]), note="not_testable_empty_group"))
        continue
    H, p = stats.kruskal(*groups)
    N = sum(len(g) for g in groups); k = 3
    eps2 = max(0.0, (H - k + 1) / (N - k))
    kw_rows.append(dict(variable=v, H=float(H), df=2, p=float(p), epsilon2=float(eps2), N=int(N),
                        n_flat=len(groups[0]), n_mod=len(groups[1]), n_tv=len(groups[2])))
kw = pd.DataFrame(kw_rows)
save_csv(kw, "p1_kruskal.csv")
out["kruskal"] = kw.round(6).to_dict("records")
print(kw.round(3).to_string(index=False))

# ---------------------------------------------------------------- 3. Dunn + Mann-Whitney + CLES
def dunn(data, var, groups):
    sub = data[[var, "CallType"]].dropna()
    n = len(sub)
    ranks = stats.rankdata(sub[var].values)
    sub = sub.assign(rank=ranks)
    # tie correction
    _, counts = np.unique(sub[var].values, return_counts=True)
    tie = np.sum(counts ** 3 - counts) / (12 * (n - 1))
    rows = []
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            a, b = groups[i], groups[j]
            xa = sub[sub.CallType == a]; xb = sub[sub.CallType == b]
            if len(xa) == 0 or len(xb) == 0:
                continue
            diff = xb["rank"].mean() - xa["rank"].mean()
            se = np.sqrt((n * (n + 1) / 12 - tie) * (1 / len(xa) + 1 / len(xb)))
            z = diff / se
            p = 2 * stats.norm.sf(abs(z))
            rows.append(dict(variable=var, group1=a, group2=b, mean_rank1=float(xa["rank"].mean()),
                             mean_rank2=float(xb["rank"].mean()), z=float(z), p_raw=float(p)))
    return rows

dunn_rows = []
for v in VARS:
    dunn_rows += dunn(d1, v, ["flat", "mod", "tv"])
dunn_df = pd.DataFrame(dunn_rows)
# Holm within each variable (3 pairs)
dunn_df["p_holm"] = np.nan
for v, g in dunn_df.groupby("variable"):
    idx = g.index
    p = g.p_raw.values
    order = np.argsort(p)
    adj = np.empty_like(p)
    m = len(p); prev = 0
    for rank, k in enumerate(order):
        val = min(1.0, (m - rank) * p[k]); val = max(val, prev); prev = val
        adj[k] = val
    dunn_df.loc[idx, "p_holm"] = adj
save_csv(dunn_df, "p1_dunn.csv")
out["dunn"] = dunn_df.round(6).to_dict("records")

mw_rows = []
for v in VARS:
    for a, b in [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]:
        xa = d1.loc[d1.CallType == a, v].dropna().astype(float).values
        xb = d1.loc[d1.CallType == b, v].dropna().astype(float).values
        if len(xa) < 3 or len(xb) < 3:
            continue
        U, p = stats.mannwhitneyu(xa, xb, alternative="two-sided")
        c = cles(xa, xb)
        # Hodges-Lehmann shift (median of pairwise differences, subsampled if large)
        diffs = np.subtract.outer(xb, xa).ravel()
        if len(diffs) > 200000:
            diffs = RNG.choice(diffs, 200000, replace=False)
        hl = float(np.median(diffs))
        # bootstrap CI of CLES
        bs = []
        for _ in range(500):
            ca = RNG.choice(xa, len(xa), replace=True); cb = RNG.choice(xb, len(xb), replace=True)
            bs.append(cles(ca, cb))
        mw_rows.append(dict(variable=v, group1=a, group2=b, U=float(U), p=float(p),
                            CLES=float(c), rank_biserial=float(2 * c - 1),
                            CLES_lo=float(np.quantile(bs, .025)), CLES_hi=float(np.quantile(bs, .975)),
                            HL_shift=hl, n1=len(xa), n2=len(xb)))
mw = pd.DataFrame(mw_rows)
save_csv(mw, "p1_mannwhitney.csv")
out["mannwhitney"] = mw.round(5).to_dict("records")

# ---------------------------------------------------------------- 4. missingness audit
miss = {}
for c in ["F02", "PulseRate"]:
    tab = pd.crosstab(d1.CallType, d1[c].isna())
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    miss[c] = dict(by_group={ct: dict(n=int((d1.CallType == ct).sum()), missing=int(d1.loc[d1.CallType == ct, c].isna().sum()),
                                      pct=float(d1.loc[d1.CallType == ct, c].isna().mean() * 100)) for ct in ["flat", "mod", "tv"]},
                   chi2=float(chi2), df=int(dof), p=float(p), cramers_v=float(cramers_v(tab.values)))
    print(c, miss[c]["by_group"], "chi2", chi2, "p", p, "V", cramers_v(tab.values))
out["missingness"] = miss
# among observed cases, do values differ? (tests whether the *values* carry signal)
obs_tests = {}
for v in ["F02", "PulseRate"]:
    sub = d1[d1[v].notna()]
    groups = [sub.loc[sub.CallType == ct, v].values for ct in sub.CallType.unique()]
    if len(groups) >= 2 and min(len(g) for g in groups) >= 3:
        H, p = stats.kruskal(*groups)
        obs_tests[v] = dict(groups={ct: int((sub.CallType == ct).sum()) for ct in sub.CallType.unique()},
                            medians={ct: float(sub.loc[sub.CallType == ct, v].median()) for ct in sub.CallType.unique()},
                            H=float(H), p=float(p))
out["observed_value_tests"] = obs_tests
print("observed value tests", obs_tests)

# ---------------------------------------------------------------- 5. classifier arms
CORE = ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]
d1["F02_miss"] = d1.F02.isna().astype(int)
d1["PR_miss"] = d1.PulseRate.isna().astype(int)
ARMS = {
    "A_core6": CORE,
    "B_core6_plus_missing": CORE + ["F02_miss", "PR_miss"],
    "C_missing_only": ["F02_miss", "PR_miss"],
}
y = d1.CallType.values

def make_model(kind):
    if kind == "rf":
        return RandomForestClassifier(n_estimators=500, max_features="sqrt", min_samples_leaf=2,
                                      class_weight="balanced", random_state=42, n_jobs=-1)
    if kind == "svm":
        return Pipeline([("sc", StandardScaler()), ("m", SVC(kernel="rbf", C=3.0, gamma="scale",
                                                             class_weight="balanced", random_state=42))])
    return Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
                     ("m", LogisticRegression(max_iter=3000, class_weight="balanced"))])

def evaluate(X, y, kind, n_splits=5, n_repeats=10):
    cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=2026)
    scores, fold_rows = [], []
    for fold, (tr, te) in enumerate(cv.split(X, y)):
        model = make_model(kind)
        # median imputation fitted on the training fold only
        Xtr = pd.DataFrame(X).iloc[tr].copy(); Xte = pd.DataFrame(X).iloc[te].copy()
        med = Xtr.median(numeric_only=True)
        Xtr = Xtr.fillna(med); Xte = Xte.fillna(med)
        model.fit(Xtr.values, y[tr])
        pred = model.predict(Xte.values)
        ba = balanced_accuracy_score(y[te], pred)
        rec = recall_score(y[te], pred, average=None, labels=["flat", "mod", "tv"], zero_division=0)
        scores.append(ba); fold_rows.append(dict(fold=fold, repeat=fold // n_splits, ba=ba,
                                                 rec_flat=rec[0], rec_mod=rec[1], rec_tv=rec[2]))
    return np.array(scores), pd.DataFrame(fold_rows)

clf_rows = []
for arm, cols in ARMS.items():
    X = d1[cols].copy()
    for kind in ["rf", "svm", "logit"]:
        scores, folds = evaluate(X, y, kind)
        lo, hi = np.quantile(scores, [.025, .975])
        clf_rows.append(dict(arm=arm, model=kind, n_features=len(cols), mean_ba=float(scores.mean()),
                             sd=float(scores.std(ddof=1)), lo=float(lo), hi=float(hi),
                             rec_flat=float(folds.rec_flat.mean()), rec_mod=float(folds.rec_mod.mean()),
                             rec_tv=float(folds.rec_tv.mean()), n_folds=len(scores)))
        print(f"{arm:24s} {kind:6s} BA={scores.mean():.3f} [{lo:.3f},{hi:.3f}] "
              f"rec={folds.rec_flat.mean():.2f}/{folds.rec_mod.mean():.2f}/{folds.rec_tv.mean():.2f}")
clf = pd.DataFrame(clf_rows)
save_csv(clf, "p1_classifier.csv")
out["classifiers"] = clf.round(4).to_dict("records")

# ---------------------------------------------------------------- 6. permutation importance (RF, cross-validated)
imp_rows = []
for arm in ["A_core6", "B_core6_plus_missing"]:
    cols = ARMS[arm]; X = d1[cols].copy().values
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=7)
    vals = []
    for tr, te in cv.split(X, y):
        med = np.nanmedian(X[tr], axis=0)
        Xtr = np.where(np.isnan(X[tr]), med, X[tr]); Xte = np.where(np.isnan(X[te]), med, X[te])
        m = RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=42, n_jobs=-1).fit(Xtr, y[tr])
        r = permutation_importance(m, Xte, y[te], n_repeats=10, random_state=42, scoring="balanced_accuracy")
        vals.append(r.importances_mean)
    vals = np.array(vals)
    for j, c in enumerate(cols):
        imp_rows.append(dict(arm=arm, feature=c, importance=float(vals[:, j].mean()),
                             sd=float(vals[:, j].std(ddof=1))))
imp = pd.DataFrame(imp_rows)
save_csv(imp, "p1_importance.csv")
out["importance"] = imp.round(4).to_dict("records")
print(imp.round(3).to_string(index=False))

# ---------------------------------------------------------------- 7. hierarchical discrimination
hier = []
def auc_cv(mask, label, cols, kind="rf"):
    X = d1.loc[mask, cols].copy(); yy = label
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=11)
    aucs, accs = [], []
    for tr, te in cv.split(X, yy):
        med = X.iloc[tr].median(numeric_only=True)
        m = make_model(kind).fit(X.iloc[tr].fillna(med).values, yy[tr])
        p = m.predict_proba(X.iloc[te].fillna(med).values)[:, 1]
        aucs.append(roc_auc_score(yy[te], p)); accs.append(balanced_accuracy_score(yy[te], m.predict(X.iloc[te].fillna(med).values)))
    return float(np.mean(aucs)), float(np.quantile(aucs, .025)), float(np.quantile(aucs, .975)), float(np.mean(accs))

# flat vs non-flat
mask = np.ones(len(d1), dtype=bool)
lab = (d1.CallType != "flat").astype(int).values
auc, lo, hi, ba = auc_cv(mask, lab, CORE)
hier.append(dict(task="flat_vs_nonflat", model="rf", auc=auc, auc_lo=lo, auc_hi=hi, balanced_accuracy=ba, n=int(mask.sum())))
# mod vs tv, also with missing indicators
mask2 = (d1.CallType.isin(["mod", "tv"])).values
lab2 = (d1.CallType[mask2] == "tv").astype(int).values
for cols, tag in [(CORE, "core6"), (CORE + ["F02_miss", "PR_miss"], "core6+miss")]:
    auc, lo, hi, ba = auc_cv(mask2, lab2, cols)
    hier.append(dict(task="mod_vs_tv", model="rf", features=tag, auc=auc, auc_lo=lo, auc_hi=hi, balanced_accuracy=ba, n=int(mask2.sum())))
hier_df = pd.DataFrame(hier)
save_csv(hier_df, "p1_hierarchical.csv")
out["hierarchical"] = hier_df.round(4).to_dict("records")
print(hier_df.round(3).to_string(index=False))

# ---------------------------------------------------------------- 8. pairwise RF LOOCV (repeated 5-fold) separability
sep = []
for a, b in [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]:
    sub = d1[d1.CallType.isin([a, b])].copy()
    X = sub[CORE].values; yy = (sub.CallType == b).astype(int).values
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=3)
    accs = []
    for tr, te in cv.split(X, yy):
        med = np.nanmedian(X[tr], axis=0)
        m = RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=42, n_jobs=-1).fit(np.where(np.isnan(X[tr]), med, X[tr]), yy[tr])
        accs.append(balanced_accuracy_score(yy[te], m.predict(np.where(np.isnan(X[te]), med, X[te]))))
    sep.append(dict(pair=f"{a}_vs_{b}", mean_ba=float(np.mean(accs)), lo=float(np.quantile(accs, .025)), hi=float(np.quantile(accs, .975)), n=len(sub)))
sep_df = pd.DataFrame(sep)
save_csv(sep_df, "p1_pairwise_separability.csv")
out["pairwise_separability"] = sep_df.round(4).to_dict("records")
print(sep_df.round(3).to_string(index=False))

# ---------------------------------------------------------------- save
out["features_core"] = CORE
out["n_folds_per_arm"] = 50
save_json(out, "p1_results.json")
print("P1 DONE")
