"""Version 2 scorer of the calendar-shape screen. Sensitivity 11 (Claude, DELL-17), 2026-10-03.

The paired comparison itself (metrics, compare, the tolerances, the pairing keys, the bootstrap size and the bootstrap seed rule)
is version 1's score_screen.py, imported unchanged. Version 2 changes what happens around it (PROTOCOL_V2_ADDENDUM.md):

  - an override entry is accepted only when the value the run used equals pandas' default parse of the written value exactly
    (the campaign's own functions notebook_parse and classify_mismatches, taken from gp_campaign_6100.py); any other makes the run invalid;
  - a failed run (a FAILED_ file) or an invalid run is recorded, its comparisons are marked unresolved, and the rest is scored;
  - an unattempted job still refuses the whole scoring, and so does a job attempted in two places or a live driver's lock;
  - all runs of one background and arm must carry one environment fingerprint, or that block's comparisons are unresolved;
  - the within-range yardstick (calendar-loss scale by the same factor) is scored beside each shape coordinate on the matching side;
  - predictions P-CAL3 to P-CAL8 are scored by rules written before any result.

It writes one output file and prints no response.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAL = HERE.parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
CAMPAIGN_PY = ROOT / "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/gp_campaign_6100.py"
FREEZE = HERE / "EXECUTION_FREEZE.json"
sys.path.insert(0, str(CAL))
import calendar_coordinates as cc  # noqa: E402
import score_screen as s1  # noqa: E402  (version 1, imported only)

YARDSTICK_OUTCOMES = ("rmst_years", "mean_final_soh")
SIDES = ("low", "high")
_CLASSIFY = None


class Unattempted(ValueError):
    pass


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def classify_mismatches(mism: dict) -> tuple[dict, dict]:
    """The campaign's exact rule, executed from its own source text (no tolerance)."""
    global _CLASSIFY
    if _CLASSIFY is None:
        tree = ast.parse(CAMPAIGN_PY.read_text(encoding="utf-8"))
        nodes = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name in ("notebook_parse", "classify_mismatches")]
        if len(nodes) != 2:
            raise RuntimeError("The campaign's parser functions changed")
        scope = {"pd": pd, "math": math}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(CAMPAIGN_PY), "exec"), scope)
        _CLASSIFY = scope["classify_mismatches"]
    return _CLASSIFY({k: tuple(v) for k, v in mism.items()})


def read_run(job: dict, roots: list[Path], design: dict) -> tuple[dict, pd.DataFrame | None]:
    run = job["run_name"]
    found = []
    for root in roots:
        d = Path(job["result_directory"])
        d = d if d.is_absolute() else Path(root) / d
        if (d / f"summary_{run}.json").exists() or (d / f"FAILED_{run}.json").exists():
            found.append(d)
    if not found:
        raise Unattempted("Unattempted or incomplete screen; partial scoring refused: " + run)
    if len(found) > 1:
        raise ValueError("A job was attempted in more than one place: " + run)
    d = found[0]
    rec: dict = {"run_name": run, "directory": str(d), "state": "ok", "reasons": []}
    bad = rec["reasons"]
    if (d / f"FAILED_{run}.json").exists():
        fj = json.loads((d / f"FAILED_{run}.json").read_text(encoding="utf-8"))
        rec.update(state="failed", error=fj.get("error"))
        if (d / f"summary_{run}.json").exists():
            bad.append("a result and a failure record both exist")
        return rec, None
    sj = json.loads((d / f"summary_{run}.json").read_text(encoding="utf-8"))
    if sj.get("status") != "OK":
        bad.append("status is not OK: " + repr(sj.get("status")))
    if sj.get("overrides") != job["overrides"]:
        bad.append("executed overrides differ from the design")
    parser, real = classify_mismatches(sj.get("overrides_not_in_effective_parameters") or {})
    rec["overrides_explained_by_the_exact_parser_rule"] = sorted(parser)
    if real:
        bad.append("an override did not reach the model: " + repr(real))
    if sj.get("bundle_sha256") != design["bundle_sha256"]:
        bad.append("bundle identity differs from the design")
    if sj.get("notebook_sha256") != design["bundle_sha256"]["SAGE.ipynb"]:
        bad.append("executed notebook differs from the bundle's")
    frame = None
    if not (d / f"fleet_{run}.csv").exists():
        bad.append("fleet table missing")
    else:
        frame = pd.read_csv(d / f"fleet_{run}.csv", float_precision="round_trip")
        if len(frame) != int(job["overrides"]["fleet_size"]) or frame.id.duplicated().any():
            bad.append("wrong fleet membership")
    if not (d / f"env_{run}.json").exists():
        bad.append("environment fingerprint missing")
    else:
        rec["market_weather_sha256"] = json.loads((d / f"env_{run}.json").read_text(encoding="utf-8")).get("market_weather_sha256")
        if not rec["market_weather_sha256"]:
            bad.append("environment fingerprint empty")
    if bad:
        rec["state"] = "invalid"
        return rec, None
    hold = sj.get("hold") or {}
    rec.update(machine=sj.get("machine"), seconds=sj.get("seconds"), modules=int(len(frame)),
               operating_at_horizon=int(frame.right_censored.astype(bool).sum()),
               mean_terminal_calendar_loss=float(frame.q_loss_cal_terminal.mean()),
               mean_terminal_cycling_loss_long_term=float(frame.q_loss_cyc_long_term_terminal.mean()),
               mean_terminal_cycling_loss_breakin=float(frame.q_loss_cyc_breakin_terminal.mean()),
               actual_module_calendar_steps=hold.get("actual_module_calendar_steps"), actual_module_hold_steps=hold.get("actual_module_hold_steps"),
               planning_reference_hold_steps=hold.get("planning_reference_hold_steps"))
    return rec, frame


def block_pairs(design: dict, bg: str, arm: str, names: set) -> list[tuple[str, str, str]]:
    pairs = [("source_shape", v, "shape_joint_vs_centre" if v.startswith("joint_") else "shape_axial_vs_centre")
             for v in design["variants"] if v != "source_shape"]
    pairs += [(k + "_low", k + "_high", "shape_axial_low_vs_high") for k in cc.NAMES]
    pairs += [("source_shape", "amplitude_" + s, "yardstick_vs_centre") for s in SIDES if f"cal_{bg}_{arm}_amplitude_{s}" in names]
    return pairs


def score(design_path: Path, roots: list[Path], require_freeze: bool = True) -> dict:
    design = json.loads(Path(design_path).read_text(encoding="utf-8"))
    if not design.get("launch_ready"):
        raise ValueError("The design does not say it is ready to launch")
    hashes = {"design": sha(design_path), "scorer_v2": sha(Path(__file__).resolve()), "scorer_v1": sha(CAL / "score_screen.py"),
              "adapter": sha(CAL / "calendar_coordinates.py"), "campaign_parser_source": sha(CAMPAIGN_PY)}
    if require_freeze:
        fz = json.loads(FREEZE.read_text(encoding="utf-8")) if FREEZE.exists() else {}
        if {k: fz.get("sha256", {}).get(k) for k in hashes} != hashes:
            raise ValueError("EXECUTION_FREEZE.json does not hash this design, both scorers, the adapter and the parser source")
    for root in roots:
        if (Path(root) / "RUN_LOCK.json").exists():
            raise ValueError("A driver's lock is present in " + str(root) + "; scoring waits until the driver has ended")
    names = {j["run_name"] for j in design["jobs"]}
    runs, tables, unattempted = {}, {}, []
    for j in design["jobs"]:
        try:
            rec, frame = read_run(j, roots, design)
        except Unattempted:
            unattempted.append(j["run_name"])
            continue
        runs[j["run_name"]] = rec
        if frame is not None:
            tables[j["run_name"]] = frame
    if unattempted:
        raise Unattempted(f"{len(unattempted)} of {len(design['jobs'])} jobs unattempted; partial scoring refused. First: {unattempted[0]}")

    comparisons, stream, execution_failures = [], {}, []
    for name, rec in runs.items():
        if rec["state"] == "invalid":
            execution_failures.append({"run": name, "kind": "invalid_run", "reasons": rec["reasons"]})
    blocks = []
    for j in design["jobs"]:
        if (j["background"], j["arm"]) not in blocks:
            blocks.append((j["background"], j["arm"]))
    for bg, arm in blocks:
        if True:
            block = [j["run_name"] for j in design["jobs"] if j["background"] == bg and j["arm"] == arm]
            prints = sorted({runs[r]["market_weather_sha256"] for r in block if runs[r]["state"] == "ok"})
            stream[f"{bg}:{arm}"] = {"fingerprints": prints, "one_environment": len(prints) <= 1, "runs_ok": sum(runs[r]["state"] == "ok" for r in block), "runs": len(block)}
            if len(prints) > 1:
                execution_failures.append({"block": f"{bg}:{arm}", "kind": "environment_fingerprints_differ", "fingerprints": prints})
            seed = int.from_bytes(hashlib.sha256(("calendar_score:" + bg + ":" + arm).encode()).digest()[:4], "big")
            for av, bv, kind in block_pairs(design, bg, arm, names):
                a, b = f"cal_{bg}_{arm}_{av}", f"cal_{bg}_{arm}_{bv}"
                row = {"background": bg, "arm": arm, "from": av, "to": bv, "kind": kind, "bootstrap_seed": seed}
                not_ok = [x for x in (a, b) if runs[x]["state"] != "ok"]
                if not_ok:
                    row.update(classification="unresolved_failed_run", failed_runs=not_ok, states=[runs[x]["state"] for x in not_ok])
                elif len(prints) > 1:
                    row.update(classification="unresolved_stream_mismatch")
                else:
                    try:
                        row["outcomes"] = s1.compare(tables[a], tables[b], seed)
                        row["operating_modules"] = {"from": runs[a]["operating_at_horizon"], "to": runs[b]["operating_at_horizon"], "of": runs[a]["modules"]}
                    except ValueError as e:
                        row.update(classification="unresolved_execution_check", error=str(e))
                        execution_failures.append({"block": f"{bg}:{arm}", "kind": "paired_comparison_refused", "from": av, "to": bv, "error": str(e)})
                comparisons.append(row)

    def find(bg, arm, av, bv):
        return next((c for c in comparisons if (c["background"], c["arm"], c["from"], c["to"]) == (bg, arm, av, bv)), None)

    yardstick = []
    for bg, arm in blocks:
        if True:
            centre = runs[f"cal_{bg}_{arm}_source_shape"]
            for side in SIDES:
                entry = {"background": bg, "arm": arm, "side": side, "factor": design["yardstick"]["factors"][side]}
                amp = find(bg, arm, "source_shape", "amplitude_" + side)
                if amp is None:
                    entry["status"] = "not in the design: the product leaves the ruled range of the calendar-loss scale"
                elif "outcomes" not in amp:
                    entry["status"] = "yardstick missing: " + amp["classification"]
                else:
                    entry["status"] = "scored"
                    entry["modules_retired_under_source_shape"] = centre["modules"] - centre["operating_at_horizon"]
                    for key in YARDSTICK_OUTCOMES:
                        tol = s1.TOLERANCES[key]
                        a = amp["outcomes"][key]["signed_change"]
                        e = {"scale_signed_change": a, "tolerance": tol, "scale_change_exceeds_tolerance": abs(a) > tol, "coordinates": {}}
                        for k in cc.NAMES:
                            c = find(bg, arm, "source_shape", k + "_" + side)
                            if c is None or "outcomes" not in c:
                                e["coordinates"][k] = {"ratio": None, "reason": "shape comparison unresolved"}
                            else:
                                s = c["outcomes"][key]["signed_change"]
                                e["coordinates"][k] = {"signed_change": s, "ratio": (abs(s) / abs(a)) if abs(a) > tol else None,
                                                       "reason": None if abs(a) > tol else "the scale's change does not exceed the tolerance"}
                        entry[key] = e
                yardstick.append(entry)

    shape = [c for c in comparisons if c["kind"].startswith("shape_")]
    scored = [c for c in shape if "outcomes" in c]

    def classes(c):
        return [c["outcomes"][k]["classification"] for k in s1.TOLERANCES]
    material = [c for c in scored if "material" in classes(c)]
    hidden = [c for c in scored if c["outcomes"]["capped_time_hides_soh_difference"]]
    hidden_material = [c for c in hidden if c["outcomes"]["mean_final_soh"]["classification"] == "material"]
    unresolved_any = [c for c in shape if "outcomes" not in c or "unresolved" in classes(c)]
    all_within = bool(shape) and all("outcomes" in c and c["outcomes"]["all_comparisons_within_tolerance"] for c in shape)
    joint_material = [c for c in material if c["kind"] == "shape_joint_vs_centre"]
    axial_material = [c for c in material if c["kind"] != "shape_joint_vs_centre"]

    def ratios(coords, key="rmst_years"):
        return [(y["background"], y["arm"], y["side"], k, y[key]["coordinates"][k]["ratio"]) for y in yardstick if y["status"] == "scored"
                for k in coords if y[key]["coordinates"][k]["ratio"] is not None]

    def verdict(values, test):
        return "not scorable: no ratio defined" if not values else ("held" if test([v[-1] for v in values]) else "failed")
    p5_cases = [(y["background"], y["arm"], y["side"], y["rmst_years"]["scale_change_exceeds_tolerance"]) for y in yardstick
                if y["status"] == "scored" and y["modules_retired_under_source_shape"] > 0]
    exp_r, clock_r = ratios(["calendar_exponent_ratio"]), ratios(["calendar_clock_ratio"])
    q1_r = ratios(["calendar_q1_temperature_slope_ratio", "calendar_q1_soc_slope_ratio"])
    all_r = ratios(list(cc.NAMES))
    predictions = {
        "P-CAL3 at least one shape coordinate exceeds a tolerance somewhere": {"verdict": "held" if material else "failed", "material_shape_comparisons": len(material), "shape_comparisons_scored": len(scored), "shape_comparisons": len(shape)},
        "P-CAL4 at least one comparison with identical capped times hides a final-SoH change": {"verdict": "held" if hidden else "failed", "comparisons": len(hidden), "of_which_material_in_mean_final_soh": len(hidden_material)},
        "P-CAL5 the scale's change exceeds 0.10 year wherever a module retires under the source shape": {"verdict": "not scorable: no such case" if not p5_cases else ("held" if all(c[-1] for c in p5_cases) else "failed"), "cases": p5_cases},
        "P-CAL6 the exponent coordinate's ratio is at least 0.5 somewhere": {"verdict": verdict(exp_r, lambda v: max(v) >= 0.5), "ratios": exp_r},
        "P-CAL7 the clock coordinate's ratio is below 1 wherever defined": {"verdict": verdict(clock_r, lambda v: max(v) < 1), "ratios": clock_r},
        "P-CAL8 the two q1 slope coordinates' ratios are below 0.5 wherever defined": {"verdict": verdict(q1_r, lambda v: max(v) < 0.5), "ratios": q1_r},
    }
    missing_yardstick = [y for y in yardstick if y["status"].startswith("yardstick missing")]
    sentences = {
        "tolerance: material (PROTOCOL.md)": bool(material),
        "tolerance: unresolved (PROTOCOL.md)": bool(unresolved_any),
        "tolerance: every comparison within tolerance (PROTOCOL.md)": all_within,
        "tolerance: the horizon concealed differences (PROTOCOL.md)": bool(hidden),
        "tolerance: only joint probes material (PROTOCOL.md)": bool(joint_material) and not axial_material,
        "execution: not interpretable until the failed check is resolved (PROTOCOL.md)": bool(execution_failures),
        "yardstick: a ratio of 1 or more somewhere": bool(all_r) and max(v[-1] for v in all_r) >= 1,
        "yardstick: every ratio below 1 and at least one of 0.5 or more": bool(all_r) and 0.5 <= max(v[-1] for v in all_r) < 1,
        "yardstick: every ratio below 0.5": bool(all_r) and max(v[-1] for v in all_r) < 0.5,
        "yardstick: no ratio defined": not all_r,
        "yardstick: missing at a setting": bool(missing_yardstick),
    }
    tally: dict = {}
    for c in shape:
        coord = next((k for k in cc.NAMES if c["to"].startswith(k)), c["to"])
        for key in s1.TOLERANCES:
            cls = c["outcomes"][key]["classification"] if "outcomes" in c else c["classification"]
            tally.setdefault(coord, {}).setdefault(key, {}).setdefault(cls, 0)
            tally[coord][key][cls] += 1
    return {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "frozen": bool(require_freeze), "sha256": hashes,
            "n_bootstrap": s1.N_BOOTSTRAP, "tolerances": s1.TOLERANCES,
            "interval_scope": "descriptive conditional paired module bootstrap; comparisons within a background and arm share one seed and so share resampled modules; no family-wise coverage",
            "classification_rule": "material: the point change exceeds the tolerance (no interval requirement); within_tested_tolerance: the point change and both interval ends are inside it; otherwise unresolved",
            "jobs": len(design["jobs"]), "runs_ok": sum(r["state"] == "ok" for r in runs.values()), "runs_failed": sorted(n for n, r in runs.items() if r["state"] == "failed"),
            "runs_invalid": sorted(n for n, r in runs.items() if r["state"] == "invalid"), "execution_check_failures": execution_failures,
            "environment_by_block": stream, "runs": runs, "comparisons": comparisons, "yardstick": yardstick, "predictions": predictions,
            "sentences_that_apply": sentences, "classification_counts_by_coordinate_and_outcome": tally,
            "limits": "Four backgrounds and four joint probes do not establish a global omission guarantee or new global ranks. The screen's changes are not comparable with Table 3 or Figure 2 except through the yardstick."}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", type=Path, required=True)
    ap.add_argument("--results-root", type=Path, action="append", required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        raise SystemExit("REFUSING: the output file exists; a rescoring is written beside it under a new name")
    report = score(args.design, args.results_root)
    args.output.write_text(json.dumps(report, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(args.output), "jobs": report["jobs"], "runs_ok": report["runs_ok"], "runs_failed": len(report["runs_failed"]),
                      "runs_invalid": len(report["runs_invalid"]), "execution_check_failures": len(report["execution_check_failures"])}))
