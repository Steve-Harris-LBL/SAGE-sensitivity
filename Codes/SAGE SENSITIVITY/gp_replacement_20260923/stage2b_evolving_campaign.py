# -*- coding: utf-8 -*-
"""Stage 2b of the GP replacement (ticket 86): the evolving-price fleet campaign, paired to the static surrogate runs.

PLAN.md Section 2.3. Reruns the static information-gain campaign's 660 coordinates with the same random_seed and
fleet_seed under price_model "basis", through the static driver's own run_sage, with the driver's module constant
PRICE_MODEL set to "basis" and hourly_records_kept forced to 0 in its BASE_PARAMS (the static runs predate that
parameter). Order: the 60 validation coordinates first, then the 600 training coordinates in acquisition order. Output
per run, as the static driver writes it: fleet_<run>.csv, soh_annual_<run>.csv, fleet_monthly_<run>.csv, params_<run>.json
(which records the executed notebook and parameter hashes), into evolving_runs/. Resumable: a run whose params json
exists is skipped. No Morris coordinate is used.

GATE: refuses to start unless sage_release_validation_20260922/guarantee_result.json exists with every value true,
and refuses if the live notebook or parameter file is not the pair that guarantee was made on.

Run from Codes (the proven way: nohup from a shell, a multiprocessing pool):
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2b_evolving_campaign.py" --workers 7
  (gpcam_env, the static campaign's own environment: the imported static driver needs gpcam, which dv lacks; measured 15:4x)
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
OUT = HERE / "evolving_runs"
# The guarantee run (sage_release_validation_20260922/run_validation.py guarantee, line 86) writes its verdict beside the SCRIPT, not in the
# run folder; the earlier path here pointed at the run folder and would have refused a passed guarantee (found 19:02 on 2026-09-23).
GATE = CODES / "sage_release_validation_20260922" / "guarantee_result.json"
EXPECTED_LIVE = {"SAGE/SAGE.ipynb": "F15D9854239D2FFC", "SAGE/sage_params.csv": "F478D8221944EB1D"}

_drv = None


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def load_driver():
    """Import the static driver in this process and switch it to the evolving price model."""
    global _drv
    if _drv is None:
        sys.path.insert(0, str(CAMP)); sys.path.insert(0, str(CODES))
        spec = importlib.util.spec_from_file_location("gp_static_v5box_coset2", DRIVER)
        m = importlib.util.module_from_spec(spec)
        sys.modules["gp_static_v5box_coset2"] = m
        spec.loader.exec_module(m)
        m.PRICE_MODEL = "basis"
        m.BASE_PARAMS["hourly_records_kept"] = 0
        _drv = m
    return _drv


def gate() -> None:
    if not GATE.exists():
        raise SystemExit(f"REFUSING: {GATE} does not exist; the full guarantee has not finished")
    res = json.loads(GATE.read_text(encoding="utf-8"))
    bad = [k for k, v in res.items() if v is not True]
    if bad:
        raise SystemExit(f"REFUSING: guarantee checks not all true: {bad}")
    for rel, exp in EXPECTED_LIVE.items():
        got = sha16(CODES / rel)
        if got != exp:
            raise SystemExit(f"REFUSING: {rel} is {got}, not the guaranteed {exp}")


def coordinates() -> list[dict]:
    va = pd.read_csv(CAMP / "gp_validation_data_v5box.csv")
    tr = pd.read_csv(CAMP / "gp_surrogate_data_v5box.csv")
    d = load_driver()
    order = list(d.GP_PARAMS)
    recs = []
    for role, df in (("val", va), ("train", tr)):
        for _, r in df.iterrows():
            recs.append({"static_run_name": r["run_name"], "run_name": "evo_" + r["run_name"], "role": role,
                         "random_seed": int(r["random_seed"]), "fleet_seed": int(r["fleet_seed"]),
                         "phys": [float(r[p]) for p in order], "u": [float(r["u_" + p]) for p in order]})
    return recs


def one(rec: dict) -> dict:
    d = load_driver()
    assert d.PRICE_MODEL == "basis" and d.BASE_PARAMS.get("hourly_records_kept") == 0
    out_dir = Path(rec["out_dir"])      # carried in the task, because a module global rebound in the parent is not seen by a spawned worker
    out_dir.mkdir(exist_ok=True)
    pj = out_dir / f"params_{rec['run_name']}.json"
    if pj.exists():
        return {"run_name": rec["run_name"], "skipped": True}
    t0 = time.time()
    res = d.run_sage(np.asarray(rec["phys"], float), rec["run_name"], rec["random_seed"], rec["fleet_seed"], out_dir)
    out = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in res.items() if not hasattr(v, "shape") or np.size(v) < 200}
    out.update({"static_run_name": rec["static_run_name"], "role": rec["role"], "seconds": round(time.time() - t0, 1),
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
        OUT = HERE / "evolving_smoke"       # a proving run of the launcher never enters the campaign folder
    else:
        gate()
    OUT.mkdir(exist_ok=True)
    recs = coordinates()
    pd.DataFrame([{k: v for k, v in r.items() if k not in ("phys", "u")} for r in recs]).to_csv(HERE / "evolving_design_order.csv", index=False)
    if a.limit:
        recs = recs[:a.limit]
    for r in recs:
        r["out_dir"] = str(OUT)
    todo = [r for r in recs if not (OUT / f"params_{r['run_name']}.json").exists()]
    print(time.strftime("%H:%M:%S") + f" evolving campaign: {len(recs)} coordinates, {len(todo)} to run, {a.workers} workers; live pair "
          + ", ".join(f"{k} {sha16(CODES / k)}" for k in EXPECTED_LIVE), flush=True)
    t0 = time.time(); done = 0
    # maxtasksperchild: precaution after the market campaign's per-run memory growth measured 18:48 on 2026-09-23; a recycled worker re-imports this module, the same path as the first spawn
    with Pool(a.workers, maxtasksperchild=5) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            done += 1
            if not r.get("skipped"):
                print(time.strftime("%H:%M:%S") + f" [{done}/{len(todo)}] {r['run_name']} life {r['mean_lifespan']:.3f} y rev {r['mean_revenue']:.0f} cens {r['censor_frac']:.2f} ({r['seconds']:.0f}s)", flush=True)
    print(time.strftime("%H:%M:%S") + f" done {done} in {time.time() - t0:.0f} s this session", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
