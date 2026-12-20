"""Second read, part 3 (Sage 27, STEVE_ASUS). Read only.

The quantities the new wording quotes that TEXT_FACTS.json does not carry, derived from the two fit archives' own records, with the
sentence each one answers. A reader then compares each sentence with the derived value; `holds` is this script's own reading of the
sentence against the value, at the precision the sentence prints.

Run (from Codes):  _env/dv/Scripts/python.exe "<this file>"
Writes SECOND_READ_TEXT_CLAIMS.json beside this file.
"""
from __future__ import annotations

import json
import math
import platform
import time
from pathlib import Path

import second_read_facts as srf

HERE = Path(__file__).resolve().parent
ARMS, RESP, INPUTS = srf.ARMS, srf.RESP, srf.INPUTS
CRIT = {"rmst": 0.15, "p05": 0.25, "sd": 0.25, "logR": 0.15, "frac_op": 0.25, "logRPSY": 0.15}
COV_BAND = (0.85, 0.99)
NOISE_FLOOR = 1e-6
SERVICE = ("rmst", "p05", "sd")
OTHER = ("logR", "frac_op", "logRPSY")


def rd(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def pooled_cv(arch: Path, arm: str, r: str) -> tuple[float, float, int]:
    m, s, y, v, nv = [], [], [], [], []
    for k in range(5):
        hp = rd(arch / f"fit_{arm}_{r}_cv{k}.json")["held_pred"]
        n = len(hp["m"])
        m += hp["m"]
        s += hp["s"]
        y += hp["y"]
        v += hp["v"] if hp.get("v") is not None else [0.0] * n
        nv += [hp["noise_var"]] * n
    rmse = math.sqrt(sum((a - b) ** 2 for a, b in zip(m, y)) / len(m))
    ybar = sum(y) / len(y)
    sd = math.sqrt(sum((b - ybar) ** 2 for b in y) / (len(y) - 1))
    cov = sum(1 for a, b, c, d, e in zip(m, y, s, v, nv) if abs(a - b) <= srf.Z95 * math.sqrt(c * c + e + d)) / len(m)
    return rmse / sd, cov, len(m)


def meets(err: float, cov: float, r: str) -> bool:
    return err < CRIT[r] and COV_BAND[0] <= cov <= COV_BAND[1]


def main() -> int:
    A = srf.ARCHIVE
    fin = {col: {f"{arm} {r}": rd(A[col] / f"fit_{arm}_{r}_final.json") for arm in ARMS for r in RESP} for col in A}
    facts = {col: srf.derive(A[col])[0] for col in A}
    out: dict = {}

    # 1 pooled cross-validation coverage and the cross-validation verdicts
    cv = {col: {k: pooled_cv(A[col], *k.split(" ")) for k in fin[col]} for col in A}
    covs = [cv["refit"][k][1] for k in cv["refit"]]
    cv_verdict = {col: {k: meets(cv[col][k][0], cv[col][k][1], k.split(" ")[1]) for k in cv[col]} for col in A}
    ho_verdict = {col: {k: meets(fin[col][k]["held"]["rmse_over_sd"], fin[col][k]["held"]["picp95_predictive"], k.split(" ")[1]) for k in fin[col]} for col in A}
    archive_meets = {col: {k: fin[col][k]["held"]["meets"] for k in fin[col]} for col in A}
    out["pooled_cv_coverage_refit"] = {"sentence": "Pooled coverage was 0.902 to 0.958.", "min": min(covs), "max": max(covs), "by_model": {k: cv["refit"][k][1] for k in cv["refit"]},
                                       "rows_pooled": sorted({cv["refit"][k][2] for k in cv["refit"]}), "holds": f"{min(covs):.3f}" == "0.902" and f"{max(covs):.3f}" == "0.958"}
    out["cv_gives_same_results_as_holdouts_refit"] = {"sentence": "Under the Table 2 thresholds it gives the same results as the holdouts.",
                                                      "cv_meets": cv_verdict["refit"], "holdout_meets": ho_verdict["refit"], "holds": cv_verdict["refit"] == ho_verdict["refit"]}
    out["holdout_verdict_recomputed_equals_archive_flag"] = {col: ho_verdict[col] == archive_meets[col] for col in A}
    out["five_of_six_pass_holdout_both_arms_refit"] = {"sentence": "Five of six responses pass the registered holdout criteria in both scenarios. Within-fleet variability fails.",
                                                       "failing": sorted(k for k, v in ho_verdict["refit"].items() if not v), "holds": sorted(k for k, v in ho_verdict["refit"].items() if not v) == ["evolving sd", "static sd"]}
    out["refit_changed_no_holdout_result"] = {"sentence": "the refit changed no holdout result", "original": ho_verdict["original"], "refit": ho_verdict["refit"], "holds": ho_verdict["original"] == ho_verdict["refit"]}
    out["rmst_p05_meet_cv_thresholds_refit"] = {"sentence": "Their errors and coverage meet the corresponding cross-validation thresholds in both scenarios (restricted mean and fifth percentile).",
                                                "values": {k: list(cv["refit"][k][:2]) for k in cv["refit"] if k.split(" ")[1] in ("rmst", "p05")},
                                                "holds": all(cv_verdict["refit"][k] for k in cv_verdict["refit"] if k.split(" ")[1] in ("rmst", "p05"))}
    out["registered_cv_frac_op"] = {"sentence": "the registered fits had given 0.273 and 0.248; the static share-operating model would have failed it, at 0.273",
                                    "static": cv["original"]["static frac_op"][0], "evolving": cv["original"]["evolving frac_op"][0],
                                    "holds": f"{cv['original']['static frac_op'][0]:.3f}" == "0.273" and f"{cv['original']['evolving frac_op'][0]:.3f}" == "0.248" and not cv_verdict["original"]["static frac_op"]}
    out["registered_holdout_error_rmst"] = {"sentence (old text, for the control)": "normalized holdout errors of 0.067 and 0.066", "static": fin["original"]["static rmst"]["held"]["rmse_over_sd"],
                                            "evolving": fin["original"]["evolving rmst"]["held"]["rmse_over_sd"]}

    # 2 one-constant noise comparison
    one = {col: {f"{arm} {r}": rd(A[col] / f"fit_{arm}_{r}_final_onenoise.json")["held"] for arm in ARMS for r in SERVICE} for col in A}
    o = one["refit"]
    printed = {"static rmst": "0.064", "evolving rmst": "0.066", "static p05": "0.137", "evolving p05": "0.141", "static sd": "0.285", "evolving sd": "0.277"}
    out["one_constant_holdout_errors_refit"] = {"sentence": "With one learned constant the holdout errors were 0.064 and 0.066 (rmst), 0.137 and 0.141 (p05), 0.285 and 0.277 (sd). Every Table 2 result is the same under both noise models.",
                                                "errors": {k: o[k]["rmse_over_sd"] for k in o}, "coverage": {k: o[k]["picp95_predictive"] for k in o},
                                                "errors_print_as_stated": all(f"{o[k]['rmse_over_sd']:.3f}" == printed[k] for k in o),
                                                "same_result_as_primary": {k: meets(o[k]["rmse_over_sd"], o[k]["picp95_predictive"], k.split(" ")[1]) == ho_verdict["refit"][k] for k in o}}
    out["one_constant_holdout_errors_refit"]["holds"] = out["one_constant_holdout_errors_refit"]["errors_print_as_stated"] and all(out["one_constant_holdout_errors_refit"]["same_result_as_primary"].values())

    # 3 the learned noise constant at its lower bound
    at_floor = {col: sorted(k for k in fin[col] if srf.within_half_percent(fin[col][k]["hyperparameters"][-1], NOISE_FLOOR)) for col in A}
    stated = sorted([f"{arm} {r}" for arm in ARMS for r in SERVICE] + ["evolving logR", "evolving frac_op"])
    out["noise_constant_at_lower_bound_refit"] = {"sentence": "The learned noise constant ended at its lower bound in the six models that also use measured sampling variance and in the evolving mean-revenue and operating-share models.",
                                                  "models_at_floor": at_floor["refit"], "noise_constants": {k: fin["refit"][k]["hyperparameters"][-1] for k in fin["refit"]}, "holds": at_floor["refit"] == stated}

    # 4 optimizer records
    msgs = {col: {k: [a["message"] for a in fin[col][k]["attempts"]] for k in fin[col]} for col in A}
    nits = {col: {k: [a["nit"] for a in fin[col][k]["attempts"]] for k in fin[col]} for col in A}
    sl = [f"{arm} {r}" for arm in ARMS for r in SERVICE]
    ot = [f"{arm} {r}" for arm in ARMS for r in OTHER]
    rr = "RELATIVE REDUCTION OF F"
    out["service_life_starts_refit"] = {"sentence": "For the six service-life models every start ended on the relative-reduction criterion, and the two best starts agree to better than 1e-8 log-likelihood units.",
                                        "messages": {k: msgs["refit"][k] for k in sl}, "largest_gap_best_two": max(facts["refit"][f"loglik_gap_best_two {k}"] for k in sl),
                                        "holds": all(rr in m for k in sl for m in msgs["refit"][k]) and max(facts["refit"][f"loglik_gap_best_two {k}"] for k in sl) < 1e-8}
    lim = {k: sum(1 for a in fin["refit"][k]["attempts"] if a["nit"] >= 1000) for k in ot}
    out["other_six_models_starts_refit"] = {"sentence": "For the six operating-share and revenue models the two best starts agree to within 0.02 units, but 7 of their 18 starts reached the iteration limit: two static operating-share, two evolving mean-revenue, three evolving operating-share including its kept start.",
                                            "largest_gap_best_two": max(facts["refit"][f"loglik_gap_best_two {k}"] for k in ot), "at_limit_by_model": lim, "kept_nit_evolving_frac_op": fin["refit"]["evolving frac_op"]["kept_nit"],
                                            "kept_hit_limit_flags": {k: fin["refit"][k]["optimizer_diagnostics"]["kept_hit_iteration_limit"] for k in ot},
                                            "holds": max(facts["refit"][f"loglik_gap_best_two {k}"] for k in ot) <= 0.02 and sum(lim.values()) == 7 and lim == {"static logR": 0, "static frac_op": 2, "static logRPSY": 0, "evolving logR": 2, "evolving frac_op": 3, "evolving logRPSY": 0}
                                            and fin["refit"]["evolving frac_op"]["kept_nit"] >= 1000}
    kept = [fin["refit"][k]["kept_nit"] for k in fin["refit"]]
    out["kept_iterations_range_refit"] = {"sentence": "the kept starts of the 12 final models used 77 to 1,000 iterations", "min": min(kept), "max": max(kept), "holds": (min(kept), max(kept)) == (77, 1000)}
    second = {k: facts["refit"][f"loglik_gap_best_worst {k}"] for k in ("static rmst", "static p05", "evolving rmst")}
    others_small = {k: facts["refit"][f"loglik_gap_best_worst {k}"] for k in fin["refit"] if k not in second}
    out["second_local_optimum_refit"] = {"sentence": "In the static restricted-mean, static fifth-percentile, and evolving restricted-mean models one of the three starts ended about 75 units below the other two.",
                                         "gap_best_to_worst": second, "gap_best_two_in_those": {k: facts["refit"][f"loglik_gap_best_two {k}"] for k in second}, "largest_gap_best_to_worst_in_the_other_nine": max(others_small.values()),
                                         "holds": all(74 <= v <= 76 for v in second.values()) and max(others_small.values()) < 1}
    all_nit_o = [n for k in fin["original"] for n in nits["original"][k]]
    gaps_o = {k: facts["original"][f"loglik_gap_best_two {k}"] for k in fin["original"]}
    big = {k: v for k, v in gaps_o.items() if v >= 1}
    out["registered_optimizer_records"] = {"sentence": "In the registered fits every start ended on the relative-reduction criterion after 5 to 66 iterations, the two best starts of eight final models ended 8 to 104 units apart, and both revenue-per-service-year models stopped with all ten length scales equal to three significant figures.",
                                           "all_messages_relative_reduction": all(rr in m for k in fin["original"] for m in msgs["original"][k]), "iterations_min": min(all_nit_o), "iterations_max": max(all_nit_o),
                                           "gap_best_two_by_model": gaps_o, "models_with_gap_of_1_or_more": big, "length_scales_all_equal": {k: facts["original"][f"length_scales_all_equal {k}"] for k in fin["original"]},
                                           "tolerance_recorded": sorted({str(a.get("tol", (a.get("stopping") or {}).get("tol"))) for k in fin["original"] for a in fin["original"][k]["attempts"]}),
                                           "maxiter_recorded": sorted({str(a.get("maxiter", (a.get("stopping") or {}).get("maxiter"))) for k in fin["original"] for a in fin["original"][k]["attempts"]})}
    ro = out["registered_optimizer_records"]
    # every start of all 78 registered fits, for "every optimizer start ended on the relative reduction of the objective"
    all78 = [(rd(p)["label"], a["message"], a["nit"]) for p in sorted(A["original"].glob("fit_*.json")) for a in rd(p)["attempts"]]
    ro["all_78_fits"] = {"starts": len(all78), "starts_not_ending_on_relative_reduction": [x for x in all78 if rr not in x[1]], "iterations_min": min(x[2] for x in all78), "iterations_max": max(x[2] for x in all78)}
    # the sentence prints the ends of the range as whole numbers, so compare at that precision (first version of this check compared 7.79 with 8 exactly)
    ro["gap_range_as_printed"] = [round(min(big.values())), round(max(big.values()))]
    ro["holds"] = (ro["all_messages_relative_reduction"] and (ro["iterations_min"], ro["iterations_max"]) == (5, 66) and len(big) == 8 and ro["gap_range_as_printed"] == [8, 104]
                   and max(v for k, v in gaps_o.items() if k not in big) < 1 and not ro["all_78_fits"]["starts_not_ending_on_relative_reduction"]
                   and [k for k, v in ro["length_scales_all_equal"].items() if v] == ["static logRPSY", "evolving logRPSY"])
    # starts at the iteration limit over all 78 fits of the refit
    tot, at = 0, []
    for p in sorted(A["refit"].glob("fit_*.json")):
        d = rd(p)
        for a in d["attempts"]:
            tot += 1
            if a["nit"] >= (a.get("stopping") or {}).get("maxiter", 1000):
                at.append(d["label"])
    out["starts_at_limit_all_fits_refit"] = {"sentence": "at most 10 of the 114 optimizer starts across all fits would reach the iteration limit, failed, because 14 reached it", "starts": tot, "at_limit": len(at),
                                             "fit_records": len(list(A["refit"].glob("fit_*.json"))), "by_fit": {k: at.count(k) for k in sorted(set(at))}, "holds": (tot, len(at)) == (114, 14)}

    # 5 signal variance
    four = [f"{arm} {r}" for arm in ARMS for r in ("rmst", "p05")]
    sig = {col: {k: fin[col][k]["hyperparameters"][0] for k in fin[col]} for col in A}
    out["signal_variance"] = {"sentence": "In the reported fits no signal variance ended at its bound; in the four restricted-mean and fifth-percentile models it ended between 29 and 43, against an upper bound of 100. In the registered fits it had ended within 0.4% of that bound in the same four models.",
                              "refit_four": {k: sig["refit"][k] for k in four}, "refit_largest_of_all_twelve": max(sig["refit"].values()), "registered_four": {k: sig["original"][k] for k in four},
                              "registered_at_bound_within_0.4_percent": sorted(k for k in sig["original"] if sig["original"][k] >= 99.6),
                              "holds": all(29 <= sig["refit"][k] <= 43 for k in four) and not any(srf.within_half_percent(v, 100.0) for v in sig["refit"].values())
                              and sorted(k for k in sig["original"] if sig["original"][k] >= 99.6) == sorted(four)}

    # 6 log-likelihood gain of the 12 final models
    gain = {k: fin["refit"][k]["objective_loglik"] - fin["original"][k]["objective_loglik"] for k in fin["refit"]}
    out["loglik_gain_final_models"] = {"sentence": "the refit raised the kept log-likelihood of the 12 final models by 0.6 to 293.8 units", "by_model": gain, "min": min(gain.values()), "max": max(gain.values()),
                                       "holds": f"{min(gain.values()):.1f}" == "0.6" and f"{max(gain.values()):.1f}" == "293.8"}

    # 7 changes of the restricted-mean effects between the two archives
    ch: dict = {}
    for arm in ARMS:
        for k in INPUTS:
            a0, a1 = facts["original"][f"A {arm} rmst {k}"], facts["refit"][f"A {arm} rmst {k}"]
            ch[f"{arm} {k}"] = {"registered": a0, "refit": a1, "change_percent": 100 * (a1 / a0 - 1), "rank_registered": facts["original"][f"rank {arm} rmst {k}"][0], "rank_refit": facts["refit"][f"rank {arm} rmst {k}"][0]}
    lead = {arm: [k for k in INPUTS if facts["refit"][f"rank {arm} rmst {k}"][0] <= 6] for arm in ARMS}
    lead_change = {f"{arm} {k}": ch[f"{arm} {k}"]["change_percent"] for arm in ARMS for k in lead[arm]}
    lead_rank_same = all(ch[f"{arm} {k}"]["rank_registered"] == ch[f"{arm} {k}"]["rank_refit"] for arm in ARMS for k in lead[arm])
    three = {f"{arm} {k}": ch[f"{arm} {k}"]["change_percent"] for arm in ARMS for k in ("degradation_price_ratio", "cycle_depth_slope", "eta_bol")}
    sigma = {arm: ch[f"{arm} sigma_manufacturing_quality"] for arm in ARMS}
    out["rmst_effect_changes"] = {"sentence": "The six leading restricted-mean-service-life effects changed by less than 1% and kept their ranks in both scenarios. The effects of the degradation-price ratio, the depth-slope multiplier, and efficiency fell by 11% to 29%, and manufacturing spread, now seventh in the static scenario, changed by less than 3%.",
                                  "six_leading_change_percent": lead_change, "six_leading_largest_abs_change_percent": max(abs(v) for v in lead_change.values()), "six_leading_ranks_unchanged": lead_rank_same,
                                  "three_small_change_percent": three, "manufacturing_spread": sigma, "all": ch}
    rc = out["rmst_effect_changes"]
    rc["holds"] = (rc["six_leading_largest_abs_change_percent"] < 1 and lead_rank_same and all(-29.5 <= v <= -10.5 for v in three.values()) and all(abs(sigma[a]["change_percent"]) < 3 for a in ARMS)
                   and sigma["static"]["rank_refit"] == 7)
    out["leading_ranks_all_holdout_passing_responses"] = {"sentence": "the refit changed ... no leading rank (abstract)",
                                                          "ranks_1_to_3_changed": {f"{arm} {r}": [k for k in INPUTS if (facts["original"][f"rank {arm} {r} {k}"][0] <= 3 or facts["refit"][f"rank {arm} {r} {k}"][0] <= 3)
                                                                                                and facts["original"][f"rank {arm} {r} {k}"][0] != facts["refit"][f"rank {arm} {r} {k}"][0]] for arm in ARMS for r in srf.EFFECT_RESP}}

    # every point rank that differs between the two archives, all ten response models
    out["point_ranks_that_differ_between_the_archives"] = {
        f"{arm} {r}": {k: [facts["original"][f"rank {arm} {r} {k}"], facts["refit"][f"rank {arm} {r} {k}"]] for k in INPUTS if facts["original"][f"rank {arm} {r} {k}"][0] != facts["refit"][f"rank {arm} {r} {k}"][0]}
        for arm in ARMS for r in srf.EFFECT_RESP}
    out["static_frac_op_ranks_2_and_3"] = {k: {"registered_A": facts["original"][f"A static frac_op {k}"], "registered_rank": facts["original"][f"rank static frac_op {k}"], "refit_A": facts["refit"][f"A static frac_op {k}"],
                                               "refit_rank": facts["refit"][f"rank static frac_op {k}"]} for k in ("container_baseline", "cycle_exponent")}

    # 8 directions quoted in the text
    def signed(arm: str, r: str, k: str) -> float:
        p = rd(A["refit"] / f"effects_{arm}_{r}.json")["params"][k]
        return p["contrast_0_to_1"]["mean_signed"] if k == "num_discharge_hours" else p["derivative_per_range"]["mean_signed"]
    dirs = {"sigma on p05 (text: a wider spread lowers the fifth percentile)": {arm: signed(arm, "p05", "sigma_manufacturing_quality") for arm in ARMS},
            "duration on mean revenue (text: a longer duration raises both revenue responses)": {arm: signed(arm, "logR", "num_discharge_hours") for arm in ARMS},
            "duration on revenue per service year": {arm: signed(arm, "logRPSY", "num_discharge_hours") for arm in ARMS},
            "price ratio on revenue per service year, static (text: a higher ratio lowers it)": {"static": signed("static", "logRPSY", "degradation_price_ratio")},
            "six leading on rmst (text: service life falls as each increases)": {f"{arm} {k}": signed(arm, "rmst", k) for arm in ARMS for k in lead[arm]}}
    out["directions"] = {"mean_signed": dirs,
                         "holds": all(v < 0 for v in dirs["sigma on p05 (text: a wider spread lowers the fifth percentile)"].values())
                         and all(v > 0 for v in dirs["duration on mean revenue (text: a longer duration raises both revenue responses)"].values())
                         and all(v > 0 for v in dirs["duration on revenue per service year"].values())
                         and dirs["price ratio on revenue per service year, static (text: a higher ratio lowers it)"]["static"] < 0
                         and all(v < 0 for v in dirs["six leading on rmst (text: service life falls as each increases)"].values())}

    # 9 model objects saved
    nm = {col: sorted(p.name for p in (A[col] / "models").iterdir()) for col in A}
    out["model_objects"] = {"sentence": "The refit archive contains all 78 model objects: 12 final, 60 cross-validation, six noise-comparison. The registered archive contains only the 18 final and noise-comparison objects.",
                            "refit": {"n": len(nm["refit"]), "cv": sum("_cv" in n for n in nm["refit"]), "onenoise": sum("onenoise" in n for n in nm["refit"])},
                            "registered": {"n": len(nm["original"]), "cv": sum("_cv" in n for n in nm["original"]), "onenoise": sum("onenoise" in n for n in nm["original"])}}
    mo = out["model_objects"]
    mo["holds"] = mo["refit"] == {"n": 78, "cv": 60, "onenoise": 6} and mo["registered"] == {"n": 18, "cv": 0, "onenoise": 6}

    # 10 ratios of the two statistics quoted in SI S8 text
    def ratio(arm: str, r: str, k: str) -> float:
        return facts["refit"][f"A {arm} {r} {k}"] / facts["refit"][f"B {arm} {r} {k}"]
    fr = [ratio(arm, "frac_op", k) for arm in ARMS for k in INPUTS]
    six_small = {arm: sorted(INPUTS, key=lambda k: facts["refit"][f"A {arm} logRPSY {k}"])[:6] for arm in ARMS}
    ps = [ratio(arm, "logRPSY", k) for arm in ARMS for k in six_small[arm]]
    orders = {f"{arm} {r}": {"A": sorted(INPUTS, key=lambda k: -facts["refit"][f"A {arm} {r} {k}"]), "B": sorted(INPUTS, key=lambda k: -facts["refit"][f"B {arm} {r} {k}"])} for arm in ARMS for r in ("rmst", "frac_op")}
    diff_pos = {k: [i + 1 for i, (a, b) in enumerate(zip(v["A"], v["B"])) if a != b] for k, v in orders.items()}
    out["two_statistics"] = {"sentence": "rmst: same order under evolving; under static they exchange manufacturing spread and the degradation-price ratio at ranks 7 and 8. Tabulated effect is 1.05 times the posterior-mean effect for calendar and 1.8 to 2.0 for efficiency. Operating share: ratio 1.2 to 5.0, and under static prices the orders differ below the first rank. Revenue per service year: the six smallest tabulated effects are 1.0 to 2.9 times their posterior-mean values.",
                             "ranks_at_which_the_two_orders_differ": diff_pos, "calendar_ratio": {arm: ratio(arm, "rmst", "calendar_loss_scale") for arm in ARMS}, "efficiency_ratio": {arm: ratio(arm, "rmst", "eta_bol") for arm in ARMS},
                             "operating_share_ratio_min_max": [min(fr), max(fr)], "revenue_per_service_year_six_smallest_ratio_min_max": [min(ps), max(ps)]}
    ts = out["two_statistics"]
    ts["holds"] = (diff_pos["evolving rmst"] == [] and diff_pos["static rmst"] == [7, 8] and diff_pos["evolving frac_op"] == [] and diff_pos["static frac_op"] != [] and 1 not in diff_pos["static frac_op"]
                   and all(f"{v:.2f}" == "1.05" for v in ts["calendar_ratio"].values()) and f"{min(ts['efficiency_ratio'].values()):.1f}" == "1.8" and f"{max(ts['efficiency_ratio'].values()):.1f}" == "2.0"
                   and f"{min(fr):.1f}" == "1.2" and f"{max(fr):.1f}" == "5.0" and f"{min(ps):.1f}" == "1.0" and f"{max(ps):.1f}" == "2.9")

    verdicts = {k: v.get("holds") for k, v in out.items() if isinstance(v, dict) and "holds" in v}
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "archives": {k: str(v.relative_to(srf.CODES)) for k, v in A.items()},
           "verdicts": verdicts, "all_hold": all(verdicts.values()), "claims": out}
    (HERE / "SECOND_READ_TEXT_CLAIMS.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"verdicts": verdicts, "all_hold": rep["all_hold"]}, indent=1))
    show = ["registered_optimizer_records", "point_ranks_that_differ_between_the_archives", "static_frac_op_ranks_2_and_3"]
    for k in show:
        v = dict(out[k])
        v.pop("all", None)
        v.pop("sentence", None)
        print("---", k, json.dumps(v)[:1500])
    rc2 = {k: v for k, v in out["rmst_effect_changes"].items() if k not in ("all", "sentence")}
    print("--- rmst_effect_changes", json.dumps(rc2)[:2500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
