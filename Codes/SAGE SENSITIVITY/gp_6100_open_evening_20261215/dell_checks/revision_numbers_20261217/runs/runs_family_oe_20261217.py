# -*- coding: utf-8 -*-
"""Family "runs" of the revision numbers (2026-12-17, DELL-17): counts and sums over the 660 static (October, unchanged) and 660
evolving (open-evening rerun, dispatch_window_end 24) campaign fleets.

October scripts run here, each first on the October inputs (known-answer control) and then re-pointed at the new evolving runs:
  1 _ops/review_loop2_20261003/verify/v1_fleets_design_pairs.py   (dated copy v1_fleets_design_pairs_oe_20261217.py: run folders and
    output folder from environment variables; everything else unchanged). Supplies reconstruction R1-R3, pairing P1-P3, break-in B1,
    hold steps B2, elapsed times B3, majority operating B4, the Table-4 paired differences (share of zero differences) and the fleet table.
  2 _ops/review3_response_20261003/verify_archive_counts.py         (dated copy: fleet table and fit archive from environment variables,
    output path redirected, and its three hard-coded October assertions turned into recorded booleans, because they assert the October
    answers). Supplies the count of training settings with more than half the fleet operating.
Plus new_code, each with its October known answer:
  3 zero-difference settings and whether every module reached 25 years in both runs at exactly those settings (from the v1 fleet table).
  4 the archived coordinate check (price_summaries.py --coordinate-check compared, per design point, the market and weather fingerprint
    with every override applied against the reference-coordinate regeneration). The new runs recorded that fingerprint for every fleet
    (env_evolving_*.json, written by the original environment recorder with all overrides, dispatch_window_end 24 included); here it is
    compared with the stored reference regeneration (price_summaries_evolving.csv) at all 60 holdout seeds. No environment is generated.
  5 the pre-run discharge-energy screen: printed from PREFLIGHT.json (a parameter-mapping check made before any run, before the window
    existed as a varied setting). Shown window-independent by comparing the screen each new evolving summary recorded with the stored one.
  6 machine mix and per-machine elapsed time of the evolving reruns (summary field "machine").
Run from Codes with _env/dv/Scripts/python.exe. Reads only; writes into this folder.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import oe_common_20261217 as C  # noqa: E402

PY = C.CODES / "_env" / "dv" / "Scripts" / "python.exe"
V1 = C.OPS / "review_loop2_20261003" / "verify" / "v1_fleets_design_pairs.py"
V1_SHA = "0aa8afa7961e11dc564a748ea391c4cc9f606f3622a4b08f1e47fcc2e86585ca"
VAC = C.OPS / "review3_response_20261003" / "verify_archive_counts.py"
VAC_SHA = "9af6c78411a134182683e079d4fd9be54fe82ad7bccb095729c6ad57326d4a11"
NEW_EVOLVING_RUNS = C.PKG / "runs_evolving"
OCT = {"static": C.G / "runs_static", "evolving": C.G / "runs_evolving"}
NEW = {"static": C.G / "runs_static", "evolving": NEW_EVOLVING_RUNS}
OUT = {"october": HERE / "v1_october_control", "new": HERE / "v1_new"}
INV = C.js(C.PKG / "dell_checks" / "revision_inventory_20261217" / "INVENTORY.json")
INVE = {e["n"]: e for e in INV["entries"]}


def dated_copies() -> tuple[Path, Path]:
    v1 = C.make_dated_copy(V1, [
        ('HERE = os.path.dirname(os.path.abspath(__file__))\nSENS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))\n',
         'HERE = os.environ["OE_OUT"]                       # oe_20261217: output folder\nSENS = os.environ["OE_SENS"]                      # oe_20261217: the SAGE sensitivity folder\n'
         'RUNS = {"static": os.environ["OE_RUNS_STATIC"], "evolving": os.environ["OE_RUNS_EVOLVING"]}   # oe_20261217: run folders\n'),
        ('    rd = os.path.join(CAMP, f"runs_{arm}")\n    if glob.glob', '    rd = RUNS[arm]\n    if glob.glob'),
        ('        rd = os.path.join(CAMP, f"runs_{arm}")\n        run = ', '        rd = RUNS[arm]\n        run = '),
    ], V1_SHA, HERE)
    vac = C.make_dated_copy(VAC, [
        ("O=Path(__file__).resolve().parent\nS=O.parents[1]\nF=S/'gp_6100_total_loss_20260929/fits/first_block_20261003_094347'\nfleet=O.parent/'review_loop2_20261003/verify/v1_fleet_table.csv'\n",
         "import os  # oe_20261217\nO=Path(os.environ['OE_OUT'])  # oe_20261217: output folder\nS=Path(os.environ['OE_SENS'])\nF=Path(os.environ['OE_FIT'])  # oe_20261217: registered-rule fit archive\nfleet=Path(os.environ['OE_FLEET_TABLE'])  # oe_20261217\n"),
        ("assert [out[a]['p05']['above_upper'] for a in ['static','evolving']]==[5,7]\nassert [out[a]['sd']['below_zero'] for a in ['static','evolving']]==[6,8]\nassert [out[a]['majority_operating_training'] for a in ['static','evolving']]==[204,228]\n",
         "out['october_assertions_oe_20261217']={'p05_above_upper_5_7':[out[a]['p05']['above_upper'] for a in ['static','evolving']]==[5,7],'sd_below_zero_6_8':[out[a]['sd']['below_zero'] for a in ['static','evolving']]==[6,8],'majority_204_228':[out[a]['majority_operating_training'] for a in ['static','evolving']]==[204,228]}  # oe_20261217: recorded, not asserted\n"),
        ("print('Archive counts verified: p05 above 25 = 5/7; spread below 0 = 6/8; majority operating = 204/228.')",
         "print('Archive counts written (oe_20261217):', json.dumps({a: out[a]['majority_operating_training'] for a in ['static','evolving']}), out['october_assertions_oe_20261217'])"),
    ], VAC_SHA, HERE)
    return v1, vac


def run(script: Path, env_extra: dict, log: Path) -> None:
    env = {**os.environ, **{k: str(v) for k, v in env_extra.items()}}
    with open(log, "w", encoding="utf-8") as fh:
        r = subprocess.run([str(PY), str(script)], cwd=str(C.CODES), env=env, stdout=fh, stderr=subprocess.STDOUT)
    assert r.returncode == 0, f"{script.name} failed, see {log}"


def zero_diff(table: Path) -> dict:
    """new_code: settings among the 600 training pairs where the rmst difference is exactly zero, and whether every module was still
    operating at 25 years in BOTH runs at exactly those settings (the sentence's explanation)."""
    rows = list(csv.DictReader(table.open(encoding="utf-8-sig", newline="")))
    tr = {}
    for r in rows:
        if r["role"] == "tr" and int(float(r["index"])) < 600:
            tr.setdefault(r["point"], {})[r["arm"]] = r
    assert len(tr) == 600 and all(len(v) == 2 for v in tr.values())
    zero = sorted(p for p, v in tr.items() if float(v["evolving"]["rmst_years"]) - float(v["static"]["rmst_years"]) == 0.0)
    allop = sorted(p for p, v in tr.items() if float(v["evolving"]["frac_operating_at_horizon"]) == 1.0 and float(v["static"]["frac_operating_at_horizon"]) == 1.0)
    return {"zero_difference_settings": len(zero), "share_of_600": len(zero) / 600, "all_operating_in_both_settings": len(allop),
            "zero_difference_settings_are_exactly_the_all_operating_in_both": zero == allop, "zero_but_not_all_operating": sorted(set(zero) - set(allop)),
            "all_operating_but_not_zero": sorted(set(allop) - set(zero))}


def coordinate_check() -> dict:
    ps = C.G / "asus_lane_sage27" / "price_summaries"
    ref = {r["source"]: r["market_weather_sha256"] for r in csv.DictReader((ps / "price_summaries_evolving.csv").open(encoding="utf-8", newline=""))}
    old = C.js(ps / "PRICE_SUMMARIES_evolving.json")["coordinate_check"]
    # control: the October check's own three points (fingerprint with all overrides against the reference regeneration)
    ctl = [{"point": p["point"], "identical": p["with_all_overrides"] == ref[p["point"]] == p["at_reference_coordinates"]} for p in old["points"]]
    new = []
    for k in range(60):
        name = f"val_{k:04d}"
        e = C.js(NEW_EVOLVING_RUNS / f"env_evolving_{name}.json")
        s = C.js(NEW_EVOLVING_RUNS / f"summary_evolving_{name}.json")
        assert s["overrides"].get("dispatch_window_end") == 24
        new.append({"point": name, "with_all_overrides_window_24": e["market_weather_sha256"], "at_reference_coordinates": ref[name],
                    "identical": e["market_weather_sha256"] == ref[name]})
    same_as_october_override_run = {p["point"]: C.js(NEW_EVOLVING_RUNS / f"env_evolving_{p['point']}.json")["market_weather_sha256"] == p["with_all_overrides"] for p in old["points"]}
    return {"october_control_points": ctl, "october_control_all_identical": all(x["identical"] for x in ctl) and old["all_identical"] is True,
            "new_points_checked": len(new), "new_all_identical": all(x["identical"] for x in new), "new_not_identical": [x["point"] for x in new if not x["identical"]],
            "new_equals_october_with_all_overrides_at_its_three_points": same_as_october_override_run, "points": new}


def screen() -> dict:
    pre = C.js(C.G / "PREFLIGHT.json")
    per = []
    for f in sorted(NEW_EVOLVING_RUNS.glob("summary_evolving_*.json")):
        n = C.js(f)["mapping_report"]["discharge_energy_screen"]
        o = C.js(C.G / "runs_evolving" / f.name)["mapping_report"]["discharge_energy_screen"]
        per.append({"run": f.stem, "same": n == o, "passes": n["passes"], "margin_kwh": n["margin_kwh"]})
    return {"preflight_static_discharge_screen_passes_everywhere": pre["static_discharge_screen_passes_everywhere"], "preflight_min_screen_margin_kwh": pre["min_screen_margin_kwh"],
            "preflight_written": pre["written"], "new_evolving_summaries": len(per), "new_screen_identical_to_stored_in_every_summary": all(x["same"] for x in per),
            "new_screen_passes_in_every_summary": all(x["passes"] for x in per), "new_min_margin_over_660_evolving_runs": min(x["margin_kwh"] for x in per),
            "differing_runs": [x["run"] for x in per if not x["same"]]}


def machines() -> dict:
    out = {}
    for arm, d in (("static", C.G / "runs_static"), ("evolving", NEW_EVOLVING_RUNS)):
        c, s = Counter(), Counter()
        for f in d.glob(f"summary_{arm}_*.json"):
            j = C.js(f); c[j.get("machine")] += 1; s[j.get("machine")] += float(j["seconds"])
        out[arm] = {"fleets_by_machine": dict(c), "hours_by_machine": {k: v / 3600 for k, v in s.items()}, "mean_minutes_by_machine": {k: s[k] / c[k] / 60 for k in c}}
    return out


def pair_key_mismatch_detail(new_result: dict) -> dict:
    """For the reviewer: whether the stored pairing hash disagreement goes with a module-level difference (P1) or only with the hash."""
    T = list(csv.DictReader((OUT["new"] / "v1_fleet_table.csv").open(encoding="utf-8-sig", newline="")))
    by = {}
    for r in T:
        by.setdefault(r["point"], {})[r["arm"]] = r["pair_key"]
    diff = sorted(p for p, v in by.items() if v["static"] != v["evolving"])
    mach = Counter(C.js(NEW_EVOLVING_RUNS / f"summary_evolving_{p}.json").get("machine") for p in diff)
    return {"pairing_hash_differs": len(diff), "by_machine": dict(mach), "P1_module_level_pairing": new_result["checks"]["P1 all 660 pairs have identical id, asset seed, rack position, quality factor and quality z across arms"]}


def main() -> int:
    v1, vac = dated_copies()
    base = {"OE_SENS": C.SENS}
    for k in OUT:
        OUT[k].mkdir(parents=True, exist_ok=True)
    run(v1, {**base, "OE_OUT": OUT["october"], "OE_RUNS_STATIC": OCT["static"], "OE_RUNS_EVOLVING": OCT["evolving"]}, OUT["october"] / "run.log")
    run(v1, {**base, "OE_OUT": OUT["new"], "OE_RUNS_STATIC": NEW["static"], "OE_RUNS_EVOLVING": NEW["evolving"]}, OUT["new"] / "run.log")
    run(vac, {**base, "OE_OUT": OUT["october"], "OE_FIT": C.G / "fits" / C.OCT_REG, "OE_FLEET_TABLE": OUT["october"] / "v1_fleet_table.csv"}, OUT["october"] / "vac.log")
    run(vac, {**base, "OE_OUT": OUT["new"], "OE_FIT": C.NEWFITS / C.NEW_REG, "OE_FLEET_TABLE": OUT["new"] / "v1_fleet_table.csv"}, OUT["new"] / "vac.log")

    # ---- controls
    controls = []
    stored_v1 = C.OPS / "review_loop2_20261003" / "verify" / "v1_result.json"
    a, b = C.js(OUT["october"] / "v1_result.json"), C.js(stored_v1)
    d = C.differences(a, b, 1e-12, skip=("machine",))
    rows_new = list(csv.DictReader((OUT["october"] / "v1_fleet_table.csv").open(encoding="utf-8-sig", newline="")))
    rows_old = list(csv.DictReader((C.OPS / "review_loop2_20261003" / "verify" / "v1_fleet_table.csv").open(encoding="utf-8-sig", newline="")))
    td = C.differences(rows_new, rows_old, 0)
    controls.append({"script": C.rel(V1), "original_sha256": V1_SHA, "wrapper": C.rel(HERE / "runs_family_oe_20261217.py") + " + " + C.rel(v1),
                     "october_inputs": "gp_6100_total_loss_20260929/runs_static and runs_evolving (limit 21)",
                     "compared_against": [C.rel(stored_v1), C.rel(C.OPS / "review_loop2_20261003" / "verify" / "v1_fleet_table.csv")],
                     "values_compared": C.count_leaves(a, skip=("machine",)) + len(rows_old) * len(rows_old[0]), "mismatches": (d + td)[:20], "tolerance": "1e-12 relative for v1_result.json; exact string equality for every cell of v1_fleet_table.csv",
                     "passed": not d and not td, "note": "every check verdict, count and Table-4 statistic of v1_result.json, and the 1,320-row fleet table"})
    va, vb = C.js(OUT["october"] / "archive_counts.json"), C.js(C.OPS / "review3_response_20261003" / "archive_counts.json")
    vd = C.differences({k: v for k, v in va.items() if k in ("static", "evolving")}, {k: v for k, v in vb.items() if k in ("static", "evolving")}, 0)
    controls.append({"script": C.rel(VAC), "original_sha256": VAC_SHA, "wrapper": C.rel(HERE / "runs_family_oe_20261217.py") + " + " + C.rel(vac),
                     "october_inputs": "the control's own v1_fleet_table.csv (October runs) and fits/first_block_20261003_094347",
                     "compared_against": [C.rel(C.OPS / "review3_response_20261003" / "archive_counts.json")], "values_compared": C.count_leaves({k: va[k] for k in ("static", "evolving")}),
                     "mismatches": vd, "tolerance": "exact", "passed": not vd and all(va["october_assertions_oe_20261217"].values()),
                     "note": "the three October assertions, kept as recorded booleans in the dated copy, are all true on the October inputs"})
    zo, zn = zero_diff(OUT["october"] / "v1_fleet_table.csv"), zero_diff(OUT["new"] / "v1_fleet_table.csv")
    controls.append({"script": "new_code: zero_diff() in " + C.rel(HERE / "runs_family_oe_20261217.py"), "original_sha256": None, "wrapper": C.rel(HERE / "runs_family_oe_20261217.py"),
                     "october_inputs": "the control's v1_fleet_table.csv", "compared_against": ["printed: 88 settings (14.7%), every module reached 25 years in both scenarios (main lines 189, 211)"],
                     "values_compared": 3, "mismatches": [] if (zo["zero_difference_settings"] == 88 and f"{100 * zo['share_of_600']:.1f}" == "14.7" and zo["zero_difference_settings_are_exactly_the_all_operating_in_both"]) else [str(zo)],
                     "tolerance": "exact", "passed": zo["zero_difference_settings"] == 88 and f"{100 * zo['share_of_600']:.1f}" == "14.7" and zo["zero_difference_settings_are_exactly_the_all_operating_in_both"],
                     "note": "also cross-checked against v1's own Table-4 share_zero for restricted mean service life"})
    cc = coordinate_check()
    controls.append({"script": "new_code: coordinate_check() in " + C.rel(HERE / "runs_family_oe_20261217.py") + " (reads the fingerprints price_summaries.py --coordinate-check compares)",
                     "original_sha256": None, "wrapper": C.rel(HERE / "runs_family_oe_20261217.py"), "october_inputs": "PRICE_SUMMARIES_evolving.json coordinate_check and price_summaries_evolving.csv",
                     "compared_against": [C.rel(C.G / "asus_lane_sage27" / "price_summaries" / "PRICE_SUMMARIES_evolving.json")], "values_compared": 3,
                     "mismatches": [] if cc["october_control_all_identical"] else ["October points not reproduced"], "tolerance": "exact (sha256 strings)", "passed": cc["october_control_all_identical"],
                     "note": "the comparison reproduces the October check's verdict (all identical) at its three points"})
    sc = screen()
    controls.append({"script": "new_code: screen() in " + C.rel(HERE / "runs_family_oe_20261217.py") + " (reads PREFLIGHT.json written by gp_campaign_6100.py preflight)",
                     "original_sha256": None, "wrapper": C.rel(HERE / "runs_family_oe_20261217.py"), "october_inputs": "gp_6100_total_loss_20260929/PREFLIGHT.json",
                     "compared_against": ["printed 4.12 kWh and 'at every sampled setting' (SI lines 19, 45)"], "values_compared": 2,
                     "mismatches": [] if (f"{sc['preflight_min_screen_margin_kwh']:.2f}" == "4.12" and sc["preflight_static_discharge_screen_passes_everywhere"]) else ["preflight does not give the printed values"],
                     "tolerance": "printed precision", "passed": f"{sc['preflight_min_screen_margin_kwh']:.2f}" == "4.12" and sc["preflight_static_discharge_screen_passes_everywhere"], "note": ""})

    newv1 = C.js(OUT["new"] / "v1_result.json")
    derived = {"zero_difference": {"october": zo, "new": zn}, "coordinate_check": cc, "discharge_energy_screen": sc, "machines": machines(),
               "pairing_hash_detail": pair_key_mismatch_detail(newv1)}
    C.wjs(HERE / "DERIVED_RUNS.json", derived)
    C.wjs(HERE / "CONTROLS_RUNS.json", controls)
    print(json.dumps([{k: c[k] for k in ("script", "passed", "mismatches")} for c in controls], indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
