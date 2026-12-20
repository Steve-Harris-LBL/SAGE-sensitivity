# -*- coding: utf-8 -*-
"""Stage 4 of the GP replacement (ticket 86): the static-arm extension, ordered by Steve on 2026-09-24 ("run the extension").

EXTENSION_PLAN.md (written before this launch) declares the design and the registered predictions. In one paragraph: 660 new
fleet runs under the STATIC (legacy) price model at the live pair F15D9854/F478D822 in the surrogate environment, through the
static campaign driver's own run_sage (gp_static_v5box_coset2.py, PRICE_MODEL left at its default "legacy", hourly_records_kept
forced to 0 as in the replay check of stage 2d, which reproduced the campaign archive to machine precision through this same
path). Coordinates: scrambled Sobol in the driver's 12-dimensional unit box, 600 training points (seed 20260927) and 60
fresh validation points (seed 20260928, never used by anything before), the driver's own unit_to_phys mapping (log10 for the
degradation price, linear otherwise), and discharge duration snapped by THIRDS of its unit coordinate to the levels u = 0,
0.5, 1 (2, 3, 4 h), the equal-shares convention of the evaluation population (C01), recorded beside the raw Sobol value.
Seeds: random_seed and fleet_seed drawn from numpy's default generator seeded 20260929 in [1000, 1000000), pairs already
used by the campaign excluded. Run names ext_<12 hex> from the sha256 of the snapped coordinates and seeds. Order: the 60
validation runs first, then the 600 training runs in Sobol order. Output per run as the driver writes it (fleet_<run>.csv,
soh_annual_<run>.csv, fleet_monthly_<run>.csv, params_<run>.json) plus summary_<run>.json with the environment, hashes,
price model and role, into static_extension_runs/. Resumable: a run whose params json exists is skipped. No screening
coordinate, trajectory or seed is used or read.

GATE: refuses unless sage_release_validation_20260922/guarantee_result.json exists with every value true and the live
notebook and parameter file are the guaranteed pair; refuses if the driver's price model is not "legacy".

Run from Codes (the proven way, the same as the 660-fleet evolving campaign: nohup from Git Bash, a multiprocessing pool):
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage4_static_extension_campaign.py" --workers 7
Smoke (never the campaign folder): --skip-gate --limit 2 --workers 2
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
SENS = HERE.parent
CODES = SENS.parent
CAMP = SENS / "gp_static_v5box_coset2_infogain_20260911"
DRIVER = CAMP / "gp_static_v5box_coset2.py"
OUT = HERE / "static_extension_runs"
GATE = CODES / "sage_release_validation_20260922" / "guarantee_result.json"
EXPECTED_LIVE = {"SAGE/SAGE.ipynb": "F15D9854239D2FFC", "SAGE/sage_params.csv": "F478D8221944EB1D"}
N_TRAIN, N_VAL = 600, 60
SEED_TRAIN, SEED_VAL, SEED_SEEDS = 20260927, 20260928, 20260929
HOURS = "num_discharge_hours"

_drv = None


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def load_driver():
    """Import the static driver in this process; the price model stays at the driver's default, "legacy"."""
    global _drv
    if _drv is None:
        sys.path.insert(0, str(CAMP)); sys.path.insert(0, str(CODES))
        spec = importlib.util.spec_from_file_location("gp_static_v5box_coset2", DRIVER)
        m = importlib.util.module_from_spec(spec)
        sys.modules["gp_static_v5box_coset2"] = m
        spec.loader.exec_module(m)
        if m.PRICE_MODEL != "legacy":
            raise SystemExit(f"REFUSING: the driver's price model is {m.PRICE_MODEL!r}, not 'legacy'")
        m.BASE_PARAMS["hourly_records_kept"] = 0
        _drv = m
    return _drv


def gate() -> None:
    if not GATE.exists():
        raise SystemExit(f"REFUSING: {GATE} does not exist; the full guarantee has not finished")
    g = json.loads(GATE.read_text(encoding="utf-8"))
    bad = {k: v for k, v in g.items() if v is not True}
    if bad:
        raise SystemExit(f"REFUSING: guarantee_result.json is not all true: {bad}")
    for rel, exp in EXPECTED_LIVE.items():
        got = sha16(CODES / rel)
        if got != exp:
            raise SystemExit(f"REFUSING: {rel} is {got}, not the guaranteed {exp}")


def snap_thirds(u_hours: np.ndarray) -> np.ndarray:
    return np.where(u_hours < 1 / 3, 0.0, np.where(u_hours < 2 / 3, 0.5, 1.0))


def design() -> list[dict]:
    from scipy.stats import qmc
    d = load_driver()
    order = list(d.GP_PARAMS); ih = order.index(HOURS)
    used = set()
    for fn in ("static_train_rows.csv", "static_test_rows.csv"):
        df = pd.read_csv(HERE / "predictions" / fn)
        used |= set(zip(df["random_seed"].astype(int), df["fleet_seed"].astype(int)))
    rng = np.random.default_rng(SEED_SEEDS)
    recs = []
    for role, seed, n in (("val", SEED_VAL, N_VAL), ("train", SEED_TRAIN, N_TRAIN)):
        U = qmc.Sobol(d=len(order), scramble=True, seed=seed).random(n)
        for k, u_raw in enumerate(U):
            u = u_raw.copy(); u[ih] = snap_thirds(u_raw[ih])
            phys = d.unit_to_phys(u)
            while True:
                rs, fs = int(rng.integers(1000, 1_000_000)), int(rng.integers(1000, 1_000_000))
                if (rs, fs) not in used and rs != fs:
                    used.add((rs, fs)); break
            name = "ext_" + hashlib.sha256(json.dumps({"u": [round(float(x), 12) for x in u], "rs": rs, "fs": fs}).encode()).hexdigest()[:12]
            recs.append({"run_name": name, "role": role, "design_index": k, "random_seed": rs, "fleet_seed": fs,
                         "u": [float(x) for x in u], "u_raw": [float(x) for x in u_raw], "phys": [float(x) for x in phys]})
    return recs


def one(rec: dict) -> dict:
    d = load_driver()
    assert d.PRICE_MODEL == "legacy" and d.BASE_PARAMS.get("hourly_records_kept") == 0
    out_dir = Path(rec["out_dir"])      # carried in the task: a module global rebound in the parent is not seen by a spawned worker
    out_dir.mkdir(exist_ok=True)
    pj = out_dir / f"params_{rec['run_name']}.json"
    if pj.exists():
        return {"run_name": rec["run_name"], "skipped": True}
    t0 = time.time()
    res = d.run_sage(np.asarray(rec["phys"], float), rec["run_name"], rec["random_seed"], rec["fleet_seed"], out_dir)
    out = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in res.items() if not hasattr(v, "shape") or np.size(v) < 200}
    out.update({"role": rec["role"], "design_index": rec["design_index"], "u": rec["u"], "u_raw": rec["u_raw"], "phys": rec["phys"], "gp_params": list(d.GP_PARAMS),
                "random_seed": rec["random_seed"], "fleet_seed": rec["fleet_seed"], "seconds": round(time.time() - t0, 1),
                "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable,
                "price_model": d.PRICE_MODEL, "hourly_records_kept": d.BASE_PARAMS.get("hourly_records_kept"),
                "notebook_sha256_16": sha16(CODES / "SAGE/SAGE.ipynb"), "params_sha256_16": sha16(CODES / "SAGE/sage_params.csv")})
    (out_dir / f"summary_{rec['run_name']}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return {"run_name": rec["run_name"], "skipped": False, "seconds": out["seconds"], "mean_lifespan": out.get("mean_lifespan"),
            "mean_revenue": out.get("mean_revenue"), "censor_frac": out.get("censor_frac")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N coordinates (smoke)")
    ap.add_argument("--skip-gate", action="store_true", help="smoke only; never for the campaign")
    a = ap.parse_args()
    global OUT
    if a.skip_gate:
        OUT = HERE / "static_extension_smoke"
    else:
        gate()
    OUT.mkdir(exist_ok=True)
    load_driver()       # a driver refusal fails here, loudly, not inside a pool worker
    recs = design()
    d = load_driver(); order = list(d.GP_PARAMS)
    pd.DataFrame([{"run_name": r["run_name"], "role": r["role"], "design_index": r["design_index"], "random_seed": r["random_seed"], "fleet_seed": r["fleet_seed"],
                   **{"u_" + p: r["u"][i] for i, p in enumerate(order)}, **{"u_raw_" + p: r["u_raw"][i] for i, p in enumerate(order)}, **{p: r["phys"][i] for i, p in enumerate(order)}}
                  for r in recs]).to_csv(HERE / ("static_extension_design.csv" if not a.skip_gate else "static_extension_smoke_design.csv"), index=False)
    if a.limit:
        recs = recs[:a.limit]
    for r in recs:
        r["out_dir"] = str(OUT)
    todo = [r for r in recs if not (OUT / f"params_{r['run_name']}.json").exists()]
    shares = pd.Series([r["u"][order.index(HOURS)] for r in recs]).value_counts().sort_index().to_dict()
    print(time.strftime("%H:%M:%S") + f" static extension: {len(recs)} coordinates ({N_VAL} val then {N_TRAIN} train), {len(todo)} to run, {a.workers} workers; hours shares (u) {shares}; "
          f"price model {d.PRICE_MODEL}; live pair " + ", ".join(f"{k} {sha16(CODES / k)}" for k in EXPECTED_LIVE), flush=True)
    t0 = time.time(); done = 0
    with Pool(a.workers, maxtasksperchild=5) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            done += 1
            if not r.get("skipped"):
                print(time.strftime("%H:%M:%S") + f" [{done}/{len(todo)}] {r['run_name']} life {r['mean_lifespan']:.3f} y rev {r['mean_revenue']:.0f} cens {r['censor_frac']:.2f} ({r['seconds']:.0f}s)", flush=True)
    print(time.strftime("%H:%M:%S") + f" done {done} in {time.time() - t0:.0f} s this session", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
