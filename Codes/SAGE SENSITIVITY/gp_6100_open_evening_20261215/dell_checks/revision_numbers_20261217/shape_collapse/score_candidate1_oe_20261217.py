# DATED COPY (oe_20261217) of SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005/score_candidate1.py
# original sha256 a5d1518795533a8ad0ab2d1cd6ab7cd3c3064e8b87a8e4b5ba905b4696536751
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
"""Score candidate 1 (fleet collapse) against the predictions of COST_ACCURACY_PLAN.md and write its registry rows. Read only."""
from __future__ import annotations

import hashlib
import os
import json
import platform
import time
from pathlib import Path

import pandas as pd

HERE = Path(r"C:/Dropbox/Steve/Projects/OpenBESS/Bidding/Codes/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005")
CODES = HERE.parents[4]
SCREEN = Path(r"C:/Dropbox/Steve/Projects/OpenBESS/Bidding/Codes/SAGE SENSITIVITY/_ops/calendar_shape_20261003/v2")
ARMS = ("static", "evolving")
RUNS = ("ref100", "collapse100", "collapse1")
TABLE3 = {"static": {"sigma_manufacturing_quality": 1.0415367408839724, "vertical_temp_gradient_C": 2.087646391719694},
          "evolving": {"sigma_manufacturing_quality": 1.0003212879587136, "vertical_temp_gradient_C": 2.2201962437895053}}   # strict refit, ranks_marcus_*_rmst


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    out: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "runs": {}, "predictions": {}}
    s = {}
    for arm in ARMS:
        for r in RUNS:
            RD = (Path(os.environ["OE_PKG"]) / "collapse" / "reference" / "runs_evolving") if (arm == "evolving" and os.environ["OE_MODE"] == "new") else HERE / f"runs_{arm}"
            p = RD / f"summary_{r}_{arm}.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            fl = pd.read_csv(RD / f"fleet_{r}_{arm}.csv", float_precision="round_trip")
            resp = d["responses"]
            s[(arm, r)] = {"seconds": d["seconds"], "modules": int(resp["n_modules"]), "rmst_years": resp["rmst_years"], "p05_life_years": resp["p05_life_years"], "sd_life_years": resp["sd_life_years"],
                           "frac_operating_at_horizon": resp["frac_operating_at_horizon"], "mean_revenue_usd": resp["mean_revenue_usd"], "revenue_per_service_year_usd": resp["revenue_per_service_year_usd"],
                           "distinct_lifespans": int(fl.lifespan_years.nunique()), "distinct_final_soh": int(fl.final_soh.nunique()), "distinct_revenue": int(fl.revenue.nunique()),
                           "overrides_not_in_effective_parameters": d["overrides_not_in_effective_parameters"], "fleet_table_sha256": sha(RD / f"fleet_{r}_{arm}.csv"),
                           "status": d["status"], "machine": d["machine"]}
        out["runs"][arm] = {r: s[(arm, r)] for r in RUNS}
        ref, c100, c1 = s[(arm, "ref100")], s[(arm, "collapse100")], s[(arm, "collapse1")]
        dell = (Path(os.environ["OE_PKG"]) / "shape" / "runs_evolving" if (arm == "evolving" and os.environ["OE_MODE"] == "new") else SCREEN / f"runs_{arm}") / f"fleet_cal_reference_{arm}_source_shape.csv"
        out["runs"][arm]["dell_reference_fleet_table_sha256"] = sha(dell)
        out["runs"][arm]["ref100_table_identical_to_dell_reference"] = sha(dell) == ref["fleet_table_sha256"]
        out["runs"][arm]["time_ratio_ref100_over_collapse1"] = ref["seconds"] / c1["seconds"]
        out["runs"][arm]["rmst_change_collapse100_minus_ref100_years"] = c100["rmst_years"] - ref["rmst_years"]
        out["runs"][arm]["rmst_change_collapse1_minus_ref100_years"] = c1["rmst_years"] - ref["rmst_years"]
        out["runs"][arm]["revenue_change_collapse1_minus_ref100_relative"] = c1["mean_revenue_usd"] / ref["mean_revenue_usd"] - 1
        out["runs"][arm]["table3_effects_per_full_range_years"] = TABLE3[arm]
    P = out["predictions"]
    P["P-CA-1"] = {"statement": "ref100 reproduces DELL-17's reference fleet tables exactly in both scenarios", "held": all(out["runs"][a]["ref100_table_identical_to_dell_reference"] for a in ARMS)}
    identical = all(s[(a, "collapse100")]["distinct_lifespans"] == 1 and s[(a, "collapse100")]["distinct_final_soh"] == 1 and s[(a, "collapse100")]["distinct_revenue"] == 1 for a in ARMS)
    P["P-CA-2"] = {"statement": "in collapse100 every module has the same capped life, final SoH and revenue, so the spread is exactly zero",
                   "identical_modules": identical, "stored_sd_life_years": {a: s[(a, "collapse100")]["sd_life_years"] for a in ARMS},
                   "held": identical and all(s[(a, "collapse100")]["sd_life_years"] == 0.0 for a in ARMS),
                   "note": "scored as written: the modules are identical (one distinct lifespan, final SoH and revenue among 100), but the stored SD is a few 1e-15 year from floating-point rounding, not exactly zero"}
    P["P-CA-3"] = {"statement": "collapse1 runs in less than a tenth of ref100's time", "ratios": {a: out["runs"][a]["time_ratio_ref100_over_collapse1"] for a in ARMS},
                   "held": all(out["runs"][a]["time_ratio_ref100_over_collapse1"] > 10 for a in ARMS)}
    P["P-CA-4"] = {"statement": "collapse1's single-module service life differs from ref100's restricted mean by less than 1.0 year in each scenario",
                   "differences_years": {a: out["runs"][a]["rmst_change_collapse1_minus_ref100_years"] for a in ARMS}, "held": all(abs(out["runs"][a]["rmst_change_collapse1_minus_ref100_years"]) < 1.0 for a in ARMS)}
    out["conditions"] = ("Two workers, one scenario each, from 19:44:57 to 20:43:56 on 2026-10-05; from 19:47:18 five single-thread refit workers of candidate 2 shared the machine, "
                         "so every run here ran under the same load except the first two minutes of ref100_static. Times are the driver's own seconds per run.")
    (Path(os.environ["OE_OUT"]) / "CANDIDATE1_RESULT.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    rel = "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005"
    cond = ("STEVE_ASUS; ticket 92 candidate 1, fleet collapse at the campaign's reference setting (container 25 C, 4 h, scales 1, efficiency 0.95), calibrated bundle through the campaign "
            "driver, seeds of the calendar-shape screen's reference fleets, 25 years; two workers with five refit workers sharing the machine; plan and predictions written before the runs")
    loc = "sensitivity companion: the cost-against-accuracy example of ticket 92, if Steve admits it (the abstract's sentence on computational savings)"

    def row(rid: str, value: object, units: str, definition: str, note: str) -> dict:
        return {"id": rid, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": f"{rel}/fleet_collapse_runner.py", "output_file": f"{rel}/CANDIDATE1_RESULT.json", "source": "", "verified_at_source": "n/a", "traced": "yes",
                "description_checked": "yes", "date_computed": "2026-10-05", "note": note + " Written by Sage 27 on STEVE_ASUS."}
    rows = []
    for a in ARMS:
        R = out["runs"][a]
        rows += [row(f"gp6100_cost_collapse_seconds_ref100_{a}_20261005", s[(a, "ref100")]["seconds"], "seconds", f"Wall time of the 100-module reference fleet (spread 0.02, gradient 5 C), {a} scenario, on STEVE_ASUS", f"rmst {s[(a, 'ref100')]['rmst_years']}; fleet table identical to DELL-17's reference fleet: {R['ref100_table_identical_to_dell_reference']}."),
                 row(f"gp6100_cost_collapse_seconds_collapse100_{a}_20261005", s[(a, "collapse100")]["seconds"], "seconds", f"Wall time of the 100-module fleet with spread 0 and gradient 0 (identical modules), {a} scenario, on STEVE_ASUS", f"rmst {s[(a, 'collapse100')]['rmst_years']}; distinct lifespans among 100 modules: {s[(a, 'collapse100')]['distinct_lifespans']}."),
                 row(f"gp6100_cost_collapse_seconds_collapse1_{a}_20261005", s[(a, "collapse1")]["seconds"], "seconds", f"Wall time of the one-module fleet with spread 0 and gradient 0, {a} scenario, on STEVE_ASUS", f"rmst {s[(a, 'collapse1')]['rmst_years']}."),
                 row(f"gp6100_cost_collapse_time_ratio_{a}_20261005", R["time_ratio_ref100_over_collapse1"], "ratio", f"Wall time of the 100-module reference fleet divided by that of the one-module collapsed fleet, {a} scenario, same machine and load", "The fixed cost of a run (environment, schedule planning) does not shrink with the fleet."),
                 row(f"gp6100_cost_collapse_rmst_change_{a}_20261005", R["rmst_change_collapse1_minus_ref100_years"], "years", f"Restricted mean service life of the collapsed fleet (one module, spread 0, gradient 0) minus that of the 100-module reference fleet, {a} scenario, reference setting", f"The 100-module collapsed fleet gives the same value ({R['rmst_change_collapse100_minus_ref100_years']}). Table 3's effects per full range: spread {TABLE3[a]['sigma_manufacturing_quality']}, gradient {TABLE3[a]['vertical_temp_gradient_C']} years."),
                 row(f"gp6100_cost_collapse_revenue_change_{a}_20261005", R["revenue_change_collapse1_minus_ref100_relative"], "fraction", f"Relative change of mean revenue from the 100-module reference fleet to the collapsed one-module fleet, {a} scenario, reference setting", f"Reference {s[(a, 'ref100')]['mean_revenue_usd']} USD, collapsed {s[(a, 'collapse1')]['mean_revenue_usd']} USD.")]
    for k, v in P.items():
        rows.append(row(f"gp6100_cost_collapse_prediction_{k.replace('-', '_')}_20261005", "held" if v["held"] else "failed", "held or failed", f"Outcome of prediction {k}: {v['statement']}", json.dumps({a: b for a, b in v.items() if a not in ('statement', 'held')})[:600]))
    (Path(os.environ["OE_OUT"]) / "registry_rows_candidate1_20261005.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"predictions": {k: v["held"] for k, v in P.items()}, "runs": {a: {r: {kk: s[(a, r)][kk] for kk in ("seconds", "rmst_years", "sd_life_years", "p05_life_years", "mean_revenue_usd", "distinct_lifespans")} for r in RUNS} for a in ARMS},
                      "derived": {a: {kk: vv for kk, vv in out["runs"][a].items() if kk.startswith(("time_ratio", "rmst_change", "revenue_change", "ref100_table"))} for a in ARMS}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
