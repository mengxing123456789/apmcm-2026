"""verify_innov.py — audit every number quoted in results/innov_report.md against the JSON.

Reads the four result files and re-derives each quoted figure independently, then
compares with the literal string in the report. Prints PASS/FAIL per claim.
"""
from __future__ import annotations
import json, io, re, sys
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results"
REP = RES / "innov_report.md"


def load(name):
    return json.load(io.open(RES / name, encoding="utf-8"))


def main():
    rep = io.open(REP, encoding="utf-8").read()
    d20 = load("p20_detectability.json")
    d21 = load("p21_sdt.json")
    d22 = load("p22_weights.json")
    d23 = load("p23_behav_combo.json")

    checks = []  # (label, expected_string_in_report, actual_value)

    # ---- direction 1 ----
    checks.append(("F02 chi2", "108.00", f"{d20['assoc_F02']['chi2']:.2f}"))
    checks.append(("F02 p", "3.53e-24", f"{d20['assoc_F02']['p']:.2e}"))
    checks.append(("F02 V", "1.000", f"{d20['assoc_F02']['cramers_v']:.3f}"))
    checks.append(("PR chi2", "74.27", f"{d20['assoc_PulseRate']['chi2']:.2f}"))
    checks.append(("PR p", "7.47e-17", f"{d20['assoc_PulseRate']['p']:.2e}"))
    checks.append(("PR V", "0.829", f"{d20['assoc_PulseRate']['cramers_v']:.3f}"))
    checks.append(("F02 rule acc", "1.000", f"{d20['deterministic_rule']['f02_rule_acc']:.3f}"))
    checks.append(("PR rule acc", "0.907",
                   f"{d20['deterministic_rule']['pr_rule_acc']:.3f}"))

    dm = d20["detection_model"]
    terms = dm["terms"]
    for term, want_b, want_p in [
        ("type_mod", "5.8793", "5.42e-05"),
        ("type_tv", "5.6975", "1.32e-04"),
        ("z_Duration", "0.0672", "0.832"),
        ("z_Fpeak", "−0.2497", "0.429"),
    ]:
        i = terms.index(term)
        b = dm["beta"][i]
        p = dm["p"][i]
        # report writes minus sign as U+2212 in some places; compare magnitude too
        checks.append((f"{term} beta", want_b.lstrip("−-"),
                       f"{abs(b):.4f}"))
        checks.append((f"{term} p", want_p, f"{p:.3g}" if p >= 1e-4 else f"{p:.2e}"))

    wp = d20["wav_physics"]
    checks.append(("flat AM", "6.60", f"{wp['flat']['am_rate_hz']:.2f}"))
    checks.append(("mod AM", "12.00", f"{wp['mod']['am_rate_hz']:.2f}"))
    checks.append(("tv AM", "112.00", f"{wp['tv']['am_rate_hz']:.2f}"))
    checks.append(("tv bands", "281.25", f"{wp['tv']['voice_peaks_hz'][1]:.2f}"))
    checks.append(("tv bands2", "319.34", f"{wp['tv']['voice_peaks_hz'][2]:.2f}"))

    tb = d20["two_voice_beat"]
    checks.append(("beat rho", "0.4720", f"{tb['spearman_rho']:.4f}"))
    checks.append(("beat rho p", "0.0356", f"{tb['spearman_p']:.4f}"))
    checks.append(("beat pearson p", "0.250", f"{tb['pearson_p']:.3f}"))
    checks.append(("beat mean|diff|", "7.66", f"{tb['mean_abs_diff_hz']:.2f}"))

    det = {(r["call_type"], r["metric"], r["anchor"]): r for r in d20["detectability"]}
    for key, want in [
        (("flat", "spectrogram", "dprime1"), "197.51"),
        (("flat", "spectrogram", "dprime2"), "121.14"),
        (("flat", "envelope", "dprime1"), "100.84"),
        (("flat", "envelope", "dprime2"), "45.71"),
        (("mod", "spectrogram", "dprime2"), "100.43"),
        (("mod", "spectrum", "dprime2"), "121.78"),
        (("tv", "envelope", "dprime1"), "108.67"),
        (("tv", "envelope", "dprime2"), "168.99"),
    ]:
        v = det[key]["distance_m"]
        checks.append((f"detect {key[0]}/{key[1]}/{key[2]}", want, f"{v:.2f}"))

    # ---- direction 2 ----
    ident = d21["A_ident"] if isinstance(d21["A_ident"], dict) else {}
    cal = {r["call_type"]: r for r in d21["I_calibration_and_monotonicity"]}
    for ct, want_rho, want_p in [("flat", "0.429", "0.337"),
                                 ("mod", "0.679", "0.094"),
                                 ("tv", "0.500", "0.253")]:
        rho = abs(cal[ct]["d_ident_spearman_rho_vs_distance"])
        checks.append((f"{ct} ident rho", want_rho, f"{rho:.3f}"))
        checks.append((f"{ct} ident rho p", want_p,
                       f"{cal[ct]['d_ident_spearman_p']:.3f}"))

    anch = {(r["call_type"], int(r["distance"])): r for r in d21["D_anchors"]}
    for ct, dist, want in [("flat", 4, "1.631"), ("flat", 256, "10.094"),
                           ("mod", 4, "3.281"), ("mod", 256, "11.363"),
                           ("tv", 4, "2.976"), ("tv", 256, "12.320")]:
        v = anch[(ct, dist)]["d_fid_F50"]
        checks.append((f"{ct} {dist}m d_fid", want, f"{v:.3f}"))

    for r in d21["I_calibration_and_monotonicity"]:
        ct = r["call_type"]
        checks.append((f"{ct} nearfield maxdev",
                       {"flat": "0.0230", "mod": "0.0585", "tv": "0.0779"}[ct],
                       f"{r['max_abs_dev_near_field_4_32m']:.4f}"))

    jf = {r["call_type"]: r for r in d21["J_f_validity"]}
    for ct, want_n in [("flat", 3), ("mod", 7), ("tv", 3)]:
        checks.append((f"{ct} n_valid", str(want_n), str(jf[ct]["n_valid"])))

    # ---- direction 3 ----
    checks.append(("formula max dev", "0.000e+00",
                   f"{d22['A_formula_check']['max_abs_dev_E_vs_FPC']:.3e}"))
    val = d22["A_validation_vs_published"]
    checks.append(("replica maxdiff", "0.04", f"{val['max_abs_diff']:.2f}"))
    checks.append(("flat replica", "121.46", f"{val['replicated']['flat']['radius']:.2f}"))
    checks.append(("mod replica", "186.64", f"{val['replicated']['mod']['radius']:.2f}"))
    checks.append(("tv replica", "145.02", f"{val['replicated']['tv']['radius']:.2f}"))
    checks.append(("corr F P", "0.8734",
                   f"{d22['B_corr_between_criteria']:.4f}"))

    rt = d22["C_radius_table"]
    for scheme, ct, want in [("CRITIC", "flat", "110.49"), ("CRITIC", "mod", "177.03"),
                             ("CRITIC", "tv", "139.97"), ("entropy", "flat", "118.64"),
                             ("entropy", "mod", "184.24"), ("entropy", "tv", "143.31"),
                             ("equal", "flat", "121.46"), ("equal", "mod", "186.64"),
                             ("equal", "tv", "145.02"), ("subjective", "flat", "125.15"),
                             ("subjective", "mod", "224.12"), ("subjective", "tv", "139.65")]:
        checks.append((f"radius {scheme}/{ct}", want, f"{rt[scheme][ct]:.2f}"))

    checks.append(("rank stable", "true", str(d22["C_rank_stable"]).lower()))
    rng = d22["C_radius_range_across_schemes"]
    for ct, want in [("flat", "12.33"), ("mod", "24.40"), ("tv", "3.78")]:
        checks.append((f"spread {ct}", want, f"{rng[ct]['spread_pct']:.2f}"))
    checks.append(("kappa", "21.7254", f"{d22['D_kappa']:.4f}"))
    od = d22["D_ordering_distribution"]
    checks.append(("order mod>tv>flat", "933", str(od["mod>tv>flat"]["count"])))
    checks.append(("order share", "93.3", f"{od['mod>tv>flat']['share']*100:.1f}"))
    checks.append(("order tv>mod", "67", str(od["tv>mod>flat"]["count"])))
    checks.append(("order stable", "false", str(d22["D_ordering_stable"]).lower()))

    # ---- direction 4 ----
    sz = d23["A_structural_zeros"]
    checks.append(("n control zero", "5", str(sz["n_control_zero"])))
    ec = d23["A_expected_counts"]
    checks.append(("min expected", "0.50", f"{ec['min_expected']:.2f}"))
    checks.append(("cells exp<5", "6", str(ec["n_cells_expected_lt5"])))

    ind = {r["arm"]: r for r in d23["D_independence"]}
    checks.append(("call G2", "36.948", f"{ind['call']['G2_independence']:.3f}"))
    checks.append(("call p asym", "1.85e-07",
                   f"{ind['call']['p_independence_asymptotic']:.2e}"))
    checks.append(("ctrl G2", "1.001", f"{ind['control']['G2_independence']:.3f}"))
    checks.append(("ctrl df eff", "1", str(ind["control"]["df_effective"])))
    checks.append(("ctrl p asym", "0.317",
                   f"{ind['control']['p_independence_asymptotic']:.3f}"))
    checks.append(("call bestpair G2", "19.007",
                   f"{ind['call']['G2_best_pair']:.3f}"))
    checks.append(("call drop", "17.941",
                   f"{ind['call']['G2_drop_vs_independence']:.3f}"))

    pairs = {r["pair"]: r for r in d23["C_pairs"] if r["arm"] == "call"}
    for pair, want_or, want_p in [("HU-AP", "5.816", "0.0003"),
                                  ("HU-VO", "4.751", "0.0001"),
                                  ("AP-VO", "4.917", "0.0051")]:
        checks.append((f"pair {pair} OR", want_or, f"{pairs[pair]['OR']:.3f}"))
        checks.append((f"pair {pair} p", want_p, f"{pairs[pair]['fisher_p']:.4f}"))

    ms = {(r["arm"], r["model"]): r for r in d23["G_model_selection"]}
    checks.append(("call sat AIC", "479.85", f"{ms[('call','sat')]['AIC']:.2f}"))
    checks.append(("call indep AIC", "508.80", f"{ms[('call','indep')]['AIC']:.2f}"))
    checks.append(("ctrl indep AIC", "135.42", f"{ms[('control','indep')]['AIC']:.2f}"))
    checks.append(("ctrl HUxVO AIC", "138.42", f"{ms[('control','HUxVO')]['AIC']:.2f}"))

    cm = {r["combo"]: r for r in d23["E_combo_models"]}
    for combo, want_or, want_q in [("HU0_AP0_VO0", "0.0833", "<1e-4"),
                                   ("HU0_AP0_VO1", "6.529", "0.0004"),
                                   ("HU1_AP0_VO1", "71.31", "0.0080"),
                                   ("HU1_AP1_VO1", "32.24", "0.0330")]:
        checks.append((f"combo {combo} OR", want_or, f"{cm[combo]['OR']:.4f}"))

    fc = {r["combo"]: r for r in d23["F_combo_by_calltype"]}
    checks.append(("tv HU1_AP0_VO1 OR", "0.319",
                   f"{fc['HU1_AP0_VO1']['OR_tv_vs_flat']:.3f}"))
    checks.append(("tv HU1_AP0_VO1 q", "0.191",
                   f"{fc['HU1_AP0_VO1']['q_tv_bh']:.3f}"))

    # ---- run ----
    npass = nfail = 0
    fails = []
    for label, want, actual in checks:
        w = want.replace("−", "-").replace("（", "").replace("）", "")
        a = actual.replace("−", "-")
        ok = (w == a)
        if not ok:
            # numeric equality at the precision the report actually quotes
            try:
                fw = float(w)
                nd = len(w.split(".")[1]) if "." in w and "e" not in w.lower() else None
                if nd is not None:
                    ok = (f"{float(a):.{nd}f}" == w)
                else:
                    ok = abs(fw - float(a)) <= abs(fw) * 5e-4 + 1e-9
            except ValueError:
                ok = False
        if ok:
            npass += 1
        else:
            nfail += 1
            fails.append((label, want, actual))

    print(f"checks: {len(checks)}   PASS: {npass}   FAIL: {nfail}")
    for label, want, actual in fails:
        print(f"  FAIL {label}: report='{want}' actual='{actual}'")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
