# -*- coding: utf-8 -*-
"""Fit the GP surrogates of the 6,100 kWh campaign, score them on the holdouts, apply the registered expansion rule, estimate effects.

Written by Sage 25 (the Asus lane) on STEVE_ASUS, 2026-09-30, for PLAN.md "Fitting and the expansion rule" (registered before launch).
Protocol as the earlier stages of ticket 86, through the unchanged gp_replacement_20260923/gpfit_common.py: gpCAM's default stationary
anisotropic Matern 3/2, scipy L-BFGS-B on the model's own likelihood with every attempt recorded, held-out scoring with predictive
coverage, the population effect measures, joint-posterior draws. What is specific here:
  - inputs are the ten ruled coordinates mapped back to the unit cube (log coordinates in log space, duration by level 0, 0.5, 1);
  - responses are the declared ones of sens_driver_6100.py (RESP below), the three lifetime responses with ticket 93's treatment one
    (each run's measured sampling variance plus one learned constant) and, as in stage 5b, a comparison fit with one learned constant;
  - the registered expansion rule is evaluated on the static restricted-mean-life model (holdout RMSE over SD below 0.15 with
    predictive coverage in 0.85 to 0.99);
  - point ranks follow Marcus's rule through _ops/production_contract_20260929/gp_summary_contract.py: descending POSTERIOR EXPECTED
    absolute effect, computed from one joint posterior draw over every parameter's evaluation pairs, with matching rank intervals;
  - P-GP6100-5 to 7 are scored when the first block is complete.
An INTERIM run (fewer than 600 training rows in an arm) is a dry run of the code on the rows that have landed: it is labelled INTERIM,
never cited, and never decides the expansion. Every execution is archived whole under fits/<label>_<stamp>/ with its fitted models.

Run from Codes with the gpCAM environment:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE\\SAGE SENSITIVITY\\gp_6100_total_loss_20260929\\fit_gp6100.py" --workers 7 [--cv 5] [--responses rmst,logR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pickle
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
SENS = HERE.parent


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found above " + str(start))


CODES = find_root(HERE)
# gpfit_common.py computes its repository root as parents[2], which has pointed at SAGE/ since the companion folder moved under
# SAGE/SAGE SENSITIVITY/ (Sage 24's lesson of 2026-09-29); its starts() imports gp_training_policy from _ops, so the real _ops goes first.
sys.path.insert(0, str(CODES / "_ops"))
sys.path.insert(0, str(SENS / "_ops" / "production_contract_20260929"))
sys.path.insert(0, str(SENS / "gp_replacement_20260923"))
import gpfit_common as gc  # noqa: E402

gc.set_single_thread()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import gp_summary_contract as gsc  # noqa: E402

ARMS = ("static", "evolving")
FIRST_BLOCK_TRAIN = 600
N_POP = 8192
POP_SEED = 20260930
RANK_POINTS, RANK_DRAWS = 128, 200
# name: (summary key, modelled on the log scale, holdout criterion on RMSE/SD, per-run variance key for treatment one or None)
RESP = {
    "rmst": ("rmst_years", False, 0.15, "var_rmst_years"),
    "sd": ("sd_life_years", False, 0.25, "var_sd_life_years"),
    "p05": ("p05_life_years", False, 0.25, "var_p05_life_years"),
    "logR": ("mean_revenue_usd", True, 0.15, None),
    "frac_op": ("frac_operating_at_horizon", False, 0.25, None),
    "logRPSY": ("revenue_per_service_year_usd", True, 0.15, None),
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def value_to_unit(c: dict, v) -> float:
    if "levels" in c:
        return c["levels"].index(v) / (len(c["levels"]) - 1)
    lo, hi = c["bounds"]
    if c.get("log"):
        return (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return (v - lo) / (hi - lo)


def load_rows() -> tuple[dict, dict, list[str], dict]:
    d = json.loads((HERE / "DESIGN.json").read_text(encoding="utf-8"))
    box = json.loads((CODES / d["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    names = d["coordinate_order"]
    frames = {}
    for arm in ARMS:
        rows = []
        for p in d["points"]:
            f = HERE / f"runs_{arm}" / f"summary_{arm}_{p['name']}.json"
            if not f.exists():
                continue
            s = json.loads(f.read_text(encoding="utf-8"))
            r = {"name": p["name"], "role": p["role"], "index": p["index"], "run_name": s["run_name"]}
            r.update({f"x_{nm}": value_to_unit(box[nm], p["coordinates"][nm]) for nm in names})
            for key, (skey, is_log, _, vkey) in RESP.items():
                val = float(s["responses"][skey])
                r[key] = math.log(val) if is_log else val
                r[f"var_{key}"] = float(s["responses"][vkey]) if vkey else float("nan")
            r["p05_is_observed"] = bool(s["responses"]["p05_is_observed"])
            r["hold_steps"] = int(s["hold"]["actual_module_hold_steps"])
            rows.append(r)
        frames[arm] = pd.DataFrame(rows)
    return d, box, names, frames


BOUND_REL_TOL = 1e-3     # a hyperparameter within 0.1 percent of a bound counts as AT the bound (np.isclose's default missed 99.99 of 100)


def fit_one_opts(is_log: bool, X: np.ndarray, y: np.ndarray, n_starts: int, seed: int, label: str, noise_floor: float = 1e-6,
                 noise_v=None, opts: dict | None = None) -> dict:
    """gpfit_common.fit_one with an optional explicit stopping rule. opts None reproduces fit_one exactly (scipy tol = gc.TOL, which sets
    ftol and gtol, and maxiter gc.MAXITER); opts {"ftol", "gtol", "maxiter"} passes them to L-BFGS-B directly. Same model, bounds, starts
    and seed either way. Added 2026-10-03 after Sensitivity 10 showed that every start of the first-block fit stopped on the relative
    reduction of the objective under TOL = 1e-4 (FROM-DELL17-820). Records the stopping settings on every attempt."""
    from scipy.optimize import minimize
    D = X.shape[1]
    b = gc.hp_bounds(D, noise_floor)
    rng = np.random.default_rng(seed)
    g = gc.make_model(is_log, X, y, gc.starts(D, rng, 1)[0], noise_v)
    f = lambda h: -float(g.log_likelihood(h))                                # noqa: E731
    jac = lambda h: np.asarray(g.neg_log_likelihood_gradient(h), float)     # noqa: E731
    attempts, best = [], None
    for k, h0 in enumerate(gc.starts(D, rng, n_starts)):
        t0 = time.time()
        if opts is None:
            res = minimize(f, h0, jac=jac, method="L-BFGS-B", bounds=b, tol=gc.TOL, options={"maxiter": gc.MAXITER})
            stop = {"tol": gc.TOL, "maxiter": gc.MAXITER}
        else:
            res = minimize(f, h0, jac=jac, method="L-BFGS-B", bounds=b,
                           options={"maxiter": int(opts["maxiter"]), "ftol": float(opts["ftol"]), "gtol": float(opts["gtol"])})
            stop = {"ftol": float(opts["ftol"]), "gtol": float(opts["gtol"]), "maxiter": int(opts["maxiter"])}
        at = [i for i, (h, (lo, hi)) in enumerate(zip(res.x, b)) if abs(h - lo) <= BOUND_REL_TOL * abs(lo) or abs(h - hi) <= BOUND_REL_TOL * abs(hi)]
        # Diagnostics asked for in FROM-DELL17-821: a stopping message alone is not evidence of an adequate optimum. The gradient of the
        # negative log-likelihood at the end point, its projection on the box (a component at a bound that points out of the box is zeroed),
        # and each hyperparameter's relative distance to its nearer bound.
        gr = np.asarray(jac(res.x), float)
        lo_b, hi_b = b[:, 0], b[:, 1]
        at_lo = np.abs(res.x - lo_b) <= BOUND_REL_TOL * np.abs(lo_b)
        at_hi = np.abs(res.x - hi_b) <= BOUND_REL_TOL * np.abs(hi_b)
        pg = np.where((at_lo & (gr > 0)) | (at_hi & (gr < 0)), 0.0, gr)
        rel_dist = np.minimum(np.abs(res.x - lo_b) / np.abs(lo_b), np.abs(hi_b - res.x) / np.abs(hi_b))
        rec = {"attempt": k, "start": h0.tolist(), "end": res.x.tolist(), "objective_loglik": float(-res.fun), "success": bool(res.success),
               "stopping": stop, "status": int(res.status), "message": str(res.message), "nit": int(res.nit), "nfev": int(res.nfev),
               "njev": int(getattr(res, "njev", -1)), "seconds": round(time.time() - t0, 2), "at_bound": at, "at_bound_rel_tol": BOUND_REL_TOL,
               "hit_iteration_limit": int(res.nit) >= int(stop["maxiter"]), "gradient_norm": float(np.linalg.norm(gr)),
               "projected_gradient_max_abs": float(np.max(np.abs(pg))), "projected_gradient": pg.tolist(),
               "relative_distance_to_nearer_bound": rel_dist.tolist()}
        attempts.append(rec)
        if best is None or rec["objective_loglik"] > best["objective_loglik"]:
            best = rec
    g.set_hyperparameters(np.asarray(best["end"], float))
    lls = sorted((a["objective_loglik"] for a in attempts), reverse=True)
    diag = {"best_minus_second_start_loglik": (lls[0] - lls[1]) if len(lls) > 1 else None,
            "starts_within_1_loglik_of_best": int(sum(1 for v in lls if lls[0] - v <= 1.0)),
            "kept_projected_gradient_max_abs": best["projected_gradient_max_abs"], "kept_hit_iteration_limit": best["hit_iteration_limit"],
            "any_start_hit_iteration_limit": any(a["hit_iteration_limit"] for a in attempts),
            "note": "agreement of starts and a small projected gradient are evidence of a local optimum, not proof of the global one"}
    return {"label": label, "is_log": is_log, "n_rows": int(len(y)), "noise_floor": float(noise_floor), "kept_attempt": best["attempt"],
            "optimizer_diagnostics": diag,
            "hyperparameters": best["end"], "objective_loglik": best["objective_loglik"], "kept_success": best["success"],
            "kept_status": best["status"], "kept_message": best["message"], "kept_nit": best["nit"], "kept_at_bound": best["at_bound"],
            "stopping": best["stopping"], "attempts": attempts, "model": g,
            "noise_model": "measured per-row variance plus one learned constant" if noise_v is not None else "one learned constant",
            "per_row_noise_variance_rms": (float(np.sqrt(np.mean(np.asarray(noise_v, float) ** 2))) if noise_v is not None else None)}


def task_fit_all(args: tuple) -> dict:
    """gpfit_common.task_fit, except that EVERY fitted model is serialized, cross-validation folds included. task_fit pickles only kind
    'final', so the first-block fit of 2026-10-03 kept 18 model objects of 78 fits (Sensitivity 10's correction, FROM-DELL17-818); the
    repository rule is to save the fitted model from every sweep. Same arguments and record as task_fit."""
    import pickle
    is_log, kind, X, y, Xh, yh, n_starts, seed, label, criterion = args[:10]
    noise_floor = float(args[10]) if len(args) > 10 and args[10] is not None else 1e-6
    noise_v = args[11] if len(args) > 11 else None
    v_held = args[12] if len(args) > 12 else None
    opts = args[13] if len(args) > 13 else None
    t0 = time.time()
    r = fit_one_opts(is_log, X, y, n_starts, seed, label, noise_floor, noise_v, opts)
    g = r.pop("model")
    r["held"] = gc.score(is_log, g, Xh, yh, criterion, v_held) if Xh is not None else None
    if Xh is not None:
        m, sd = gc.predict(g, Xh)
        r["held_pred"] = {"m": m.tolist(), "s": sd.tolist(), "y": np.asarray(yh, float).tolist(),
                          "noise_var": float(np.asarray(g.hyperparameters, float)[X.shape[1] + 1]),
                          "v": (None if v_held is None else np.asarray(v_held, float).tolist())}
    r["kind"] = kind
    r["seconds"] = round(time.time() - t0, 1)
    r["_pickle"] = pickle.dumps(g)
    return r


def population(names: list[str], hours_index: int) -> np.ndarray:
    from scipy.stats import qmc
    U = qmc.Sobol(d=len(names), scramble=True, seed=POP_SEED).random(N_POP)
    U[:, hours_index] = np.minimum(np.floor(U[:, hours_index] * 3), 2) / 2.0     # the duration levels 2, 3, 4 h as 0, 0.5, 1
    return U


def marcus_ranks(is_log: bool, g, U: np.ndarray, names: list[str], hours_index: int, resp: str) -> dict:
    """Signed effects per (joint draw, point, parameter) from ONE joint posterior draw over every parameter's evaluation pairs, as
    gpfit_common.coherent_ranks builds them; absolute values averaged over the points; ranks by the posterior expectation of that
    absolute-effect statistic, intervals from its draws (gp_summary_contract.summarize_effect_draws)."""
    Us = U[:RANK_POINTS]
    blocks, dus = [], []
    for i in range(len(names)):
        A, B = Us.copy(), Us.copy()
        if i == hours_index:
            A[:, i], B[:, i] = 0.0, 1.0
            du = np.ones(len(Us))
        else:
            A[:, i] = np.clip(Us[:, i] - gc.H, 0, 1); B[:, i] = np.clip(Us[:, i] + gc.H, 0, 1); du = B[:, i] - A[:, i]
        blocks += [A, B]; dus.append(du)
    Z = gc.joint_draws(is_log, g, np.vstack(blocks), RANK_DRAWS, np.random.default_rng(gc.SEED + 13))
    n = len(Us)
    signed = np.empty((RANK_DRAWS, n, len(names)))
    for i in range(len(names)):
        a0 = 2 * i * n; b0 = a0 + n
        signed[:, :, i] = (Z[:, b0:b0 + n] - Z[:, a0:a0 + n]) / dus[i][None, :]
    stat = gsc.average_absolute_effect_draws(signed)
    defs = {nm: ("mean absolute contrast between 2 h and 4 h over the declared points" if i == hours_index else
                 "mean absolute central-difference derivative per full swept range (unit cube, h = 0.01), over the declared points")
            for i, nm in enumerate(names)}
    return gsc.summarize_effect_draws(stat, names, evaluation_id=f"sobol{POP_SEED}_first{RANK_POINTS}_duration_snapped",
                                      response_definition=f"{resp}: {'log of ' if is_log else ''}{RESP[resp][0]}, effects on the original scale, per full range",
                                      effect_definitions=defs, interval_mass=0.9)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--cv", type=int, default=0, help="k-fold cross-validation fits per response (0 = none)")
    ap.add_argument("--responses", default=",".join(RESP))
    ap.add_argument("--starts", type=int, default=gc.N_STARTS)
    ap.add_argument("--n-train-static", type=int, default=FIRST_BLOCK_TRAIN, help="training rows of the static arm (1200 after the registered expansion)")
    ap.add_argument("--n-train-evolving", type=int, default=FIRST_BLOCK_TRAIN, help="training rows of the evolving arm (1200 only if its expansion ran)")
    ap.add_argument("--ftol", type=float, default=None, help="explicit L-BFGS-B ftol (with --gtol and --maxiter); default: the registered rule, tol 1e-4")
    ap.add_argument("--gtol", type=float, default=None)
    ap.add_argument("--maxiter", type=int, default=None)
    ap.add_argument("--tag", default="", help="required with an explicit stopping rule: names a NEW archive folder beside the registered fit")
    a = ap.parse_args()
    explicit = [a.ftol, a.gtol, a.maxiter]
    if any(v is not None for v in explicit) and not all(v is not None for v in explicit):
        raise SystemExit("REFUSING: give --ftol, --gtol and --maxiter together, or none")
    opts = {"ftol": a.ftol, "gtol": a.gtol, "maxiter": a.maxiter} if a.ftol is not None else None
    tag = a.tag.strip()
    if opts is not None and not tag:
        raise SystemExit("REFUSING: a fit under a different stopping rule must carry --tag, so that it never lands under the registered name")
    if tag and not tag.replace("_", "").isalnum():
        raise SystemExit("REFUSING: --tag must be letters, digits and underscores")
    n_train = {"static": a.n_train_static, "evolving": a.n_train_evolving}
    if any(v not in (FIRST_BLOCK_TRAIN, 2 * FIRST_BLOCK_TRAIN) for v in n_train.values()):
        raise SystemExit("REFUSING: the registered design fits 600 or 1,200 training rows per arm")
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    resps = [r for r in a.responses.split(",") if r]
    if set(resps) - set(RESP):
        raise SystemExit(f"unknown responses {set(resps) - set(RESP)}")
    d, box, names, frames = load_rows()
    hours_index = names.index("num_discharge_hours")
    ranges = {nm: (tuple(box[nm]["bounds"]) if "bounds" in box[nm] else (box[nm]["levels"][0], box[nm]["levels"][-1])) for nm in names}
    xcols = [f"x_{nm}" for nm in names]
    tr = {arm: frames[arm][(frames[arm].role == "tr") & (frames[arm]["index"] < n_train[arm])] for arm in ARMS}
    va = {arm: frames[arm][frames[arm].role == "val"] for arm in ARMS}
    full = all(len(tr[arm]) == n_train[arm] and len(va[arm]) == d["n_holdout"] for arm in ARMS)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    expanded = n_train["static"] > FIRST_BLOCK_TRAIN or n_train["evolving"] > FIRST_BLOCK_TRAIN
    label = (f"expansion_s{n_train['static']}_e{n_train['evolving']}" if expanded else "first_block") if full else "INTERIM"
    if tag:
        label = f"{label}_{tag}"
    arch = HERE / "fits" / f"{label}_{stamp}"
    (arch / "models").mkdir(parents=True)
    log_f = (arch / "fit.log").open("a", encoding="utf-8")

    def log(msg: str) -> None:
        line = time.strftime("%H:%M:%S ") + msg
        print(line, flush=True); log_f.write(line + "\n"); log_f.flush()

    log(f"{label}: static {len(tr['static'])} train / {len(va['static'])} holdout; evolving {len(tr['evolving'])} / {len(va['evolving'])}; responses {resps}; "
        f"cv {a.cv}; starts {a.starts}; stopping {opts if opts else 'registered (tol 1e-4, maxiter 150)'}; design {sha(HERE / 'DESIGN.json')[:16]}"
        + ("" if full else " (INTERIM: a dry run, never cited, never decides the expansion)"))
    jobs = []
    for arm in ARMS:
        X, Xh = tr[arm][xcols].to_numpy(float), va[arm][xcols].to_numpy(float)
        if len(X) < 5 or len(Xh) < 2:
            log(f"{arm}: too few rows to fit; skipped")
            continue
        for resp in resps:
            key, is_log, crit, vkey = RESP[resp]
            y, yh = tr[arm][resp].to_numpy(float), va[arm][resp].to_numpy(float)
            v = tr[arm][f"var_{resp}"].to_numpy(float) if vkey else None
            vh = va[arm][f"var_{resp}"].to_numpy(float) if vkey else None
            jobs.append((arm, resp, "final", (is_log, "final", X, y, Xh, yh, a.starts, gc.SEED, f"{arm}_{resp}_final", crit, 1e-6, v, vh, opts)))
            if vkey:
                jobs.append((arm, resp, "final_onenoise", (is_log, "final", X, y, Xh, yh, a.starts, gc.SEED, f"{arm}_{resp}_final_onenoise", crit, 1e-6, None, vh, opts)))
            for k, (itr, ite) in enumerate(gc.folds(len(y), a.cv, gc.SEED + 1) if a.cv else []):
                jobs.append((arm, resp, f"cv{k}", (is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"{arm}_{resp}_cv{k}", crit, 1e-6,
                                                    (v[itr] if vkey else None), (v[ite] if vkey else None), opts)))
    log(f"{len(jobs)} fits on {a.workers} workers")
    results: dict = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        fut = {ex.submit(task_fit_all, j[3]): j[:3] for j in jobs}
        for f in as_completed(fut):
            arm, resp, kind = fut[f]
            r = f.result()
            if "_pickle" in r:
                (arch / "models" / f"{arm}_{resp}_{kind}.pkl").write_bytes(r.pop("_pickle"))
            results[(arm, resp, kind)] = r
            h = r.get("held") or {}
            log("  %-28s %4d rows loglik %10.3f success %-5s nit %3d holdout rmse/sd %.3f pred.cov %.3f %5.0fs" % (
                r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], h.get("rmse_over_sd", float("nan")),
                h.get("picp95_predictive", float("nan")), r["seconds"]))
    U = population(names, hours_index)
    summary: dict = {"label": label, "tag": tag or None, "stopping": opts or {"tol": gc.TOL, "maxiter": gc.MAXITER},
                     "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "full_first_block": full,
                     "design_sha256": sha(HERE / "DESIGN.json"), "rows": {arm: {"train": int(len(tr[arm])), "holdout": int(len(va[arm]))} for arm in ARMS},
                     "population": {"n": N_POP, "sobol_seed": POP_SEED, "duration_snapped": True}, "fits": {}, "effects": {}, "ranks": {}}
    for (arm, resp, kind), r in sorted(results.items()):
        summary["fits"][f"{arm}_{resp}_{kind}"] = {k: v for k, v in r.items() if k not in ("attempts", "held_pred")}
        (arch / f"fit_{arm}_{resp}_{kind}.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    for arm in ARMS:
        for resp in resps:
            p = arch / "models" / f"{arm}_{resp}_final.pkl"
            if not p.exists():
                continue
            g = pickle.loads(p.read_bytes())
            is_log = RESP[resp][1]
            eff = gc.effects(is_log, g, U, names, ranges, np.random.default_rng(gc.SEED + 7), discrete={hours_index: [0.0, 0.5, 1.0]}, log_index=None)
            for nm in names:
                if box[nm].get("log") and "derivative_per_unit" in eff["params"][nm]:
                    lo, hi = ranges[nm]; per = eff["params"][nm]["derivative_per_range"]
                    eff["params"][nm]["derivative_per_unit"] = {"mean_signed": per["mean_signed"] / math.log2(hi / lo), "p05": per["p05"] / math.log2(hi / lo),
                                                                "p95": per["p95"] / math.log2(hi / lo), "unit": f"per doubling of {nm}"}
            summary["effects"][f"{arm}_{resp}"] = {"ranking_posterior_mean_statistic": eff["ranking"]}
            (arch / f"effects_{arm}_{resp}.json").write_text(json.dumps(eff, indent=1, default=str), encoding="utf-8")
            rk = marcus_ranks(is_log, g, U, names, hours_index, resp)
            summary["ranks"][f"{arm}_{resp}"] = [(q["name"], q["posterior_expected_absolute_effect"], q["point_rank"], q["rank_interval"]) for q in rk["parameters"]]
            (arch / f"ranks_marcus_{arm}_{resp}.json").write_text(json.dumps(rk, indent=1), encoding="utf-8")
            log(f"effects and ranks: {arm} {resp}")
    st = results.get(("static", "rmst", "final"))
    if st and st.get("held"):
        h = st["held"]
        summary["expansion_rule"] = {"static_rmst_rmse_over_sd": h["rmse_over_sd"], "static_rmst_predictive_coverage": h["picp95_predictive"],
                                     "criterion": "RMSE/SD < 0.15 and predictive coverage in 0.85 to 0.99", "meets": h["meets"],
                                     "decision": ("INTERIM: no decision" if not full else
                                                  "REFIT beside the registered fit: reported, decides nothing; the registered decision stands" if tag else
                                                  (("reported as meeting at 1,200" if h["meets"] else "reported as FAILING at 1,200; no third block without a new ruling")
                                                   if expanded else
                                                   ("design complete at 600" if h["meets"] else "run static training points 600 to 1,199 (--arms static --n-train 1200)")))}
        ev = results.get(("evolving", "rmst", "final"))
        if ev and ev.get("held"):
            summary["expansion_rule"]["evolving_rmst_meets"] = ev["held"]["meets"]
    if full and not expanded and not tag and "rmst" in resps:
        rk = {arm: {q[0]: q for q in summary["ranks"].get(f"{arm}_rmst", [])} for arm in ARMS}
        summary["predictions"] = {
            "P-GP6100-5": {"statement": "the static restricted-mean-life model does NOT meet the expansion criterion at 600",
                           "meets": summary["expansion_rule"]["meets"], "held": not summary["expansion_rule"]["meets"]},
            "P-GP6100-6": {"statement": "in both arms calendar_loss_scale has the largest posterior expected absolute effect on restricted mean life and container temperature is among the three largest",
                           "ranks": {arm: {k: rk[arm][k][2] for k in ("calendar_loss_scale", "container_baseline") if k in rk[arm]} for arm in ARMS},
                           "held": all(rk[arm].get("calendar_loss_scale", (0, 0, 99))[2] == 1 and rk[arm].get("container_baseline", (0, 0, 99))[2] <= 3 for arm in ARMS)},
            "P-GP6100-7": {"statement": "the price ratio's posterior expected absolute effect on restricted mean life is larger in the static arm than in the evolving arm",
                           "static": rk["static"].get("degradation_price_ratio", (0, None))[1], "evolving": rk["evolving"].get("degradation_price_ratio", (0, None))[1]},
        }
        p7 = summary["predictions"]["P-GP6100-7"]
        p7["held"] = (p7["static"] is not None and p7["evolving"] is not None and p7["static"] > p7["evolving"])
    (arch / "SUMMARY.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    log(f"written {arch.relative_to(HERE)}/SUMMARY.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
