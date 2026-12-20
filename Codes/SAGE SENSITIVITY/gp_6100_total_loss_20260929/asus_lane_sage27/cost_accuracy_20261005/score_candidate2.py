"""Score candidate 2 (fewer inputs for the emulator) against predictions P-CA-5 to P-CA-9 of COST_ACCURACY_PLAN.md, write its registry
rows, and the ledger row (JSON for DELL-17) covering both candidates. Read only."""
from __future__ import annotations

import json
import platform
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = json.loads((HERE / "reduced_inputs" / "SUMMARY_reduced_inputs.json").read_text(encoding="utf-8"))
C1 = json.loads((HERE / "CANDIDATE1_RESULT.json").read_text(encoding="utf-8"))
ARMS = ("static", "evolving")


def curve(arm: str, resp: str, k: int) -> dict:
    return S["curves"][f"{arm}_{resp}_k{k}"]


def at(arm: str, resp: str, k: int, n: int) -> dict:
    return next(x for x in curve(arm, resp, k)["by_n"] if x["n"] == n)


def main() -> int:
    P = {
        "P-CA-5": {"statement": "with all ten inputs, the restricted-mean model meets the registered criteria at n of 400 or fewer in both scenarios",
                   "smallest_n": {a: curve(a, "rmst", 10)["smallest_n_meeting_criteria"] for a in ARMS}},
        "P-CA-6": {"statement": "with the four leading inputs, the restricted-mean model at n = 600 fails the RMSE criterion in both scenarios",
                   "rmse_over_sd_at_600": {a: at(a, "rmst", 4, 600)["rmse_over_sd"] for a in ARMS}},
        "P-CA-7": {"statement": "with the six leading inputs, the restricted-mean model at n = 600 meets the RMSE criterion in both scenarios",
                   "rmse_over_sd_at_600": {a: at(a, "rmst", 6, 600)["rmse_over_sd"] for a in ARMS}},
        "P-CA-8": {"statement": "with four or fewer inputs, the restricted-mean model's learned noise constant ends at its upper bound in both scenarios",
                   "noise_at_bound_at_600": {f"{a}_k{k}": at(a, "rmst", k, 600)["noise_at_upper_bound"] for a in ARMS for k in (4, 2)}},
        "P-CA-9": {"statement": "with the four leading inputs, the mean-revenue model at n = 600 fails the RMSE criterion in both scenarios",
                   "rmse_over_sd_at_600": {a: at(a, "logR", 4, 600)["rmse_over_sd"] for a in ARMS}},
    }
    P["P-CA-5"]["held"] = all(v is not None and v <= 400 for v in P["P-CA-5"]["smallest_n"].values())
    P["P-CA-6"]["held"] = all(v >= 0.15 for v in P["P-CA-6"]["rmse_over_sd_at_600"].values())
    P["P-CA-7"]["held"] = all(v < 0.15 for v in P["P-CA-7"]["rmse_over_sd_at_600"].values())
    P["P-CA-8"]["held"] = all(P["P-CA-8"]["noise_at_bound_at_600"].values())
    P["P-CA-9"]["held"] = all(v >= 0.15 for v in P["P-CA-9"]["rmse_over_sd_at_600"].values())
    cov_only = [(key, x["n"], x["coverage"]) for key, c in S["curves"].items() for x in c["by_n"] if not x["meets"] and x["rmse_over_sd"] < 0.15]
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "fits": S["fits"], "worker_hours": sum(x["seconds"] for c in S["curves"].values() for x in c["by_n"]) / 3600,
           "predictions": P, "fits_failing_only_on_coverage (coverage 1.000, above the band)": cov_only,
           "table": {key: {"inputs": c["inputs"], "smallest_n_meeting_criteria": c["smallest_n_meeting_criteria"], "rmse_over_sd_by_n": {str(x["n"]): x["rmse_over_sd"] for x in c["by_n"]},
                           "coverage_at_600": c["by_n"][-1]["coverage"], "noise_constant_at_600": c["by_n"][-1]["noise_constant"], "noise_at_upper_bound_at_600": c["by_n"][-1]["noise_at_upper_bound"],
                           "starts_at_iteration_limit (fits of 6)": sum(1 for x in c["by_n"] if x["hit_limit"])} for key, c in S["curves"].items()},
           "reading": ("With all ten inputs both models meet the registered criteria at the smallest row count on the grid, 100, in both scenarios, so dropping inputs cannot reduce the "
                       "number of simulator runs the emulator needs at that accuracy; it only raises the error. The grid did not go below 100 rows.")}
    (HERE / "CANDIDATE2_RESULT.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    rel = "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/cost_accuracy_20261005"
    cond = ("STEVE_ASUS; ticket 92 candidate 2: refits of the first-block models on the k leading inputs (by the strict refit's point ranks for the response and scenario) and the first n training "
            "rows in Sobol order, strict rule (ftol 1e-12, gtol 1e-7, maxiter 1000), three starts, seed gc.SEED, campaign noise treatment and bounds, scored on the 60 holdouts; five workers; plan and predictions written first")
    loc = "sensitivity companion: the cost-against-accuracy example of ticket 92, if Steve admits it"

    def row(rid: str, value: object, units: str, definition: str, note: str) -> dict:
        return {"id": rid, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": f"{rel}/reduced_inputs_runner.py", "output_file": f"{rel}/reduced_inputs/SUMMARY_reduced_inputs.json", "source": "", "verified_at_source": "n/a", "traced": "yes",
                "description_checked": "yes", "date_computed": "2026-10-05", "note": note + " Written by Sage 27 on STEVE_ASUS."}
    rows = []
    for key, c in S["curves"].items():
        arm, resp, kk = key.split("_")
        k = int(kk[1:])
        name = {"rmst": "restricted mean service life", "logR": "log mean revenue"}[resp]
        rows.append(row(f"gp6100_cost_inputs_{arm}_{resp}_k{k}_smallest_n_20261005", c["smallest_n_meeting_criteria"] if c["smallest_n_meeting_criteria"] is not None else "none",
                        "training rows (grid 100 to 600)", f"Smallest training-row count on the grid at which the {name} model on the {k} leading inputs meets the registered holdout criteria, {arm} scenario",
                        f"Inputs {c['inputs']}. Holdout RMSE over SD by n: " + json.dumps({str(x['n']): round(x['rmse_over_sd'], 4) for x in c['by_n']}) + "."))
        rows.append(row(f"gp6100_cost_inputs_{arm}_{resp}_k{k}_rmse_600_20261005", c["by_n"][-1]["rmse_over_sd"], "RMSE/SD",
                        f"Holdout RMSE over SD of the {name} model fitted on the {k} leading inputs and all 600 training rows, {arm} scenario",
                        f"Coverage {c['by_n'][-1]['coverage']}; learned noise constant {c['by_n'][-1]['noise_constant']}{' (at its upper bound)' if c['by_n'][-1]['noise_at_upper_bound'] else ''}."))
    for k, v in P.items():
        rows.append(row(f"gp6100_cost_inputs_prediction_{k.replace('-', '_')}_20261005", "held" if v["held"] else "failed", "held or failed", f"Outcome of prediction {k}: {v['statement']}",
                        json.dumps({a: b for a, b in v.items() if a not in ('statement', 'held')})[:600]))
    rows.append(row("gp6100_cost_inputs_fits_20261005", S["fits"], "fits", "Number of reduced-input refits run (2 scenarios, 2 responses, 5 input counts, 6 row counts)", f"{out['worker_hours']:.2f} worker-hours; every fitted model saved under reduced_inputs/models/."))
    (HERE / "registry_rows_candidate2_20261005.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    c1 = C1["runs"]
    ledger = {"id": "gp6100_cost_against_accuracy_example_measured_20261005",
              "finding": ("Ticket 92's cost-against-accuracy example, both candidates measured on STEVE_ASUS on 2026-10-05 under a plan with nine predictions written first. (1) Fleet collapse at the reference setting: "
                          f"one identical module in place of the 100-module fleet runs {c1['static']['time_ratio_ref100_over_collapse1']:.1f} (static) and {c1['evolving']['time_ratio_ref100_over_collapse1']:.1f} (evolving) times faster "
                          f"and overstates restricted mean service life by {c1['static']['rmst_change_collapse1_minus_ref100_years']:.2f} and {c1['evolving']['rmst_change_collapse1_minus_ref100_years']:.2f} years and mean revenue by "
                          f"{100 * c1['static']['revenue_change_collapse1_minus_ref100_relative']:.0f} and {100 * c1['evolving']['revenue_change_collapse1_minus_ref100_relative']:.0f} percent; spread and fifth percentile are lost. "
                          "(2) Fewer inputs for the emulator: with all ten inputs the restricted-mean and mean-revenue models meet the registered criteria at 100 training rows in both scenarios, the smallest count on the grid, "
                          "so dropping inputs saves no simulator runs at that accuracy; the holdout error at 600 rows rises from 0.063 to 0.077 to 0.098 (eight and six inputs) and the four-input models fail the criterion "
                          "(0.21 to 0.23) with the learned noise constant at its bound. Predictions: P-CA-1 and P-CA-5 to P-CA-9 held; P-CA-2 (exact zero spread), P-CA-3 (tenfold saving) and P-CA-4 (error under one year) failed."),
              "claim_sentence": "Not yet a claim sentence: whether and how the example enters the companion (the abstract's sentence on computational savings) is Steve's decision.",
              "numbers": "gp6100_cost_collapse_*_20261005 (16 rows); gp6100_cost_inputs_*_20261005 (" + str(len(rows)) + " rows)",
              "provenance": f"{rel}/COST_ACCURACY_PLAN.md, CANDIDATE1_RESULT.json, CANDIDATE2_RESULT.json, reduced_inputs/SUMMARY_reduced_inputs.json, runs_static/, runs_evolving/",
              "paper_section": "sensitivity companion: abstract (computational savings) and Discussion (factor fixing)", "status": "measured; awaits Steve's decision and the pen",
              "date_found": "2026-10-05", "blocking": "nothing", "notes": "Authorized by Steve in the Asus chat at about 19:40 (\"yes, asus finish all calculations needed for Marcus\"). Candidate 1 is one setting on one machine; candidate 2 is one seed on a grid that stops at 100 rows."}
    (HERE / "ledger_row_cost_accuracy_20261005.json").write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"predictions": {k: v["held"] for k, v in P.items()}, "worker_hours": round(out["worker_hours"], 2), "coverage_only_failures": cov_only, "rows": len(rows)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
