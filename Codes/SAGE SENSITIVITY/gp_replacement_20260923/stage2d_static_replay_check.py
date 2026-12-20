# -*- coding: utf-8 -*-
"""Stage 2d of the GP replacement (ticket 86): direct vintage check across the box's hot corner (PLAN_REVIEW_407.md C04).

The static surrogate runs were made at notebook 50B9B818 / params C88D3A38; the evolving reruns execute the live pair
F15D9854 / F478D822. The baseline reproduces byte for byte along that chain, and the discharge-side thermal derate counter is
zero on every static run, but the per-hour temperature guard also limits CHARGE power, and no counter records that. So this
script re-executes a subset of the static coordinates at the live pair under the static price model (legacy), in the same
surrogate environment the static campaign used, and compares each new per-module archive with the archived one, module by
module and byte by byte. The subset is chosen where a temperature limit would most plausibly act: the twelve static
coordinates with the highest sum of normalized container setpoint, rack gradient, discharge duration and (1 - efficiency),
plus the four with the highest calendar anchor at the highest setpoint. Identity on these proves nothing about coordinates
not replayed and is reported as what it is; a difference anywhere invalidates the pairing and is reported first.

Run from Codes (nohup from a shell):
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2d_static_replay_check.py" --workers 3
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
OUT = HERE / "static_replay_check"
N_HOT, N_ANCHOR = 12, 4
_drv = None


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def load_driver():
    global _drv
    if _drv is None:
        sys.path.insert(0, str(CAMP)); sys.path.insert(0, str(CODES))
        spec = importlib.util.spec_from_file_location("gp_static_v5box_coset2", DRIVER)
        m = importlib.util.module_from_spec(spec); sys.modules["gp_static_v5box_coset2"] = m; spec.loader.exec_module(m)
        assert m.PRICE_MODEL == "legacy"
        m.BASE_PARAMS["hourly_records_kept"] = 0
        _drv = m
    return _drv


def select() -> pd.DataFrame:
    d = load_driver()
    tr = pd.read_csv(CAMP / "gp_surrogate_data_v5box.csv"); va = pd.read_csv(CAMP / "gp_validation_data_v5box.csv")
    df = pd.concat([tr.assign(role="train"), va.assign(role="val")], ignore_index=True)
    heat = df["u_container_baseline"] + df["u_vertical_temp_gradient_C"] + df["u_num_discharge_hours"] + (1 - df["u_eta_bol"])
    hot = df.loc[heat.sort_values(ascending=False).index[:N_HOT]]
    rest = df.drop(hot.index)
    anchor = rest.loc[(rest["u_calendar_fade_at_horizon"] + rest["u_container_baseline"]).sort_values(ascending=False).index[:N_ANCHOR]]
    sel = pd.concat([hot.assign(reason="hot corner"), anchor.assign(reason="high anchor at high setpoint")])
    order = list(d.GP_PARAMS)
    sel = sel.assign(phys=[[float(r[p]) for p in order] for _, r in sel.iterrows()])
    return sel


def one(rec: dict) -> dict:
    d = load_driver()
    out_dir = Path(rec["out_dir"]); out_dir.mkdir(exist_ok=True)
    rn = "replay_" + rec["run_name"]
    if not (out_dir / f"params_{rn}.json").exists():
        t0 = time.time()
        res = d.run_sage(np.asarray(rec["phys"], float), rn, int(rec["random_seed"]), int(rec["fleet_seed"]), out_dir)
        (out_dir / f"summary_{rn}.json").write_text(json.dumps({k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in res.items() if not hasattr(v, "shape") or np.size(v) < 200} | {"seconds": round(time.time() - t0, 1)}, indent=1, default=str), encoding="utf-8")
    old, new = CAMP / "runs_v5box" / f"fleet_{rec['run_name']}.csv", out_dir / f"fleet_{rn}.csv"
    fo, fn = pd.read_csv(old), pd.read_csv(new)
    cols = [c for c in ("lifespan_years", "revenue", "final_soh") if c in fo and c in fn]
    exact = {c: bool(np.array_equal(fo[c].to_numpy(float), fn[c].to_numpy(float))) for c in cols}
    maxdiff = {c: float(np.max(np.abs(fo[c].to_numpy(float) - fn[c].to_numpy(float)))) for c in cols}
    return {"run_name": rec["run_name"], "reason": rec["reason"], "role": rec["role"], "byte_identical": sha256(old) == sha256(new), "exact_by_column": exact,
            "max_abs_diff": maxdiff, "old_sha256_16": sha256(old)[:16], "new_sha256_16": sha256(new)[:16]}


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    sel = select()
    recs = [{**{k: r[k] for k in ("run_name", "random_seed", "fleet_seed", "role", "reason", "phys")}, "out_dir": str(OUT)} for _, r in sel.iterrows()]
    sel.drop(columns=["phys"]).to_csv(HERE / "static_replay_selection.csv", index=False)
    print(time.strftime("%H:%M:%S") + f" replay check: {len(recs)} static coordinates at the live pair, {a.workers} workers", flush=True)
    results = []
    with Pool(a.workers) as pool:
        for r in pool.imap_unordered(one, recs, chunksize=1):
            results.append(r)
            print(time.strftime("%H:%M:%S") + f" {r['run_name']} ({r['reason']}): byte-identical {r['byte_identical']}, exact {r['exact_by_column']}, max diff {r['max_abs_diff']}", flush=True)
    verdict = {"n": len(results), "all_byte_identical": all(r["byte_identical"] for r in results), "all_exact": all(all(r["exact_by_column"].values()) for r in results),
               "differing_runs": [r["run_name"] for r in results if not all(r["exact_by_column"].values())], "results": results, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
               "live_pair": {"notebook_sha256_16": sha256(CODES / "SAGE/SAGE.ipynb")[:16], "params_sha256_16": sha256(CODES / "SAGE/sage_params.csv")[:16]},
               "archived_pair": {"notebook": "50B9B818", "params": "C88D3A38"}}
    (HERE / "static_replay_check_result.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage2d static replay check at the live pair: {verdict['n']} coordinates, all byte-identical {verdict['all_byte_identical']}, all exact {verdict['all_exact']}, differing {verdict['differing_runs']}\n")
    print("VERDICT", json.dumps({k: v for k, v in verdict.items() if k != "results"}), flush=True)
    return 0 if verdict["all_exact"] else 1


if __name__ == "__main__":
    sys.exit(main())
