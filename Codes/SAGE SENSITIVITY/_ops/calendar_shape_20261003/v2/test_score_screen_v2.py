"""Planted-failure tests of score_screen_v2.py on SYNTHETIC fleets. No simulator output is read or produced.

A test design is cut from DESIGN_V2.json (two blocks: reference static, which has both yardstick sides, and cool evolving, which
has one). Every case writes a synthetic results tree under scorer_tests/<case>/ and states what the scorer must do with it.
Writes SCORER_V2_TESTS.json. Sensitivity 11 (Claude, DELL-17), 2026-10-03.
"""
from __future__ import annotations

import json
import platform
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_screen_v2 as s2  # noqa: E402

TESTS = HERE / "scorer_tests"
BLOCKS = ("reference:static", "cool_short_low_scales:evolving")
N = 100


def test_design() -> tuple[Path, dict]:
    d = json.loads((HERE / "DESIGN_V2.json").read_text(encoding="utf-8"))
    d["jobs"] = [j for j in d["jobs"] if j["block"] in BLOCKS]
    d["backgrounds"] = {k: v for k, v in d["backgrounds"].items() if k in {b.split(":")[0] for b in BLOCKS}}
    d["status"] = "TEST DESIGN CUT FROM DESIGN_V2.json FOR SCORER TESTS"
    TESTS.mkdir(exist_ok=True)
    p = TESTS / "TEST_DESIGN.json"
    p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    return p, d


def write_run(root: Path, job: dict, design: dict, *, shift: float = 0.0, censored: bool = False, soh: float = 0.8, status: str = "OK",
              mism: dict | None = None, env: str | None = None, tamper_seed: bool = False, overrides: dict | None = None, failed: bool = False) -> None:
    d = root / job["result_directory"]
    d.mkdir(parents=True, exist_ok=True)
    run = job["run_name"]
    if failed:
        (d / f"FAILED_{run}.json").write_text(json.dumps({"run_name": run, "error": "ValueError: planted failure"}), encoding="utf-8")
        return
    i = np.arange(N)
    life = np.full(N, 25.0) if censored else np.linspace(12.0, 16.0, N) + shift
    seeds = i + 1000
    if tamper_seed:
        seeds = seeds.copy()
        seeds[0] = -1
    frame = pd.DataFrame({"id": i, "asset_seed": seeds, "vertical_pos": np.linspace(0, 1, N), "quality_factor": 1 + 0.01 * np.sin(i), "quality_z": np.sin(i),
                          "lifespan_years": life, "retired": not censored, "right_censored": censored, "final_elapsed_hours": 1, "final_soh": soh,
                          "revenue": 1000.0 + 10 * i, "grid_throughput_kwh": 1.0, "q_loss_cal_terminal": 0.15, "q_loss_cyc_long_term_terminal": 0.05,
                          "q_loss_cyc_breakin_terminal": 0.0, "derated_block_hours": 0})
    frame.to_csv(d / f"fleet_{run}.csv", index=False, float_format="%.17g")
    summary = {"run_name": run, "status": status, "overrides": overrides if overrides is not None else job["overrides"],
               "overrides_not_in_effective_parameters": mism or {}, "bundle_sha256": design["bundle_sha256"],
               "notebook_sha256": design["bundle_sha256"]["SAGE.ipynb"], "hold": {"actual_module_calendar_steps": 10, "actual_module_hold_steps": 0, "planning_reference_hold_steps": 0},
               "seconds": 1.0, "machine": "SYNTHETIC"}
    (d / f"summary_{run}.json").write_text(json.dumps(summary), encoding="utf-8")
    (d / f"env_{run}.json").write_text(json.dumps({"market_weather_sha256": env or ("ENV-" + job["block"])}), encoding="utf-8")


def tree(case: str, design: dict, special: dict, skip: set | None = None) -> Path:
    root = TESTS / case
    if root.exists():
        shutil.rmtree(root)
    for j in design["jobs"]:
        if skip and j["run_name"] in skip:
            continue
        write_run(root, j, design, **special.get(j["run_name"], {}))
    return root


def find(rep: dict, bg: str, arm: str, a: str, b: str) -> dict:
    return next(c for c in rep["comparisons"] if (c["background"], c["arm"], c["from"], c["to"]) == (bg, arm, a, b))


def main() -> int:
    dp, design = test_design()
    R, S = "reference", "static"
    n = lambda v: f"cal_{R}_{S}_{v}"  # noqa: E731
    results = {}

    def check(case: str, ok: bool, detail: str) -> None:
        results[case] = {"passed": bool(ok), "expects": detail}

    # A. clean: nothing differs anywhere
    rep = s2.score(dp, [tree("A_clean", design, {})], require_freeze=False)
    check("A clean screen is all within tolerance and scores P-CAL3 failed",
          rep["sentences_that_apply"]["tolerance: every comparison within tolerance (PROTOCOL.md)"] and rep["predictions"]["P-CAL3 at least one shape coordinate exceeds a tolerance somewhere"]["verdict"] == "failed"
          and not rep["execution_check_failures"] and rep["runs_ok"] == len(design["jobs"]) and rep["sentences_that_apply"]["yardstick: no ratio defined"],
          "all comparisons within tolerance; no execution failure; yardstick ratio undefined because the scale's change is zero")

    # B. known shifts: exponent high -0.35 y, clock high -0.02 y, scale high -0.6 y
    rep = s2.score(dp, [tree("B_known_shifts", design, {n("calendar_exponent_ratio_high"): {"shift": -0.35}, n("calendar_clock_ratio_high"): {"shift": -0.02}, n("amplitude_high"): {"shift": -0.6}})], require_freeze=False)
    y = next(y for y in rep["yardstick"] if (y["background"], y["arm"], y["side"]) == (R, S, "high"))
    r_exp = y["rmst_years"]["coordinates"]["calendar_exponent_ratio"]["ratio"]
    r_clk = y["rmst_years"]["coordinates"]["calendar_clock_ratio"]["ratio"]
    c = find(rep, R, S, "source_shape", "calendar_exponent_ratio_high")
    check("B known shifts are recovered and the yardstick ratios are right",
          c["outcomes"]["rmst_years"]["classification"] == "material" and abs(c["outcomes"]["rmst_years"]["signed_change"] + 0.35) < 1e-9
          and abs(r_exp - 0.35 / 0.6) < 1e-9 and abs(r_clk - 0.02 / 0.6) < 1e-9
          and rep["predictions"]["P-CAL3 at least one shape coordinate exceeds a tolerance somewhere"]["verdict"] == "held"
          and rep["predictions"]["P-CAL6 the exponent coordinate's ratio is at least 0.5 somewhere"]["verdict"] == "held"
          and rep["predictions"]["P-CAL7 the clock coordinate's ratio is below 1 wherever defined"]["verdict"] == "held"
          and rep["predictions"]["P-CAL8 the two q1 slope coordinates' ratios are below 0.5 wherever defined"]["verdict"] == "held"
          and rep["predictions"]["P-CAL5 the scale's change exceeds 0.10 year wherever a module retires under the source shape"]["verdict"] == "failed"
          and rep["sentences_that_apply"]["yardstick: every ratio below 1 and at least one of 0.5 or more"],
          "exponent change -0.35 y material; ratios 0.5833 and 0.0333; P-CAL3, 6, 7, 8 held; P-CAL5 failed because the other yardstick fleets did not move")

    # C. one failed run: its comparisons unresolved, the rest scored, no refusal
    rep = s2.score(dp, [tree("C_failed_run", design, {n("joint_all_low"): {"failed": True}})], require_freeze=False)
    c = find(rep, R, S, "source_shape", "joint_all_low")
    check("C a failed run is recorded and the rest is scored",
          c["classification"] == "unresolved_failed_run" and rep["runs_failed"] == [n("joint_all_low")] and "outcomes" in find(rep, R, S, "source_shape", "joint_all_high")
          and rep["sentences_that_apply"]["tolerance: unresolved (PROTOCOL.md)"] and not rep["sentences_that_apply"]["tolerance: every comparison within tolerance (PROTOCOL.md)"],
          "one comparison unresolved_failed_run; the others carry outcomes; not all within")

    # D. one unattempted job: refusal
    try:
        s2.score(dp, [tree("D_unattempted", design, {}, skip={n("joint_all_low")})], require_freeze=False)
        check("D an unattempted job refuses the whole scoring", False, "must raise")
    except s2.Unattempted:
        check("D an unattempted job refuses the whole scoring", True, "raises Unattempted")

    # E. a mismatch explained exactly by the notebook's parser is accepted
    rep = s2.score(dp, [tree("E_parser_case", design, {n("joint_all_low"): {"mism": {"gasper_q2": [0.11087338142096997, 0.1108733814209699]}}})], require_freeze=False)
    check("E the exact parser case is accepted and recorded",
          rep["runs"][n("joint_all_low")]["state"] == "ok" and rep["runs"][n("joint_all_low")]["overrides_explained_by_the_exact_parser_rule"] == ["gasper_q2"] and not rep["execution_check_failures"],
          "run ok; parser case listed")

    # F. a real mismatch makes the run invalid, recorded, rest scored
    rep = s2.score(dp, [tree("F_real_mismatch", design, {n("joint_all_low"): {"mism": {"gasper_q2": [1.25, 1.3]}}})], require_freeze=False)
    check("F a real override mismatch makes the run invalid",
          rep["runs_invalid"] == [n("joint_all_low")] and find(rep, R, S, "source_shape", "joint_all_low")["classification"] == "unresolved_failed_run"
          and rep["sentences_that_apply"]["execution: not interpretable until the failed check is resolved (PROTOCOL.md)"] and "outcomes" in find(rep, R, S, "source_shape", "joint_all_high"),
          "run invalid; execution failure recorded; others scored")

    # G. a wrong module seed is refused by the pairing rule and recorded
    rep = s2.score(dp, [tree("G_wrong_seed", design, {n("joint_all_low"): {"tamper_seed": True}})], require_freeze=False)
    check("G a wrong module seed is recorded as a refused comparison",
          find(rep, R, S, "source_shape", "joint_all_low")["classification"] == "unresolved_execution_check" and any(f["kind"] == "paired_comparison_refused" for f in rep["execution_check_failures"]),
          "comparison unresolved_execution_check")

    # H. one run with another environment: the whole block unresolved, the other block scored
    rep = s2.score(dp, [tree("H_environment", design, {n("joint_all_low"): {"env": "OTHER"}})], require_freeze=False)
    blockR = [c for c in rep["comparisons"] if (c["background"], c["arm"]) == (R, S)]
    other = [c for c in rep["comparisons"] if (c["background"], c["arm"]) != (R, S)]
    check("H differing environment fingerprints leave the block unresolved",
          all(c.get("classification") == "unresolved_stream_mismatch" for c in blockR) and all("outcomes" in c for c in other)
          and not rep["environment_by_block"]["reference:static"]["one_environment"],
          "every comparison of the block unresolved_stream_mismatch; the other block scored")

    # I. a summary whose status is not OK is invalid
    rep = s2.score(dp, [tree("I_status", design, {n("joint_all_low"): {"status": "ERROR"}})], require_freeze=False)
    check("I a bad status makes the run invalid and the rest is scored", rep["runs_invalid"] == [n("joint_all_low")] and "outcomes" in find(rep, R, S, "source_shape", "joint_all_high"), "run invalid; no raise")

    # J. a job attempted in two places is refused
    r1 = tree("J_duplicate_1", design, {})
    r2 = TESTS / "J_duplicate_2"
    if r2.exists():
        shutil.rmtree(r2)
    write_run(r2, next(j for j in design["jobs"] if j["run_name"] == n("joint_all_low")), design)
    try:
        s2.score(dp, [r1, r2], require_freeze=False)
        check("J a job attempted in two places is refused", False, "must raise")
    except s2.Unattempted:
        check("J a job attempted in two places is refused", False, "raised the wrong refusal")
    except ValueError:
        check("J a job attempted in two places is refused", True, "raises ValueError")

    # K. executed overrides that differ from the design make the run invalid
    job = next(j for j in design["jobs"] if j["run_name"] == n("joint_all_low"))
    rep = s2.score(dp, [tree("K_overrides", design, {n("joint_all_low"): {"overrides": {**job["overrides"], "calendar_loss_scale": 1.1}}})], require_freeze=False)
    check("K overrides that differ from the design make the run invalid", rep["runs_invalid"] == [n("joint_all_low")], "run invalid")

    # L. everything survives the horizon and one variant ends at another SoH: the horizon conceals it
    special = {j["run_name"]: {"censored": True, "soh": 0.85} for j in design["jobs"]}
    special[n("calendar_exponent_ratio_high")] = {"censored": True, "soh": 0.87}
    rep = s2.score(dp, [tree("L_horizon", design, special)], require_freeze=False)
    c = find(rep, R, S, "source_shape", "calendar_exponent_ratio_high")
    check("L identical capped times with a different final SoH are reported as concealed",
          c["outcomes"]["capped_time_hides_soh_difference"] and c["outcomes"]["mean_final_soh"]["classification"] == "material" and c["operating_modules"] == {"from": 100, "to": 100, "of": 100}
          and rep["predictions"]["P-CAL4 at least one comparison with identical capped times hides a final-SoH change"]["verdict"] == "held"
          and rep["predictions"]["P-CAL5 the scale's change exceeds 0.10 year wherever a module retires under the source shape"]["verdict"].startswith("not scorable")
          and rep["sentences_that_apply"]["tolerance: the horizon concealed differences (PROTOCOL.md)"],
          "concealed difference flagged; P-CAL4 held; P-CAL5 not scorable; operating counts 100 and 100")

    # M. a live driver's lock refuses scoring; an unfrozen scorer refuses when the freeze is required
    root = tree("M_lock", design, {})
    (root / "RUN_LOCK.json").write_text("{}", encoding="utf-8")
    try:
        s2.score(dp, [root], require_freeze=False)
        check("M a driver's lock refuses scoring", False, "must raise")
    except ValueError:
        check("M a driver's lock refuses scoring", True, "raises ValueError")
    try:
        s2.score(dp, [TESTS / "A_clean"], require_freeze=True)
        check("N the test design is refused when the freeze is required", False, "must raise")
    except ValueError:
        check("N the test design is refused when the freeze is required", True, "raises ValueError")

    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "label": "SYNTHETIC FLEETS: tests of the scorer's handling, not results",
           "scorer_v2_sha256": s2.sha(HERE / "score_screen_v2.py"), "scorer_v1_sha256": s2.sha(s2.CAL / "score_screen.py"), "test_design": str(dp),
           "cases": results, "passed": all(r["passed"] for r in results.values()), "n_cases": len(results)}
    (HERE / "SCORER_V2_TESTS.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"passed": out["passed"], "n_cases": out["n_cases"], "failed": [k for k, r in results.items() if not r["passed"]]}, indent=1))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
