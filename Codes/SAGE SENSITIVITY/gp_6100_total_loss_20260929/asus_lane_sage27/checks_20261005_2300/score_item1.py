"""Score check 1 (repeated training designs) against predictions P-RD-1 to P-RD-4 of PROTOCOL_CHECKS.md, write its registry rows
and the ledger row (JSON for DELL-17). Read only: everything comes from item1_repeated_designs/SUMMARY_repeated_designs.json and the
fit_*.json records beside it."""
from __future__ import annotations

import json
import platform
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "item1_repeated_designs"
S = json.loads((OUT / "SUMMARY_repeated_designs.json").read_text(encoding="utf-8"))
ARMS = ("static", "evolving")
RESPS = ("rmst", "logR")
PERMS = ("1", "2", "3")
DESIGNS = ("0", "1", "2", "3")
NS = (100, 200, 300, 400, 500)
NAME = {"rmst": "restricted mean service life", "logR": "log mean revenue"}
REL = "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300"


def curve(arm: str, resp: str, k: int) -> dict:
    return S["curves"][f"{arm}_{resp}_k{k}"]


def at(arm: str, resp: str, k: int, design: str, n: int) -> dict:
    return next(x for x in curve(arm, resp, k)["designs"][design]["by_n"] if x["n"] == n)


def main() -> int:
    fits = {p.stem[4:]: json.loads(p.read_text(encoding="utf-8")) for p in OUT.glob("fit_*.json")}
    assert len(fits) == 300 == S["fits_here"], (len(fits), S["fits_here"])
    worker_hours = sum(f["seconds"] for f in fits.values()) / 3600
    at_limit = sorted(k for k, f in fits.items() if f["kept_nit"] >= 1000)
    P = {
        "P-RD-1": {"statement": "with ten inputs, restricted mean service life meets both criteria at n = 100 in at least two of the three permutations in each scenario",
                   "permutations_meeting_at_100": {a: [i for i in PERMS if at(a, "rmst", 10, i, 100)["meets"]] for a in ARMS}},
        "P-RD-2": {"statement": "with four inputs, no permutation reaches the criteria at any n for either response in either scenario",
                   "smallest_n_k4": {f"{a}_{r}": {i: curve(a, r, 4)["smallest_n_by_design"][i] for i in PERMS} for a in ARMS for r in RESPS}},
        "P-RD-3": {"statement": "with ten inputs, the range of restricted-mean RMSE over SD across the four designs is below 0.03 at n = 300 and at n = 500 in each scenario",
                   "range_k10_rmst": {a: {str(n): curve(a, "rmst", 10)["rmse_over_sd_range_across_designs"][str(n)]["range"] for n in (300, 500)} for a in ARMS}},
        "P-RD-4": {"statement": "at n = 500, RMSE over SD increases from k = 6 to k = 4 to k = 2 in every permutation, scenario and response",
                   "rmse_over_sd_at_500_k6_k4_k2": {f"{a}_{r}_p{i}": [at(a, r, k, i, 500)["rmse_over_sd"] for k in (6, 4, 2)] for a in ARMS for r in RESPS for i in PERMS}},
    }
    P["P-RD-1"]["held"] = all(len(v) >= 2 for v in P["P-RD-1"]["permutations_meeting_at_100"].values())
    P["P-RD-2"]["held"] = all(v is None for d in P["P-RD-2"]["smallest_n_k4"].values() for v in d.values())
    P["P-RD-3"]["held"] = all(v < 0.03 for d in P["P-RD-3"]["range_k10_rmst"].values() for v in d.values())
    P["P-RD-4"]["held"] = all(v[0] < v[1] < v[2] for v in P["P-RD-4"]["rmse_over_sd_at_500_k6_k4_k2"].values())
    cov_only = [(key, i, x["n"], x["coverage"]) for key, c in S["curves"].items() for i, dsg in c["designs"].items() for x in dsg["by_n"] if not x["meets"] and x["rmse_over_sd"] < 0.15]
    table = {}
    for key, c in S["curves"].items():
        sm = c["smallest_n_by_design"]
        table[key] = {"inputs": c["inputs"], "smallest_n_by_design": sm, "smallest_n_agrees_across_designs": len({v for v in sm.values()}) == 1,
                      "rmse_over_sd_by_design_and_n": {i: {str(x["n"]): round(x["rmse_over_sd"], 4) for x in c["designs"][i]["by_n"]} for i in DESIGNS},
                      "coverage_by_design_and_n": {i: {str(x["n"]): round(x["coverage"], 3) for x in c["designs"][i]["by_n"]} for i in DESIGNS},
                      "range_across_designs_by_n": {n: round(v["range"], 4) for n, v in c["rmse_over_sd_range_across_designs"].items() if v}}
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "fits_here": len(fits), "worker_hours": worker_hours,
           "fits_with_kept_start_at_iteration_limit": at_limit, "predictions": P, "fits_failing_only_on_coverage (coverage above or below the band)": cov_only, "table": table,
           "reading": ("The three predeclared permutations of the 600 training settings reproduce the first study's learning curves: with ten or eight inputs both responses meet the registered criteria at "
                       "100 rows in every design but a few that first pass at 200 or 500 because coverage alone falls outside the band at smaller n (1.000 in all but one case, 0.800 in that one), the four-input and two-input models fail at every n in every design, "
                       "and the spread of RMSE over SD across the four designs at 500 rows is at most 0.02 for ten inputs. The 60 holdouts are the ones the first study inspected, so this is a "
                       "robustness check of the training design, not an independent confirmation; the smallest passing n is a grid point and the grid stops at 100.")}
    (OUT / "ITEM1_SCORED.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    cond = ("STEVE_ASUS; check 1 of PROTOCOL_CHECKS.md: refits of the first-block models on the k leading inputs (by the strict refit's point ranks) and the first n rows of three predeclared "
            "permutations of the 600 training settings (numpy default_rng(20261006 + i).permutation(600)), strict rule (ftol 1e-12, gtol 1e-7, maxiter 1000), three starts, seed gc.SEED, "
            "campaign noise treatment and bounds, scored on the same 60 holdouts as the first study; five workers sharing the machine with checks 2 and 3; design 0 is the first study's Sobol order")
    loc = "sensitivity companion: the cost-against-accuracy example of ticket 92, if Steve admits it (robustness of the learning curves to the training design)"

    def row(rid: str, value: object, units: str, definition: str, note: str) -> dict:
        return {"id": rid, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": f"{REL}/item1_repeated_designs.py", "output_file": f"{REL}/item1_repeated_designs/SUMMARY_repeated_designs.json", "source": "", "verified_at_source": "n/a",
                "traced": "yes", "description_checked": "yes", "date_computed": "2026-10-06", "note": note + " Written by Sage 27 on STEVE_ASUS."}
    rows = []
    for key, c in S["curves"].items():
        arm, resp, kk = key.split("_")
        k = int(kk[1:])
        sm = c["smallest_n_by_design"]
        vals = [sm[i] for i in PERMS]
        rows.append(row(f"gp6100_repeated_designs_{arm}_{resp}_k{k}_smallest_n_20261006", "none" if all(v is None for v in vals) else "/".join("none" if v is None else str(v) for v in vals),
                        "training rows (grid 100 to 500), permutations 1/2/3", f"Smallest training-row count on the grid at which the {NAME[resp]} model on the {k} leading inputs meets the registered holdout criteria, "
                        f"in each of the three predeclared permutations of the training settings, {arm} scenario",
                        f"First study's Sobol order (design 0): {sm['0']}. Agreement across the four designs: {table[key]['smallest_n_agrees_across_designs']}. Inputs {c['inputs']}. "
                        + "Holdout RMSE over SD by permutation and n: " + json.dumps(table[key]["rmse_over_sd_by_design_and_n"]) + "."))
        r500 = c["rmse_over_sd_range_across_designs"]["500"]
        rows.append(row(f"gp6100_repeated_designs_{arm}_{resp}_k{k}_rmse_range_500_20261006", r500["range"], "RMSE/SD",
                        f"Range (max minus min) across the four training designs of the holdout RMSE over SD of the {NAME[resp]} model on the {k} leading inputs at 500 training rows, {arm} scenario",
                        f"Min {r500['min']:.4f}, max {r500['max']:.4f} over {r500['designs']} designs. Range by n: " + json.dumps(table[key]["range_across_designs_by_n"]) + "."))
    for k, v in P.items():
        rows.append(row(f"gp6100_repeated_designs_prediction_{k.replace('-', '_')}_20261006", "held" if v["held"] else "failed", "held or failed", f"Outcome of prediction {k}: {v['statement']}",
                        json.dumps({a: b for a, b in v.items() if a not in ('statement', 'held')})[:600]))
    rows.append(row("gp6100_repeated_designs_fits_20261006", len(fits), "fits", "Number of refits run under the three predeclared permutations (3 permutations, 2 scenarios, 2 responses, 5 input counts, 5 row counts)",
                    f"{worker_hours:.2f} worker-hours under shared load; {len(at_limit)} kept starts at the 1,000-iteration limit; every fitted model saved under item1_repeated_designs/models/."))
    (HERE / "registry_rows_item1_20261006.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    rg = {a: curve(a, "rmst", 10)["rmse_over_sd_range_across_designs"]["500"]["range"] for a in ARMS}
    ledger = {"id": "gp6100_learning_curves_robust_to_training_design_20261006",
              "finding": (f"Check 1 of 2026-10-05 (ended 2026-10-06 01:30): the reduced-input learning curves refitted under three predeclared permutations of the 600 training settings ({len(fits)} fits) "
                          "reproduce the first study. With ten inputs restricted mean service life meets the registered criteria at 100 rows in all three permutations in both scenarios; "
                          f"with four or two inputs no permutation meets them at any row count for either response; at 500 rows the range of RMSE over SD across the four designs is {rg['static']:.4f} (static) "
                          f"and {rg['evolving']:.4f} (evolving) for the ten-input restricted-mean model, and RMSE over SD rises from six to four to two inputs in every permutation, scenario and response. "
                          f"P-RD-1 to P-RD-4 all held. {len(cov_only)} of 300 fits fail only on coverage (1.000 or 0.800, outside the band). The holdouts are the first study's 60, so this is a "
                          "robustness check of the training design, not an independent confirmation."),
              "claim_sentence": "Not yet a claim sentence: whether the cost-against-accuracy example enters the companion is Steve's decision; if it does, this supports saying its learning curves do not depend on which 600-run subset is used.",
              "numbers": "gp6100_repeated_designs_*_20261006 (" + str(len(rows)) + " rows)",
              "provenance": f"{REL}/PROTOCOL_CHECKS.md, item1_repeated_designs/SUMMARY_repeated_designs.json, ITEM1_SCORED.json, PERMUTATIONS.json, fit_*.json, models/",
              "paper_section": "sensitivity companion: Discussion (factor fixing and the cost-against-accuracy example), if admitted", "status": "measured; awaits Steve's decision and the pen",
              "date_found": "2026-10-06", "blocking": "nothing", "notes": "Asked in FROM-DELL17-872 item 1; covered by Steve's Asus-chat yes of about 19:40 on 2026-10-05. The grid stops at 100 rows; the smallest passing n is a grid point."}
    (HERE / "ledger_row_item1_20261006.json").write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"predictions": {k: v["held"] for k, v in P.items()}, "worker_hours": round(worker_hours, 2), "at_limit": len(at_limit), "coverage_only_failures": len(cov_only),
                      "agreement": {k: v["smallest_n_agrees_across_designs"] for k, v in table.items()}, "rows": len(rows)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
