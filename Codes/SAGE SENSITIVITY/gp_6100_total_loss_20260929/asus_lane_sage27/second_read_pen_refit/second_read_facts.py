"""Second read of the quantities DELL-17 quoted from the emulator fits (TEXT_FACTS.json), by Sage 27 on STEVE_ASUS.

Read only. Derives every fact again from the two fit archives' OWN records (fit_*.json, effects_*.json, ranks_marcus_*.json) with code
written here, importing nothing from DELL-17's tools, and compares with both columns of TEXT_FACTS.json.

What this can and cannot show. TEXT_FACTS took three kinds of source:
  (i)   hold-out scores and the expected absolute effects with their ranks from fit_models.json, which a reviewer's tool RECOMPUTED from
        the saved models. Here they are read from the records the fitting code wrote at fit time, so agreement is agreement between two
        computations.
  (ii)  optimizer, bound, physical-range, cross-validation and posterior-mean-effect facts from fit_facts.json, which another tool read
        from the same archive records. Here the same records are read by different code, so agreement shows the reading and the
        arithmetic are right, not that the records are.
  (iii) duration contrasts read from effects_*.json directly; same remark as (ii).
The coverage count is derived twice here: from the stored coverage fraction and by counting the stored prediction rows.

A known-bad control perturbs four facts of different kinds in a copy of TEXT_FACTS and must be flagged.

Run (from Codes):  _env/dv/Scripts/python.exe "<this file>"
Writes SECOND_READ_FACTS.json beside this file.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import platform
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODES = HERE.parents[4]
SENS = CODES / "SAGE" / "SAGE SENSITIVITY"
PEN = SENS / "_ops" / "pen_refit_20261004"
FITS = SENS / "gp_6100_total_loss_20260929" / "fits"
ARCHIVE = {"original": FITS / "first_block_20261003_094347", "refit": FITS / "first_block_refit_tight_20261003_171442"}
ARMS = ("static", "evolving")
RESP = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
EFFECT_RESP = ("rmst", "p05", "frac_op", "logR", "logRPSY")
INPUTS = ("container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio", "cycle_exponent",
          "cycle_depth_slope", "sigma_manufacturing_quality", "degradation_price_ratio", "eta_bol")
LEAD5 = ("calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio", "vertical_temp_gradient_C")
SIGNAL_UPPER, LENGTH_UPPER = 100.0, 10.0
Z95 = 1.959964
REL_TOL = 1e-9


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rd(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def within_half_percent(v: float, bound: float) -> bool:
    return abs(v - bound) <= 0.005 * abs(bound)


def derive(arch: Path) -> tuple[dict, dict]:
    """Every fact, from the archive's own records. Second return: extra quantities TEXT_FACTS does not carry."""
    out: dict = {}
    extra: dict = {}
    for arm in ARMS:
        for r in RESP:
            d = rd(arch / f"fit_{arm}_{r}_final.json")
            held, hp = d["held"], d["held_pred"]
            out[f"holdout_error {arm} {r}"] = held["rmse_over_sd"]
            out[f"holdout_inside_of_60 {arm} {r}"] = round(held["picp95_predictive"] * 60)
            # the same count from the stored prediction rows
            m, s, y = hp["m"], hp["s"], hp["y"]
            v = hp["v"] if hp.get("v") is not None else [0.0] * len(m)
            nv = hp["noise_var"]
            inside = sum(1 for mi, si, yi, vi in zip(m, s, y, v) if abs(mi - yi) <= Z95 * math.sqrt(si * si + nv + vi))
            extra[f"holdout_inside_counted_from_rows {arm} {r}"] = [inside, len(m)]
            rmse = math.sqrt(sum((mi - yi) ** 2 for mi, yi in zip(m, y)) / len(m))
            ybar = sum(y) / len(y)
            sd = math.sqrt(sum((yi - ybar) ** 2 for yi in y) / (len(y) - 1))
            extra[f"holdout_error_from_rows {arm} {r}"] = rmse / sd
            # pooled five-fold cross-validation from the fold prediction rows
            pm, py = [], []
            for k in range(5):
                c = rd(arch / f"fit_{arm}_{r}_cv{k}.json")["held_pred"]
                pm += c["m"]
                py += c["y"]
            prmse = math.sqrt(sum((a - b) ** 2 for a, b in zip(pm, py)) / len(pm))
            pbar = sum(py) / len(py)
            psd = math.sqrt(sum((b - pbar) ** 2 for b in py) / (len(py) - 1))
            out[f"cv_error {arm} {r}"] = prmse / psd
            extra[f"cv_rows_pooled {arm} {r}"] = len(pm)
            if r in ("rmst", "p05"):
                above, below = sum(1 for x in m if x > 25), sum(1 for x in m if x < 0)
            elif r == "frac_op":
                above, below = sum(1 for x in m if x > 1), sum(1 for x in m if x < 0)
            elif r == "sd":
                above, below = 0, sum(1 for x in m if x < 0)
            else:
                above, below = 0, 0
            out[f"outside_physical {arm} {r}"] = above + below
            out[f"above_upper {arm} {r}"] = above
            out[f"below_zero {arm} {r}"] = below
            att = d["attempts"]
            out[f"kept_iterations {arm} {r}"] = d["kept_nit"]
            out[f"iterations_all_starts {arm} {r}"] = [a["nit"] for a in att]
            a0 = att[0]
            out[f"maxiter {arm} {r}"] = a0["maxiter"] if "maxiter" in a0 else (a0.get("stopping") or {}).get("maxiter")
            out[f"kept_message {arm} {r}"] = d["kept_message"]
            ll = sorted((a["objective_loglik"] for a in att), reverse=True)
            out[f"loglik_gap_best_two {arm} {r}"] = ll[0] - ll[1]
            out[f"loglik_gap_best_worst {arm} {r}"] = ll[0] - ll[-1]
            h = d["hyperparameters"]
            out[f"length_scales_all_equal {arm} {r}"] = len({f"{x:.3g}" for x in h[1:11]}) == 1
            out[f"signal {arm} {r}"] = h[0]
            out[f"signal_at_upper {arm} {r}"] = within_half_percent(h[0], SIGNAL_UPPER)
            out[f"length_scales_at_upper {arm} {r}"] = [INPUTS[i] for i in range(10) if within_half_percent(h[1 + i], LENGTH_UPPER)]
            extra[f"kept_loglik_is_best_start {arm} {r}"] = d["objective_loglik"] == ll[0]
            extra[f"archive_diag_best_minus_second {arm} {r}"] = (d.get("optimizer_diagnostics") or {}).get("best_minus_second_start_loglik")
        for r in EFFECT_RESP:
            rk = rd(arch / f"ranks_marcus_{arm}_{r}.json")["parameters"]
            for p in rk:
                out[f"A {arm} {r} {p['name']}"] = p["posterior_expected_absolute_effect"]
                out[f"rank {arm} {r} {p['name']}"] = [p["point_rank"], *p["rank_interval"]]
            ef = rd(arch / f"effects_{arm}_{r}.json")["params"]
            for k in INPUTS:
                out[f"B {arm} {r} {k}"] = ef[k]["ranking_stat_mean_abs_per_range"]
        e = rd(arch / f"effects_{arm}_rmst.json")["params"]
        out[f"duration_share_positive_2_to_4 {arm}"] = e["num_discharge_hours"]["contrast_0_to_1"]["share_positive"]
        out[f"duration_mean_signed_2_to_4 {arm}"] = e["num_discharge_hours"]["contrast_0_to_1"]["mean_signed"]
        for k in LEAD5:
            # TEXT_FACTS looks for mean_signed at the top level of the input's record, where it does not exist; the value is one level down
            out[f"mean_signed {arm} rmst {k}"] = e[k].get("mean_signed_per_range", e[k].get("mean_signed"))
            extra[f"mean_signed_derivative_per_range {arm} rmst {k}"] = e[k]["derivative_per_range"]["mean_signed"]
            extra[f"share_positive_full_range_contrast {arm} rmst {k}"] = e[k]["full_range_contrast"]["share_positive"]
    out["starts_total_final_models"] = sum(len(out[f"iterations_all_starts {arm} {r}"]) for arm in ARMS for r in RESP)
    out["starts_at_iteration_limit_final_models"] = sum(1 for arm in ARMS for r in RESP for n in out[f"iterations_all_starts {arm} {r}"]
                                                        if out[f"maxiter {arm} {r}"] and n >= out[f"maxiter {arm} {r}"])
    for arm in ARMS:
        rk = rd(arch / f"ranks_marcus_{arm}_rmst.json")["parameters"]
        weak = sorted(rk, key=lambda p: p["point_rank"])[-4:]
        names = [p["name"] for p in weak]
        out[f"weak4 {arm} names"] = names
        out[f"weak4 {arm} A range"] = [min(p["posterior_expected_absolute_effect"] for p in weak), max(p["posterior_expected_absolute_effect"] for p in weak)]
        out[f"weak4 {arm} B range"] = [min(out[f"B {arm} rmst {k}"] for k in names), max(out[f"B {arm} rmst {k}"] for k in names)]
        out[f"A_over_B calendar {arm}"] = out[f"A {arm} rmst calendar_loss_scale"] / out[f"B {arm} rmst calendar_loss_scale"]
        out[f"A_over_B efficiency {arm}"] = out[f"A {arm} rmst eta_bol"] / out[f"B {arm} rmst eta_bol"]
        extra[f"weak4 point ranks {arm}"] = [p["point_rank"] for p in weak]
    low = sorted(out[f"A {arm} rmst {k}"] for arm in ARMS for k in out[f"weak4 {arm} names"])
    out["weak4 A range both arms"] = [low[0], low[-1]]
    for name in ("cycle_depth_slope", "degradation_price_ratio", "eta_bol"):
        out[f"models with {name} length scale at upper bound"] = sum(1 for arm in ARMS for r in RESP if name in out[f"length_scales_at_upper {arm} {r}"])
    out["models with signal at upper bound"] = [f"{arm} {r}" for arm in ARMS for r in RESP if out[f"signal_at_upper {arm} {r}"]]
    return out, extra


def same(a: object, b: object) -> tuple[bool, float]:
    """Equality with a relative tolerance on floats. Second return: the largest relative difference met."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b, 0.0
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if a == b:
            return True, 0.0
        den = max(abs(a), abs(b))
        rel = abs(a - b) / den if den else abs(a - b)
        return rel <= REL_TOL, rel
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False, float("inf")
        worst, ok = 0.0, True
        for x, y in zip(a, b):
            o, r = same(x, y)
            ok, worst = ok and o, max(worst, r)
        return ok, worst
    return a == b, 0.0


def compare(facts: dict, mine: dict[str, dict]) -> dict:
    res: dict = {"n_facts": len(facts), "by_column": {}, "disagreements": [], "facts_not_derived_here": [], "derived_here_not_in_text_facts": []}
    for col in ("original", "refit"):
        agree, worst, worst_key, nulls = 0, 0.0, None, 0
        for k, row in facts.items():
            if k not in mine[col]:
                if col == "original":
                    res["facts_not_derived_here"].append(k)
                continue
            theirs, ours = row[col], mine[col][k]
            if theirs is None and ours is None:
                nulls += 1
            ok, rel = same(theirs, ours)
            if ok:
                agree += 1
                if rel > worst:
                    worst, worst_key = rel, k
            else:
                res["disagreements"].append({"fact": k, "column": col, "text_facts": theirs, "derived_here": ours, "relative_difference": rel})
        res["by_column"][col] = {"agree": agree, "compared": sum(1 for k in facts if k in mine[col]), "both_empty": nulls, "largest_relative_difference_among_agreeing": worst,
                                 "at": worst_key}
    res["derived_here_not_in_text_facts"] = sorted(set(mine["refit"]) - set(facts))
    return res


def main() -> int:
    tf_path = PEN / "TEXT_FACTS.json"
    tf = rd(tf_path)
    facts = tf["facts"]
    mine, extra = {}, {}
    for col, arch in ARCHIVE.items():
        mine[col], extra[col] = derive(arch)
    res = compare(facts, mine)
    # the count of hold-outs inside the interval, two ways
    count_two_ways = {col: all(extra[col][f"holdout_inside_counted_from_rows {arm} {r}"][0] == mine[col][f"holdout_inside_of_60 {arm} {r}"]
                               and extra[col][f"holdout_inside_counted_from_rows {arm} {r}"][1] == 60 for arm in ARMS for r in RESP) for col in ARCHIVE}
    err_two_ways = {col: max(abs(extra[col][f"holdout_error_from_rows {arm} {r}"] / mine[col][f"holdout_error {arm} {r}"] - 1) for arm in ARMS for r in RESP) for col in ARCHIVE}
    kept_is_best = {col: [f"{arm} {r}" for arm in ARMS for r in RESP if not extra[col][f"kept_loglik_is_best_start {arm} {r}"]] for col in ARCHIVE}
    # known-bad control: four planted errors of different kinds must all be flagged, and nothing else
    bad = copy.deepcopy(facts)
    plants = ["holdout_error static rmst", "holdout_inside_of_60 evolving p05", "rank static rmst eta_bol", "length_scales_at_upper evolving logR"]
    bad[plants[0]]["refit"] = bad[plants[0]]["refit"] * (1 + 1e-6)
    bad[plants[1]]["refit"] = bad[plants[1]]["refit"] - 1
    bad[plants[2]]["refit"] = [bad[plants[2]]["refit"][0], bad[plants[2]]["refit"][1], bad[plants[2]]["refit"][2] - 1]
    bad[plants[3]]["refit"] = list(bad[plants[3]]["refit"]) + ["container_baseline"]
    cres = compare(bad, mine)
    flagged = sorted(d["fact"] for d in cres["disagreements"] if d["column"] == "refit")
    base = sorted(d["fact"] for d in res["disagreements"] if d["column"] == "refit")
    control_ok = sorted(set(flagged) - set(base)) == sorted(plants)
    empty = sorted(k for k, row in facts.items() if row["original"] is None and row["refit"] is None)
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "script": Path(__file__).name,
           "text_facts_sha256": sha(tf_path), "archives": {k: str(v.relative_to(CODES)) for k, v in ARCHIVE.items()},
           "archive_summary_sha256": {k: sha(v / "SUMMARY.json") for k, v in ARCHIVE.items()}, "relative_tolerance": REL_TOL, "comparison": res,
           "facts_empty_in_both_columns": empty,
           "values_for_the_empty_facts_from_the_archive (derivative_per_range.mean_signed)": {col: {k: v for k, v in extra[col].items() if k.startswith("mean_signed_derivative_per_range")} for col in ARCHIVE},
           "share_positive_full_range_contrast": {col: {k: v for k, v in extra[col].items() if k.startswith("share_positive_full_range_contrast")} for col in ARCHIVE},
           "holdout_inside_count_equal_when_counted_from_rows": count_two_ways, "holdout_error_from_rows_largest_relative_difference": err_two_ways,
           "final_models_whose_kept_start_is_not_the_best_start": kept_is_best,
           "weak4_point_ranks": {col: {arm: extra[col][f"weak4 point ranks {arm}"] for arm in ARMS} for col in ARCHIVE},
           "known_bad_control": {"planted": plants, "flagged_beyond_the_real_comparison": sorted(set(flagged) - set(base)), "passes": control_ok}}
    (HERE / "SECOND_READ_FACTS.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"n_facts": res["n_facts"], "by_column": res["by_column"], "n_disagreements": len(res["disagreements"]),
                      "not_derived_here": res["facts_not_derived_here"], "derived_here_not_in_text_facts": res["derived_here_not_in_text_facts"],
                      "empty_in_both": empty, "inside_count_two_ways": count_two_ways, "error_from_rows_max_rel": err_two_ways, "kept_not_best": kept_is_best,
                      "weak4_point_ranks": rep["weak4_point_ranks"], "control": rep["known_bad_control"]}, indent=1))
    for d in res["disagreements"][:40]:
        print("DISAGREE", json.dumps(d)[:400])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
