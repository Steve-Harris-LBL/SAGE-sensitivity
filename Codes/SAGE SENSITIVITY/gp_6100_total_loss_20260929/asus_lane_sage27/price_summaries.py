# -*- coding: utf-8 -*-
"""Scenario price summaries measured from the executed environment generator (FROM-DELL17-821). Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

WHAT THIS IS. The campaign kept no hourly series, so the prices its fleets saw are REGENERATED here: the notebook of the calibrated
6,100 kWh bundle (hash-pinned, loaded by the campaign's own runner) is initialized once per price model, and its
generate_sage_environment is called with the seed of each campaign run, over the same 25-year horizon. Nothing is summed from nominal
components; every number is a statistic of the hourly series the generator returns. The summary function is the one the validation
runner uses (validation_20261003/validation_runner.summarize_environment).

WHY THE REGENERATION EQUALS WHAT A CAMPAIGN RUN EXECUTED. The generator draws from one stream seeded by random_seed, and none of the ten
swept coordinates enters the market or weather series. That is a reading of the code, so it is measured here as well (--coordinate-check):
for three design points per arm the environment is generated with ALL of the point's overrides applied and compared, by the fingerprint
of its market and weather series, with the one generated at the reference coordinates and the same seed. They must be identical.

Seeds: the bundle's own random_seed (the production reference scenario) and the random_seed of every first-block design point (60
holdout and 600 training points; both arms ran the same seeds).

Run from Codes with the dv interpreter (PYTHONUTF8=1):
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/price_summaries.py" --workers 6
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
sys.path.insert(0, str(CAMPAIGN / "validation_20261003"))
import validation_runner as vr  # noqa: E402  (imports the campaign layer; runs nothing)

camp, bnd, drv, CODES = vr.camp, vr.bnd, vr.drv, vr.CODES
OUT = HERE / "price_summaries"
ARMS = ("static", "evolving")
_NS: dict = {}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def init_worker(arm: str, overrides: dict, tag: str) -> None:
    import contextlib
    rr = drv.load_module("run_revision_6100", drv.RUNNER)
    run_dir = OUT / "init" / f"{tag}_{arm}_{os.getpid()}"
    with open(os.devnull, "w", encoding="utf-8") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        ns, _ = rr.load_run(drv.BUNDLE, run_dir, overrides, "price_summaries_regeneration")
    _NS["ns"], _NS["arm"] = ns, arm
    init = json.loads((run_dir / "run_initialization.json").read_text(encoding="utf-8"))
    _NS["ids"] = {"notebook_sha256": init.get("notebook_sha256"), "parameter_file_sha256": init.get("parameter_file_sha256")}


def gen(seed: int) -> dict:
    import contextlib
    ns = _NS["ns"]
    sp = ns["sage_params"]
    n_hours = int(sp.simulation_years) * int(ns["HOURS_PER_YEAR"])
    t0 = time.time()
    with open(os.devnull, "w", encoding="utf-8") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        env = ns["generate_sage_environment"](n_hours, sp, seed=int(seed), verbose=False)
    s = vr.summarize_environment(env, float(sp.container_baseline), int(ns["HOURS_PER_YEAR"]), False)
    s.update(random_seed=int(seed), arm=_NS["arm"], price_model=str(sp.price_model), seconds=round(time.time() - t0, 2), **_NS["ids"])
    return s


def reference_overrides(arm: str, base: dict) -> dict:
    o, _ = bnd.map_settings({}, base, arm)
    o.update(drv.fixed_settings(100, int(base["simulation_years"]), int(base["random_seed"]), int(base["fleet_seed"])))
    return o


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="only the first N design seeds (a timing run, labelled PARTIAL)")
    ap.add_argument("--sample", choices=("all", "holdout"), default="all", help="holdout: the bundle seed and the 60 holdout seeds only (the evolving generator takes about a minute per seed)")
    ap.add_argument("--arms", default="static,evolving", help="comma-separated subset; each arm writes its own table and its own PRICE_SUMMARIES_<arm>.json")
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    OUT.mkdir(exist_ok=True)
    d = camp.load_design()
    base, _ = bnd.load_verified_baseline()
    block = [p for p in d["points"] if p["role"] == "val" or p["index"] < d["first_block"]]
    if a.sample == "holdout":
        block = [p for p in block if p["role"] == "val"]
    if a.limit:
        block = block[:a.limit]
    arms = tuple(x for x in a.arms.split(",") if x)
    if not arms or set(arms) - set(ARMS):
        raise SystemExit(f"REFUSING: --arms must be a subset of {ARMS}")
    seeds = [("bundle_reference", int(base["random_seed"]))] + [(p["name"], int(p["random_seed"])) for p in block]
    result: dict = {"written": None, "machine": platform.node(), "label": "REGENERATED from the executed generator code with the campaign's seeds; the campaign kept no hourly series",
                    "partial": bool(a.limit), "seed_sample": ("the bundle seed and the 60 holdout seeds of the first block" if a.sample == "holdout" else "the bundle seed and every first-block seed"), "arms_in_this_file": list(arms), "bundle": dict(bnd.EXPECTED), "campaign_design_sha256": sha(camp.DESIGN_JSON), "horizon_years": int(base["simulation_years"]),
                    "summary_function": "validation_20261003/validation_runner.py summarize_environment", "definitions": {
                        "price_mean": "mean of the realized hourly market price over the whole horizon, USD per MWh",
                        "daily_spread_mean": "mean over the days of the horizon of (largest minus smallest realized hourly price of the day), USD per MWh",
                        "by_year": "the same two statistics within each simulated year (8,760 hours, 365 days)"}, "arms": {}}
    tag = time.strftime("%H%M%S")
    for arm in arms:
        with Pool(a.workers, initializer=init_worker, initargs=(arm, reference_overrides(arm, base), tag)) as pool:
            rows = pool.map(gen, [s for _, s in seeds], chunksize=4)
        df = pd.DataFrame([{k: v for k, v in r.items() if not isinstance(v, list)} for r in rows])
        df.insert(0, "source", [n for n, _ in seeds])
        by_year_mean = np.array([r["price_mean_by_year_usd_per_mwh"] for r in rows])
        by_year_spread = np.array([r["daily_spread_mean_by_year_usd_per_mwh"] for r in rows])
        for y in range(by_year_mean.shape[1]):
            df[f"price_mean_year{y + 1:02d}"] = by_year_mean[:, y]
            df[f"daily_spread_mean_year{y + 1:02d}"] = by_year_spread[:, y]
        df.to_csv(OUT / f"price_summaries_{arm}.csv", index=False, float_format="%.17g")
        des = df[df.source != "bundle_reference"]
        ref = df[df.source == "bundle_reference"].iloc[0]
        q = lambda x: {"mean": float(x.mean()), "sd": float(x.std(ddof=1)) if len(x) > 1 else None, "min": float(x.min()), "max": float(x.max())}   # noqa: E731
        result["arms"][arm] = {
            "price_model": str(ref["price_model"]), "notebook_sha256": str(ref["notebook_sha256"]), "initialization_parameter_file_sha256": str(ref["parameter_file_sha256"]),
            "bundle_reference_seed": {"random_seed": int(ref["random_seed"]), "price_mean_usd_per_mwh": float(ref["price_mean_usd_per_mwh"]),
                                      "daily_spread_mean_usd_per_mwh": float(ref["daily_spread_mean_usd_per_mwh"]), "market_weather_sha256": str(ref["market_weather_sha256"])},
            "campaign_seeds": {"n": int(len(des)), "distinct_fingerprints": int(des.market_weather_sha256.nunique()),
                               "price_mean_usd_per_mwh": q(des.price_mean_usd_per_mwh), "daily_spread_mean_usd_per_mwh": q(des.daily_spread_mean_usd_per_mwh),
                               "price_forecast_mean_usd_per_mwh": q(des.price_forecast_mean_usd_per_mwh), "daily_spread_forecast_mean_usd_per_mwh": q(des.daily_spread_forecast_mean_usd_per_mwh),
                               "price_max_usd_per_mwh": q(des.price_max_usd_per_mwh), "price_min_usd_per_mwh": q(des.price_min_usd_per_mwh),
                               "price_mean_by_year_mean_over_seeds": [float(v) for v in by_year_mean[1:].mean(axis=0)],
                               "daily_spread_mean_by_year_mean_over_seeds": [float(v) for v in by_year_spread[1:].mean(axis=0)]},
            "seconds_per_generation_mean": float(df.seconds.mean()), "table": str((OUT / f"price_summaries_{arm}.csv").relative_to(CODES)).replace("\\", "/")}
        print(time.strftime("%H:%M:%S"), arm, json.dumps({k: result["arms"][arm][k] for k in ("bundle_reference_seed", "seconds_per_generation_mean")}), flush=True)
    # coordinate check: all of a design point's overrides applied, same seed, fingerprint must equal the reference-coordinate regeneration
    chk = []
    for arm in arms:
        table = pd.read_csv(OUT / f"price_summaries_{arm}.csv").set_index("source")
        for p in block[:3]:
            o, _ = bnd.map_settings(p["coordinates"], base, arm, allow_proposed=True)
            o.update(drv.fixed_settings(100, int(d["simulation_years"]), int(p["random_seed"]), int(p["fleet_seed"])))
            with Pool(1, initializer=init_worker, initargs=(arm, o, f"{tag}_chk_{p['name']}")) as pool:
                r = pool.map(gen, [int(p["random_seed"])])[0]
            chk.append({"arm": arm, "point": p["name"], "random_seed": int(p["random_seed"]), "with_all_overrides": r["market_weather_sha256"],
                        "at_reference_coordinates": str(table.loc[p["name"], "market_weather_sha256"]),
                        "identical": r["market_weather_sha256"] == str(table.loc[p["name"], "market_weather_sha256"])})
    result["coordinate_check"] = {"what": "market and weather fingerprint with every override of the design point applied against the regeneration at reference coordinates, same seed",
                                  "points": chk, "all_identical": all(c["identical"] for c in chk)}
    result["written"] = time.strftime("%Y-%m-%d %H:%M:%S")
    name = ("PRICE_SUMMARIES_PARTIAL_" if a.limit else "PRICE_SUMMARIES_") + "_".join(arms) + ".json"
    (OUT / name).write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({"coordinate_check_all_identical": result["coordinate_check"]["all_identical"],
                      **{arm: {k: result["arms"][arm]["campaign_seeds"][k] for k in ("n", "distinct_fingerprints", "price_mean_usd_per_mwh", "daily_spread_mean_usd_per_mwh")} for arm in arms}}, indent=1))
    return 0 if result["coordinate_check"]["all_identical"] else 3


if __name__ == "__main__":
    sys.exit(main())
