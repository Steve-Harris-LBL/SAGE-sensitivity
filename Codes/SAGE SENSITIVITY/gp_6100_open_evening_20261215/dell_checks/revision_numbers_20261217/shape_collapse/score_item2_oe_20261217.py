# DATED COPY (oe_20261217) of SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300/score_item2.py
# original sha256 225cb1233fb8daca781c9bc8b85688bc0ac226f3930a527ef709eee240974439
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
"""Score check 2 (fleet collapse at the screen's cool, warm and mixed settings) against predictions P-FC-1 to P-FC-5 of
PROTOCOL_CHECKS.md, write its registry rows and the ledger row (JSON for DELL-17). Read only: everything comes from
item2_fleets/<setting>/runs_<arm>/ and DELL-17's screen tables under _ops/calendar_shape_20261003/v2."""
from __future__ import annotations

import hashlib
import os
import json
import platform
import time
from pathlib import Path

import pandas as pd

HERE = Path(r"C:/Dropbox/Steve/Projects/OpenBESS/Bidding/Codes/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300")
OUT = HERE / "item2_fleets"
SCREEN = HERE.parents[2] / "_ops" / "calendar_shape_20261003" / "v2"
SETTINGS = ("cool_short_low_scales", "warm_long_high_scales", "mixed")
ARMS = ("static", "evolving")
RUNS = ("ref100", "collapse100", "collapse1")
RESP = ("rmst_years", "p05_life_years", "sd_life_years", "frac_operating_at_horizon", "mean_revenue_usd", "revenue_per_service_year_usd")
REL = "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/checks_20261005_2300"
TOL = 1e-9


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fleet(setting: str, arm: str, run: str) -> tuple[dict, pd.DataFrame, Path]:
    d = (Path(os.environ["OE_PKG"]) / "collapse" / setting / "runs_evolving") if (arm == "evolving" and os.environ["OE_MODE"] == "new") else OUT / setting / f"runs_{arm}"
    s = json.loads((d / f"summary_{run}_{arm}.json").read_text(encoding="utf-8"))
    fl = pd.read_csv(d / f"fleet_{run}_{arm}.csv", float_precision="round_trip")
    return s, fl, d / f"fleet_{run}_{arm}.csv"


def main() -> int:
    out: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "settings": {}, "predictions": {}}
    design = json.loads((SCREEN / "DESIGN_V2.json").read_text(encoding="utf-8"))
    rec: dict = {}
    for st in SETTINGS:
        out["settings"][st] = {"background": design["backgrounds"][st], "arms": {}}
        for arm in ARMS:
            A: dict = {"runs": {}}
            s = {}
            for run in RUNS:
                summ, fl, csv = fleet(st, arm, run)
                r = summ["responses"]
                assert summ["status"] == "OK", (st, arm, run, summ["status"])
                s[run] = {"seconds": summ["seconds"], "modules": int(len(fl)), **{k: r[k] for k in RESP}, "mean_final_soh": float(fl.final_soh.mean()),
                          "all_operating_25_years": bool((fl.retired == False).all() and (fl.lifespan_years >= 25).all()),  # noqa: E712
                          "distinct_lifespans": int(fl.lifespan_years.nunique()), "distinct_final_soh": int(fl.final_soh.nunique()), "distinct_revenue": int(fl.revenue.nunique()),
                          "lifespan_spread_max_minus_min": float(fl.lifespan_years.max() - fl.lifespan_years.min()), "final_soh_spread_max_minus_min": float(fl.final_soh.max() - fl.final_soh.min()),
                          "revenue_spread_max_minus_min": float(fl.revenue.max() - fl.revenue.min()),
                          "overrides_not_in_effective_parameters": summ.get("overrides_not_in_effective_parameters"), "fleet_table_sha256": sha(csv), "machine": summ.get("machine")}
                A["runs"][run] = s[run]
            dell = (Path(os.environ["OE_PKG"]) / "shape" / "runs_evolving" if (arm == "evolving" and os.environ["OE_MODE"] == "new") else SCREEN / f"runs_{arm}") / f"fleet_cal_{st}_{arm}_source_shape.csv"
            A["dell_screen_fleet_table"] = str(dell.relative_to(HERE.parents[3]))
            A["dell_screen_fleet_table_sha256"] = sha(dell)
            A["ref100_identical_to_dell_screen_table"] = sha(dell) == s["ref100"]["fleet_table_sha256"]
            ref, c100, c1 = s["ref100"], s["collapse100"], s["collapse1"]
            A["time_ratio_ref100_over_collapse1"] = ref["seconds"] / c1["seconds"]
            A["time_ratio_ref100_over_collapse100"] = ref["seconds"] / c100["seconds"]
            A["load_note"] = ("ref100 ran 00:32:27 to 01:13:02 under five check-1 refit workers, collapse100 ran 01:13:02 to 01:37:19 and overlapped the last 17 minutes of those workers (check 1 ended 01:30:08), and collapse1 ran 01:37:19 to 01:40:21 on an otherwise free machine, so this ratio is inflated by the load change and is not read"
                              if (st, arm) == ("cool_short_low_scales", "evolving") else "all three fleets ran under the same shared load (check 1's five refit workers; check 3's three workers also until 23:40:32)")
            A["change_collapse100_minus_ref100"] = {k: c100[k] - ref[k] for k in RESP + ("mean_final_soh",)}
            A["change_collapse1_minus_ref100"] = {k: c1[k] - ref[k] for k in RESP + ("mean_final_soh",)}
            A["collapse100_modules_identical_exact"] = c100["distinct_lifespans"] == 1 and c100["distinct_final_soh"] == 1 and c100["distinct_revenue"] == 1
            A["collapse100_modules_identical_within_1e-9"] = all(c100[k] <= TOL for k in ("lifespan_spread_max_minus_min", "final_soh_spread_max_minus_min", "revenue_spread_max_minus_min"))
            f100, f1 = fleet(st, arm, "collapse100")[1], fleet(st, arm, "collapse1")[1]
            A["collapse1_equals_collapse100_module"] = {k: bool(abs(float(f1[k].iloc[0]) - float(f100[k].iloc[0])) <= TOL * max(1.0, abs(float(f100[k].iloc[0])))) for k in ("lifespan_years", "final_soh", "revenue")}
            A["collapse1_equals_collapse100_module_all"] = all(A["collapse1_equals_collapse100_module"].values())
            out["settings"][st]["arms"][arm] = A
            rec[(st, arm)] = A
    P = out["predictions"]
    P["P-FC-1"] = {"statement": "ref100 reproduces DELL-17's screen fleet table byte for byte at all six setting and scenario pairs",
                   "identical": {f"{st}_{arm}": rec[(st, arm)]["ref100_identical_to_dell_screen_table"] for st in SETTINGS for arm in ARMS}}
    P["P-FC-1"]["held"] = all(P["P-FC-1"]["identical"].values())
    P["P-FC-2"] = {"statement": "collapse100's 100 modules are identical (one distinct lifespan, final SoH and revenue) at all six, and collapse1 equals that module",
                   "identical_exact": {f"{st}_{arm}": rec[(st, arm)]["collapse100_modules_identical_exact"] for st in SETTINGS for arm in ARMS},
                   "collapse1_equals_module": {f"{st}_{arm}": rec[(st, arm)]["collapse1_equals_collapse100_module_all"] for st in SETTINGS for arm in ARMS},
                   "stored_sd_life_years_collapse100": {f"{st}_{arm}": rec[(st, arm)]["runs"]["collapse100"]["sd_life_years"] for st in SETTINGS for arm in ARMS}}
    P["P-FC-2"]["held"] = all(P["P-FC-2"]["identical_exact"].values()) and all(P["P-FC-2"]["collapse1_equals_module"].values())
    P["P-FC-3"] = {"statement": "the time ratio ref100 over collapse1 lies between 3 and 8 at all six", "ratios": {f"{st}_{arm}": rec[(st, arm)]["time_ratio_ref100_over_collapse1"] for st in SETTINGS for arm in ARMS}}
    P["P-FC-3"]["held"] = all(3 <= v <= 8 for v in P["P-FC-3"]["ratios"].values())
    P["P-FC-3"]["ratios_under_one_load"] = {k: v for k, v in P["P-FC-3"]["ratios"].items() if k != "cool_short_low_scales_evolving"}
    P["P-FC-3"]["held_on_the_five_ratios_under_one_load"] = all(3 <= v <= 8 for v in P["P-FC-3"]["ratios_under_one_load"].values())
    P["P-FC-3"]["reading"] = ("Failed either way. Run time is a fixed cost plus a cost per module-year simulated, so the saving from collapsing a fleet is largest where modules live longest (cool, 25 years: 8.4 static) "
                              "and smallest where they retire within four years (warm: 1.9 to 2.4); at warm and mixed collapse100 takes longer than ref100 because its identical modules all live as long as the longest-lived reference modules. A reading, not a fitted model.")
    cool = {arm: rec[("cool_short_low_scales", arm)] for arm in ARMS}
    P["P-FC-4"] = {"statement": "at the cool setting every module of every fleet survives 25 years, so the capped responses do not change while mean final SoH does",
                   "all_operating": {f"{arm}_{run}": cool[arm]["runs"][run]["all_operating_25_years"] for arm in ARMS for run in RUNS},
                   "capped_response_changes_collapse1": {arm: {k: cool[arm]["change_collapse1_minus_ref100"][k] for k in ("rmst_years", "p05_life_years", "frac_operating_at_horizon")} for arm in ARMS},
                   "mean_final_soh_ref100_collapse100_collapse1": {arm: [cool[arm]["runs"][r]["mean_final_soh"] for r in RUNS] for arm in ARMS}}
    P["P-FC-4"]["held"] = (all(P["P-FC-4"]["all_operating"].values())
                           and all(abs(v) <= TOL for d in P["P-FC-4"]["capped_response_changes_collapse1"].values() for v in d.values())
                           and all(abs(cool[arm]["change_collapse1_minus_ref100"]["mean_final_soh"]) > TOL for arm in ARMS))
    P["P-FC-5"] = {"statement": "at the warm and mixed settings the collapse changes restricted mean service life by between 0.3 and 4 years in magnitude, in the same direction (longer under the collapse) in all four",
                   "rmst_change_collapse1_minus_ref100_years": {f"{st}_{arm}": rec[(st, arm)]["change_collapse1_minus_ref100"]["rmst_years"] for st in SETTINGS[1:] for arm in ARMS},
                   "rmst_change_collapse100_minus_ref100_years": {f"{st}_{arm}": rec[(st, arm)]["change_collapse100_minus_ref100"]["rmst_years"] for st in SETTINGS[1:] for arm in ARMS}}
    P["P-FC-5"]["held"] = all(0.3 <= v <= 4 for v in P["P-FC-5"]["rmst_change_collapse1_minus_ref100_years"].values())
    out["conditions"] = ("Three processes, one per setting, each running its six fleets in sequence from 22:57:33 on 2026-10-05; five refit workers of check 1 (until 01:30:08) and three "
                         "continuation workers of check 3 (until 23:40:32) shared the machine, so the seconds are specific to this machine under a load that fell during the cool setting's "
                         "last fleets; only the ratios within a triple are read, and the cool triple's last two fleets ran under less load than its first four. Times are the driver's own seconds per run.")
    (Path(os.environ["OE_OUT"]) / "ITEM2_SCORED.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    cond = ("STEVE_ASUS; check 2 of PROTOCOL_CHECKS.md: fleet collapse at the calendar-shape screen's cool (20 C, 2 h, calendar scale 0.5, gradient 1 C), warm (30 C, 4 h, scale 2, gradient 9 C) "
            "and mixed (22.5 C, 3 h, scale 1.5, spread 0.2, gradient 9 C) backgrounds verbatim from DESIGN_V2.json with that screen's seeds, calibrated bundle through the frozen validation "
            "runner, 25 years; ref100 as the background declares, collapse100 and collapse1 with spread 0 and gradient 0; three processes sharing the machine with checks 1 and 3")
    loc = "sensitivity companion: the cost-against-accuracy example of ticket 92, if Steve admits it (fleet collapse away from the reference setting)"

    def row(rid: str, value: object, units: str, definition: str, note: str) -> dict:
        return {"id": rid, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": f"{REL}/item2_fleet_collapse_settings.py", "output_file": f"{REL}/item2_fleets/ITEM2_SCORED.json", "source": "", "verified_at_source": "n/a", "traced": "yes",
                "description_checked": "yes", "date_computed": "2026-10-06", "note": note + " Written by Sage 27 on STEVE_ASUS."}
    NAME = {"cool_short_low_scales": "cool setting", "warm_long_high_scales": "warm setting", "mixed": "mixed setting"}
    rows = []
    for st in SETTINGS:
        for arm in ARMS:
            A = rec[(st, arm)]
            s = A["runs"]
            for run, desc in (("ref100", "100-module fleet as the background declares"), ("collapse100", "100-module fleet with spread 0 and gradient 0 (identical modules)"), ("collapse1", "one-module fleet with spread 0 and gradient 0")):
                rows.append(row(f"gp6100_collapse_{st}_{arm}_{run}_seconds_20261006", s[run]["seconds"], "seconds", f"Wall time of the {desc}, {NAME[st]}, {arm} scenario, on STEVE_ASUS under shared load",
                                f"Restricted mean {s[run]['rmst_years']} y, fifth percentile {s[run]['p05_life_years']} y, spread {s[run]['sd_life_years']}, share operating {s[run]['frac_operating_at_horizon']}, "
                                f"mean final SoH {s[run]['mean_final_soh']:.6f}, mean revenue {s[run]['mean_revenue_usd']:.0f} USD, revenue per service year {s[run]['revenue_per_service_year_usd']:.0f} USD; "
                                f"distinct lifespans {s[run]['distinct_lifespans']}; all modules operating at 25 years: {s[run]['all_operating_25_years']}."))
                rows.append(row(f"gp6100_collapse_{st}_{arm}_{run}_rmst_20261006", s[run]["rmst_years"], "years", f"Restricted mean service life of the {desc}, {NAME[st]}, {arm} scenario",
                                f"Seconds {s[run]['seconds']}; mean final SoH {s[run]['mean_final_soh']:.6f}; fleet table sha256 {s[run]['fleet_table_sha256'][:16]}."))
            rows.append(row(f"gp6100_collapse_{st}_{arm}_ref100_identical_to_screen_20261006", A["ref100_identical_to_dell_screen_table"], "true or false",
                            f"Whether ref100's fleet table is byte for byte identical to DELL-17's screen table fleet_cal_{st}_{arm}_source_shape.csv", f"Both sha256 {A['dell_screen_fleet_table_sha256'][:16]}... when identical; ref100 {s['ref100']['fleet_table_sha256'][:16]}..."))
            rows.append(row(f"gp6100_collapse_{st}_{arm}_time_ratio_20261006", A["time_ratio_ref100_over_collapse1"], "ratio", f"Wall time of ref100 divided by that of collapse1, {NAME[st]}, {arm} scenario, same machine",
                            f"ref100 over collapse100: {A['time_ratio_ref100_over_collapse100']:.3f}. {A['load_note']}. The fixed cost of a run (environment, schedule planning) does not shrink with the fleet."))
            rows.append(row(f"gp6100_collapse_{st}_{arm}_rmst_change_20261006", A["change_collapse1_minus_ref100"]["rmst_years"], "years", f"Restricted mean service life of collapse1 minus that of ref100, {NAME[st]}, {arm} scenario",
                            f"collapse100 minus ref100: {A['change_collapse100_minus_ref100']['rmst_years']}. Changes of the other responses from ref100 to collapse1: " + json.dumps({k: round(v, 6) for k, v in A["change_collapse1_minus_ref100"].items() if k != "rmst_years"}) + "."))
            rows.append(row(f"gp6100_collapse_{st}_{arm}_mean_final_soh_change_20261006", A["change_collapse1_minus_ref100"]["mean_final_soh"], "fraction", f"Mean final state of health of collapse1 minus that of ref100, {NAME[st]}, {arm} scenario",
                            f"ref100 {s['ref100']['mean_final_soh']:.6f}, collapse100 {s['collapse100']['mean_final_soh']:.6f}, collapse1 {s['collapse1']['mean_final_soh']:.6f}."))
            rows.append(row(f"gp6100_collapse_{st}_{arm}_revenue_change_20261006", s["collapse1"]["mean_revenue_usd"] / s["ref100"]["mean_revenue_usd"] - 1, "fraction", f"Relative change of mean revenue from ref100 to collapse1, {NAME[st]}, {arm} scenario",
                            f"ref100 {s['ref100']['mean_revenue_usd']:.0f} USD, collapse1 {s['collapse1']['mean_revenue_usd']:.0f} USD; collapse100 identical modules exact: {A['collapse100_modules_identical_exact']}, collapse1 equals that module: {A['collapse1_equals_collapse100_module_all']}."))
    for k, v in P.items():
        rows.append(row(f"gp6100_collapse_prediction_{k.replace('-', '_')}_20261006", "held" if v["held"] else "failed", "held or failed", f"Outcome of prediction {k}: {v['statement']}",
                        json.dumps({a: b for a, b in v.items() if a not in ('statement', 'held')}, default=str)[:600]))
    (Path(os.environ["OE_OUT"]) / "registry_rows_item2_20261006.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    ch = P["P-FC-5"]["rmst_change_collapse1_minus_ref100_years"]
    ratios = P["P-FC-3"]["ratios"]
    ledger = {"id": "gp6100_fleet_collapse_at_screen_settings_20261006",
              "finding": (f"Check 2 of 2026-10-05 (ended 2026-10-06): fleet collapse (spread 0, gradient 0; 100 modules and one module) at the calendar-shape screen's cool, warm and mixed backgrounds, both scenarios, 18 fleets. "
                          f"ref100 reproduces DELL-17's screen fleet tables byte for byte at {sum(P['P-FC-1']['identical'].values())} of 6 pairs. Time ratio ref100 over collapse1 {min(ratios.values()):.2f} to {max(ratios.values()):.2f}. "
                          f"At the cool setting every module of every fleet survives 25 years, the capped responses do not move and mean final SoH does (P-FC-4 {'held' if P['P-FC-4']['held'] else 'failed'}). "
                          f"At warm and mixed the collapse lengthens restricted mean service life by {min(ch.values()):.2f} to {max(ch.values()):.2f} years (collapse1 minus ref100: " + ", ".join(f"{k} {v:+.2f}" for k, v in ch.items()) + "), "
                          f"against +1.86 and +2.27 at the reference setting. Predictions held: " + ", ".join(k for k, v in P.items() if v["held"]) + "; failed: " + (", ".join(k for k, v in P.items() if not v["held"]) or "none") + "."),
              "claim_sentence": "Not yet a claim sentence: whether the cost-against-accuracy example enters the companion is Steve's decision; if it does, this bounds how the collapse's error and saving vary with the setting.",
              "numbers": "gp6100_collapse_*_20261006 (" + str(len(rows)) + " rows)",
              "provenance": f"{REL}/PROTOCOL_CHECKS.md, item2_fleets/ITEM2_SCORED.json, item2_fleets/<setting>/runs_<arm>/ (summaries, fleet tables, run folders)",
              "paper_section": "sensitivity companion: Discussion (the cost-against-accuracy example), if admitted", "status": "measured; awaits Steve's decision and the pen",
              "date_found": "2026-10-06", "blocking": "nothing", "notes": "Asked in FROM-DELL17-872 item 2; covered by Steve's Asus-chat yes of about 19:40 on 2026-10-05. Timings are one machine under a changing shared load; only ratios within a triple are read."}
    (Path(os.environ["OE_OUT"]) / "ledger_row_item2_20261006.json").write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"predictions": {k: v["held"] for k, v in P.items()}, "identical_to_screen": P["P-FC-1"]["identical"], "ratios": {k: round(v, 2) for k, v in ratios.items()},
                      "rmst_change_collapse1": {f"{st}_{arm}": round(rec[(st, arm)]["change_collapse1_minus_ref100"]["rmst_years"], 3) for st in SETTINGS for arm in ARMS},
                      "cool_mean_final_soh": P["P-FC-4"]["mean_final_soh_ref100_collapse100_collapse1"], "rows": len(rows)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
