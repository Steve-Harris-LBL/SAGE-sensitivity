"""Check 3 of PROTOCOL_CHECKS.md: continue the saved optimizer starts of the strict refit's diagnostic models under the same objective,
data, kernel, noise treatment, bounds and tolerances, with one predeclared cap of 3,000 further iterations; then score the best end
point against the saved kept model. Original models and records are never written.

Run (from Codes):  PYTHONUTF8=1 nohup _env/gpcam_env/Scripts/python.exe -u "<this file>" > "<this folder>/item3.log" 2>&1 &
"""
from __future__ import annotations

import json
import os
import pickle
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
REFIT = CAMP / "fits" / "first_block_refit_tight_20261003_171442"
OUT = HERE / "item3_optimizer"
CAP = 3000                                   # the one predeclared cap of further iterations
TOL = {"ftol": 1e-12, "gtol": 1e-7}
JOBS = [("static", "frac_op", 0, "limit"), ("static", "frac_op", 1, "limit"), ("evolving", "logR", 0, "limit"), ("evolving", "logR", 2, "limit"),
        ("evolving", "frac_op", 0, "limit"), ("evolving", "frac_op", 1, "limit"), ("evolving", "frac_op", 2, "limit"),
        ("static", "logR", 1, "control"), ("static", "logRPSY", 1, "control"), ("evolving", "logRPSY", 2, "control")]


def continue_start(job: tuple) -> dict:
    from scipy.optimize import minimize
    gc.set_single_thread()
    arm, resp, k, kind = job
    rec = json.loads((REFIT / f"fit_{arm}_{resp}_final.json").read_text(encoding="utf-8"))
    att = rec["attempts"][k]
    with open(REFIT / "models" / f"{arm}_{resp}_final.pkl", "rb") as fh:
        g = pickle.load(fh)
    D = len(att["end"]) - 2
    b = gc.hp_bounds(D, rec["noise_floor"])
    h0 = np.clip(np.asarray(att["end"], float), b[:, 0], b[:, 1])
    f = lambda h: -float(g.log_likelihood(h))                              # noqa: E731
    jac = lambda h: np.asarray(g.neg_log_likelihood_gradient(h), float)   # noqa: E731
    ll0 = -f(h0)
    t0 = time.time()
    res = minimize(f, h0, jac=jac, method="L-BFGS-B", bounds=b, options={"maxiter": CAP, "ftol": TOL["ftol"], "gtol": TOL["gtol"]})
    gr = jac(res.x)
    lo_b, hi_b = b[:, 0], b[:, 1]
    at_lo = np.abs(res.x - lo_b) <= fg.BOUND_REL_TOL * np.abs(lo_b)
    at_hi = np.abs(res.x - hi_b) <= fg.BOUND_REL_TOL * np.abs(hi_b)
    pg = np.where((at_lo & (gr > 0)) | (at_hi & (gr < 0)), 0.0, gr)
    out = {"arm": arm, "resp": resp, "attempt": k, "kind": kind, "saved_end": att["end"], "saved_loglik": att["objective_loglik"], "saved_nit": att["nit"], "saved_message": att["message"],
           "saved_projected_gradient_max_abs": att["projected_gradient_max_abs"], "loglik_at_saved_end_recomputed": ll0, "end": res.x.tolist(), "loglik_after": float(-res.fun),
           "rise": float(-res.fun - ll0), "nit": int(res.nit), "nfev": int(res.nfev), "message": str(res.message), "status": int(res.status), "success": bool(res.success),
           "hit_cap": int(res.nit) >= CAP, "cap": CAP, "tolerances": TOL, "projected_gradient_max_abs_after": float(np.max(np.abs(pg))), "gradient_norm_after": float(np.linalg.norm(gr)),
           "at_bound_after": [int(i) for i in np.where(at_lo | at_hi)[0]], "seconds": round(time.time() - t0, 1)}
    (OUT / f"continuation_{arm}_{resp}_attempt{k}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    g.set_hyperparameters(np.asarray(res.x, float))
    (OUT / "models" / f"continued_{arm}_{resp}_attempt{k}.pkl").write_bytes(pickle.dumps(g))
    print(time.strftime("%H:%M:%S") + f" {arm}_{resp} attempt {k} ({kind}): nit {res.nit} rise {out['rise']:.6f} msg {str(res.message)[:50]} pg {out['projected_gradient_max_abs_after']:.3g} {out['seconds']:.0f}s", flush=True)
    return out


def score_models(conts: list[dict]) -> dict:
    """Best continued start per model against the saved kept model: holdout score, physical-range violations, effects and ranks."""
    d, box, names, frames = fg.load_rows()
    hours = names.index("num_discharge_hours")
    U = fg.population(names, hours)
    res = {}
    for arm, resp in sorted({(c["arm"], c["resp"]) for c in conts if c["kind"] == "limit"}):
        skey, is_log, crit, vkey = fg.RESP[resp]
        va = frames[arm][frames[arm].role == "val"].sort_values("index")
        Xh, yh = va[[f"x_{nm}" for nm in names]].to_numpy(float), va[resp].to_numpy(float)
        rec = json.loads((REFIT / f"fit_{arm}_{resp}_final.json").read_text(encoding="utf-8"))
        with open(REFIT / "models" / f"{arm}_{resp}_final.pkl", "rb") as fh:
            g0 = pickle.load(fh)
        cands = [c for c in conts if c["arm"] == arm and c["resp"] == resp]
        best = max(cands, key=lambda c: c["loglik_after"])
        with open(OUT / "models" / f"continued_{arm}_{resp}_attempt{best['attempt']}.pkl", "rb") as fh:
            g1 = pickle.load(fh)
        entry = {"saved_kept_attempt": rec["kept_attempt"], "saved_kept_loglik": rec["objective_loglik"], "best_continued_attempt": best["attempt"], "best_continued_loglik": best["loglik_after"],
                 "gain_over_saved_kept": best["loglik_after"] - rec["objective_loglik"], "continuations": [{k: c[k] for k in ("attempt", "kind", "nit", "hit_cap", "rise", "message", "projected_gradient_max_abs_after", "at_bound_after")} for c in cands]}
        for tag, g in (("saved", g0), ("continued", g1)):
            sc = gc.score(is_log, g, Xh, yh, crit, None)
            m, _ = gc.predict(g, Xh)
            if resp == "frac_op":
                viol = int(((m > 1) | (m < 0)).sum())
            else:
                viol = 0
            rk = fg.marcus_ranks(is_log, g, U, names, hours, resp)
            entry[tag] = {"holdout": {k: sc[k] for k in ("rmse_over_sd", "picp95_predictive", "meets")}, "holdout_posterior_means_outside_physical_range": viol,
                          "effects": {p["name"]: p["posterior_expected_absolute_effect"] for p in rk["parameters"]}, "point_ranks": {p["name"]: p["point_rank"] for p in rk["parameters"]},
                          "rank_intervals": {p["name"]: p["rank_interval"] for p in rk["parameters"]}, "hyperparameters": [float(x) for x in np.asarray(g.hyperparameters, float)]}
        entry["point_ranks_changed"] = [nm for nm in names if entry["saved"]["point_ranks"][nm] != entry["continued"]["point_ranks"][nm]]
        entry["largest_relative_effect_change"] = max(abs(entry["continued"]["effects"][nm] / entry["saved"]["effects"][nm] - 1) for nm in names)
        entry["holdout_result_unchanged"] = entry["saved"]["holdout"]["meets"] == entry["continued"]["holdout"]["meets"]
        res[f"{arm}_{resp}"] = entry
        print(time.strftime("%H:%M:%S") + f" scored {arm}_{resp}: gain {entry['gain_over_saved_kept']:.4f}, ranks changed {entry['point_ranks_changed']}, largest effect change {entry['largest_relative_effect_change']:.4f}, holdout {entry['saved']['holdout']['rmse_over_sd']:.4f} -> {entry['continued']['holdout']['rmse_over_sd']:.4f}", flush=True)
    return res


def main() -> int:
    OUT.mkdir(exist_ok=True)
    (OUT / "models").mkdir(exist_ok=True)
    todo = [j for j in JOBS if not (OUT / f"continuation_{j[0]}_{j[1]}_attempt{j[2]}.json").exists()]
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" ITEM3 START: {len(todo)} continuations of {len(JOBS)}, cap {CAP}, three workers", flush=True)
    with Pool(3, initializer=gc.set_single_thread) as pool:
        for _ in pool.imap_unordered(continue_start, todo, chunksize=1):
            pass
    conts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("continuation_*.json"))]
    limit = [c for c in conts if c["kind"] == "limit"]
    ctrl = [c for c in conts if c["kind"] == "control"]
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " ITEM3 OPTIMIZER EVIDENCE: " + json.dumps({f"{c['arm']}_{c['resp']}_a{c['attempt']}": {"nit": c["nit"], "hit_cap": c["hit_cap"], "rise": round(c["rise"], 6), "msg": c["message"][:40], "pg": c["projected_gradient_max_abs_after"]} for c in conts}), flush=True)
    scored = score_models(conts)
    P = {"P-OR-1": {"held": all(not c["hit_cap"] and "RELATIVE REDUCTION" in c["message"] for c in limit)}, "P-OR-2": {"held": all(c["rise"] < 1.0 for c in limit), "rises": {f"{c['arm']}_{c['resp']}_a{c['attempt']}": c["rise"] for c in limit}},
         "P-OR-3": {"held": all(not e["point_ranks_changed"] for e in scored.values()), "changed": {k: e["point_ranks_changed"] for k, e in scored.items()}},
         "P-OR-4": {"held": all(e["holdout_result_unchanged"] for e in scored.values())},
         "P-OR-5": {"held": all(c["nit"] <= 5 and abs(c["rise"]) < 1e-6 for c in ctrl), "controls": {f"{c['arm']}_{c['resp']}_a{c['attempt']}": [c["nit"], c["rise"]] for c in ctrl}}}
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "cap": CAP, "tolerances": TOL, "continuations": conts, "models": scored, "predictions": P}
    (OUT / "ITEM3_RESULT.json").write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " ITEM3 ENDED: " + json.dumps({k: v["held"] for k, v in P.items()}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
