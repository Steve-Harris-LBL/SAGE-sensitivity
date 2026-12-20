# -*- coding: utf-8 -*-
"""Validation family of the open-evening revision numbers: derived quantities and FAMILY_RESULTS.json. DELL-17, 2026-12-17.

Inputs (both written by score_validation_both_arms_oe_20261217.py, which runs the October scorer unchanged):
  October: gp_6100_total_loss_20260929/validation_20261003/VALIDATION_SCORE_20261005_155255.json (stored; the wrapper's --control
           reproduced all of it, 24,285 values, zero differences)
  New:     validation/VALIDATION_SCORE_OPEN_EVENING_BOTH_ARMS_oe_20261217.json (static half equal to October's, evolving half equal
           to analysis/SCORE_OPEN_EVENING.json['validation'])
Steps:
  1. _ops/manuscript_review_20261214/review_numbers_20261214.py (the producer of the sweep decreases, the start value and the
     "mean prediction closer" count) as a dated copy whose source file, emulator name and output path come from the environment;
     control: on the October score it must reproduce the stored review_numbers_20261214.json.
  2. derive(): the paragraph-level counts and ranges (counts of readings, sums over sweeps, min/max), applied by the SAME function to
     the October score and to the new one. Each October result is checked against the value the manuscript printed.
Run with _env/dv/Scripts/python.exe (no model is evaluated here).
"""
import json, math, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
import importlib.util
_s = importlib.util.spec_from_file_location("oe_common_20261217", OUT.parent / "oe_common_20261217.py"); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)

VAL = C.G / "validation_20261003"
OCT_SCORE = VAL / "VALIDATION_SCORE_20261005_155255.json"
NEW_SCORE = OUT / "VALIDATION_SCORE_OPEN_EVENING_BOTH_ARMS_oe_20261217.json"
SV = VAL / "score_validation.py"
RN = C.OPS / "manuscript_review_20261214" / "review_numbers_20261214.py"
RN_SHA = "5d4283ddcc941ae98a0a99f0278820b35a2add78a3d2784b9e169500a51ced23"
DESIGN = C.js(VAL / "VALIDATION_DESIGN.json")
WEAK, LEAD = DESIGN["weak_inputs"], DESIGN["leading_inputs"]
PY = str(C.CODES / "_env" / "dv" / "Scripts" / "python.exe")


# ------------------------------------------------------------------ 1. review_numbers_20261214.py as a dated copy
def review_numbers() -> dict:
    dc = C.make_dated_copy(RN, [
        ("HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')", "HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ['OE_ROOT']"),
        ("SRC = 'gp_6100_total_loss_20260929/validation_20261003/VALIDATION_SCORE_20261005_155255.json'", "SRC = os.environ['OE_SRC']"),
        ("P = 'first_block_refit_tight_20261003_171442'", "P = os.environ['OE_P']"),
        ("json.dump(res, open(os.path.join(HERE, 'review_numbers_20261214.json'), 'w'), indent=1)", "json.dump(res, open(os.environ['OE_OUT'], 'w'), indent=1)")], RN_SHA, OUT)
    outs = {}
    for tag, src, p in (("october", OCT_SCORE, C.OCT_STRICT), ("new", NEW_SCORE, C.NEW_STRICT)):
        o = OUT / f"REVIEW_NUMBERS_{tag.upper()}_oe_20261217.json"
        env = dict(os.environ, OE_ROOT=str(C.SENS), OE_SRC=os.path.relpath(src, C.SENS).replace("\\", "/"), OE_P=p, OE_OUT=str(o))
        r = subprocess.run([PY, str(dc)], env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        outs[tag] = o
    stored = C.js(RN.parent / "review_numbers_20261214.json")
    d = C.differences(C.js(outs["october"]), stored, 1e-12, skip=("source",))
    return {"script": C.rel(RN), "original_sha256": RN_SHA, "wrapper": C.rel(dc), "october_inputs": C.rel(OCT_SCORE), "compared_against": [C.rel(RN.parent / "review_numbers_20261214.json")],
            "values_compared": C.count_leaves(stored, skip=("source",)), "mismatches": d, "tolerance": "relative 1e-12", "passed": not d,
            "note": "dated copy: only the source path, emulator name and output path come from the environment", "outputs": {k: C.rel(v) for k, v in outs.items()}}


# ------------------------------------------------------------------ 2. paragraph-level derivations, one function for both vintages
def derive(S: dict) -> dict:
    pr = S["primary_emulator (the strict refit)"]
    F = S["V4_finite_differences"]
    rd = F["primary_comparisons"]["readings"]
    high = [[a, c] for a, c, r in rd if r == "emulator high"]
    low = [[a, c] for a, c, r in rd if r == "emulator low"]
    other = [[a, c, r] for a, c, r in rd if r not in ("consistent", "emulator high")]
    sw = S["V2_sweeps"]["sweeps"]
    cls = [c for c in S["V5_environment_variance"]["by_class"] if c["response"] == "rmst"]
    nz = [c for c in cls if c["class_variance"] > 0]
    loc = [x for x in S["V5_environment_variance"]["by_location"]]
    steps = S["V4b_step_pairs"]
    top4 = {arm: F["rankings"][arm]["rmst"]["simulator_one_environment"][:4] for arm in ("static", "evolving")}
    return {
        "primary_emulator": pr,
        "primary_comparisons_count": F["primary_comparisons"]["count"],
        "primary_consistent": sum(1 for x in rd if x[2] == "consistent"),
        "emulator_high_count": len(high),
        "emulator_high_on_weak_inputs_count": sum(1 for a, c in high if c in WEAK),
        "emulator_high_six_five": [len(high), sum(1 for a, c in high if c in WEAK)],
        "emulator_high": high,
        "emulator_high_evolving": [c for a, c in high if a == "evolving"],
        "emulator_high_static": [c for a, c in high if a == "static"],
        "emulator_low_count": len(low),
        "readings_neither_consistent_nor_high": other,
        "all_scored_and_no_emulator_low": bool(F["primary_comparisons"]["count"] == 20 and not low),
        "simulator_top4_one_environment": top4,
        "simulator_top4_same_order_both_arms": bool(top4["static"] == top4["evolving"]),
        "simulator_top4_is_leading_group_both_arms (P-VAL-4)": bool(all(set(v) == set(LEAD) for v in top4.values())),
        "leading_four_readings_primary": {f"{a}:{c}": r for a, c, r in rd if c in LEAD},
        "P-VAL-4_held": S["predictions"]["P-VAL-4"]["held"],
        "sweep_simulator_net_change_min_max": [min(w["simulator"]["restricted_mean_life"]["net_change"] for w in sw), max(w["simulator"]["restricted_mean_life"]["net_change"] for w in sw)],
        "sweep_rmst_at_start_min": min(w["restricted_mean_life"][0] for w in sw),
        "sweep_rmst_at_start_min_gap_to_25": 25.0 - min(w["restricted_mean_life"][0] for w in sw),
        "sweep_steps_mean_rises_rmst_primary": sum(w["emulators"][pr]["rmst"]["steps_at_which_the_mean_rises"] for w in sw),
        "sweep_steps_mean_rises_frac_op_primary": sum(w["emulators"][pr]["frac_op"]["steps_at_which_the_mean_rises"] for w in sw),
        "sweep_inside_95_rmst_primary": [sum(w["emulators"][pr]["rmst"]["simulator_values_inside_95pct_predictive_interval"] for w in sw), sum(w["emulators"][pr]["rmst"]["of"] for w in sw)],
        "sweep_inside_95_frac_op_primary": [sum(w["emulators"][pr]["frac_op"]["simulator_values_inside_95pct_predictive_interval"] for w in sw), sum(w["emulators"][pr]["frac_op"]["of"] for w in sw)],
        "plateau_pairs_exact_zero": sum(1 for p in S["V3_plateau"]["pairs"] if p["exact_zero_at_half_width_0.05"]),
        "plateau_pairs": len(S["V3_plateau"]["pairs"]),
        "plateau_pairs_every_module_operating_in_both": bool(all(p["every_module_operating_in_both"] for p in S["V3_plateau"]["pairs"])),
        "environment_groups_rmst": len(cls),
        "environment_groups_rmst_with_variance": len(nz),
        "environment_groups_rmst_with_variance_reading_primary": {f"{c['arm']}:{c['class']}": c["emulators"][pr]["reading"] for c in nz},
        "environment_groups_rmst_with_variance_all_understate_primary": bool(nz and all(c["emulators"][pr]["reading"] == "understates" for c in nz)),
        "environment_groups_rmst_understate_count_primary": sum(1 for c in nz if c["emulators"][pr]["reading"] == "understates"),
        "environment_class_variance_rmst": {f"{c['arm']}:{c['class']}": c["class_variance"] for c in cls},
        "environment_class_sd_rmst": {f"{c['arm']}:{c['class']}": math.sqrt(c["class_variance"]) for c in cls},
        "environment_class_sd_rmst_max": max(math.sqrt(c["class_variance"]) for c in cls),
        "environment_class_variance_rmst_max": max(c["class_variance"] for c in cls),
        "environment_location_sd_rmst_max": max(x["rmst"]["sd"] for x in loc),
        "environment_class_sd_rmst_all_below_0.01": bool(all(math.sqrt(c["class_variance"]) < 0.01 for c in cls)),
        "step_pairs": len(steps),
        "step_pairs_stable_rmst": sum(1 for x in steps if x["step_stable"]["rmst"]),
        "step_pairs_stable_frac_op": sum(1 for x in steps if x["step_stable"]["frac_op"]),
        "step_pairs_unstable_frac_op": {arm: [f"{x['location']}:{x['coordinate']}" for x in steps if x["arm"] == arm and not x["step_stable"]["frac_op"]] for arm in ("static", "evolving")},
        "step_pairs_unstable_frac_op_count_by_arm": {arm: sum(1 for x in steps if x["arm"] == arm and not x["step_stable"]["frac_op"]) for arm in ("static", "evolving")},
    }


def rn_val(tag, key):
    return C.js(OUT / f"REVIEW_NUMBERS_{tag.upper()}_oe_20261217.json")[key]


# ------------------------------------------------------------------ 3. the records
# n: (source, key, printed-form function, the October printed value as a python object for the check, units, definition, note)
f1 = lambda v: f"{v:.1f}"  # noqa: E731
RNG1 = lambda v: f"{v[0]:.1f} to {v[1]:.1f}"  # noqa: E731
I = lambda v: str(v)  # noqa: E731
SPEC = {
    2: ("d", "primary_consistent", I, 14, "count", "number of the 20 primary direct-check comparisons (average service, ten inputs, both price scenarios, strict-refit emulator) whose simulated mean absolute slope lay inside the emulator's 90% interval"),
    3: ("d", "emulator_high_six_five", lambda v: f"{v[0]}; {v[1]}", [6, 5], "count", "[comparisons with reading 'emulator high', of those the number on the four weak (small-effect) inputs]"),
    16: ("d", "simulator_top4_same_order_both_arms", I, True, "boolean", "simulator one-environment ranking of average-service slopes gives the same four leading inputs in the same order in both price scenarios"),
    38: ("rn", "decrease_min", None, None, "years", "smallest and largest simulated decrease of average service from calendar-loss scale 0.5 to 2 over the eight sweeps (four per scenario)"),
    39: ("rn", "service_at_0.5_min", None, None, "years", "smallest simulated average service at calendar-loss scale 0.5 over the eight sweeps; the text says it is within 0.05 year of 25"),
    149: ("d", "primary_consistent", I, 14, "count", "number of the 20 primary comparisons whose simulated slope lay inside the emulator's 90% interval"),
    150: ("d", "emulator_high_count", I, 6, "count", "number of primary comparisons in which the simulated slope fell below the interval (reading 'emulator high'); none above"),
    151: ("d", "emulator_high", None, None, "list", "the primary comparisons with reading 'emulator high' as [scenario, input]"),
    153: ("rn", "misses_mean_prediction_closer", I, 6, "count", "of the comparisons outside the interval, the number in which the mean absolute slope of the posterior mean was closer to the simulated slope than the posterior expected absolute slope"),
    155: ("d", "sweep_steps_mean_rises_rmst_primary", I, 7, "count", "sweep steps (8 sweeps x 8 steps) at which the strict-refit emulator's posterior mean of average service rises with calendar-loss scale"),
    156: ("d", "sweep_steps_mean_rises_frac_op_primary", I, 20, "count", "sweep steps at which the strict-refit emulator's posterior mean of the fraction operating rises with calendar-loss scale"),
    157: ("d", "plateau_pairs_exact_zero", I, 24, "count", "plateau pairs (all modules expected to operate at 25 years) with exactly zero simulated change in both average service and fraction operating at half-width 0.05"),
    159: ("d", "environment_groups_rmst_with_variance", I, 4, "count", "environment-variance groups (scenario x location class, six in all) with nonzero measured variance of average service; in all of them the strict-refit noise constant reads 'understates'"),
    160: ("d", "environment_class_sd_rmst_max", None, None, "years", "largest class-pooled standard deviation of average service across five environments (square root of the class variance), over the six scenario x class groups"),
    164: ("d", "emulator_high", None, None, "list", "the primary comparisons with reading 'emulator high' as [scenario, input]"),
    176: ("d", "simulator_top4_is_leading_group_both_arms (P-VAL-4)", I, True, "boolean", "the simulator's four largest one-environment slopes of average service are the four leading inputs in both scenarios (P-VAL-4)"),
    460: ("d", "primary_consistent", I, 14, "count", "number of the 20 primary comparisons whose simulated slope lay inside the emulator's 90% interval"),
    461: ("d", "emulator_high_evolving", None, None, "list", "inputs with reading 'emulator high' in the evolving-price primary comparisons"),
    462: ("d", "all_scored_and_no_emulator_low", I, True, "boolean", "all 20 primary comparisons were scored and none received the reading 'emulator low'"),
    464: ("d", "sweep_steps_mean_rises_rmst_primary", I, 7, "count", "sweep steps at which the strict-refit emulator's posterior mean of average service rises"),
    465: ("d", "sweep_steps_mean_rises_frac_op_primary", I, 20, "count", "sweep steps at which the strict-refit emulator's posterior mean of the fraction operating rises"),
    466: ("d", "sweep_inside_95_rmst_primary", lambda v: f"{v[0]} of {v[1]}", [67, 72], "count", "[sweep points at which simulated average service lay inside the strict-refit emulator's 95% predictive interval, sweep points]"),
    467: ("d", "sweep_inside_95_frac_op_primary", lambda v: f"{v[0]} of {v[1]}", [63, 72], "count", "[sweep points at which the simulated fraction operating lay inside the strict-refit emulator's 95% predictive interval, sweep points]"),
    470: ("d", "plateau_pairs_exact_zero", I, 24, "count", "plateau pairs with exactly zero simulated change; every module operated at 25 years in both fleets of each"),
    475: ("d", "environment_groups_rmst_understate_count_primary", I, 4, "count", "environment-variance groups with nonzero measured variance in which the strict-refit noise constant lies below the lower 95% limit of the measured variance"),
    478: ("d", "step_pairs_stable_rmst", I, 8, "count", "step-pair comparisons (of 8) whose average-service slope was stable to the specified tolerance across half-widths"),
    479: ("d", "step_pairs_stable_frac_op", I, 4, "count", "step-pair comparisons (of 8) whose fraction-operating slope was stable to the specified tolerance"),
    480: ("d", "step_pairs_unstable_frac_op_count_by_arm", lambda v: f"static {v['static']}, evolving {v['evolving']}", {"static": 2, "evolving": 2}, "count", "unstable fraction-operating step pairs by scenario (all involve calendar-loss scale)"),
}
OLD = {n: e for e in C.js(C.PKG / "dell_checks" / "revision_inventory_20261217" / "INVENTORY.json")["entries"] for n in [e["n"]]}


def special(n, v):
    """Printed forms that need two values or a claim reading."""
    if n == 38:
        return RNG1(v)
    if n == 39:
        return f"within {25 - v:.2f} year of 25 (text: within 0.05)"
    if n == 160:
        return f"{v:.4f} year (text: below 0.01)"
    if n in (151, 164):
        return "; ".join(f"{a} {c}" for a, c in v)
    if n == 461:
        return ", ".join(v)
    return str(v)


def main() -> int:
    ctl_rn = review_numbers()
    dO, dN = derive(C.js(OCT_SCORE)), derive(C.js(NEW_SCORE))
    dC = derive(C.js(OUT / "VALIDATION_SCORE_CONTROL_OCTOBER_oe_20261217.json"))
    assert not C.differences(dC, dO, 0), "derivation on the control output differs from the stored October score"
    derived = {"derivation": C.rel(__file__), "october_source": C.rel(OCT_SCORE), "new_source": C.rel(NEW_SCORE), "october": dO, "new": dN,
               "review_numbers": {"october": C.js(OUT / "REVIEW_NUMBERS_OCTOBER_oe_20261217.json"), "new": C.js(OUT / "REVIEW_NUMBERS_NEW_oe_20261217.json")}}
    # range quantities from review_numbers, as one list each
    for t in ("october", "new"):
        rn = derived["review_numbers"][t]
        derived[t]["sweep_decrease_min_max (review_numbers)"] = [rn["decrease_min"], rn["decrease_max"]]
    dfile = OUT / "DERIVED_VALIDATION_oe_20261217.json"; C.wjs(dfile, derived)
    ctl_sv = C.js(OUT / "CONTROL_VALIDATION_oe_20261217.json"); cons = C.js(OUT / "CONSISTENCY_BOTH_ARMS_oe_20261217.json")
    oct_printed_ok, recs = {}, []
    for n, (src, key, fmt, printed_old, units, definition) in SPEC.items():
        if n == 38:
            key = "sweep_decrease_min_max (review_numbers)"
        if n in (38, 39, 153):
            if n == 38:
                ptr, vO = C.pointer("new", key), derived["october"][key]
            else:
                ptr, vO = C.pointer("review_numbers", "new", key), derived["review_numbers"]["october"][key]
        else:
            ptr, vO = C.pointer("new", key), dO[key]
        vN = C.get_pointer(derived, ptr)
        pO, pN = (fmt(vO), fmt(vN)) if fmt else (special(n, vO), special(n, vN))
        # October check against what was printed
        old = OLD[n]["old_value"]
        if printed_old is not None:
            ok = vO == printed_old
        elif n == 38:
            ok = RNG1(vO) == "19.0 to 20.7"
        elif n == 39:
            ok = 25 - vO <= 0.05
        elif n == 160:
            ok = vO < 0.01
        elif n in (151, 164):
            ok = vO == [["static", "cycle_exponent"], ["static", "cycle_depth_slope"], ["static", "eta_bol"], ["evolving", "cycle_depth_slope"], ["evolving", "degradation_price_ratio"], ["evolving", "eta_bol"]]
        elif n == 461:
            ok = vO == ["cycle_depth_slope", "degradation_price_ratio", "eta_bol"]
        oct_printed_ok[n] = bool(ok)
        script = C.rel(RN) if src == "rn" else C.rel(SV)
        note = {38: "The printed 19.0 is the October minimum 18.953 rounded; the minimum is a static sweep and unchanged.",
                39: "The minimum is a static sweep (unchanged); claim 'within 0.05 year of 25' holds in both vintages.",
                160: "CLAIM CHECK (flagged claim 2): the October text used the class-pooled SD (sqrt of class variance), max 0.00847 year (evolving retired), below 0.01; the largest single-location SD was 0.0113 (registry gp6100_val_environment_sd_rmst_largest_20261005) and was already above 0.01. New: class SD evolving retired 0.01048 > 0.01, so 'below 0.01 year' FAILS; largest location SD 0.01409.",
                159: "Four groups with variance and all four 'understates' in both vintages (key environment_groups_rmst_with_variance_all_understate_primary).",
                176: "P-VAL-4 held in both vintages; evolving readings of the leading four under the strict refit are all 'consistent' (static cycle_exponent 'emulator high' in both vintages, unchanged).",
                479: "New: 5 of 8 (evolving_A_L2 calendar_loss_scale now stable).",
                480: "New: static 2 (L2, L3), evolving 1 (L3); the text's 'two locations in each scenario' and 'the other four' no longer hold.",
                467: "New 64 of 72.", 156: "New 19.", 465: "New 19."}.get(n, "")
        recs.append({"n": n, "status": "computed", "reason": "", "script": script, "wrapper": C.rel(OUT / "score_validation_both_arms_oe_20261217.py") + (" + " + ctl_rn["wrapper"] if src == "rn" else "") + " + " + C.rel(__file__),
                     "derivation": ("review_numbers_20261214.py (dated copy) on the both-arm score" if src == "rn" else "derive() in derive_validation_oe_20261217.py over the both-arm score") + f": key {key}",
                     "output_file": C.rel(dfile), "json_path": ptr, "control_script": C.rel(SV), "control_passed": bool(ctl_sv["passed"] and cons["passed"] and (ctl_rn["passed"] if src == "rn" else True) and ok),
                     "october_value_same_derivation": vO, "october_derivation_matches_printed_old": bool(ok), "old_value": old, "units": units, "definition": definition,
                     "operating_condition": "direct-check fleets: static as stored (21:00 limit), evolving rerun with dispatch_window_end 24; primary emulator = strict refit (first_block_refit_tight_20261216_182959 for evolving; static models byte-identical to October's)",
                     "printed_new": pN, "printed_old_same_derivation": pO, "note": note})
    ctl_der = {"script": C.rel(__file__), "original_sha256": None, "wrapper": C.rel(__file__), "october_inputs": C.rel(OCT_SCORE), "compared_against": ["printed October values (INVENTORY.json old_value)"],
               "values_compared": len(oct_printed_ok), "mismatches": [str(n) for n, ok in oct_printed_ok.items() if not ok], "tolerance": "exact at printed form", "passed": all(oct_printed_ok.values()),
               "note": "new_code: paragraph-level counts and ranges over the scorer's output; applied unchanged to the October score, every one reproduces the printed October value"}
    ctl_val = {"script": C.rel(SV), "original_sha256": "8815c4a1240a360eb41b303f03d20b791faf6dba8149c7948a8746f74990b561", "wrapper": C.rel(OUT / "score_validation_both_arms_oe_20261217.py"),
               "october_inputs": "October emulators first_block_20261003_094347 and first_block_refit_tight_20261003_171442; direct-check fleets validation_20261003/runs_*; campaign fleets gp_6100_total_loss_20260929/runs_*",
               "compared_against": [C.rel(OCT_SCORE)], "values_compared": ctl_sv["values_compared"], "mismatches": [x for p in ctl_sv["parts"].values() for x in p["first"]], "tolerance": ctl_sv["tolerance"],
               "passed": bool(ctl_sv["passed"]), "note": "Both scenarios scored together. New-input consistency checks (CONSISTENCY_BOTH_ARMS_oe_20261217.json): static half equals the October static half with emulator names mapped, and evolving half equals analysis/SCORE_OPEN_EVENING.json['validation'], zero differences in every block: " + str(cons["passed"])}
    fam = {**C.family_header("validation"), "controls": [ctl_val, {k: v for k, v in ctl_rn.items() if k != "outputs"}, ctl_der], "records": recs,
           "claim_2": {"statement": "main 261 'although the measured standard deviations were below 0.01 year'; SI 473 'standard deviations below 0.01 year'",
                       "statistic_used_in_october": "class-pooled standard deviation of average service over five environments, sqrt(class_variance) in V5_environment_variance.by_class (response rmst)",
                       "october": {"class_sd": dO["environment_class_sd_rmst"], "class_variance": dO["environment_class_variance_rmst"], "max_class_sd": dO["environment_class_sd_rmst_max"], "max_location_sd": dO["environment_location_sd_rmst_max"], "holds": dO["environment_class_sd_rmst_all_below_0.01"]},
                       "new": {"class_sd": dN["environment_class_sd_rmst"], "class_variance": dN["environment_class_variance_rmst"], "max_class_sd": dN["environment_class_sd_rmst_max"], "max_location_sd": dN["environment_location_sd_rmst_max"], "holds": dN["environment_class_sd_rmst_all_below_0.01"]},
                       "verdict": "holds in October (max class SD 0.00847), FAILS with the new evolving runs (evolving retired class SD 0.01048, variance 1.099e-4 square year)"}}
    C.wjs(OUT / "FAMILY_RESULTS.json", fam)
    print(json.dumps({"controls": [(c["script"][-40:], c["passed"]) for c in fam["controls"]], "october_printed_mismatch": ctl_der["mismatches"]}, indent=1))
    for r in recs:
        print(r["n"], r["printed_old_same_derivation"], "->", r["printed_new"], "| old printed", r["old_value"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
