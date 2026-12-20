# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/step_check_refit/v3_part_B_on_refit.py
# original sha256 178240fd4332b5e68fec896eb8412f2e1ea2f5c61cbc00c02f7026e1773e1895
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
# COPY of _ops/review_loop2_20261003/verify/v3_reviewer_diagnostics.py (sha256 of the original recorded in STEP_CHECK_NOTE.txt) with ONE line changed: FIT points at the strict refit. Run only part B. Writes its own v3_result.json in this folder.
r"""Review loop 2, reviewer diagnostics V3 (Sensitivity 10, DELL-17, 2026-10-03). DIAGNOSTICS, NOT REGISTERED RESULTS of the
campaign: they probe how far the companion's reported numbers depend on choices the text says were not tested, using only
the saved final models and the archived run summaries. No simulation is run. Parts C and D continue an optimizer from a
stored solution; those continued models are written to a diagnostics folder and replace nothing.

  A  optimizer state of the 12 final models: projected-gradient norm at the stored hyperparameters, start-to-end movement
  B  stability of the Table 3 statistic (restricted mean service life) to the difference step, the evaluation settings,
     the number of draws and the random seed
  C  continuation of L-BFGS-B from the stored solution with a tight tolerance and the same bounds (selected models)
  D  the same continuation for the primary model with the signal and length-scale bounds relaxed
  E  posterior means outside the physical range on the 8,192-setting population; duration means with and without clipping
  F  recorded run-level sampling variance of the revenue responses and the operating share against the learned constants

    _env\gpcam_env\Scripts\python.exe "SAGE/SAGE SENSITIVITY/_ops/review_loop2_20261003/verify/v3_reviewer_diagnostics.py" [A B C D E F]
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
from scipy.optimize import minimize
from scipy.stats import qmc

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.environ["OE_OUTDIR"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SENS = os.environ["OE_SENS"]
CAMP = os.path.join(SENS, "gp_6100_total_loss_20260929")
FIT = os.environ["OE_FIT"]   # THE ONE CHANGE: the strict refit (Sage 27, 2026-10-05, FROM-DELL17-870 item 2)
sys.path.insert(0, os.path.join(SENS, "gp_replacement_20260923"))
OUTD = os.path.join(HERE, "diagnostic_models"); os.makedirs(OUTD, exist_ok=True)
ARMS = ("static", "evolving")
RESP = {"rmst": ("rmst_years", False, 0.15, "var_rmst_years"), "sd": ("sd_life_years", False, 0.25, "var_sd_life_years"),
        "p05": ("p05_life_years", False, 0.25, "var_p05_life_years"), "logR": ("mean_revenue_usd", True, 0.15, None),
        "frac_op": ("frac_operating_at_horizon", False, 0.25, None), "logRPSY": ("revenue_per_service_year_usd", True, 0.15, None)}
Z95 = 1.959964
D = json.load(io.open(os.path.join(CAMP, "DESIGN.json"), encoding="utf-8"))
BOX = json.load(io.open(os.path.join(CAMP, "BOX_6100_RULED.json"), encoding="utf-8"))["coordinates"]
names = D["coordinate_order"]; HOURS = names.index("num_discharge_hours"); ND = len(names)
parts = set(sys.argv[1:]) or set("ABCDEF")
res_path = os.path.join(HERE, "v3_result.json")
out = json.load(io.open(res_path, encoding="utf-8")) if os.path.exists(res_path) else {}


def save():
    io.open(res_path, "w", encoding="utf-8").write(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))


def to_unit(c, v):
    if "levels" in c:
        return c["levels"].index(v) / (len(c["levels"]) - 1)
    lo, hi = c["bounds"]
    return (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) if c.get("log") else (v - lo) / (hi - lo)


def rows(arm, role):
    pts = sorted([p for p in D["points"] if p["role"] == role and (role == "val" or p["index"] < 600)], key=lambda p: p["index"])
    X, Y, V, raw = [], {k: [] for k in RESP}, {k: [] for k in RESP}, []
    for p in pts:
        S = json.load(io.open(os.path.join(os.environ["OE_RUNS_ROOT"], f"runs_{arm}", f"summary_{arm}_{p['name']}.json"), encoding="utf-8"))["responses"]
        raw.append(S)
        X.append([to_unit(BOX[nm], p["coordinates"][nm]) for nm in names])
        for k, (field, is_log, _, vfield) in RESP.items():
            Y[k].append(math.log(S[field]) if is_log else S[field]); V[k].append(S[vfield] if vfield else float("nan"))
    return np.array(X), {k: np.array(v) for k, v in Y.items()}, {k: np.array(v) for k, v in V.items()}, raw


def load(arm, resp, kind="final"):
    with open(os.path.join(FIT, "models", f"{arm}_{resp}_{kind}.pkl"), "rb") as fh:
        return pickle.load(fh)


def latent(g, X, chunk=512):
    m, v = [], []
    for i in range(0, len(X), chunk):
        xb = X[i:i + chunk]
        m.append(np.asarray(g.posterior_mean(xb)["m(x)"], float).ravel()); v.append(np.asarray(g.posterior_covariance(xb, variance_only=True)["v(x)"], float).ravel())
    return np.concatenate(m), np.maximum(np.concatenate(v), 0.0)


def bounds(sig_hi=100.0, len_hi=10.0):
    return np.array([[1e-3, sig_hi]] + [[0.02, len_hi]] * ND + [[1e-6, 1.0]])


def proj_grad(h, grad, b):
    """Projected gradient of the objective being MINIMIZED (negative log likelihood): zero components that push against an active bound."""
    pg = grad.copy()
    for i in range(len(h)):
        if h[i] <= b[i, 0] * (1 + 1e-9) and grad[i] > 0:
            pg[i] = 0.0
        if h[i] >= b[i, 1] * (1 - 1e-9) and grad[i] < 0:
            pg[i] = 0.0
    return pg


def blocks(Us, h):
    B, du = [], []
    for i in range(ND):
        A, Bq = Us.copy(), Us.copy()
        if i == HOURS:
            A[:, i], Bq[:, i] = 0.0, 1.0; d = np.ones(len(Us))
        else:
            A[:, i] = np.clip(Us[:, i] - h, 0, 1); Bq[:, i] = np.clip(Us[:, i] + h, 0, 1); d = Bq[:, i] - A[:, i]
        B += [A, Bq]; du.append(d)
    return np.vstack(B), du


def midranks_desc(a):
    greater = a[..., None, :] > a[..., :, None]; tied = a[..., None, :] == a[..., :, None]
    return 1.0 + greater.sum(axis=-1) + (tied.sum(axis=-1) - 1) / 2.0


def effect_stats(g, is_log, Us, h=0.01, n_draws=200, seed=20260936):
    X, du = blocks(Us, h)
    m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
    cov = g.posterior_covariance(X, variance_only=False)
    S = np.asarray(cov.get("S", cov.get("S(x)")), float); S = (S + S.T) / 2 + 1e-10 * np.eye(len(m))
    Z = m[None, :] + (np.linalg.cholesky(S) @ np.random.default_rng(seed).standard_normal((len(m), n_draws))).T
    Zo = np.exp(Z) if is_log else Z; mo = np.exp(m) if is_log else m
    n = len(Us); st = np.empty((n_draws, ND)); mean_stat = np.empty(ND); unc = np.empty(ND)
    for i in range(ND):
        a0, b0 = 2 * i * n, 2 * i * n + n
        sg = (Zo[:, b0:b0 + n] - Zo[:, a0:a0 + n]) / du[i][None, :]
        st[:, i] = np.abs(sg).mean(axis=1); mean_stat[i] = np.abs((mo[b0:b0 + n] - mo[a0:a0 + n]) / du[i]).mean()
        unc[i] = np.abs(sg - sg.mean(axis=0, keepdims=True)).mean()
    e = st.mean(axis=0); dr = midranks_desc(st); lo, hi = np.quantile(dr, [0.05, 0.95], axis=0, method="inverted_cdf")
    return {"effect": e, "rank": midranks_desc(e), "lo": lo, "hi": hi, "of_mean": mean_stat, "uncertainty_only": unc}


def holdout_score(g, arm, resp, data):
    Xva, Yva, Vva, _ = data[arm]["val"]
    m, v = latent(g, Xva); h = np.asarray(g.hyperparameters, float)
    vh = Vva[resp] if RESP[resp][3] else 0.0
    y = Yva[resp]; sp = np.sqrt(v + h[-1] + vh)
    return {"rmse_over_sd": float(np.sqrt(np.mean((m - y) ** 2)) / np.std(y, ddof=1)), "coverage": float((np.abs(y - m) <= Z95 * sp).mean())}


U = qmc.Sobol(d=ND, scramble=True, seed=20260930).random(8192)
U[:, HOURS] = np.minimum(np.floor(U[:, HOURS] * 3), 2) / 2.0
data = {arm: {"tr": rows(arm, "tr"), "val": rows(arm, "val")} for arm in ARMS}

# ---------------------------------------------------------------- A
if "A" in parts:
    A = {}
    b = bounds()
    for arm in ARMS:
        for resp in RESP:
            g = load(arm, resp); h = np.asarray(g.hyperparameters, float)
            rec = json.load(io.open(os.path.join(FIT, f"fit_{arm}_{resp}_final.json"), encoding="utf-8"))
            ll = float(g.log_likelihood(h)); gr = np.asarray(g.neg_log_likelihood_gradient(h), float)
            pg = proj_grad(h, gr, b)
            kept = rec["attempts"][rec["kept_attempt"]]
            start = np.asarray(kept["start"], float); end = np.asarray(kept["end"], float)
            A[f"{arm}_{resp}"] = {"loglik_recomputed": ll, "loglik_recorded": rec["objective_loglik"], "projected_gradient_inf_norm": float(np.abs(pg).max()),
                                  "projected_gradient_by_hyperparameter": pg, "raw_gradient": gr, "kept_nit": kept["nit"], "kept_nfev": kept["nfev"], "kept_message": kept["message"],
                                  "start_length_scales": start[1:-1], "end_length_scales": end[1:-1], "start_signal": float(start[0]), "end_signal": float(end[0]),
                                  "length_scales_all_equal_to_3_figures": bool(np.ptp(end[1:-1]) / end[1:-1].mean() < 5e-3),
                                  "all_attempts": [{"loglik": a["objective_loglik"], "nit": a["nit"], "message": a["message"][:60], "start_ls_range": [float(min(a["start"][1:-1])), float(max(a["start"][1:-1]))],
                                                    "end_ls_range": [float(min(a["end"][1:-1])), float(max(a["end"][1:-1]))]} for a in rec["attempts"]]}
            print(f"A {arm}_{resp:8s} loglik {ll:10.3f} (recorded {rec['objective_loglik']:10.3f}) projected |grad|_inf {np.abs(pg).max():9.3g} nit {kept['nit']:3d} start ls [{start[1:-1].min():.3g}, {start[1:-1].max():.3g}] end ls [{end[1:-1].min():.3g}, {end[1:-1].max():.3g}] equal {A[f'{arm}_{resp}']['length_scales_all_equal_to_3_figures']}", flush=True)
    out["A_optimizer_state"] = A; save()

# ---------------------------------------------------------------- B
if "B" in parts:
    B = {}
    for arm in ARMS:
        g = load(arm, "rmst")
        base = effect_stats(g, False, U[:128])
        variants = {"base h=0.01, settings 0-127, 200 draws, seed 20260936": base}
        for hh in (0.0025, 0.005, 0.02, 0.05):
            variants[f"h={hh}"] = effect_stats(g, False, U[:128], h=hh)
        variants["settings 128-255"] = effect_stats(g, False, U[128:256])
        variants["settings 256-383"] = effect_stats(g, False, U[256:384])
        variants["settings 0-255"] = effect_stats(g, False, U[:256])
        variants["1000 draws"] = effect_stats(g, False, U[:128], n_draws=1000)
        for sd in (1, 2, 3):
            variants[f"seed {sd}"] = effect_stats(g, False, U[:128], seed=sd)
        rec = {}
        for k, v in variants.items():
            order = [names[i] for i in np.argsort(v["rank"])]
            rec[k] = {"effects": {names[i]: float(v["effect"][i]) for i in range(ND)}, "ranks": {names[i]: float(v["rank"][i]) for i in range(ND)},
                      "intervals": {names[i]: [float(v["lo"][i]), float(v["hi"][i])] for i in range(ND)}, "order": order,
                      "of_mean": {names[i]: float(v["of_mean"][i]) for i in range(ND)}, "uncertainty_only": {names[i]: float(v["uncertainty_only"][i]) for i in range(ND)},
                      "max_relative_change_from_base": float(np.max(np.abs(v["effect"] / base["effect"] - 1))), "same_point_ranks_as_base": bool(np.array_equal(v["rank"], base["rank"])),
                      "same_intervals_as_base": bool(np.array_equal(v["lo"], base["lo"]) and np.array_equal(v["hi"], base["hi"]))}
            print(f"B {arm} {k:55s} max rel change {rec[k]['max_relative_change_from_base']:.3f} ranks same {rec[k]['same_point_ranks_as_base']} intervals same {rec[k]['same_intervals_as_base']} | bottom four {order[-4:]}", flush=True)
        B[arm] = rec
    out["B_effect_stability_rmst"] = B; save()

# ---------------------------------------------------------------- C and D
def continue_fit(arm, resp, b, tag, maxiter=250):
    g = load(arm, resp); is_log = RESP[resp][1]
    h0 = np.clip(np.asarray(g.hyperparameters, float), b[:, 0], b[:, 1])
    ll0 = float(g.log_likelihood(h0))
    before = {"score": holdout_score(g, arm, resp, data), "eff": effect_stats(g, is_log, U[:128])}
    t0 = time.time()
    r = minimize(lambda h: -float(g.log_likelihood(h)), h0, jac=lambda h: np.asarray(g.neg_log_likelihood_gradient(h), float), method="L-BFGS-B", bounds=b,
                 options={"maxiter": maxiter, "ftol": 1e-12, "gtol": 1e-7, "maxls": 40})
    h1 = np.asarray(r.x, float); g.set_hyperparameters(h1)
    after = {"score": holdout_score(g, arm, resp, data), "eff": effect_stats(g, is_log, U[:128])}
    pg = proj_grad(h1, np.asarray(g.neg_log_likelihood_gradient(h1), float), b)
    with open(os.path.join(OUTD, f"DIAGNOSTIC_{tag}_{arm}_{resp}.pkl"), "wb") as fh:
        pickle.dump(g, fh)
    rec = {"loglik_before": ll0, "loglik_after": float(-r.fun), "gain": float(-r.fun - ll0), "nit": int(r.nit), "message": str(r.message), "seconds": round(time.time() - t0, 1),
           "hyper_before": h0, "hyper_after": h1, "projected_gradient_inf_norm_after": float(np.abs(pg).max()), "bounds_signal_hi": float(b[0, 1]), "bounds_length_hi": float(b[1, 1]),
           "holdout_before": before["score"], "holdout_after": after["score"],
           "effects_before": {names[i]: float(before["eff"]["effect"][i]) for i in range(ND)}, "effects_after": {names[i]: float(after["eff"]["effect"][i]) for i in range(ND)},
           "of_mean_before": {names[i]: float(before["eff"]["of_mean"][i]) for i in range(ND)}, "of_mean_after": {names[i]: float(after["eff"]["of_mean"][i]) for i in range(ND)},
           "uncertainty_only_before": {names[i]: float(before["eff"]["uncertainty_only"][i]) for i in range(ND)}, "uncertainty_only_after": {names[i]: float(after["eff"]["uncertainty_only"][i]) for i in range(ND)},
           "ranks_before": {names[i]: float(before["eff"]["rank"][i]) for i in range(ND)}, "ranks_after": {names[i]: float(after["eff"]["rank"][i]) for i in range(ND)},
           "intervals_after": {names[i]: [float(after["eff"]["lo"][i]), float(after["eff"]["hi"][i])] for i in range(ND)}}
    print(f"{tag} {arm}_{resp:8s} loglik {ll0:.3f} -> {-r.fun:.3f} (+{-r.fun - ll0:.3f}) in {r.nit} it, {rec['seconds']} s | holdout {before['score']['rmse_over_sd']:.4f}/{before['score']['coverage']:.3f} -> {after['score']['rmse_over_sd']:.4f}/{after['score']['coverage']:.3f} | signal {h0[0]:.4g} -> {h1[0]:.4g} | ls " + " ".join(f"{a:.2f}>{c:.2f}" for a, c in zip(h0[1:-1], h1[1:-1])) + f" | noise {h0[-1]:.3g} -> {h1[-1]:.3g}", flush=True)
    print("     effects " + " ".join(f"{names[i][:10]} {before['eff']['effect'][i]:.3g}>{after['eff']['effect'][i]:.3g}" for i in range(ND)), flush=True)
    print("     ranks same " + str(bool(np.array_equal(before["eff"]["rank"], after["eff"]["rank"]))) + " | order after " + str([names[i] for i in np.argsort(after["eff"]["rank"])]), flush=True)
    return rec


if "C" in parts:
    C = out.get("C_continuation_same_bounds", {})
    for arm, resp in (("static", "logRPSY"), ("static", "logR"), ("static", "rmst"), ("static", "frac_op"), ("evolving", "logRPSY"), ("evolving", "rmst")):
        C[f"{arm}_{resp}"] = continue_fit(arm, resp, bounds(), "C_same_bounds")
        out["C_continuation_same_bounds"] = C; save()

if "D" in parts:
    Dd = out.get("D_continuation_relaxed_bounds", {})
    for arm, resp in (("static", "rmst"), ("evolving", "rmst"), ("static", "p05")):
        Dd[f"{arm}_{resp}"] = continue_fit(arm, resp, bounds(sig_hi=1e5, len_hi=1e3), "D_relaxed_bounds")
        out["D_continuation_relaxed_bounds"] = Dd; save()

# ---------------------------------------------------------------- E
if "E" in parts:
    E = {}
    lim = {"rmst": (0.0, 25.0), "p05": (0.0, 25.0), "frac_op": (0.0, 1.0), "sd": (0.0, None)}
    for arm in ARMS:
        for resp, (lo, hi) in lim.items():
            g = load(arm, resp); m, v = latent(g, U)
            below = m < lo; above = (m > hi) if hi is not None else np.zeros(len(m), bool)
            rec = {"share_below": float(below.mean()), "share_above": float(above.mean()), "min": float(m.min()), "max": float(m.max()),
                   "population_mean": float(m.mean()), "population_mean_clipped": float(np.clip(m, lo, hi if hi is not None else np.inf).mean())}
            if resp in ("rmst", "frac_op", "p05"):
                d = {}
                for lv, hrs in ((0.0, 2), (0.5, 3), (1.0, 4)):
                    Ul = U.copy(); Ul[:, HOURS] = lv; ml, _ = latent(g, Ul)
                    d[f"{hrs}h"] = {"mean": float(ml.mean()), "mean_clipped": float(np.clip(ml, lo, hi).mean()), "share_outside": float(((ml < lo) | (ml > hi)).mean())}
                rec["duration_means"] = d
            # holdout predictions
            Xva, Yva, _, _ = data[arm]["val"]; mh, _ = latent(g, Xva)
            out_h = (mh < lo) | ((mh > hi) if hi is not None else False)
            rec["holdout_outside"] = int(out_h.sum()); rec["holdout_largest_excursion"] = float(max((lo - mh).max(), ((mh - hi).max() if hi is not None else -np.inf), 0.0))
            E[f"{arm}_{resp}"] = rec
            print(f"E {arm}_{resp:8s} population below {below.mean():.3f} above {above.mean():.3f} range [{m.min():.3g}, {m.max():.3g}] mean {m.mean():.4g} clipped {rec['population_mean_clipped']:.4g} | holdouts outside {rec['holdout_outside']} largest excursion {rec['holdout_largest_excursion']:.3g}", flush=True)
            if "duration_means" in rec:
                print("     duration means: " + "; ".join(f"{k} {v['mean']:.4g} (clipped {v['mean_clipped']:.4g}, outside {v['share_outside']:.3f})" for k, v in rec["duration_means"].items()), flush=True)
    out["E_physical_range"] = E; save()

# ---------------------------------------------------------------- F
if "F" in parts:
    F = {}
    for arm in ARMS:
        _, _, _, raw = data[arm]["tr"]
        rel_R = np.array([r["var_mean_revenue_usd"] / r["mean_revenue_usd"] ** 2 for r in raw])          # delta method: variance of log(mean revenue)
        rel_P = np.array([r["var_revenue_per_service_year_usd"] / r["revenue_per_service_year_usd"] ** 2 for r in raw])
        vfrac = np.array([r["var_frac_operating_at_horizon"] for r in raw])
        for resp, v in (("logR", rel_R), ("logRPSY", rel_P), ("frac_op", vfrac)):
            g = load(arm, resp); learned = float(np.asarray(g.hyperparameters, float)[-1])
            F[f"{arm}_{resp}"] = {"learned_noise_variance": learned, "recorded_sampling_variance_mean": float(v.mean()), "median": float(np.median(v)), "p05": float(np.percentile(v, 5)),
                                  "p95": float(np.percentile(v, 95)), "max": float(v.max()), "share_of_runs_with_zero_sampling_variance": float((v == 0).mean()),
                                  "ratio_mean_sampling_over_learned": float(v.mean() / learned)}
            print(f"F {arm}_{resp:8s} learned noise variance {learned:.3g} | recorded sampling variance on the modelled scale: mean {v.mean():.3g} median {np.median(v):.3g} p05 {np.percentile(v, 5):.3g} p95 {np.percentile(v, 95):.3g} | mean/learned {v.mean() / learned:.3g} | zero-variance runs {(v == 0).mean():.3f}", flush=True)
    out["F_noise_against_recorded_sampling_variance"] = F; save()
print("done", sorted(parts))
