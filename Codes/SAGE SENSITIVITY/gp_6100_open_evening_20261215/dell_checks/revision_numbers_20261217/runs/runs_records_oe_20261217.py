# -*- coding: utf-8 -*-
"""Family "runs", step 2 (2026-12-17, DELL-17): builds VALUES_RUNS.json and FAMILY_RESULTS.json from the outputs of
runs_family_oe_20261217.py (run that first). Every value is read by code from those output files; the same derivation is applied to the
October control outputs and recorded beside it. Also new_code pairing_detail(): how large the module-level pairing differences are.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import oe_common_20261217 as C  # noqa: E402

FAM = HERE / "runs_family_oe_20261217.py"
V1 = "SAGE sensitivity/_ops/review_loop2_20261003/verify/v1_fleets_design_pairs.py"
VAC = "SAGE sensitivity/_ops/review3_response_20261003/verify_archive_counts.py"
INV = {e["n"]: e for e in C.js(C.PKG / "dell_checks" / "revision_inventory_20261217" / "INVENTORY.json")["entries"]}
CTL = {c["script"]: c for c in C.js(HERE / "CONTROLS_RUNS.json")}
CK = {k.split(" ")[0]: k for k in C.js(HERE / "v1_new" / "v1_result.json")["checks"]}   # "P1" -> full check name
DIRS = {"new": "v1_new", "october": "v1_october_control"}
COLS = ("id", "asset_seed", "vertical_pos", "quality_factor", "quality_z")


def pairing_detail(evolving_dir: Path) -> dict:
    """new_code: per pair of the 660 campaign settings, whether module id, asset seed and rack position are equal exactly, and the largest
    absolute and relative differences of the quality factor and quality z (the manufacturing draws)."""
    d = C.js(C.G / "DESIGN.json")
    names = [p["name"] for p in d["points"] if p["role"] == "val" or p["index"] < 600]
    exact, ulp, other, mx = 0, [], [], {"quality_factor": 0.0, "quality_z": 0.0}
    mrel, modules = 0.0, 0
    for p in names:
        a = pd.read_csv(C.G / "runs_static" / f"fleet_static_{p}.csv", float_precision="round_trip")
        b = pd.read_csv(evolving_dir / f"fleet_evolving_{p}.csv", float_precision="round_trip")
        ints = all(np.array_equal(a[c].to_numpy(), b[c].to_numpy()) for c in ("id", "asset_seed", "vertical_pos"))
        fa, fb = a[["quality_factor", "quality_z"]].to_numpy(float), b[["quality_factor", "quality_z"]].to_numpy(float)
        same = (fa == fb) | (np.isnan(fa) & np.isnan(fb))
        if ints and same.all():
            exact += 1
            continue
        diff = np.where(same, 0.0, np.abs(fa - fb))
        rel = np.where(same, 0.0, diff / np.maximum(np.abs(fa), 1e-300))
        mx["quality_factor"] = max(mx["quality_factor"], float(diff[:, 0].max())); mx["quality_z"] = max(mx["quality_z"], float(diff[:, 1].max()))
        mrel = max(mrel, float(rel[:, 0].max()))
        modules += int((~same).any(axis=1).sum())
        (ulp if ints else other).append(p)
    return {"pairs": len(names), "pairs_identical_in_all_five_columns": exact, "pairs_with_identical_id_seed_rack_but_quality_draws_differing": len(ulp),
            "pairs_with_id_seed_or_rack_differing": len(other), "modules_with_a_quality_draw_differing": modules,
            "max_abs_difference_quality_factor": mx["quality_factor"], "max_abs_difference_quality_z": mx["quality_z"], "max_relative_difference_quality_factor": mrel,
            "differing_pairs": ulp + other}


def v1(kind: str) -> dict:
    return C.js(HERE / DIRS[kind] / "v1_result.json")


def values(kind: str) -> dict:
    r, ac, dr = v1(kind), C.js(HERE / DIRS[kind] / "archive_counts.json"), C.js(HERE / "DERIVED_RUNS.json")
    z = dr["zero_difference"][kind]
    pdx = pairing_detail(C.G / "runs_evolving" if kind == "october" else C.PKG / "runs_evolving")
    ok = lambda c: r["checks"][CK[c]]["ok"]  # noqa: E731
    v = {
        "70": {"zero_difference_settings": z["zero_difference_settings"], "share_percent": 100 * z["share_of_600"],
               "every_module_reached_25_years_in_both_scenarios_at_exactly_these_settings": z["zero_difference_settings_are_exactly_the_all_operating_in_both"],
               "v1_table4_share_zero_rmst_times_600": r["table4"]["Restricted mean service life (years)"]["share_zero"] * 600},
        "96": z["zero_difference_settings"],
        "105": {"no_breakin_loss_and_no_gate_day_B1": ok("B1"), "detail": r["checks"][CK["B1"]]["detail"]},
        "106": {"P1_identical_id_seed_rack_quality_in_all_660_pairs": ok("P1"), "P2_stored_pairing_keys_equal": ok("P2"), "P3_same_seeds": ok("P3"), **{k: w for k, w in pdx.items() if k != "differing_pairs"}},
        "107": {"R1_responses": ok("R1"), "R2_closed_form_variances": ok("R2"), "R3_bootstrap_variances": ok("R3"), "F3_censoring_flags": ok("F3"), "fleets": 1320},
        "109": ac["evolving"]["majority_operating_training"],
        "183": None, "184": None,
        "339": None,
        "340": r["elapsed"]["worker_hours"], "341": r["elapsed"]["mean_minutes_per_fleet"],
        "344": r["hold_steps_total"],
        "345": {"share_percent": 100 * r["hold_steps_total"] / r["calendar_steps_total"], "calendar_steps": r["calendar_steps_total"]},
        "346": r["hold_fleets"],
    }
    v["313"] = v["105"]; v["347"] = v["105"]; v["314"] = v["106"]; v["322"] = v["107"]
    if kind == "new":
        sc, cc = dr["discharge_energy_screen"], dr["coordinate_check"]
        v["183"] = {"preflight_screen_passes_everywhere": sc["preflight_static_discharge_screen_passes_everywhere"],
                    "new_evolving_summaries_screen_identical_to_stored": sc["new_screen_identical_to_stored_in_every_summary"], "new_screen_passes_in_every_summary": sc["new_screen_passes_in_every_summary"]}
        v["184"] = sc["preflight_min_screen_margin_kwh"]
        v["339"] = {"holdout_seeds_checked": cc["new_points_checked"], "all_identical": cc["new_all_identical"],
                    "equals_october_with_all_overrides_fingerprint_at_its_three_points": all(cc["new_equals_october_with_all_overrides_at_its_three_points"].values())}
    else:
        v["183"] = {"preflight_screen_passes_everywhere": dr["discharge_energy_screen"]["preflight_static_discharge_screen_passes_everywhere"]}
        v["184"] = dr["discharge_energy_screen"]["preflight_min_screen_margin_kwh"]
        v["339"] = {"all_identical": dr["coordinate_check"]["october_control_all_identical"], "points": 3}
    return v


def printed(n: int, x) -> str:
    if n == 70: return f"{x['zero_difference_settings']} ({x['share_percent']:.1f}%)"
    if n in (96, 109, 346): return str(x)
    if n in (105, 313, 347): return "never active" if x["no_breakin_loss_and_no_gate_day_B1"] else "ACTIVE in some module"
    if n in (106, 314): return "identical in all 660 pairs" if x["P1_identical_id_seed_rack_quality_in_all_660_pairs"] else (
        f"identical in {x['pairs_identical_in_all_five_columns']} of 660 pairs; ids, asset seeds and rack positions identical in all 660; quality draws differ by at most "
        f"{x['max_abs_difference_quality_z']:.1e} (z) in {x['pairs_with_identical_id_seed_rack_but_quality_draws_differing']} pairs")
    if n in (107, 322): return "reproduced" if all(x[k] for k in ("R1_responses", "R2_closed_form_variances", "R3_bootstrap_variances")) else "NOT reproduced"
    if n == 183: return "screen passes" if all(v for k, v in x.items()) else "screen FAILS or changed"
    if n == 184: return f"{x:.2f} kWh"
    if n == 339: return "identical" if x["all_identical"] else "NOT identical"
    if n == 340: return f"{x:,.0f}"
    if n == 341: return f"{x:.1f}"
    if n == 344: return f"{x:,d}"
    if n == 345: return f"{x['share_percent']:.4f}%; {x['calendar_steps'] / 1e9:.1f} billion"
    raise KeyError(n)


META = {  # n: (script, control script key, units, definition, operating condition, derivation, note)
    70: (V1, V1, "count (percent)", "Number (share) of the 600 training settings at which evolving minus static restricted mean service life is exactly zero, and whether these are exactly the settings where every module of both fleets was operating at 25 years",
         "600 first-block training pairs; static as stored (limit 21:00), evolving rerun with dispatch_window_end 24", "derived_from_script_output: zero_diff() over v1_fleet_table.csv (new_code, October control 88, 14.7%, explanation true); cross-checked with v1 table4 share_zero", ""),
    96: (V1, V1, "count", "Training settings with exactly zero difference in restricted mean service life (Figure 3 tallest bar)", "as n=70", "derived_from_script_output: zero_diff() over v1_fleet_table.csv", ""),
    105: (V1, V1, "boolean", "v1 check B1: no module accumulated break-in loss and no module-day met the break-in gate, over the 1,320 campaign fleets (660 static as stored, 660 evolving rerun)", "1,320 first-block fleets", "script_output: v1_result.json check B1", ""),
    106: (V1, V1, "pairs", "v1 checks P1-P3 (module id, asset seed, rack position, quality factor and quality z equal across the static and evolving fleet of every pair) with the size of any difference",
          "660 campaign pairs (600 training + 60 holdout)", "script_output: v1_result.json P1-P3; difference sizes from pairing_detail() (new_code, October control: 660 identical)",
          "The 105 evolving fleets run on Lawrencium nodes carry quality draws that differ from the static fleet's in the last bits (floating-point, cross-machine); ids, seeds and rack positions are identical. The sentence 'identical' is false at full precision."),
    107: (V1, V1, "boolean", "v1 checks R1-R3: the seven stored responses, four closed-form variances and three bootstrap variances recomputed from the 100-module records of every fleet agree with every stored summary", "1,320 first-block fleets", "script_output: v1_result.json R1, R2, R3", ""),
    109: (VAC, VAC, "count", "Evolving training settings (of 600) with more than half the fleet operating at 25 years", "600 evolving training fleets, dispatch_window_end 24", "script_output: archive_counts.json evolving.majority_operating_training (from the v1 fleet table)", ""),
    183: ("SAGE sensitivity/gp_6100_total_loss_20260929/gp_campaign_6100.py", "new_code: screen()", "boolean", "Pre-run discharge-energy screen passes at every design setting; window-independence shown by the screen recorded in every new evolving summary equalling the stored one",
          "pre-run check over the 1,260 design points, both arms", "stored PREFLIGHT.json (pre-run, unchanged) + new_code comparison of mapping_report.discharge_energy_screen old vs new in all 660 evolving summaries", "The screen is computed from parameter mapping before any run and does not involve the dispatch window."),
    184: ("SAGE sensitivity/gp_6100_total_loss_20260929/gp_campaign_6100.py", "new_code: screen()", "kWh", "Smallest excess of available discharge energy at retirement over requested daily discharge energy among the design settings checked before the runs",
          "pre-run check over the 1,260 design points, both arms", "stored PREFLIGHT.json min_screen_margin_kwh (unchanged input; per-run screen identical old vs new)",
          "Not recomputed: window-independent pre-run quantity. The minimum over only the 660 evolving campaign summaries is a different quantity (DERIVED_RUNS.json discharge_energy_screen.new_min_margin_over_660_evolving_runs)."),
    339: ("SAGE sensitivity/gp_6100_total_loss_20260929/asus_lane_sage27/price_summaries.py", "new_code: coordinate_check()", "boolean", "Market and weather fingerprint generated with every override of the design point (dispatch_window_end 24 included) equals the reference-coordinate regeneration with the same seed",
          "60 evolving holdout seeds (October check: 3 points); static unchanged", "new_code: env_evolving_val_*.json market_weather_sha256 (written by the runs' environment recorder) against price_summaries_evolving.csv", "No environment was generated here; the fingerprints were recorded by the rerun itself."),
    340: (V1, V1, "worker-hours", "Sum of recorded elapsed seconds of the 1,320 campaign fleet jobs / 3600", "660 static (Asus, October) + 660 evolving rerun (machine mix in DERIVED_RUNS.json machines)", "script_output: v1_result.json elapsed.worker_hours",
          "Evolving reruns ran on Steve_Asus (555) and Lawrencium nodes n0015/n0012/n0031/n0059 (105); 'on the machine used' is no longer one machine."),
    341: (V1, V1, "minutes", "Mean recorded elapsed minutes per campaign fleet job", "as n=340", "script_output: v1_result.json elapsed.mean_minutes_per_fleet", "Mixed machines, see n=340."),
    344: (V1, V1, "module calendar steps", "Total module calendar steps at which the continuation rule held accumulated loss unchanged", "1,320 campaign fleets", "script_output: v1_result.json hold_steps_total", ""),
    345: (V1, V1, "percent; steps", "Held steps as a percentage of all module calendar steps, and the total calendar steps", "1,320 campaign fleets", "derived_from_script_output: 100*hold_steps_total/calendar_steps_total", ""),
    346: (V1, V1, "fleets", "Fleets (of 1,320) with at least one held step", "1,320 campaign fleets", "script_output: v1_result.json hold_fleets", ""),
}
for a, b in ((313, 105), (347, 105), (314, 106), (322, 107)):
    META[a] = META[b]


def main() -> int:
    vn, vo = values("new"), values("october")
    C.wjs(HERE / "VALUES_RUNS.json", {"what": "one value per inventory entry n, built by runs_records_oe_20261217.py from the family's output files",
                                      "new": vn, "october_same_derivation": vo})
    recs = []
    vfile = C.rel(HERE / "VALUES_RUNS.json")
    for n, (script, ckey, units, definition, cond, deriv, note) in sorted(META.items()):
        ctl = next(c for c in CTL.values() if c["script"] == C.rel(C.CODES / script) or c["script"].startswith(ckey)) if not ckey.startswith("SAGE") else CTL[C.rel(C.CODES / ckey)]
        recs.append({"n": n, "status": "computed", "reason": "", "script": C.rel(C.CODES / script), "wrapper": C.rel(FAM) + " ; " + C.rel(Path(__file__)), "derivation": deriv,
                     "output_file": vfile, "json_path": C.pointer("new", str(n)), "control_script": ctl["script"], "control_passed": ctl["passed"],
                     "october_value_same_derivation": vo[str(n)], "units": units, "definition": definition, "operating_condition": cond,
                     "printed_new": printed(n, vn[str(n)]), "printed_october_same_derivation": printed(n, vo[str(n)]), "old_value": INV[n]["old_value"], "note": note})
    recs.append({"n": 323, "status": "skipped", "reason": "The independent table reproduction (d4_tables_check.py) compares the printed tables of the manuscript with a recomputation. "
                 "The tables have not been revised for the rerun yet, so there is nothing to reproduce; repeat it after the parent session regenerates Tables 1-4 and S3-S8.",
                 "script": "SAGE sensitivity/_ops/claude_review4_20261003/verify/d4_tables_check.py", "wrapper": "", "derivation": "", "output_file": "", "json_path": "", "control_script": "",
                 "control_passed": None, "october_value_same_derivation": None, "units": "", "definition": "Separately written code reproduced every printed value in Tables 1 to 4 and S3 to S8",
                 "operating_condition": "", "printed_new": "", "old_value": INV[323]["old_value"], "note": ""})
    # read back every value by pointer: the record must name a value that exists
    for r in recs:
        if r["status"] == "computed":
            assert C.read_value(r["output_file"], r["json_path"]) == vn[str(r["n"])]
    po = vo["106"]
    pctl = {"script": "new_code: pairing_detail() in " + C.rel(Path(__file__)), "original_sha256": None, "wrapper": C.rel(Path(__file__)),
            "october_inputs": "gp_6100_total_loss_20260929/runs_static and runs_evolving fleet tables", "compared_against": ["v1 check P1 on the October runs (stored v1_result.json: ok) and the printed claim: identical in all 660 pairs"],
            "values_compared": 2, "mismatches": [] if (po["pairs_identical_in_all_five_columns"] == 660 and po["P1_identical_id_seed_rack_quality_in_all_660_pairs"]) else [str(po)],
            "tolerance": "exact", "passed": po["pairs_identical_in_all_five_columns"] == 660 and po["P1_identical_id_seed_rack_quality_in_all_660_pairs"], "note": "sizes the module-level differences that v1 P1 reports only as a count"}
    fam = {**C.family_header("runs"), "controls": list(CTL.values()) + [pctl], "records": recs}
    C.wjs(HERE / "FAMILY_RESULTS.json", fam)
    for r in recs:
        print(r["n"], r["status"], r["control_passed"], "| old", r["old_value"], "| new", r["printed_new"], "| Oct same derivation", r.get("printed_october_same_derivation"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
