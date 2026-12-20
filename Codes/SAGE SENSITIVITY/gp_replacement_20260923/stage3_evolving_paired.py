# -*- coding: utf-8 -*-
"""Stage 3 of the GP replacement (ticket 86): the evolving scenario and the paired comparison (PLAN.md Sections 3 to 7, 9).
Revised 2026-09-24 after FROM-DELL17-687 (five points, all addressed here; the interim run of 13:30 on 407 training fleets and its
artifacts are preserved untouched under their earlier names).

Reads the evolving campaign's per-module archives in evolving_runs/ (fleet_evo_<static run>.csv, written by the static driver's
run_sage under price_model basis) and the static rows built by stage one (predictions/static_train_rows.csv and static_test_rows.csv).
Builds SIX responses for every completed evolving run: fleet mean truncated lifetime, its within-fleet SD, fifth percentile, log fleet
mean lifetime net revenue, censored fraction, and log revenue per service year in the manuscript's definition (fleet mean revenue over
fleet mean truncated lifetime, the ratio of fleet means; FROM-DELL17-687 point 2). Pairs each with its static run, fits the evolving
models on the completed TRAINING coordinates (validation coordinates never enter training), scores them on the completed validation
coordinates, computes effects and coherent rank intervals on the same 8,192-point population as the static fits, classifies the
lifetime-band map, and reports the paired comparison directly (completed pairs) and through the two models on the population,
validated on the withheld pairs with the SAME estimator at the pairs as on the population (point 1: for log responses the lognormal
mean exp(mu + v/2) with the latent variance at both places; the earlier version used exp(mu) at the pairs).

Static models used in the modelled comparison are declared per response with their validation status (point 5): the stage-one
static_<resp>.pkl for mean lifetime (FAILED 0.175 of SD on the holdouts; the R1-selected variant differs from it by a declared noise
floor and scored 0.1716, not better, so the registered stage-one model is the one used), spread (FAILED 0.479), fifth percentile
(met) and log revenue (met); and for revenue per service year the only model of the manuscript's definition,
static_remed_RPSY_ratio_of_means_log.pkl from stage R1 (FAILED 0.2201). A modelled comparison that rests on a failed model is
labelled diagnostic in the summary.

Every execution is archived whole (point 3) under stage3_runs/n<train count>_<timestamp>/: the evolving models, fit records,
training and test rows with run identities, holdout predictions per response (point 4: run identities, latent moments, fitted
noise, original-scale estimates), the paired data, the summary, and a manifest with the sha256 of every evolving summary file used,
of the static model files used, and of this script and gpfit_common.py. Nothing is written to the earlier shared paths
(models/evolving_*.pkl, predictions/evolving_*_rows.csv, predictions/paired_runs.csv) any more; only the summary copies
stage3_evolving_summary_n<N>.json and stage3_evolving_summary_latest.json stay at the top level, each naming its archive folder.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage3_evolving_paired.py" --workers 3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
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
# response -> (log model, criterion). logRPSY is the manuscript's definition: log(fleet mean revenue / fleet mean truncated lifetime)
RESPONSES = {"L_mean": (False, 0.15), "L_sd": (False, 0.25), "L_p5": (False, 0.25), "logR": (True, 0.15), "C": (False, 0.25), "logRPSY": (True, 0.15)}
ORIGINAL_OF = {"logR": "R", "logRPSY": "RPSY"}          # original-scale column of a log response
HORIZON = 20.0
EXPECTED_LIVE = {"notebook_sha256_16": "F15D9854239D2FFC", "params_sha256_16": "F478D8221944EB1D"}
# static models of record for the modelled paired comparison (FROM-DELL17-687 point 5)
STATIC_MODELS = {"L_mean": ("models/static_L_mean.pkl", "stage one; FAILED its criterion (holdout 0.175 of SD against 0.15, coverage 0.917); the R1-selected variant static_remed_L_mean_floor1e-2.pkl differs by a declared noise floor and scored 0.1716, not better"),
                 "L_sd": ("models/static_L_sd.pkl", "stage one; FAILED (0.479 against 0.25); the R1-selected variant scored 0.4886, not better"),
                 "L_p5": ("models/static_L_p5.pkl", "stage one; met (0.188 against 0.25)"),
                 "logR": ("models/static_logR.pkl", "stage one; met (0.145 against 0.15)"),
                 "logRPSY": ("models/static_remed_RPSY_ratio_of_means_log.pkl", "stage R1, the only model of the manuscript's definition; FAILED (0.2201 against 0.15)")}
Z95 = 1.959964


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def evolving_rows(static: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    runs = HERE / "evolving_runs"
    rows, used = [], {}
    for _, s in static.iterrows():
        rn = "evo_" + s["run_name"]
        fj, sj = runs / f"fleet_{rn}.csv", runs / f"summary_{rn}.json"
        if not (fj.exists() and sj.exists()):
            continue
        meta = json.loads(sj.read_text(encoding="utf-8"))
        for k, v in EXPECTED_LIVE.items():
            if meta.get(k) != v:
                raise SystemExit(f"REFUSING: {rn} records {k}={meta.get(k)}, not the guaranteed pair")
        if meta.get("price_model") != "basis" or meta.get("hourly_records_kept") != 0:
            raise SystemExit(f"REFUSING: {rn} did not run with price_model basis and hourly_records_kept 0: {meta.get('price_model')}, {meta.get('hourly_records_kept')}")
        f = pd.read_csv(fj)
        life = np.minimum(f["lifespan_years"].to_numpy(float), HORIZON); rev = f["revenue"].to_numpy(float)
        if len(life) != 100:
            raise SystemExit(f"REFUSING: {rn} has {len(life)} modules")
        rows.append({"run_name": rn, "static_run_name": s["run_name"], "L_mean": float(life.mean()), "L_sd": float(life.std(ddof=1)),
                     "L_p5": float(np.percentile(life, 5)), "R": float(rev.mean()), "logR": float(np.log(rev.mean())), "C": float(np.mean(life >= HORIZON - 1e-9)),
                     "RPSY": float(rev.mean() / life.mean()), "logRPSY": float(np.log(rev.mean() / life.mean())),
                     "seconds": meta.get("seconds"), **{c: float(s[c]) for c in UCOLS}})
        used[rn] = {"summary_sha256_16": sha16(sj), "fleet_sha256_16": sha16(fj)}
    return pd.DataFrame(rows), used


def population() -> np.ndarray:
    p = HERE / "predictions" / "population_u_8192_equal_shares.npy"      # the C01-corrected population written by stage1b
    return np.load(p)


def classify(m: np.ndarray) -> np.ndarray:
    return np.where(m < 5.0, "below_5", np.where(m < 19.99, "5_to_19.99", "at_least_19.99"))


def paired_stats(dv: np.ndarray, label: str) -> dict:
    return {"label": label, "n": int(len(dv)), "mean": float(dv.mean()), "median": float(np.median(dv)), "p05": float(np.percentile(dv, 5)),
            "p95": float(np.percentile(dv, 95)), "min": float(dv.min()), "max": float(dv.max()), "share_positive": float(np.mean(dv > 0)), "share_negative": float(np.mean(dv < 0))}


def holdout_frame(resp: str, is_log: bool, e_te: pd.DataFrame, hp: dict) -> pd.DataFrame:
    """Per-row holdout predictions (FROM-DELL17-687 point 4): identities, latent moments, noise, original-scale estimates."""
    m, s = np.asarray(hp["m"], float), np.asarray(hp["s"], float); nv = float(hp["noise_var"]); sp = np.sqrt(s ** 2 + nv)
    y_model = e_te[resp].to_numpy(float); y_orig = e_te[ORIGINAL_OF.get(resp, resp)].to_numpy(float)
    if is_log:
        point, lo, hi = np.exp(m + 0.5 * s ** 2), np.exp(m - Z95 * sp), np.exp(m + Z95 * sp)
    else:
        point, lo, hi = m, m - Z95 * sp, m + Z95 * sp
    return pd.DataFrame({"run_name": e_te["run_name"], "static_run_name": e_te["static_run_name"], "observed_original": y_orig, "observed_model_scale": y_model,
                         "latent_mean_model_scale": m, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv, "predictive_sd_model_scale": sp,
                         "pred_original": point, "lo95_original": lo, "hi95_original": hi})


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); a = ap.parse_args()
    t0 = time.time(); stamp = time.strftime("%Y%m%d_%H%M%S")
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise      # stage-one static models pickled their noise class under the launching script's __main__
    s_tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); s_te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    for d in (s_tr, s_te):
        d["RPSY"] = d["R"] / d["L_mean"]; d["logRPSY"] = np.log(d["RPSY"])
    (e_tr, used_tr), (e_te, used_te) = evolving_rows(s_tr), evolving_rows(s_te)
    stage1 = json.loads((HERE / "stage1b_static_summary.json").read_text(encoding="utf-8"))
    nmin = int(stage1.get("N_min_for_evolving_design", 600))
    log(f"evolving runs complete: train {len(e_tr)} of 600, test {len(e_te)} of 60; N_min {nmin}; {'AT OR ABOVE' if len(e_tr) >= nmin else 'BELOW'} N_min")
    if len(e_te) < 30 or len(e_tr) < 100:
        raise SystemExit("REFUSING: too few completed runs to score anything (need 30 test and 100 train)")
    arch = HERE / "stage3_runs" / f"n{len(e_tr)}_{stamp}"; arch.mkdir(parents=True, exist_ok=False)
    rel_arch = f"stage3_runs/n{len(e_tr)}_{stamp}"
    e_tr.to_csv(arch / "evolving_train_rows.csv", index=False); e_te.to_csv(arch / "evolving_test_rows.csv", index=False)
    X, XT = e_tr[UCOLS].to_numpy(float), e_te[UCOLS].to_numpy(float)
    jobs = []
    for resp, (is_log, crit) in RESPONSES.items():
        y, yt = e_tr[resp].to_numpy(float), e_te[resp].to_numpy(float)
        jobs.append((is_log, "final", X, y, XT, yt, gc.N_STARTS, gc.SEED, f"evo_{resp}_final", crit))
        for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
            jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"evo_{resp}_cv{k}", crit))
    jobs.sort(key=lambda j: -len(j[3]))
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); results[r["label"]] = r
            log("  %-20s %4d rows loglik %9.3f success %-5s nit %3d held rmse/sd %.3f %4.0fs" % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], r["held"]["rmse_over_sd"], r["seconds"]))
    models = {}
    for resp, (is_log, crit) in RESPONSES.items():
        r = results[f"evo_{resp}_final"]; models[resp] = pickle.loads(r.pop("_pickle"))
        with open(arch / f"evolving_{resp}.pkl", "wb") as fh:
            pickle.dump(models[resp], fh)
        holdout_frame(resp, is_log, e_te, r["held_pred"]).to_csv(arch / f"holdout_predictions_{resp}.csv", index=False)
    (arch / "evolving_fit_records.json").write_text(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "held_pred"} for k, v in results.items()}, indent=1), encoding="utf-8")
    static_models, static_used = {}, {}
    for resp, (rel, status) in STATIC_MODELS.items():
        static_models[resp] = pickle.load(open(HERE / rel, "rb"))
        static_used[resp] = {"file": rel, "sha256_16": sha16(HERE / rel), "status": status, "modelled_comparison_label": "diagnostic (static model below its criterion)" if "FAILED" in status else "completed"}

    U = population()
    summary = {"n_train_complete": int(len(e_tr)), "n_test_complete": int(len(e_te)), "N_min": nmin, "at_or_above_N_min": bool(len(e_tr) >= nmin), "archive_dir": rel_arch,
               "static_models_used": static_used, "responses": {}, "effects": {}, "rank_uncertainty_joint": {}}
    for resp, (is_log, crit) in RESPONSES.items():
        fin = results[f"evo_{resp}_final"]
        summary["responses"][resp] = {"test": fin["held"], "cv_rmse_over_sd_mean": float(np.mean([results[f"evo_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                      "kept_success": fin["kept_success"], "kept_nit": fin["kept_nit"], "kept_at_bound": fin["kept_at_bound"], "kept_message": fin["kept_message"],
                                      "holdout_predictions_file": f"{rel_arch}/holdout_predictions_{resp}.csv"}
        log(f"effects for evolving {resp}")
        summary["effects"][resp] = gc.effects(is_log, models[resp], U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
        summary["rank_uncertainty_joint"][resp] = gc.coherent_ranks(is_log, models[resp], U[:gc.N_UNC_POINTS // 2], PARAMS, summary["effects"][resp]["ranking"], I_HOURS)
    # map
    mL = gc.original_scale_mean(False, models["L_mean"], U); cls = classify(mL)
    mt, _ = gc.predict(models["L_mean"], XT); yt = e_te["L_mean"].to_numpy(float)
    summary["map"] = {"shares": {k: float(np.mean(cls == k)) for k in ("below_5", "5_to_19.99", "at_least_19.99")}, "median_predicted_L_mean_years": float(np.median(mL)),
                      "test_classification_agreement": float(np.mean(classify(mt) == classify(yt)))}
    # paired comparison, direct
    pairs_tr = e_tr.merge(s_tr, left_on="static_run_name", right_on="run_name", suffixes=("_evo", "_sta"))
    pairs_te = e_te.merge(s_te, left_on="static_run_name", right_on="run_name", suffixes=("_evo", "_sta"))
    pairs = pd.concat([pairs_tr.assign(role="train"), pairs_te.assign(role="test")], ignore_index=True)
    direct = {}
    for resp in ("L_mean", "L_sd", "L_p5", "R", "RPSY"):
        direct[resp] = paired_stats(pairs[f"{resp}_evo"].to_numpy(float) - pairs[f"{resp}_sta"].to_numpy(float), f"{resp} evolving minus static")
    direct["R_ratio"] = paired_stats(pairs["R_evo"].to_numpy(float) / pairs["R_sta"].to_numpy(float), "revenue ratio evolving over static")
    direct["RPSY_ratio"] = paired_stats(pairs["RPSY_evo"].to_numpy(float) / pairs["RPSY_sta"].to_numpy(float), "revenue-per-service-year ratio evolving over static")
    cs, ce = classify(pairs["L_mean_sta"].to_numpy(float)), classify(pairs["L_mean_evo"].to_numpy(float))
    direct["band"] = {"static_in_band": float(np.mean(cs == "5_to_19.99")), "evolving_in_band": float(np.mean(ce == "5_to_19.99")),
                      "leave_band": int(np.sum((cs == "5_to_19.99") & (ce != "5_to_19.99"))), "enter_band": int(np.sum((cs != "5_to_19.99") & (ce == "5_to_19.99"))),
                      "leave_to_below5": int(np.sum((cs == "5_to_19.99") & (ce == "below_5"))), "leave_to_over20": int(np.sum((cs == "5_to_19.99") & (ce == "at_least_19.99")))}
    pairs.to_csv(arch / "paired_runs.csv", index=False)
    # paired comparison, modelled on the population and validated on the withheld pairs with the SAME estimator (point 1)
    modelled, validation = {}, {}
    for resp in ("L_mean", "L_sd", "L_p5", "logR", "logRPSY"):
        is_log = RESPONSES[resp][0]
        pe, ps = gc.original_scale_mean(is_log, models[resp], U), gc.original_scale_mean(is_log, static_models[resp], U)
        modelled[resp] = paired_stats(pe - ps, f"{resp} predicted evolving minus static over the population")
        modelled[resp]["label"] += "; " + static_used[resp]["modelled_comparison_label"]
        if resp == "logR":
            modelled["R_ratio"] = paired_stats(pe / ps, "predicted revenue ratio over the population")
        if resp == "logRPSY":
            modelled["RPSY_ratio"] = paired_stats(pe / ps, "predicted revenue-per-service-year ratio over the population; diagnostic (static model below its criterion)")
        pred_d = gc.original_scale_mean(is_log, models[resp], XT) - gc.original_scale_mean(is_log, static_models[resp], XT)
        key = ORIGINAL_OF.get(resp, resp)
        dir_d = pairs_te[f"{key}_evo"].to_numpy(float) - pairs_te[f"{key}_sta"].to_numpy(float)
        validation[resp] = {"n_pairs": int(len(dir_d)), "estimator": "lognormal mean exp(mu + v/2) with the latent variance at the pairs and on the population" if is_log else "posterior mean at the pairs and on the population",
                            "rmse_of_difference": float(np.sqrt(np.mean((pred_d - dir_d) ** 2))), "sd_of_direct_difference": float(np.std(dir_d, ddof=1)),
                            "rmse_over_sd": float(np.sqrt(np.mean((pred_d - dir_d) ** 2)) / np.std(dir_d, ddof=1)), "sign_agreement": float(np.mean(np.sign(pred_d) == np.sign(dir_d)))}
    summary["paired"] = {"direct": direct, "modelled": modelled, "validation_on_withheld_pairs": validation}
    rp = direct["R"]["share_positive"]; lp = direct["L_mean"]["share_positive"]
    summary["predictions_scored"] = {"P6_revenue_higher_over_90pct_and_lifetime_both_signs_30_to_70": {"share_revenue_positive": rp, "share_lifetime_positive": lp, "held": bool(rp > 0.90 and 0.30 <= lp <= 0.70)}}
    summary["seconds_total"] = round(time.time() - t0, 1); summary["machine"] = os.environ.get("COMPUTERNAME", "")
    # manifest: identities and hashes of everything this execution rests on
    manifest = {"archive_dir": rel_arch, "stamp": stamp, "n_train": int(len(e_tr)), "n_test": int(len(e_te)),
                "train_runs": used_tr, "test_runs": used_te, "static_models_used": static_used,
                "sources": {"stage3_evolving_paired.py": sha16(HERE / "stage3_evolving_paired.py"), "gpfit_common.py": sha16(HERE / "gpfit_common.py"),
                            "predictions/static_train_rows.csv": sha16(HERE / "predictions" / "static_train_rows.csv"), "predictions/static_test_rows.csv": sha16(HERE / "predictions" / "static_test_rows.csv"),
                            "predictions/population_u_8192_equal_shares.npy": sha16(HERE / "predictions" / "population_u_8192_equal_shares.npy")},
                "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable}
    (arch / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (arch / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (HERE / f"stage3_evolving_summary_n{len(e_tr)}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (HERE / "stage3_evolving_summary_latest.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage3_evolving_paired.py at {len(e_tr)} train and {len(e_te)} test runs ({'at or above' if len(e_tr) >= nmin else 'BELOW'} N_min {nmin}); archive {rel_arch}; test rmse/sd "
                 + ", ".join(f"{r} {summary['responses'][r]['test']['rmse_over_sd']:.3f}" for r in RESPONSES) + f"; pairs {len(pairs)}, revenue higher at {rp:.3f}, P6 {summary['predictions_scored']['P6_revenue_higher_over_90pct_and_lifetime_both_signs_30_to_70']['held']}; {summary['seconds_total']:.0f} s\n")
    log(f"done in {summary['seconds_total']:.0f} s; archive {rel_arch}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
