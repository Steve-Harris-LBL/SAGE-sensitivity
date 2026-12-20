# -*- coding: utf-8 -*-
"""Stage 1b of the GP replacement (ticket 86): rescoring and effects of the static models after DELL-17's plan review.

Consumes the fitted models of stage1_static_fits.py (models/static_<resp>.pkl, unchanged) and its row files, and replaces
the stage-one scoring, population, effects and map with the versions amended after PLAN_REVIEW_407.md:
  C01  population with EQUAL shares of the three admissible discharge durations (thirds of u, not nearest-level rounding),
       realized counts saved;
  C02  predictive coverage (latent posterior variance plus fitted observation variance) beside the latent diagnostic, on the
       modelled scale and the original scale; acceptance states the RMSE criterion and the coverage band separately and
       jointly; optimizer failure reported separately;
  C05  the map's upper class labelled as mean truncated lifetime at the simulation horizon; censor fraction reported
       separately from the C model; out-of-range predictions of the unconstrained scalar models counted and reported,
       not clipped;
  C06  uncertainty of the ranking statistic itself and of ranks, labelled separately from the signed full-range contrast.
The fits are not repeated. Outputs: stage1b_static_summary.json, effects/static_effects_v2.json, predictions/population_u_8192_equal_shares.npy.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage1b_rescore_effects.py"
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpfit_common as gc  # noqa: E402

gc.set_single_thread()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal", "calendar_fade_at_horizon", "k_cyc",
          "vertical_temp_gradient_C", "sigma_manufacturing_quality", "degradation_price_usd_per_unit_fade", "eta_bol"]
UCOLS = ["u_" + p for p in PARAMS]
RANGES = {"container_baseline": (20.0, 30.0), "E_a_cal": (17126.0, 70950.0), "num_discharge_hours": (2.0, 4.0), "beta_cal": (0.92, 1.01), "beta_cyc": (0.5, 1.0),
          "alpha_cal": (0.2, 3.0), "calendar_fade_at_horizon": (0.023640185, 0.0945607398), "k_cyc": (2.2e-05, 8e-05), "vertical_temp_gradient_C": (5.0, 9.0),
          "sigma_manufacturing_quality": (0.0, 0.2), "degradation_price_usd_per_unit_fade": (530000.0, 2120000.0), "eta_bol": (0.92, 0.97)}
I_HOURS, I_PRICE = PARAMS.index("num_discharge_hours"), PARAMS.index("degradation_price_usd_per_unit_fade")
RESPONSES = {"L_mean": (False, 0.15), "L_sd": (False, 0.25), "L_p5": (False, 0.25), "logR": (True, 0.15), "C": (False, 0.25)}
MAP_SEED, N_MAP = 20260914, 2 ** 13
CLASSES = ("below_5", "5_to_19.99", "at_least_19.99_truncated_mean_at_horizon")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def population_equal_shares(n: int) -> tuple[np.ndarray, dict]:
    from scipy.stats import qmc
    U = qmc.Sobol(d=len(PARAMS), scramble=True, seed=MAP_SEED).random(n)
    U[:, I_HOURS] = np.clip(np.floor(U[:, I_HOURS] * 3), 0, 2) / 2.0      # thirds of u -> 2, 3, 4 h in equal shares
    counts = {f"{2 + 2 * lv:g} h": int(np.sum(np.isclose(U[:, I_HOURS], lv))) for lv in (0.0, 0.5, 1.0)}
    return U, counts


def classify(m: np.ndarray) -> np.ndarray:
    return np.where(m < 5.0, CLASSES[0], np.where(m < 19.99, CLASSES[1], CLASSES[2]))


def main() -> int:
    t0 = time.time()
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise      # the stage-one models pickled their noise class under the launching script's __main__
    tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    fits = json.loads((HERE / "models" / "static_fit_records.json").read_text(encoding="utf-8"))    # every job's record, written by stage one before its effects pass
    X, XT = tr[UCOLS].to_numpy(float), te[UCOLS].to_numpy(float)
    models = {r: pickle.load(open(HERE / "models" / f"static_{r}.pkl", "rb")) for r in RESPONSES}
    # the stage-one summary is rebuilt here from the fit records, because the 15:49 launch's own effects pass stalled on
    # unchunked library calls and was stopped at 16:1x; its fits, cross-validation and learning-curve scores are the records
    s1 = {"responses": {}, "learning_curve": {}}
    for resp in RESPONSES:
        fin = fits[f"{resp}_final"]
        s1["responses"][resp] = {"cv_rmse_over_sd_mean": float(np.mean([fits[f"{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                 "cv_rmse_over_sd_folds": [fits[f"{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)],
                                 "kept_success": fin["kept_success"], "kept_nit": fin["kept_nit"], "kept_message": fin["kept_message"], "kept_at_bound": fin["kept_at_bound"],
                                 "fitted_noise_var": fin["hyperparameters"][len(PARAMS) + 1], "test_residual_var": float(fin["held"]["rmse"] ** 2), "attempts": fin["attempts"]}
    for resp in ("L_mean", "logR"):
        s1["learning_curve"][resp] = {str(n): float(np.mean([fits[f"{resp}_lc{n}_{d}"]["held"]["rmse_over_sd"] for d in range(3)])) for n in (150, 300, 450)}
        s1["learning_curve"][resp]["600"] = fits[f"{resp}_final"]["held"]["rmse_over_sd"]
    nmin = 600
    for n in (150, 300, 450, 600):
        if all(s1["learning_curve"][r][str(n)] < RESPONSES[r][1] for r in ("L_mean", "logR")):
            nmin = n; break
    s1["N_min_for_evolving_design"] = nmin
    for split, df, XX in (("train", tr, X), ("test", te, XT)):
        pr = df[["run_name"] + UCOLS].copy()
        for resp in RESPONSES:
            m, s = gc.predict(models[resp], XX)
            pr[f"pred_{resp}"], pr[f"predsd_{resp}"], pr[f"obs_{resp}"] = m, s, df[resp].to_numpy(float)
        pr.to_csv(HERE / "predictions" / f"static_{split}_predictions.csv", index=False)
    out = {"amendments": "PLAN_REVIEW_407.md C01, C02, C05, C06 applied after fitting; fits of stage1_static_fits.py (third launch, 15:49) unchanged; summary rebuilt from models/static_fit_records.json",
           "responses": {}, "effects_file": "effects/static_effects_v2.json"}
    for resp, (is_log, crit) in RESPONSES.items():
        sc = gc.score(is_log, models[resp], XT, te[resp].to_numpy(float), crit)
        fr = s1["responses"][resp]
        out["responses"][resp] = {"test": sc, "optimizer": {"kept_success": fr["kept_success"], "kept_nit": fr["kept_nit"], "kept_message": fr["kept_message"], "kept_at_bound": fr["kept_at_bound"],
                                                            "attempts": [{k: a[k] for k in ("attempt", "success", "status", "nit", "nfev", "objective_loglik", "at_bound", "tol", "maxiter")} for a in fr["attempts"]]},
                                  "cv_rmse_over_sd_mean": fr["cv_rmse_over_sd_mean"], "cv_rmse_over_sd_folds": fr["cv_rmse_over_sd_folds"], "fitted_noise_var": fr["fitted_noise_var"], "test_residual_var": fr["test_residual_var"]}
        log("%-6s test rmse/sd %.3f (crit %.2f, %s)  predictive coverage %.3f (band %s, %s)  latent diag %.3f  optimizer success %s" % (
            resp, sc["rmse_over_sd"], crit, sc["meets_rmse"], sc["picp95_predictive"], sc["coverage_band"], sc["meets_coverage"], sc["picp95_latent_diagnostic"], fr["kept_success"]))
    U, counts = population_equal_shares(N_MAP)
    np.save(HERE / "predictions" / "population_u_8192_equal_shares.npy", U)
    out["population"] = {"generator": "scrambled Sobol, seed 20260914, 8,192 points; discharge hours by thirds of u", "realized_duration_counts": counts,
                         "weighting": "uniform in u for the eleven continuous inputs (uniform in log for the degradation price); equal shares of 2, 3 and 4 h"}
    eff = {}
    for resp, (is_log, crit) in RESPONSES.items():
        log(f"effects v2 for {resp}")
        eff[resp] = gc.effects(is_log, models[resp], U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
    cpred = gc.original_scale_mean(False, models["C"], U)
    for resp in RESPONSES:
        eff[resp]["share_population_predicted_censor_over_5pct"] = float(np.mean(cpred > 0.05))
    (HERE / "effects" / "static_effects_v2.json").write_text(json.dumps(eff, indent=1), encoding="utf-8")
    rows = []
    for resp in RESPONSES:
        for rank, (p, stat) in enumerate(eff[resp]["ranking"], 1):
            pr = eff[resp]["params"][p]; ru = eff[resp]["rank_uncertainty"]["per_parameter"][p]
            signed = pr["full_range_contrast"]["mean_signed"] if "full_range_contrast" in pr else pr["contrast_0_to_1"]["mean_signed"]
            share = pr["full_range_contrast"]["share_positive"] if "full_range_contrast" in pr else pr["contrast_0_to_1"]["share_positive"]
            rows.append({"response": resp, "rank": rank, "rank_p05": ru["rank_p05"], "rank_p95": ru["rank_p95"], "parameter": p, "ranking_stat": pr["ranking_stat_definition"],
                         "ranking_stat_value": stat, "ranking_stat_p05": pr["ranking_stat_draws"]["p05"], "ranking_stat_p95": pr["ranking_stat_draws"]["p95"],
                         "signed_full_range_contrast_mean": signed, "signed_contrast_p05": pr["full_range_mean_effect_draws"]["p05"], "signed_contrast_p95": pr["full_range_mean_effect_draws"]["p95"],
                         "share_positive": share})
    pd.DataFrame(rows).to_csv(HERE / "effects" / "static_ranking_table_v2.csv", index=False)
    # map, relabelled; censoring separate; out-of-range predictions counted, not clipped
    mL = gc.original_scale_mean(False, models["L_mean"], U); cls = classify(mL)
    mt, _ = gc.predict(models["L_mean"], XT); yt = te["L_mean"].to_numpy(float)
    pc, tc = classify(mt), classify(yt)
    Zb = gc.joint_draws(False, models["L_mean"], U[:1024], gc.N_DRAWS, np.random.default_rng(gc.SEED + 9)); band = ((Zb >= 5.0) & (Zb < 19.99)).mean(axis=1)
    oor = {}
    for resp, (is_log, _) in RESPONSES.items():
        m = gc.original_scale_mean(is_log, models[resp], U)
        lo, hi = {"L_mean": (0, 20), "L_sd": (0, None), "L_p5": (0, 20), "logR": (0, None), "C": (0, 1)}[resp]
        oor[resp] = {"below_lower": int(np.sum(m < lo)), "above_upper": int(np.sum(m > hi)) if hi is not None else 0, "min": float(m.min()), "max": float(m.max()), "treatment": "reported, not clipped"}
    thirds = {}
    for i, p in enumerate(PARAMS):
        lo3, hi3 = U[:, i] <= 1 / 3, U[:, i] >= 2 / 3
        thirds[p] = {"band_share_lowest_third": float(np.mean(cls[lo3] == CLASSES[1])), "band_share_highest_third": float(np.mean(cls[hi3] == CLASSES[1])),
                     "below5_highest_third": float(np.mean(cls[hi3] == CLASSES[0])), "at_horizon_lowest_third": float(np.mean(cls[lo3] == CLASSES[2]))}
    out["map"] = {"target": "fleet mean TRUNCATED module lifetime predicted by the direct static GP; the upper class means the predicted mean is at or beyond 19.99 years, "
                            "which identifies neither each censored module nor an unrestricted lifetime",
                  "shares": {k: float(np.mean(cls == k)) for k in CLASSES}, "band_share_draws_p05_p95": [float(np.percentile(band, 5)), float(np.percentile(band, 95))],
                  "median_predicted_L_mean_years": float(np.median(mL)), "censoring_from_C_model": {"mean_predicted_censor_frac": float(cpred.mean()), "share_points_over_5pct": float(np.mean(cpred > 0.05)), "share_points_over_50pct": float(np.mean(cpred > 0.5))},
                  "test_classification_confusion": {f"recorded_{a}__predicted_{b}": int(np.sum((tc == a) & (pc == b))) for a in CLASSES for b in CLASSES},
                  "test_classification_agreement": float(np.mean(pc == tc)), "out_of_range_predictions_on_population": oor, "thirds": thirds}
    rk = {resp: [p for p, _ in eff[resp]["ranking"]] for resp in RESPONSES}
    lc = s1["learning_curve"]
    out["learning_curve"] = lc; out["N_min_for_evolving_design"] = s1["N_min_for_evolving_design"]
    out["holdout_note"] = ("The 60 validation runs are retained holdouts with prior diagnostic use (the campaign's kernel and noise comparisons, companion SI) and were also "
                           "used by this work's learning curve to choose the evolving design size; they never entered training or cross-validation, and model selection "
                           "used five-fold cross-validation on the 600 only. They are not 'untouched' (PLAN_REVIEW_407.md C03).")
    out["predictions_scored"] = {
        "P1_static_Lmean_rmse_criterion": {"rmse_over_sd": out["responses"]["L_mean"]["test"]["rmse_over_sd"], "held": out["responses"]["L_mean"]["test"]["meets_rmse"],
                                           "predictive_coverage_separately": out["responses"]["L_mean"]["test"]["picp95_predictive"]},
        "P2_logR_rmse_within_10pct_of_17845": {"rmse_original": out["responses"]["logR"]["test"].get("rmse_original"), "held": bool(abs(out["responses"]["logR"]["test"].get("rmse_original", 1e9) / 17845.0 - 1) <= 0.10)},
        "P3_anchor_first_for_Lmean_and_R": {"first_Lmean": rk["L_mean"][0], "first_R": rk["logR"][0], "held": bool(rk["L_mean"][0] == "calendar_fade_at_horizon" and rk["logR"][0] == "calendar_fade_at_horizon")},
        "P4_sigma_top2_for_Lsd_and_outside_top5_for_Lmean": {"rank_Lsd": rk["L_sd"].index("sigma_manufacturing_quality") + 1, "rank_Lmean": rk["L_mean"].index("sigma_manufacturing_quality") + 1,
                                                             "held": bool(rk["L_sd"].index("sigma_manufacturing_quality") < 2 and rk["L_mean"].index("sigma_manufacturing_quality") >= 5)},
        "P5_learning_curve_300_Lmean_450_logR": {"curve": lc, "held": bool(lc["L_mean"]["300"] < 0.15 and lc["logR"]["450"] < 0.15 and lc["logR"]["300"] >= 0.15)}}
    out["seconds"] = round(time.time() - t0, 1); out["machine"] = os.environ.get("COMPUTERNAME", "")
    (HERE / "stage1b_static_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage1b_rescore_effects.py finished in {out['seconds']:.0f} s on the unchanged stage-one models: population {counts}; "
                 + "; ".join(f"{r} rmse/sd {out['responses'][r]['test']['rmse_over_sd']:.3f} predcov {out['responses'][r]['test']['picp95_predictive']:.3f} meets {out['responses'][r]['test']['meets']}" for r in RESPONSES) + "\n")
    log(f"done in {out['seconds']:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
