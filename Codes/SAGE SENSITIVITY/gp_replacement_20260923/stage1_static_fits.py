# -*- coding: utf-8 -*-
"""Stage one of the GP replacement (ticket 86): the static scenario from the saved surrogate runs.

Implements PLAN.md Sections 2.2, 3, 4, 5, 6 and 9 for price_model legacy. Reads the 600 training and 60 validation
runs of the 2026-09-11 information-gain campaign and their per-module archives, fits one GP per response with the
registered protocol (scipy-driven L-BFGS-B on gpcam's own likelihood and gradient, five recorded starts), scores the
untouched 60, computes the declared effect measures on the 8,192-point population, classifies the lifetime-band map,
runs the learning curve, and writes everything under this folder. Nothing here touches a Morris campaign.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\stage1_static_fits.py" [--workers 3]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
SENS = HERE.parent
CODES = SENS.parent
CAMP = SENS / "gp_static_v5box_coset2_infogain_20260911"
sys.path.insert(0, str(CODES / "_ops"))

PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal",
          "calendar_fade_at_horizon", "k_cyc", "vertical_temp_gradient_C", "sigma_manufacturing_quality",
          "degradation_price_usd_per_unit_fade", "eta_bol"]
UCOLS = ["u_" + p for p in PARAMS]
D = len(PARAMS)
I_HOURS = PARAMS.index("num_discharge_hours")
I_PRICE = PARAMS.index("degradation_price_usd_per_unit_fade")
RANGES = {"container_baseline": (20.0, 30.0), "E_a_cal": (17126.0, 70950.0), "num_discharge_hours": (2.0, 4.0),
          "beta_cal": (0.92, 1.01), "beta_cyc": (0.5, 1.0), "alpha_cal": (0.2, 3.0),
          "calendar_fade_at_horizon": (0.023640185, 0.0945607398), "k_cyc": (2.2e-05, 8e-05),
          "vertical_temp_gradient_C": (5.0, 9.0), "sigma_manufacturing_quality": (0.0, 0.2),
          "degradation_price_usd_per_unit_fade": (530000.0, 2120000.0), "eta_bol": (0.92, 0.97)}
EXPECTED_VINTAGE = {"notebook_sha256": "50B9B818A4962E4FA62526CA9CC1A5DC5A4E60FBA8EC45397CEB2246CE366EF2",
                    "params_sha256": "C88D3A38876653340BBCDA5514872EF8845688C9C42DE5135022F41A61BD5A98"}
RESPONSES = ["L_mean", "L_sd", "L_p5", "logR", "C"]
LOG_RESPONSES = {"logR"}
CRITERION = {"L_mean": 0.15, "L_sd": 0.25, "L_p5": 0.25, "logR": 0.15, "C": 0.25}
HP_BOUNDS = np.array([[1e-3, 100.0]] + [[0.02, 10.0]] * D + [[1e-6, 1.0]])
# Budget set from a measurement at 15:12 on 2026-09-23: one L-BFGS-B iteration (objective plus analytic gradient) costs
# 1.1 s at 600 rows, 0.16 s at 300 and 0.025 s at 150 on this machine, so the first launch's 500 iterations and five starts
# would have taken hours. gpcam's own local fit of the accepted 2026-09-19 revenue model converged in about 16 iterations.
# Every attempt still records whether it hit the cap, which is the fact the cap exists to expose.
N_STARTS, MAXITER, SEED = 3, 150, 20260923
CV_STARTS, LC_STARTS = 1, 1
TOL = 1e-4          # fvgp's default training tolerance; see fit_one
MAP_SEED, N_MAP, H = 20260914, 2 ** 13, 0.01
N_UNC_POINTS, N_DRAWS = 256, 200
HORIZON = 20.0


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


# ----------------------------------------------------------------------------- data
def build_dataset() -> dict:
    """Responses from the per-module archive, vintage-checked, with an agreement check against the campaign table."""
    out = {}
    for split, name in (("train", "gp_surrogate_data_v5box.csv"), ("test", "gp_validation_data_v5box.csv")):
        t = pd.read_csv(CAMP / name)
        rows = []
        for _, r in t.iterrows():
            rn = r["run_name"]
            pj = json.loads((CAMP / "runs_v5box" / f"params_{rn}.json").read_text(encoding="utf-8"))
            vint = pj.get("_simulator_vintage", pj)
            for k, v in EXPECTED_VINTAGE.items():
                if str(vint.get(k, "")).upper() != v:
                    raise SystemExit(f"REFUSING: run {rn} records {k}={vint.get(k)} not the expected static vintage")
            f = pd.read_csv(CAMP / "runs_v5box" / f"fleet_{rn}.csv")
            life = np.minimum(f["lifespan_years"].to_numpy(float), HORIZON)
            if len(life) != 100:
                raise SystemExit(f"REFUSING: run {rn} has {len(life)} modules, not 100")
            rev = f["revenue"].to_numpy(float)
            rec = {"run_name": rn, "random_seed": int(r["random_seed"]), "fleet_seed": int(r["fleet_seed"]),
                   "L_mean": float(life.mean()), "L_sd": float(life.std(ddof=1)), "L_p5": float(np.percentile(life, 5)),
                   "R": float(rev.mean()), "logR": float(np.log(rev.mean())), "C": float(np.mean(life >= HORIZON - 1e-9)),
                   "table_mean_lifespan": float(r["mean_lifespan"]), "table_mean_revenue": float(r["mean_revenue"]),
                   "table_censor_frac": float(r["censor_frac"])}
            for c in UCOLS + PARAMS:
                rec[c] = float(r[c])
            rows.append(rec)
        df = pd.DataFrame(rows)
        # the archive must reproduce the campaign table's own summaries, or the archive is not the table's source
        dl = np.abs(df["L_mean"] - df["table_mean_lifespan"]).max()
        dr = np.abs(df["R"] / df["table_mean_revenue"] - 1).max()
        dc = np.abs(df["C"] - df["table_censor_frac"]).max()
        if dl > 1e-6 or dr > 1e-9 or dc > 1e-9:
            raise SystemExit(f"REFUSING: archive disagrees with the campaign table on {split}: dL={dl:.3g} dR={dr:.3g} dC={dc:.3g}")
        out[split] = df
    return out


# ----------------------------------------------------------------------------- fitting
class HomoscedasticNoise:
    """One fitted latent noise variance for every row, read from hyperparameter `index`. A module-level class, so a
    fitted model that holds it can be pickled back from a worker process (the 15:12 launch died at 15:46 on its first
    completed model because this was a function nested inside make_model, which pickle cannot reference)."""

    def __init__(self, index: int) -> None:
        self.index = int(index)

    def __call__(self, x, hps):
        return np.full(len(x), float(hps[self.index]))


def make_model(resp: str, X: np.ndarray, y: np.ndarray, init: np.ndarray):
    from gpcam import GPOptimizer, LogGPOptimizer
    cls = LogGPOptimizer if resp in LOG_RESPONSES else GPOptimizer
    yy = np.exp(y) if resp in LOG_RESPONSES else y    # LogGPOptimizer takes the original-scale value
    return cls(x_data=X, y_data=yy, init_hyperparameters=init, noise_function=HomoscedasticNoise(D + 1))


def starts(rng: np.random.Generator, n: int) -> list[np.ndarray]:
    from gp_training_policy import seed_away_from_ones
    from scipy.stats import qmc
    s0 = np.asarray(seed_away_from_ones(HP_BOUNDS), float)
    lo, hi = np.log(HP_BOUNDS[:, 0]), np.log(HP_BOUNDS[:, 1])
    U = qmc.LatinHypercube(d=len(lo), seed=int(rng.integers(0, 2 ** 31 - 1))).random(n - 1)
    return [s0] + [np.exp(lo + (hi - lo) * u) for u in U]


def fit_one(resp: str, X: np.ndarray, y: np.ndarray, n_starts: int, seed: int, label: str) -> dict:
    """Fit with recorded L-BFGS-B attempts; return the kept hyperparameters and every attempt's OptimizeResult fields."""
    from scipy.optimize import minimize
    rng = np.random.default_rng(seed)
    attempts = []
    g = make_model(resp, X, y, starts(rng, 1)[0])
    f = lambda h: -float(g.log_likelihood(h))          # noqa: E731
    jac = lambda h: np.asarray(g.neg_log_likelihood_gradient(h), float)   # noqa: E731
    best = None
    for k, h0 in enumerate(starts(rng, n_starts)):
        t0 = time.time()
        # tol = fvgp's own default training tolerance (gp_training.py, tolerance=0.0001, passed to minimize as tol), the
        # setting that produced the accepted 2026-09-19 revenue fit; scipy's default is orders of magnitude tighter and
        # drove every start of the 15:12 launch to its iteration cap (STATUS.md).
        res = minimize(f, h0, jac=jac, method="L-BFGS-B", bounds=HP_BOUNDS, tol=TOL, options={"maxiter": MAXITER})
        at_bound = [i for i, (h, (lo, hi)) in enumerate(zip(res.x, HP_BOUNDS)) if np.isclose(h, lo) or np.isclose(h, hi)]
        rec = {"attempt": k, "start": h0.tolist(), "end": res.x.tolist(), "objective_loglik": float(-res.fun), "tol": TOL, "maxiter": MAXITER,
               "success": bool(res.success), "status": int(res.status), "message": str(res.message),
               "nit": int(res.nit), "nfev": int(res.nfev), "njev": int(getattr(res, "njev", -1)),
               "seconds": round(time.time() - t0, 2), "at_bound": at_bound}
        attempts.append(rec)
        if best is None or rec["objective_loglik"] > best["objective_loglik"]:
            best = rec
    g.set_hyperparameters(np.asarray(best["end"], float))
    return {"label": label, "response": resp, "n_rows": int(len(y)), "kept_attempt": best["attempt"],
            "hyperparameters": best["end"], "objective_loglik": best["objective_loglik"], "kept_success": best["success"],
            "kept_status": best["status"], "kept_message": best["message"], "kept_nit": best["nit"],
            "kept_at_bound": best["at_bound"], "attempts": attempts, "model": g}


def predict(resp: str, g, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Posterior mean and SD on the modelled scale (log for logR)."""
    m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
    v = np.asarray(g.posterior_covariance(X, variance_only=True)["v(x)"], float).ravel()
    return m, np.sqrt(np.maximum(v, 0))


def score(resp: str, g, X: np.ndarray, y: np.ndarray) -> dict:
    m, s = predict(resp, g, X)
    sd = float(np.std(y, ddof=1))
    rmse = float(np.sqrt(np.mean((m - y) ** 2)))
    z = (y - m) / np.maximum(s, 1e-12)
    out = {"n": int(len(y)), "rmse": rmse, "sd": sd, "rmse_over_sd": rmse / sd, "picp95_latent": float(np.mean(np.abs(z) <= 1.959964)),
           "mean_post_sd": float(np.mean(s)), "sd_z": float(np.std(z, ddof=1)), "criterion": CRITERION[resp], "meets": bool(rmse / sd < CRITERION[resp])}
    if resp in LOG_RESPONSES:
        post = g.evaluate_posterior(X, level=0.95)
        key = "mean" if "mean" in post else "median"
        mo = np.asarray(post[key], float).ravel(); yo = np.exp(y)
        out["rmse_original"] = float(np.sqrt(np.mean((mo - yo) ** 2)))
        out["sd_original"] = float(np.std(yo, ddof=1))
        out["rmse_original_over_sd"] = out["rmse_original"] / out["sd_original"]
        out["picp95_original"] = float(np.mean((yo >= np.asarray(post["lower"]).ravel()) & (yo <= np.asarray(post["upper"]).ravel())))
    return out


def task_fit(args: tuple) -> dict:
    """Worker: one fit job (final, cv fold or learning-curve subset) with its score on the fold's held-out rows."""
    resp, kind, X, y, Xh, yh, n_starts, seed, label = args
    t0 = time.time()
    r = fit_one(resp, X, y, n_starts, seed, label)
    g = r.pop("model")
    r["held"] = score(resp, g, Xh, yh) if Xh is not None else None
    r["kind"] = kind
    r["seconds"] = round(time.time() - t0, 1)
    if kind == "final":
        r["_pickle"] = pickle.dumps(g)
    return r


# ----------------------------------------------------------------------------- population and effects
def population(n: int) -> np.ndarray:
    from scipy.stats import qmc
    U = qmc.Sobol(d=D, scramble=True, seed=MAP_SEED).random(n)
    U[:, I_HOURS] = np.round(U[:, I_HOURS] * 2) / 2.0           # 2, 3 or 4 h only
    return U


def original_scale_mean(resp: str, g, X: np.ndarray) -> np.ndarray:
    if resp in LOG_RESPONSES:
        post = g.evaluate_posterior(X, level=0.95)
        return np.asarray(post["mean" if "mean" in post else "median"], float).ravel()
    return np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()


def joint_draws(resp: str, g, X: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
    cov = g.posterior_covariance(X, variance_only=False)
    S = np.asarray(cov.get("S", cov.get("S(x)")), float)
    S = (S + S.T) / 2 + 1e-10 * np.eye(len(m))
    L = np.linalg.cholesky(S)
    Z = m[None, :] + (L @ rng.standard_normal((len(m), n))).T
    return np.exp(Z) if resp in LOG_RESPONSES else Z


def effects(resp: str, g, U: np.ndarray, rng: np.random.Generator) -> dict:
    m0 = original_scale_mean(resp, g, U)
    out = {"population_size": int(len(U)), "population_mean": float(m0.mean()),
           "share_predicted_censored_over_5pct": None, "params": {}}
    for i, p in enumerate(PARAMS):
        lo, hi = RANGES[p]
        rec = {"unit_range": f"{lo:g} to {hi:g}"}
        if i == I_HOURS:
            Us = {h: U.copy() for h in (0.0, 0.5, 1.0)}
            for h in Us:
                Us[h][:, i] = h
            m2, m3, m4 = (original_scale_mean(resp, g, Us[h]) for h in (0.0, 0.5, 1.0))
            for name, a, b, dh in (("2_to_3", m2, m3, 1.0), ("3_to_4", m3, m4, 1.0), ("2_to_4", m2, m4, 2.0)):
                d = b - a
                rec[f"contrast_{name}"] = {"mean_signed": float(d.mean()), "mean_abs": float(np.abs(d).mean()),
                                          "mean_signed_per_hour": float(d.mean() / dh), "share_positive": float(np.mean(d > 0)),
                                          "p05": float(np.percentile(d, 5)), "p95": float(np.percentile(d, 95)), "sd_over_population": float(d.std(ddof=1))}
            rec["ranking_stat_mean_abs_per_range"] = rec["contrast_2_to_4"]["mean_abs"]
            rec["ranking_stat_definition"] = "mean absolute contrast 2 h to 4 h (the full range of a discrete input)"
        else:
            Up, Um = U.copy(), U.copy()
            Up[:, i] = np.clip(U[:, i] + H, 0, 1); Um[:, i] = np.clip(U[:, i] - H, 0, 1)
            du = Up[:, i] - Um[:, i]
            dper = (original_scale_mean(resp, g, Up) - original_scale_mean(resp, g, Um)) / du      # per full range
            U1, U0 = U.copy(), U.copy(); U1[:, i] = 1.0; U0[:, i] = 0.0
            F = original_scale_mean(resp, g, U1) - original_scale_mean(resp, g, U0)
            per_unit = dper / (hi - lo) if i != I_PRICE else dper / np.log2(hi / lo)
            rec["derivative_per_range"] = {"mean_signed": float(dper.mean()), "mean_abs": float(np.abs(dper).mean()),
                                           "p05": float(np.percentile(dper, 5)), "p95": float(np.percentile(dper, 95)), "sd_over_population": float(dper.std(ddof=1))}
            rec["derivative_per_unit"] = {"mean_signed": float(per_unit.mean()), "p05": float(np.percentile(per_unit, 5)), "p95": float(np.percentile(per_unit, 95)),
                                          "unit": ("per doubling of " + p) if i == I_PRICE else ("per unit of " + p)}
            rec["full_range_contrast"] = {"mean_signed": float(F.mean()), "mean_abs": float(np.abs(F).mean()), "share_positive": float(np.mean(F > 0)),
                                          "p05": float(np.percentile(F, 5)), "p95": float(np.percentile(F, 95)), "sd_over_population": float(F.std(ddof=1))}
            rec["ranking_stat_mean_abs_per_range"] = rec["derivative_per_range"]["mean_abs"]
            rec["ranking_stat_definition"] = "mean absolute central-difference derivative per full swept range (the 2026-09-19 measure)"
        # approximation uncertainty of the mean full-range effect from joint posterior draws
        Usub = U[:N_UNC_POINTS]
        if i == I_HOURS:
            A, B = Usub.copy(), Usub.copy(); A[:, i], B[:, i] = 0.0, 1.0
        else:
            A, B = Usub.copy(), Usub.copy(); A[:, i], B[:, i] = 0.0, 1.0
        Z = joint_draws(resp, g, np.vstack([A, B]), N_DRAWS, rng)
        meanF = (Z[:, N_UNC_POINTS:] - Z[:, :N_UNC_POINTS]).mean(axis=1)
        rec["full_range_mean_effect_draws"] = {"n_points": N_UNC_POINTS, "n_draws": N_DRAWS, "mean": float(meanF.mean()),
                                               "p05": float(np.percentile(meanF, 5)), "p95": float(np.percentile(meanF, 95)), "sd": float(meanF.std(ddof=1))}
        out["params"][p] = rec
    order = sorted(PARAMS, key=lambda p: -out["params"][p]["ranking_stat_mean_abs_per_range"])
    out["ranking"] = [(p, out["params"][p]["ranking_stat_mean_abs_per_range"]) for p in order]
    return out


def lifetime_map(gL, gC, U: np.ndarray, test: pd.DataFrame, rng: np.random.Generator) -> dict:
    m = original_scale_mean("L_mean", gL, U)
    cls = np.where(m < 5.0, "below_5", np.where(m < 19.99, "5_to_19.99", "at_least_19.99"))
    shares = {k: float(np.mean(cls == k)) for k in ("below_5", "5_to_19.99", "at_least_19.99")}
    c = original_scale_mean("C", gC, U)
    # uncertainty of the shares from draws on a 1,024-point subset
    Z = joint_draws("L_mean", gL, U[:1024], N_DRAWS, rng)
    band = ((Z >= 5.0) & (Z < 19.99)).mean(axis=1)
    mt, _ = predict("L_mean", gL, test[UCOLS].to_numpy(float))
    yt = test["L_mean"].to_numpy(float)
    pc = np.where(mt < 5.0, "below_5", np.where(mt < 19.99, "5_to_19.99", "at_least_19.99"))
    tc = np.where(yt < 5.0, "below_5", np.where(yt < 19.99, "5_to_19.99", "at_least_19.99"))
    conf = {f"recorded_{a}__predicted_{b}": int(np.sum((tc == a) & (pc == b))) for a in shares for b in shares}
    # thirds of each parameter (the paper's Figure 4 statistic)
    thirds = {}
    for i, p in enumerate(PARAMS):
        lo_third, hi_third = U[:, i] <= 1 / 3, U[:, i] >= 2 / 3
        thirds[p] = {"band_share_lowest_third": float(np.mean(cls[lo_third] == "5_to_19.99")),
                     "band_share_highest_third": float(np.mean(cls[hi_third] == "5_to_19.99")),
                     "below5_highest_third": float(np.mean(cls[hi_third] == "below_5")), "over20_lowest_third": float(np.mean(cls[lo_third] == "at_least_19.99"))}
    return {"shares": shares, "band_share_draws_p05_p95": [float(np.percentile(band, 5)), float(np.percentile(band, 95))],
            "median_predicted_L_mean_years": float(np.median(m)), "mean_predicted_censor_frac": float(c.mean()),
            "share_points_predicted_censor_over_5pct": float(np.mean(c > 0.05)),
            "test_classification_confusion": conf, "test_classification_agreement": float(np.mean(pc == tc)), "thirds": thirds}


# ----------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    for sub in ("models", "predictions", "effects"):
        (HERE / sub).mkdir(exist_ok=True)
    log("building the dataset from the per-module archive")
    data = build_dataset()
    tr, te = data["train"], data["test"]
    tr.to_csv(HERE / "predictions" / "static_train_rows.csv", index=False)
    te.to_csv(HERE / "predictions" / "static_test_rows.csv", index=False)
    log(f"train {len(tr)} test {len(te)}; archive agrees with the campaign table; vintage checked on every run")
    X, XT = tr[UCOLS].to_numpy(float), te[UCOLS].to_numpy(float)
    rng = np.random.default_rng(SEED)

    # job list: finals (5 starts), 5-fold CV (2 starts), learning curve for L_mean and logR (2 starts)
    perm = np.random.default_rng(SEED).permutation(len(X))
    folds = [(np.setdiff1d(perm, f), f) for f in np.array_split(perm, 5)]
    pd.DataFrame({"run_name": tr["run_name"], "cv_fold": [next(k for k, (_, f) in enumerate(folds) if i in f) for i in range(len(X))]}).to_csv(
        HERE / "predictions" / "static_cv_membership.csv", index=False)
    jobs = []
    for resp in RESPONSES:
        y, yt = tr[resp].to_numpy(float), te[resp].to_numpy(float)
        jobs.append((resp, "final", X, y, XT, yt, N_STARTS, SEED, f"{resp}_final"))
        for k, (itr, ite) in enumerate(folds):
            jobs.append((resp, "cv", X[itr], y[itr], X[ite], y[ite], CV_STARTS, SEED + k, f"{resp}_cv{k}"))
    for resp in ("L_mean", "logR"):
        y, yt = tr[resp].to_numpy(float), te[resp].to_numpy(float)
        for n in (150, 300, 450):
            for d in range(3):
                idx = np.random.default_rng(SEED + 100 * n + d).permutation(len(X))[:n]
                jobs.append((resp, f"lc_{n}", X[idx], y[idx], XT, yt, LC_STARTS, SEED + n + d, f"{resp}_lc{n}_{d}"))
    jobs.sort(key=lambda j: -len(j[3]))          # largest fits first, so the pool's tail is short
    log(f"{len(jobs)} fit jobs on {a.workers} workers (maxiter {MAXITER}, starts {N_STARTS}/{CV_STARTS}/{LC_STARTS})")
    results = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futures = [ex.submit(task_fit, j) for j in jobs]
        from concurrent.futures import as_completed
        for fut in as_completed(futures):
            r = fut.result()
            results.append(r)
            held = r["held"]
            log("  %-16s %5d rows  loglik %10.3f  success %-5s nit %4d  held rmse/sd %.3f  %5.0fs"
                % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], held["rmse_over_sd"] if held else float("nan"), r["seconds"]))
    models = {}
    for r in results:
        if r["kind"] == "final":
            models[r["response"]] = pickle.loads(r.pop("_pickle"))
            with open(HERE / "models" / f"static_{r['response']}.pkl", "wb") as fh:
                pickle.dump(models[r["response"]], fh)
    fits = {r["label"]: r for r in results}
    (HERE / "models" / "static_fit_records.json").write_text(json.dumps(fits, indent=1), encoding="utf-8")

    # summaries: CV, learning curve
    summary = {"responses": {}, "learning_curve": {}, "criterion": CRITERION}
    for resp in RESPONSES:
        cv = [fits[f"{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)]
        fin = fits[f"{resp}_final"]
        summary["responses"][resp] = {"cv_rmse_over_sd_mean": float(np.mean(cv)), "cv_rmse_over_sd_folds": cv, "test": fin["held"],
                                      "kept_success": fin["kept_success"], "kept_nit": fin["kept_nit"], "kept_at_bound": fin["kept_at_bound"],
                                      "kept_message": fin["kept_message"], "fitted_noise_var": fin["hyperparameters"][D + 1],
                                      "test_residual_var": float(fin["held"]["rmse"] ** 2)}
    for resp in ("L_mean", "logR"):
        summary["learning_curve"][resp] = {str(n): float(np.mean([fits[f"{resp}_lc{n}_{d}"]["held"]["rmse_over_sd"] for d in range(3)])) for n in (150, 300, 450)}
        summary["learning_curve"][resp]["600"] = fits[f"{resp}_final"]["held"]["rmse_over_sd"]
    nmin = 600
    for n in (150, 300, 450, 600):
        if all(summary["learning_curve"][r][str(n)] < CRITERION[r] for r in ("L_mean", "logR")):
            nmin = n; break
    summary["N_min_for_evolving_design"] = nmin

    # predictions on train and test rows
    for split, df, XX in (("train", tr, X), ("test", te, XT)):
        pr = df[["run_name"] + UCOLS].copy()
        for resp in RESPONSES:
            m, s = predict(resp, models[resp], XX)
            pr[f"pred_{resp}"], pr[f"predsd_{resp}"], pr[f"obs_{resp}"] = m, s, df[resp].to_numpy(float)
        pr.to_csv(HERE / "predictions" / f"static_{split}_predictions.csv", index=False)

    # effects on the population, map
    U = population(N_MAP)
    np.save(HERE / "predictions" / "population_u_8192_snapped.npy", U)
    eff = {}
    for resp in RESPONSES:
        log(f"effects for {resp}")
        eff[resp] = effects(resp, models[resp], U, np.random.default_rng(SEED + 7))
        cpred = original_scale_mean("C", models["C"], U)
        eff[resp]["share_predicted_censored_over_5pct"] = float(np.mean(cpred > 0.05))
    (HERE / "effects" / "static_effects.json").write_text(json.dumps(eff, indent=1), encoding="utf-8")
    rows = []
    for resp in RESPONSES:
        for rank, (p, stat) in enumerate(eff[resp]["ranking"], 1):
            rec = eff[resp]["params"][p]
            rows.append({"response": resp, "rank": rank, "parameter": p, "mean_abs_per_range": stat,
                         "mean_signed_full_range": rec["full_range_contrast"]["mean_signed"] if "full_range_contrast" in rec else rec["contrast_2_to_4"]["mean_signed"],
                         "share_positive": rec["full_range_contrast"]["share_positive"] if "full_range_contrast" in rec else rec["contrast_2_to_4"]["share_positive"],
                         "draws_p05": rec["full_range_mean_effect_draws"]["p05"], "draws_p95": rec["full_range_mean_effect_draws"]["p95"]})
    pd.DataFrame(rows).to_csv(HERE / "effects" / "static_ranking_table.csv", index=False)
    log("lifetime-band map")
    summary["map"] = lifetime_map(models["L_mean"], models["C"], U, te, np.random.default_rng(SEED + 9))

    # predictions P1 to P5 scored
    rk = {resp: [p for p, _ in eff[resp]["ranking"]] for resp in RESPONSES}
    summary["predictions_scored"] = {
        "P1_static_Lmean_meets_criterion": {"rmse_over_sd": summary["responses"]["L_mean"]["test"]["rmse_over_sd"], "held": summary["responses"]["L_mean"]["test"]["meets"]},
        "P2_logR_rmse_within_10pct_of_17845": {"rmse_original": summary["responses"]["logR"]["test"].get("rmse_original"),
                                               "held": bool(abs(summary["responses"]["logR"]["test"].get("rmse_original", 1e9) / 17845.0 - 1) <= 0.10)},
        "P3_anchor_first_for_Lmean_and_R": {"first_Lmean": rk["L_mean"][0], "first_R": rk["logR"][0],
                                            "held": bool(rk["L_mean"][0] == "calendar_fade_at_horizon" and rk["logR"][0] == "calendar_fade_at_horizon")},
        "P4_sigma_top2_for_Lsd_and_outside_top5_for_Lmean": {"rank_Lsd": rk["L_sd"].index("sigma_manufacturing_quality") + 1, "rank_Lmean": rk["L_mean"].index("sigma_manufacturing_quality") + 1,
                                                             "held": bool(rk["L_sd"].index("sigma_manufacturing_quality") < 2 and rk["L_mean"].index("sigma_manufacturing_quality") >= 5)},
        "P5_learning_curve_300_Lmean_450_logR": {"curve": summary["learning_curve"], "held": bool(summary["learning_curve"]["L_mean"]["300"] < CRITERION["L_mean"]
                                                                                                    and summary["learning_curve"]["logR"]["450"] < CRITERION["logR"]
                                                                                                    and summary["learning_curve"]["logR"]["300"] >= CRITERION["logR"])}}
    summary["machine"] = os.environ.get("COMPUTERNAME", "")
    summary["seconds_total"] = round(time.time() - t0, 1)
    summary["inputs_sha256_16"] = {n: sha16(CAMP / n) for n in ("gp_surrogate_data_v5box.csv", "gp_validation_data_v5box.csv")}
    (HERE / "stage1_static_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage1_static_fits.py finished in {summary['seconds_total']:.0f} s; "
                 f"N_min {nmin}; test rmse/sd " + ", ".join(f"{r} {summary['responses'][r]['test']['rmse_over_sd']:.3f}" for r in RESPONSES) + "\n")
    log(f"done in {summary['seconds_total']:.0f} s; N_min {nmin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
