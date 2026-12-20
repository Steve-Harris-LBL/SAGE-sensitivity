"""Turn a VALIDATION_SCORE_*.json written by the frozen scorer into (1) a condensed report, (2) registry rows, (3) a ledger row as
JSON for DELL-17. Written by Sage 27 on STEVE_ASUS on 2026-10-05 at about 09:00, BEFORE the validation run ended and before any
validation response had been read, so that what is reported and registered is fixed in advance and does not depend on the outcome.

It computes nothing. Every number is copied from the score. The scorer (score_validation.py, sha256 8815c4a1...) decides every
reading; this file only selects and names. What is selected:
  - the stream checks (V0) and the reproduction (V1);
  - the six predictions P-VAL-1 to 6, held or failed, with their operands;
  - the calendar-loss sweeps (V2): steps and rises;
  - the plateau pairs (V3): how many are exactly zero, how many are open, and what block G settled if it ran;
  - the 20 primary comparisons (restricted mean service life, both arms, ten inputs, the strict refit), each with the simulator's
    statistic, the emulator's posterior mean and 90 percent interval, and the scorer's reading, plus the same for the registered fit;
  - the simulator's and the emulator's orderings of the ten inputs;
  - the environment-only variance by class (V5) against each emulator's learned noise constant;
  - the step pairs (V4b), the standardized differences and the sign agreement of the leading inputs.

Run (from Codes), after the scorer:
  _env/dv/Scripts/python.exe "<this file>" [--score <VALIDATION_SCORE_*.json>] [--synthetic]
Writes into asus_lane_sage27/validation_report/: VALIDATION_REPORT_<stamp>.json, registry_rows_validation_<stamp>.json,
ledger_row_validation_<stamp>.json. With --synthetic the outputs carry SYNTHETIC in their names and must never be registered.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMP = HERE.parent
VAL = CAMP / "validation_20261003"
CODES = CAMP.parents[2]
OUT = HERE / "validation_report"
FROZEN_SCORER = "8815c4a1240a360eb41b303f03d20b791faf6dba8149c7948a8746f74990b561"
WRITER_NOTE = " Written by Sage 27 on STEVE_ASUS."
NAMES = {"container_baseline": "container temperature", "num_discharge_hours": "discharge duration", "vertical_temp_gradient_C": "rack-temperature gradient",
         "calendar_loss_scale": "calendar-loss scale", "cycle_anchor_ratio": "cycling anchor ratio", "cycle_exponent": "cycling exponent",
         "cycle_depth_slope": "cycling depth-slope multiplier", "sigma_manufacturing_quality": "manufacturing-quality spread",
         "degradation_price_ratio": "degradation-price ratio", "eta_bol": "beginning-of-life efficiency"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return str(p.resolve().relative_to(CODES)).replace("\\", "/")


def condense(s: dict) -> dict:
    prim = s.get("primary_emulator (the strict refit)")
    emus = s.get("emulators", [])
    other = [e for e in emus if e != prim]
    v0, v1, v2, v3, v4, v5 = s["V0_streams"], s["V1_reproduction"], s["V2_sweeps"], s["V3_plateau"], s["V4_finite_differences"], s["V5_environment_variance"]
    rep: dict = {"blocks": s.get("blocks"), "emulators": emus, "primary_emulator": prim, "scorer_sha256": s.get("scorer_sha256"), "scorer_is_the_frozen_one": s.get("scorer_sha256") == FROZEN_SCORER,
                 "emulator_known_answer_control_passes": (s.get("emulator_known_answer_control") or {}).get("passes")}
    rep["V0_streams"] = {"holds": v0["holds"], "environment_groups": v0["environment_groups"], "environment_groups_failing": len(v0["environment_groups_failing"]),
                         "container_noise_groups_failing": len(v0["container_noise_groups_failing"]), "module_groups": v0["module_groups"], "module_groups_failing": len(v0["module_groups_failing"]),
                         "runs_without_environment_record": v0["runs_without_environment_record"]}
    rep["V1_reproduction"] = {"holds": v1["holds"], "reruns": v1["reruns"]}
    rep["predictions"] = {k: v["held"] for k, v in s["predictions"].items()}
    rep["prediction_operands"] = {k: {a: b for a, b in v.items() if a != "held"} for k, v in s["predictions"].items()}
    sw = v2["sweeps"]
    rep["V2_sweeps"] = {"sweeps": len(sw), "steps": v2["steps"], "rises_share_operating": v2["rises_share_operating"], "rises_restricted_mean_life": v2["rises_restricted_mean_life"],
                        "modules_whose_capped_life_rises_at_some_step (sum over sweeps and steps)": sum(sum(x["modules_whose_capped_life_rises_per_step"]) for x in sw),
                        "reading_if_no_rise": v2.get("reading_if_no_rise"),
                        "emulators": {e: {resp: {"steps_at_which_the_posterior_mean_rises": sum(x["emulators"][e][resp]["steps_at_which_the_mean_rises"] for x in sw),
                                                 "simulator_values_inside_95pct_predictive_interval": sum(x["emulators"][e][resp]["simulator_values_inside_95pct_predictive_interval"] for x in sw),
                                                 "of": sum(x["emulators"][e][resp]["of"] for x in sw),
                                                 "largest_ratio_of_emulator_to_simulator_total_variation": max((x["emulators"][e][resp]["total_variation"] / x["simulator"][key]["total_variation"]
                                                                                                                for x in sw if x["simulator"][key]["total_variation"] > 0), default=None)}
                                          for resp, key in (("rmst", "restricted_mean_life"), ("frac_op", "share_operating"))} for e in emus}}
    pairs, gp = v3["pairs"], v3["pairs_at_half_width_0.01 (block G)"]
    rep["V3_plateau"] = {"pairs": len(pairs), "exactly_zero_at_half_width_0.05": sum(1 for r in pairs if r["exact_zero_at_half_width_0.05"]),
                         "every_module_operating_in_both": sum(1 for r in pairs if r["every_module_operating_in_both"]),
                         "inference_at_0.01": dict(Counter(r["reviewer_inference_at_0.01"] for r in pairs)), "pairs_open (need block G)": v3["pairs_open (need block G)"],
                         "block_G_pairs_scored": len(gp), "confirmed_at_every_plateau_setting": v3.get("reviewer_inference_confirmed_at_every_plateau_setting"),
                         "not_zero_pairs": [{"setting": r["setting"], "coordinate": r["coordinate"], "rmst_slope": r["sim"]["rmst"]["slope"], "frac_op_slope": r["sim"]["frac_op"]["slope"],
                                             "inference": r["reviewer_inference_at_0.01"]} for r in pairs if not r["exact_zero_at_half_width_0.05"]]}
    comps = []
    for x in v4["by_input"]:
        if x["response"] != "rmst":
            continue
        row = {"arm": x["arm"], "coordinate": x["coordinate"], "locations": x["locations"], "simulator_mean_abs_slope_one_environment": x["simulator_mean_abs_slope_one_environment"],
               "simulator_mean_abs_of_replicate_averaged_slope": x.get("simulator_mean_abs_of_environment_averaged_slope"),
               "locations_with_three_environments": len(x.get("locations_with_three_environments", [])), "fleet_replicates_at_those_locations": x.get("fleet_replicates_at_those_locations"), "emulators": {}}
        for e in emus:
            ent = x["emulators"].get(e)
            if ent is None:
                continue
            used = ent.get("three_environments") or ent["one_environment"]
            row["emulators"][e] = {"primary": ent.get("primary"), "reading_used": ent["reading_used"], "statistic_compared": "three environments" if "three_environments" in ent else "one environment",
                                   "posterior_mean": used["posterior_mean"], "p05": used["p05"], "p95": used["p95"], "abs_slope_of_posterior_mean": used.get("abs_slope_of_posterior_mean"),
                                   "one_environment": {k: ent["one_environment"][k] for k in ("posterior_mean", "p05", "p95", "reading")},
                                   "standardized_differences": ent.get("three_environments", {}).get("standardized_differences_with_replicate_standard_error")}
        row["simulator_statistic_compared"] = row["simulator_mean_abs_of_replicate_averaged_slope"] if row["simulator_mean_abs_of_replicate_averaged_slope"] is not None else row["simulator_mean_abs_slope_one_environment"]
        comps.append(row)
    rep["primary_comparisons"] = {"emulator": prim, "count": len(comps), "readings": dict(Counter(c["emulators"][prim]["reading_used"] for c in comps if prim in c["emulators"])),
                                  "not_consistent": v4.get("primary_comparisons", {}).get("not_consistent"), "note": v4.get("primary_comparisons", {}).get("note"), "rows": comps}
    for e in other:
        rep[f"same_comparisons_under {e}"] = dict(Counter(c["emulators"][e]["reading_used"] for c in comps if e in c["emulators"]))
    rep["rankings_rmst"] = {arm: {k: v for k, v in r["rmst"].items()} for arm, r in v4["rankings"].items()}
    rep["leading_sign_agreement_rmst"] = [{"arm": x["arm"], "coordinate": x["coordinate"], "emulator": x["emulator"], "agree": x["rmst"], "of": x["of"]} for x in v4["leading_sign_agreement"]]
    rep["standardized_differences"] = {k: v for k, v in v4["standardized_differences"].items() if k.endswith("| rmst")}
    rep["second_differences_count"] = len(v4["second_differences"])
    rep["V4b_step_pairs"] = {"items": len(s.get("V4b_step_pairs", [])), "step_stable_rmst": sum(1 for x in s.get("V4b_step_pairs", []) if x["step_stable"]["rmst"]),
                             "step_stable_frac_op": sum(1 for x in s.get("V4b_step_pairs", []) if x["step_stable"]["frac_op"]),
                             "not_stable": [{"arm": x["arm"], "location": x["location"], "coordinate": x["coordinate"], "slopes": x["slopes"]} for x in s.get("V4b_step_pairs", [])
                                            if not (x["step_stable"]["rmst"] and x["step_stable"]["frac_op"])]}
    rep["V5_environment_variance"] = {"locations": len(v5["by_location"]),
                                      "locations_with_every_module_operating_in_every_environment": sum(1 for x in v5["by_location"] if x["every_module_operating_in_every_environment"]),
                                      "by_class": [{"arm": x["arm"], "class": x["class"], "response": x["response"], "locations": x["locations"], "class_variance": x["class_variance"],
                                                    "degrees_of_freedom": x["degrees_of_freedom"], "interval95": x.get("interval95 (assumes one variance within the class)"),
                                                    "reading_if_zero": x.get("reading"), "emulators": x["emulators"]} for x in v5["by_class"]]}
    rep["V6_pairs_across_environments"] = {"pairs": len(s["V6_pairs_across_environments"]), "with_fleet_replicates": sum(1 for x in s["V6_pairs_across_environments"] if x.get("slopes_by_fleet (one environment)"))}
    return rep


def registry_rows(rep: dict, score_path: Path, stamp: str, synthetic: bool) -> list[dict]:
    cond = ("STEVE_ASUS; simulator validation of the 6,100 kWh sensitivity emulators (validation_20261003, frozen 2026-10-03, FREEZE.json c1ecda35), blocks "
            + ",".join(rep["blocks"] or []) + "; scored by the frozen score_validation.py (8815c4a1); primary emulator " + str(rep["primary_emulator"]))
    loc = "sensitivity companion: the simulator-validation paragraphs and SI section; the pen-holder places the frozen outcome sentences (MANUSCRIPT_OUTCOME_SENTENCES_v2.md)"
    script = rel(VAL / "score_validation.py")
    out = rel(score_path)
    tag = "SYNTHETIC_" if synthetic else ""

    def row(rid: str, value: object, units: str, definition: str, note: str = "") -> dict:
        return {"id": f"gp6100_val_{tag}{rid}_20261005", "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc,
                "provenance_class": "computed_here", "computing_script": script, "output_file": out, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                "date_computed": time.strftime("%Y-%m-%d"), "note": (note + WRITER_NOTE).strip()}

    hf = lambda b: "held" if b else "failed"   # noqa: E731
    rows = [row("streams_hold", str(bool(rep["V0_streams"]["holds"])).lower(), "true or false",
                "Whether every group of validation fleets that shares an environment seed has one environment fingerprint and one container-noise record, and every group that shares a fleet seed has identical modules",
                f"{rep['V0_streams']['environment_groups']} environment groups, {rep['V0_streams']['module_groups']} module groups; failing: {rep['V0_streams']['environment_groups_failing']}, "
                f"{rep['V0_streams']['container_noise_groups_failing']}, {rep['V0_streams']['module_groups_failing']}.")]
    pdef = {"P-VAL-1": "the two reruns of stored first-block fleets reproduce their stored fleet tables exactly", "P-VAL-2": "every plateau pair is exactly zero in restricted mean service life and operating share at half-width 0.05",
            "P-VAL-3": "no rise of operating share or restricted mean service life along the calendar-loss sweeps", "P-VAL-4": "the simulator's four largest restricted-mean effects are the four leading inputs in both arms",
            "P-VAL-5": "the simulator's mean absolute slope of each of the four weak inputs is below the tabulated emulator value in both arms", "P-VAL-6": "the SD of restricted mean service life over five environments is below 0.5 year at every tested location"}
    for k, held in rep["predictions"].items():
        rows.append(row(f"prediction_{k.replace('-', '_')}", hf(held), "held or failed", f"Outcome of validation prediction {k}: {pdef.get(k, '')}", json.dumps(rep["prediction_operands"].get(k), default=str)[:900]))
    v2 = rep["V2_sweeps"]
    rows += [row("sweep_steps", v2["steps"], "steps", "Steps along the calendar-loss scale in the validation sweeps (eight sweeps of nine settings)"),
             row("sweep_rises_restricted_mean_life", v2["rises_restricted_mean_life"], f"steps of {v2['steps']}", "Sweep steps at which the simulator's restricted mean service life rises as the calendar-loss scale increases"),
             row("sweep_rises_operating_share", v2["rises_share_operating"], f"steps of {v2['steps']}", "Sweep steps at which the simulator's share operating at 25 years rises as the calendar-loss scale increases")]
    v3 = rep["V3_plateau"]
    rows += [row("plateau_pairs_exactly_zero", v3["exactly_zero_at_half_width_0.05"], f"pairs of {v3['pairs']}",
                 "Plateau pairs (weak inputs at stored training settings where every module operates) whose simulator change is exactly zero in restricted mean service life and operating share at half-width 0.05",
                 "Inferences: " + json.dumps(v3["inference_at_0.01"]) + f". Block G pairs scored: {v3['block_G_pairs_scored']}."),
             row("plateau_pairs_open", len(v3["pairs_open (need block G)"]), "pairs", "Plateau pairs not exactly zero at half-width 0.05 and not yet rerun at half-width 0.01 (block G)")]
    pc = rep["primary_comparisons"]
    rows.append(row("primary_comparisons_consistent", pc["readings"].get("consistent", 0), f"comparisons of {pc['count']}",
                    "Primary comparisons (restricted mean service life, two arms, ten inputs, strict refit) in which the simulator's statistic lies inside the emulator's 90 percent interval",
                    "All readings: " + json.dumps(pc["readings"]) + ". Not consistent: " + json.dumps(pc["not_consistent"]) + ". " + str(pc["note"])))
    for c in pc["rows"]:
        e = c["emulators"].get(pc["emulator"], {})
        others = {k: v["reading_used"] for k, v in c["emulators"].items() if k != pc["emulator"]}
        rows.append(row(f"primary_{c['arm']}_{c['coordinate']}_simulator", c["simulator_statistic_compared"], "years per full normalized range (duration: years, 2 to 4 h)",
                        f"Simulator's mean absolute paired slope of restricted mean service life in {NAMES.get(c['coordinate'], c['coordinate'])}, {c['arm']} arm, over the validation locations "
                        f"({e.get('statistic_compared')}; slopes averaged over replicates before the absolute value where replicates exist)",
                        f"Emulator ({pc['emulator']}): posterior mean {e.get('posterior_mean')}, 90 percent interval {e.get('p05')} to {e.get('p95')}; reading: {e.get('reading_used')}. "
                        f"One environment: simulator {c['simulator_mean_abs_slope_one_environment']}, emulator {json.dumps(e.get('one_environment'))}. Other emulators: {json.dumps(others)}. Locations {c['locations']}."))
        rows.append(row(f"primary_{c['arm']}_{c['coordinate']}_emulator", e.get("posterior_mean"), "years per full normalized range (duration: years, 2 to 4 h)",
                        f"Strict-refit emulator's posterior mean of the same statistic (mean absolute slope of restricted mean service life in {NAMES.get(c['coordinate'], c['coordinate'])}, {c['arm']} arm, at the validation pairs)",
                        f"90 percent interval {e.get('p05')} to {e.get('p95')}; reading {e.get('reading_used')}."))
    for arm, r in rep["rankings_rmst"].items():
        rows.append(row(f"simulator_order_{arm}", " > ".join(r["simulator_one_environment"]), "order of ten inputs",
                        f"Simulator's order of the ten inputs by mean absolute paired slope of restricted mean service life over the validation locations, one environment, {arm} arm",
                        "Emulator orders: " + json.dumps({k: v for k, v in r.items() if k not in ("simulator_one_environment", "simulator_mean_abs_slope")})[:700]))
    for x in rep["V5_environment_variance"]["by_class"]:
        rows.append(row(f"environment_variance_{x['arm']}_{x['class']}_{x['response']}", x["class_variance"], "modeled-scale variance",
                        f"Pooled variance of {x['response']} over environment-only replicates (five environments per location) for the {x['class']} class of locations, {x['arm']} arm",
                        f"{x['locations']} locations, {x['degrees_of_freedom']} degrees of freedom; 95 percent interval {x['interval95']}; {x.get('reading_if_zero') or ''} emulators: {json.dumps(x['emulators'])[:500]}"))
    sds = (rep["prediction_operands"].get("P-VAL-6") or {}).get("sd_of_restricted_mean_life_over_five_environments") or {}
    if sds:
        rows.append(row("environment_sd_rmst_largest", max(sds.values()), "years", "Largest SD of restricted mean service life over five environments among the tested locations", json.dumps(sds)[:900]))
    b = rep["V4b_step_pairs"]
    rows += [row("step_pairs_stable_rmst", b["step_stable_rmst"], f"items of {b['items']}", "Step-pair items whose restricted-mean slope at the narrower steps stays within the declared tolerance of the slope at half-width 0.05",
                 "Not stable: " + json.dumps(b["not_stable"])[:700]),
             row("step_pairs_stable_operating_share", b["step_stable_frac_op"], f"items of {b['items']}", "Step-pair items whose operating-share slope at the narrower steps stays within the declared tolerance of the slope at half-width 0.05")]
    for k, v in rep["standardized_differences"].items():
        if rep["primary_emulator"] and rep["primary_emulator"] in k:
            lab = "new_locations" if "block_A" in k else "edge_training_settings"
            rows.append(row(f"standardized_differences_beyond_2_{lab}", v["beyond_2"], f"pairs of {v['n']}",
                            f"Validation pairs ({lab.replace('_', ' ')}) whose simulator slope of restricted mean service life differs from the strict refit's posterior mean slope by more than 2 posterior SDs",
                            f"Beyond 3: {v['beyond_3']}. {v['note']}"))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", default="")
    ap.add_argument("--synthetic", action="store_true")
    a = ap.parse_args()
    cands = sorted(VAL.glob("VALIDATION_SCORE_*.json"))
    path = Path(a.score) if a.score else (cands[-1] if cands else None)
    if path is None or not path.exists():
        raise SystemExit("no VALIDATION_SCORE_*.json found; run the scorer first")
    s = json.loads(path.read_text(encoding="utf-8"))
    is_synth = "SYNTHETIC" in str(s.get("label", "")).upper()
    if is_synth != a.synthetic:
        raise SystemExit("REFUSING: the score's label and --synthetic disagree (a synthetic score is never reported as the validation, and the reverse)")
    rep = condense(s)
    stamp = ("SYNTHETIC_" if a.synthetic else "") + time.strftime("%Y%m%d_%H%M%S")
    OUT.mkdir(exist_ok=True)
    head = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "score_file": rel(path), "score_sha256": sha(path),
            "score_written": s.get("written"), "label": s.get("label"), "this_script_sha256": sha(Path(__file__).resolve())}
    (OUT / f"VALIDATION_REPORT_{stamp}.json").write_text(json.dumps({**head, **rep}, indent=1, default=str) + "\n", encoding="utf-8")
    rows = registry_rows(rep, path, stamp, a.synthetic)
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"duplicate registry ids: {[k for k, v in Counter(ids).items() if v > 1]}")
    (OUT / f"registry_rows_validation_{stamp}.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    pc = rep["primary_comparisons"]
    ledger = {"id": ("SYNTHETIC_" if a.synthetic else "") + "gp6100_simulator_validation_result_20261005",
              "finding": ("Simulator validation of the 6,100 kWh sensitivity emulators, scored by the frozen scorer: predictions "
                          + ", ".join(f"{k} {'held' if v else 'FAILED'}" for k, v in rep["predictions"].items())
                          + f". Primary comparisons (restricted mean service life, strict refit): {json.dumps(pc['readings'])} of {pc['count']}; not consistent: {json.dumps(pc['not_consistent'])}. "
                          + f"Sweeps: {rep['V2_sweeps']['rises_restricted_mean_life']} rises of restricted mean life and {rep['V2_sweeps']['rises_share_operating']} of operating share in {rep['V2_sweeps']['steps']} steps. "
                          + f"Plateau pairs exactly zero: {rep['V3_plateau']['exactly_zero_at_half_width_0.05']} of {rep['V3_plateau']['pairs']}. Streams hold: {rep['V0_streams']['holds']}."),
              "claim_sentence": "Not a claim sentence: the result record. The claim sentences are the pen-holder's frozen outcome sentences (MANUSCRIPT_OUTCOME_SENTENCES_v2.md), chosen by these readings.",
              "numbers": "; ".join(ids[:40]) + ("; and the further gp6100_val_* rows of 2026-10-05" if len(ids) > 40 else ""),
              "provenance": rel(path) + "; condensed in " + rel(OUT / f"VALIDATION_REPORT_{stamp}.json"),
              "paper_section": "sensitivity companion: simulator-validation paragraphs of the main text and the SI",
              "status": "scored; the outcome sentences are the pen-holder's to place", "date_found": time.strftime("%Y-%m-%d"),
              "blocking": "the companion's validation text", "notes": "Design, scorer, predictions and outcome sentences were frozen on 2026-10-03 before any validation fleet ran; no validation response was read before the run ended."}
    (OUT / f"ledger_row_validation_{stamp}.json").write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    # the plain summary
    print(f"score {path.name} ({s.get('written')}); blocks {rep['blocks']}; scorer frozen: {rep['scorer_is_the_frozen_one']}; emulator control passes: {rep['emulator_known_answer_control_passes']}")
    print(f"V0 streams hold: {rep['V0_streams']['holds']}   V1 reproduction holds: {rep['V1_reproduction']['holds']}")
    print("predictions:", {k: ("held" if v else "FAILED") for k, v in rep["predictions"].items()})
    print(f"sweeps: {rep['V2_sweeps']['steps']} steps; rises rmst {rep['V2_sweeps']['rises_restricted_mean_life']}, operating share {rep['V2_sweeps']['rises_share_operating']}")
    print(f"plateau: {rep['V3_plateau']['exactly_zero_at_half_width_0.05']} of {rep['V3_plateau']['pairs']} exactly zero; open {len(rep['V3_plateau']['pairs_open (need block G)'])}; inferences {rep['V3_plateau']['inference_at_0.01']}")
    print(f"primary comparisons ({pc['emulator']}): {pc['readings']}")
    for c in pc["rows"]:
        e = c["emulators"].get(pc["emulator"], {})
        print(f"  {c['arm']:8s} {c['coordinate']:28s} sim {c['simulator_statistic_compared']:.4g}  emu {e.get('posterior_mean'):.4g} [{e.get('p05'):.4g}, {e.get('p95'):.4g}]  {e.get('reading_used')}  ({e.get('statistic_compared')})")
    for k in rep:
        if k.startswith("same_comparisons_under"):
            print(k, rep[k])
    for arm, r in rep["rankings_rmst"].items():
        print(f"simulator order {arm}: {r['simulator_one_environment']}")
    print("step pairs:", {k: v for k, v in rep["V4b_step_pairs"].items() if k != "not_stable"})
    for x in rep["V5_environment_variance"]["by_class"]:
        if x["response"] == "rmst":
            print(f"environment variance {x['arm']} {x['class']} rmst: {x['class_variance']:.4g} interval {x['interval95']} readings {({k: v['reading'] for k, v in x['emulators'].items()})} {x.get('reading_if_zero') or ''}")
    print(f"written into {rel(OUT)}: VALIDATION_REPORT_{stamp}.json, registry_rows_validation_{stamp}.json ({len(rows)} rows), ledger_row_validation_{stamp}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
