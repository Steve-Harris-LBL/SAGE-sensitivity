"""PROPOSED bounded selection pilot on the 6,100 kWh / total-loss-charge reference (Asus, 2026-09-29; FROM-DELL17-810).

A proposal for the sensitivity lane and Steve, NOT an authorized design: the file it writes carries status PROPOSED_NOT_AUTHORIZED,
and sens_driver_6100.py --pilot refuses any status but AUTHORIZED_BY_SENSITIVITY_LANE_AND_STEVE. It follows the structure of the
approved hybrid pilot (_ops/selection_pilot_20260928/PILOT_PLAN.md: backgrounds x (reference + each candidate at its low and high
endpoint) x two price arms, paired seeds within a background, tolerances declared before results) and changes only what the complete
model forces:
  - the four legacy calendar coordinates are dead in the complete model and are gone; the calendar enters as calendar_loss_scale
    (a whole-component amplitude, retained) until the lane defines source-consistent calendar shape directions;
  - the price is a ratio of the accepted reference price, because the old span (530,000 to 2,120,000) excludes the new reference
    (2,654,784); the price is varied as an independent operating choice at every point, never recalibrated per point;
  - efficiency is the fixed-hardware co-set, whose four-hour retirement screen fails below eta_bol 0.9441 on 6,100 kWh, so its low
    endpoint is 0.945 (the old 0.92 would violate the sizing rule; the alternative treatments are listed in the report);
  - the horizon is the production 25 years, the responses are the declared censoring-aware ones of sens_driver_6100.RESPONSES;
  - seeds come from design_seeds.purpose_seeds and are checked against every earlier design's seeds.
Writes pilot_design_6100_PROPOSED.json. Launches nothing.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import binding_6100 as bnd  # noqa: E402
import design_seeds as ds  # noqa: E402

LABEL = "SAGE sensitivity selection pilot on the 6100 kWh total-loss-charge reference, proposed 2026-09-29 by the Asus lane"
RETAINED = ("container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio")
CANDIDATES = {
    # name: (low, high, basis)
    "sigma_manufacturing_quality": (0.0, 0.2, "the companion's range, unchanged; pairing by module identity, seed and rack"),
    "degradation_price_ratio": (0.5, 2.0, "PROPOSED: half to twice the accepted reference price, log; the old absolute span excludes the reference"),
    "eta_bol": (0.945, 0.97, "PROPOSED: fixed-hardware co-set; low end set by the four-hour retirement screen (0.9441 on 6,100 kWh)"),
    "cycle_exponent": (0.5, 1.5, "PROPOSED range of FROM-DELL17-744 (pending adoption); its cycle_loss_scale output also scales break-in"),
    "cycle_depth_slope": (0.5, 1.25, "PROPOSED range of FROM-DELL17-744 (pending adoption)"),
    "cycle_rate_slope": (0.5, 2.0, "PROPOSED range of FROM-DELL17-744 (pending adoption)"),
}
BACKGROUNDS = {
    # retained-coordinate settings; the reference background is the source case
    "source": {"container_baseline": 25.0, "num_discharge_hours": 4, "vertical_temp_gradient_C": 5.0, "calendar_loss_scale": 1.0, "cycle_anchor_ratio": 1.0},
    "cool_four_hour_low_aging": {"container_baseline": 20.0, "num_discharge_hours": 4, "vertical_temp_gradient_C": 1.0, "calendar_loss_scale": 0.5, "cycle_anchor_ratio": 0.5},
    "warm_three_hour_high_aging": {"container_baseline": 30.0, "num_discharge_hours": 3, "vertical_temp_gradient_C": 9.0, "calendar_loss_scale": 2.0, "cycle_anchor_ratio": 2.0},
    "middle_two_hour_high_cycling": {"container_baseline": 25.0, "num_discharge_hours": 2, "vertical_temp_gradient_C": 5.0, "calendar_loss_scale": 1.0, "cycle_anchor_ratio": 2.0},
}
FIXED = {"fleet_size": 100, "hourly_records_kept": 0, "simulation_years": 25}
TOLERANCES = {"rmst_years": 0.10, "p05_life_years": 0.20, "sd_life_years": 0.10, "mean_revenue_relative": 0.01, "revenue_per_service_year_relative": 0.01,
              "frac_operating_at_horizon": 0.01}


def main() -> int:
    base, cert = bnd.load_verified_baseline()
    cyc_ref = bnd.cycling_reference(base)
    ref_candidates = {"sigma_manufacturing_quality": float(base["sigma_manufacturing_quality"]), "degradation_price_ratio": 1.0,
                      "eta_bol": float(base["eta_discharge_bol"]), "cycle_exponent": cyc_ref["cycle_exponent"], "cycle_depth_slope": 1.0, "cycle_rate_slope": 1.0}
    bg_seeds = ds.purpose_seeds(LABEL, "pilot_background_seeds", 2 * len(BACKGROUNDS))
    boot = ds.purpose_seeds(LABEL, "pilot_bootstrap", 1)[0]
    seed_check = ds.check_against_earlier(bg_seeds + [boot])
    if not seed_check["passes"]:
        raise SystemExit(f"REFUSING: a pilot seed equals an earlier design's seed: {seed_check['collisions']}")
    jobs, screens = [], []
    for b, (bname, bvals) in enumerate(BACKGROUNDS.items()):
        rs, fs = bg_seeds[2 * b], bg_seeds[2 * b + 1]
        variants = [("reference", {})]
        for c, (lo, hi, _) in CANDIDATES.items():
            variants += [(f"{c}__low", {c: lo}), (f"{c}__high", {c: hi})]
        for vname, change in variants:
            coords = {**bvals, **ref_candidates, **change}
            if "degradation_price_ratio" in coords and coords["degradation_price_ratio"] == 1.0 and "degradation_price_ratio" not in change:
                pass
            for arm in ("static", "evolving"):
                o, rep = bnd.map_settings(coords, base, arm, allow_proposed=True)
                screens.append({"background": bname, "variant": vname, "arm": arm, **rep["discharge_energy_screen"]})
                jobs.append({"id": f"{bname}__{arm}__{vname}", "background": bname, "variant": vname, "arm": arm, "coordinates": coords,
                             "fixed": {**FIXED, "random_seed": rs, "fleet_seed": fs}, "bootstrap_seed": boot, "production_overrides_preview": o})
    failing = [s for s in screens if not s["passes"]]
    pairs_ok = all(a["coordinates"] == b["coordinates"] and a["fixed"] == b["fixed"] for a, b in zip(jobs[0::2], jobs[1::2]))
    design = {"status": "PROPOSED_NOT_AUTHORIZED", "proposed_by": "Asus lane (Sage 24), STEVE_ASUS, 2026-09-29", "label": LABEL,
              "reference_bundle": {"path": str(bnd.BUNDLE.relative_to(bnd.CODES)).replace("\\", "/"), "sha256": bnd.EXPECTED, "price": base["degradation_price_usd_per_unit_fade"],
                                   "price_accepted_by": cert.get("accepted_by"), "price_residual": cert["iterations"][-1]["relative_residual"]},
              "retained_coordinates_varied_by_background": RETAINED, "backgrounds": BACKGROUNDS,
              "candidates": {c: {"low": lo, "high": hi, "reference": ref_candidates[c], "basis": basis} for c, (lo, hi, basis) in CANDIDATES.items()},
              "fixed_per_run": FIXED, "arms": bnd.ARMS, "tolerances_declared_before_results": TOLERANCES,
              "comparisons": "low vs reference, high vs reference, high vs low, in every background and arm; 10,000 paired bootstrap samples of module indices as in the approved hybrid plan",
              "seeds": {"background_pairs": {bn: [bg_seeds[2 * i], bg_seeds[2 * i + 1]] for i, bn in enumerate(BACKGROUNDS)}, "bootstrap": boot,
                        "check_against_earlier_designs": seed_check},
              "jobs": jobs, "n_fleets": len(jobs), "static_evolving_jobs_paired": pairs_ok, "discharge_energy_screen_failures": failing,
              "builder_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "binding_sha256": hashlib.sha256((HERE / "binding_6100.py").read_bytes()).hexdigest()}
    out = HERE / "pilot_design_6100_PROPOSED.json"
    out.write_text(json.dumps(design, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"n_fleets": design["n_fleets"], "backgrounds": list(BACKGROUNDS), "candidates": list(CANDIDATES), "pairs_ok": pairs_ok,
                      "screen_failures": len(failing), "seed_check_passes": seed_check["passes"], "earlier_seed_sources": seed_check["earlier_sources"]}, indent=1))
    return 0 if pairs_ok and not failing else 1


if __name__ == "__main__":
    sys.exit(main())
