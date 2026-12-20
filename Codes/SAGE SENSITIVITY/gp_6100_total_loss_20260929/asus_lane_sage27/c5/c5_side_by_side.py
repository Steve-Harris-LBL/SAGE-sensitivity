# -*- coding: utf-8 -*-
"""The reviewer's calculation c5 on the registered fit and on the strict refit, side by side, from the two result files the Asus wrote
(request 1b of FROM-DELL17-822). Reads the two JSON files only; registers the refit's headline values with --register.
Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

  _env/dv/Scripts/python.exe ".../asus_lane_sage27/c5/c5_side_by_side.py" [--register]
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIG, REFIT = "first_block_20261003_094347", "first_block_refit_tight_20261003_171442"
ARMS = ("static", "evolving")
WEAK = ["degradation_price_ratio", "sigma_manufacturing_quality", "cycle_depth_slope", "eta_bol"]
WRITER = "sage27-asus-1003"


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found")


CODES = find_root(HERE)
REL = str(HERE.relative_to(CODES)).replace("\\", "/") + "/"
o = json.loads((HERE / f"c5_result__{ORIG}.json").read_text(encoding="utf-8"))
r = json.loads((HERE / f"c5_result__{REFIT}.json").read_text(encoding="utf-8"))
lines: list[str] = []
rows: list[dict] = []
out: dict = {"original": ORIG, "refit": REFIT, "tables": {}}


def reg(i: str, v, u: str, defn: str, note: str) -> None:
    rows.append({"id": i, "value": repr(float(v)) if isinstance(v, float) else str(v), "units": u, "definition": defn,
                 "operating_condition": (f"STEVE_ASUS; the reviewer's calculation c5_reviewer_calculations.py (Sensitivity 11, DELL-17) run unchanged on the strict refit's saved final models "
                                         f"(fits/{REFIT}) and the first block's fleet records; nothing fitted or simulated"),
                 "outline_location": "not a manuscript number of the Asus lane: request 1(b) of FROM-DELL17-822; the reviewer and the pen-holding session decide its use",
                 "provenance_class": "computed_here", "computing_script": "SAGE/SAGE SENSITIVITY/_ops/claude_review3_20261003/verify/c5_reviewer_calculations.py",
                 "output_file": REL + f"c5_result__{REFIT}.json", "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                 "date_computed": "2026-10-03", "note": note + " Written by Sage 27 on STEVE_ASUS."})


lines.append("PART 1, same 128 settings, calendar_loss_scale: A = posterior expected absolute slope (the tabulated statistic), B = absolute slope of the posterior mean; original -> refit")
t1 = {}
for arm in ARMS:
    for resp in ("rmst", "p05", "frac_op"):
        a, b = o["part1_same_settings"][f"{arm}_{resp}"]["calendar_loss_scale"], r["part1_same_settings"][f"{arm}_{resp}"]["calendar_loss_scale"]
        t1[f"{arm}_{resp}"] = {"A": [a["A_closed_form_128"], b["A_closed_form_128"]], "B": [a["B_posterior_mean_same_128"], b["B_posterior_mean_same_128"]],
                               "share_slope_uncertainty": [a["share_of_A_that_is_slope_uncertainty"], b["share_of_A_that_is_slope_uncertainty"]]}
        lines.append(f"  {arm:8s} {resp:8s} A {a['A_closed_form_128']:.4f} -> {b['A_closed_form_128']:.4f}   B {a['B_posterior_mean_same_128']:.4f} -> {b['B_posterior_mean_same_128']:.4f}   "
                     f"share of A that is slope uncertainty {a['share_of_A_that_is_slope_uncertainty']:.3f} -> {b['share_of_A_that_is_slope_uncertainty']:.3f}")
        if resp == "frac_op":
            reg(f"gp6100_refit_c5_{arm}_frac_op_calendar_A_20261003", b["A_closed_form_128"], "share per full swept range",
                f"Posterior expected absolute slope of the share operating at 25 years in calendar_loss_scale at the 128 evaluation settings, {arm} arm, strict refit", f"Registered fit: {a['A_closed_form_128']!r}.")
            reg(f"gp6100_refit_c5_{arm}_frac_op_calendar_B_20261003", b["B_posterior_mean_same_128"], "share per full swept range",
                f"Mean absolute slope of the posterior mean of the share operating at 25 years in calendar_loss_scale at the same 128 settings, {arm} arm, strict refit", f"Registered fit: {a['B_posterior_mean_same_128']!r}.")
out["tables"]["part1_calendar"] = t1
lines.append("PART 1, restricted mean life, the four weak inputs, A and B (years per full range); original -> refit")
t1w = {}
for arm in ARMS:
    for w in WEAK:
        a, b = o["part1_same_settings"][f"{arm}_rmst"][w], r["part1_same_settings"][f"{arm}_rmst"][w]
        t1w[f"{arm}_{w}"] = {"A": [a["A_closed_form_128"], b["A_closed_form_128"]], "B": [a["B_posterior_mean_same_128"], b["B_posterior_mean_same_128"]]}
        lines.append(f"  {arm:8s} {w:28s} A {a['A_closed_form_128']:.3f} -> {b['A_closed_form_128']:.3f}   B {a['B_posterior_mean_same_128']:.3f} -> {b['B_posterior_mean_same_128']:.3f}")
        reg(f"gp6100_refit_c5_{arm}_rmst_{w}_B_20261003", b["B_posterior_mean_same_128"], "years per full swept range",
            f"Mean absolute slope of the posterior mean of restricted mean service life in {w} at the 128 evaluation settings, {arm} arm, strict refit",
            f"Registered fit: {a['B_posterior_mean_same_128']!r}. The posterior expected absolute slope A on the same settings is {b['A_closed_form_128']!r} (registered {a['A_closed_form_128']!r}).")
out["tables"]["part1_weak_rmst"] = t1w
tiers = list(o["part2_simulator_confirmed_cap"]["static"]["tiers"])
out["tiers_found"] = tiers
lines.append(f"PART 2, training settings chosen by the simulator's records; tiers in the file: {tiers}")
t2 = {}
for arm in ARMS:
    for tier in tiers:
        a, b = o["part2_simulator_confirmed_cap"][arm]["tiers"][tier], r["part2_simulator_confirmed_cap"][arm]["tiers"][tier]
        ws = {w: [a["rmst"][w]["emulator_expected_abs_slope_years"], b["rmst"][w]["emulator_expected_abs_slope_years"]] for w in WEAK if w in a.get("rmst", {})}
        cal = [a["rmst"]["calendar_loss_scale"]["emulator_expected_abs_slope_years"], b["rmst"]["calendar_loss_scale"]["emulator_expected_abs_slope_years"]] if "calendar_loss_scale" in a.get("rmst", {}) else None
        t2[f"{arm}_{tier}"] = {"n_settings": [a.get("n_settings"), b.get("n_settings")], "weak": ws, "calendar": cal}
        if ws:
            lines.append(f"  {arm:8s} {tier}: n {a.get('n_settings')}; expected abs slope of rmst, weak inputs "
                         + "; ".join(f"{w} {v[0]:.3f} -> {v[1]:.3f}" for w, v in ws.items()) + (f"; calendar {cal[0]:.2f} -> {cal[1]:.2f}" if cal else ""))
            if "82" in tier:
                reg(f"gp6100_refit_c5_{arm}_plateau082_weak_rmst_slope_min_20261003", min(v[1] for v in ws.values()), "years per full swept range",
                    f"Smallest, over the four weak inputs, of the emulator's posterior expected absolute slope of restricted mean service life at the training settings where the fleet record shows every module operating at 25 years with lowest final state of health at least 0.82, {arm} arm, strict refit",
                    f"{b.get('n_settings')} settings. Registered fit: {min(v[0] for v in ws.values())!r}.")
                reg(f"gp6100_refit_c5_{arm}_plateau082_weak_rmst_slope_max_20261003", max(v[1] for v in ws.values()), "years per full swept range",
                    f"Largest, over the four weak inputs, of the emulator's posterior expected absolute slope of restricted mean service life at the training settings where the fleet record shows every module operating at 25 years with lowest final state of health at least 0.82, {arm} arm, strict refit",
                    f"{b.get('n_settings')} settings. Registered fit: {max(v[0] for v in ws.values())!r}.")
out["tables"]["part2"] = t2
lines.append("PART 3, posterior mean along the calendar-loss coordinate, 256 settings: settings whose variation exceeds the net change by more than 1 percent of the range; share of path points outside the physical range; original -> refit")
t3 = {}
for k in o["part3_posterior_mean_along_calendar"]:
    a, b = o["part3_posterior_mean_along_calendar"][k], r["part3_posterior_mean_along_calendar"][k]
    oa = a["share_of_path_points_above_upper_limit"] + a["share_of_path_points_below_lower_limit"]
    ob = b["share_of_path_points_above_upper_limit"] + b["share_of_path_points_below_lower_limit"]
    t3[k] = {"non_monotone_settings": [a["settings_with_excess_above_1pct_of_range"], b["settings_with_excess_above_1pct_of_range"]], "share_outside": [oa, ob]}
    lines.append(f"  {k:18s} non-monotone settings {a['settings_with_excess_above_1pct_of_range']} -> {b['settings_with_excess_above_1pct_of_range']} of {a['settings']}; share of points outside the range {oa:.3f} -> {ob:.3f}")
    reg(f"gp6100_refit_c5_{k}_nonmonotone_settings_20261003", b["settings_with_excess_above_1pct_of_range"], f"settings of {b['settings']}",
        f"Number of settings at which the total variation of the strict refit's posterior mean along the calendar-loss coordinate exceeds its net change by more than 1 percent of the response range ({k})",
        f"Registered fit: {a['settings_with_excess_above_1pct_of_range']}. Share of path points outside the physical range: {ob!r} (registered {oa!r}).")
out["tables"]["part3"] = t3
lines.append("PART 4, holdout posterior means outside the physical range, of 60; original -> refit")
t4 = {}
for k in o["part4_holdouts_outside_range"]:
    a, b = o["part4_holdouts_outside_range"][k], r["part4_holdouts_outside_range"][k]
    t4[k] = [a["outside"], b["outside"]]
    lines.append(f"  {k:18s} {a['outside']} -> {b['outside']}")
    reg(f"gp6100_refit_c5_{k}_holdouts_outside_range_20261003", b["outside"], f"holdouts of {b['holdouts']}",
        f"Number of holdout settings at which the strict refit's posterior mean lies outside the response's physical range ({k})", f"Registered fit: {a['outside']}.")
out["tables"]["part4"] = t4
(HERE / "c5_side_by_side.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
(HERE / "c5_side_by_side.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
(HERE / "registry_rows_c5_refit_20261003.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
print(len(rows), "registry rows prepared")
if "--register" in sys.argv:
    q = subprocess.run([sys.executable, str(CODES / "_ops" / "registry_append.py"), "--project", "sage", "--writer", WRITER, "--row-json", str(HERE / "registry_rows_c5_refit_20261003.json")],
                       capture_output=True, text=True, cwd=str(CODES))
    print((q.stdout.strip().splitlines() or [q.stderr[-800:]])[0])
    sys.exit(q.returncode)
