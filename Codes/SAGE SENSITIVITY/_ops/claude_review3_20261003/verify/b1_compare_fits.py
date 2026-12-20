# -*- coding: utf-8 -*-
"""Compare a new fit folder of the 6,100 kWh campaign with the REGISTERED one, from the archived records alone (no model is
loaded). Written by the reviewer on 2026-10-03 for the strict refit that was pending then.

    _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/_ops/claude_rereview_20261003/handoff/reusable/compare_fits.py" <new fit folder name>

The name is a directory under gp_6100_total_loss_20260929/fits/ (or under SENS_FITS_DIR when that variable is set, which is
only for the mock archives of control_compare_fits.py; the registered archive is always read from the campaign).
Output: out/<name>/compare_fits.json and a printed report.

What it answers
  A. Is it the same problem? For each of the 78 fit records: the same starts, the same number of rows, the same holdout
     observations and measured variances, the same noise treatment. For the archive: the same design file and row counts.
  B. What did the optimizer do? How each of the 114 starts ended (objective test, gradient test, iteration limit, evaluation
     limit, abnormal line search), the log-likelihood against the registered one for every record, the gap between the two best
     starts, hyperparameters within a relative 1e-3 of a bound, and the projected gradient: the value the fit recorded and,
     when out/<name>/gradient_check.json exists, the quantity L-BFGS-B itself tests, recomputed from the saved model.
  C. What changed downstream? Holdout error and coverage, the registered verdicts, pooled cross-validation, the tabulated
     effects (posterior expected absolute effect), the effects of the posterior mean, and the ranks.
  D. The seven predictions of REFIT_PLAN_DRAFT.md, each as held or failed, computed here and NOT copied from the fit report.

A stopping message is not evidence of a good optimum. Read B before C. control_compare_fits.py proves on mock archives that
each planted defect is reported and that a clean archive is reported clean.
"""
import collections
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SENS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))   # third review: this copy lives in claude_review3_20261003/verify and writes only there
REG_DIR = os.path.join(SENS, "gp_6100_total_loss_20260929", "fits")
REG = "first_block_20261003_094347"
RESP = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
ARMS = ("static", "evolving")
CRIT = {"rmst": 0.15, "sd": 0.25, "p05": 0.25, "logR": 0.15, "frac_op": 0.25, "logRPSY": 0.15}
BOUNDS = np.array([[1e-3, 100.0]] + [[0.02, 10.0]] * 10 + [[1e-6, 1.0]])
NAMES = ["signal", "container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope",
         "sigma_manufacturing_quality", "degradation_price_ratio", "eta_bol", "noise"]
LEAD4 = ["calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio"]
PLAN_STOPPING = {"ftol": 1e-12, "gtol": 1e-7, "maxiter": 1000}


def record_names():
    out = []
    for arm in ARMS:
        for r in RESP:
            kinds = ["final"] + (["final_onenoise"] if r in ("rmst", "sd", "p05") else []) + [f"cv{k}" for k in range(5)]
            out += [(arm, r, kind) for kind in kinds]
    return out


def load(directory, folder, name):
    p = os.path.join(directory, folder, name)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def ending(a):
    """How one optimizer start ended, from its message; the iteration limit also from the count."""
    m = str(a.get("message", "")).upper()
    maxiter = (a.get("stopping") or {}).get("maxiter", a.get("maxiter"))
    if "ABNORMAL" in m:
        return "abnormal line search"
    if "EVALUATIONS" in m:
        return "evaluation limit"
    if "ITERATIONS" in m or (maxiter is not None and a["nit"] >= maxiter):
        return "iteration limit"
    if "PROJECTED GRADIENT" in m:
        return "gradient test met"
    if "REDUCTION OF F" in m:
        return "objective test met"
    return "other"


def at_bound(h, rel=1e-3):
    out = []
    for nm, val, (lo, hi) in zip(NAMES, h, BOUNDS):
        if abs(val - hi) <= rel * hi:
            out.append(nm + ":upper")
        elif abs(val - lo) <= rel * lo:
            out.append(nm + ":lower")
    return out


def scipy_projected_gradient(h, g):
    """The quantity L-BFGS-B tests against gtol: a gradient component is limited by the distance to the bound it points at."""
    h, g = np.asarray(h, float), np.asarray(g, float)
    pg = np.where(g < 0, np.maximum(h - BOUNDS[:, 1], g), np.minimum(h - BOUNDS[:, 0], g))
    return float(np.max(np.abs(pg)))


def pooled_cv(directory, folder, key):
    """Every training row is held out exactly once across the five folds; error and predictive coverage over all of them."""
    ms, ss, ys, vs, nv = [], [], [], [], []
    for k in range(5):
        c = load(directory, folder, f"fit_{key}_cv{k}.json")
        if c is None:
            return None
        hp = c["held_pred"]
        ms += hp["m"]; ss += hp["s"]; ys += hp["y"]
        nv += [hp["noise_var"]] * len(hp["m"])
        vs += (hp["v"] if hp["v"] is not None else [0.0] * len(hp["m"]))
    ms, ss, ys, vs, nv = (np.asarray(a, float) for a in (ms, ss, ys, vs, nv))
    pred_sd = np.sqrt(ss ** 2 + nv + vs)
    rmse, sd = float(np.sqrt(np.mean((ms - ys) ** 2))), float(np.std(ys, ddof=1))
    return {"n": int(len(ms)), "pooled_rmse_over_sd": rmse / sd, "pooled_coverage": float(np.mean(np.abs(ms - ys) <= 1.959964 * pred_sd))}


def compare(new, new_dir=None, verbose=True):
    new_dir = new_dir or os.environ.get("SENS_FITS_DIR", REG_DIR)
    outdir = os.path.join(HERE, "out", new)
    os.makedirs(outdir, exist_ok=True)
    res = {"registered": REG, "new": new, "new_directory": new_dir, "archive": {}, "records": {}, "models": {}, "cross_validation": {}, "effects": {}, "predictions": {}}
    say = print if verbose else (lambda *a, **k: None)

    # ------------------------------------------------------------------ A. the archive
    sa, sb = load(REG_DIR, REG, "SUMMARY.json"), load(new_dir, new, "SUMMARY.json")
    if sb is None:
        raise SystemExit(f"no SUMMARY.json in {os.path.join(new_dir, new)}: the fit has not finished, or the name is wrong")
    stop_b = sb.get("stopping")
    res["archive"] = {"same_design_sha256": sa["design_sha256"] == sb["design_sha256"], "same_row_counts": sa["rows"] == sb["rows"], "rows_new": sb["rows"],
                      "label_new": sb.get("label"), "tag_new": sb.get("tag"), "machine_new": sb.get("machine"), "written_new": sb.get("written"), "stopping_new": stop_b,
                      "stopping_equals_plan": bool(stop_b is not None and all(k in stop_b and float(stop_b[k]) == float(val) for k, val in PLAN_STOPPING.items())),
                      "decision_text_new": (sb.get("expansion_rule") or {}).get("decision"), "has_registered_predictions_block": "predictions" in sb}

    # ------------------------------------------------------------------ A and B. every record
    endings = collections.Counter()
    endings_by_kind = {"final": collections.Counter(), "final_onenoise": collections.Counter(), "cv": collections.Counter()}
    stoppings = collections.Counter()
    n_starts = 0
    missing, not_same, lower = [], [], []
    for arm, r, kind in record_names():
        key = f"{arm}_{r}_{kind}"
        a, b = load(REG_DIR, REG, f"fit_{key}.json"), load(new_dir, new, f"fit_{key}.json")
        if b is None:
            missing.append(key)
            continue
        same = {"same_n_rows": a["n_rows"] == b["n_rows"],
                "same_starts": len(a["attempts"]) == len(b["attempts"]) and all(x["start"] == y["start"] for x, y in zip(a["attempts"], b["attempts"])),
                "same_holdout_observations": a["held_pred"]["y"] == b["held_pred"]["y"], "same_holdout_measured_variances": a["held_pred"]["v"] == b["held_pred"]["v"],
                "same_noise_treatment": (a["noise_model"], a["noise_floor"], a["per_row_noise_variance_rms"]) == (b["noise_model"], b["noise_floor"], b["per_row_noise_variance_rms"])}
        if not all(same.values()):
            not_same.append({"record": key, "differs_in": [k for k, val in same.items() if not val]})
        ends = [ending(x) for x in b["attempts"]]
        kclass = "cv" if kind.startswith("cv") else kind
        for e, x in zip(ends, b["attempts"]):
            endings[e] += 1
            endings_by_kind[kclass][e] += 1
            stoppings[json.dumps(x.get("stopping") or {"tol": x.get("tol"), "maxiter": x.get("maxiter")}, sort_keys=True)] += 1
            n_starts += 1
        gain = b["objective_loglik"] - a["objective_loglik"]
        if gain < -0.01:
            lower.append({"record": key, "loglik_gain": gain})
        res["records"][key] = dict(same, loglik_registered=a["objective_loglik"], loglik_new=b["objective_loglik"], loglik_gain=gain, kept_nit_registered=a["kept_nit"], kept_nit_new=b["kept_nit"],
                                   endings_new=ends, kept_ending_new=ending(b["attempts"][b["kept_attempt"]]), holdout_error_registered=a["held"]["rmse_over_sd"],
                                   holdout_error_new=b["held"]["rmse_over_sd"], holdout_coverage_registered=a["held"]["picp95_predictive"], holdout_coverage_new=b["held"]["picp95_predictive"],
                                   meets_registered=a["held"]["meets"], meets_new=b["held"]["meets"])
    res["archive"].update({"records_expected": len(record_names()), "records_missing_in_new": missing, "records_not_the_same_problem": not_same, "records_with_lower_loglik_than_registered": lower,
                           "starts_counted": n_starts, "endings_of_all_starts": dict(endings), "endings_by_kind": {k: dict(val) for k, val in endings_by_kind.items()},
                           "stopping_settings_found_on_attempts": dict(stoppings)})

    # ------------------------------------------------------------------ B and C. the 12 final models and the 6 one-constant fits
    gch = os.path.join(outdir, "gradient_check.json")
    gch = json.load(io.open(gch, encoding="utf-8")) if os.path.exists(gch) else None
    for arm in ARMS:
        for r in RESP:
            for kind in ["final"] + (["final_onenoise"] if r in ("rmst", "sd", "p05") else []):
                key = f"{arm}_{r}_{kind}"
                a, b = load(REG_DIR, REG, f"fit_{key}.json"), load(new_dir, new, f"fit_{key}.json")
                if b is None:
                    continue
                ha, hb = np.asarray(a["hyperparameters"], float), np.asarray(b["hyperparameters"], float)
                la, lb = sorted(x["objective_loglik"] for x in a["attempts"]), sorted(x["objective_loglik"] for x in b["attempts"])
                kept = b["attempts"][b["kept_attempt"]]
                m = {"gap_two_best_starts_registered": la[-1] - la[-2], "gap_two_best_starts_new": lb[-1] - lb[-2], "starts_within_one_unit_of_best_new": int(sum(1 for x in lb if lb[-1] - x <= 1.0)),
                     "loglik_of_starts_new": [x["objective_loglik"] for x in b["attempts"]], "nit_of_starts_new": [x["nit"] for x in b["attempts"]],
                     "recorded_projected_gradient_kept_new": kept.get("projected_gradient_max_abs"), "at_bound_registered": at_bound(ha), "at_bound_new": at_bound(hb),
                     "signal_registered": float(ha[0]), "signal_new": float(hb[0]), "noise_registered": float(ha[-1]), "noise_new": float(hb[-1]),
                     "length_scales_new": hb[1:11].tolist(), "all_length_scales_equal_new": bool(len({f"{x:.3g}" for x in hb[1:11]}) == 1)}
                if gch is not None and kind == "final" and f"{arm}_{r}" in gch:
                    m["scipy_definition_projected_gradient_kept_new"] = scipy_projected_gradient(kept["end"], gch[f"{arm}_{r}"]["end"]["analytic"])
                res["models"][key] = m
            key = f"{arm}_{r}"
            ca, cb = pooled_cv(REG_DIR, REG, key), pooled_cv(new_dir, new, key)
            if ca and cb:
                res["cross_validation"][key] = {"criterion": CRIT[r], "pooled_error_registered": ca["pooled_rmse_over_sd"], "pooled_error_new": cb["pooled_rmse_over_sd"],
                                                "pooled_coverage_registered": ca["pooled_coverage"], "pooled_coverage_new": cb["pooled_coverage"],
                                                "meets_error_criterion_registered": bool(ca["pooled_rmse_over_sd"] < CRIT[r]), "meets_error_criterion_new": bool(cb["pooled_rmse_over_sd"] < CRIT[r])}
            ra, rb = load(REG_DIR, REG, f"ranks_marcus_{key}.json"), load(new_dir, new, f"ranks_marcus_{key}.json")
            ea, eb = load(REG_DIR, REG, f"effects_{key}.json"), load(new_dir, new, f"effects_{key}.json")
            if ra and rb:
                pa, pb = {p["name"]: p for p in ra["parameters"]}, {p["name"]: p for p in rb["parameters"]}
                res["effects"][key] = {}
                for nm in pa:
                    e = {"effect_registered": pa[nm]["posterior_expected_absolute_effect"], "effect_new": pb[nm]["posterior_expected_absolute_effect"],
                         "ratio_new_over_registered": pb[nm]["posterior_expected_absolute_effect"] / pa[nm]["posterior_expected_absolute_effect"],
                         "rank_registered": pa[nm]["point_rank"], "rank_new": pb[nm]["point_rank"], "interval_registered": pa[nm]["rank_interval"], "interval_new": pb[nm]["rank_interval"]}
                    if ea and eb:
                        e["mean_effect_registered"] = ea["params"][nm]["ranking_stat_mean_abs_per_range"]
                        e["mean_effect_new"] = eb["params"][nm]["ranking_stat_mean_abs_per_range"]
                        e["tabulated_over_mean_effect_new"] = e["effect_new"] / e["mean_effect_new"] if e["mean_effect_new"] else None
                    res["effects"][key][nm] = e

    # ------------------------------------------------------------------ D. the seven predictions of the refit plan
    R, M, P = res["records"], res["models"], res["predictions"]
    finals = [f"{arm}_{r}_final" for arm in ARMS for r in RESP]
    have = [k for k in finals if k in R]
    P["P-REFIT-1"] = {"statement": "each of the 12 final models keeps a log-likelihood at least the registered one less 0.01",
                      "held": bool(len(have) == 12 and all(R[k]["loglik_gain"] >= -0.01 for k in have)), "smallest_gain": min((R[k]["loglik_gain"] for k in have), default=None)}
    P["P-REFIT-2"] = {"statement": "both restricted-mean-life models still meet the registered criterion",
                      "held": bool(all(f"{arm}_rmst_final" in R and R[f"{arm}_rmst_final"]["meets_new"] for arm in ARMS))}
    own, top = [], []
    for arm in ARMS:
        e = res["effects"].get(f"{arm}_rmst")
        if e:
            own.append(all(e[c]["rank_new"] == e[c]["rank_registered"] for c in LEAD4))
            top.append(sorted(e[c]["rank_new"] for c in LEAD4) == [1.0, 2.0, 3.0, 4.0])
    P["P-REFIT-3"] = {"statement": "the four leading coordinates for restricted mean life keep ranks 1 to 4 in both arms",
                      "held_if_each_keeps_its_own_rank": bool(len(own) == 2 and all(own)), "held_if_the_four_stay_the_top_four_in_any_order": bool(len(top) == 2 and all(top)),
                      "held": bool(len(own) == 2 and all(own)),
                      "note": "the wording allows two readings; 'held' is the stricter one. If the two differ, ask the author of the prediction which was meant before scoring it."}
    sig = {f"{arm}_{r}": M[f"{arm}_{r}_final"]["signal_new"] for arm in ARMS for r in ("rmst", "p05") if f"{arm}_{r}_final" in M}
    P["P-REFIT-4"] = {"statement": "the signal variance of the four rmst and p05 final models ends below 99", "held": bool(len(sig) == 4 and all(val < 99 for val in sig.values())), "signal_variances": sig}
    e5 = R.get("static_logRPSY_final", {}).get("holdout_error_new")
    P["P-REFIT-5"] = {"statement": "the static logRPSY holdout error falls below 0.10", "held": bool(e5 is not None and e5 < 0.10), "holdout_error": e5}
    e6 = {arm: R.get(f"{arm}_sd_final", {}).get("holdout_error_new") for arm in ARMS}
    P["P-REFIT-6"] = {"statement": "the SD of life still fails its 0.25 criterion in both arms", "held": bool(all(val is not None and val >= 0.25 for val in e6.values())), "holdout_errors": e6}
    P["P-REFIT-7"] = {"statement": "at most 10 of the 114 optimizer starts reach the iteration limit", "held": bool(n_starts == 114 and endings.get("iteration limit", 0) <= 10),
                      "starts_at_iteration_limit": endings.get("iteration limit", 0), "starts_counted": n_starts,
                      "other_searches_that_did_not_meet_a_convergence_test": {k: val for k, val in endings.items() if k not in ("objective test met", "gradient test met", "iteration limit")}}
    io.open(os.path.join(outdir, "compare_fits.json"), "w", encoding="utf-8").write(json.dumps(res, indent=1))

    # ------------------------------------------------------------------ report
    A = res["archive"]
    say(f"registered {REG}  vs  new {new}   ({new_dir})")
    say(f"A. archive: label {A['label_new']} tag {A['tag_new']} machine {A['machine_new']} written {A['written_new']}")
    say(f"   same design file {A['same_design_sha256']} | same row counts {A['same_row_counts']} | stopping {A['stopping_new']} | equals the plan (ftol 1e-12, gtol 1e-7, maxiter 1000): {A['stopping_equals_plan']}")
    say(f"   records: {len(R)} of {A['records_expected']} present; missing {missing if missing else 'none'}")
    say(f"   records that are NOT the same problem as registered: {not_same if not_same else 'none'}")
    say(f"   stopping settings found on the {n_starts} starts: {dict(stoppings)}")
    say(f"B. how the {n_starts} starts ended: {dict(endings)}")
    for k, val in endings_by_kind.items():
        say(f"     {k:15s} {dict(val)}")
    say(f"   records with a log-likelihood more than 0.01 BELOW the registered one: {lower if lower else 'none'}")
    say(f"   {'final model':24s} {'loglik gain':>11s} {'nit':>9s} {'gap of two best':>19s} {'in 1':>4s} {'pg rec.':>9s} {'pg scipy':>9s} {'kept start ended':>20s}  at bound (new)")
    for key in [k for k in M]:
        m, rec = M[key], R[key]
        pg, pgs = m.get("recorded_projected_gradient_kept_new"), m.get("scipy_definition_projected_gradient_kept_new")
        say(f"   {key:24s} {rec['loglik_gain']:11.3f} {rec['kept_nit_registered']:4d}>{rec['kept_nit_new']:<4d} {m['gap_two_best_starts_registered']:8.2f}>{m['gap_two_best_starts_new']:<10.3g} "
            f"{m['starts_within_one_unit_of_best_new']:4d} {(f'{pg:9.2g}' if pg is not None else '        -')} {(f'{pgs:9.2g}' if pgs is not None else '        -')} {rec['kept_ending_new']:>20s}  {m['at_bound_new']}")
    say(f"C. {'final model':24s} {'holdout error':>17s} {'coverage':>13s} {'meets':>7s} | {'pooled CV error':>17s} {'criterion':>9s} {'meets':>7s}")
    for key in [k for k in M]:
        rec = R[key]
        cv = res["cross_validation"].get(key.replace("_final", "")) if key.endswith("_final") else None
        tail = (f" | {cv['pooled_error_registered']:8.4f}>{cv['pooled_error_new']:<8.4f} {cv['criterion']:9.2f} {str(cv['meets_error_criterion_registered'])[0]}>{str(cv['meets_error_criterion_new'])[0]}" if cv else "")
        say(f"   {key:24s} {rec['holdout_error_registered']:8.4f}>{rec['holdout_error_new']:<8.4f} {rec['holdout_coverage_registered']:6.3f}>{rec['holdout_coverage_new']:<6.3f} "
            f"{str(rec['meets_registered'])[0]}>{str(rec['meets_new'])[0]}    {tail}")
    for key, e in res["effects"].items():
        ch = {nm[:14]: f"{val['rank_registered']:g}>{val['rank_new']:g}" for nm, val in e.items() if val["rank_registered"] != val["rank_new"]}
        big = {nm[:14]: round(val["ratio_new_over_registered"], 2) for nm, val in e.items() if abs(val["ratio_new_over_registered"] - 1) > 0.05}
        say(f"   effects {key:17s} ranks changed: {ch if ch else 'none'} | tabulated effect changed by more than 5% (new/registered): {big if big else 'none'}")
    say("D. predictions of the refit plan, scored here from the records")
    for k, val in P.items():
        extra = {kk: vv for kk, vv in val.items() if kk not in ("statement", "held", "note")}
        say(f"   {'HELD  ' if val['held'] else 'FAILED'} {k}: {val['statement']} | {extra}")
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    compare(sys.argv[1] if len(sys.argv) > 1 else REG)
