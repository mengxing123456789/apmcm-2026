# -*- coding: utf-8 -*-
"""03_p3.py — P3: playback response, group-size effect, behaviour combinations,
latency models, GEE/GLMM/Firth and robustness checks."""
import sys, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.genmod.cov_struct import Exchangeable
from statsmodels.genmod.families import Binomial
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.discrete.count_model import ZeroInflatedNegativeBinomialP
from statsmodels.discrete.discrete_model import NegativeBinomial
from common import RES, load02, save_json, save_csv, wilson_ci, firth_table, CALL_ORDER

warnings.filterwarnings("ignore")
d = load02().copy()

# ---------------------------------------------------------------- derived variables
for c in ["ResponseYesNo", "HeadsUpYesNo", "ApproachYesNo", "VocalYesNo"]:
    d[c] = pd.to_numeric(d[c], errors="coerce").astype(float)
d["Type_call"] = (d["Type"] == "call").astype(float)
d["zDistance"] = (pd.to_numeric(d["Distance"], errors="coerce") - pd.to_numeric(d["Distance"], errors="coerce").mean()) / pd.to_numeric(d["Distance"], errors="coerce").std(ddof=0)
d["zNpenguins"] = (pd.to_numeric(d["Npenguins"], errors="coerce") - pd.to_numeric(d["Npenguins"], errors="coerce").mean()) / pd.to_numeric(d["Npenguins"], errors="coerce").std(ddof=0)
d["Distance_c"] = d["zDistance"]
d["Npenguins_c"] = d["zNpenguins"]
d["CallType"] = d["CallType"].astype(str)
d["Context"] = pd.Categorical(d["Context"], categories=["commuting", "after", "searching"])
d["PlaybackTrack"] = d["PlaybackTrack"].astype(str)
d["expID"] = d["expID"].astype(str)

# ---------------------------------------------------------------- 1. descriptive rates
desc_rows = []
for grp, sub in [("all", d), ("call", d[d.Type == "call"]), ("control", d[d.Type == "control"])]:
    k, n = int(sub.ResponseYesNo.sum()), len(sub)
    lo, hi = wilson_ci(k, n)
    desc_rows.append(dict(group=grp, n=n, events=k, rate=k / n, lo=lo, hi=hi))
for ct in CALL_ORDER:
    sub = d[(d.Type == "call") & (d.CallType == ct)]
    k, n = int(sub.ResponseYesNo.sum()), len(sub)
    lo, hi = wilson_ci(k, n)
    desc_rows.append(dict(group=f"call_{ct}", n=n, events=k, rate=k / n, lo=lo, hi=hi))
for cx in ["commuting", "after", "searching"]:
    sub = d[(d.Type == "call") & (d.Context == cx)]
    k, n = int(sub.ResponseYesNo.sum()), len(sub)
    lo, hi = wilson_ci(k, n)
    desc_rows.append(dict(group=f"call_context_{cx}", n=n, events=k, rate=k / n, lo=lo, hi=hi))
descd = pd.DataFrame(desc_rows)
save_csv(descd, "p3_response_rates.csv")
print(descd.round(4).to_string(index=False))

# ---------------------------------------------------------------- 2. McNemar for each behaviour
def mcnemar_pairs(outcome):
    piv = d.pivot_table(index="expID", columns="Type", values=outcome, aggfunc="first")
    piv = piv.dropna()
    b = int(((piv["call"] == 1) & (piv["control"] == 0)).sum())
    c = int(((piv["call"] == 0) & (piv["control"] == 1)).sum())
    a = int(((piv["call"] == 1) & (piv["control"] == 1)).sum())
    dd = int(((piv["call"] == 0) & (piv["control"] == 0)).sum())
    n = a + b + c + dd
    p_exact = stats.binomtest(b, b + c, 0.5).pvalue if b + c else np.nan
    p_asym = stats.chi2.sf((abs(b - c) - 1) ** 2 / (b + c), 1) if b + c else np.nan
    p1, p0 = (a + b) / n, (a + c) / n
    orr = b / c if c else np.inf
    # CI for OR via exact conditional (conditional ML) approximation: use binomial CI for b/(b+c)
    if b + c:
        lo_b, hi_b = stats.beta.ppf([0.025, 0.975], b + 0.5, c + 0.5)
        or_lo, or_hi = lo_b / (1 - lo_b), hi_b / (1 - hi_b)
    else:
        or_lo = or_hi = np.nan
    rr = p1 / p0 if p0 else np.inf
    h = 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p0))
    return dict(outcome=outcome, n_pairs=n, both_yes=a, call_only=b, control_only=c, both_no=dd,
                p_call=p1, p_control=p0, odds_ratio=orr, or_lo=or_lo, or_hi=or_hi, risk_ratio=rr, odds_ratio_haldane=((b + 0.5) / (c + 0.5)),
                cohen_h=h, p_exact=p_exact, p_asymptotic=p_asym)
mcn = pd.DataFrame([mcnemar_pairs(o) for o in ["ResponseYesNo", "HeadsUpYesNo", "ApproachYesNo", "VocalYesNo"]])
save_csv(mcn, "p3_mcnemar.csv")
print("\nMCNEMAR"); print(mcn.round(5).to_string(index=False))

# ---------------------------------------------------------------- 3. GEE models
gee_specs = [
    ("all_type", "ResponseYesNo ~ Type_call + C(Context) + zDistance + zNpenguins"),
    ("call_only", "ResponseYesNo ~ C(CallType, Treatment('flat')) + C(Context) + zDistance + zNpenguins"),
    ("all_calltype", "ResponseYesNo ~ C(CallType, Treatment('control')) + C(Context) + zDistance + zNpenguins"),
]
gee_rows = []
gee_res = {}
for name, formula in gee_specs:
    dat = d.copy()
    if name == "call_only":
        dat = dat[dat.Type == "call"].copy()
    m = smf.gee(formula, groups="PlaybackTrack", data=dat, family=Binomial(), cov_struct=Exchangeable())
    r = m.fit()
    gee_res[name] = r
    for term in r.params.index:
        b = float(r.params[term]); se = float(r.bse[term])
        gee_rows.append(dict(model=name, term=term, coef=b, se=se, z=b / se,
                             p=float(r.pvalues[term]), OR=float(np.exp(b)),
                             OR_lo=float(np.exp(b - 1.96 * se)), OR_hi=float(np.exp(b + 1.96 * se)), n=len(dat)))
geedf = pd.DataFrame(gee_rows)
save_csv(geedf, "p3_gee.csv")
print("\nGEE"); print(geedf.round(4).to_string(index=False))

# ---------------------------------------------------------------- 4. GLMM (random intercept + slope)
glmm_rows = []
glmm_info = {}
try:
    dat = d.copy()
    f = "ResponseYesNo ~ Type_call + C(CallType, Treatment('control')) + C(Context) + zDistance + zNpenguins"
    vc = {"PlaybackTrack": "0 + C(PlaybackTrack)", "PlaybackTrack_slope": "0 + C(PlaybackTrack):zNpenguins",
          "expID": "0 + C(expID)"}
    md = BinomialBayesMixedGLM.from_formula(f, vc, dat)
    rr = md.fit_vb(verbose=False)
    names = md.exog_names
    for nm, mean, sd in zip(names, rr.fe_mean, rr.fe_sd):
        glmm_rows.append(dict(term=nm, coef=float(mean), se=float(sd), OR=float(np.exp(mean)),
                              OR_lo=float(np.exp(mean - 1.96 * sd)), OR_hi=float(np.exp(mean + 1.96 * sd))))
    vcser = pd.Series([float(x) for x in rr.vc_mean], index=md.vc_names)
    glmm_info["vc_summary"] = {"n_terms": int(len(vcser)), "median_sd": float(np.exp(vcser).median()),
                               "min_sd": float(np.exp(vcser).min()), "max_sd": float(np.exp(vcser).max())}
    glmm_info["method"] = "variational Bayes, BinomialBayesMixedGLM"
except Exception as e:
    glmm_info["error"] = repr(e)
glmmdf = pd.DataFrame(glmm_rows)
save_csv(glmmdf, "p3_glmm.csv")
print("\nGLMM"); print(glmmdf.round(4).to_string(index=False)); print(glmm_info)

# ---------------------------------------------------------------- 5. Firth and robustness
firth_all = firth_table(d, "ResponseYesNo")
firth_call = firth_table(d[d.Type == "call"].copy(), "ResponseYesNo", call_only=True)
save_csv(firth_all, "p3_firth_all.csv")
save_csv(firth_call, "p3_firth_call.csv")
print("\nFIRTH ALL"); print(firth_all.round(4).to_string(index=False))
print("\nFIRTH CALL"); print(firth_call.round(4).to_string(index=False))

# cluster bootstrap of Npenguins coefficient in call-only GEE
rng = np.random.default_rng(20261126)
tracks = d[d.Type == "call"].PlaybackTrack.unique()
boot_np = []
call_dat = d[d.Type == "call"].copy()
for b in range(300):
    pick = rng.choice(tracks, len(tracks), replace=True)
    parts = []
    for k, t in enumerate(pick):
        part = call_dat[call_dat.PlaybackTrack == t].copy()
        part["expID"] = part["expID"].astype(str) + f"_{k}"
        parts.append(part)
    bd = pd.concat(parts, ignore_index=True)
    try:
        mm = smf.gee("ResponseYesNo ~ C(CallType, Treatment('flat')) + C(Context) + zDistance + zNpenguins",
                     groups="PlaybackTrack", data=bd, family=Binomial(), cov_struct=Exchangeable()).fit()
        boot_np.append(float(mm.params.get("zNpenguins", np.nan)))
    except Exception:
        continue
boot_np = np.array([v for v in boot_np if np.isfinite(v) and abs(v) < 5.0])
boot_np_ci = (float(np.quantile(boot_np, .025)), float(np.quantile(boot_np, .975))) if len(boot_np) > 20 else (np.nan, np.nan)
print("bootstrap zNpenguins", len(boot_np), boot_np_ci)

# drop large groups
small = d[(d.Type == "call") & (d.Npenguins <= 20)].copy()
gee_small = smf.gee("ResponseYesNo ~ C(CallType, Treatment('flat')) + C(Context) + zDistance + zNpenguins",
                    groups="PlaybackTrack", data=small, family=Binomial(), cov_struct=Exchangeable()).fit()
firth_small = firth_table(small, "ResponseYesNo", call_only=True)

# group-size bins with trend test
d["Nbin"] = pd.cut(d.Npenguins, [0, 4, 9, 19, 100], labels=["1-4", "5-9", "10-19", "20+"])
bin_rows = []
for b in d.Nbin.cat.categories:
    sub = d[(d.Type == "call") & (d.Nbin == b)]
    k, n = int(sub.ResponseYesNo.sum()), len(sub)
    lo, hi = wilson_ci(k, n)
    bin_rows.append(dict(bin=str(b), n=n, events=k, rate=k / n, lo=lo, hi=hi))
bind = pd.DataFrame(bin_rows)
save_csv(bind, "p3_group_bins.csv")
# Cochran-Armitage trend
tab = pd.crosstab(d[d.Type == "call"].Nbin, d[d.Type == "call"].ResponseYesNo)
x = np.arange(len(tab))
n_i = tab.sum(1).values; r_i = tab[1].values if 1 in tab.columns else np.zeros(len(tab))
N = n_i.sum(); R = r_i.sum(); pbar = R / N
num = np.sum(x * (r_i - n_i * pbar))
den = np.sqrt(pbar * (1 - pbar) * (np.sum(n_i * x ** 2) - np.sum(n_i * x) ** 2 / N))
z_trend = num / den if den > 0 else np.nan
p_trend = 2 * stats.norm.sf(abs(z_trend)) if np.isfinite(z_trend) else np.nan
print("\nGROUP BINS"); print(bind.round(4).to_string(index=False)); print("trend z,p", z_trend, p_trend)

# ---------------------------------------------------------------- 6. behaviour combinations (8 cells)
combos = ["HeadsUpYesNo", "ApproachYesNo", "VocalYesNo"]
d["combo"] = d[combos].astype(int).astype(str).agg("".join, axis=1)
d["combo"] = d["combo"].map(lambda s: f"HU{s[0]}_AP{s[1]}_VO{s[2]}")
ct = pd.crosstab(d["combo"], d["Type"])
ct["total"] = ct.sum(1)
ct["call_share"] = ct["call"] / ct["call"].sum()
ct["control_share"] = ct["control"] / ct["control"].sum()
save_csv(ct.reset_index(), "p3_combinations.csv")
chi2, pchi, dof, exp = stats.chi2_contingency(pd.crosstab(d["combo"], d["Type"]))
cram = np.sqrt(chi2 / (len(d) * (min(pd.crosstab(d['combo'], d['Type']).shape) - 1)))
print("\nCOMBINATIONS"); print(ct.round(4).to_string())
print("chi2", chi2, "p", pchi, "dof", dof, "V", cram)
# correspondence analysis
tab2 = pd.crosstab(d["combo"], d["Type"]).values.astype(float)
P = tab2 / tab2.sum()
r = P.sum(1); c = P.sum(0)
E = np.outer(r, c)
S = (P - E) / np.sqrt(E)
U, s, Vt = np.linalg.svd(S, full_matrices=False)
inertia = s ** 2
ca_rows = []
for i, lab in enumerate(pd.crosstab(d["combo"], d["Type"]).index):
    ca_rows.append(dict(dim=1, category=lab, coord=float(U[i, 0] / np.sqrt(r[i]))))
for j, lab in enumerate(pd.crosstab(d["combo"], d["Type"]).columns):
    ca_rows.append(dict(dim=2, category=lab, coord=float(Vt[0, j] / np.sqrt(c[j]))))
cadf = pd.DataFrame(ca_rows)
save_csv(cadf, "p3_correspondence.csv")

# ---------------------------------------------------------------- 7. latency / count models
lat_rows = []
pred_inputs = []
def lognormal_model(outcome, label):
    sub = d[[outcome, "CallType", "Context", "zDistance", "zNpenguins", "Type", "expID"]].copy()
    sub = sub[pd.to_numeric(sub[outcome], errors="coerce") > 0]
    sub["y"] = np.log(pd.to_numeric(sub[outcome], errors="coerce"))
    dat = sub[sub.Type == "call"].copy()
    if len(dat) < 10:
        return None, None
    m = smf.ols("y ~ C(CallType) + C(Context) + zDistance + zNpenguins", data=dat).fit()
    for term in m.params.index:
        lat_rows.append(dict(model=label, term=term, coef=float(m.params[term]), se=float(m.bse[term]),
                             p=float(m.pvalues[term]), n=len(dat), sigma=float(np.sqrt(m.mse_resid))))
    return m, dat

for outcome, label in [("HeadsUpLatency", "lognormal_headsUp"), ("ApproachLatency", "lognormal_approach"), ("VocalLatency", "lognormal_vocal")]:
    m, dat = lognormal_model(outcome, label)
    print(label, "n=", len(dat) if dat is not None else 0)

# negative binomial and zero-inflated NB for VocalNcalls
d["VocalNcalls"] = pd.to_numeric(d["VocalNcalls"], errors="coerce")
count_dat = d[d.Type == "call"].copy()
count_rows = []
try:
    Xc = sm.add_constant(pd.get_dummies(count_dat[["CallType", "Context"]], drop_first=True).astype(float))
    nb = NegativeBinomial(count_dat.VocalNcalls, Xc, missing="drop").fit(disp=0)
    count_rows.append(dict(model="NB", aic=float(nb.aic), llf=float(nb.llf), alpha=float(nb.params.get("alpha", np.nan))))
except Exception as e:
    print("NB failed", repr(e))
try:
    Xc = sm.add_constant(pd.get_dummies(count_dat[["CallType", "Context"]], drop_first=True).astype(float))
    zinb = ZeroInflatedNegativeBinomialP(count_dat.VocalNcalls, Xc, exog_infl=Xc, missing="drop").fit(disp=0)
    count_rows.append(dict(model="ZINB", aic=float(zinb.aic), llf=float(zinb.llf), alpha=float(zinb.params.get("alpha", np.nan))))
except Exception as e:
    print("ZINB failed", repr(e))
save_csv(pd.DataFrame(count_rows), "p3_count_models.csv")
print("COUNT MODELS", count_rows)

# predicted table: approach probability (GEE call-only), median approach latency, median vocal latency, expected vocal calls
def lin_design(ct, ctx, dist, n):
    zD = (dist - d.Distance.mean()) / d.Distance.std(ddof=0)
    zN = (n - d.Npenguins.mean()) / d.Npenguins.std(ddof=0)
    return np.array([[1.0, 1.0 if ct == "mod" else 0.0, 1.0 if ct == "tv" else 0.0,
                      1.0 if ctx == "after" else 0.0, 1.0 if ctx == "searching" else 0.0, zD, zN]])

gee_call = gee_res["call_only"]
med_n = float(np.median(d.Npenguins))
grid_rows = []
for ct_ in CALL_ORDER:
    for dist in [50, 100, 150]:
        nd = pd.DataFrame(dict(CallType=[ct_], Context=["commuting"], Distance=[dist], Npenguins=[med_n],
                               zDistance=[(dist - d.Distance.mean()) / d.Distance.std(ddof=0)],
                               zNpenguins=[(med_n - d.Npenguins.mean()) / d.Npenguins.std(ddof=0)]))
        pr = float(gee_call.predict(nd)[0])
        # latency predictions from lognormal models
        lat_pred = {}
        for outcome, lab in [("HeadsUpLatency", "lognormal_headsUp"), ("ApproachLatency", "lognormal_approach"), ("VocalLatency", "lognormal_vocal")]:
            # refit quick model to get predict
            sub = d[[outcome, "CallType", "Context", "zDistance", "zNpenguins", "Type"]].copy()
            sub = sub[pd.to_numeric(sub[outcome], errors="coerce") > 0]
            sub["y"] = np.log(pd.to_numeric(sub[outcome], errors="coerce"))
            sub = sub[sub.Type == "call"]
            if len(sub) < 10:
                continue
            mm = smf.ols("y ~ C(CallType) + C(Context) + zDistance + zNpenguins", data=sub).fit()
            lat_pred[lab] = float(np.exp(mm.predict(nd)[0]))
        grid_rows.append(dict(call_type=ct_, distance=dist, npenguins=med_n, p_response=pr,
                              **lat_pred))
pred = pd.DataFrame(grid_rows)
save_csv(pred, "p3_predicted_table.csv")
print("\nPREDICTED"); print(pred.round(4).to_string(index=False))

# ---------------------------------------------------------------- 8. robustness summary
rob_rows = [
    dict(check="GEE call-only zNpenguins", coef=float(gee_res["call_only"].params["zNpenguins"]),
         se=float(gee_res["call_only"].bse["zNpenguins"]), p=float(gee_res["call_only"].pvalues["zNpenguins"])),
    dict(check="cluster bootstrap CI low", coef=boot_np_ci[0], se=np.nan, p=np.nan),
    dict(check="cluster bootstrap CI high", coef=boot_np_ci[1], se=np.nan, p=np.nan),
    dict(check="GEE drop Npenguins>20", coef=float(gee_small.params["zNpenguins"]),
         se=float(gee_small.bse["zNpenguins"]), p=float(gee_small.pvalues["zNpenguins"])),
]
save_csv(pd.DataFrame(rob_rows), "p3_robustness.csv")

# ---------------------------------------------------------------- results json
out = dict(
    n_rows=len(d), n_pairs=int(d.expID.nunique()),
    response_rates=descd.round(6).to_dict("records"),
    mcnemar=mcn.round(6).to_dict("records"),
    gee=geedf.round(6).to_dict("records"),
    glmm=glmmdf.round(6).to_dict("records"), glmm_info=glmm_info,
    firth_all=firth_all.round(6).to_dict("records"), firth_call=firth_call.round(6).to_dict("records"),
    firth_small=firth_small.round(6).to_dict("records"),
    group_bins=bind.round(6).to_dict("records"),
    trend=dict(z=float(z_trend), p=float(p_trend)),
    combinations=ct.round(6).reset_index().to_dict("records"),
    combo_chi2=dict(chi2=float(chi2), p=float(pchi), dof=int(dof), cramers_v=float(cram)),
    ca_inertia=inertia.tolist(),
    latency=pd.DataFrame(lat_rows).round(6).to_dict("records"),
    count_models=count_rows,
    predicted=pred.round(6).to_dict("records"),
    robustness=pd.DataFrame(rob_rows).round(6).to_dict("records"),
    bootstrap_zNpenguins=dict(n=len(boot_np), lo=float(boot_np_ci[0]), hi=float(boot_np_ci[1])),
)
save_json(out, "p3_results.json")
print("P3 DONE")




