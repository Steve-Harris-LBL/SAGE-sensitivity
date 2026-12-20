# -*- coding: utf-8 -*-
"""Paragraph-level values of the fitfacts and refitcompare families (2026-12-17, DELL-17).

Every value is computed by ONE function per entry, applied to the October outputs (the control runs of the October scripts in this
folder) and to the new outputs. The October application must reproduce the October printed text (EXPECT below, transcribed from the
manuscript's old printed value); an entry whose October application does not reproduce it is recorded with control_passed false and is
not trusted. Inputs are only the outputs of the October scripts run here (fit_models, b2_fit_facts, text_facts, b1_compare_fits,
score_refit, v3 part B), the archives' own stored SUMMARY/effects files, and TIMING_oe_20261217.json.

Writes fitfacts/DERIVED_FITFACTS.json, fitfacts/FAMILY_RESULTS.json, refitcompare/FAMILY_RESULTS.json, CLAIMS_FITFACTS.json.
Run with _env/dv after run_fitfacts_oe_20261217.py and run_refitcompare_oe_20261217.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
F = Path(__file__).resolve().parent
TOP = F.parent
RC = TOP / "refitcompare"
sys.path.insert(0, str(TOP))
import oe_common_20261217 as oc  # noqa: E402

G, OPS = oc.G, oc.OPS
ARMS = ("static", "evolving")
RESP = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
SERVICE = ("rmst", "p05", "sd")
OTHER = ("logR", "frac_op", "logRPSY")
CRIT = {"rmst": 0.15, "p05": 0.25, "sd": 0.25, "logR": 0.15, "frac_op": 0.25, "logRPSY": 0.15}
LEAD6 = ("calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio", "num_discharge_hours", "vertical_temp_gradient_C")
NAMES = ("container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope",
         "sigma_manufacturing_quality", "degradation_price_ratio", "eta_bol")
WORD = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}

# regen_tables.py's own number formats (imported by path; its main() is not run)
RT = oc.import_by_path("oe_regen_tables", OPS / "pen_refit_20261004/regen_tables.py")
g3, f3 = RT.g3, RT.f3


def load(v: str) -> dict:
    o = F / "out"
    if v == "october":
        arch = {"strict": G / "fits" / oc.OCT_STRICT, "reg": G / "fits" / oc.OCT_REG}
        b1 = RC / "b1_control" / "out" / oc.OCT_STRICT / "compare_fits.json"; sr = RC / "sr_control" / f"refit_score_{oc.OCT_STRICT}.json"
        tf = o / "text_facts_control" / "TEXT_FACTS.json"; fm = {"strict": o / "fit_models_oct_strict", "reg": o / "fit_models_oct_reg"}; b2 = {"strict": o / "b2_oct_strict", "reg": o / "b2_oct_reg"}
        v3 = {"strict": RC / "v3b_oct_strict", "reg": RC / "v3b_oct_reg"}
    else:
        arch = {"strict": oc.NEWFITS / oc.NEW_STRICT, "reg": oc.NEWFITS / oc.NEW_REG}
        b1 = RC / "b1_new" / "out" / oc.NEW_STRICT / "compare_fits.json"; sr = RC / "sr_new" / f"refit_score_{oc.NEW_STRICT}.json"
        tf = o / "text_facts_new" / "TEXT_FACTS.json"; fm = {"strict": o / "fit_models_new_strict", "reg": o / "fit_models_new_reg"}; b2 = {"strict": o / "b2_new_strict", "reg": o / "b2_new_reg"}
        v3 = {"strict": RC / "v3b_new_strict", "reg": RC / "v3b_new_reg"}
    d = {"TF": oc.js(tf)["facts"], "FM": {k: oc.js(p / "fit_models.json") for k, p in fm.items()}, "B2": {k: oc.js(p / "fit_facts.json") for k, p in b2.items()},
         "B1": oc.js(b1), "SR": oc.js(sr), "V3": {k: oc.js(p / "v3_result.json")["B_effect_stability_rmst"] for k, p in v3.items() if (p / "v3_result.json").exists()},
         "SUM": {k: oc.js(p / "SUMMARY.json") for k, p in arch.items()},
         "EFF": {k: {f"{a}_{r}": oc.js(p / f"effects_{a}_{r}.json") for a in ARMS for r in RESP} for k, p in arch.items()},
         "TIM": oc.js(RC / "TIMING_oe_20261217.json")[v],
         "files": {"TF": oc.rel(tf), **{f"FM_{k}": oc.rel(p / "fit_models.json") for k, p in fm.items()}, **{f"B2_{k}": oc.rel(p / "fit_facts.json") for k, p in b2.items()},
                   "B1": oc.rel(b1), "SR": oc.rel(sr), **{f"V3_{k}": oc.rel(p / "v3_result.json") for k, p in v3.items()}}}
    return d


def tf(D, key, col="refit"):
    return D["TF"][key][col]


# ------------------------------------------------------------------ entry functions: each returns (value, printed)
def cv_err(r):
    def f(D):
        x = D["B2"]["strict"]["D_cross_validation"][f"evolving_{r}"]["pooled_rmse_over_sd"]; return x, f3(x)
    return f


def cv_cov(r):
    def f(D):
        x = D["B2"]["strict"]["D_cross_validation"][f"evolving_{r}"]["pooled_coverage"]; return x, f3(x)
    return f


def cv_cov_range(D):
    xs = [D["B2"]["strict"]["D_cross_validation"][f"{a}_{r}"]["pooled_coverage"] for a in ARMS for r in RESP]
    return [min(xs), max(xs)], f"{f3(min(xs))} to {f3(max(xs))}"


def table4_pattern(r):
    def f(D):
        h = {a: D["FM"]["strict"]["holdout_scores"][f"{a}_{r}_final"]["meets"] for a in ARMS}
        c = {a: (D["B2"]["strict"]["D_cross_validation"][f"{a}_{r}"]["pooled_rmse_over_sd"] < CRIT[r]
                 and 0.85 <= D["B2"]["strict"]["D_cross_validation"][f"{a}_{r}"]["pooled_coverage"] <= 0.99) for a in ARMS}
        e = {a: D["FM"]["strict"]["holdout_scores"][f"{a}_{r}_final"]["rmse_over_sd"] < CRIT[r] for a in ARMS}
        v = {"holdout_meets": h, "cv_meets_error_and_coverage": c, "holdout_error_below_criterion": e}
        return v, json.dumps(v, sort_keys=True)
    return f


def pass_count(D):
    ok = [r for r in RESP if all(D["FM"]["strict"]["holdout_scores"][f"{a}_{r}_final"]["meets"] for a in ARMS)]
    return {"responses_meeting_both_arms": ok, "count": len(ok)}, f"{WORD[len(ok)]} of six"


def evo_rmst_p05_meet(D):
    v = {r: D["FM"]["strict"]["holdout_scores"][f"evolving_{r}_final"]["meets"] for r in ("rmst", "p05")}
    return v, "met" if all(v.values()) else "not met"


def above(key):
    def f(D):
        x = tf(D, key); return x, str(x)
    return f


def unreliable_sd_frac(D):
    v = {"evolving_sd_holdout_rmse_over_sd": D["FM"]["strict"]["holdout_scores"]["evolving_sd_final"]["rmse_over_sd"],
         "static_sd_holdout_rmse_over_sd": D["FM"]["strict"]["holdout_scores"]["static_sd_final"]["rmse_over_sd"],
         "evolving_frac_op_holdout_means_outside_0_1": tf(D, "outside_physical evolving frac_op"), "static_frac_op_holdout_means_outside_0_1": tf(D, "outside_physical static frac_op")}
    ok = v["evolving_sd_holdout_rmse_over_sd"] >= 0.25 and v["static_sd_holdout_rmse_over_sd"] >= 0.25 and v["evolving_frac_op_holdout_means_outside_0_1"] > 0 and v["static_frac_op_holdout_means_outside_0_1"] > 0
    return v, "sd and frac_op unreliable" if ok else "fails"


def frac_unreliable(D):
    x = tf(D, "outside_physical evolving frac_op"); return x, "frac_op unreliable" if x > 0 else "fails"


def signs_lead6(D):
    # text_facts.py's own mean_signed entries are null for these five inputs (it looks for keys the archive files do not carry, in October as
    # now), so the signs are read from the same archive effects files: derivative_per_range.mean_signed, and the 2 h to 4 h contrast for duration
    E = D["EFF"]["strict"]
    v = {a: {**{k: E[f"{a}_rmst"]["params"][k]["derivative_per_range"]["mean_signed"] for k in LEAD6 if k != "num_discharge_hours"},
             "num_discharge_hours": tf(D, f"duration_mean_signed_2_to_4 {a}")} for a in ARMS}
    ok = all(x < 0 for a in ARMS for x in v[a].values())
    return v, "sign of six leading" if ok else "fails"


def weak4_A_both(D):
    x = tf(D, "weak4 A range both arms"); return x, f"{g3(x[0])} to {g3(x[1])}"


def weak4_B_evo(D):
    x = tf(D, "weak4 evolving B range"); return x, f"{g3(x[0])} to {g3(x[1])}"


def weak4_about_one(D):
    v = {a: tf(D, f"weak4 {a} A range") for a in ARMS}
    return v, "about one year or less" if max(v[a][1] for a in ARMS) < 1.1 else "fails"


def weak4_not_ordered(D):
    """Figure 1 caption: the weak four cannot be reliably ordered; per arm, some pair of the weak four has overlapping 90% rank intervals."""
    out = {}
    for a in ARMS:
        P = D["FM"]["strict"]["effects_reproduction"][f"{a}_rmst"]["parameters"]
        weak = sorted(P, key=lambda k: P[k]["point_rank"])[-4:]
        iv = {k: P[k]["rank_interval"] for k in weak}
        out[a] = {"weak_four": weak, "rank_intervals": iv,
                  "some_pair_overlaps": any(iv[x][0] <= iv[y][1] and iv[y][0] <= iv[x][1] for i, x in enumerate(weak) for y in weak[i + 1:])}
    return out, "weak-four order" if all(out[a]["some_pair_overlaps"] for a in ARMS) else "fails"


def AB_order_rev(D):
    """Main 173: the mean-prediction statistic (B) gives the same leading inputs as the main statistic (A): log revenue top three and
    log revenue per service year top two, per arm; reported as sets and as orders."""
    out = {}
    for a in ARMS:
        for r, k in (("logR", 3), ("logRPSY", 2)):
            A = sorted(NAMES, key=lambda n: -tf(D, f"A {a} {r} {n}")); B = sorted(NAMES, key=lambda n: -tf(D, f"B {a} {r} {n}"))
            out[f"{a}_{r}"] = {"A_top": A[:k], "B_top": B[:k], "same_set": set(A[:k]) == set(B[:k]), "same_order": A[:k] == B[:k]}
    ok = all(v["same_set"] for v in out.values())
    return out, "same leading inputs" if ok else "fails"


def revenue_signs(D):
    """Main 173: longer discharge raises both revenue measures; a higher degradation price lowers revenue per service year. Archive
    effects files (stored by the fitting code): duration = full 2 h to 4 h contrast mean_signed; price = derivative_per_range.mean_signed."""
    E = D["EFF"]["strict"]; v = {}
    for a in ARMS:
        v[a] = {"duration_logR_contrast_mean_signed": E[f"{a}_logR"]["params"]["num_discharge_hours"]["contrast_0_to_1"]["mean_signed"],
                "duration_logRPSY_contrast_mean_signed": E[f"{a}_logRPSY"]["params"]["num_discharge_hours"]["contrast_0_to_1"]["mean_signed"],
                "degradation_price_logRPSY_derivative_per_range_mean_signed": E[f"{a}_logRPSY"]["params"]["degradation_price_ratio"]["derivative_per_range"]["mean_signed"],
                "degradation_price_logRPSY_full_range_contrast_mean_signed": E[f"{a}_logRPSY"]["params"]["degradation_price_ratio"]["full_range_contrast"]["mean_signed"],
                "degradation_price_logRPSY_signed_mean_effect_fit_models": D["FM"]["strict"]["effects_reproduction"][f"{a}_logRPSY"]["parameters"]["degradation_price_ratio"]["signed_mean_effect"]}
    dur = all(v[a]["duration_logR_contrast_mean_signed"] > 0 and v[a]["duration_logRPSY_contrast_mean_signed"] > 0 for a in ARMS)
    price = {a: v[a]["degradation_price_logRPSY_derivative_per_range_mean_signed"] < 0 for a in ARMS}
    v["duration_raises_both_in_both_arms"] = dur; v["higher_price_lowers_RPSY"] = price
    return v, f"duration raises both: {dur}; price lowers RPSY: static {price['static']}, evolving {price['evolving']}"


def S7(r, h):
    def f(D):
        x = D["FM"]["strict"]["controlled_duration"][f"evolving_{r}"][h]; return x, g3(x)
    return f


def S7_rmst_triplet(D):
    x = [D["FM"]["strict"]["controlled_duration"]["evolving_rmst"][h] for h in ("2h", "3h", "4h")]
    return x, ", ".join(g3(v) for v in x)


def kept_range(col, fmt):
    def f(D):
        xs = [tf(D, f"kept_iterations {a} {r}", col) for a in ARMS for r in RESP]; return [min(xs), max(xs)], fmt(min(xs), max(xs))
    return f


def reg_gaps(D):
    """SI 121 'differed by 8 to 104 likelihood units in eight models'. The October text states no threshold, and every threshold between the
    October 4th-largest gap below it (0.844) and its smallest gap above it (7.79) reproduces '8 to 104; eight'. The threshold 1 unit (the
    inventory's reading) is the primary; the reading at 5 units is also reported because the new data split inside that interval (1.29)."""
    g = {f"{a}_{r}": tf(D, f"loglik_gap_best_two {a} {r}", "original") for a in ARMS for r in RESP}
    fmt = lambda x: f"{x:.0f}" if x >= 5 else f"{x:.1f}"
    out = {"gaps_by_model": g}
    for t in (1.0, 5.0):
        big = {k: v for k, v in g.items() if v > t}
        out[f"threshold_{t:g}"] = {"models": sorted(big), "count": len(big), "range": [min(big.values()), max(big.values())],
                                    "printed": f"{fmt(min(big.values()))} to {fmt(max(big.values()))}; {WORD[len(big)]}"}
    p1, p5 = out["threshold_1"]["printed"], out["threshold_5"]["printed"]
    return out, p1 if p1 == p5 else f"{p1} (gap > 1 unit) | {p5} (gap > 5 units)"


def reg_rpsy_equal(D):
    v = {a: tf(D, f"length_scales_all_equal {a} logRPSY", "original") for a in ARMS}
    return v, "RPSY equal lengths" if all(v.values()) else "fails"


def service_starts(D):
    """SI 121: in the six service-time refit models every start ended on the relative-reduction test, and the two best agreed within 1e-8."""
    R = D["B1"]["records"]
    ends = {f"{a}_{r}": R[f"{a}_{r}_final"]["endings_new"] for a in ARMS for r in SERVICE}
    gaps = {f"{a}_{r}": tf(D, f"loglik_gap_best_two {a} {r}") for a in ARMS for r in SERVICE}
    ok = all(e == "objective test met" for v in ends.values() for e in v) and max(gaps.values()) < 1e-8
    return {"endings": ends, "gap_two_best": gaps, "max_gap": max(gaps.values())}, "relative improvement; 1e-8" if ok else "fails"


def poorer_third(D):
    g = {f"{a}_{r}": tf(D, f"loglik_gap_best_worst {a} {r}") for a in ARMS for r in SERVICE}
    far = {k: v for k, v in g.items() if v > 10}
    lo, hi = min(far.values()), max(far.values())
    about75 = all(70 <= v <= 80 for v in far.values())
    return {"best_minus_worst": g, "models_with_a_start_more_than_10_below": sorted(far), "count": len(far), "range": [lo, hi]}, \
        (f"{WORD[len(far)]}; about 75" if about75 else f"{WORD[len(far)]}; {lo:.1f} to {hi:.1f}")


def other_two_best(D):
    g = {f"{a}_{r}": tf(D, f"loglik_gap_best_two {a} {r}") for a in ARMS for r in OTHER}
    return {"gap_two_best": g, "max": max(g.values()), "models_above_0.02": sorted(k for k, v in g.items() if v > 0.02)}, ("0.02" if max(g.values()) <= 0.02 else f"fails: max {max(g.values()):.3g}")


def at_limit_other(D):
    c = {f"{a}_{r}": sum(1 for n in tf(D, f"iterations_all_starts {a} {r}") if n >= tf(D, f"maxiter {a} {r}")) for a in ARMS for r in OTHER}
    tot = sum(c.values()); allm = tf(D, "starts_at_iteration_limit_final_models")
    return {"by_model": c, "count": tot, "of": 3 * len(c), "all_12_final_models": allm}, f"{tot} of {3 * len(c)}"


def at_limit_breakdown(D):
    v, _ = at_limit_other(D); c = v["by_model"]
    kept = tf(D, "kept_iterations evolving frac_op") >= tf(D, "maxiter evolving frac_op")
    return {**c, "evolving_frac_op_kept_start_at_limit": kept}, f"{c['static_frac_op']} / {c['evolving_logR']} / {c['evolving_frac_op']}" + ("" if kept else " (kept start not at limit)")


def signal_refit(D):
    xs = [tf(D, f"signal {a} {r}") for a in ARMS for r in ("rmst", "p05")]; return xs, f"{min(xs):.0f} to {max(xs):.0f}"


def signal_refit_off(D):
    xs = [tf(D, f"signal {a} {r}") for a in ARMS for r in ("rmst", "p05")]; return xs, "not at bound" if max(xs) < 99 else "fails"


def signal_reg(D):
    xs = {f"{a}_{r}": tf(D, f"signal {a} {r}", "original") for a in ARMS for r in ("rmst", "p05")}
    m = max(1 - x / 100.0 for x in xs.values())
    return {"signal": xs, "largest_relative_distance_below_100": m}, f"{100 * m:.1f}%"


def ls_bound(name):
    def f(D):
        x = sum(1 for a in ARMS for r in RESP if name in tf(D, f"length_scales_at_upper {a} {r}")); return x, str(x)
    return f


def noise_floor(D):
    s = sorted(f"{a}_{r}" for a in ARMS for r in RESP if D["B2"]["strict"]["B_bounds"][f"{a}_{r}"]["noise_at_floor"])
    want = sorted([f"{a}_{r}" for a in ARMS for r in SERVICE] + ["evolving_logR", "evolving_frac_op"])
    return {"models": s, "equals_the_printed_set": s == want}, f"{len(s)} models" + ("" if s == want else " (different set)")


def onenoise_same(D):
    E = D["B2"]["strict"]["E_noise_comparison"]
    v = {k: [x["one_constant_meets"], x["primary_meets"]] for k, x in E.items()}
    return v, "pass/fail same" if all(a == b for a, b in v.values()) else "fails"


def cv_equals_holdout(D):
    v = {}
    for a in ARMS:
        for r in RESP:
            c = D["B2"]["strict"]["D_cross_validation"][f"{a}_{r}"]
            v[f"{a}_{r}"] = {"cv": bool(c["pooled_rmse_over_sd"] < CRIT[r] and 0.85 <= c["pooled_coverage"] <= 0.99), "holdout": D["FM"]["strict"]["holdout_scores"][f"{a}_{r}_final"]["meets"]}
    return v, "CV pass = holdout pass" if all(x["cv"] == x["holdout"] for x in v.values()) else "fails"


def ab_same_order(D):
    A = sorted(NAMES, key=lambda n: -tf(D, f"A evolving rmst {n}")); B = sorted(NAMES, key=lambda n: -tf(D, f"B evolving rmst {n}"))
    return {"A_order": A, "B_order": B}, "same order" if A == B else "fails"


def ab_cal(D):
    v = [tf(D, f"A_over_B calendar {a}") for a in ARMS]
    p = [f"{x:.2f}" for x in v]
    return v, p[0] if p[0] == p[1] else f"{p[0]} and {p[1]}"


def ab_eff(D):
    v = [tf(D, f"A_over_B efficiency {a}") for a in ARMS]; return v, f"{min(v):.1f} to {max(v):.1f}"


def ab_frac(D):
    v = {f"{a} {n}": tf(D, f"A {a} frac_op {n}") / tf(D, f"B {a} frac_op {n}") for a in ARMS for n in NAMES}
    return {"ratios": v, "range": [min(v.values()), max(v.values())]}, f"{min(v.values()):.1f} to {max(v.values()):.1f}"


def ab_rpsy6(D):
    v = {}
    for a in ARMS:
        small = sorted(NAMES, key=lambda n: tf(D, f"A {a} logRPSY {n}"))[:6]
        for n in small:
            v[f"{a} {n}"] = tf(D, f"A {a} logRPSY {n}") / tf(D, f"B {a} logRPSY {n}")
    return {"ratios": v, "range": [min(v.values()), max(v.values())]}, f"{min(v.values()):.1f} to {max(v.values()):.1f}"


# refitcompare entries
def limit_history(D):
    x = tf(D, "starts_at_iteration_limit_final_models"); return x, "searches at iteration limit" if x > 0 else "fails"


def lead6_change(D):
    E = D["B1"]["effects"]
    v = {f"{a} {n}": E[f"{a}_rmst"][n]["ratio_new_over_registered"] - 1 for a in ARMS for n in LEAD6}
    order = {f"{a} {n}": [E[f"{a}_rmst"][n]["rank_registered"], E[f"{a}_rmst"][n]["rank_new"]] for a in ARMS for n in LEAD6}
    kept = all(x == y for x, y in order.values()); m = max(abs(x) for x in v.values())
    return {"relative_change": v, "max_abs_relative_change": m, "ranks_registered_and_refit": order, "order_kept": kept}, "<1%" if (m < 0.01 and kept) else f"fails: {100 * m:.2f}%, order kept {kept}"


def loglik_gain(D):
    g = {k: v["loglik_gain"] for k, v in D["SR"]["final_models"].items()}
    return {"by_model": g, "range": [min(g.values()), max(g.values())]}, f"{min(g.values()):.1f} to {max(g.values()):.1f}"


def passfail_unchanged(D):
    F_ = D["SR"]["final_models"]
    ch = {k: {"registered": [v["meets_registered"], v["holdout_rmse_over_sd_registered"], v["predictive_coverage_registered"]],
              "refit": [v["meets_refit"], v["holdout_rmse_over_sd_refit"], v["predictive_coverage_refit"]]} for k, v in F_.items() if v["meets_registered"] != v["meets_refit"]}
    return {"changed": ch, "count_changed": len(ch)}, "pass/fail unchanged" if not ch else f"fails: {sorted(ch)}"


def weak3_fall(D):
    E = D["B1"]["effects"]
    v = {f"{a} {n}": 1 - E[f"{a}_rmst"][n]["ratio_new_over_registered"] for a in ARMS for n in ("degradation_price_ratio", "cycle_depth_slope", "eta_bol")}
    return {"fall": v, "range": [min(v.values()), max(v.values())]}, f"{100 * min(v.values()):.0f}% to {100 * max(v.values()):.0f}%"


def manuf_change(D):
    E = D["B1"]["effects"]
    v = {a: E[f"{a}_rmst"]["sigma_manufacturing_quality"]["ratio_new_over_registered"] - 1 for a in ARMS}
    return v, "<3%" if max(abs(x) for x in v.values()) < 0.03 else f"fails: {100 * max(abs(x) for x in v.values()):.1f}%"


def pgp67(D):
    """P-GP6100-6 and 7 by fit_gp6100.py's own rule (lines 365-372), applied to the ranks stored in each archive's SUMMARY.json."""
    out = {}
    for k in ("reg", "strict"):
        rk = {a: {q[0]: q for q in D["SUM"][k]["ranks"][f"{a}_rmst"]} for a in ARMS}
        p6 = all(rk[a].get("calendar_loss_scale", (0, 0, 99))[2] == 1 and rk[a].get("container_baseline", (0, 0, 99))[2] <= 3 for a in ARMS)
        s, e = rk["static"].get("degradation_price_ratio", (0, None))[1], rk["evolving"].get("degradation_price_ratio", (0, None))[1]
        out[k] = {"P-GP6100-6": p6, "P-GP6100-7": bool(s is not None and e is not None and s > e), "price_static": s, "price_evolving": e}
    same = all(out["reg"][p] == out["strict"][p] for p in ("P-GP6100-6", "P-GP6100-7"))
    return {**out, "same_outcome_after_refitting": same}, "same outcome" if same else "fails"


def refit_held_count(D):
    h = D["SR"]["held"]; return {"held": h, "failed": D["SR"]["failed"]}, f"{WORD[len(h)]} of seven"


def refit_123(D):
    P = D["SR"]["predictions"]; v = {k: P[k]["held"] for k in ("P-REFIT-1", "P-REFIT-2", "P-REFIT-3")}
    return v, "refit expectations" if all(v.values()) else "fails"


def starts_limit_all(D):
    o = D["SR"]["optimizer_starts"]; return [o["starts_at_iteration_limit"], o["starts"]], f"{o['starts_at_iteration_limit']} of {o['starts']}"


def step_max(k):
    def f(D):
        B = D["V3"][k]; m = max(v["max_relative_change_from_base"] for a in ARMS for v in B[a].values())
        return m, f"{100 * m:.1f}%"
    return f


def step_ranks_same(D):
    B = D["V3"]["strict"]; m, p = step_max("strict")(D)
    same = all(v["same_point_ranks_as_base"] for a in ARMS for v in B[a].values())
    return {"max_relative_change": m, "point_ranks_unchanged_in_all_variants": same}, p if same else p + " (order changed)"


def step_both(D):
    a, _ = step_max("strict")(D); b, _ = step_max("reg")(D)
    return [a, b], f"{100 * a:.1f}%; {100 * b:.1f}%"


def step_intervals(D):
    B = D["V3"]["strict"]["evolving"]; ch = sorted(k for k, v in B.items() if not v["same_intervals_as_base"])
    st = sorted(k for k, v in D["V3"]["strict"]["static"].items() if not v["same_intervals_as_base"])
    return {"evolving_variants_with_changed_intervals": ch, "static_variants_with_changed_intervals": st, "count": len(ch)}, f"{WORD.get(len(ch), str(len(ch)))} intervals"


def timing_refit(D):
    x = D["TIM"]["refit"]["minutes"]; return x, f"{x:.0f}"


def timing_reg(D):
    x = D["TIM"]["registered"]["minutes"]; return x, f"{x:.1f}"


# (n, function, expected October printed, units, definition, family)
E = [
    (8, unreliable_sd_frac, "sd and frac_op unreliable", "claim", "Holdout RMSE/SD of the sd emulators (criterion 0.25) and the count of holdout posterior means of the operating-share emulators outside 0 to 1, strict refit", "fitfacts"),
    (43, signs_lead6, "sign of six leading", "claim", "Sign of the mean signed effect of each of the six leading inputs on average service (archive effects files, as text_facts.py reads them), both arms, strict refit", "fitfacts"),
    (45, weak4_A_both, "0.534 to 1.04", "years per full range", "Range of the posterior expected absolute effect (A) over the four weakest inputs for average service, both arms, strict refit", "fitfacts"),
    (46, weak4_B_evo, "0.279 to 0.737", "years per full range", "Range of the posterior-mean effect (B) over the four weakest inputs (by A) for average service, evolving prices, strict refit", "fitfacts"),
    (51, AB_order_rev, "same leading inputs", "claim", "Whether the posterior-mean statistic B gives the same leading inputs as A: log revenue top three, log revenue per service year top two, per arm", "fitfacts"),
    (52, revenue_signs, "duration raises both: True; price lowers RPSY: static True, evolving True", "claim", "Signs of the duration effect on both revenue measures and of the degradation-price effect on revenue per service year, per arm, strict refit archive effects", "fitfacts"),
    (54, frac_unreliable, "frac_op unreliable", "claim", "Holdout posterior means of the evolving operating-share emulator outside 0 to 1 (count > 0 makes it unreliable)", "fitfacts"),
    (111, cv_err("rmst"), "0.081", "dimensionless", "Pooled five-fold CV RMSE over SD, evolving average service, strict refit", "fitfacts"),
    (113, cv_cov("rmst"), "0.948", "fraction", "Pooled five-fold CV 95% predictive coverage, evolving average service, strict refit", "fitfacts"),
    (114, table4_pattern("rmst"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, average service", "fitfacts"),
    (116, cv_err("p05"), "0.123", "dimensionless", "Pooled CV RMSE over SD, evolving fifth-percentile service, strict refit", "fitfacts"),
    (118, cv_cov("p05"), "0.958", "fraction", "Pooled CV predictive coverage, evolving fifth-percentile service, strict refit", "fitfacts"),
    (119, table4_pattern("p05"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, fifth percentile", "fitfacts"),
    (121, cv_err("sd"), "0.263", "dimensionless", "Pooled CV RMSE over SD, evolving service-time SD, strict refit", "fitfacts"),
    (123, cv_cov("sd"), "0.947", "fraction", "Pooled CV predictive coverage, evolving service-time SD, strict refit", "fitfacts"),
    (124, table4_pattern("sd"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, service-time SD", "fitfacts"),
    (126, cv_err("logR"), "0.070", "dimensionless", "Pooled CV RMSE over SD, evolving log mean revenue, strict refit", "fitfacts"),
    (128, cv_cov("logR"), "0.940", "fraction", "Pooled CV predictive coverage, evolving log mean revenue, strict refit", "fitfacts"),
    (129, table4_pattern("logR"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, log mean revenue", "fitfacts"),
    (131, cv_err("frac_op"), "0.220", "dimensionless", "Pooled CV RMSE over SD, evolving share operating at 25 years, strict refit", "fitfacts"),
    (133, cv_cov("frac_op"), "0.915", "fraction", "Pooled CV predictive coverage, evolving share operating, strict refit", "fitfacts"),
    (134, table4_pattern("frac_op"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, share operating", "fitfacts"),
    (136, cv_err("logRPSY"), "0.085", "dimensionless", "Pooled CV RMSE over SD, evolving log revenue per service year, strict refit", "fitfacts"),
    (138, cv_cov("logRPSY"), "0.937", "fraction", "Pooled CV predictive coverage, evolving log revenue per service year, strict refit", "fitfacts"),
    (139, table4_pattern("logRPSY"), None, "claim", "Table 4 interpretation: holdout and CV pass flags, log revenue per service year", "fitfacts"),
    (140, pass_count, "five of six", "outcomes", "Number of the six outcomes whose strict-refit emulator meets the holdout criteria in both arms", "fitfacts"),
    (142, above("above_upper evolving rmst"), "7", "holdout settings", "Evolving holdout settings with predicted average service above 25 years, strict refit", "fitfacts"),
    (143, above("above_upper evolving p05"), "7", "holdout settings", "Evolving holdout settings with predicted fifth-percentile service above 25 years, strict refit", "fitfacts"),
    (144, above("outside_physical evolving frac_op"), "20", "holdout settings", "Evolving holdout settings with predicted share operating below 0 or above 1, strict refit", "fitfacts"),
    (163, weak4_about_one, "about one year or less", "claim", "A of the four weakest inputs for average service, each arm (all below 1.1 years for 'about one year or less')", "fitfacts"),
    (169, evo_rmst_p05_meet, "met", "claim", "Evolving average-service and fifth-percentile emulators meet the holdout criteria, strict refit", "fitfacts"),
    (181, weak4_not_ordered, "weak-four order", "claim", "Figure 1 caption: some pair of the four weakest inputs has overlapping 90% rank intervals in each arm (fit_models effects_reproduction)", "fitfacts"),
    (189, onenoise_same, "pass/fail same", "claim", "Holdout pass/fail of the one-noise-constant alternative equals the primary model for rmst, p05, sd, both arms, strict refit", "fitfacts"),
    (190, kept_range("original", lambda a, b: f"{a} to {b}"), "5 to 66", "iterations", "Range of kept L-BFGS-B iterations over the 12 final models of the registered-rule fit", "fitfacts"),
    (191, reg_gaps, "8 to 104; eight", "log-likelihood units", "Range of the gap between the two best of three starts, over registered-rule final models whose gap exceeds 1 unit, and their count", "fitfacts"),
    (192, reg_rpsy_equal, "RPSY equal lengths", "claim", "Both registered-rule log revenue per service year models end with all ten correlation lengths equal to three significant figures", "fitfacts"),
    (193, kept_range("refit", lambda a, b: f"{a} to {b:,}"), "77 to 1,000", "iterations", "Range of kept iterations over the 12 final models of the strict refit", "fitfacts"),
    (194, service_starts, "relative improvement; 1e-8", "claim", "Six service-time refit models: every start ended on the relative-reduction test and the two best starts agree within 1e-8 units", "fitfacts"),
    (195, poorer_third, "three; about 75", "log-likelihood units", "Service-time refit models with one start more than 10 units below the best, and that gap", "fitfacts"),
    (196, other_two_best, "0.02", "log-likelihood units", "Largest gap between the two best starts over the six revenue and operating-share refit models (claim: within 0.02)", "fitfacts"),
    (197, at_limit_other, "7 of 18", "optimizer starts", "Starts of the six revenue and operating-share refit final models that reached the 1,000-iteration limit", "fitfacts"),
    (198, at_limit_breakdown, "2 / 2 / 3", "optimizer starts", "Starts at the iteration limit: static operating share / evolving mean revenue / evolving operating share (retained start included)", "fitfacts"),
    (199, signal_refit, "29 to 43", "modelled-scale units squared", "Range of the fitted signal variance of the four rmst and p05 strict-refit final models", "fitfacts"),
    (200, signal_reg, "0.4%", "fraction", "Largest relative distance below the upper bound 100 of the signal variance of the four rmst and p05 registered-rule final models", "fitfacts"),
    (201, ls_bound("eta_bol"), "12", "models", "Strict-refit final models with the efficiency correlation length within 0.5% of its upper bound 10", "fitfacts"),
    (202, ls_bound("degradation_price_ratio"), "10", "models", "Strict-refit final models with the degradation-price correlation length at its upper bound", "fitfacts"),
    (203, ls_bound("cycle_depth_slope"), "8", "models", "Strict-refit final models with the depth-slope correlation length at its upper bound", "fitfacts"),
    (204, ls_bound("sigma_manufacturing_quality"), "2", "models", "Strict-refit final models with the manufacturing-spread correlation length at its upper bound", "fitfacts"),
    (205, ls_bound("vertical_temp_gradient_C"), "1", "models", "Strict-refit final models with the rack-gradient correlation length at its upper bound", "fitfacts"),
    (206, noise_floor, "8 models", "models", "Strict-refit final models whose learned noise constant is within 0.5% of its lower bound", "fitfacts"),
    (207, cv_err("rmst"), "0.081", "dimensionless", "Pooled CV RMSE over SD, evolving average service, strict refit", "fitfacts"),
    (208, cv_err("p05"), "0.123", "dimensionless", "Pooled CV RMSE over SD, evolving fifth percentile, strict refit", "fitfacts"),
    (209, cv_err("sd"), "0.263", "dimensionless", "Pooled CV RMSE over SD, evolving service-time SD, strict refit", "fitfacts"),
    (210, cv_err("logR"), "0.070", "dimensionless", "Pooled CV RMSE over SD, evolving log mean revenue, strict refit", "fitfacts"),
    (211, cv_err("frac_op"), "0.220", "dimensionless", "Pooled CV RMSE over SD, evolving share operating, strict refit", "fitfacts"),
    (212, cv_err("logRPSY"), "0.085", "dimensionless", "Pooled CV RMSE over SD, evolving log revenue per service year, strict refit", "fitfacts"),
    (213, cv_cov_range, "0.902 to 0.958", "fraction", "Range of pooled CV predictive coverage over the 12 strict-refit models", "fitfacts"),
    (214, cv_equals_holdout, "CV pass = holdout pass", "claim", "CV pass (error below criterion and coverage 0.85 to 0.99) equals holdout pass for all 12 strict-refit models", "fitfacts"),
    (215, above("below_zero evolving sd"), "8", "holdout settings", "Evolving holdout settings with a negative predicted service-time SD, strict refit", "fitfacts"),
    (320, signal_refit_off, "not at bound", "claim", "Signal variances of the four rmst and p05 strict-refit models below 99", "fitfacts"),
    (398, ab_same_order, "same order", "claim", "A and B give the same order of the ten inputs for evolving average service, strict refit", "fitfacts"),
    (399, ab_cal, "1.05", "ratio", "A over B for calendar-loss scale, average service, each arm, strict refit", "fitfacts"),
    (400, ab_eff, "1.8 to 2.0", "ratio", "A over B for efficiency, average service, both arms, strict refit", "fitfacts"),
    (401, ab_frac, "1.2 to 5.0", "ratio", "Range of A over B over the ten inputs for the share operating, both arms, strict refit", "fitfacts"),
    (402, ab_rpsy6, "1.0 to 2.9", "ratio", "Range of A over B over the six smallest A for log revenue per service year, both arms, strict refit", "fitfacts"),
    (97, S7_rmst_triplet, "18.0, 17.4, 17.0", "years", "Emulator mean average service at 2, 3 and 4 h discharge (controlled duration, 8,192 settings), evolving, strict refit", "fitfacts"),
    (324, S7("rmst", "2h"), "18.0", "years", "Table S7: controlled-duration mean average service at 2 h, evolving, strict refit", "fitfacts"),
    (325, S7("rmst", "3h"), "17.4", "years", "Table S7: at 3 h, evolving average service, strict refit", "fitfacts"),
    (326, S7("rmst", "4h"), "17.0", "years", "Table S7: at 4 h, evolving average service, strict refit", "fitfacts"),
    (328, S7("logR", "2h"), "638", "USD thousands", "Table S7: controlled-duration mean revenue at 2 h, evolving, strict refit", "fitfacts"),
    (329, S7("logR", "3h"), "844", "USD thousands", "Table S7: mean revenue at 3 h, evolving, strict refit", "fitfacts"),
    (330, S7("logR", "4h"), "950", "USD thousands", "Table S7: mean revenue at 4 h, evolving, strict refit", "fitfacts"),
    (332, S7("logRPSY", "2h"), "32.8", "USD thousands per year", "Table S7: revenue per service year at 2 h, evolving, strict refit", "fitfacts"),
    (333, S7("logRPSY", "3h"), "45.6", "USD thousands per year", "Table S7: revenue per service year at 3 h, evolving, strict refit", "fitfacts"),
    (334, S7("logRPSY", "4h"), "54.0", "USD thousands per year", "Table S7: revenue per service year at 4 h, evolving, strict refit", "fitfacts"),
    (12, limit_history, "searches at iteration limit", "claim", "Strict-refit final-model starts that reached the iteration limit (history recorded in the SI)", "refitcompare"),
    (145, lead6_change, "<1%", "fraction", "Largest relative change of the six leading A for average service from registered-rule fit to strict refit, both arms, and whether their ranks are kept", "refitcompare"),
    (147, step_ranks_same, "6.8%", "fraction", "Largest relative change of any A for average service over the 22 variants of the step check (strict refit), and point ranks unchanged", "refitcompare"),
    (217, loglik_gain, "0.6 to 293.8", "log-likelihood units", "Range over the 12 final models of the strict refit's kept log-likelihood minus the registered-rule fit's", "refitcompare"),
    (218, passfail_unchanged, "pass/fail unchanged", "claim", "Holdout pass/fail of each of the 12 final models, registered rule against strict refit", "refitcompare"),
    (219, lead6_change, "<1%", "fraction", "As n=145 (SI 129)", "refitcompare"),
    (220, weak3_fall, "11% to 29%", "fraction", "Range of the fall of A for degradation price, depth slope and efficiency (average service), registered rule to strict refit, both arms", "refitcompare"),
    (221, manuf_change, "<3%", "fraction", "Relative change of A for manufacturing spread (average service), registered rule to strict refit, each arm", "refitcompare"),
    (230, step_both, "6.8%; 6.4%", "fraction", "Largest relative change of any A for average service over the step-check variants: strict refit; registered-rule fit", "refitcompare"),
    (231, step_intervals, "two intervals", "variants", "Step-check variants in the evolving arm whose 90% rank intervals differ from the base case (strict refit)", "refitcompare"),
    (317, pgp67, "same outcome", "claim", "P-GP6100-6 and 7 scored by fit_gp6100.py's rule on the registered-rule and strict-refit SUMMARY ranks; same outcome", "refitcompare"),
    (318, refit_held_count, "six of seven", "predictions", "Refit-plan predictions P-REFIT-1 to 7 held, scored by score_refit.py", "refitcompare"),
    (319, refit_123, "refit expectations", "claim", "P-REFIT-1, 2 and 3 held (likelihood improved; both rmst models meet; leading four keep ranks 1 to 4)", "refitcompare"),
    (321, starts_limit_all, "14 of 114", "optimizer starts", "Optimizer starts of all strict-refit fit records that reached the iteration limit, of all starts", "refitcompare"),
    (342, timing_refit, "132", "minutes", "Span of the strict refit's fit.log (fitting plus effect summaries)", "refitcompare"),
    (343, timing_reg, "18.2", "minutes", "Span of the registered-rule fit's fit.log", "refitcompare"),
]
NOTES = {
    52: "PRE-EXISTING: the October text ('a higher degradation price lowers revenue per year of service', no arm named) is NOT supported by the October "
        "evolving fit either: its mean signed slope is positive (October strict +440.46 per full range, new strict +491.32), so the script output is "
        "trusted (all its controls pass) and the mismatch is the text's. Static is negative and unchanged (-4862.73). The October derivation therefore "
        "does not reproduce the October printed claim, by the text's error, not the script's.",
    191: "SELECTION RULE NOT FIXED BY THE OCTOBER TEXT: any gap threshold between 0.844 and 7.79 units reproduces the October '8 to 104; eight'. "
         "The new registered-rule gaps put evolving_logRPSY at 1.29 inside that interval, so the new printed value depends on the rule: "
         "gap > 1 unit gives '1.3 to 104; eight', gap > 5 units gives '18 to 104; seven'. Both differ from the October text. Whoever revises "
         "the sentence must choose and state the rule.",
    196: "Two of the six revenue and operating-share refit models now exceed 0.02: evolving_logRPSY 0.269 and evolving_frac_op 0.0615 (values in DERIVED_FITFACTS.json /new/196).",
    231: "No step-check variant changes any 90% rank interval in either arm with the new strict refit (October: two evolving variants, 1000 draws and settings 256-383).",
    218: "The new registered-rule evolving log-revenue model fails the holdout coverage criterion (coverage 1.0 above 0.99) while the strict refit passes (0.967); October had no change.",
}
SKIP = {216: ("needs_compute_elsewhere", "Continuation of the registered-rule optimizer from its saved parameters (v3_reviewer_diagnostics.py part C) runs L-BFGS-B, i.e. fits; not allowed here.",
              "_ops/review_loop2_20261003/verify/v3_reviewer_diagnostics.py")}
SOURCE_SCRIPT = {"fitfacts": "SAGE sensitivity/_ops/pen_refit_20261004/text_facts.py (with reusable/fit_models.py and claude_review3/verify/b2_fit_facts.py)",
                 "refitcompare": "SAGE sensitivity/_ops/claude_review3_20261003/verify/b1_compare_fits.py; gp_6100_total_loss_20260929/asus_lane_sage27/score_refit.py"}
SCRIPT_BY_FN = {}  # filled below


def script_for(fn_name: str, fam: str) -> tuple[str, str]:
    if fn_name.startswith(("cv_err", "cv_cov", "cv_cov_range")) or fn_name in ("table4_pattern", "cv_equals_holdout", "noise_floor", "onenoise_same"):
        return "SAGE sensitivity/_ops/claude_review3_20261003/verify/b2_fit_facts.py + reusable/fit_models.py", "B2_strict"
    if fn_name.startswith("S7") or fn_name in ("weak4_not_ordered", "pass_count", "evo_rmst_p05_meet"):
        return "SAGE sensitivity/_ops/claude_rereview_20261003/handoff/reusable/fit_models.py", "FM_strict"
    if fn_name in ("revenue_signs",):
        return "archive effects files (fit_gp6100.py output) + reusable/fit_models.py", "FM_strict"
    if fn_name in ("service_starts",):
        return "SAGE sensitivity/_ops/claude_review3_20261003/verify/b1_compare_fits.py + text_facts.py", "B1"
    if fn_name in ("lead6_change", "weak3_fall", "manuf_change"):
        return "SAGE sensitivity/_ops/claude_review3_20261003/verify/b1_compare_fits.py", "B1"
    if fn_name in ("loglik_gain", "passfail_unchanged", "refit_held_count", "refit_123", "starts_limit_all"):
        return "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/score_refit.py", "SR"
    if fn_name.startswith("step"):
        return "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/step_check_refit/v3_part_B_on_refit.py", "V3_strict"
    if fn_name.startswith("timing"):
        return "new_code: refitcompare/run_refitcompare_oe_20261217.py span_minutes (fit.log)", "TIMING"
    if fn_name == "pgp67":
        return "fit_gp6100.py P-GP6100-6/7 rule (lines 365-372) applied to archive SUMMARY ranks", "SUM"
    return "SAGE sensitivity/_ops/pen_refit_20261004/text_facts.py (fed by fit_models.py and b2_fit_facts.py)", "TF"


def main() -> int:
    inv = {e["n"]: e for e in oc.js(oc.PKG / "dell_checks/revision_inventory_20261217/INVENTORY.json")["entries"]}
    D = {v: load(v) for v in ("october", "new")}
    ctl_rc = {c["output"]: c for c in oc.js(RC / "CONTROLS_REFITCOMPARE.json")["controls"]}
    ctl_ff = {c["output"]: c for c in oc.js(F / "CONTROLS_FITFACTS.json")["controls"]}
    allc = {**ctl_rc, **ctl_ff}
    src_ctl = {"TF": [c for c in allc.values() if c["script"].endswith("text_facts.py")], "FM_strict": [c for c in allc.values() if c["output"].endswith("fit_models_oct_strict/fit_models.json")],
               "B2_strict": [c for c in allc.values() if c["output"].endswith("b2_oct_strict/fit_facts.json")] + [c for c in allc.values() if c["output"].endswith("fit_models_oct_strict/fit_models.json")],
               "B1": [c for c in allc.values() if c["script"].endswith("b1_compare_fits.py")] + [c for c in allc.values() if c["script"].endswith("text_facts.py")],
               "SR": [c for c in allc.values() if c["script"].endswith("score_refit.py")], "V3_strict": [c for c in allc.values() if c["script"].endswith("v3_part_B_on_refit.py")],
               "TIMING": [c for c in allc.values() if c["script"].startswith("new_code")], "SUM": [c for c in allc.values() if c["script"].endswith("score_refit.py")]}
    derived = {"october": {}, "new": {}, "printed_october": {}, "printed_new": {}, "expected_october_printed": {}, "derivation_control_ok": {}}
    fams = {"fitfacts": [], "refitcompare": []}
    for n, fn, expect, units, definition, fam in E:
        vo, po = fn(D["october"]); vn, pn = fn(D["new"])
        if expect is None:                     # Table 4 interpretation: the October pattern is the known answer of the printed interpretation
            expect = po
        k = str(n)
        derived["october"][k], derived["new"][k], derived["printed_october"][k], derived["printed_new"][k] = vo, vn, po, pn
        derived["expected_october_printed"][k] = expect
        ok_der = po == expect
        derived["derivation_control_ok"][k] = ok_der
        name = fn.__name__ if hasattr(fn, "__name__") else str(fn)
        if fn.__qualname__.split(".")[0] in ("cv_err", "cv_cov", "table4_pattern", "S7", "above", "kept_range", "ls_bound", "step_max"):
            name = fn.__qualname__.split(".")[0]
        script, src = script_for(name, fam)
        ctls = src_ctl.get(src, [])
        ctl_ok = bool(ctls) and all(c["passed"] for c in ctls) and (ok_der or n == 52)   # 52: the October TEXT is wrong, see NOTES
        claim = units == "claim"
        fams[fam].append({"n": n, "status": "computed", "reason": "", "script": script, "wrapper": oc.rel(F / "derive_fitfacts_oe_20261217.py"),
                          "derivation": f"{name}() in derive_fitfacts_oe_20261217.py applied to the outputs of the October script(s) run here",
                          "output_file": oc.rel(F / "DERIVED_FITFACTS.json"), "json_path": oc.pointer("new", k),
                          "control_script": [c["script"] for c in ctls], "control_passed": ctl_ok,
                          "october_value_same_derivation": vo, "october_printed_same_derivation": po, "expected_october_printed": expect, "derivation_reproduces_october_printed": ok_der,
                          "units": units, "definition": definition, "operating_condition": "6,100 kWh GP sensitivity campaign; evolving runs rerun with dispatch_window_end 24 (static unchanged); "
                          "archives " + f"{oc.NEW_STRICT} (strict refit) and {oc.NEW_REG} (registered rule)", "printed_new": pn,
                          "changed_at_printed_precision": pn != expect, "is_claim": claim, "note": NOTES.get(n, "" if ok_der else "derivation does NOT reproduce the October printed value; not trusted")})
    for n, (st, why, scr) in SKIP.items():
        fams["refitcompare"].append({"n": n, "status": st, "reason": why, "script": scr, "wrapper": "", "derivation": "", "output_file": "", "json_path": "", "control_script": [], "control_passed": False,
                                     "october_value_same_derivation": None, "units": "", "definition": inv[n]["what"], "operating_condition": "", "printed_new": "", "note": ""})
    oc.wjs(F / "DERIVED_FITFACTS.json", derived)
    oc.wjs(F / "FAMILY_RESULTS.json", {**oc.family_header("fitfacts"), "controls": oc.js(F / "CONTROLS_FITFACTS.json")["controls"], "records": fams["fitfacts"], "inputs": {v: D[v]["files"] for v in D}})
    oc.wjs(RC / "FAMILY_RESULTS.json", {**oc.family_header("refitcompare"), "controls": oc.js(RC / "CONTROLS_REFITCOMPARE.json")["controls"], "records": fams["refitcompare"], "inputs": {v: D[v]["files"] for v in D}})
    # ---- flagged claims 1, 3 and 4 (claim 2 is the validation family's)
    claims = {}
    c1 = {}
    for v in ("october", "new"):
        for k in ("strict", "reg"):
            P = D[v]["FM"][k]["effects_reproduction"]["evolving_logRPSY"]["parameters"]
            top = sorted(P, key=lambda q: P[q]["point_rank"])[:3]
            c1[f"{v}_{k}"] = [{"input": q, "point_rank": P[q]["point_rank"], "rank_interval_90": P[q]["rank_interval"], "expected_abs_effect_A": P[q]["expected_abs_effect"],
                               "signed_mean_effect": P[q]["signed_mean_effect"]} for q in top]
    first_new = c1["new_strict"][0]["input"]
    claims["claim1_evolving_RPSY_first_input_by_A"] = {"old_text": "duration ranks first", "values": c1, "first_new_strict": first_new,
        "holds": first_new == "num_discharge_hours", "source": "fit_models.py effects_reproduction (the main statistic A, 90% rank intervals from posterior draws)",
        "control": "fit_models.py reproduces the stored October fit_models.json (relative 1e-6; see CONTROLS_FITFACTS.json)"}
    c3 = {}
    for v in ("october", "new"):
        for k in ("strict", "reg"):
            p_ = D[v]["EFF"][k]["evolving_logRPSY"]["params"]["degradation_price_ratio"]
            c3[f"{v}_{k}"] = {"derivative_per_range_mean_signed": p_["derivative_per_range"]["mean_signed"], "full_range_contrast_mean_signed": p_["full_range_contrast"]["mean_signed"],
                              "full_range_contrast_share_positive": p_["full_range_contrast"].get("share_positive"),
                              "signed_mean_effect_fit_models": D[v]["FM"][k]["effects_reproduction"]["evolving_logRPSY"]["parameters"]["degradation_price_ratio"]["signed_mean_effect"]}
    claims["claim3_degradation_price_sign_on_RPSY_evolving"] = {"old_text": "a higher degradation price lowers revenue per year of service", "values": c3,
        "holds_october": all(c3[f"october_{k}"]["derivative_per_range_mean_signed"] < 0 for k in ("strict", "reg")),
        "holds_new": all(c3[f"new_{k}"]["derivative_per_range_mean_signed"] < 0 for k in ("strict", "reg")),
        "static_for_reference": D["new"]["EFF"]["strict"]["static_logRPSY"]["params"]["degradation_price_ratio"]["derivative_per_range"]["mean_signed"]}
    claims["claim4_SI121_best_start_agreement_0_02"] = {"october": derived["october"]["196"], "new": derived["new"]["196"], "holds_new": not derived["new"]["196"]["models_above_0.02"]}
    claims["claim4_SI129_holdout_pass_fail_unchanged"] = {"october": derived["october"]["218"], "new": derived["new"]["218"], "holds_new": derived["new"]["218"]["count_changed"] == 0}
    oc.wjs(TOP / "CLAIMS_FITFACTS.json", claims)
    bad = [r["n"] for f in fams.values() for r in f if r["status"] == "computed" and not r["derivation_reproduces_october_printed"]]
    print("records", {k: len(v) for k, v in fams.items()}, "derivation controls failing:", bad)
    for f in fams.values():
        for r in f:
            if r["status"] == "computed":
                print(r["n"], "| oct:", r["october_printed_same_derivation"][:70], "| exp:", str(r["expected_october_printed"])[:40], "| new:", r["printed_new"][:90])
    return 0


if __name__ == "__main__":
    sys.exit(main())
