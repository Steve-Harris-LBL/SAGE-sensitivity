# -*- coding: utf-8 -*-
"""Stage 1c of the GP replacement (ticket 86): a sixth static response, revenue per service year, for the former Table 3.

DECLARED BEFORE FITTING (this docstring is the registration; written 2026-09-23 15:4x). Response RPSY: the fleet mean over
its 100 modules of each module's lifetime net revenue divided by its truncated lifetime in years (USD per module per
service year), computed from the same per-module archive as the other responses; a module retired at the horizon
contributes revenue over twenty years. This is a per-module ratio averaged, not the ratio of fleet means, and the paper
must say so. Modelled on log RPSY with the stage-one protocol (gpfit_common: same kernel, noise, optimizer budget, five-fold
CV on the 600, scored on the 60 retained holdouts with the C02-amended score), effects on the C01-corrected population with
the C06-amended effects, per-unit slopes replacing the former Table 3 "revenue per year" column. Criterion 0.15 of the
held-out SD, coverage band 0.85 to 0.99. Prediction P9, registered here: the container setpoint's mean per-unit slope of
RPSY is negative and the discharge duration's 2 to 4 h contrast is positive.

Run from Codes after stage 1b:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage1c_rpsy_fit.py" --workers 3
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import subprocess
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

CODES = HERE.parents[1]
CAMP = HERE.parent / "gp_static_v5box_coset2_infogain_20260911"
PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal", "calendar_fade_at_horizon", "k_cyc",
          "vertical_temp_gradient_C", "sigma_manufacturing_quality", "degradation_price_usd_per_unit_fade", "eta_bol"]
UCOLS = ["u_" + p for p in PARAMS]
RANGES = {"container_baseline": (20.0, 30.0), "E_a_cal": (17126.0, 70950.0), "num_discharge_hours": (2.0, 4.0), "beta_cal": (0.92, 1.01), "beta_cyc": (0.5, 1.0),
          "alpha_cal": (0.2, 3.0), "calendar_fade_at_horizon": (0.023640185, 0.0945607398), "k_cyc": (2.2e-05, 8e-05), "vertical_temp_gradient_C": (5.0, 9.0),
          "sigma_manufacturing_quality": (0.0, 0.2), "degradation_price_usd_per_unit_fade": (530000.0, 2120000.0), "eta_bol": (0.92, 0.97)}
I_HOURS, I_PRICE = PARAMS.index("num_discharge_hours"), PARAMS.index("degradation_price_usd_per_unit_fade")
HORIZON, CRIT = 20.0, 0.15
REL = "SAGE sensitivity/gp_replacement_20260923/"


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def rpsy(df: pd.DataFrame, runs_dir: Path, prefix: str = "fleet_") -> np.ndarray:
    out = []
    for rn in df["run_name"]:
        f = pd.read_csv(runs_dir / f"{prefix}{rn}.csv")
        life = np.minimum(f["lifespan_years"].to_numpy(float), HORIZON); rev = f["revenue"].to_numpy(float)
        out.append(float(np.mean(rev / life)))
    return np.asarray(out)


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--dry-run-registry", action="store_true"); a = ap.parse_args()
    t0 = time.time()
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise      # stage-one models pickled their noise class under the launching script's __main__
    tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    tr["RPSY"], te["RPSY"] = rpsy(tr, CAMP / "runs_v5box"), rpsy(te, CAMP / "runs_v5box")
    tr[["run_name", "RPSY"]].to_csv(HERE / "predictions" / "static_train_rpsy.csv", index=False); te[["run_name", "RPSY"]].to_csv(HERE / "predictions" / "static_test_rpsy.csv", index=False)
    X, XT = tr[UCOLS].to_numpy(float), te[UCOLS].to_numpy(float); y, yt = np.log(tr["RPSY"].to_numpy(float)), np.log(te["RPSY"].to_numpy(float))
    log(f"RPSY: train {len(y)} test {len(yt)}; range {np.exp(y).min():.0f} to {np.exp(y).max():.0f} USD per module-year")
    jobs = [(True, "final", X, y, XT, yt, gc.N_STARTS, gc.SEED, "static_logRPSY_final", CRIT)]
    for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
        jobs.append((True, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"static_logRPSY_cv{k}", CRIT))
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); results[r["label"]] = r
            log("  %-22s %4d rows loglik %9.3f success %-5s nit %3d held rmse/sd %.3f predcov %.3f %4.0fs" % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], r["held"]["rmse_over_sd"], r["held"]["picp95_predictive"], r["seconds"]))
    fin = results["static_logRPSY_final"]; g = pickle.loads(fin.pop("_pickle"))
    with open(HERE / "models" / "static_logRPSY.pkl", "wb") as fh:
        pickle.dump(g, fh)
    (HERE / "models" / "static_rpsy_fit_records.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    U = np.load(HERE / "predictions" / "population_u_8192_equal_shares.npy")
    eff = gc.effects(True, g, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
    (HERE / "effects" / "static_rpsy_effects.json").write_text(json.dumps(eff, indent=1), encoding="utf-8")
    sp = eff["params"]["container_baseline"]["derivative_per_unit"]["mean_signed"]; hc = eff["params"]["num_discharge_hours"]["contrast_0_to_1"]["mean_signed"]
    summary = {"definition": "fleet mean over modules of lifetime net revenue divided by truncated lifetime (USD per module per service year), modelled on the log",
               "test": fin["held"], "cv_rmse_over_sd_mean": float(np.mean([results[f"static_logRPSY_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
               "optimizer": {k: fin[k] for k in ("kept_success", "kept_nit", "kept_message", "kept_at_bound")}, "ranking": eff["ranking"],
               "predictions_scored": {"P9_setpoint_slope_negative_and_hours_contrast_positive": {"setpoint_per_unit": sp, "hours_2_to_4": hc, "held": bool(sp < 0 and hc > 0)}},
               "seconds": round(time.time() - t0, 1), "machine": os.environ.get("COMPUTERNAME", "")}
    (HERE / "stage1c_rpsy_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    # registry rows
    cond = ("STEVE_ASUS; static price model; GP on log RPSY (fleet mean over modules of revenue divided by truncated lifetime) over the 600 surrogate runs, scored on the 60 "
            "retained holdouts; protocol, population and amendments as the stage-one rows (STATUS.md); declared in stage1c_rpsy_fit.py before fitting")
    def row(id_, value, units, definition, note, outfile, loc="companion Table 3 replacement (revenue per service year columns)"):
        return {"id": id_, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": REL + "stage1c_rpsy_fit.py", "output_file": REL + outfile, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                "date_computed": "2026-09-23", "note": note + " Written by session Marcus on STEVE_ASUS."}
    t = fin["held"]; rows = [row("gpr_static_logrpsy_test_rmse_over_sd_20260923", t["rmse_over_sd"], "dimensionless", "Held-out RMSE of the static GP for log revenue per service year divided by the held-out SD on the 60 holdout runs",
                                 f"RMSE criterion {CRIT} met: {t['meets_rmse']}; predictive coverage {t['picp95_predictive']:.3f} in band: {t['meets_coverage']}; original-scale RMSE {t.get('rmse_original', float('nan')):.6g} USD per module-year; CV mean {summary['cv_rmse_over_sd_mean']:.4f}; optimizer success {fin['kept_success']}, {fin['kept_nit']} iterations.", "stage1c_rpsy_summary.json")]
    for rank, (p, stat) in enumerate(eff["ranking"], 1):
        pr = eff["params"][p]; ru = eff["rank_uncertainty"]["per_parameter"][p]
        if "derivative_per_unit" in pr:
            du = pr["derivative_per_unit"]
            rows.append(row(f"gpr_static_logrpsy_effect_{p}_per_unit_20260923", du["mean_signed"], "USD per module per service year " + du["unit"], f"Mean over the population of the signed derivative of the static GP posterior mean of revenue per service year with respect to {p}, {du['unit']}",
                            f"Population 5th to 95th {du['p05']:.6g} to {du['p95']:.6g}; rank {rank} of 12 by mean absolute derivative per range ({stat:.6g}), rank draws 5th to 95th {ru['rank_p05']} to {ru['rank_p95']}.", "effects/static_rpsy_effects.json"))
        else:
            c = pr["contrast_0_to_1"]
            rows.append(row("gpr_static_logrpsy_effect_hours_2_to_4_h_20260923", c["mean_signed"], "USD per module per service year", "Mean over the population of the change in the static GP posterior mean of revenue per service year when daily discharge duration moves from 2 to 4 h",
                            f"Per hour {c['mean_signed_per_hour'] if 'mean_signed_per_hour' in c else c['mean_signed'] / 2:.6g}; share positive {c['share_positive']:.3f}; rank {rank} of 12.", "effects/static_rpsy_effects.json"))
    rows.append(row("gpr_static_pred_p9_20260923", "HELD" if summary["predictions_scored"]["P9_setpoint_slope_negative_and_hours_contrast_positive"]["held"] else "FAILED", "verdict",
                    "Registered prediction P9 (stage1c_rpsy_fit.py docstring): the container setpoint's mean per-unit slope of revenue per service year is negative and the 2 to 4 h duration contrast is positive",
                    json.dumps(summary["predictions_scored"])[:400], "stage1c_rpsy_summary.json", loc="PLAN.md Section 10 addendum"))
    out = HERE / "registry_rows_stage1c_rpsy_20260923.json"; out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage1c_rpsy_fit.py done in {summary['seconds']:.0f} s: test rmse/sd {t['rmse_over_sd']:.3f}, predictive coverage {t['picp95_predictive']:.3f}, P9 {summary['predictions_scored']['P9_setpoint_slope_negative_and_hours_contrast_positive']['held']}; {len(rows)} rows in {out.name}\n")
    r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip())
    if r.returncode == 0 and not a.dry_run_registry:
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-replace-0923", "--row-json", str(out)], capture_output=True, text=True, cwd=str(CODES))
        print(r.stdout.strip()[-500:], r.stderr.strip()[-300:])
    log(f"done in {summary['seconds']:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
