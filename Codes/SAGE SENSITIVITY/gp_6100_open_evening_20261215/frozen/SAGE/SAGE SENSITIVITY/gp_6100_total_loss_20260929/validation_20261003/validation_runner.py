# -*- coding: utf-8 -*-
"""Runner of the frozen validation design, and the check that it holds the random streams fixed. Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

Every fleet runs through the campaign's own driver, sens_driver_6100.one, unchanged. This file adds one observe-only recorder: the
notebook's generate_sage_environment is wrapped so that the environment it returns is fingerprinted and summarized (the wrapper calls
the original and returns its result unchanged). The fingerprint is what shows that two runs shared an environment stream:
  market_weather_sha256   sha256 over the realized and forecast market price, the realized and forecast outdoor temperature and the
                          validity flag, hour by hour. None of the ten coordinates enters these series, so for one price model and one
                          random_seed it must be identical at every setting.
  the price summaries     mean price by simulated year and over the horizon, and the mean over days of the daily maximum minus the
                          daily minimum, for the realized and the forecast price (the summaries FROM-DELL17-821 asks for, measured
                          from the executed environment of each run).
Module streams are compared from the fleet tables the driver already writes: id, asset_seed, rack draw, and the quality draw z.

Modes (run from Codes with the dv interpreter, PYTHONUTF8=1; the full run only by nohup from Git Bash, on mains, with the keep-awake helper):
  --stream-check [--workers 4]   eight five-module fleets into stream_check/, labelled TEST, and STREAM_CHECK.json. Minutes, not hours.
  --run --blocks R,C,D,A,B [--workers 7]
                                 the frozen design. REFUSES unless FREEZE.json matches the files, STREAM_CHECK.json passes, and
                                 LAUNCH_AUTHORIZED.json quotes Steve's yes typed in the Asus chat and names the same blocks. Block R
                                 runs first and alone; if a rerun does not reproduce its stored fleet table byte for byte, it stops.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONUTF8"] = "1"

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
sys.path.insert(0, str(CAMPAIGN))
import gp_campaign_6100 as camp  # noqa: E402

bnd, drv, CODES = camp.bnd, camp.drv, camp.CODES
DESIGN_JSON = HERE / "VALIDATION_DESIGN.json"
FREEZE_JSON = HERE / "FREEZE.json"
STREAM_JSON = HERE / "STREAM_CHECK.json"
AUTH_JSON = HERE / "LAUNCH_AUTHORIZED.json"
LOCK = HERE / "RUN_LOCK.json"
SUPP_JSON = HERE / "VALIDATION_SUPPLEMENT_1.json"
SCORER = HERE / "score_validation.py"
FROZEN_FILES = ("VALIDATION_PROTOCOL.md", "VALIDATION_DESIGN.json", "validation_design.csv", "build_validation_design.py", "validation_runner.py", "score_validation.py",
                "VALIDATION_SUPPLEMENT_1.json", "VALIDATION_SUPPLEMENT_2.json")
ALL_BLOCKS = ("R", "C", "D", "A", "B", "E", "E2", "S", "F", "G")       # F: fleet replicates of the quality-spread pair (supplement 2, FROM-DELL17-825 B)
# AMENDED 2026-10-03 after the reviewer's protocol review (FROM-DELL17-824; AMENDMENTS.md): the stream check covers all ten inputs; the
# freeze check covers every file the freeze names, the scoring code included; supplement 1 adds blocks E2, S and the contingent G;
# the authorization must carry the scoring code's hash. The runner as frozen at 17:36:07 is kept as validation_runner_AS_FROZEN_173607.py.
HOURS_PER_DAY = 24
_ENV: dict = {}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def summarize_environment(env: list, container_baseline: float, hours_per_year: int, keep_arrays: bool) -> dict:
    pm = np.array([e.p_market for e in env], float)
    pf = np.array([e.p_forecast for e in env], float)
    to = np.array([e.T_outdoor for e in env], float)
    tf = np.array([e.T_outdoor_forecast for e in env], float)
    ok = np.array([bool(e.is_valid) for e in env], np.uint8)
    ta = np.array([e.T_ambient for e in env], float)
    h = hashlib.sha256()
    for a in (pm, pf, to, tf, ok):
        h.update(np.ascontiguousarray(a).tobytes())
    n_days = len(pm) // HOURS_PER_DAY
    n_years = len(pm) // hours_per_year
    dm, df_ = pm[:n_days * HOURS_PER_DAY].reshape(n_days, HOURS_PER_DAY), pf[:n_days * HOURS_PER_DAY].reshape(n_days, HOURS_PER_DAY)
    out = {"n_hours": int(len(pm)), "market_weather_sha256": h.hexdigest(),
           "price_mean_usd_per_mwh": float(pm.mean()), "price_forecast_mean_usd_per_mwh": float(pf.mean()),
           "price_mean_by_year_usd_per_mwh": [float(pm[y * hours_per_year:(y + 1) * hours_per_year].mean()) for y in range(n_years)],
           "daily_spread_mean_usd_per_mwh": float((dm.max(axis=1) - dm.min(axis=1)).mean()),
           "daily_spread_forecast_mean_usd_per_mwh": float((df_.max(axis=1) - df_.min(axis=1)).mean()),
           "daily_spread_mean_by_year_usd_per_mwh": [float((dm[y * 365:(y + 1) * 365].max(axis=1) - dm[y * 365:(y + 1) * 365].min(axis=1)).mean()) for y in range(n_days // 365)],
           "price_max_usd_per_mwh": float(pm.max()), "price_min_usd_per_mwh": float(pm.min()), "share_of_hours_valid": float(ok.mean()),
           "outdoor_temperature_mean_c": float(to.mean()), "container_temperature_minus_baseline_mean_c": float((ta - container_baseline).mean()),
           "container_temperature_minus_baseline_sd_c": float((ta - container_baseline).std(ddof=1))}
    if keep_arrays:
        out["_arrays"] = {"p_market": pm, "p_forecast": pf, "T_outdoor": to, "T_ambient_minus_baseline": ta - container_baseline}
    return out


def one_v(task: dict) -> dict:
    """The campaign driver's one(), with the observe-only environment recorder installed through the driver's own recorder hook."""
    out_dir = Path(task["out_dir"])
    run = task["run_name"]
    if (out_dir / f"summary_{run}.json").exists():
        return {"run_name": run, "skipped": True}
    orig_install = drv.install_exposure_recorder

    def install_both(ns: dict, gate: float) -> list:
        gen = ns["generate_sage_environment"]

        def wrapped(*args, **kwargs):
            env = gen(*args, **kwargs)
            sp = ns["sage_params"]
            _ENV[run] = summarize_environment(env, float(sp.container_baseline), int(ns["HOURS_PER_YEAR"]), bool(task.get("keep_env_arrays")))
            _ENV[run]["price_model"] = str(sp.price_model)
            _ENV[run]["random_seed"] = int(sp.random_seed)
            return env
        ns["generate_sage_environment"] = wrapped
        return orig_install(ns, gate)

    drv.install_exposure_recorder = install_both
    try:
        res = drv.one(task)
    finally:
        drv.install_exposure_recorder = orig_install
    e = _ENV.pop(run, None)
    if e is not None and res.get("status") == "OK":
        arrays = e.pop("_arrays", None)
        if arrays is not None:
            np.savez_compressed(out_dir / f"env_arrays_{run}.npz", **arrays)
        (out_dir / f"env_{run}.json").write_text(json.dumps(e, indent=1), encoding="utf-8")
        res["market_weather_sha256"] = e["market_weather_sha256"][:16]
    elif res.get("status") == "OK":
        res["status"] = "FAILED"
        res["error"] = "the environment recorder saw no call of generate_sage_environment"
    return res


def make_task(name: str, coords: dict, arm: str, n_modules: int, years: int, rs: int, fs: int, boot: int, out: Path, base: dict, label: str, purpose: str, keep: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    t = drv.task_for(name, coords, arm, drv.fixed_settings(n_modules, years, int(rs), int(fs)), out, base, int(boot), label)
    t["purpose"] = purpose
    t["keep_env_arrays"] = keep
    return t


def run_pool(tasks: list, workers: int) -> list:
    todo = [t for t in tasks if not (Path(t["out_dir"]) / f"summary_{t['run_name']}.json").exists()]
    res = []
    if not todo:
        return res
    with Pool(workers, maxtasksperchild=3) as pool:
        for r in pool.imap_unordered(one_v, todo, chunksize=1):
            res.append(r)
            print(time.strftime("%H:%M:%S") + " " + json.dumps(r), flush=True)
    return res


def fleet(out: Path, run: str) -> pd.DataFrame:
    return pd.read_csv(out / f"fleet_{run}.csv", float_precision="round_trip")


def stream_check(workers: int) -> int:
    """Does the runner hold the streams it is meant to hold? Eight five-module fleets around the first A location, TEST values."""
    d = json.loads(DESIGN_JSON.read_text(encoding="utf-8"))
    base, _ = bnd.load_verified_baseline()
    out = HERE / "stream_check"
    runs = {r["name"]: r for r in d["runs"]}
    c = runs["static_A_L0_centre"]
    cal, con, sig = runs["static_A_L0_calendar_loss_scale_plus"], runs["static_A_L0_container_baseline_plus"], runs["static_A_L0_sigma_manufacturing_quality_plus"]
    envrep = runs["static_B_L0_env1"]
    other_fleet = runs["static_A_L1_centre"]["fleet_seed"]
    rs, fs, yrs, lab, pur = c["random_seed"], c["fleet_seed"], d["simulation_years"], "STREAM CHECK: TEST VALUES, five modules, not a validation result", "validation_stream_check"
    spec = [("t1_centre", c["coordinates"], "static", rs, fs, out / "a"), ("t2_centre_repeat", c["coordinates"], "static", rs, fs, out / "b"),
            ("t3_calendar_plus", cal["coordinates"], "static", rs, fs, out / "a"), ("t4_container_plus", con["coordinates"], "static", rs, fs, out / "a"),
            ("t5_sigma_plus", sig["coordinates"], "static", rs, fs, out / "a"), ("t6_other_environment", c["coordinates"], "static", envrep["random_seed"], fs, out / "a"),
            ("t7_other_fleet_seed", c["coordinates"], "static", rs, other_fleet, out / "a"), ("t8_centre_evolving", c["coordinates"], "evolving", rs, fs, out / "a")]
    # the other seven inputs, one pair member each against the same centre (added after the review: all ten inputs are tested directly)
    others = {"num_discharge_hours": "static_A_L0_num_discharge_hours_level4", "vertical_temp_gradient_C": "static_A_L0_vertical_temp_gradient_C_plus",
              "cycle_anchor_ratio": "static_A_L0_cycle_anchor_ratio_plus", "cycle_exponent": "static_A_L0_cycle_exponent_plus", "cycle_depth_slope": "static_A_L0_cycle_depth_slope_plus",
              "degradation_price_ratio": "static_A_L0_degradation_price_ratio_plus", "eta_bol": "static_A_L0_eta_bol_plus"}
    spec += [(f"t9_{nm}", runs[rn]["coordinates"], "static", rs, fs, out / "a") for nm, rn in others.items()]
    tasks = [make_task(n, co, arm, 5, yrs, r_, f_, 1, o, base, lab, pur, keep=True) for n, co, arm, r_, f_, o in spec]
    res = run_pool(tasks, workers)
    where = {n: o for n, _, _, _, _, o in spec}
    env = {n: json.loads((where[n] / f"env_{n}.json").read_text(encoding="utf-8")) for n in where}
    arr = {n: np.load(where[n] / f"env_arrays_{n}.npz") for n in where}
    fl = {n: fleet(where[n], n) for n in where}
    ident = lambda a, b: all(np.array_equal(fl[a][k].to_numpy(), fl[b][k].to_numpy()) for k in ("id", "asset_seed", "vertical_pos"))   # noqa: E731
    mw = lambda a, b: env[a]["market_weather_sha256"] == env[b]["market_weather_sha256"]   # noqa: E731
    amb = lambda a, b: float(np.max(np.abs(arr[a]["T_ambient_minus_baseline"] - arr[b]["T_ambient_minus_baseline"])))   # noqa: E731
    chk = {
        "all_eight_fleets_ok": all((where[n] / f"summary_{n}.json").exists() for n in where) and all(r.get("status") == "OK" for r in res if not r.get("skipped")),
        "repeat_is_byte_identical (same setting, same seeds, separate processes)": sha(where["t1_centre"] / "fleet_t1_centre.csv") == sha(where["t2_centre_repeat"] / "fleet_t2_centre_repeat.csv"),
        "pair_in_calendar_scale_shares_environment": mw("t1_centre", "t3_calendar_plus") and amb("t1_centre", "t3_calendar_plus") == 0.0,
        "pair_in_calendar_scale_shares_modules": ident("t1_centre", "t3_calendar_plus") and np.array_equal(fl["t1_centre"].quality_factor.to_numpy(), fl["t3_calendar_plus"].quality_factor.to_numpy()),
        "pair_in_calendar_scale_changes_the_result (the coordinate reached the model)": not np.array_equal(fl["t1_centre"].final_soh.to_numpy(), fl["t3_calendar_plus"].final_soh.to_numpy()),
        "pair_in_container_temperature_shares_market_and_weather": mw("t1_centre", "t4_container_plus"),
        "pair_in_container_temperature_shares_container_noise_within_1e-9_C": amb("t1_centre", "t4_container_plus") < 1e-9,
        "pair_in_container_temperature_shares_modules": ident("t1_centre", "t4_container_plus"),
        "pair_in_quality_spread_shares_identity_and_z": ident("t1_centre", "t5_sigma_plus") and float(np.max(np.abs(fl["t1_centre"].quality_z.to_numpy() - fl["t5_sigma_plus"].quality_z.to_numpy()))) < 1e-9,
        "pair_in_quality_spread_changes_quality_factor": not np.array_equal(fl["t1_centre"].quality_factor.to_numpy(), fl["t5_sigma_plus"].quality_factor.to_numpy()),
        "environment_replicate_changes_environment": not mw("t1_centre", "t6_other_environment"),
        "environment_replicate_keeps_modules": ident("t1_centre", "t6_other_environment") and np.array_equal(fl["t1_centre"].quality_factor.to_numpy(), fl["t6_other_environment"].quality_factor.to_numpy()),
        "KNOWN-BAD control: another fleet seed changes the modules (the identity check can fail)": not ident("t1_centre", "t7_other_fleet_seed"),
        "another_fleet_seed_keeps_environment": mw("t1_centre", "t7_other_fleet_seed"),
        "evolving_arm_keeps_modules": ident("t1_centre", "t8_centre_evolving"),
        "evolving_arm_keeps_outdoor_temperature": float(np.max(np.abs(arr["t1_centre"]["T_outdoor"] - arr["t8_centre_evolving"]["T_outdoor"]))) == 0.0,
        "evolving_arm_changes_prices": not np.array_equal(arr["t1_centre"]["p_market"], arr["t8_centre_evolving"]["p_market"]),
    }
    result_changed = {}
    for nm in others:
        t = f"t9_{nm}"
        chk[f"pair_in_{nm}_shares_environment_and_modules"] = (mw("t1_centre", t) and amb("t1_centre", t) == 0.0 and ident("t1_centre", t)
                                                               and np.array_equal(fl["t1_centre"].quality_factor.to_numpy(), fl[t].quality_factor.to_numpy()))
        result_changed[nm] = not np.array_equal(fl["t1_centre"].final_soh.to_numpy(), fl[t].final_soh.to_numpy())
    real_mismatch = {}
    for n in where:
        s = json.loads((where[n] / f"summary_{n}.json").read_text(encoding="utf-8"))
        _, real = camp.classify_mismatches(s["overrides_not_in_effective_parameters"])
        if real:
            real_mismatch[n] = real
    chk["every_override_reached_the_model (differences explained exactly by the notebook's parser aside)"] = not real_mismatch
    chk = {k: bool(v) for k, v in chk.items()}
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "label": lab, "design_sha256": sha(DESIGN_JSON), "runner_sha256": sha(Path(__file__).resolve()),
           "checks": chk, "passes": all(chk.values()), "inputs_tested_directly": ["calendar_loss_scale", "container_baseline", "sigma_manufacturing_quality"] + list(others),
           "result_changed_by_input": result_changed, "override_mismatches": real_mismatch,
           "measured": {"container_noise_max_abs_difference_c_container_pair": amb("t1_centre", "t4_container_plus"),
                                                                    "seconds": {r["run_name"]: r.get("seconds") for r in res if not r.get("skipped")}},
           "price_summaries_TEST": {n: {k: env[n][k] for k in ("price_model", "random_seed", "price_mean_usd_per_mwh", "daily_spread_mean_usd_per_mwh", "market_weather_sha256")} for n in where}}
    STREAM_JSON.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({"passes": rep["passes"], "checks": chk}, indent=1))
    return 0 if rep["passes"] else 4


def verify_freeze() -> dict:
    if not FREEZE_JSON.exists():
        raise SystemExit("REFUSING: FREEZE.json is missing; the protocol and design are not frozen")
    fz = json.loads(FREEZE_JSON.read_text(encoding="utf-8"))
    missing = [n for n in FROZEN_FILES if n not in fz["sha256"]]
    bad = [n for n, h in fz["sha256"].items() if not (HERE / n).exists() or sha(HERE / n) != h]
    if bad or missing:
        raise SystemExit(f"REFUSING: files changed since the freeze: {bad}; not in the freeze: {missing}")
    return fz


def all_runs() -> list[dict]:
    """The frozen design's runs, then those of supplement 1 if it exists (blocks E2, S and the contingent G)."""
    runs = list(json.loads(DESIGN_JSON.read_text(encoding="utf-8"))["runs"])
    for sp in sorted(HERE.glob("VALIDATION_SUPPLEMENT_*.json")):
        s = json.loads(sp.read_text(encoding="utf-8"))
        if s["status"] != "FROZEN" or s["frozen_design_sha256"] != sha(DESIGN_JSON):
            raise SystemExit(f"REFUSING: {sp.name} is not frozen or was built on another design")
        runs += s["runs"]
    names = [r["name"] for r in runs]
    if len(set(names)) != len(names):
        raise SystemExit("REFUSING: run names repeat across the design and its supplements")
    return runs


def run(blocks: list[str], workers: int, only: set[str] | None = None) -> int:
    fz = verify_freeze()
    d = json.loads(DESIGN_JSON.read_text(encoding="utf-8"))
    if d["status"] != "FROZEN":
        raise SystemExit("REFUSING: the design is not frozen")
    runs_all = all_runs()
    sc = json.loads(STREAM_JSON.read_text(encoding="utf-8")) if STREAM_JSON.exists() else {}
    if not sc.get("passes") or sc.get("design_sha256") != sha(DESIGN_JSON) or sc.get("runner_sha256") != sha(Path(__file__).resolve()):
        raise SystemExit("REFUSING: the stream check has not passed for this exact design and this exact runner; run --stream-check")
    au = json.loads(AUTH_JSON.read_text(encoding="utf-8")) if AUTH_JSON.exists() else {}
    if (not au.get("steve_words_typed_in_the_asus_chat") or not set(blocks) <= set(au.get("blocks", [])) or au.get("freeze_sha256") != sha(FREEZE_JSON)
            or au.get("scorer_sha256") != sha(SCORER)):
        raise SystemExit("REFUSING: LAUNCH_AUTHORIZED.json must quote Steve's yes typed in the Asus chat, name these blocks, and carry this freeze's and the scoring code's sha256")
    if set(blocks) - set(ALL_BLOCKS) or "R" not in blocks:
        raise SystemExit(f"REFUSING: blocks must be a subset of {ALL_BLOCKS} and include R")
    if "G" in blocks and not only:
        raise SystemExit("REFUSING: block G is contingent; name its runs with --only (the pairs whose block-D plateau pair was not exactly zero)")
    if LOCK.exists() and camp.pid_alive(int(json.loads(LOCK.read_text(encoding="utf-8"))["pid"])):
        raise SystemExit("REFUSING: a validation driver is still alive for this folder")
    LOCK.write_text(json.dumps({"pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node()}), encoding="utf-8")
    base, _ = bnd.load_verified_baseline()
    lab = f"VALIDATION 6100 (design {sha(DESIGN_JSON)[:16]}, freeze {fz['written']})"

    def tasks_of(blk: str) -> list:
        return [make_task(r["name"], r["coordinates"], r["arm"], d["fleet_size"], d["simulation_years"], r["random_seed"], r["fleet_seed"], r["bootstrap_seed"],
                          HERE / f"runs_{r['arm']}", base, lab, "sensitivity_validation") for r in runs_all
                if r["block"] == blk and (blk != "G" or r["name"] in (only or set()))]

    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" VALIDATION RUN blocks {blocks}, {workers} workers, design {sha(DESIGN_JSON)[:16]}", flush=True)
    run_pool(tasks_of("R"), min(workers, 2))
    for r in (x for x in d["runs"] if x["block"] == "R"):
        mine = HERE / f"runs_{r['arm']}" / f"fleet_{r['name']}.csv"
        if not mine.exists() or sha(mine) != r["stored_fleet_table_sha256"]:
            print(time.strftime("%Y-%m-%d %H:%M:%S") + f" REPRODUCTION FAILED for {r['name']}: STOPPING before any other block", flush=True)
            return 6
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " REPRODUCTION HELD: both reruns are byte-identical to the stored fleet tables", flush=True)
    tasks = [t for b in ("C", "D", "A", "B", "E", "E2", "S", "F", "G") if b in blocks for t in tasks_of(b)]
    res = run_pool(tasks, workers)
    failed = [r for r in res if r.get("status") == "FAILED"]
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" VALIDATION RUN ENDED: {sum(1 for r in res if r.get('status') == 'OK')} ok, {len(failed)} failed", flush=True)
    return 0 if not failed else 5


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--stream-check", action="store_true")
    g.add_argument("--run", action="store_true")
    ap.add_argument("--blocks", default="")
    ap.add_argument("--only", default="", help="a JSON list of run names; required for the contingent block G")
    ap.add_argument("--workers", type=int, default=7)
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    if a.stream_check:
        return stream_check(min(a.workers, 4))
    only = set(json.loads(Path(a.only).read_text(encoding="utf-8"))) if a.only else None
    return run([b for b in a.blocks.split(",") if b], a.workers, only)


if __name__ == "__main__":
    sys.exit(main())
