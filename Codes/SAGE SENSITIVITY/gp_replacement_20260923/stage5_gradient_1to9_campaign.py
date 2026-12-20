# -*- coding: utf-8 -*-
"""Stage 5 of the GP replacement (ticket 91): the widened vertical-temperature-gradient sweep, 1 to 9 degrees Celsius.

Steve ruled on 2026-09-26: "The sweep must be from 1 to 9 degrees." DELL-17's request is FROM-DELL17-703 and the specification,
measured cost and four registered predictions are in SAGE sensitivity/_ops/gp_assembly_20260926/gradient_1to9_spec.md; the
registered plan for THIS stage is GRADIENT_1TO9_PLAN.md beside this file. In one paragraph: every stored run (600 campaign, 60
holdouts, 600 + 60 static extension, 660 evolving pairs) has vertical_temp_gradient_C in 5 to 9 and stays valid; the region 1 to
5 has no observation at all. This stage adds 660 new coordinates, space-filling in the full twelve-dimensional WIDENED box but
with the gradient confined to its lower half, 1 to 5 degrees, so every new run lands where there is no data, and runs each
coordinate under BOTH price models with the same seeds (static arm: legacy; evolving arm: basis), so the paired comparison
extends into the new region with the same design.

THE WIDENED BOX IS APPLIED AS A MODULE OVERRIDE AFTER IMPORT, not by editing the driver's GP_SPACE source. The static driver
gp_static_v5box_coset2.py runs its one-box gate at import against the Morris clean-pair driver, whose box holds the gradient at
(5, 9); editing the driver's declaration would make its own gate refuse every launch, and the driver is the file the 3,300 stored
runs' provenance points at. So this script, exactly as stage 2b overrides PRICE_MODEL after import, rebinds
GP_SPACE["vertical_temp_gradient_C"]["bounds"] to (1.0, 9.0) and recomputes the driver's _LO/_HI arrays by the driver's own
expression, in every process (the parent and each spawned worker), and one() asserts it before running. The unit mapping of
the gradient is therefore u = (g - 1)/8 everywhere in this stage; the other eleven coordinates keep the driver's mapping
(log10 for the degradation price; num_discharge_hours snapped by thirds of u to 2, 3, 4 h, the equal-shares convention).

Design: scrambled Sobol in 12 dimensions, 60 validation points (seed 20260930) then 600 training points (seed 20260931); the raw
Sobol value of the gradient coordinate is halved, u = u_raw / 2, so u lies in [0, 0.5) and g = 1 + 8u lies in [1, 5). Seeds
random_seed and fleet_seed from numpy's default generator seeded 20260932 in [1000, 1000000), pairs used by the campaign, its
holdouts and the static extension excluded (the evolving campaign reused the static seeds). Run names g19_<12 hex> from the sha256
of the widened-box unit coordinates and seeds; the evolving arm prefixes evo_. Order: validation first, then training in Sobol
order. Output per run as the driver writes it (fleet_, soh_annual_, fleet_monthly_, params_) plus summary_<run>.json with the
environment, hashes, price model, arm, role and the widened box, into gradient_1to9_static_runs/ or gradient_1to9_evolving_runs/.
Resumable: a run whose params json exists is skipped. No screening coordinate, trajectory or seed is used or read.

GATE: refuses unless sage_release_validation_20260922/guarantee_result.json exists with every value true and the live notebook
and parameter file are the guaranteed pair (the two-hour duration fleet run of 2026-09-26 used a variant parameter file in its own
folder and left the committed pair untouched, verified before this script was written).

Run from Codes (the proven way, the same as the 660-fleet extension and evolving campaigns: nohup from Git Bash, a
multiprocessing pool, seven workers recycled every five fleets):
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage5_gradient_1to9_campaign.py" --arm static --workers 7
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage5_gradient_1to9_campaign.py" --arm evolving --workers 7
Smoke (never the campaign folders): --arm static --skip-gate --limit 2 --workers 2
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
GATE = CODES / "sage_release_validation_20260922" / "guarantee_result.json"
EXPECTED_LIVE = {"SAGE/SAGE.ipynb": "F15D9854239D2FFC", "SAGE/sage_params.csv": "F478D8221944EB1D"}
N_TRAIN, N_VAL = 600, 60
SEED_VAL, SEED_TRAIN, SEED_SEEDS = 20260930, 20260931, 20260932
HOURS = "num_discharge_hours"
GRAD = "vertical_temp_gradient_C"
WIDE = (1.0, 9.0)                 # the widened declaration, Steve 2026-09-26
OLD = (5.0, 9.0)                  # what the driver declares and every stored run was drawn in
NEW_REGION_U_MAX = 0.5            # new runs confined to u in [0, 0.5): 1 to 5 degrees
ARMS = {"static": "legacy", "evolving": "basis"}
DESIGN_CSV = HERE / "gradient_1to9_design.csv"

_drv = None


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def load_driver(arm: str):
    """Import the static driver in this process, set the arm's price model, force hourly_records_kept 0, and widen the gradient."""
    global _drv
    if _drv is None:
        sys.path.insert(0, str(CAMP)); sys.path.insert(0, str(CODES))
        spec = importlib.util.spec_from_file_location("gp_static_v5box_coset2", DRIVER)
        m = importlib.util.module_from_spec(spec)
        sys.modules["gp_static_v5box_coset2"] = m
        spec.loader.exec_module(m)
        if tuple(float(x) for x in m.GP_SPACE[GRAD]["bounds"]) != OLD:
            raise SystemExit(f"REFUSING: the driver declares {GRAD} as {m.GP_SPACE[GRAD]['bounds']}, not {OLD}; this stage's override assumes the stored declaration")
        m.PRICE_MODEL = ARMS[arm]
        m.BASE_PARAMS["hourly_records_kept"] = 0
        # the widening, applied by the driver's own construction of its unit box
        m.GP_SPACE[GRAD]["bounds"] = WIDE
        m._LO = np.array([np.log10(m.GP_SPACE[p]["bounds"][0]) if m.GP_SPACE[p]["log"] else m.GP_SPACE[p]["bounds"][0] for p in m.GP_PARAMS])
        m._HI = np.array([np.log10(m.GP_SPACE[p]["bounds"][1]) if m.GP_SPACE[p]["log"] else m.GP_SPACE[p]["bounds"][1] for p in m.GP_PARAMS])
        ig = list(m.GP_PARAMS).index(GRAD); ih = list(m.GP_PARAMS).index(HOURS)
        u0 = np.full(len(m.GP_PARAMS), 0.5); u0[ih] = 0.5
        for uu, gg in ((0.0, 1.0), (0.5, 5.0), (1.0, 9.0)):
            u0[ig] = uu
            got = float(m.unit_to_phys(u0)[ig])
            if abs(got - gg) > 1e-9:
                raise SystemExit(f"REFUSING: widened mapping gives {got} at u={uu}, expected {gg}")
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


def used_seed_pairs() -> set:
    used = set()
    for fn in ("predictions/static_train_rows.csv", "predictions/static_test_rows.csv", "static_extension_design.csv"):
        df = pd.read_csv(HERE / fn)
        used |= set(zip(df["random_seed"].astype(int), df["fleet_seed"].astype(int)))
    return used


def design(arm: str) -> list[dict]:
    """The one design both arms share; deterministic, and checked against the design file if it already exists."""
    from scipy.stats import qmc
    d = load_driver(arm)
    order = list(d.GP_PARAMS); ih = order.index(HOURS); ig = order.index(GRAD)
    used = used_seed_pairs()
    rng = np.random.default_rng(SEED_SEEDS)
    recs = []
    for role, seed, n in (("val", SEED_VAL, N_VAL), ("train", SEED_TRAIN, N_TRAIN)):
        U = qmc.Sobol(d=len(order), scramble=True, seed=seed).random(n)
        for k, u_raw in enumerate(U):
            u = u_raw.copy()
            u[ih] = snap_thirds(u_raw[ih])
            u[ig] = u_raw[ig] * NEW_REGION_U_MAX          # confined to the unobserved half: g in [1, 5)
            phys = d.unit_to_phys(u)
            if not (WIDE[0] <= phys[ig] < WIDE[0] + (WIDE[1] - WIDE[0]) * NEW_REGION_U_MAX):
                raise SystemExit(f"design point {k} has gradient {phys[ig]} outside the new region")
            while True:
                rs, fs = int(rng.integers(1000, 1_000_000)), int(rng.integers(1000, 1_000_000))
                if (rs, fs) not in used and rs != fs:
                    used.add((rs, fs)); break
            name = "g19_" + hashlib.sha256(json.dumps({"u": [round(float(x), 12) for x in u], "rs": rs, "fs": fs}).encode()).hexdigest()[:12]
            recs.append({"design_name": name, "role": role, "design_index": k, "random_seed": rs, "fleet_seed": fs,
                         "u": [float(x) for x in u], "u_raw": [float(x) for x in u_raw], "phys": [float(x) for x in phys]})
    return recs


def design_frame(recs: list[dict], order: list[str]) -> pd.DataFrame:
    return pd.DataFrame([{"design_name": r["design_name"], "role": r["role"], "design_index": r["design_index"], "random_seed": r["random_seed"], "fleet_seed": r["fleet_seed"],
                          **{"u_" + p: r["u"][i] for i, p in enumerate(order)}, **{"u_raw_" + p: r["u_raw"][i] for i, p in enumerate(order)},
                          **{p: r["phys"][i] for i, p in enumerate(order)}} for r in recs])


def one(rec: dict) -> dict:
    d = load_driver(rec["arm"])
    assert d.PRICE_MODEL == ARMS[rec["arm"]] and d.BASE_PARAMS.get("hourly_records_kept") == 0
    assert tuple(float(x) for x in d.GP_SPACE[GRAD]["bounds"]) == WIDE
    out_dir = Path(rec["out_dir"])      # carried in the task: a module global rebound in the parent is not seen by a spawned worker
    out_dir.mkdir(exist_ok=True)
    pj = out_dir / f"params_{rec['run_name']}.json"
    if pj.exists():
        return {"run_name": rec["run_name"], "skipped": True}
    t0 = time.time()
    res = d.run_sage(np.asarray(rec["phys"], float), rec["run_name"], rec["random_seed"], rec["fleet_seed"], out_dir)
    out = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in res.items() if not hasattr(v, "shape") or np.size(v) < 200}
    out.update({"arm": rec["arm"], "design_name": rec["design_name"], "role": rec["role"], "design_index": rec["design_index"], "u": rec["u"], "u_raw": rec["u_raw"], "phys": rec["phys"],
                "gp_params": list(d.GP_PARAMS), "gradient_box": list(WIDE), "gradient_u_mapping": "u = (g - 1) / 8", "new_region_u_max": NEW_REGION_U_MAX,
                "random_seed": rec["random_seed"], "fleet_seed": rec["fleet_seed"], "seconds": round(time.time() - t0, 1),
                "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable,
                "price_model": d.PRICE_MODEL, "hourly_records_kept": d.BASE_PARAMS.get("hourly_records_kept"),
                "notebook_sha256_16": sha16(CODES / "SAGE/SAGE.ipynb"), "params_sha256_16": sha16(CODES / "SAGE/sage_params.csv")})
    (out_dir / f"summary_{rec['run_name']}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return {"run_name": rec["run_name"], "skipped": False, "seconds": out["seconds"], "mean_lifespan": out.get("mean_lifespan"),
            "mean_revenue": out.get("mean_revenue"), "censor_frac": out.get("censor_frac"), "status": out.get("status")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=list(ARMS), required=True)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N coordinates (smoke)")
    ap.add_argument("--skip-gate", action="store_true", help="smoke only; never for the campaign")
    a = ap.parse_args()
    if a.skip_gate:
        out = HERE / f"gradient_1to9_smoke_{a.arm}"
    else:
        gate()
        out = HERE / f"gradient_1to9_{a.arm}_runs"
    out.mkdir(exist_ok=True)
    d = load_driver(a.arm)       # a driver refusal fails here, loudly, not inside a pool worker
    order = list(d.GP_PARAMS); ig = order.index(GRAD); ih = order.index(HOURS)
    recs = design(a.arm)
    frame = design_frame(recs, order)
    if DESIGN_CSV.exists():
        prev = pd.read_csv(DESIGN_CSV)
        if list(prev["design_name"]) != list(frame["design_name"]) or not np.allclose(prev[order].to_numpy(float), frame[order].to_numpy(float)):
            raise SystemExit(f"REFUSING: the regenerated design differs from {DESIGN_CSV.name}; the two arms must share one design")
    elif not a.skip_gate:
        frame.to_csv(DESIGN_CSV, index=False)
    if a.skip_gate:
        frame.to_csv(HERE / f"gradient_1to9_smoke_{a.arm}_design.csv", index=False)
    prefix = "" if a.arm == "static" else "evo_"
    for r in recs:
        r["arm"] = a.arm; r["out_dir"] = str(out); r["run_name"] = prefix + r["design_name"]
    if a.limit:
        recs = recs[:a.limit]
    todo = [r for r in recs if not (out / f"params_{r['run_name']}.json").exists()]
    shares = pd.Series([r["u"][ih] for r in recs]).value_counts().sort_index().to_dict()
    g = np.array([r["phys"][ig] for r in recs])
    print(time.strftime("%H:%M:%S") + f" gradient 1-to-9 {a.arm} arm: {len(recs)} coordinates ({N_VAL} val then {N_TRAIN} train), {len(todo)} to run, {a.workers} workers; "
          f"gradient {g.min():.4f} to {g.max():.4f} C (mean {g.mean():.4f}); hours shares (u) {shares}; price model {d.PRICE_MODEL}; box {GRAD} {WIDE}; live pair "
          + ", ".join(f"{k} {sha16(CODES / k)}" for k in EXPECTED_LIVE), flush=True)
    t0 = time.time(); done = 0; failed = 0
    with Pool(a.workers, maxtasksperchild=5) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            done += 1
            if r.get("skipped"):
                continue
            if r.get("status") == "FAILED" or r.get("mean_lifespan") is None:
                failed += 1
                print(time.strftime("%H:%M:%S") + f" [{done}/{len(todo)}] {r['run_name']} FAILED ({r.get('seconds')}s)", flush=True)
                continue
            print(time.strftime("%H:%M:%S") + f" [{done}/{len(todo)}] {r['run_name']} life {r['mean_lifespan']:.3f} y rev {r['mean_revenue']:.0f} cens {r['censor_frac']:.2f} ({r['seconds']:.0f}s)", flush=True)
    print(time.strftime("%H:%M:%S") + f" done {done} in {time.time() - t0:.0f} s this session ({failed} failed)", flush=True)
    return 0 if failed == 0 else 5


if __name__ == "__main__":
    sys.exit(main())
