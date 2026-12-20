# -*- coding: utf-8 -*-
"""Execution-side checks of the calendar-shape screen's DRAFT design (FROM-DELL17-839), read-only: nothing is run, nothing in
_ops/calendar_shape_20261003/ is written. Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

What is checked, from the draft's DESIGN_DRAFT.json, the bundle's parameter file and the campaign's own seed inventory:
  1  every override name is a row of the bundle's sage_params.csv (the runner sets a parameter by finding its row);
  2  which of the campaign driver's fixed settings each job carries (fleet_size, hourly_records_kept, simulation_years, random_seed,
     fleet_seed): the campaign and the validation set hourly_records_kept to 0; the bundle's own value is read here;
  3  seeds: distinct, and new against every earlier design, the campaign's and the validation's included;
  4  common streams: one random_seed and one fleet_seed per background, the same in both arms and all thirteen variants;
  5  the five calendar coefficients at the all-one variant equal the bundle's values exactly;
  6  the static retirement discharge screen passes for every job (from the draft's mapping reports).

Run from Codes: _env/dv/Scripts/python.exe ".../asus_lane_sage27/calendar_shape_review/asus_checks.py"
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent.parent
sys.path.insert(0, str(CAMPAIGN))
import gp_campaign_6100 as camp  # noqa: E402

bnd, dsd, drv, CODES = camp.bnd, camp.dsd, camp.drv, camp.CODES
DRAFT = CODES / "SAGE" / "SAGE SENSITIVITY" / "_ops" / "calendar_shape_20261003" / "DESIGN_DRAFT.json"
V = CAMPAIGN / "validation_20261003"


def main() -> int:
    d = json.loads(DRAFT.read_text(encoding="utf-8"))
    jobs = d["jobs"]
    base, _ = bnd.load_verified_baseline()
    with (bnd.BUNDLE / "sage_params.csv").open(encoding="utf-8-sig", newline="") as fh:
        rows = {r["name"]: r for r in csv.DictReader(fh)}
    out: dict = {"draft": str(DRAFT.relative_to(CODES)).replace("\\", "/"), "draft_status": d.get("status"), "jobs": len(jobs)}
    names = sorted({k for j in jobs for k in j["overrides"]})
    out["1_override_names_missing_from_the_bundle_parameter_file"] = [k for k in names if k not in rows]
    fixed = drv.fixed_settings(100, 25, 1, 2)
    out["2_campaign_fixed_settings"] = {k: {"jobs_carrying_it": sum(1 for j in jobs if k in j["overrides"]), "campaign_value": (fixed[k] if k not in ("random_seed", "fleet_seed") else "per run"),
                                            "bundle_value": base.get(k)} for k in fixed}
    seeds = sorted({j["overrides"][k] for j in jobs for k in ("random_seed", "fleet_seed")} | {j["bootstrap_seed"] for j in jobs})
    old = dsd.earlier_seeds()
    val = set()
    for f in [V / "VALIDATION_DESIGN.json"] + sorted(V.glob("VALIDATION_SUPPLEMENT_*.json")):
        for r in json.loads(f.read_text(encoding="utf-8"))["runs"]:
            val |= {int(r["random_seed"]), int(r["fleet_seed"]), int(r["bootstrap_seed"])}
    old["validation_20261003 (design and supplements)"] = val
    out["3_seeds"] = {"distinct_seed_values": len(seeds), "largest": max(seeds), "above_2_to_31": [s for s in seeds if s >= 2 ** 31],
                      "environment_and_fleet_seed_values": sorted({j["overrides"][k] for j in jobs for k in ("random_seed", "fleet_seed")}),
                      "collisions_with_earlier_designs": {src: sorted(set(seeds) & s) for src, s in old.items() if set(seeds) & s}, "earlier_sources_compared": len(old)}
    by_bg: dict = {}
    for j in jobs:
        by_bg.setdefault(j["background"], set()).add((j["overrides"]["random_seed"], j["overrides"]["fleet_seed"]))
    out["4_one_seed_pair_per_background_across_arms_and_variants"] = {k: len(v) == 1 for k, v in by_bg.items()}
    cal_keys = ["gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2"]
    out["5_all_one_variant_equals_bundle_coefficients"] = all(j["overrides"][k] == base[k] for j in jobs if j["variant"] == "source_shape" for k in cal_keys)
    out["5_calendar_coefficients_bundle"] = {k: base[k] for k in cal_keys}
    out["6_static_discharge_screen_passes_for_every_job"] = all(j["mapping_report"]["discharge_energy_screen"]["passes"] for j in jobs)
    out["6_min_screen_margin_kwh"] = min(j["mapping_report"]["discharge_energy_screen"]["margin_kwh"] for j in jobs)
    out["variants"] = sorted({j["variant"] for j in jobs})
    out["backgrounds"] = sorted(by_bg)
    (HERE / "asus_checks.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
