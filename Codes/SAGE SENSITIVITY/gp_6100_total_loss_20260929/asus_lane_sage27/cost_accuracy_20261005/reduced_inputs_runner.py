"""Ticket 92, candidate 2 (fewer inputs for the emulator): refits of the restricted-mean-service-life and mean-revenue models on the k
leading inputs, on the first n training rows, scored on the 60 holdouts. Design and predictions in COST_ACCURACY_PLAN.md (written
first). Uses the campaign's own fitting code unchanged: fit_gp6100.task_fit_all (strict rule, three starts, seed gc.SEED), gpfit_common.

Run (from Codes):  PYTHONUTF8=1 nohup _env/gpcam_env/Scripts/python.exe -u "<this file>" [--workers 5] > "<this folder>/reduced_inputs.log" 2>&1 &
Writes reduced_inputs/fit_<arm>_<resp>_k<k>_n<n>.json, reduced_inputs/models/*.pkl and reduced_inputs/SUMMARY_reduced_inputs.json.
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
import fit_gp6100 as fg  # noqa: E402  (campaign code; imported only)

gc = fg.gc
OUT = HERE / "reduced_inputs"
REFIT = CAMP / "fits" / "first_block_refit_tight_20261003_171442"
KS = (10, 8, 6, 4, 2)
NS = (100, 200, 300, 400, 500, 600)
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
    jobs, meta = [], {}
    for arm in fg.ARMS:
        fr = frames[arm]
        tr_all = fr[(fr.role == "tr") & (fr["index"] < fg.FIRST_BLOCK_TRAIN)].sort_values("index")
        va = fr[fr.role == "val"].sort_values("index")
        assert len(tr_all) == 600 and len(va) == 60, (len(tr_all), len(va))
        for resp in RESPS:
            skey, is_log, crit, vkey = fg.RESP[resp]
            order = leading(arm, resp)
            for k in KS:
                cols = [f"x_{nm}" for nm in order[:k]]
                for n in NS:
                    tr = tr_all.iloc[:n]
                    label = f"{arm}_{resp}_k{k}_n{n}"
                    if (OUT / f"fit_{label}.json").exists():
                        continue
                    X, y = tr[cols].to_numpy(float), tr[resp].to_numpy(float)
                    Xh, yh = va[cols].to_numpy(float), va[resp].to_numpy(float)
                    v = tr[f"var_{resp}"].to_numpy(float) if vkey else None
                    vh = va[f"var_{resp}"].to_numpy(float) if vkey else None
                    jobs.append((arm, resp, k, n, (is_log, "reduced", X, y, Xh, yh, STARTS, gc.SEED, label, crit, 1e-6, v, vh, OPTS)))
                    meta[label] = {"arm": arm, "resp": resp, "k": k, "n": n, "inputs": order[:k]}
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" REDUCED INPUTS START: {len(jobs)} fits, {a.workers} workers; leading orders " +
          json.dumps({f"{arm}_{resp}": leading(arm, resp) for arm in fg.ARMS for resp in RESPS}), flush=True)
    with Pool(a.workers, initializer=gc.set_single_thread) as pool:
        for r in pool.imap_unordered(fg.task_fit_all, [j[4] for j in jobs], chunksize=1):
            label = r["label"]
            pk = r.pop("_pickle")
            (OUT / "models" / f"{label}.pkl").write_bytes(pk)
            r["design"] = meta[label]
            (OUT / f"fit_{label}.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
            h = r["held"]
            print(time.strftime("%H:%M:%S") + f" {label:28s} loglik {r['objective_loglik']:10.3f} nit {r['kept_nit']:4d} holdout rmse/sd {h['rmse_over_sd']:.3f} cov {h['picp95_predictive']:.3f} "
                  f"meets {h['meets']} noise {r['hyperparameters'][-1]:.3g} {r['seconds']:.0f}s", flush=True)
    # summary
    fits = {p.stem[4:]: json.loads(p.read_text(encoding="utf-8")) for p in OUT.glob("fit_*.json")}
    summ: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "fits": len(fits), "stopping": OPTS, "starts": STARTS, "ks": KS, "ns": NS, "curves": {}}
    for arm in fg.ARMS:
        for resp in RESPS:
            for k in KS:
                key = f"{arm}_{resp}_k{k}"
                rows = []
                for n in NS:
                    r = fits.get(f"{key}_n{n}")
                    if r:
                        rows.append({"n": n, "rmse_over_sd": r["held"]["rmse_over_sd"], "coverage": r["held"]["picp95_predictive"], "meets": r["held"]["meets"],
                                     "noise_constant": r["hyperparameters"][-1], "noise_at_upper_bound": abs(r["hyperparameters"][-1] - 1.0) <= 1e-3,
                                     "kept_nit": r["kept_nit"], "hit_limit": r["optimizer_diagnostics"]["any_start_hit_iteration_limit"], "seconds": r["seconds"]})
                summ["curves"][key] = {"inputs": leading(arm, resp)[:k], "by_n": rows, "smallest_n_meeting_criteria": next((x["n"] for x in rows if x["meets"]), None),
                                       "rmse_over_sd_at_600": next((x["rmse_over_sd"] for x in rows if x["n"] == 600), None)}
    (OUT / "SUMMARY_reduced_inputs.json").write_text(json.dumps(summ, indent=1) + "\n", encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " REDUCED INPUTS ENDED: " + json.dumps({k: {"smallest_n": v["smallest_n_meeting_criteria"], "rmse_600": v["rmse_over_sd_at_600"]} for k, v in summ["curves"].items()}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
