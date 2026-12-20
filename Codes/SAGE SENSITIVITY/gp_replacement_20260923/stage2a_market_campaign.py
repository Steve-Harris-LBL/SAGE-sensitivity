# -*- coding: utf-8 -*-
"""Stage 2a of the GP replacement (ticket 86): a fresh single-module campaign over the seven market parameters.

PLAN.md Section 2.4. Scrambled-Sobol training design (512 points, seed 20260923), validation design (64 points, seed
20260924) and 24 zero-amplitude structure checks (for each of the three drifts, two Sobol points with that amplitude set
to exactly zero and its rate at 0.03, 0.12, 0.21 and 0.30). Every run is one module through the drift screening driver's
run_one, unchanged (price_model basis, twenty-year horizon, quality factor 1, rack offset at the fleet mean, fixed asset
seed). No Morris trajectory is generated or read. Resumable: a tag whose record exists is skipped.

Run from Codes (the proven way, nohup from a shell):
  _env\\dv\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2a_market_campaign.py" --workers 4
"""
from __future__ import annotations

import argparse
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
# The 2026-09-20 driver pins its own notebook vintage (288E9C03) at import and refuses the live one (F15D9854, the
# validation-guard adoption of 2026-09-22). single_module_runner_20260923.py is a copy differing in that one line only
# (single_module_runner.diff); the market runs pair with no earlier run, so they execute the live pair, and the campaign
# records each run's notebook and parameter hashes in its JSON.
DRIVER = HERE / "single_module_runner_20260923.py"
OUT = HERE / "market_runs"
PARAMS = ["delta_mu_eve_max", "k_mu_eve", "delta_A_solar_max", "k_solar", "delta_A_shoulder_max", "k_shoulder", "A_eve"]
BOUNDS = {"delta_mu_eve_max": (-4.0, 4.0), "k_mu_eve": (0.03, 0.30), "delta_A_solar_max": (-30.0, 30.0), "k_solar": (0.03, 0.30),
          "delta_A_shoulder_max": (-20.0, 20.0), "k_shoulder": (0.03, 0.30), "A_eve": (20.0, 60.0)}
DRIFTS = (("delta_mu_eve_max", "k_mu_eve"), ("delta_A_solar_max", "k_solar"), ("delta_A_shoulder_max", "k_shoulder"))
SEED_TRAIN, SEED_VAL, SEED_STRUCT = 20260923, 20260924, 20260926
N_TRAIN, N_VAL = 512, 64
RATE_LEVELS = (0.03, 0.12, 0.21, 0.30)

_drv = None


def load_driver():
    global _drv
    if _drv is None:
        spec = importlib.util.spec_from_file_location("drift_driver", DRIVER)
        m = importlib.util.module_from_spec(spec)
        sys.modules["drift_driver"] = m
        spec.loader.exec_module(m)
        _drv = m
    return _drv


def to_phys(u: np.ndarray) -> list[dict]:
    rows = []
    for row in u:
        rows.append({p: float(BOUNDS[p][0] + (BOUNDS[p][1] - BOUNDS[p][0]) * v) for p, v in zip(PARAMS, row)})
    return rows


def design() -> pd.DataFrame:
    from scipy.stats import qmc
    recs = []
    for role, seed, n in (("train", SEED_TRAIN, N_TRAIN), ("val", SEED_VAL, N_VAL)):
        for k, ov in enumerate(to_phys(qmc.Sobol(d=len(PARAMS), scramble=True, seed=seed).random(n))):
            recs.append({"tag": f"{role}_{k:04d}", "role": role, **ov})
    base = to_phys(qmc.Sobol(d=len(PARAMS), scramble=True, seed=SEED_STRUCT).random(2 * len(DRIFTS)))
    for j, (amp, rate) in enumerate(DRIFTS):
        for b in range(2):
            for r in RATE_LEVELS:
                ov = dict(base[2 * j + b]); ov[amp] = 0.0; ov[rate] = float(r)
                recs.append({"tag": f"struct_{amp}_{b}_{r:.2f}", "role": "structure", "struct_drift": amp, **ov})
    return pd.DataFrame(recs)


def one(rec: dict) -> dict:
    d = load_driver()
    p = OUT / f"{rec['tag']}.json"
    if p.exists():
        return {"tag": rec["tag"], "skipped": True}
    ov = {k: rec[k] for k in PARAMS}
    r = d.run_one(ov, rec["tag"], price_model="basis")
    r.pop("_env", None)
    r["role"] = rec["role"]
    r.update({"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable})
    p.write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    return {"tag": rec["tag"], "skipped": False, "seconds": r.get("seconds"), "lifespan_years": r.get("lifespan_years"), "revenue_usd": r.get("revenue_usd")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N designs (smoke)")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    load_driver()      # a driver refusal must fail here, loudly, not inside a pool worker where it becomes a silent hang
    des = design()
    des.to_csv(HERE / "market_design.csv", index=False)
    recs = des.to_dict("records")
    if a.limit:
        recs = recs[:a.limit]
    todo = [r for r in recs if not (OUT / f"{r['tag']}.json").exists()]
    print(time.strftime("%H:%M:%S") + f" market campaign: {len(recs)} designs, {len(todo)} to run, {a.workers} workers", flush=True)
    t0 = time.time(); done = 0
    # maxtasksperchild: a worker's committed memory grew by about 110 MB per run and reached 18.6 GB after 167 runs, measured 18:48 on 2026-09-23; recycled workers bound it
    with Pool(a.workers, maxtasksperchild=10) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            done += 1
            if not r.get("skipped"):
                print(time.strftime("%H:%M:%S") + f" [{done}/{len(todo)}] {r['tag']} life {r['lifespan_years']:.3f} y rev {r['revenue_usd']:.0f} ({r['seconds']:.0f}s)", flush=True)
    rows = []
    for r in recs:
        p = OUT / f"{r['tag']}.json"
        if p.exists():
            j = json.loads(p.read_text(encoding="utf-8"))
            rows.append({"tag": r["tag"], "role": r["role"], **{k: r[k] for k in PARAMS}, "lifespan_years": j["lifespan_years"], "revenue_usd": j["revenue_usd"],
                         "revenue_per_service_year_usd": j.get("revenue_per_service_year_usd"), "censored": j.get("censored_at_horizon"),
                         "seconds": j.get("seconds"), "notebook": j.get("notebook"), "params": j.get("params")})
    pd.DataFrame(rows).to_csv(HERE / "market_run_level_results.csv", index=False)
    print(time.strftime("%H:%M:%S") + f" done: {len(rows)} records, {time.time() - t0:.0f} s this session", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
