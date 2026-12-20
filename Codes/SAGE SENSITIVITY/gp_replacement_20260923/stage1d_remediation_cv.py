# -*- coding: utf-8 -*-
"""Stage R1 of REMEDIATION_PLAN.md (ticket 86), corrected after FROM-DELL17-684: cross-validation-selected variants for the
static response models that fail their criteria, every candidate compared on ONE declared response scale.

Selection. Five-fold CV on the 600 training runs only (folds and seeds as stage one). Every fold's held-out predictions are
exported (latent mean and SD on the modelled scale) and pushed back to the response's ORIGINAL scale by the variant's declared
rule, so that all candidates for one response are compared by the same loss: pooled out-of-fold RMSE over SD on the original
scale, with the original-scale predictive coverage beside it. Model-scale fold scores are kept as diagnostics only. The
selected variant of each response is fitted on the 600 and scored ONCE on the 60 retained holdouts, jointly against the
registered RMSE criterion and the coverage band, on the original scale; where the base protocol is selected no new fit or
scoring is made and the stage-one score stands. Fold fit records, fold predictions and selected-model prediction rows are
preserved on disk.

Declared back-transformation rules (point prediction; 95 percent predictive interval from the latent SD s and the fitted
observation variance n, s_pred = sqrt(s^2 + n)):
  raw       point m;                                   interval m -/+ 1.96 s_pred
  log       point exp(m + s^2/2), the lognormal mean with the LATENT variance, the rule stage one used for log revenue;
            interval exp(m -/+ 1.96 s_pred)
  square    target SD^2; point sqrt(max(m, 0)), a declared point-prediction rule and NOT the posterior mean of SD, with the
            number of clipped (negative) predictions counted; interval sqrt(max(m -/+ 1.96 s_pred, 0))
  logshift  target log(SD + 0.05 y); point exp(m + s^2/2) - 0.05; interval exp(m -/+ 1.96 s_pred) - 0.05
Noise floors are lower bounds on the fitted observation variance in the FITTED target's units (years^2 for a raw lifetime or
SD target, years^4 for the SD^2 target, squared log units for a log target).

Responses and variants:
  fleet mean lifetime (L_mean, criterion 0.15): base (raw, floor 1e-6 y^2), raw with floors 1e-4, 1e-3, 1e-2 y^2, log target
      with floors 1e-6 and 1e-3 (squared log units)
  lifetime spread (L_sd, criterion 0.25): base (raw, 1e-6 y^2), SD^2 target (1e-6 y^4), log(SD + 0.05) target (1e-6 squared
      log units), raw with floors 1e-3 and 1e-2 y^2
  revenue per service year, the manuscript's definition (RPSY_ratio_of_means, criterion 0.15): per run, fleet mean lifetime
      net revenue divided by fleet mean truncated lifetime (the ratio of fleet means), the quantity the Morris-era owner-levers
      table computed (owner_levers_20260919/owner_levers_20260919.py line 37: runs["mean_net_revenue"] / runs["mean_lifespan"]
      per run) and the one the companion's Table 3 decomposition needs; log target, floor 1e-6. Stage 1c modelled a DIFFERENT
      quantity, the fleet mean of per-module revenue-to-lifetime ratios; its rows stay registered under that label and its
      score does not bear on this response.
Censor fraction: no GP variant here; a descriptive table of the sampled runs (share with any censored module, and share with
censored fraction above 0.05, the map's threshold, by bins of recorded mean lifetime) is written and labelled descriptive of
the adaptive sample, not of the uniform evaluation population, and not a replacement.

Registered predictions (REMEDIATION_PLAN.md, restated on the declared original scale): R1a, the raw floor at 1e-3 y^2 improves
the pooled original-scale CV RMSE over SD of mean lifetime by less than 0.01 against base, and the selected variant's holdout
score stays above 0.15; R1b, no spread variant reaches 0.25 on the pooled original-scale CV.

Validation-set use history (the 60 retained holdouts): (1) the campaign's own validation diagnostics during acquisition;
(2) stage-one holdout scoring of five responses and the learning curve, 2026-09-23 16:10 to 16:17; (3) stage 1c scoring of the
mean-of-module-ratios revenue per service year, 16:18; (4) this stage, one scoring per response of the CV-selected variant.

Run from Codes (after the market fits release their workers):
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage1d_remediation_cv.py" --workers 3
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
PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal", "calendar_fade_at_horizon", "k_cyc",
          "vertical_temp_gradient_C", "sigma_manufacturing_quality", "degradation_price_usd_per_unit_fade", "eta_bol"]
UCOLS = ["u_" + p for p in PARAMS]
REL = "SAGE sensitivity/gp_replacement_20260923/"
CRIT = {"L_mean": 0.15, "L_sd": 0.25, "RPSY_ratio_of_means": 0.15}
UNITS = {"L_mean": "years", "L_sd": "years", "RPSY_ratio_of_means": "USD per module per year"}
SHIFT = 0.05
Z95 = 1.959964
# (response, label, transform, noise floor, floor units)
VARIANTS = [("L_mean", "L_mean_base", "raw", 1e-6, "years^2"), ("L_mean", "L_mean_floor1e-4", "raw", 1e-4, "years^2"),
            ("L_mean", "L_mean_floor1e-3", "raw", 1e-3, "years^2"), ("L_mean", "L_mean_floor1e-2", "raw", 1e-2, "years^2"),
            ("L_mean", "L_mean_log", "log", 1e-6, "squared log units"), ("L_mean", "L_mean_log_floor1e-3", "log", 1e-3, "squared log units"),
            ("L_sd", "L_sd_base", "raw", 1e-6, "years^2"), ("L_sd", "L_sd_square", "square", 1e-6, "years^4"), ("L_sd", "L_sd_logshift", "logshift", 1e-6, "squared log units"),
            ("L_sd", "L_sd_floor1e-3", "raw", 1e-3, "years^2"), ("L_sd", "L_sd_floor1e-2", "raw", 1e-2, "years^2"),
            ("RPSY_ratio_of_means", "RPSY_ratio_of_means_log", "log", 1e-6, "squared log units")]
STAGE1_BASE_SCORE = {"L_mean": "stage1b_static_summary.json responses.L_mean.test", "L_sd": "stage1b_static_summary.json responses.L_sd.test"}
USE_HISTORY = ("Uses of the 60 retained holdout runs: (1) the campaign's own validation diagnostics during acquisition; (2) stage-one holdout scoring of five "
               "responses and the learning curve, 2026-09-23 16:10 to 16:17; (3) stage 1c scoring of the mean-of-module-ratios revenue per service year, 16:18; "
               "(4) this stage, one scoring per response of the CV-selected variant, none where the base protocol is selected")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def forward(transform: str, y: np.ndarray) -> np.ndarray:
    """Model-scale target from the original response. For 'log' the library's LogGPOptimizer takes the log target through
    gc.make_model (which exponentiates it back), so its model scale is the log as well."""
    if transform == "raw":
        return y
    if transform == "log":
        return np.log(y)
    if transform == "square":
        return y ** 2
    if transform == "logshift":
        return np.log(y + SHIFT)
    raise ValueError(transform)


def back(transform: str, m: np.ndarray, s: np.ndarray, noise_var: float) -> dict:
    """Declared point prediction and 95 percent predictive interval on the original scale; clipping counted."""
    sp = np.sqrt(s ** 2 + noise_var)
    lo_m, hi_m = m - Z95 * sp, m + Z95 * sp
    if transform == "raw":
        return {"point": m, "lo": lo_m, "hi": hi_m, "clipped": 0}
    if transform == "log":
        return {"point": np.exp(m + 0.5 * s ** 2), "lo": np.exp(lo_m), "hi": np.exp(hi_m), "clipped": 0}
    if transform == "square":
        return {"point": np.sqrt(np.maximum(m, 0.0)), "lo": np.sqrt(np.maximum(lo_m, 0.0)), "hi": np.sqrt(np.maximum(hi_m, 0.0)), "clipped": int(np.sum(m < 0))}
    if transform == "logshift":
        return {"point": np.exp(m + 0.5 * s ** 2) - SHIFT, "lo": np.exp(lo_m) - SHIFT, "hi": np.exp(hi_m) - SHIFT, "clipped": 0}
    raise ValueError(transform)


def original_score(y: np.ndarray, b: dict, criterion: float) -> dict:
    sd = float(np.std(y, ddof=1)); rmse = float(np.sqrt(np.mean((b["point"] - y) ** 2)))
    cov = float(np.mean((y >= b["lo"]) & (y <= b["hi"])))
    return {"n": int(len(y)), "rmse": rmse, "sd": sd, "rmse_over_sd": rmse / sd, "criterion": criterion, "picp95_predictive": cov, "coverage_band": list(gc.COVERAGE_BAND),
            "clipped_predictions": int(b["clipped"]), "meets_rmse": bool(rmse / sd < criterion), "meets_coverage": bool(gc.COVERAGE_BAND[0] <= cov <= gc.COVERAGE_BAND[1]),
            "meets": bool(rmse / sd < criterion and gc.COVERAGE_BAND[0] <= cov <= gc.COVERAGE_BAND[1])}


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--dry-run-registry", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="two variants, two folds, 120 rows; writes into a smoke folder and touches no registry")
    a = ap.parse_args()
    t0 = time.time(); started = time.strftime("%Y-%m-%d %H:%M:%S")
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    out_dir = HERE / "remediation_smoke" if a.smoke else HERE
    (out_dir / "predictions").mkdir(parents=True, exist_ok=True); (out_dir / "effects").mkdir(exist_ok=True); (out_dir / "models").mkdir(exist_ok=True)
    tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    for d in (tr, te):
        d["RPSY_ratio_of_means"] = d["R"] / d["L_mean"]
    variants = VARIANTS
    n_folds = 5
    if a.smoke:
        tr = tr.iloc[:120].reset_index(drop=True); te = te.iloc[:20].reset_index(drop=True); n_folds = 2
        variants = [v for v in VARIANTS if v[1] in ("L_mean_base", "L_sd_square", "L_sd_logshift", "RPSY_ratio_of_means_log")]
    X, XT = tr[UCOLS].to_numpy(float), te[UCOLS].to_numpy(float)
    folds = gc.folds(len(X), n_folds, gc.SEED)
    # ---- CV fits, every variant, every fold
    jobs = []
    for resp, lab, tf, floor, _ in variants:
        y = forward(tf, tr[resp].to_numpy(float))
        for k, (itr, ite) in enumerate(folds):
            jobs.append((tf == "log", "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"{lab}_cv{k}", CRIT[resp], floor))
    log(f"stage R1 started {started}: {len(jobs)} CV fits for {len(variants)} variants on {a.workers} workers" + (" [SMOKE]" if a.smoke else ""))
    res = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); res[r["label"]] = r
            log(f"  {r['label']:28s} {r['seconds']:6.1f}s  model-scale rmse/sd {r['held']['rmse_over_sd']:.4f}  success {r['kept_success']} nit {r['kept_nit']}")
    (out_dir / "stage1d_fold_records.json").write_text(json.dumps({lab: {k: v for k, v in r.items() if k != "held_pred"} for lab, r in res.items()}, indent=1, default=str), encoding="utf-8")
    # ---- pooled out-of-fold scores on the ORIGINAL scale, one loss per response
    cv = {}
    for resp, lab, tf, floor, funits in variants:
        y_all = tr[resp].to_numpy(float)
        parts = []
        for k, (itr, ite) in enumerate(folds):
            r = res[f"{lab}_cv{k}"]; hp = r["held_pred"]
            b = back(tf, np.asarray(hp["m"]), np.asarray(hp["s"]), hp["noise_var"])
            parts.append(pd.DataFrame({"run_name": tr["run_name"].to_numpy()[ite], "fold": k, "y_original": y_all[ite], "pred_original": b["point"], "lo95_original": b["lo"], "hi95_original": b["hi"],
                                       "m_model_scale": hp["m"], "s_latent_model_scale": hp["s"], "noise_var_model_scale": hp["noise_var"]}))
        P = pd.concat(parts, ignore_index=True)
        P.to_csv(out_dir / "predictions" / f"remediation_cv_{lab}.csv", index=False)
        pooled = original_score(P["y_original"].to_numpy(), {"point": P["pred_original"].to_numpy(), "lo": P["lo95_original"].to_numpy(), "hi": P["hi95_original"].to_numpy(),
                                                             "clipped": int(np.sum(P["m_model_scale"] < 0)) if tf == "square" else 0}, CRIT[resp])
        per_fold_orig = [float(np.sqrt(np.mean((p["pred_original"] - p["y_original"]) ** 2)) / np.std(p["y_original"], ddof=1)) for p in parts]
        cv[lab] = {"response": resp, "transform": tf, "noise_floor": floor, "noise_floor_units": funits, "pooled_original_scale": pooled, "per_fold_original_rmse_over_sd": per_fold_orig,
                   "per_fold_model_scale_rmse_over_sd_diagnostic": [res[f"{lab}_cv{k}"]["held"]["rmse_over_sd"] for k in range(n_folds)],
                   "all_folds_optimizer_success": all(res[f"{lab}_cv{k}"]["kept_success"] for k in range(n_folds)),
                   "fitted_noise_var_per_fold": [res[f"{lab}_cv{k}"]["held_pred"]["noise_var"] for k in range(n_folds)]}
        log(f"  CV {lab:26s} ORIGINAL pooled rmse/sd {pooled['rmse_over_sd']:.4f} cov {pooled['picp95_predictive']:.3f} clipped {pooled['clipped_predictions']}  | model-scale folds mean {np.mean(cv[lab]['per_fold_model_scale_rmse_over_sd_diagnostic']):.4f}")
    # ---- selection per response: minimum pooled original-scale CV RMSE over SD; base wins ties
    selected = {}
    for resp in CRIT:
        cands = [(lab, cv[lab]["pooled_original_scale"]["rmse_over_sd"]) for lab in cv if cv[lab]["response"] == resp]
        if not cands:
            continue
        base = next((s for lab, s in cands if lab.endswith("_base")), None)
        best = min(cands, key=lambda t: (t[1], 0 if t[0].endswith("_base") else 1))
        selected[resp] = {"variant": best[0], "cv_original": best[1], "base_cv_original": base, "improvement_over_base": (None if base is None else base - best[1]),
                          "is_base": best[0].endswith("_base"), "candidates": dict(cands)}
        log(f"  SELECTED {resp}: {best[0]} (pooled original CV {best[1]:.4f}; base {base})")
    # ---- one holdout scoring per response of the selected variant (none where the base is selected: the stage-one score stands)
    finals, fjobs = {}, []
    for resp, sel in selected.items():
        if sel["is_base"]:
            finals[sel["variant"]] = {"note": f"base protocol selected; no new fit or holdout use; the stage-one score stands ({STAGE1_BASE_SCORE.get(resp, '')})"}
            continue
        lab = sel["variant"]; tf, floor = cv[lab]["transform"], cv[lab]["noise_floor"]
        fjobs.append((tf == "log", "final", X, forward(tf, tr[resp].to_numpy(float)), XT, forward(tf, te[resp].to_numpy(float)), gc.N_STARTS, gc.SEED, f"{lab}_final", CRIT[resp], floor))
    if fjobs:
        with ProcessPoolExecutor(max_workers=min(a.workers, len(fjobs))) as ex:
            for fut in as_completed([ex.submit(gc.task_fit, j) for j in fjobs]):
                r = fut.result(); g = pickle.loads(r.pop("_pickle")); lab = r["label"][:-6]; resp, tf = cv[lab]["response"], cv[lab]["transform"]
                with open(out_dir / "models" / f"static_remed_{lab}.pkl", "wb") as fh:
                    pickle.dump(g, fh)
                m, s = gc.predict(g, XT); nv = float(np.asarray(g.hyperparameters, float)[len(PARAMS) + 1])
                b = back(tf, m, s, nv); yt = te[resp].to_numpy(float)
                r["holdout_original_scale"] = original_score(yt, b, CRIT[resp])
                r["holdout_model_scale_diagnostic"] = r.pop("held")
                r["interval_rule"] = f"transform {tf}; see module docstring; predictive SD sqrt(s^2 + n) with n the fitted observation variance {nv:.4g} ({cv[lab]['noise_floor_units']})"
                pd.DataFrame({"run_name": te["run_name"], "y_original": yt, "pred_original": b["point"], "lo95_original": b["lo"], "hi95_original": b["hi"], "m_model_scale": m, "s_latent_model_scale": s, "noise_var_model_scale": nv}) \
                    .to_csv(out_dir / "predictions" / f"remediation_holdout_{lab}.csv", index=False)
                mt, st = gc.predict(g, X); bt = back(tf, mt, st, nv)
                pd.DataFrame({"run_name": tr["run_name"], "y_original": tr[resp].to_numpy(float), "pred_original": bt["point"], "lo95_original": bt["lo"], "hi95_original": bt["hi"], "m_model_scale": mt, "s_latent_model_scale": st}) \
                    .to_csv(out_dir / "predictions" / f"remediation_train_{lab}.csv", index=False)
                finals[lab] = r
                ho = r["holdout_original_scale"]
                log(f"  HOLDOUT {lab:26s} ORIGINAL rmse/sd {ho['rmse_over_sd']:.4f} (crit {CRIT[resp]}) cov {ho['picp95_predictive']:.3f} clipped {ho['clipped_predictions']} -> meets {ho['meets']}; model-scale diag {r['holdout_model_scale_diagnostic']['rmse_over_sd']:.4f}; noise var {nv:.3g}")
    # ---- resolution status per response
    stage1b = json.load(open(HERE / "stage1b_static_summary.json", encoding="utf-8"))
    status = {}
    for resp, sel in selected.items():
        if sel["is_base"]:
            s1 = stage1b["responses"][resp]["test"] if resp in stage1b.get("responses", {}) else None
            status[resp] = {"resolved": bool(s1 and s1.get("meets", False)), "basis": "base selected; stage-one holdout score stands", "holdout_rmse_over_sd": (s1 or {}).get("rmse_over_sd")}
        else:
            ho = finals[sel["variant"]]["holdout_original_scale"]
            status[resp] = {"resolved": bool(ho["meets"]), "basis": f"selected variant {sel['variant']} scored once on the holdouts, original scale, RMSE and coverage jointly", "holdout_rmse_over_sd": ho["rmse_over_sd"], "holdout_coverage": ho["picp95_predictive"]}
    # ---- descriptive censoring table of the sampled runs (not a replacement, not the uniform population)
    allr = pd.concat([tr, te], ignore_index=True)
    bins = [0, 5, 7.5, 10, 12.5, 15, 17.5, 19.99, 20.01]
    cut = pd.cut(allr["L_mean"], bins, right=False)
    cens = allr.groupby(cut, observed=True).agg(n=("C", "size"), share_any_censored_module=("C", lambda c: float(np.mean(c > 0))), share_censor_frac_over_0p05=("C", lambda c: float(np.mean(c > 0.05))), mean_censor_frac=("C", "mean")).reset_index()
    cens["L_mean_bin"] = cens["L_mean"].astype(str); cens = cens.drop(columns=["L_mean"])
    cens.to_csv(out_dir / "effects" / "descriptive_censoring_by_mean_lifetime_sampled_runs.csv", index=False)
    # ---- predictions scored on the declared scale
    def cvo(lab):
        return cv[lab]["pooled_original_scale"]["rmse_over_sd"] if lab in cv else None
    r1a = {"floor_1e-3_cv_improvement_original": (cvo("L_mean_base") - cvo("L_mean_floor1e-3")) if cvo("L_mean_floor1e-3") is not None and cvo("L_mean_base") is not None else None,
           "selected_holdout_original_rmse_over_sd": status.get("L_mean", {}).get("holdout_rmse_over_sd")}
    r1a["held"] = bool(r1a["floor_1e-3_cv_improvement_original"] is not None and r1a["floor_1e-3_cv_improvement_original"] < 0.01 and (r1a["selected_holdout_original_rmse_over_sd"] or 0) > 0.15)
    sd_c = [cv[lab]["pooled_original_scale"]["rmse_over_sd"] for lab in cv if cv[lab]["response"] == "L_sd"]
    r1b = {"best_L_sd_cv_original": (min(sd_c) if sd_c else None), "held": bool(sd_c and min(sd_c) >= 0.25)}
    summary = {"started": started, "smoke": a.smoke, "cv": cv, "selected": selected, "finals": {lab: {k: v for k, v in r.items() if k != "attempts"} for lab, r in finals.items()}, "status": status,
               "rpsy_definition_record": "manuscript definition = ratio of fleet means per run (fleet mean lifetime net revenue / fleet mean truncated lifetime), the Morris-era owner-levers computation "
                                         "(owner_levers_20260919/owner_levers_20260919.py line 37); stage 1c's mean of per-module ratios is a different quantity and stays labelled as such",
               "validation_set_use_history": USE_HISTORY, "descriptive_censoring_file": "effects/descriptive_censoring_by_mean_lifetime_sampled_runs.csv",
               "predictions_scored": {"R1a": r1a, "R1b": r1b}, "seconds": round(time.time() - t0, 1), "machine": os.environ.get("COMPUTERNAME", ""), "workers": a.workers}
    (out_dir / "stage1d_remediation_summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    if a.smoke:
        log(f"SMOKE done in {summary['seconds']:.0f} s; nothing registered"); return 0
    # ---- registry rows
    cond = ("STEVE_ASUS; static price model; REMEDIATION_PLAN.md stage R1 as corrected by FROM-DELL17-684: variants selected by pooled out-of-fold RMSE over SD on the response's "
            "ORIGINAL scale (five folds on the 600 training runs), back-transformation and interval rules declared in stage1d_remediation_cv.py; the selected variant scored once on the "
            "60 retained holdouts; original fits, scores and criteria unchanged and still registered. " + USE_HISTORY)

    def row(id_, value, units, definition, note, outfile, loc="companion Sections 3.1 and 3.2, remediation of failed response models"):
        return {"id": id_, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                "computing_script": REL + "stage1d_remediation_cv.py", "output_file": REL + outfile, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                "date_computed": "2026-09-23", "note": note + " Written by session Marcus on STEVE_ASUS."}
    rows = []
    for lab, v in cv.items():
        po = v["pooled_original_scale"]
        rows.append(row(f"gpr_remed_cv_{lab.lower().replace('-', 'm')}_20260923", po["rmse_over_sd"], "dimensionless",
                        f"Pooled out-of-fold RMSE over SD on the ORIGINAL scale ({UNITS[v['response']]}) for variant {lab} of {v['response']} (transform {v['transform']}, noise floor {v['noise_floor']} {v['noise_floor_units']})",
                        f"Original-scale predictive coverage {po['picp95_predictive']:.3f}; clipped predictions {po['clipped_predictions']}; per-fold original rmse/sd {[round(s, 4) for s in v['per_fold_original_rmse_over_sd']]}; "
                        f"model-scale diagnostic per fold {[round(s, 4) for s in v['per_fold_model_scale_rmse_over_sd_diagnostic']]}; every fold's optimizer success {v['all_folds_optimizer_success']}.",
                        f"predictions/remediation_cv_{lab}.csv"))
    for resp, sel in selected.items():
        st = status[resp]
        if sel["is_base"]:
            rows.append(row(f"gpr_remed_selected_{resp.lower()}_20260923", sel["variant"], "label", f"CV-selected variant for {resp}: the base protocol (no new holdout use; the stage-one score stands)",
                            f"Pooled original CV {sel['cv_original']:.4f}; candidates {json.dumps({k: round(x, 4) for k, x in sel['candidates'].items()})}; resolved {st['resolved']}.", "stage1d_remediation_summary.json"))
        else:
            f = finals[sel["variant"]]; ho = f["holdout_original_scale"]
            rows.append(row(f"gpr_remed_selected_{resp.lower()}_holdout_rmse_over_sd_20260923", ho["rmse_over_sd"], "dimensionless",
                            f"Holdout RMSE over SD on the ORIGINAL scale ({UNITS[resp]}) of {resp} for the CV-selected variant {sel['variant']}, one scoring on the 60 retained holdouts",
                            f"Criterion {CRIT[resp]}, met {ho['meets_rmse']}; original-scale predictive coverage {ho['picp95_predictive']:.3f}, in band {ho['meets_coverage']}; jointly {ho['meets']}; clipped {ho['clipped_predictions']}; "
                            f"{f['interval_rule']}; model-scale diagnostic rmse/sd {f['holdout_model_scale_diagnostic']['rmse_over_sd']:.4f}; pooled original CV {sel['cv_original']:.4f} against base {sel['base_cv_original']}; "
                            f"optimizer success {f['kept_success']}, {f['kept_nit']} iterations. Response resolved: {st['resolved']}.", f"predictions/remediation_holdout_{sel['variant']}.csv"))
    rows.append(row("gpr_remed_pred_r1a_20260923", "HELD" if r1a["held"] else "FAILED", "verdict", "Registered prediction R1a: the raw noise floor at 1e-3 years squared improves the pooled original-scale CV of mean lifetime by less than 0.01 and the selected variant's holdout score stays above 0.15", json.dumps(r1a)[:400], "stage1d_remediation_summary.json"))
    rows.append(row("gpr_remed_pred_r1b_20260923", "HELD" if r1b["held"] else "FAILED", "verdict", "Registered prediction R1b: no spread variant reaches 0.25 on the pooled original-scale CV", json.dumps(r1b)[:400], "stage1d_remediation_summary.json"))
    for _, c in cens.iterrows():
        bid = c["L_mean_bin"].replace("[", "").replace(")", "").replace(", ", "_to_").replace(".", "p")
        for col, what in (("share_any_censored_module", "at least one module operating at twenty years"), ("share_censor_frac_over_0p05", "a censored fraction above 0.05, the map's threshold")):
            rows.append(row(f"gpr_descriptive_censoring_{col}_bin_{bid}_20260923", f"{c[col]:.4f}", "fraction",
                            f"Share of the sampled static runs (adaptive design, 660 runs) whose recorded fleet mean truncated lifetime lies in {c['L_mean_bin']} years that have {what}",
                            f"n {int(c['n'])}; mean censor fraction in the bin {c['mean_censor_frac']:.4f}. DESCRIPTIVE of the sampled runs, not of the uniform evaluation population, and not a replacement for the failed censor-fraction model.",
                            "effects/descriptive_censoring_by_mean_lifetime_sampled_runs.csv", loc="companion Section 3.2 censoring statement"))
    out = HERE / "registry_rows_stage1d_remediation_20260923.json"; out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage R1 (corrected per 684) started {started}, done in {summary['seconds']:.0f} s on {a.workers} workers: "
                 + "; ".join(f"{r}: {s['variant']} pooled original CV {s['cv_original']:.3f} (base {s['base_cv_original']}), resolved {status[r]['resolved']}" for r, s in selected.items())
                 + f"; R1a {r1a['held']}, R1b {r1b['held']}; {len(rows)} rows\n")
    r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip())
    if r.returncode == 0 and not a.dry_run_registry:
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-replace-0923", "--row-json", str(out)], capture_output=True, text=True, cwd=str(CODES))
        print(r.stdout.strip()[-400:], r.stderr.strip()[-300:])
    log(f"done in {summary['seconds']:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
