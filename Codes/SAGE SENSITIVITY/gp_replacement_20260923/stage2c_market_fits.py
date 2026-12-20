# -*- coding: utf-8 -*-
"""Stage 2c of the GP replacement (ticket 86): GP models of the market study and their effects (PLAN.md Section 8).

Reads market_run_level_results.csv written by stage2a_market_campaign.py. Fits, on the 512 Sobol training runs, models of
log lifetime revenue, lifetime and log revenue per service year in the seven market parameters (unit coordinates), scores
them on the 64 Sobol validation runs (untouched), runs five-fold cross-validation on the 512, computes the declared
effects on a 4,096-point Sobol population (seed 20260925), reports every rate's effect conditional on the sign of its own
amplitude, checks the model's rate contrast at exactly zero amplitude against the 24 direct structure runs, and scores
predictions P7 and P8.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2c_market_fits.py" --workers 3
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

PARAMS = ["delta_mu_eve_max", "k_mu_eve", "delta_A_solar_max", "k_solar", "delta_A_shoulder_max", "k_shoulder", "A_eve"]
RANGES = {"delta_mu_eve_max": (-4.0, 4.0), "k_mu_eve": (0.03, 0.30), "delta_A_solar_max": (-30.0, 30.0), "k_solar": (0.03, 0.30),
          "delta_A_shoulder_max": (-20.0, 20.0), "k_shoulder": (0.03, 0.30), "A_eve": (20.0, 60.0)}
DRIFTS = (("delta_mu_eve_max", "k_mu_eve"), ("delta_A_solar_max", "k_solar"), ("delta_A_shoulder_max", "k_shoulder"))
RESPONSES = {"logRev": (True, "revenue_usd", 0.15), "life": (False, "lifespan_years", 0.25), "logRPSY": (True, "revenue_per_service_year_usd", 0.15)}
POP_SEED, N_POP = 20260925, 4096
D = len(PARAMS)


def to_u(df: pd.DataFrame) -> np.ndarray:
    return np.column_stack([(df[p].to_numpy(float) - RANGES[p][0]) / (RANGES[p][1] - RANGES[p][0]) for p in PARAMS])


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); a = ap.parse_args()
    t0 = time.time()
    src = HERE / "market_run_level_results.csv"
    d = pd.read_csv(src)
    tr, va, st = d[d.role == "train"].reset_index(drop=True), d[d.role == "val"].reset_index(drop=True), d[d.role == "structure"].reset_index(drop=True)
    log(f"market runs: train {len(tr)} val {len(va)} structure {len(st)}; notebooks {sorted(d.notebook.unique())}; censored {int(d.censored.sum())}")
    if len(tr) < 512 or len(va) < 64:
        log("WARNING: design incomplete; results are preliminary and say so")
    X, XV = to_u(tr), to_u(va)
    (HERE / "models").mkdir(exist_ok=True); (HERE / "effects").mkdir(exist_ok=True); (HERE / "predictions").mkdir(exist_ok=True)
    jobs = []
    for resp, (is_log, col, crit) in RESPONSES.items():
        y = np.log(tr[col].to_numpy(float)) if is_log else tr[col].to_numpy(float)
        yv = np.log(va[col].to_numpy(float)) if is_log else va[col].to_numpy(float)
        jobs.append((is_log, "final", X, y, XV, yv, gc.N_STARTS, gc.SEED, f"market_{resp}_final", crit))
        for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
            jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"market_{resp}_cv{k}", crit))
    jobs.sort(key=lambda j: -len(j[3]))
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); results[r["label"]] = r
            log("  %-24s %4d rows loglik %9.3f success %-5s nit %3d held rmse/sd %.3f %4.0fs" % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], r["held"]["rmse_over_sd"], r["seconds"]))
    models = {}
    for resp in RESPONSES:
        r = results[f"market_{resp}_final"]; models[resp] = pickle.loads(r.pop("_pickle"))
        with open(HERE / "models" / f"market_{resp}.pkl", "wb") as fh:
            pickle.dump(models[resp], fh)
    (HERE / "models" / "market_fit_records.json").write_text(json.dumps(results, indent=1), encoding="utf-8")

    from scipy.stats import qmc
    U = qmc.Sobol(d=D, scramble=True, seed=POP_SEED).random(N_POP)
    np.save(HERE / "predictions" / "market_population_u_4096.npy", U)
    summary = {"responses": {}, "effects": {}, "rate_conditional": {}, "zero_amplitude": {}, "source_sha256_16": hashlib.sha256(src.read_bytes()).hexdigest().upper()[:16]}
    for resp, (is_log, col, crit) in RESPONSES.items():
        fin = results[f"market_{resp}_final"]
        summary["responses"][resp] = {"test": fin["held"], "cv_rmse_over_sd_mean": float(np.mean([results[f"market_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                      "kept_success": fin["kept_success"], "kept_nit": fin["kept_nit"], "kept_at_bound": fin["kept_at_bound"], "kept_message": fin["kept_message"]}
        log(f"effects for {resp}")
        summary["effects"][resp] = gc.effects(is_log, models[resp], U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7))
        # rate effects conditional on the sign of their own amplitude, and the rate contrast at exactly zero amplitude
        cond = {}
        for amp, rate in DRIFTS:
            ia, ir = PARAMS.index(amp), PARAMS.index(rate)
            Up, Um = U.copy(), U.copy(); Up[:, ir] = np.clip(U[:, ir] + gc.H, 0, 1); Um[:, ir] = np.clip(U[:, ir] - gc.H, 0, 1)
            dr = (gc.original_scale_mean(is_log, models[resp], Up) - gc.original_scale_mean(is_log, models[resp], Um)) / (Up[:, ir] - Um[:, ir])
            amp_phys = RANGES[amp][0] + (RANGES[amp][1] - RANGES[amp][0]) * U[:, ia]
            cond[rate] = {"mean_abs_per_range_amp_positive": float(np.abs(dr[amp_phys > 0]).mean()), "mean_abs_per_range_amp_negative": float(np.abs(dr[amp_phys < 0]).mean()),
                          "mean_signed_amp_positive": float(dr[amp_phys > 0].mean()), "mean_signed_amp_negative": float(dr[amp_phys < 0].mean()),
                          "mean_abs_per_range_all": float(np.abs(dr).mean())}
            Uz0, Uz1 = U.copy(), U.copy(); Uz0[:, ia] = 0.5; Uz1[:, ia] = 0.5; Uz0[:, ir] = 0.0; Uz1[:, ir] = 1.0   # amplitude exactly zero, rate low to high
            cz = gc.original_scale_mean(is_log, models[resp], Uz1) - gc.original_scale_mean(is_log, models[resp], Uz0)
            noise_sd = float(np.sqrt(fin["hyperparameters"][D + 1]))
            summary["zero_amplitude"].setdefault(resp, {})[rate] = {"model_contrast_rate_low_to_high_at_zero_amplitude_mean": float(cz.mean()),
                                                                     "model_contrast_mean_abs": float(np.abs(cz).mean()), "fitted_noise_sd_latent": noise_sd}
        summary["rate_conditional"][resp] = cond
    # direct structure runs: exactly zero change across rates at zero amplitude, by construction
    direct = {}
    for amp, rate in DRIFTS:
        s = st[st.struct_drift == amp] if "struct_drift" in st else st[st[amp] == 0.0]
        groups = s.groupby([p for p in PARAMS if p != rate])
        spreads = {col: float(max(gr[col].max() - gr[col].min() for _, gr in groups)) if len(s) else None for col in ("revenue_usd", "lifespan_years")}
        direct[amp] = {"n_runs": int(len(s)), "n_groups": int(groups.ngroups) if len(s) else 0, "max_spread_across_rates": spreads}
    summary["zero_amplitude"]["direct_structure_runs"] = direct
    rk = summary["effects"]["logRev"]["ranking"]
    aeve = summary["effects"]["logRev"]["params"]["A_eve"]["full_range_contrast"]["share_positive"]
    rates_below_amps = all(summary["effects"]["logRev"]["params"][r]["ranking_stat_mean_abs_per_range"] < summary["effects"]["logRev"]["params"][amp]["ranking_stat_mean_abs_per_range"] for amp, r in DRIFTS)
    p8 = all(v["max_spread_across_rates"]["revenue_usd"] == 0.0 and v["max_spread_across_rates"]["lifespan_years"] == 0.0 for v in direct.values() if v["n_runs"])
    summary["predictions_scored"] = {"P7_Aeve_positive_over_95pct_and_rates_below_amplitudes": {"share_positive_Aeve": aeve, "rates_below": rates_below_amps, "held": bool(aeve > 0.95 and rates_below_amps)},
                                     "P8_direct_zero_amplitude_identity": {"direct": direct, "held": bool(p8)}}
    summary["ranking_logRev"] = rk
    summary["seconds_total"] = round(time.time() - t0, 1); summary["machine"] = os.environ.get("COMPUTERNAME", "")
    (HERE / "stage2c_market_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage2c_market_fits.py finished in {summary['seconds_total']:.0f} s; test rmse/sd "
                 + ", ".join(f"{r} {summary['responses'][r]['test']['rmse_over_sd']:.3f}" for r in RESPONSES) + f"; P7 {summary['predictions_scored']['P7_Aeve_positive_over_95pct_and_rates_below_amplitudes']['held']}, P8 {p8}\n")
    log(f"done in {summary['seconds_total']:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
