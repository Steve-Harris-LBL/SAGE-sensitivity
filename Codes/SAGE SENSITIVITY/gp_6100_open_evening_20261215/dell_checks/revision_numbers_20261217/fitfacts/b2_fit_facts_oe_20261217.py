# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE SENSITIVITY/_ops/claude_review3_20261003/verify/b2_fit_facts.py
# original sha256 ccfd9533802985930ab1374746450da9e3009671c1c26cf7ca419cad653b476f
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
r"""Review loop 2, V8: facts read straight from the registered fit archive (no model is loaded, nothing is refitted).

A  optimizer records of the 12 final models: iterations kept, termination message, final log-likelihood of each of the three starts
B  hyperparameters at or within 0.5% of an optimization bound
C  holdout posterior means outside the physical range of the response (archived prediction rows)
D  pooled five-fold cross-validation scores from the archived fold prediction rows
E  holdout scores of the six noise-comparison fits
F  the archive's own mean absolute effect of the POSTERIOR MEAN over 8,192 settings, beside the tabulated posterior expected
   absolute effect (200 joint draws at 128 settings)

    _env\dv\Scripts\python.exe "SAGE/SAGE SENSITIVITY/_ops/review_loop2_20261003/verify/v8_archive_facts.py"
"""
import io
import json
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SENS = os.environ["OE_SENS"]
FIT_NAME = os.environ.get("SENS_FIT_NAME", "first_block_20261003_094347")
OUTDIR = os.environ["OE_OUTDIR"]
os.makedirs(OUTDIR, exist_ok=True)
FIT = os.path.join(os.environ.get("SENS_FITS_DIR", os.path.join(SENS, "gp_6100_total_loss_20260929", "fits")), FIT_NAME)
print("fit folder:", FIT, "| outputs:", OUTDIR, flush=True)
RESP = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
CRIT = {"rmst": 0.15, "p05": 0.25, "sd": 0.25, "logR": 0.15, "frac_op": 0.25, "logRPSY": 0.15}
BOUNDS = {"signal": (1e-3, 100.0), "length": (0.02, 10.0), "noise": (1e-6, 1.0)}
COORDS = ["container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope",
          "sigma_manufacturing_quality", "degradation_price_ratio", "eta_bol"]


def load(name):
    return json.load(io.open(os.path.join(FIT, name), encoding="utf-8"))


def near(v, b):
    return bool(abs(v - b) <= 0.005 * abs(b))


out = {"A_optimizer": {}, "B_bounds": {}, "C_physical_range": {}, "D_cross_validation": {}, "E_noise_comparison": {}, "F_posterior_mean_effects": {}}
for arm in ("static", "evolving"):
    for r in RESP:
        key = f"{arm}_{r}"
        d = load(f"fit_{key}_final.json")
        h = np.asarray(d["hyperparameters"], float)
        lls = [a["objective_loglik"] for a in d["attempts"]]
        out["A_optimizer"][key] = {"kept_nit": d["kept_nit"], "kept_message": d["kept_message"], "nit_all_starts": [a["nit"] for a in d["attempts"]], "maxiter": d["attempts"][0].get("maxiter", (d["attempts"][0].get("stopping") or {}).get("maxiter")),
                                   "tol": d["attempts"][0].get("tol", (d["attempts"][0].get("stopping") or {}).get("tol")), "stopping": d["attempts"][0].get("stopping"), "loglik_all_starts": lls, "loglik_kept": d["objective_loglik"],
                                   "gap_kept_to_second_best": float(sorted(lls)[-1] - sorted(lls)[-2]), "length_scales": h[1:11].tolist(),
                                   "all_length_scales_equal_to_3_sig": bool(len({f"{x:.3g}" for x in h[1:11]}) == 1)}
        out["B_bounds"][key] = {"signal": float(h[0]), "signal_at_upper_bound": near(h[0], BOUNDS["signal"][1]), "noise": float(h[-1]), "noise_at_floor": near(h[-1], BOUNDS["noise"][0]),
                                "length_scales_at_upper_bound": [COORDS[i] for i in range(10) if near(h[1 + i], BOUNDS["length"][1])], "archive_flag_kept_at_bound": d["kept_at_bound"]}
        m = np.asarray(d["held_pred"]["m"], float)
        if r in ("rmst", "p05"):
            above, below, rng_ = int((m > 25).sum()), int((m < 0).sum()), "0 to 25 years"
        elif r == "frac_op":
            above, below, rng_ = int((m > 1).sum()), int((m < 0).sum()), "0 to 1"
        elif r == "sd":
            above, below, rng_ = 0, int((m < 0).sum()), "nonnegative"
        else:
            above, below, rng_ = 0, 0, "log scale, unbounded"
        out["C_physical_range"][key] = {"n_holdouts": int(len(m)), "n_posterior_mean_outside": above + below, "range": rng_, "n_above_upper": above, "n_below_zero": below,
                                        "max": float(m.max()), "min": float(m.min())}
        # D pooled CV: every training row is held out exactly once across the five folds
        ms, ss, ys, vs, nv, fold_cov, fold_n, fold_err = [], [], [], [], [], [], [], []
        for k in range(5):
            c = load(f"fit_{key}_cv{k}.json")
            hp = c["held_pred"]
            ms += hp["m"]; ss += hp["s"]; ys += hp["y"]
            nv += [hp["noise_var"]] * len(hp["m"])
            vs += (hp["v"] if hp["v"] is not None else [0.0] * len(hp["m"]))
            fold_cov.append(c["held"]["picp95_predictive"]); fold_n.append(len(hp["m"])); fold_err.append(c["held"]["rmse_over_sd"])
        ms, ss, ys, vs, nv = (np.asarray(a, float) for a in (ms, ss, ys, vs, nv))
        pred_sd = np.sqrt(ss ** 2 + nv + vs)
        rmse = float(np.sqrt(np.mean((ms - ys) ** 2)))
        sd = float(np.std(ys, ddof=1))
        cov = float(np.mean(np.abs(ms - ys) <= 1.959964 * pred_sd))
        out["D_cross_validation"][key] = {"n": int(len(ms)), "pooled_rmse_over_sd": rmse / sd, "pooled_coverage": cov, "criterion": CRIT[r], "meets_error_criterion": bool(rmse / sd < CRIT[r]),
                                          "archive_fold_coverage_weighted": float(np.average(fold_cov, weights=fold_n)), "fold_rmse_over_sd": fold_err,
                                          "holdout_rmse_over_sd": d["held"]["rmse_over_sd"], "holdout_coverage": d["held"]["picp95_predictive"]}
        if r in ("rmst", "p05", "sd"):
            o = load(f"fit_{key}_final_onenoise.json")
            out["E_noise_comparison"][key] = {"one_constant_rmse_over_sd": o["held"]["rmse_over_sd"], "one_constant_coverage": o["held"]["picp95_predictive"], "one_constant_meets": o["held"]["meets"],
                                              "one_constant_learned_noise": o["hyperparameters"][-1], "primary_rmse_over_sd": d["held"]["rmse_over_sd"], "primary_coverage": d["held"]["picp95_predictive"],
                                              "primary_meets": d["held"]["meets"]}
        if r != "sd":
            e = load(f"effects_{key}.json")
            rec = {}
            for c in COORDS:
                p = e["params"][c]
                draws = p.get("ranking_stat_draws")
                rec[c] = {"posterior_mean_abs_effect_8192": p["ranking_stat_mean_abs_per_range"], "definition": p["ranking_stat_definition"],
                          "ranking_stat_draws": {k2: v2 for k2, v2 in draws.items() if not isinstance(v2, (list, dict))} if isinstance(draws, dict) else None}
            out["F_posterior_mean_effects"][key] = {"population_size": e["population_size"], "params": rec}
io.open(os.path.join(OUTDIR, "fit_facts.json"), "w", encoding="utf-8").write(json.dumps(out, indent=1))
print("A optimizer (kept nit | loglik of three starts | all ls equal)")
for k, v in out["A_optimizer"].items():
    print(f"  {k:17s} nit {v['kept_nit']:3d} of max {v['maxiter']} tol {v['tol']} | {[round(x, 1) for x in v['loglik_all_starts']]} | equal ls {v['all_length_scales_equal_to_3_sig']} | {v['kept_message']}")
print("B bounds")
for k, v in out["B_bounds"].items():
    print(f"  {k:17s} signal {v['signal']:.4g} at upper {v['signal_at_upper_bound']} | noise {v['noise']:.3g} floor {v['noise_at_floor']} | ls at 10: {v['length_scales_at_upper_bound']} | archive flag {v['archive_flag_kept_at_bound']}")
print("C physical range (holdout posterior means)")
for k, v in out["C_physical_range"].items():
    print(f"  {k:17s} outside {v['n_posterior_mean_outside']:2d} of {v['n_holdouts']} ({v['range']}); above {v['n_above_upper']} below0 {v['n_below_zero']} max {v['max']:.3f} min {v['min']:.3f}")
print("D pooled CV vs holdout")
for k, v in out["D_cross_validation"].items():
    print(f"  {k:17s} CV {v['pooled_rmse_over_sd']:.4f}/{v['pooled_coverage']:.3f} (archive fold-weighted coverage {v['archive_fold_coverage_weighted']:.3f}) crit {v['criterion']} meets {v['meets_error_criterion']} | holdout {v['holdout_rmse_over_sd']:.4f}/{v['holdout_coverage']:.3f}")
print("E noise comparison")
for k, v in out["E_noise_comparison"].items():
    print(f"  {k:17s} one constant {v['one_constant_rmse_over_sd']:.4f}/{v['one_constant_coverage']:.3f} meets {v['one_constant_meets']} noise {v['one_constant_learned_noise']:.3g} | primary {v['primary_rmse_over_sd']:.4f}/{v['primary_coverage']:.3f} meets {v['primary_meets']}")
print("F ranking_stat_draws scalar fields:", out["F_posterior_mean_effects"]["static_rmst"]["params"]["calendar_loss_scale"]["ranking_stat_draws"])
for k, v in out["F_posterior_mean_effects"].items():
    print(" ", k, {c[:10]: round(p["posterior_mean_abs_effect_8192"], 4) for c, p in v["params"].items()})
