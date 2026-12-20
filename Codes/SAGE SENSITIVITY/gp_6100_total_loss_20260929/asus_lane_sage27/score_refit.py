# -*- coding: utf-8 -*-
"""Score the strict refit of the first block against the registered fit: P-REFIT-1 to 7 of REFIT_PLAN.md, each held or failed.

Written by Sage 27 (the Asus lane) on STEVE_ASUS, 2026-10-03 at 17:23, WHILE THE REFIT WAS STILL RUNNING. The last log read before
writing showed nine cross-validation fits and no final model; by 17:23 sixteen fits were logged, one of them a final model (static rmst,
17:20:32), which this session had not read. So every reading rule below was fixed before this session had read any final-model result
of the refit, not before one existed. It reads saved files only: the registered archive
fits/first_block_20261003_094347 and the refit archive named by --refit. It fits nothing and changes neither archive.

Reading rules, fixed here before the results:
  P-REFIT-1  held when, for each of the 12 final models (treatment one for rmst, sd, p05; one learned constant for the others), the
             refit's kept log-likelihood is at least the registered one less 0.01.
  P-REFIT-2  held when both restricted-mean-life final models have holdout RMSE/SD below 0.15 and predictive coverage in 0.85 to 0.99.
  P-REFIT-3  held when, in both arms, the four named coordinates occupy point ranks 1 to 4 for restricted mean life (ranks by the
             posterior expected absolute effect, Marcus's rule, as SUMMARY.json stores them). Whether the ORDER among the four is the
             registered order is reported beside it as a separate fact and does not decide the prediction.
  P-REFIT-4  held when the signal variance (hyperparameter 0) of the four rmst and p05 final models is below 99.
  P-REFIT-5  held when the static logRPSY final model's holdout RMSE/SD is below 0.10.
  P-REFIT-6  held when the sd final model's holdout RMSE/SD is at least 0.25 in both arms.
  P-REFIT-7  held when at most 10 optimizer starts, over all fit records of the refit, ran to the iteration limit (nit >= maxiter).
Control (--self-control): the registered archive scored against itself. P-REFIT-1 must hold with every difference zero; P-REFIT-4 and
P-REFIT-5 must FAIL (the registered signal variances are at the bound and the registered static logRPSY error is 0.117), which shows
that this scorer can report a failure.

Also reported, as FROM-DELL17-821 and 822 ask: per final model the gap between the best and second-best start, the number of starts
within one unit of the best, the kept start's largest projected gradient, hyperparameters at a bound, starts that ran to the limit or
ended without success; the three starts' end log-likelihoods of the static logRPSY model; the ranks and effects of both archives.
A small projected gradient and agreeing starts are evidence of a local optimum, not proof of the global one.

Run from Codes:
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/score_refit.py" --refit <folder name> [--register]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
FITS = CAMPAIGN / "fits"
REGISTERED = "first_block_20261003_094347"
WRITER = "sage27-asus-1003"
ARMS = ("static", "evolving")
RESPS = ("rmst", "sd", "p05", "logR", "frac_op", "logRPSY")
LEADING = ["calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio"]
SIGNAL_BOUND_TEST = 99.0


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found above " + str(start))


CODES = find_root(HERE)


def rel(p: Path) -> str:
    return str(p.relative_to(CODES)).replace("\\", "/")


def load_archive(name: str) -> dict:
    arch = FITS / name
    sj = arch / "SUMMARY.json"
    if not sj.exists():
        raise SystemExit(f"REFUSING: {rel(sj)} does not exist; the fit is not complete")
    fits = {}
    for f in sorted(arch.glob("fit_*.json")):
        fits[f.stem[len("fit_"):]] = json.loads(f.read_text(encoding="utf-8"))
    return {"name": name, "path": arch, "summary": json.loads(sj.read_text(encoding="utf-8")), "fits": fits,
            "summary_sha256": hashlib.sha256(sj.read_bytes()).hexdigest()}


def attempt_limit(a: dict) -> bool:
    if "hit_iteration_limit" in a:
        return bool(a["hit_iteration_limit"])
    mx = a.get("maxiter", (a.get("stopping") or {}).get("maxiter"))
    return int(a["nit"]) >= int(mx)


def ranks_of(summary: dict, key: str) -> dict:
    return {q[0]: {"expected_abs_effect": float(q[1]), "rank": int(q[2]), "rank_interval": q[3]} for q in summary["ranks"][key]}


def score(reg: dict, ref: dict) -> dict:
    out: dict = {"registered": reg["name"], "refit": ref["name"], "registered_summary_sha256": reg["summary_sha256"],
                 "refit_summary_sha256": ref["summary_sha256"], "refit_stopping": ref["summary"].get("stopping"),
                 "registered_stopping": reg["summary"].get("stopping"), "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(),
                 "scorer": rel(Path(__file__).resolve())}
    finals = {}
    for arm in ARMS:
        for resp in RESPS:
            k = f"{arm}_{resp}_final"
            a, b = reg["fits"][k], ref["fits"][k]
            atts = b["attempts"]
            lls = sorted((float(x["objective_loglik"]) for x in atts), reverse=True)
            kept = atts[int(b["kept_attempt"])]
            finals[k] = {
                "loglik_registered": float(a["objective_loglik"]), "loglik_refit": float(b["objective_loglik"]),
                "loglik_gain": float(b["objective_loglik"]) - float(a["objective_loglik"]),
                "holdout_rmse_over_sd_registered": a["held"]["rmse_over_sd"], "holdout_rmse_over_sd_refit": b["held"]["rmse_over_sd"],
                "predictive_coverage_registered": a["held"]["picp95_predictive"], "predictive_coverage_refit": b["held"]["picp95_predictive"],
                "criterion_rmse_over_sd": b["held"]["criterion_rmse_over_sd"], "meets_registered": a["held"]["meets"], "meets_refit": b["held"]["meets"],
                "signal_variance_registered": float(a["hyperparameters"][0]), "signal_variance_refit": float(b["hyperparameters"][0]),
                "noise_variance_registered": float(a["hyperparameters"][-1]), "noise_variance_refit": float(b["hyperparameters"][-1]),
                "length_scales_refit": [float(x) for x in b["hyperparameters"][1:-1]],
                "length_scales_registered": [float(x) for x in a["hyperparameters"][1:-1]],
                "starts_end_loglik_refit": [float(x["objective_loglik"]) for x in atts],
                "starts_end_loglik_registered": [float(x["objective_loglik"]) for x in a["attempts"]],
                "starts_nit_refit": [int(x["nit"]) for x in atts], "starts_success_refit": [bool(x["success"]) for x in atts],
                "starts_message_refit": [str(x["message"]) for x in atts],
                "starts_hit_limit_refit": [attempt_limit(x) for x in atts],
                "starts_projected_gradient_max_abs_refit": [x.get("projected_gradient_max_abs") for x in atts],
                "best_minus_second_start_loglik_refit": (lls[0] - lls[1]) if len(lls) > 1 else None,
                "starts_within_1_loglik_of_best_refit": int(sum(1 for v in lls if lls[0] - v <= 1.0)),
                "kept_attempt_refit": int(b["kept_attempt"]), "kept_attempt_registered": int(a["kept_attempt"]),
                "kept_projected_gradient_max_abs_refit": kept.get("projected_gradient_max_abs"),
                "kept_at_bound_refit": b.get("kept_at_bound"), "kept_at_bound_rel_tol": kept.get("at_bound_rel_tol"),
                "kept_min_relative_distance_to_bound_refit": (min(kept["relative_distance_to_nearer_bound"]) if kept.get("relative_distance_to_nearer_bound") else None),
            }
    out["final_models"] = finals
    onenoise = {}
    for arm in ARMS:
        for resp in ("rmst", "sd", "p05"):
            k = f"{arm}_{resp}_final_onenoise"
            a, b = reg["fits"][k], ref["fits"][k]
            onenoise[k] = {"loglik_registered": float(a["objective_loglik"]), "loglik_refit": float(b["objective_loglik"]),
                           "holdout_rmse_over_sd_registered": a["held"]["rmse_over_sd"], "holdout_rmse_over_sd_refit": b["held"]["rmse_over_sd"],
                           "predictive_coverage_registered": a["held"]["picp95_predictive"], "predictive_coverage_refit": b["held"]["picp95_predictive"],
                           "meets_registered": a["held"]["meets"], "meets_refit": b["held"]["meets"]}
    out["one_constant_comparison_models"] = onenoise

    # every optimizer start of the refit
    all_att = [(k, x) for k, r in ref["fits"].items() for x in r["attempts"]]
    lim = [(k, int(x["attempt"]), int(x["nit"])) for k, x in all_att if attempt_limit(x)]
    unsuccessful = [(k, int(x["attempt"]), str(x["message"])) for k, x in all_att if not x["success"]]
    pg = [x.get("projected_gradient_max_abs") for _, x in all_att if x.get("projected_gradient_max_abs") is not None]
    out["optimizer_starts"] = {"fit_records": len(ref["fits"]), "starts": len(all_att), "starts_at_iteration_limit": len(lim), "at_limit": lim,
                               "starts_without_success": len(unsuccessful), "without_success": unsuccessful,
                               "messages": dict(Counter(str(x["message"]) for _, x in all_att)),
                               "nit_max": max(int(x["nit"]) for _, x in all_att), "nit_median": sorted(int(x["nit"]) for _, x in all_att)[len(all_att) // 2],
                               "projected_gradient_max_abs_largest_over_starts": (max(pg) if pg else None),
                               "seconds_sum_over_starts": float(sum(float(x.get("seconds", 0.0)) for _, x in all_att))}
    cv = {}
    for arm in ARMS:
        for resp in RESPS:
            vals = [(ref["fits"][f"{arm}_{resp}_cv{k}"]["held"]["rmse_over_sd"], reg["fits"][f"{arm}_{resp}_cv{k}"]["held"]["rmse_over_sd"]) for k in range(5)
                    if f"{arm}_{resp}_cv{k}" in ref["fits"] and f"{arm}_{resp}_cv{k}" in reg["fits"]]
            cv[f"{arm}_{resp}"] = {"fold_rmse_over_sd_refit": [v[0] for v in vals], "fold_rmse_over_sd_registered": [v[1] for v in vals]}
    out["cv_folds"] = cv

    ranks = {}
    for arm in ARMS:
        for resp in RESPS:
            k = f"{arm}_{resp}"
            a, b = ranks_of(reg["summary"], k), ranks_of(ref["summary"], k)
            ranks[k] = {nm: {"rank_registered": a[nm]["rank"], "rank_refit": b[nm]["rank"], "effect_registered": a[nm]["expected_abs_effect"],
                             "effect_refit": b[nm]["expected_abs_effect"], "effect_ratio_refit_over_registered": (b[nm]["expected_abs_effect"] / a[nm]["expected_abs_effect"]
                                                                                                                    if a[nm]["expected_abs_effect"] else None),
                             "rank_interval_refit": b[nm]["rank_interval"], "rank_interval_registered": a[nm]["rank_interval"]} for nm in a}
    out["ranks"] = ranks
    out["posterior_mean_statistic_ranking_refit"] = {k: v for k, v in ref["summary"].get("effects", {}).items()}

    # the seven predictions
    P: dict = {}
    d1 = {k: v["loglik_gain"] for k, v in finals.items()}
    P["P-REFIT-1"] = {"statement": "for each of the 12 final models the refit's kept log-likelihood is at least the registered one less 0.01",
                      "loglik_gain_by_model": d1, "smallest_gain": min(d1.values()), "held": all(v >= -0.01 for v in d1.values())}
    r2 = {arm: finals[f"{arm}_rmst_final"] for arm in ARMS}
    P["P-REFIT-2"] = {"statement": "both restricted-mean-life models meet the registered criterion (holdout RMSE/SD below 0.15, predictive coverage 0.85 to 0.99)",
                      "rmse_over_sd": {arm: r2[arm]["holdout_rmse_over_sd_refit"] for arm in ARMS}, "predictive_coverage": {arm: r2[arm]["predictive_coverage_refit"] for arm in ARMS},
                      "held": all(r2[arm]["holdout_rmse_over_sd_refit"] < 0.15 and 0.85 <= r2[arm]["predictive_coverage_refit"] <= 0.99 for arm in ARMS)}
    top = {arm: sorted((nm for nm, v in ranks[f"{arm}_rmst"].items() if v["rank_refit"] <= 4), key=lambda nm: ranks[f"{arm}_rmst"][nm]["rank_refit"]) for arm in ARMS}
    top_reg = {arm: sorted((nm for nm, v in ranks[f"{arm}_rmst"].items() if v["rank_registered"] <= 4), key=lambda nm: ranks[f"{arm}_rmst"][nm]["rank_registered"]) for arm in ARMS}
    P["P-REFIT-3"] = {"statement": "the four leading coordinates for restricted mean life (calendar_loss_scale, container_baseline, cycle_exponent, cycle_anchor_ratio) keep ranks 1 to 4 in both arms",
                      "ranks_1_to_4_refit": top, "ranks_1_to_4_registered": top_reg, "held": all(set(top[arm]) == set(LEADING) and len(top[arm]) == 4 for arm in ARMS),
                      "order_among_the_four_unchanged (a separate fact; does not decide the prediction)": all(top[arm] == top_reg[arm] for arm in ARMS)}
    sv = {f"{arm}_{resp}": finals[f"{arm}_{resp}_final"]["signal_variance_refit"] for arm in ARMS for resp in ("rmst", "p05")}
    P["P-REFIT-4"] = {"statement": "the signal variance of all four rmst and p05 final models ends below 99, off the upper bound of 100",
                      "signal_variance": sv, "held": all(v < SIGNAL_BOUND_TEST for v in sv.values())}
    v5 = finals["static_logRPSY_final"]["holdout_rmse_over_sd_refit"]
    P["P-REFIT-5"] = {"statement": "the static logRPSY holdout RMSE/SD falls below 0.10", "rmse_over_sd": v5,
                      "registered": finals["static_logRPSY_final"]["holdout_rmse_over_sd_registered"], "held": v5 < 0.10}
    v6 = {arm: finals[f"{arm}_sd_final"]["holdout_rmse_over_sd_refit"] for arm in ARMS}
    P["P-REFIT-6"] = {"statement": "the SD of life still fails its 0.25 criterion in both arms", "rmse_over_sd": v6,
                      "meets_flag": {arm: finals[f"{arm}_sd_final"]["meets_refit"] for arm in ARMS}, "held": all(v >= 0.25 for v in v6.values())}
    P["P-REFIT-7"] = {"statement": "at most 10 of the 114 optimizer starts reach the 1,000-iteration limit",
                      "starts": len(all_att), "starts_at_iteration_limit": len(lim), "held": len(lim) <= 10}
    out["predictions"] = P
    out["held"] = [k for k, v in P.items() if v["held"]]
    out["failed"] = [k for k, v in P.items() if not v["held"]]
    out["static_logRPSY_three_starts_end_loglik_refit"] = finals["static_logRPSY_final"]["starts_end_loglik_refit"]
    return out


def registry_rows(s: dict, refit_name: str, out_file: Path) -> list[dict]:
    cond = ("STEVE_ASUS; strict refit (L-BFGS-B ftol 1e-12, gtol 1e-7, maxiter 1000) of the first block of the 6,100 kWh GP sensitivity campaign: "
            "same 600 training and 60 holdout fleets per arm, responses, kernel, noise treatment, bounds, three starts and seeds as the registered fit "
            f"{REGISTERED}; archive fits/{refit_name}; design 20aa90609931d234")
    outline = "not a manuscript number of the Asus lane: post hoc remediation record of the sensitivity campaign (ticket 86); the registered fit and its decision stand"
    rows: list[dict] = []
    seen: set[str] = set()

    def row(i: str, v, u: str, defn: str, note: str) -> None:
        if i in seen:
            raise RuntimeError("duplicate id " + i)
        seen.add(i)
        rows.append({"id": i, "value": repr(float(v)) if isinstance(v, float) else str(v), "units": u, "definition": defn, "operating_condition": cond,
                     "outline_location": outline, "provenance_class": "computed_here", "computing_script": rel(Path(__file__).resolve()),
                     "output_file": rel(out_file), "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                     "date_computed": time.strftime("%Y-%m-%d"), "note": note + " Written by Sage 27 on STEVE_ASUS."})

    names = {"rmst": "restricted mean service life to 25 years", "sd": "SD of the capped life", "p05": "fifth percentile of the capped life",
             "logR": "log mean revenue", "frac_op": "share of modules operating at 25 years", "logRPSY": "log revenue per service year"}
    for k, v in s["final_models"].items():
        arm, resp = k.split("_")[0], "_".join(k.split("_")[1:-1])
        what = f"final model of {names[resp]}, {arm} arm"
        row(f"gp6100_refit_{arm}_{resp}_loglik_20261003", v["loglik_refit"], "log-likelihood units",
            f"Kept (largest over three starts) log marginal likelihood of the strict refit's {what}", f"Registered fit: {v['loglik_registered']!r}.")
        row(f"gp6100_refit_{arm}_{resp}_loglik_gain_20261003", v["loglik_gain"], "log-likelihood units",
            f"Kept log marginal likelihood of the strict refit minus that of the registered fit, {what}", "Same starts followed further under the strict stopping rule.")
        row(f"gp6100_refit_{arm}_{resp}_holdout_rmse_over_sd_20261003", float(v["holdout_rmse_over_sd_refit"]), "dimensionless",
            f"Holdout RMSE of the posterior mean over the SD of the 60 holdout responses, on the modelled scale, strict refit, {what}",
            f"Registered fit: {v['holdout_rmse_over_sd_registered']!r}; criterion below {v['criterion_rmse_over_sd']}.")
        row(f"gp6100_refit_{arm}_{resp}_predictive_coverage_20261003", float(v["predictive_coverage_refit"]), "fraction",
            f"Share of the 60 holdout responses inside the 95 percent predictive interval, strict refit, {what}",
            f"Registered fit: {v['predictive_coverage_registered']!r}; registered band 0.85 to 0.99.")
        row(f"gp6100_refit_{arm}_{resp}_signal_variance_20261003", v["signal_variance_refit"], "modelled-scale units squared",
            f"Fitted signal variance (hyperparameter 0, bounds 0.001 to 100) of the strict refit's {what}", f"Registered fit: {v['signal_variance_registered']!r}.")
        if v["best_minus_second_start_loglik_refit"] is not None:
            row(f"gp6100_refit_{arm}_{resp}_best_minus_second_start_20261003", float(v["best_minus_second_start_loglik_refit"]), "log-likelihood units",
                f"Gap between the best and the second-best of the three optimizer starts' end log-likelihoods, strict refit, {what}",
                f"Starts within one unit of the best: {v['starts_within_1_loglik_of_best_refit']} of 3. Agreement of starts is evidence of a local optimum, not proof of the global one.")
        if v["kept_projected_gradient_max_abs_refit"] is not None:
            row(f"gp6100_refit_{arm}_{resp}_kept_projected_gradient_20261003", float(v["kept_projected_gradient_max_abs_refit"]), "log-likelihood units per unit hyperparameter",
                f"Largest absolute component of the projected gradient of the negative log-likelihood at the kept end point, strict refit, {what}",
                "A component at a bound that points out of the box is zeroed. Hyperparameters within 0.1 percent of a bound: " + str(v["kept_at_bound_refit"]) + ".")
    for i, ll in enumerate(s["static_logRPSY_three_starts_end_loglik_refit"]):
        row(f"gp6100_refit_static_logRPSY_start{i}_end_loglik_20261003", float(ll), "log-likelihood units",
            f"End log marginal likelihood of optimizer start {i} (of three, registered starts and seed) of the strict refit's static log revenue per service year final model",
            "Asked for by the reviewer in FROM-DELL17-822 as the cross-machine reading.")
    o = s["optimizer_starts"]
    row("gp6100_refit_optimizer_starts_20261003", o["starts"], "optimizer starts", "Number of optimizer starts recorded over all fit records of the strict refit",
        f"{o['fit_records']} fit records: 12 final and 6 one-constant comparison models with three starts each, 60 cross-validation fits with one.")
    row("gp6100_refit_starts_at_iteration_limit_20261003", o["starts_at_iteration_limit"], "optimizer starts",
        "Number of optimizer starts of the strict refit that ran to the 1,000-iteration limit", "Listed in the score file under optimizer_starts.at_limit.")
    row("gp6100_refit_starts_without_success_20261003", o["starts_without_success"], "optimizer starts",
        "Number of optimizer starts of the strict refit that scipy reported as not successful", "Messages counted in the score file under optimizer_starts.messages.")
    row("gp6100_refit_nit_max_20261003", o["nit_max"], "iterations", "Largest number of L-BFGS-B iterations used by any optimizer start of the strict refit", "The registered fit's largest was 66.")
    for arm in ARMS:
        for nm, v in s["ranks"][f"{arm}_rmst"].items():
            row(f"gp6100_refit_{arm}_rmst_effect_{nm}_20261003", v["effect_refit"], "years per full swept range",
                f"Posterior expected absolute effect of {nm} on restricted mean service life, {arm} arm, strict refit (Marcus's rule: one joint posterior draw over every parameter's evaluation pairs, 128 points, 200 draws)",
                f"Point rank {v['rank_refit']} (registered fit: effect {v['effect_registered']!r}, rank {v['rank_registered']}). The statistic carries the emulator's slope uncertainty and is positive for a coordinate with no effect.")
    for k, v in s["predictions"].items():
        row(f"gp6100_{k.lower().replace('-', '_')}_held_20261003", 1 if v["held"] else 0, "1 = held, 0 = failed",
            f"Outcome of prediction {k} of REFIT_PLAN.md, written before the refit: {v['statement']}", "Scored by rules fixed in the scorer's header before the scoring session had read any final-model result of the refit.")
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refit", default="")
    ap.add_argument("--self-control", action="store_true")
    ap.add_argument("--register", action="store_true")
    a = ap.parse_args()
    reg = load_archive(REGISTERED)
    if a.self_control:
        s = score(reg, load_archive(REGISTERED))
        ok = (s["predictions"]["P-REFIT-1"]["held"] and s["predictions"]["P-REFIT-1"]["smallest_gain"] == 0.0 and not s["predictions"]["P-REFIT-4"]["held"]
              and not s["predictions"]["P-REFIT-5"]["held"])
        res = {"control": "registered archive scored against itself", "passes": ok, "held": s["held"], "failed": s["failed"],
               "P-REFIT-1_smallest_gain": s["predictions"]["P-REFIT-1"]["smallest_gain"], "P-REFIT-4_signal_variance": s["predictions"]["P-REFIT-4"]["signal_variance"],
               "P-REFIT-5_rmse_over_sd": s["predictions"]["P-REFIT-5"]["rmse_over_sd"], "starts": s["optimizer_starts"]["starts"],
               "starts_at_iteration_limit": s["optimizer_starts"]["starts_at_iteration_limit"], "nit_max": s["optimizer_starts"]["nit_max"],
               "rows_that_would_be_registered": len(registry_rows(s, REGISTERED, HERE / "unused.json")), "written": time.strftime("%Y-%m-%d %H:%M:%S")}
        (HERE / "score_refit_SELF_CONTROL.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(json.dumps(res, indent=1))
        return 0 if ok else 2
    if not a.refit:
        raise SystemExit("REFUSING: name the refit folder with --refit")
    if a.refit == REGISTERED:
        raise SystemExit("REFUSING: --refit names the registered archive; use --self-control for that")
    ref = load_archive(a.refit)
    s = score(reg, ref)
    out_file = HERE / f"refit_score_{a.refit}.json"
    out_file.write_text(json.dumps(s, indent=1, default=str), encoding="utf-8")
    print(f"written {rel(out_file)}")
    for k, v in s["predictions"].items():
        print(f"  {k}: {'HELD' if v['held'] else 'FAILED'}  {v['statement']}")
    rows = registry_rows(s, a.refit, out_file)
    rows_file = HERE / f"registry_rows_refit_{a.refit}.json"
    rows_file.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"{len(rows)} registry rows prepared in {rel(rows_file)}")
    if a.register:
        r = subprocess.run([sys.executable, str(CODES / "_ops" / "registry_append.py"), "--project", "sage", "--writer", WRITER, "--row-json", str(rows_file)],
                           capture_output=True, text=True, cwd=str(CODES))
        print((r.stdout.strip() or r.stderr[-1500:]))
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
