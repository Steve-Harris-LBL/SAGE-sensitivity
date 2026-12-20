"""Check 1 of PROTOCOL_CHECKS.md: the reduced-input study under three predeclared permutations of the 600 training settings, nested
prefixes n in (100, 200, 300, 400, 500), k in (10, 8, 6, 4, 2), restricted mean service life and log mean revenue, both scenarios.
The campaign's fitting code unchanged (fit_gp6100.task_fit_all, strict rule, three starts, seed gc.SEED). The n = 600 point is the whole
block and is reused from cost_accuracy_20261005/reduced_inputs. Permutation i: numpy.random.default_rng(20261006 + i).permutation(600).

Run (from Codes):  PYTHONUTF8=1 nohup _env/gpcam_env/Scripts/python.exe -u "<this file>" [--workers 5] > "<this folder>/item1.log" 2>&1 &
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAMP = HERE.parents[1]
sys.path.insert(0, str(CAMP))
import numpy as np  # noqa: E402
import fit_gp6100 as fg  # noqa: E402

gc = fg.gc
OUT = HERE / "item1_repeated_designs"
FIRST = HERE.parent / "cost_accuracy_20261005" / "reduced_inputs"
REFIT = CAMP / "fits" / "first_block_refit_tight_20261003_171442"
PERMS = (1, 2, 3)
KS = (10, 8, 6, 4, 2)
NS = (100, 200, 300, 400, 500)
RESPS = ("rmst", "logR")
OPTS = {"ftol": 1e-12, "gtol": 1e-7, "maxiter": 1000}
STARTS = 3


def leading(arm: str, resp: str) -> list[str]:
    r = json.loads((REFIT / f"ranks_marcus_{arm}_{resp}.json").read_text(encoding="utf-8"))["parameters"]
    return [p["name"] for p in sorted(r, key=lambda p: p["point_rank"])]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    (OUT / "models").mkdir(exist_ok=True)
    d, box, names, frames = fg.load_rows()
    perms = {i: np.random.default_rng(20261006 + i).permutation(600).tolist() for i in PERMS}
    (OUT / "PERMUTATIONS.json").write_text(json.dumps({"seed_rule": "numpy.random.default_rng(20261006 + i).permutation(600) on the training rows sorted by Sobol index", "permutations": perms}, indent=0), encoding="utf-8")
    jobs, meta = [], {}
    for arm in fg.ARMS:
        fr = frames[arm]
        tr_all = fr[(fr.role == "tr") & (fr["index"] < fg.FIRST_BLOCK_TRAIN)].sort_values("index").reset_index(drop=True)
        va = fr[fr.role == "val"].sort_values("index")
        assert len(tr_all) == 600 and len(va) == 60
        for resp in RESPS:
            skey, is_log, crit, vkey = fg.RESP[resp]
            order = leading(arm, resp)
            for i in PERMS:
                tr_p = tr_all.iloc[perms[i]]
                for k in KS:
                    cols = [f"x_{nm}" for nm in order[:k]]
                    for n in NS:
                        label = f"p{i}_{arm}_{resp}_k{k}_n{n}"
                        if (OUT / f"fit_{label}.json").exists():
                            continue
                        tr = tr_p.iloc[:n]
                        X, y = tr[cols].to_numpy(float), tr[resp].to_numpy(float)
                        Xh, yh = va[cols].to_numpy(float), va[resp].to_numpy(float)
                        v = tr[f"var_{resp}"].to_numpy(float) if vkey else None
                        vh = va[f"var_{resp}"].to_numpy(float) if vkey else None
                        jobs.append((is_log, "reduced_perm", X, y, Xh, yh, STARTS, gc.SEED, label, crit, 1e-6, v, vh, OPTS))
                        meta[label] = {"permutation": i, "arm": arm, "resp": resp, "k": k, "n": n, "inputs": order[:k], "rows_sobol_index": tr["index"].tolist()}
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" ITEM1 START: {len(jobs)} fits, {a.workers} workers", flush=True)
    with Pool(a.workers, initializer=gc.set_single_thread) as pool:
        for r in pool.imap_unordered(fg.task_fit_all, jobs, chunksize=1):
            label = r["label"]
            (OUT / "models" / f"{label}.pkl").write_bytes(r.pop("_pickle"))
            r["design"] = meta[label]
            (OUT / f"fit_{label}.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
            h = r["held"]
            print(time.strftime("%H:%M:%S") + f" {label:30s} loglik {r['objective_loglik']:10.3f} nit {r['kept_nit']:4d} rmse/sd {h['rmse_over_sd']:.3f} cov {h['picp95_predictive']:.3f} meets {h['meets']} noise {r['hyperparameters'][-1]:.3g} {r['seconds']:.0f}s", flush=True)
    # summary with the first study's Sobol order as design 0 and its n = 600 as the common endpoint
    fits = {p.stem[4:]: json.loads(p.read_text(encoding="utf-8")) for p in OUT.glob("fit_*.json")}
    first = {p.stem[4:]: json.loads(p.read_text(encoding="utf-8")) for p in FIRST.glob("fit_*.json")}
    summ: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "fits_here": len(fits), "note": "design 0 is the Sobol order of cost_accuracy_20261005; n = 600 is the whole block, fitted once there and shared", "curves": {}}
    for arm in fg.ARMS:
        for resp in RESPS:
            for k in KS:
                key = f"{arm}_{resp}_k{k}"
                designs = {}
                for i in (0,) + PERMS:
                    rows = []
                    for n in NS + (600,):
                        r = first.get(f"{key}_n{n}") if (i == 0 or n == 600) else fits.get(f"p{i}_{key}_n{n}")
                        if r:
                            rows.append({"n": n, "rmse_over_sd": r["held"]["rmse_over_sd"], "coverage": r["held"]["picp95_predictive"], "meets": r["held"]["meets"], "noise_constant": r["hyperparameters"][-1], "shared_600": n == 600})
                    designs[str(i)] = {"by_n": rows, "smallest_n_meeting_criteria": next((x["n"] for x in rows if x["meets"]), None)}
                ranges = {}
                for n in NS + (600,):
                    vals = [x["rmse_over_sd"] for dsg in designs.values() for x in dsg["by_n"] if x["n"] == n]
                    ranges[str(n)] = {"min": min(vals), "max": max(vals), "range": max(vals) - min(vals), "designs": len(vals)} if vals else None
                summ["curves"][key] = {"inputs": leading(arm, resp)[:k], "designs": designs, "rmse_over_sd_range_across_designs": ranges,
                                       "smallest_n_by_design": {i: dsg["smallest_n_meeting_criteria"] for i, dsg in designs.items()}}
    (OUT / "SUMMARY_repeated_designs.json").write_text(json.dumps(summ, indent=1) + "\n", encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " ITEM1 ENDED: " + json.dumps({k: v["smallest_n_by_design"] for k, v in summ["curves"].items()}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
