# -*- coding: utf-8 -*-
"""Paragraph-level numbers of the calendar-shape and fleet-collapse passages, derived by ONE function per number from the outputs of the
October scorers, applied both to the October outputs and to the open-evening outputs. DELL-17, 2026-12-17.

Inputs (all produced in this folder by the October code, see CONTROL_shape.json, CONTROL_collapse.json, NEW_shape_vs_stored.json):
  shape    : shape_control_rescore.json (October; equals SCREEN_SCORE_20261005.json) and shape_new_rescore.json (open evening;
             equals analysis/SCORE_OPEN_EVENING.json['shape']); both from score_screen_v2.score.
  collapse : collapse_control/{ITEM2_SCORED,CANDIDATE1_RESULT}.json (October; equal to the stored files) and collapse_new/ (open evening),
             from the dated copies of score_item2.py and score_candidate1.py.
The October application of each derivation must reproduce the October printed text (the inventory's old_value); `october_reproduces_printed`
records that. A derivation that fails it is not used (its record is marked control_passed false).
Writes DERIVED_shape_collapse.json and FAMILY_RESULTS.json.
"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
import oe_common_20261217 as oc  # noqa: E402

NONCOOL = ("reference", "warm_long_high_scales", "mixed")
OUTCOMES = ("rmst_years", "p05_years", "sd_years", "operating_share", "relative_revenue", "relative_revenue_per_service_year", "mean_final_soh")
COORD = {"exponent": "calendar_exponent_ratio", "clock": "calendar_clock_ratio", "temp": "calendar_q1_temperature_slope_ratio", "soc": "calendar_q1_soc_slope_ratio"}


def yard_ratios(S, coord, bgs=None):
    """rmst yardstick ratios of one shape coordinate (score_screen_v2's yardstick block), optionally restricted to backgrounds."""
    return [y["rmst_years"]["coordinates"][coord]["ratio"] for y in S["yardstick"] if y["status"] == "scored" and (bgs is None or y["background"] in bgs)
            and y["rmst_years"]["coordinates"][coord]["ratio"] is not None]


def rng(v):
    return [min(v), max(v)]


def vs_centre(S, bgs):
    return [c for c in S["comparisons"] if c["kind"] in ("shape_axial_vs_centre", "shape_joint_vs_centre") and c["background"] in bgs]


def material_count(S, key):
    return sum(v.get("material", 0) for coord in S["classification_counts_by_coordinate_and_outcome"].values() for k, v in coord.items() if k == key)


def scored_yard(S):
    return [y for y in S["yardstick"] if y["status"] == "scored" and all(y["rmst_years"]["coordinates"][c]["ratio"] is not None for c in COORD.values())]


def shape_values(S):
    v = {}
    v["exponent_ratio_range_all"] = rng(yard_ratios(S, COORD["exponent"]))
    for bg in NONCOOL:
        v[f"exponent_ratio_range_{bg}"] = rng(yard_ratios(S, COORD["exponent"], (bg,)))
    for k in ("clock", "temp", "soc"):
        v[f"{k}_ratio_range_all"] = rng(yard_ratios(S, COORD[k]))
    v["yardstick_comparisons_with_all_four_ratios"] = len(scored_yard(S))
    m = [c for c in vs_centre(S, NONCOOL) if "outcomes" in c and c["outcomes"]["rmst_years"]["classification"] == "material"]
    v["noncool_vs_centre_rmst_material"] = [len(m), len(vs_centre(S, NONCOOL))]
    tol = S["tolerances"]["rmst_years"]
    v["noncool_material_rmst_whole_interval_beyond_tolerance"] = all(min(c["outcomes"]["rmst_years"]["interval95"]) > tol or max(c["outcomes"]["rmst_years"]["interval95"]) < -tol for c in m)
    cool_runs = [r for n, r in S["runs"].items() if n.startswith("cal_cool_short_low_scales_")]
    v["cool_every_module_operating_every_fleet"] = bool(cool_runs) and all(r["operating_at_horizon"] == r["modules"] for r in cool_runs)
    cool_src = [c for c in S["comparisons"] if c["background"] == "cool_short_low_scales" and c["from"] == "source_shape" and c["kind"].startswith("shape_")]
    v["cool_max_abs_final_soh_change_vs_source"] = max(abs(c["outcomes"]["mean_final_soh"]["signed_change"]) for c in cool_src)
    v["cool_final_soh_material_vs_source"] = sum(c["outcomes"]["mean_final_soh"]["classification"] == "material" for c in cool_src)
    ys = scored_yard(S)
    v["exponent_largest_ratio_in_every_comparison"] = all(y["rmst_years"]["coordinates"][COORD["exponent"]]["ratio"] == max(y["rmst_years"]["coordinates"][c]["ratio"] for c in COORD.values()) for y in ys)
    v["temp_and_soc_ratios_below_exponent_in_every_comparison"] = all(max(y["rmst_years"]["coordinates"][COORD["temp"]]["ratio"], y["rmst_years"]["coordinates"][COORD["soc"]]["ratio"])
                                                                     < y["rmst_years"]["coordinates"][COORD["exponent"]]["ratio"] for y in ys)
    shp = [c for c in S["comparisons"] if c["kind"].startswith("shape_") and "outcomes" in c]
    bgs = sorted({c["background"] for c in shp if c["outcomes"]["rmst_years"]["classification"] == "material"})
    v["settings_with_material_rmst_shape_change"] = {"settings": bgs, "count": len(bgs), "of": len({c["background"] for c in S["comparisons"]})}
    v["shape_comparisons"] = len([c for c in S["comparisons"] if c["kind"].startswith("shape_")])
    for k in OUTCOMES:
        v[f"material_count_{k}"] = material_count(S, k)
    ex = [abs(c["outcomes"]["rmst_years"]["signed_change"]) for c in S["comparisons"] if c["background"] == "reference" and c["from"] == "source_shape" and c["to"].startswith(COORD["exponent"] + "_")]
    v["reference_abs_exponent_rmst_change_range"] = rng(ex)
    soc = {(c["arm"], c["to"].rsplit("_", 1)[1]): c["outcomes"]["rmst_years"]["signed_change"] for c in S["comparisons"] if c["background"] == "reference" and c["from"] == "source_shape" and c["to"].startswith(COORD["soc"] + "_")}
    v["reference_soc_rmst_signed_change"] = {f"{a}_{s}": x for (a, s), x in sorted(soc.items())}
    v["reference_soc_opposite_sign_static_vs_evolving_both_factors"] = all((soc[("static", s)] > 0) != (soc[("evolving", s)] > 0) and soc[("static", s)] != 0 and soc[("evolving", s)] != 0 for s in ("low", "high"))
    low = {}
    for bg in ("reference", "mixed"):
        for c in S["comparisons"]:
            if c["background"] == bg and c["from"] == "source_shape" and c["to"].endswith("_low") and "operating_modules" in c and c["operating_modules"]["to"] > 0:
                low[f"{bg}_{c['arm']}_{c['to']}"] = c["operating_modules"]["to"]
    v["low_factor_operating_modules"] = low
    v["low_factor_some_operating_at_reference_and_mixed"] = all(any(k.startswith(bg + "_") for k in low) for bg in ("reference", "mixed"))
    return v


def collapse_values(I, C):
    """I = ITEM2_SCORED.json (cool, warm, mixed), C = CANDIDATE1_RESULT.json (reference)."""
    v = {}
    ch = {"reference_" + a: C["runs"][a]["rmst_change_collapse1_minus_ref100_years"] for a in ("static", "evolving")}
    for st in ("warm_long_high_scales", "mixed", "cool_short_low_scales"):
        for a in ("static", "evolving"):
            ch[f"{st}_{a}"] = I["settings"][st]["arms"][a]["change_collapse1_minus_ref100"]["rmst_years"]
    v["rmst_change_collapse1_minus_ref100"] = ch
    v["rmst_change_range_reference_warm_mixed_both"] = rng([x for k, x in ch.items() if not k.startswith("cool")])
    same = {"reference_" + a: abs(C["runs"][a]["rmst_change_collapse1_minus_ref100_years"] - C["runs"][a]["rmst_change_collapse100_minus_ref100_years"]) <= 1e-9 for a in ("static", "evolving")}
    for st in ("warm_long_high_scales", "mixed", "cool_short_low_scales"):
        for a in ("static", "evolving"):
            A = I["settings"][st]["arms"][a]
            same[f"{st}_{a}"] = abs(A["change_collapse1_minus_ref100"]["rmst_years"] - A["change_collapse100_minus_ref100"]["rmst_years"]) <= 1e-9
    v["collapse1_rmst_equals_collapse100_rmst"] = same
    v["collapse1_rmst_equals_collapse100_rmst_all"] = all(same.values())
    P = I["predictions"]
    v["item2_fleets_ok"] = sum(1 for st in I["settings"].values() for A in st["arms"].values() for r in A["runs"].values())   # the scorer asserts status OK on each
    v["item2_ref100_identical_to_screen_table"] = sum(P["P-FC-1"]["identical"].values())
    v["item2_collapse1_equals_collapse100_module_all"] = all(P["P-FC-2"]["collapse1_equals_module"].values())
    v["item2_claim_18_six_same"] = v["item2_fleets_ok"] == 18 and v["item2_ref100_identical_to_screen_table"] == 6 and v["item2_collapse1_equals_collapse100_module_all"]
    v["item2_predictions_held"] = {k: p["held"] for k, p in P.items()}
    v["item2_predictions_held_count"] = sum(p["held"] for p in P.values())
    m = {f"{st}_{a}_{r}": I["settings"][st]["arms"][a]["runs"][r]["machine"] for st in I["settings"] for a in ("static", "evolving") for r in ("ref100", "collapse100", "collapse1")}
    m.update({f"reference_{a}_{r}": C["runs"][a][r]["machine"] for a in ("static", "evolving") for r in ("ref100", "collapse100", "collapse1")})
    v["collapse_run_machines"] = m
    v["collapse_machines_distinct"] = sorted(set(m.values()))
    v["collapse_evolving_machines_distinct"] = sorted({x for k, x in m.items() if "_evolving_" in k})
    v["reference_ref100_identical_to_screen_table"] = {a: C["runs"][a]["ref100_table_identical_to_dell_reference"] for a in ("static", "evolving")}
    v["ref100_identical_to_source_shape_table_all_four_settings"] = all(P["P-FC-1"]["identical"].values()) and all(v["reference_ref100_identical_to_screen_table"].values())
    return v


f2 = lambda r: f"{r[0]:.2f} to {r[1]:.2f}"   # noqa: E731
f1 = lambda r: f"{r[0]:.1f} to {r[1]:.1f}"   # noqa: E731
hold = lambda b: "holds" if b else "fails"   # noqa: E731
# n: (derived key, formatter, October printed text it must reproduce, units, definition)
SPEC = {
    4: ("exponent_ratio_range_all", f2, "0.52 to 1.14", "ratio", "Range over the reference, warm and mixed settings, both price scenarios and both factors, of |change in restricted mean service life from the calendar time-exponent multiplier| / |change from the calendar-loss scale multiplier at the same factor| (score_screen_v2 yardstick ratios, P-CAL6)"),
    56: ("noncool_vs_centre_rmst_material", lambda v: f"{v[0]} of {v[1]}", "70 of 72", "comparisons", "Shape-variant-against-published-law comparisons (axial and joint) at the reference, warm and mixed settings, both scenarios, whose restricted-mean-life change is classified material (beyond 0.10 year)"),
    57: ("cool_every_module_operating_every_fleet", hold, "holds", "true or false", "Whether every module of every calendar-shape fleet at the cool setting (both scenarios) was operating at 25 years"),
    58: ("cool_final_soh_material_vs_source", lambda v: hold(v > 0), "holds", "comparisons", "Shape comparisons against the published law at the cool setting, both scenarios, whose mean-final-SoH change exceeds its tolerance 0.005 (the claim 'final state of health did change' holds when this is above zero)"),
    59: ("exponent_largest_ratio_in_every_comparison", hold, "holds", "true or false", "Whether, in every scored yardstick comparison (setting, scenario, factor), the time-exponent ratio is the largest of the four shape-coordinate ratios for restricted mean service life"),
    60: ("exponent_ratio_range_reference", f2, "1.01 to 1.14", "ratio", "Range of the time-exponent yardstick ratio for restricted mean service life at the reference setting, both scenarios and factors"),
    61: ("exponent_ratio_range_mixed", f2, "0.89 to 0.98", "ratio", "Range of the time-exponent yardstick ratio for restricted mean service life at the mixed setting, both scenarios and factors"),
    62: ("exponent_ratio_range_warm_long_high_scales", f2, "0.52 to 0.68", "ratio", "Range of the time-exponent yardstick ratio for restricted mean service life at the warm setting, both scenarios (low factor only is defined)"),
    63: ("clock_ratio_range_all", f2, "0.37 to 0.54", "ratio", "Range of the calendar time-scale (clock) yardstick ratio for restricted mean service life over all scored yardstick comparisons"),
    64: ("temp_ratio_range_all", f2, "0.08 to 0.45", "ratio", "Range of the amplitude temperature-slope yardstick ratio for restricted mean service life over all scored yardstick comparisons"),
    65: ("soc_ratio_range_all", f2, "0.03 to 0.20", "ratio", "Range of the amplitude state-of-charge-slope yardstick ratio for restricted mean service life over all scored yardstick comparisons"),
    165: ("exponent_ratio_range_reference", f2, "1.01 to 1.14", "ratio", "Time-exponent yardstick ratio range at the reference setting (the 'about as much' sentence; the mixed range is n=61/422)"),
    166: ("exponent_ratio_range_warm_long_high_scales", f2, "0.52 to 0.68", "ratio", "Time-exponent yardstick ratio range at the warm setting (the 'about half to two-thirds' sentence)"),
    167: ("temp_and_soc_ratios_below_exponent_in_every_comparison", hold, "holds", "true or false", "Whether the temperature-slope and SoC-slope ratios are below the time-exponent ratio in every scored yardstick comparison"),
    180: ("cool_every_module_operating_every_fleet", hold, "holds", "true or false", "Whether every module of every calendar-shape fleet at the cool setting was operating at 25 years (Figure 2 caption)"),
    408: ("settings_with_material_rmst_shape_change", lambda v: f"{v['count']} of {v['of']}", "3 of 4", "settings", "Settings (of four) with at least one shape comparison whose restricted-mean-life change is material, either scenario"),
    409: ("noncool_vs_centre_rmst_material", lambda v: f"{v[0]} of {v[1]}", "70 of 72", "comparisons", "As n=56 (SI wording)"),
    410: ("noncool_material_rmst_whole_interval_beyond_tolerance", hold, "holds", "true or false", "Whether every material restricted-mean-life change among the non-cool comparisons with the published law has its whole 95% paired-bootstrap interval beyond the 0.10-year tolerance"),
    411: ("cool_every_module_operating_every_fleet", hold, "holds", "true or false", "As n=57 (SI wording)"),
    412: ("cool_max_abs_final_soh_change_vs_source", lambda v: f"{v:.3f}", "0.034", "fraction of capacity", "Largest |change in mean final state of health| of a shape variant against the published law at the cool setting, both scenarios"),
    413: ("material_count_rmst_years", str, "94", "comparisons of 128", "Shape comparisons (of 128) whose restricted-mean-life change is material"),
    414: ("material_count_p05_years", str, "81", "comparisons of 128", "Shape comparisons (of 128) whose fifth-percentile service-time change is material"),
    415: ("material_count_sd_years", str, "55", "comparisons of 128", "Shape comparisons (of 128) whose within-fleet SD change is material"),
    416: ("material_count_operating_share", str, "15", "comparisons of 128", "Shape comparisons (of 128) whose share-operating change is material"),
    417: ("material_count_relative_revenue", str, "99", "comparisons of 128", "Shape comparisons (of 128) whose relative mean-revenue change is material"),
    418: ("material_count_relative_revenue_per_service_year", str, "84", "comparisons of 128", "Shape comparisons (of 128) whose relative revenue-per-service-year change is material"),
    419: ("material_count_mean_final_soh", str, "22", "comparisons of 128", "Shape comparisons (of 128) whose mean-final-SoH change is material"),
    420: ("reference_abs_exponent_rmst_change_range", f1, "4.0 to 5.3", "years", "Range of |change in restricted mean service life| from time-exponent multipliers 0.8 and 1.25 at the reference setting, both scenarios"),
    421: ("exponent_ratio_range_reference", f2, "1.01 to 1.14", "ratio", "As n=60 (SI wording)"),
    422: ("exponent_ratio_range_mixed", f2, "0.89 to 0.98", "ratio", "As n=61 (SI wording)"),
    423: ("exponent_ratio_range_warm_long_high_scales", f2, "0.52 to 0.68", "ratio", "As n=62 (SI wording)"),
    425: ("clock_ratio_range_all", f2, "0.37 to 0.54", "ratio", "As n=63 (SI wording)"),
    426: ("temp_ratio_range_all", f2, "0.08 to 0.45", "ratio", "As n=64 (SI wording)"),
    427: ("soc_ratio_range_all", f2, "0.03 to 0.20", "ratio", "As n=65 (SI wording)"),
    428: ("reference_soc_opposite_sign_static_vs_evolving_both_factors", hold, "holds", "true or false", "Whether, at the reference setting, the restricted-mean-life change from the SoC-slope multiplier has opposite signs in the static and evolving scenarios at both factors"),
    429: ("low_factor_some_operating_at_reference_and_mixed", hold, "holds", "true or false", "Whether some modules were operating at 25 years in a low-factor shape fleet at both the reference and the mixed setting"),
    98: ("rmst_change_range_reference_warm_mixed_both", f2, "0.77 to 2.49", "years", "Range over the reference, warm and mixed settings and both scenarios of restricted mean service life of the one-module collapsed fleet minus that of the 100-module varied fleet"),
    99: ("collapse1_rmst_equals_collapse100_rmst_all", hold, "holds", "true or false", "Whether the one-module collapsed fleet's restricted mean service life equals the 100-module identical fleet's (to 1e-9 year) at all four settings, both scenarios"),
    488: ("item2_claim_18_six_same", hold, "holds", "true or false", "Whether the 18 fleets of the cool/warm/mixed collapse check all completed, the six varied-fleet tables equal the calendar-shape source-shape tables byte for byte, and the single module equals the identical fleet's module in lifespan, final SoH and revenue (score_item2.py P-FC-1, P-FC-2)"),
    493: ("item2_predictions_held_count", lambda v: f"{v} of 5", "4 of 5", "predictions of 5", "Collapse-check expectations P-FC-1 to P-FC-5 held, re-scored by score_item2.py"),
    499: ("collapse_evolving_machines_distinct", lambda v: ", ".join(v), "Steve_Asus", "machine names", "Machine fields of the evolving collapse-fleet summaries"),
}
COND = {"shape": "Calendar-shape screen, 116 fleets of 100 modules, four backgrounds, factors 0.8 and 1.25; static fleets as stored (dispatch_window_end 21), evolving fleets rerun with dispatch_window_end 24 (open-evening rerun); scored by the unchanged score_screen_v2.py",
        "collapse": "Fleet-collapse check at the reference, cool, warm and mixed settings (ref100, collapse100, collapse1); static fleets as stored (dispatch_window_end 21), evolving fleets rerun with dispatch_window_end 24; scored by dated copies of score_item2.py and score_candidate1.py"}


def main() -> int:
    so, sn = oc.js(H / "shape_control_rescore.json"), oc.js(H / "shape_new_rescore.json")
    co = collapse_values(oc.js(H / "collapse_control" / "ITEM2_SCORED.json"), oc.js(H / "collapse_control" / "CANDIDATE1_RESULT.json"))
    cn = collapse_values(oc.js(H / "collapse_new" / "ITEM2_SCORED.json"), oc.js(H / "collapse_new" / "CANDIDATE1_RESULT.json"))
    D = {"note": "values derived by derive_shape_collapse_oe_20261217.py; 'october' from the October outputs, 'new' from the open-evening outputs",
         "inputs": {"october": [oc.rel(H / "shape_control_rescore.json"), oc.rel(H / "collapse_control/ITEM2_SCORED.json"), oc.rel(H / "collapse_control/CANDIDATE1_RESULT.json")],
                    "new": [oc.rel(H / "shape_new_rescore.json"), oc.rel(H / "collapse_new/ITEM2_SCORED.json"), oc.rel(H / "collapse_new/CANDIDATE1_RESULT.json")]},
         "october": {**shape_values(so), **co}, "new": {**shape_values(sn), **cn}}
    out = H / "DERIVED_shape_collapse.json"; oc.wjs(out, D); D = oc.js(out)
    cs, cc = oc.js(H / "CONTROL_shape.json"), oc.js(H / "CONTROL_collapse.json"); nv = oc.js(H / "NEW_shape_vs_stored.json")
    ctl_shape_ok, ctl_coll_ok = cs["passed"], cc["passed"]
    recs = []
    for n, (key, fmt, oct_printed, units, definition) in SPEC.items():
        is_shape = n not in (98, 99, 488, 493, 499)
        pv_oct, pv_new = fmt(D["october"][key]), fmt(D["new"][key])
        repro = pv_oct == oct_printed
        script = "SAGE sensitivity/_ops/calendar_shape_20261003/v2/score_screen_v2.py" if is_shape else ("SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005/score_candidate1.py + SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py"
                                                                                                     if n in (98, 99) else "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py" if n in (488, 493) else
                                                                                                     "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py + SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005/score_candidate1.py")
        ok = (ctl_shape_ok and nv["equals_SCORE_OPEN_EVENING_shape"]) if is_shape else ctl_coll_ok
        note = ""
        if n == 499:
            note = ("October text 'one workstation': the October collapse runs' machines were " + ", ".join(D["october"]["collapse_machines_distinct"]) +
                    "; the new evolving collapse runs' machines are " + ", ".join(D["new"]["collapse_evolving_machines_distinct"]) + ". Timings now come from different runs than the static ones; whether they share one workstation with the static runs: " +
                    str(D["new"]["collapse_machines_distinct"] == D["october"]["collapse_machines_distinct"]) + ".")
            repro = D["october"]["collapse_machines_distinct"] == ["Steve_Asus"] or len(D["october"]["collapse_machines_distinct"]) == 1
        if n in (165, 166):
            note = "The sentence is qualitative ('about as much', 'about half to two-thirds'); the value is the range it rests on. Mixed range for n=165 is n=61."
        if n == 488:
            note = ("The October scorer compared the single module with the first module of the identical fleet in lifespan, final SoH and revenue (end-of-life values), not per-day trajectories; "
                    "hourly_records_kept is 0, so no per-day records exist for either vintage. The 18 fleets are 9 stored static + 9 rerun evolving. New: fleets "
                    f"{D['new']['item2_fleets_ok']}, tables identical {D['new']['item2_ref100_identical_to_screen_table']} of 6, single equals module {D['new']['item2_collapse1_equals_collapse100_module_all']}.")
        if n == 493:
            note = "Held by prediction, new: " + json.dumps(D["new"]["item2_predictions_held"]) + "; October: " + json.dumps(D["october"]["item2_predictions_held"]) + ". P-FC-3 ratios now mix stored static timings with new evolving timings."
        if n == 412:
            note = "Over shape comparisons from the published law (axial and joint) only; low-against-high comparisons are excluded, as the SI sentence says 'from the source shape'."
        if n == 98:
            note = "Static values are the stored October ones (unchanged); evolving values from the rerun. Per setting: " + json.dumps(D["new"]["rmst_change_collapse1_minus_ref100"])
        if n == 58:
            note = f"Largest |change| {D['new']['cool_max_abs_final_soh_change_vs_source']} (October {D['october']['cool_max_abs_final_soh_change_vs_source']})."
        if n == 428:
            note = "Signed changes, new: " + json.dumps(D["new"]["reference_soc_rmst_signed_change"]) + "; October: " + json.dumps(D["october"]["reference_soc_rmst_signed_change"])
        if n == 429:
            note = "Operating modules at 25 years in low-factor fleets, new: " + json.dumps(D["new"]["low_factor_operating_modules"])
        recs.append({"n": n, "status": "computed", "reason": "", "script": script, "wrapper": oc.rel(H / ("rescore_shape_oe_20261217.py" if is_shape else "collapse_oe_20261217.py")) + " + " + oc.rel(__file__),
                     "derivation": f"derived_from_script_output: {key} in {oc.rel(__file__)} (same function applied to the October output reproduces the October printed text: {repro})",
                     "output_file": oc.rel(out), "json_path": oc.pointer("new", key), "control_script": script.split(" + ")[0], "control_passed": bool(ok and repro),
                     "october_value_same_derivation": D["october"][key], "printed_october_same_derivation": pv_oct, "october_printed_expected": oct_printed, "october_reproduces_printed": repro,
                     "units": units, "definition": definition, "operating_condition": COND["shape" if is_shape else "collapse"], "printed_new": pv_new,
                     "changed_at_printed_precision_family": pv_new != pv_oct, "note": note})
    recs.append({"n": 406, "status": "computed", "reason": "", "script": "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py + SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005/score_candidate1.py",
                 "wrapper": oc.rel(H / "collapse_oe_20261217.py"), "derivation": f"derived_from_script_output: ref100_identical_to_source_shape_table_all_four_settings in {oc.rel(__file__)}",
                 "output_file": oc.rel(out), "json_path": oc.pointer("new", "ref100_identical_to_source_shape_table_all_four_settings"), "control_script": "SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py",
                 "control_passed": ctl_coll_ok, "october_value_same_derivation": D["october"]["ref100_identical_to_source_shape_table_all_four_settings"], "units": "true or false",
                 "definition": "Whether, at all four settings with evolving prices and the window ending at 24, the unmodified-parameter 100-module fleet (ref100, no calendar-coefficient overrides) has a fleet table byte-identical to the shape screen's source-shape fleet (the five calendar coefficients passed as overrides at multiplier 1)",
                 "operating_condition": COND["collapse"], "printed_new": "the five-module multiplier-1 pre-check was NOT repeated; 100-module equality holds" if D["new"]["ref100_identical_to_source_shape_table_all_four_settings"] else "not repeated; 100-module equality fails",
                 "changed_at_printed_precision_family": None,
                 "note": ("FACT: the SI's pre-checks (five-module fleets, multiplier 1 reproduces the unmodified simulator, two machines identical, the 1.25 run identical on two machines, every calendar-law call receiving the changed coefficients, the 0-60 C grid) "
                          "were not repeated for the window-24 rerun: the package's control/ and control_dell-17/ folders hold only the three limit-21 campaign controls (one module, five modules, training setting 154) of PLAN.md, JOBS.json has no shape pre-check jobs, "
                          "and the rerun went through validation_runner.one_v, not the October dell_screen_runner whose recorder checked every calendar-law call. What does exist at window 24 is this 100-module equality at all four settings, "
                          "which shows the coefficient overrides at multiplier 1 reproduce the unmodified parameters in full fleets. The grid check is a property of the coefficients, not of the dispatch window. The SI sentence needs rewording or a new pre-check.")})
    recs.append({"n": 498, "status": "skipped", "reason": "text change: the caveat describes the October cool evolving timing overlap; the new cool evolving collapse run is a different run (see n=499 for machines)",
                 "script": "", "wrapper": "", "derivation": "", "output_file": "", "json_path": "", "control_script": "", "control_passed": None, "october_value_same_derivation": None,
                 "units": "", "definition": "", "operating_condition": "", "printed_new": "", "note": ""})
    controls = [{"script": cs["script"], "original_sha256": cs["original_sha256"], "wrapper": cs["wrapper"], "october_inputs": cs["october_inputs"], "compared_against": cs["compared_against"],
                 "values_compared": cs["values_compared"], "mismatches": cs["mismatches"], "tolerance": cs["tolerance"], "passed": cs["passed"],
                 "note": f"New run: design equals analysis/SHAPE_DESIGN_OPEN_EVENING.json {nv['design_equals_analysis_SHAPE_DESIGN_OPEN_EVENING']}; result equals analysis/SCORE_OPEN_EVENING.json['shape'] {nv['equals_SCORE_OPEN_EVENING_shape']} ({nv['n_mismatches']} mismatches); runs ok {nv['runs_ok']} of {nv['jobs']}."}]
    for c in cc["comparisons"]:
        controls.append({k: c[k] for k in ("script", "original_sha256", "wrapper", "october_inputs", "compared_against", "values_compared", "mismatches", "tolerance", "passed")} | {"note": "output " + c["output"]})
    controls.append({"script": oc.rel(__file__), "original_sha256": oc.sha(__file__), "wrapper": oc.rel(__file__), "october_inputs": "October outputs of the controls above",
                     "compared_against": ["inventory old_value (the October printed text)"], "values_compared": len(SPEC), "mismatches": [f"n={r['n']}: {r['printed_october_same_derivation']!r} vs {r['october_printed_expected']!r}" for r in recs if r.get("october_reproduces_printed") is False],
                     "tolerance": "printed text equality", "passed": all(r.get("october_reproduces_printed", True) for r in recs), "note": "new_code: paragraph-level derivations over the October scorers' outputs"})
    oc.wjs(H / "FAMILY_RESULTS.json", {**oc.family_header("shape_collapse"), "controls": controls, "records": sorted(recs, key=lambda r: r["n"])})
    for r in sorted(recs, key=lambda r: r["n"]):
        print(r["n"], r["status"], r.get("october_reproduces_printed"), repr(r.get("printed_october_same_derivation")), "->", repr(r["printed_new"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
