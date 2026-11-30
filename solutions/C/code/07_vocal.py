# -*- coding: utf-8 -*-
"""P3 extension: the response *composition* the task asks for is in VR1..VR19.

Data02 carries nineteen columns VR1..VR19 that nothing in the earlier analysis used. They
are not counts: each non-empty cell is the call type of one vocal response in sequence
(flat / mod / tv / modflat), so a row reads like "mod+flat+mod". That makes them the only
place in the release where the *combination* of responses - which the task asks for
explicitly - can be measured.

Three questions:
  1. Composition: how many vocal responses per trial, and does the distribution of
     combinations differ between natural call and control playback?
  2. Group size: does the number of vocal responses fall as the group grows, mirroring
     the response-rate result of the main text?
  3. Vocal matching: is the type of a vocal response more likely to equal the type that
     was played back than the marginal token distribution predicts?
"""
import os, sys, json
from collections import Counter
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
DATA = r"<workspace>\2026apmcm官方文件\2026 APMCM Problems\2026 APMCM Problem C\date\Data02_AfricanPenguins_playbacks_data.csv"
VR = [f"VR{i}" for i in range(1, 20)]


def tokens(row):
    out = []
    for c in VR:
        v = row[c]
        if isinstance(v, str) and v.strip() and v.strip().lower() != "nan":
            out.append(v.strip().lower())
    return out


def main():
    d = pd.read_csv(DATA, dtype=str)
    d["type"] = d["Type"].str.strip().str.lower()
    d["call"] = d["CallType"].str.strip().str.lower()
    d["toks"] = d.apply(tokens, axis=1)
    d["ntok"] = d.toks.apply(len)
    d["np"] = pd.to_numeric(d["Npenguins"], errors="coerce")
    d["dist"] = pd.to_numeric(d["Distance"], errors="coerce")
    d["resp"] = d["ResponseYesNo"].astype(str).str.strip().str.lower().isin(["1", "yes", "true", "y"])

    out = {}

    # ---- 1. composition
    comp = d.groupby("type").ntok.agg(["count", "mean", "median", "max",
                                       lambda s: float((s > 0).mean())])
    comp.columns = ["n", "mean_tokens", "median_tokens", "max_tokens", "share_vocal"]
    out["composition"] = comp.reset_index().to_dict("records")

    # how many distinct call types appear inside one trial
    def ntypes(t):
        return len(set(t))
    d["ntypes"] = d.toks.apply(ntypes)
    out["ntypes_by_type"] = (d.groupby("type").ntypes
                             .agg(["count", "mean", "median", "max"])
                             .reset_index().to_dict("records"))

    # distribution of the single-type vs mixed trials
    d["mixed"] = d.apply(lambda r: bool(r.toks) and len(set(r.toks)) > 1, axis=1)
    mixed = pd.crosstab(d.type, d.mixed)
    out["mixed_trials"] = {"table": mixed.to_dict(), "n": int(len(d))}
    if mixed.shape == (2, 2):
        chi2, p, _, _ = stats.chi2_contingency(mixed.values)
        out["mixed_trials"].update(chi2=float(chi2), p=float(p))

    # zero-inflated count comparison: control has almost no vocal responses at all,
    # so a plain t-test would only restate the response-rate result.
    call = d[d.type == "call"]; ctrl = d[d.type == "control"]
    mw = stats.mannwhitneyu(call.ntok, ctrl.ntok, alternative="two-sided")
    out["tokens_call_vs_control"] = dict(
        call_mean=float(call.ntok.mean()), control_mean=float(ctrl.ntok.mean()),
        call_share_vocal=float((call.ntok > 0).mean()),
        control_share_vocal=float((ctrl.ntok > 0).mean()),
        U=float(mw.statistic), p=float(mw.pvalue))

    # among trials that did respond vocally, is the *number* of responses different?
    cc = call[call.ntok > 0].ntok; kk = ctrl[ctrl.ntok > 0].ntok
    if len(kk) > 2:
        mw2 = stats.mannwhitneyu(cc, kk, alternative="two-sided")
        out["tokens_given_vocal"] = dict(call_n=int(len(cc)), control_n=int(len(kk)),
                                        call_mean=float(cc.mean()), control_mean=float(kk.mean()),
                                        U=float(mw2.statistic), p=float(mw2.pvalue))

    # ---- 2. group size
    call = call.copy()
    bins = pd.cut(call.np, [0, 4, 9, 19, 200], labels=["1-4", "5-9", "10-19", "20+"])
    g = call.groupby(bins).ntok.agg(["count", "mean", lambda s: float((s > 0).mean())])
    g.columns = ["n", "mean_tokens", "share_vocal"]
    out["by_group_size"] = g.reset_index().rename(columns={"index": "bin"}).to_dict("records")
    rho = stats.spearmanr(call.np, call.ntok)
    out["group_size_spearman"] = dict(rho=float(rho.statistic), p=float(rho.pvalue), n=int(len(call)))
    rho_d = stats.spearmanr(call.dist, call.ntok)
    out["distance_spearman"] = dict(rho=float(rho_d.statistic), p=float(rho_d.pvalue))

    # ---- 3. vocal matching
    trials = call[call.ntok > 0]
    rows = []
    for _, r in trials.iterrows():
        for x in r.toks:
            rows.append((r.call, x))
    tok = pd.DataFrame(rows, columns=["playback", "token"])
    tab = pd.crosstab(tok.playback, tok.token)
    chi2, p, dof, _ = stats.chi2_contingency(tab.values)
    n = int(tab.values.sum())
    V = float(np.sqrt(chi2 / (n * (min(tab.shape) - 1))))
    cnt = Counter(tok.token); N = len(tok)
    marg = {k: v / N for k, v in cnt.items()}
    obs = int(sum(1 for _, r in tok.iterrows() if r.playback == r.token))
    exp = float(sum(marg.get(r.playback, 0.0) for _, r in tok.iterrows()))
    # exact binomial on "matched" against the marginal probability of the played type,
    # which varies by row: use the mean marginal as the null for a conservative test
    p0 = float(np.mean([marg.get(r.playback, 0.0) for _, r in tok.iterrows()]))
    bt = stats.binomtest(obs, N, p0, alternative="greater")
    out["vocal_matching"] = dict(
        n_tokens=N, n_trials=int(len(trials)), observed_matches=obs,
        expected_matches=round(exp, 2), lift=float(obs / exp) if exp else None,
        null_p=p0, binom_p=float(bt.pvalue),
        chi2=float(chi2), chi2_p=float(p), dof=int(dof), cramers_v=V,
        table={k: v for k, v in tab.to_dict().items()})

    # per playback type: match rate vs its own marginal
    per = []
    for pt, sub in tok.groupby("playback"):
        o = int((sub.token == pt).sum()); nn = int(len(sub))
        q = marg.get(pt, 0.0)
        b = stats.binomtest(o, nn, q, alternative="greater") if nn else None
        per.append(dict(playback=pt, n=nn, matches=o, rate=float(o / nn) if nn else None,
                        marginal=float(q), binom_p=float(b.pvalue) if b else None))
    out["vocal_matching_by_type"] = per

    # does a responding group repeat the same type (bout structure) more than chance?
    rep = []
    for _, r in trials.iterrows():
        if len(r.toks) >= 2:
            c = Counter(r.toks)
            rep.append(max(c.values()) / len(r.toks))
    out["within_trial_repetition"] = dict(
        n=int(len(rep)), mean_max_share=float(np.mean(rep)) if rep else None,
        share_all_same=float(np.mean([x == 1.0 for x in rep])) if rep else None)

    with open(os.path.join(RES, "p3_vocal.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    d[["expID", "type", "call", "np", "dist", "ntok", "ntypes", "mixed"]].to_csv(
        os.path.join(RES, "p3_vocal_trials.csv"), index=False)

    print(json.dumps(out, ensure_ascii=False, indent=2)[:3000])


if __name__ == "__main__":
    main()
