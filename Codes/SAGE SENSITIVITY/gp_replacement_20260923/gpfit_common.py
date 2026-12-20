# -*- coding: utf-8 -*-
"""Shared fitting and effect code for stages 2c and 3 of the GP replacement (ticket 86), generic in the input dimension.

Same protocol as stage1_static_fits.py (PLAN.md Sections 4 and 5), written once so the market and evolving analyses cannot
drift from the static one: gpCAM's default stationary anisotropic Matern 3/2 with one fitted homoscedastic latent noise,
scipy-driven L-BFGS-B on the model's own likelihood and gradient with every attempt's OptimizeResult recorded, held-out
scoring, the derivative and full-range effect measures on a declared population, and joint-posterior-draw uncertainty.
stage1_static_fits.py keeps its own copy of this logic as the record of what ran for the static fits; the budget constants
below are the ones the static relaunch used (STATUS.md, 15:12).
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np

CODES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CODES / "_ops"))

N_STARTS, CV_STARTS, MAXITER, SEED = 3, 1, 150, 20260923
TOL = 1e-4          # fvgp's own default training tolerance (gp_training.py tolerance=0.0001 -> minimize(tol=...)), the setting of the accepted 2026-09-19 fit
N_UNC_POINTS, N_DRAWS, H = 256, 200, 0.01


def hp_bounds(D: int, noise_floor: float = 1e-6) -> np.ndarray:
    """noise_floor is the lower bound of the fitted observation variance; 1e-6 is the protocol's value, larger values are the
    declared variants of REMEDIATION_PLAN.md stage R1a/R1b and are recorded on every attempt that uses them."""
    return np.array([[1e-3, 100.0]] + [[0.02, 10.0]] * D + [[float(noise_floor), 1.0]])


class HomoscedasticNoise:
    """One fitted latent noise variance for every row, read from hyperparameter `index`. Module-level, so a fitted model
    holding it pickles by reference from a worker process; a function nested in make_model killed the 15:12 static launch."""

    def __init__(self, index: int) -> None:
        self.index = int(index)

    def __call__(self, x, hps):
        return np.full(len(x), float(hps[self.index]))


class RowNoisePlusConstant:
    """Noise variance of training row i = v_i (measured sampling variance, fixed) + hps[index] (one learned constant). Treatment one of
    FROM-DELL17-726, ruled by Steve 2026-09-27 (FROM-DELL17-727, ticket 93). Positional: it answers only the training inputs it was
    built with, and refuses any other input, which the DELL-17 proof of 2026-09-27 measured gpCAM never asks for (FROM-DELL17-728).
    Module-level, so a fitted model pickles by reference from a worker process."""

    def __init__(self, index: int, X, v) -> None:
        self.index = int(index); self.X = np.asarray(X, float).copy(); self.v = np.asarray(v, float).copy()
        if len(self.v) != len(self.X):
            raise ValueError(f"RowNoisePlusConstant: {len(self.v)} noise variances for {len(self.X)} training rows")

    def __call__(self, x, hps):
        x = np.asarray(x, float)
        if len(x) == len(self.v) and np.array_equal(x, self.X):
            return self.v + float(hps[self.index])
        raise RuntimeError(f"RowNoisePlusConstant called on {len(x)} inputs that are not the training rows; the treatment carries no noise off the training set")


def make_model(is_log: bool, X: np.ndarray, y: np.ndarray, init: np.ndarray, noise_v=None):
    from gpcam import GPOptimizer, LogGPOptimizer
    D = X.shape[1]
    cls = LogGPOptimizer if is_log else GPOptimizer
    nf = RowNoisePlusConstant(D + 1, X, noise_v) if noise_v is not None else HomoscedasticNoise(D + 1)
    return cls(x_data=X, y_data=(np.exp(y) if is_log else y), init_hyperparameters=init, noise_function=nf)


def starts(D: int, rng: np.random.Generator, n: int) -> list[np.ndarray]:
    from gp_training_policy import seed_away_from_ones
    from scipy.stats import qmc
    b = hp_bounds(D)
    s0 = np.asarray(seed_away_from_ones(b), float)
    lo, hi = np.log(b[:, 0]), np.log(b[:, 1])
    if n == 1:
        return [s0]
    U = qmc.LatinHypercube(d=len(lo), seed=int(rng.integers(0, 2 ** 31 - 1))).random(n - 1)
    return [s0] + [np.exp(lo + (hi - lo) * u) for u in U]


def fit_one(is_log: bool, X: np.ndarray, y: np.ndarray, n_starts: int, seed: int, label: str, noise_floor: float = 1e-6, noise_v=None) -> dict:
    from scipy.optimize import minimize
    D = X.shape[1]
    b = hp_bounds(D, noise_floor)
    rng = np.random.default_rng(seed)
    g = make_model(is_log, X, y, starts(D, rng, 1)[0], noise_v)
    f = lambda h: -float(g.log_likelihood(h))                                # noqa: E731
    jac = lambda h: np.asarray(g.neg_log_likelihood_gradient(h), float)     # noqa: E731
    attempts, best = [], None
    for k, h0 in enumerate(starts(D, rng, n_starts)):
        t0 = time.time()
        res = minimize(f, h0, jac=jac, method="L-BFGS-B", bounds=b, tol=TOL, options={"maxiter": MAXITER})
        rec = {"attempt": k, "start": h0.tolist(), "end": res.x.tolist(), "objective_loglik": float(-res.fun), "success": bool(res.success), "tol": TOL, "maxiter": MAXITER,
               "status": int(res.status), "message": str(res.message), "nit": int(res.nit), "nfev": int(res.nfev), "njev": int(getattr(res, "njev", -1)),
               "seconds": round(time.time() - t0, 2), "at_bound": [i for i, (h, (lo, hi)) in enumerate(zip(res.x, b)) if np.isclose(h, lo) or np.isclose(h, hi)]}
        attempts.append(rec)
        if best is None or rec["objective_loglik"] > best["objective_loglik"]:
            best = rec
    g.set_hyperparameters(np.asarray(best["end"], float))
    return {"label": label, "is_log": is_log, "n_rows": int(len(y)), "noise_floor": float(noise_floor), "kept_attempt": best["attempt"], "hyperparameters": best["end"],
            "objective_loglik": best["objective_loglik"], "kept_success": best["success"], "kept_status": best["status"], "kept_message": best["message"],
            "kept_nit": best["nit"], "kept_at_bound": best["at_bound"], "attempts": attempts, "model": g,
            "noise_model": "measured per-row variance plus one learned constant" if noise_v is not None else "one learned constant",
            "per_row_noise_variance_rms": (float(np.sqrt(np.mean(np.asarray(noise_v, float) ** 2))) if noise_v is not None else None)}


CHUNK = 512     # the library's variance calls scale badly with the number of prediction points (8,192 points took minutes at 16:0x); chunked, they take seconds


def predict(g, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Latent posterior mean and SD, evaluated in chunks."""
    ms, vs = [], []
    for i in range(0, len(X), CHUNK):
        xb = X[i:i + CHUNK]
        ms.append(np.asarray(g.posterior_mean(xb)["m(x)"], float).ravel())
        vs.append(np.asarray(g.posterior_covariance(xb, variance_only=True)["v(x)"], float).ravel())
    m, v = np.concatenate(ms), np.concatenate(vs)
    return m, np.sqrt(np.maximum(v, 0))


def original_scale_mean(is_log: bool, g, X: np.ndarray) -> np.ndarray:
    """Posterior mean on the response's original scale. For a log response this is the lognormal mean exp(mu + v/2) with mu
    and v the LATENT posterior mean and variance (observation noise excluded), which is exactly what the library's
    LogGPOptimizer.evaluate_posterior()["mean"] returns (its _moments closed form, read from the source on 2026-09-23); it is
    computed here from the chunked latent moments so that it runs in seconds on 8,192 points."""
    if is_log:
        m, s = predict(g, X)
        return np.exp(m + 0.5 * s ** 2)
    out = []
    for i in range(0, len(X), CHUNK):
        out.append(np.asarray(g.posterior_mean(X[i:i + CHUNK])["m(x)"], float).ravel())
    return np.concatenate(out)


COVERAGE_BAND = (0.85, 0.99)


def score(is_log: bool, g, X: np.ndarray, y: np.ndarray, criterion: float, v_held=None) -> dict:
    """Held-out score. Amended 2026-09-23 15:4x after DELL-17's check C02 (PLAN_REVIEW_407.md): the observations are noisy
    run summaries, so the interval that should contain them is the PREDICTIVE one (latent posterior variance plus the fitted
    observation variance), reported on the modelled scale and, for log responses, pushed to the original scale; the latent
    coverage is kept as a diagnostic; and acceptance states every registered criterion (RMSE and predictive coverage)."""
    m, s = predict(g, X)
    D = X.shape[1]
    noise_var = float(np.asarray(g.hyperparameters, float)[D + 1])
    vh = np.zeros(len(y)) if v_held is None else np.asarray(v_held, float)
    s_pred = np.sqrt(s ** 2 + noise_var + vh)
    sd = float(np.std(y, ddof=1)); rmse = float(np.sqrt(np.mean((m - y) ** 2)))
    z_lat = (y - m) / np.maximum(s, 1e-12); z_pred = (y - m) / np.maximum(s_pred, 1e-12)
    picp_pred = float(np.mean(np.abs(z_pred) <= 1.959964))
    out = {"n": int(len(y)), "rmse": rmse, "sd": sd, "rmse_over_sd": rmse / sd, "criterion_rmse_over_sd": criterion, "coverage_band": list(COVERAGE_BAND),
           "picp95_latent_diagnostic": float(np.mean(np.abs(z_lat) <= 1.959964)), "picp95_predictive": picp_pred,
           "mean_post_sd_latent": float(np.mean(s)), "fitted_noise_sd": float(np.sqrt(noise_var)), "mean_predictive_sd": float(np.mean(s_pred)),
           "sd_z_predictive": float(np.std(z_pred, ddof=1)), "measured_noise_var_rms_held": (None if v_held is None else float(np.sqrt(np.mean(vh ** 2)))),
           "meets_rmse": bool(rmse / sd < criterion), "meets_coverage": bool(COVERAGE_BAND[0] <= picp_pred <= COVERAGE_BAND[1])}
    out["meets"] = bool(out["meets_rmse"] and out["meets_coverage"])
    if is_log:
        post = g.evaluate_posterior(X, level=0.95)
        mo = np.asarray(post["mean" if "mean" in post else "median"], float).ravel(); yo = np.exp(y)
        out["rmse_original"] = float(np.sqrt(np.mean((mo - yo) ** 2))); out["sd_original"] = float(np.std(yo, ddof=1))
        out["rmse_original_over_sd"] = out["rmse_original"] / out["sd_original"]
        out["picp95_original_latent_diagnostic"] = float(np.mean((yo >= np.asarray(post["lower"]).ravel()) & (yo <= np.asarray(post["upper"]).ravel())))
        lo, hi = np.exp(m - 1.959964 * s_pred), np.exp(m + 1.959964 * s_pred)
        out["picp95_original_predictive"] = float(np.mean((yo >= lo) & (yo <= hi)))
    return out


def joint_draws(is_log: bool, g, X: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
    cov = g.posterior_covariance(X, variance_only=False)
    S = np.asarray(cov.get("S", cov.get("S(x)")), float)
    S = (S + S.T) / 2 + 1e-10 * np.eye(len(m))
    Z = m[None, :] + (np.linalg.cholesky(S) @ rng.standard_normal((len(m), n))).T
    return np.exp(Z) if is_log else Z


def effects(is_log: bool, g, U: np.ndarray, params: list[str], ranges: dict, rng: np.random.Generator,
            discrete: dict | None = None, log_index: int | None = None) -> dict:
    """PLAN.md Section 5 on population U (already snapped for discrete inputs). discrete maps index -> list of u levels."""
    discrete = discrete or {}
    m0 = original_scale_mean(is_log, g, U)
    out = {"population_size": int(len(U)), "population_mean": float(m0.mean()), "params": {}}
    for i, p in enumerate(params):
        lo, hi = ranges[p]
        rec = {"unit_range": f"{lo:g} to {hi:g}"}
        if i in discrete:
            levels = discrete[i]
            means = {}
            for lv in levels:
                Ul = U.copy(); Ul[:, i] = lv; means[lv] = original_scale_mean(is_log, g, Ul)
            for a in range(len(levels)):
                for b in range(a + 1, len(levels)):
                    d = means[levels[b]] - means[levels[a]]
                    rec[f"contrast_{levels[a]:g}_to_{levels[b]:g}"] = {"mean_signed": float(d.mean()), "mean_abs": float(np.abs(d).mean()),
                                                                          "share_positive": float(np.mean(d > 0)), "p05": float(np.percentile(d, 5)),
                                                                          "p95": float(np.percentile(d, 95)), "sd_over_population": float(d.std(ddof=1))}
            dfull = means[levels[-1]] - means[levels[0]]
            rec["ranking_stat_mean_abs_per_range"] = float(np.abs(dfull).mean())
            rec["ranking_stat_definition"] = "mean absolute contrast between the extreme admissible levels"
        else:
            Up, Um = U.copy(), U.copy()
            Up[:, i] = np.clip(U[:, i] + H, 0, 1); Um[:, i] = np.clip(U[:, i] - H, 0, 1)
            dper = (original_scale_mean(is_log, g, Up) - original_scale_mean(is_log, g, Um)) / (Up[:, i] - Um[:, i])
            U1, U0 = U.copy(), U.copy(); U1[:, i], U0[:, i] = 1.0, 0.0
            F = original_scale_mean(is_log, g, U1) - original_scale_mean(is_log, g, U0)
            per_unit = dper / np.log2(hi / lo) if i == log_index else dper / (hi - lo)
            rec["derivative_per_range"] = {"mean_signed": float(dper.mean()), "mean_abs": float(np.abs(dper).mean()), "p05": float(np.percentile(dper, 5)),
                                           "p95": float(np.percentile(dper, 95)), "sd_over_population": float(dper.std(ddof=1))}
            rec["derivative_per_unit"] = {"mean_signed": float(per_unit.mean()), "p05": float(np.percentile(per_unit, 5)), "p95": float(np.percentile(per_unit, 95)),
                                          "unit": ("per doubling of " + p) if i == log_index else ("per unit of " + p)}
            rec["full_range_contrast"] = {"mean_signed": float(F.mean()), "mean_abs": float(np.abs(F).mean()), "share_positive": float(np.mean(F > 0)),
                                          "p05": float(np.percentile(F, 5)), "p95": float(np.percentile(F, 95)), "sd_over_population": float(F.std(ddof=1))}
            rec["ranking_stat_mean_abs_per_range"] = rec["derivative_per_range"]["mean_abs"]
            rec["ranking_stat_definition"] = "mean absolute central-difference derivative per full swept range (the 2026-09-19 measure)"
        # (a) uncertainty of the SIGNED full-range mean contrast, and (b) of the RANKING STATISTIC itself (mean absolute derivative,
        # or mean absolute extreme-level contrast for a discrete input), each from joint posterior draws on the same 256 points.
        # Amended 2026-09-23 15:4x after DELL-17's check C06: the two describe different statistics and are labelled separately.
        Usub = U[:N_UNC_POINTS]; A, B = Usub.copy(), Usub.copy(); A[:, i], B[:, i] = 0.0, 1.0
        Z = joint_draws(is_log, g, np.vstack([A, B]), N_DRAWS, rng)
        meanF = (Z[:, N_UNC_POINTS:] - Z[:, :N_UNC_POINTS]).mean(axis=1)
        rec["full_range_mean_effect_draws"] = {"statistic": "mean signed full-range contrast", "n_points": N_UNC_POINTS, "n_draws": N_DRAWS, "mean": float(meanF.mean()),
                                               "p05": float(np.percentile(meanF, 5)), "p95": float(np.percentile(meanF, 95)), "sd": float(meanF.std(ddof=1))}
        if i in discrete:
            stat_draws = np.abs(Z[:, N_UNC_POINTS:] - Z[:, :N_UNC_POINTS]).mean(axis=1)
            stat_name = "mean absolute contrast between the extreme admissible levels"
        else:
            Ap, Am = Usub.copy(), Usub.copy(); Ap[:, i] = np.clip(Usub[:, i] + H, 0, 1); Am[:, i] = np.clip(Usub[:, i] - H, 0, 1)
            Zd = joint_draws(is_log, g, np.vstack([Am, Ap]), N_DRAWS, rng)
            stat_draws = (np.abs(Zd[:, N_UNC_POINTS:] - Zd[:, :N_UNC_POINTS]) / (Ap[:, i] - Am[:, i])[None, :]).mean(axis=1)
            stat_name = "mean absolute central-difference derivative per full range"
        rec["ranking_stat_draws"] = {"statistic": stat_name, "n_points": N_UNC_POINTS, "n_draws": N_DRAWS, "mean": float(stat_draws.mean()),
                                     "p05": float(np.percentile(stat_draws, 5)), "p95": float(np.percentile(stat_draws, 95)), "sd": float(stat_draws.std(ddof=1))}
        rec["_stat_draws"] = stat_draws
        out["params"][p] = rec
    order = sorted(params, key=lambda p: -out["params"][p]["ranking_stat_mean_abs_per_range"])
    out["ranking"] = [(p, out["params"][p]["ranking_stat_mean_abs_per_range"]) for p in order]
    # rank uncertainty: rank every parameter within each draw index; draws are independent across parameters, so this is the
    # marginal rank distribution under independence, stated as such.
    M = np.column_stack([out["params"][p].pop("_stat_draws") for p in params])
    ranks = (-M).argsort(axis=1).argsort(axis=1) + 1
    out["rank_uncertainty"] = {"method": "ranks recomputed within each of the joint-posterior draws of the ranking statistic on 256 points; draws independent across parameters",
                               "per_parameter": {p: {"rank_point": int(order.index(p) + 1), "rank_p05": int(np.percentile(ranks[:, k], 5)), "rank_p95": int(np.percentile(ranks[:, k], 95)),
                                                     "rank_mode": int(np.bincount(ranks[:, k]).argmax()), "share_draws_at_point_rank": float(np.mean(ranks[:, k] == order.index(p) + 1))}
                                                 for k, p in enumerate(params)}}
    return out


def folds(n: int, k: int, seed: int) -> list[tuple[np.ndarray, np.ndarray]]:
    perm = np.random.default_rng(seed).permutation(n)
    return [(np.setdiff1d(perm, f), f) for f in np.array_split(perm, k)]


def task_fit(args: tuple) -> dict:
    """Pool worker: (is_log, kind, X, y, Xh, yh, n_starts, seed, label, criterion[, noise_floor])."""
    import pickle
    is_log, kind, X, y, Xh, yh, n_starts, seed, label, criterion = args[:10]
    noise_floor = float(args[10]) if len(args) > 10 and args[10] is not None else 1e-6
    noise_v = args[11] if len(args) > 11 else None
    v_held = args[12] if len(args) > 12 else None
    t0 = time.time()
    r = fit_one(is_log, X, y, n_starts, seed, label, noise_floor, noise_v)
    g = r.pop("model")
    r["held"] = score(is_log, g, Xh, yh, criterion, v_held) if Xh is not None else None
    if Xh is not None:
        # held predictions exported for CV folds (FROM-DELL17-684) and for final holdouts (FROM-DELL17-687): latent mean and SD on
        # the modelled scale, in the held rows' order, so that scores can be recomputed per row without refitting
        m, sd = predict(g, Xh)
        r["held_pred"] = {"m": m.tolist(), "s": sd.tolist(), "y": np.asarray(yh, float).tolist(), "noise_var": float(np.asarray(g.hyperparameters, float)[X.shape[1] + 1]),
                          "v": (None if v_held is None else np.asarray(v_held, float).tolist())}
    r["kind"] = kind; r["seconds"] = round(time.time() - t0, 1)
    if kind == "final":
        r["_pickle"] = pickle.dumps(g)
    return r


def set_single_thread() -> None:
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = "1"

def coherent_ranks(is_log: bool, g, U: np.ndarray, params: list[str], ranking: list, hours_index: int, n_draws: int = N_DRAWS, seed: int = SEED + 11) -> dict:
    """Rank uncertainty from ONE joint posterior draw over every parameter's evaluation pairs (C06, FROM-DELL17-682/684): on the points
    U (the first 128 of the population), pairs (u - h, u + h) per continuous parameter and (0, 1) for discharge duration, 2 x len(params)
    x len(U) points in one draw; ranks recomputed within each draw. The point estimate stays the population ranking of the posterior-mean
    statistic passed in as `ranking`; the interval is reported against it."""
    blocks, dus = [], []
    for i in range(len(params)):
        A, B = U.copy(), U.copy()
        if i == hours_index:
            A[:, i], B[:, i] = 0.0, 1.0; du = np.ones(len(U))
        else:
            A[:, i] = np.clip(U[:, i] - H, 0, 1); B[:, i] = np.clip(U[:, i] + H, 0, 1); du = B[:, i] - A[:, i]
        blocks += [A, B]; dus.append(du)
    Z = joint_draws(is_log, g, np.vstack(blocks), n_draws, np.random.default_rng(seed))
    stats = np.empty((n_draws, len(params)))
    for i in range(len(params)):
        a0 = 2 * i * len(U); b0 = a0 + len(U)
        stats[:, i] = (np.abs(Z[:, b0:b0 + len(U)] - Z[:, a0:a0 + len(U)]) / dus[i][None, :]).mean(axis=1)
    ranks = (-stats).argsort(axis=1).argsort(axis=1) + 1
    pop_rank = {p: k + 1 for k, (p, _) in enumerate(ranking)}
    return {"method": "one joint posterior draw over all parameters' evaluation pairs; ranks recomputed within each draw; point estimate = population ranking of the posterior-mean statistic",
            "n_points": int(len(U)), "n_draws": int(n_draws),
            "per_parameter": {p: {"population_point_rank": pop_rank[p], "rank_p05": int(np.percentile(ranks[:, i], 5)), "rank_p95": int(np.percentile(ranks[:, i], 95)),
                                  "rank_mode": int(np.bincount(ranks[:, i]).argmax()), "share_draws_at_population_rank": float(np.mean(ranks[:, i] == pop_rank[p]))}
                              for i, p in enumerate(params)}}
