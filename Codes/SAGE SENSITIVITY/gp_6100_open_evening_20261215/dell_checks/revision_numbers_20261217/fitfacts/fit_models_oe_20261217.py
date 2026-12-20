# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE SENSITIVITY/_ops/claude_rereview_20261003/handoff/reusable/fit_models.py
# original sha256 a7d4c4e342cedac39c5a1d06c427022d79b51b942f14e753736bf46a85627aa1
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
r"""Review loop 2, independent check V2 (Sensitivity 10, DELL-17, 2026-10-03): the saved GP models against the companion's
Tables 2, 3, S3 to S7 and the Methods text. Uses gpCAM only to evaluate the SAVED models (posterior mean and covariance);
no model is fitted and no simulation is run. The scoring, effect and rank arithmetic is written here from the SI's
description (Sections S5, S6, S8), not imported from fit_gp6100.py, gpfit_common.py or gp_summary_contract.py. gpfit_common
is on the path only because the pickled models reference its noise classes.

    _env\gpcam_env\Scripts\python.exe "SAGE/SAGE SENSITIVITY/_ops/review_loop2_20261003/verify/v2_models_scores_effects.py"
Writes v2_result.json beside this script.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "4")

import io
import json
import math
import pickle
import sys
import time

import numpy as np
from scipy.stats import qmc

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SENS = os.environ["OE_SENS"]
CAMP = os.path.join(SENS, "gp_6100_total_loss_20260929")
FIT_NAME = os.environ.get("SENS_FIT_NAME", "first_block_20261003_094347")
OUTDIR = os.environ["OE_OUTDIR"]
os.makedirs(OUTDIR, exist_ok=True)
FIT = os.path.join(os.environ.get("SENS_FITS_DIR", os.path.join(CAMP, "fits")), FIT_NAME)
print("fit folder:", FIT, "| outputs:", OUTDIR, flush=True)
sys.path.insert(0, os.path.join(SENS, "gp_replacement_20260923"))   # for unpickling the noise classes only
ARMS = ("static", "evolving")
# response key: (summary field, modelled on the log scale, criterion, per-run variance field or None)
RESP = {"rmst": ("rmst_years", False, 0.15, "var_rmst_years"), "sd": ("sd_life_years", False, 0.25, "var_sd_life_years"),
        "p05": ("p05_life_years", False, 0.25, "var_p05_life_years"), "logR": ("mean_revenue_usd", True, 0.15, None),
        "frac_op": ("frac_operating_at_horizon", False, 0.25, None), "logRPSY": ("revenue_per_service_year_usd", True, 0.15, None)}
BOUNDS = {"signal": (1e-3, 100.0), "length": (0.02, 10.0), "noise": (1e-6, 1.0)}
Z95 = 1.959964
out = {"machine": os.environ.get("COMPUTERNAME"), "started": time.strftime("%Y-%m-%d %H:%M:%S")}

D = json.load(io.open(os.path.join(CAMP, "DESIGN.json"), encoding="utf-8"))
BOX = json.load(io.open(os.path.join(CAMP, "BOX_6100_RULED.json"), encoding="utf-8"))["coordinates"]
names = D["coordinate_order"]
HOURS = names.index("num_discharge_hours")


def to_unit(c, v):
    if "levels" in c:
        return c["levels"].index(v) / (len(c["levels"]) - 1)
    lo, hi = c["bounds"]
    return (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) if c.get("log") else (v - lo) / (hi - lo)


def rows(arm, role):
    pts = sorted([p for p in D["points"] if p["role"] == role and (role == "val" or p["index"] < 600)], key=lambda p: p["index"])
    X, Y, V = [], {k: [] for k in RESP}, {k: [] for k in RESP}
    for p in pts:
        S = json.load(io.open(os.path.join(os.environ["OE_RUNS_ROOT"], f"runs_{arm}", f"summary_{arm}_{p['name']}.json"), encoding="utf-8"))["responses"]
        X.append([to_unit(BOX[nm], p["coordinates"][nm]) for nm in names])
        for k, (field, is_log, _, vfield) in RESP.items():
            Y[k].append(math.log(S[field]) if is_log else S[field])
            V[k].append(S[vfield] if vfield else float("nan"))
    return np.array(X), {k: np.array(v) for k, v in Y.items()}, {k: np.array(v) for k, v in V.items()}


def latent(g, X, chunk=512):
    m, v = [], []
    for i in range(0, len(X), chunk):
        xb = X[i:i + chunk]
        m.append(np.asarray(g.posterior_mean(xb)["m(x)"], float).ravel())
        v.append(np.asarray(g.posterior_covariance(xb, variance_only=True)["v(x)"], float).ravel())
    return np.concatenate(m), np.maximum(np.concatenate(v), 0.0)


def original_mean(g, X, is_log):
    m, v = latent(g, X)
    return np.exp(m + 0.5 * v) if is_log else m


def load(arm, resp, kind="final"):
    with open(os.path.join(FIT, "models", f"{arm}_{resp}_{kind}.pkl"), "rb") as fh:
        return pickle.load(fh)


data = {arm: {"tr": rows(arm, "tr"), "val": rows(arm, "val")} for arm in ARMS}
print("rows:", {arm: (len(data[arm]["tr"][0]), len(data[arm]["val"][0])) for arm in ARMS})

# ------------------------------------------------------------------ membership, hyperparameters, holdout scores
scores, hyper, member = {}, {}, {}
for arm in ARMS:
    Xtr, Ytr, Vtr = data[arm]["tr"]; Xva, Yva, Vva = data[arm]["val"]
    for resp, (field, is_log, crit, vfield) in RESP.items():
        for kind in (("final", "final_onenoise") if vfield else ("final",)):
            g = load(arm, resp, kind)
            key = f"{arm}_{resp}_{kind}"
            xg = np.asarray(g.x_data, float); yg = np.asarray(g.y_data, float).ravel()
            ymine = Ytr[resp]          # LogGPOptimizer stores the log response; Ytr[resp] is already the log for log models
            member[key] = {"n_training_rows": int(len(xg)), "x_equals_first_600_design_rows_in_order": bool(xg.shape == Xtr.shape and np.allclose(xg, Xtr, rtol=0, atol=1e-12)),
                           "y_equals_recomputed_responses": bool(len(yg) == len(ymine) and np.allclose(yg, ymine, rtol=1e-12, atol=1e-12)),
                           "class": type(g).__name__, "noise_class": type(g.prior.noise_function if hasattr(g, "prior") and hasattr(g.prior, "noise_function") else getattr(g, "noise_function", None)).__name__}
            h = np.asarray(g.hyperparameters, float)
            rec = json.load(io.open(os.path.join(FIT, f"fit_{key}.json"), encoding="utf-8"))
            near = []
            lab = ["signal"] + [f"length:{nm}" for nm in names] + ["noise"]
            for i, v in enumerate(h):
                lo, hi = BOUNDS["signal" if i == 0 else ("noise" if i == len(h) - 1 else "length")]
                if v >= 0.99 * hi:
                    near.append((lab[i], float(v), "upper", hi))
                elif v <= 1.01 * lo:
                    near.append((lab[i], float(v), "lower", lo))
            hyper[key] = {"signal_variance": float(h[0]), "length_scales": {nm: float(h[1 + i]) for i, nm in enumerate(names)}, "learned_noise_variance": float(h[-1]),
                          "within_one_percent_of_a_bound": near, "flagged_at_bound_by_fit_record": rec["kept_at_bound"], "same_as_fit_record": bool(np.allclose(h, rec["hyperparameters"], rtol=1e-12, atol=0)),
                          "attempt_logliks": [a["objective_loglik"] for a in rec["attempts"]], "kept_attempt": rec["kept_attempt"], "attempt_success": [a["success"] for a in rec["attempts"]],
                          "attempt_nit": [a["nit"] for a in rec["attempts"]]}
            m, v = latent(g, Xva)
            vh = Vva[resp] if vfield else np.zeros(len(m))
            sp = np.sqrt(v + h[-1] + vh)
            y = Yva[resp]
            sd = float(np.std(y, ddof=1)); rmse = float(np.sqrt(np.mean((m - y) ** 2)))
            inside = np.abs(y - m) <= Z95 * sp
            scores[key] = {"n": int(len(y)), "rmse": rmse, "holdout_sd": sd, "rmse_over_sd": rmse / sd, "coverage_predictive": float(inside.mean()), "n_inside": int(inside.sum()),
                           "coverage_latent_only": float((np.abs(y - m) <= Z95 * np.sqrt(v)).mean()), "criterion": crit,
                           "meets": bool(rmse / sd < crit and 0.85 <= inside.mean() <= 0.99), "record_rmse_over_sd": rec["held"]["rmse_over_sd"], "record_coverage": rec["held"]["picp95_predictive"],
                           "agrees_with_fit_record": bool(abs(rmse / sd - rec["held"]["rmse_over_sd"]) < 1e-9 and abs(inside.mean() - rec["held"]["picp95_predictive"]) < 1e-12),
                           "mean_bias": float(np.mean(m - y)), "sd_of_standardized_error": float(np.std((y - m) / sp, ddof=1)),
                           "n_predictions_outside_physical_range": (int(((m < 0) | (m > 25)).sum()) if resp in ("rmst", "p05") else (int(((m < 0) | (m > 1)).sum()) if resp == "frac_op" else (int((m < 0).sum()) if resp == "sd" else 0)))}
            print(f"{key:34s} rmse/sd {rmse / sd:.4f} cov {inside.mean():.4f} ({int(inside.sum())}/60) latent-only {scores[key]['coverage_latent_only']:.3f} meets {scores[key]['meets']} | agrees with record {scores[key]['agrees_with_fit_record']} | signal {h[0]:.4g} noise {h[-1]:.3g} near bounds {[n[0] for n in near]}")
out["membership"] = member; out["hyperparameters"] = hyper; out["holdout_scores"] = scores

# ------------------------------------------------------------------ cross-validation records (no model objects exist; scores from the stored fold predictions)
cv = {}
for arm in ARMS:
    for resp in RESP:
        ms, ss, ys, vs, nv, per_fold = [], [], [], [], [], []
        for k in range(5):
            r = json.load(io.open(os.path.join(FIT, f"fit_{arm}_{resp}_cv{k}.json"), encoding="utf-8"))
            hp = r["held_pred"]
            m = np.array(hp["m"]); s = np.array(hp["s"]); y = np.array(hp["y"]); v = np.zeros(len(m)) if hp["v"] is None else np.array(hp["v"])
            ms.append(m); ss.append(s); ys.append(y); vs.append(v); nv.append(np.full(len(m), hp["noise_var"]))
            per_fold.append(float(np.sqrt(np.mean((m - y) ** 2)) / np.std(y, ddof=1)))
        m, s, y, v, n_ = (np.concatenate(a) for a in (ms, ss, ys, vs, nv))
        sp = np.sqrt(s ** 2 + n_ + v)
        cv[f"{arm}_{resp}"] = {"n_out_of_fold": int(len(y)), "pooled_rmse_over_sd": float(np.sqrt(np.mean((m - y) ** 2)) / np.std(y, ddof=1)),
                               "pooled_coverage_predictive": float((np.abs(y - m) <= Z95 * sp).mean()), "per_fold_rmse_over_sd": per_fold}
        print(f"cv {arm}_{resp:8s} pooled rmse/sd {cv[f'{arm}_{resp}']['pooled_rmse_over_sd']:.4f} coverage {cv[f'{arm}_{resp}']['pooled_coverage_predictive']:.4f} folds {[round(x, 3) for x in per_fold]}")
out["cross_validation"] = cv

# ------------------------------------------------------------------ effects and ranks as SI Section S6 describes them
U = qmc.Sobol(d=len(names), scramble=True, seed=20260930).random(8192)
U[:, HOURS] = np.minimum(np.floor(U[:, HOURS] * 3), 2) / 2.0
out["population_duration_counts"] = {str(l): int((U[:, HOURS] == l).sum()) for l in (0.0, 0.5, 1.0)}


def blocks(Us, h):
    B, du = [], []
    for i in range(len(names)):
        A, Bq = Us.copy(), Us.copy()
        if i == HOURS:
            A[:, i], Bq[:, i] = 0.0, 1.0; d = np.ones(len(Us))
        else:
            A[:, i] = np.clip(Us[:, i] - h, 0, 1); Bq[:, i] = np.clip(Us[:, i] + h, 0, 1); d = Bq[:, i] - A[:, i]
        B += [A, Bq]; du.append(d)
    return np.vstack(B), du


def midranks_desc(a):
    greater = a[..., None, :] > a[..., :, None]
    tied = a[..., None, :] == a[..., :, None]
    return 1.0 + greater.sum(axis=-1) + (tied.sum(axis=-1) - 1) / 2.0


def effect_stats(g, is_log, Us, h=0.01, n_draws=200, seed=20260936, layout="code"):
    X, du = blocks(Us, h)
    m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
    cov = g.posterior_covariance(X, variance_only=False)
    S = np.asarray(cov.get("S", cov.get("S(x)")), float)
    S = (S + S.T) / 2 + 1e-10 * np.eye(len(m))
    Lc = np.linalg.cholesky(S)
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((len(m), n_draws)) if layout == "code" else rng.standard_normal((n_draws, len(m))).T
    Z = m[None, :] + (Lc @ W).T
    Zo = np.exp(Z) if is_log else Z
    mo = np.exp(m) if is_log else m          # the posterior mean pushed through the same transformation, for the comparison statistic
    n = len(Us)
    draw_stat = np.empty((n_draws, len(names))); mean_stat = np.empty(len(names)); centered_stat = np.empty(len(names)); signed_mean = np.empty(len(names))
    for i in range(len(names)):
        a0, b0 = 2 * i * n, 2 * i * n + n
        sg = (Zo[:, b0:b0 + n] - Zo[:, a0:a0 + n]) / du[i][None, :]
        draw_stat[:, i] = np.abs(sg).mean(axis=1)
        em = (mo[b0:b0 + n] - mo[a0:a0 + n]) / du[i]
        mean_stat[i] = np.abs(em).mean()
        signed_mean[i] = sg.mean()
        centered_stat[i] = np.abs(sg - sg.mean(axis=0, keepdims=True)).mean()     # what the statistic would be if every local mean slope were zero
    expected = draw_stat.mean(axis=0)
    pr = midranks_desc(expected)
    dr = midranks_desc(draw_stat)
    lo, hi = np.quantile(dr, [0.05, 0.95], axis=0, method="inverted_cdf")
    return {"expected_abs_effect": expected, "point_rank": pr, "rank_lo": lo, "rank_hi": hi, "abs_effect_of_posterior_mean": mean_stat, "uncertainty_only_abs_effect": centered_stat,
            "signed_mean_effect": signed_mean, "mc_se_of_expected": draw_stat.std(axis=0, ddof=1) / math.sqrt(n_draws), "share_of_draws_at_point_rank": (dr == pr[None, :]).mean(axis=0)}


eff = {}
t0 = time.time()
for arm in ARMS:
    for resp, (field, is_log, crit, vfield) in RESP.items():
        g = load(arm, resp)
        e = effect_stats(g, is_log, U[:128])
        arc = json.load(io.open(os.path.join(FIT, f"ranks_marcus_{arm}_{resp}.json"), encoding="utf-8"))["parameters"]
        arc = {p["name"]: p for p in arc}
        rec = {}
        worst = 0.0; rank_same = True
        for i, nm in enumerate(names):
            a = arc[nm]
            rel = abs(e["expected_abs_effect"][i] - a["posterior_expected_absolute_effect"]) / abs(a["posterior_expected_absolute_effect"])
            worst = max(worst, rel)
            same = (e["point_rank"][i] == a["point_rank"] and [e["rank_lo"][i], e["rank_hi"][i]] == a["rank_interval"])
            rank_same = rank_same and same
            rec[nm] = {"expected_abs_effect": float(e["expected_abs_effect"][i]), "point_rank": float(e["point_rank"][i]), "rank_interval": [float(e["rank_lo"][i]), float(e["rank_hi"][i])],
                       "abs_effect_of_posterior_mean_same_points": float(e["abs_effect_of_posterior_mean"][i]), "uncertainty_only_abs_effect": float(e["uncertainty_only_abs_effect"][i]),
                       "signed_mean_effect": float(e["signed_mean_effect"][i]), "mc_se": float(e["mc_se_of_expected"][i]), "share_of_draws_at_point_rank": float(e["share_of_draws_at_point_rank"][i]),
                       "archive_expected_abs_effect": a["posterior_expected_absolute_effect"], "archive_point_rank": a["point_rank"], "archive_rank_interval": a["rank_interval"]}
        eff[f"{arm}_{resp}"] = {"parameters": rec, "max_relative_difference_from_archive": worst, "ranks_and_intervals_identical_to_archive": bool(rank_same)}
        print(f"effects {arm}_{resp:8s} reproduce archive: max rel diff {worst:.2e}, ranks and intervals identical {rank_same} ({time.time() - t0:.0f} s)")
out["effects_reproduction"] = eff

# ------------------------------------------------------------------ controlled duration contrasts (SI Section S8, Table S7)
dur = {}
for arm in ARMS:
    for resp, scale in (("rmst", 1.0), ("logR", 1e-3), ("logRPSY", 1e-3), ("p05", 1.0), ("frac_op", 100.0)):
        g = load(arm, resp); is_log = RESP[resp][1]
        means = {}
        for lv, hrs in ((0.0, 2), (0.5, 3), (1.0, 4)):
            Ul = U.copy(); Ul[:, HOURS] = lv
            means[hrs] = float(original_mean(g, Ul, is_log).mean() * scale)
        dur[f"{arm}_{resp}"] = {**{f"{h}h": v for h, v in means.items()}, "4h_minus_2h": means[4] - means[2]}
        print(f"duration {arm}_{resp:8s} 2 h {means[2]:.5g} 3 h {means[3]:.5g} 4 h {means[4]:.5g} diff {means[4] - means[2]:.5g}")
out["controlled_duration"] = dur
out["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
io.open(os.path.join(OUTDIR, "fit_models.json"), "w", encoding="utf-8").write(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
print("wrote", os.path.join(OUTDIR, "fit_models.json"))
