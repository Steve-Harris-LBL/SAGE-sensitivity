# -*- coding: utf-8 -*-
"""Stage 4b of the GP replacement (ticket 86): the static models refitted on the campaign's 600 training runs plus the extension's
space-filling runs (EXTENSION_PLAN.md), scored on the original 60 holdouts and on the extension's 60 validation runs, with the
use count of each set derived at run time from the archived executions (use_history(); FROM-DELL17-689), never hard-coded;
learning curve on the extension's validation runs (prespecified points, each a scoring use, listed per execution); effects, map
and coherent ranks for every model that meets its criteria; registered predictions P10 to P13 scored. Runs at any completion
count (an interim below 600 extension training runs is diagnostic and says so); every execution is archived whole under
stage4_runs/n<extension train count>_<timestamp>/ and appended to the use history of every later execution.

Responses (same definitions as stages one, R1 and 3): L_mean, L_sd, L_p5 (years, truncated at 20), logR (log fleet mean lifetime
net revenue), C (censored fraction, auxiliary), logRPSY (log of fleet mean revenue over fleet mean truncated lifetime, the
manuscript's definition). Protocol as stage one (gpfit_common: Matern 3/2, fitted homoscedastic noise with the protocol's
bounds, 3 starts for finals, 1 for CV and learning-curve fits, tolerance 1e-4, 150 iterations). The training set is declared a
mixture of the adaptive campaign design (600) and the space-filling extension (up to 600); the evaluation population is the
equal-shares population of stage 1b, unchanged.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage4b_static_extension_fits.py" --workers 7
"""
from __future__ import annotations

import argparse
import hashlib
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
from stage1b_rescore_effects import PARAMS, RANGES, I_HOURS, I_PRICE  # noqa: E402

USE_HISTORY = ""   # set in main() from the archived executions

UCOLS = ["u_" + p for p in PARAMS]
CODES = HERE.parents[1]
REL = "SAGE sensitivity/gp_replacement_20260923/"
RESPONSES = {"L_mean": (False, 0.15), "L_sd": (False, 0.25), "L_p5": (False, 0.25), "logR": (True, 0.15), "C": (False, 0.25), "logRPSY": (True, 0.15)}
ORIGINAL_OF = {"logR": "R", "logRPSY": "RPSY"}
UNITS = {"L_mean": "years", "L_sd": "years", "L_p5": "years", "logR": "USD per module", "C": "fraction", "logRPSY": "USD per module per year"}
NAMES = {"L_mean": "fleet mean truncated module lifetime", "L_sd": "within-fleet SD of truncated module lifetimes", "L_p5": "fifth-percentile truncated module lifetime",
         "logR": "fleet mean lifetime net revenue", "C": "fraction of modules operating at twenty years", "logRPSY": "fleet revenue per service year (ratio of fleet means)"}
HORIZON = 20.0
EXPECTED_LIVE = {"notebook_sha256_16": "F15D9854239D2FFC", "params_sha256_16": "F478D8221944EB1D"}
CURVE = (600, 750, 900, 1050, 1200)
Z95 = 1.959964


def use_history() -> str:
    """The validation-use record is derived from the archived executions, never hard-coded (FROM-DELL17-689): every earlier stage 4b
    execution scored BOTH holdout sets (the final model on each, and the learning-curve fits on the fresh set), so each archive
    counts as one scoring use of each set, and this execution is the next."""
    prior = sorted(Path(HERE / "stage4_runs").glob("n*_*/summary.json")) if (HERE / "stage4_runs").exists() else []
    lines = []
    for f in prior:
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            curve = j.get("learning_curve_fresh60", {}).get("L_mean", {})
            lines.append(f"{f.parent.name}: {j.get('n_extension_train')} extension training runs, {'full' if j.get('full') else 'interim diagnostic'}, final models scored on both sets, "
                         f"learning-curve fits scored on the fresh set at {sorted(curve.keys(), key=int) if curve else 'none'}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"{f.parent.name}: unreadable ({e})")
    k = len(prior)
    return ("Uses of the original 60 holdouts: (1) campaign acquisition diagnostics; (2) stage-one scoring and learning curve, 2026-09-23; (3) stage 1c; (4) stage R1; "
            + "; ".join(f"({5 + i}) stage 4b execution {l}" for i, l in enumerate(lines)) + f"; ({5 + k}) this execution. "
            f"Uses of the extension's 60 validation runs: " + ("; ".join(f"({i + 1}) stage 4b execution {l}" for i, l in enumerate(lines)) + f"; ({k + 1}) this execution" if lines else "(1) this execution, their first")
            + ". The learning-curve scorings on the fresh set are prespecified (EXTENSION_PLAN.md) and are listed per execution above.")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def extension_rows(design: pd.DataFrame, runs: Path) -> tuple[pd.DataFrame, dict]:
    rows, used = [], {}
    for _, s in design.iterrows():
        rn = s["run_name"]; fj, sj = runs / f"fleet_{rn}.csv", runs / f"summary_{rn}.json"
        if not (fj.exists() and sj.exists()):
            continue
        meta = json.loads(sj.read_text(encoding="utf-8"))
        for k, v in EXPECTED_LIVE.items():
            if meta.get(k) != v:
                raise SystemExit(f"REFUSING: {rn} records {k}={meta.get(k)}, not the guaranteed pair")
        if meta.get("price_model") != "legacy" or meta.get("hourly_records_kept") != 0:
            raise SystemExit(f"REFUSING: {rn} did not run with price_model legacy and hourly_records_kept 0")
        f = pd.read_csv(fj); life = np.minimum(f["lifespan_years"].to_numpy(float), HORIZON); rev = f["revenue"].to_numpy(float)
        if len(life) != 100:
            raise SystemExit(f"REFUSING: {rn} has {len(life)} modules")
        rows.append({"run_name": rn, "role": s["role"], "design_index": int(s["design_index"]), "random_seed": int(s["random_seed"]), "fleet_seed": int(s["fleet_seed"]),
                     "L_mean": float(life.mean()), "L_sd": float(life.std(ddof=1)), "L_p5": float(np.percentile(life, 5)), "R": float(rev.mean()), "logR": float(np.log(rev.mean())),
                     "C": float(np.mean(life >= HORIZON - 1e-9)), "RPSY": float(rev.mean() / life.mean()), "logRPSY": float(np.log(rev.mean() / life.mean())), **{c: float(s[c]) for c in UCOLS}})
        used[rn] = {"summary_sha256_16": sha16(sj), "fleet_sha256_16": sha16(fj)}
    return pd.DataFrame(rows), used


def back(is_log: bool, m: np.ndarray, s: np.ndarray, nv: float):
    sp = np.sqrt(s ** 2 + nv)
    if is_log:
        return np.exp(m + 0.5 * s ** 2), np.exp(m - Z95 * sp), np.exp(m + Z95 * sp)
    return m, m - Z95 * sp, m + Z95 * sp


def holdout_frame(resp: str, is_log: bool, te: pd.DataFrame, hp: dict) -> pd.DataFrame:
    m, s = np.asarray(hp["m"], float), np.asarray(hp["s"], float); nv = float(hp["noise_var"]); point, lo, hi = back(is_log, m, s, nv)
    return pd.DataFrame({"run_name": te["run_name"], "observed_original": te[ORIGINAL_OF.get(resp, resp)].to_numpy(float), "observed_model_scale": te[resp].to_numpy(float),
                         "latent_mean_model_scale": m, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv, "pred_original": point, "lo95_original": lo, "hi95_original": hi})


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=7); ap.add_argument("--dry-run-registry", action="store_true"); a = ap.parse_args()
    t0 = time.time(); stamp = time.strftime("%Y%m%d_%H%M%S")
    global USE_HISTORY
    USE_HISTORY = use_history()
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    s_tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); s_te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    for d in (s_tr, s_te):
        d["RPSY"] = d["R"] / d["L_mean"]; d["logRPSY"] = np.log(d["RPSY"])
    design = pd.read_csv(HERE / "static_extension_design.csv")
    ext, used = extension_rows(design, HERE / "static_extension_runs")
    e_tr = ext[ext.role == "train"].sort_values("design_index").reset_index(drop=True); e_va = ext[ext.role == "val"].sort_values("design_index").reset_index(drop=True)
    n_ext = len(e_tr); full = bool(n_ext >= 600 and len(e_va) >= 60)
    log(f"extension runs complete: train {n_ext} of 600, val {len(e_va)} of 60; {'FULL' if full else 'INTERIM, diagnostic'}")
    if len(e_va) < 30 or n_ext < 100:
        raise SystemExit("REFUSING: too few extension runs to score anything (need 30 val and 100 train)")
    arch = HERE / "stage4_runs" / f"n{n_ext}_{stamp}"; arch.mkdir(parents=True, exist_ok=False); rel_arch = f"stage4_runs/n{n_ext}_{stamp}"
    e_tr.to_csv(arch / "extension_train_rows.csv", index=False); e_va.to_csv(arch / "extension_val_rows.csv", index=False)
    tr = pd.concat([s_tr.assign(source="campaign"), e_tr.assign(source="extension")], ignore_index=True)
    tr.to_csv(arch / "training_rows_mixture.csv", index=False)
    X, XT, XV = tr[UCOLS].to_numpy(float), s_te[UCOLS].to_numpy(float), e_va[UCOLS].to_numpy(float)
    XH = np.vstack([XT, XV])      # held rows: original 60 first, then the fresh ones
    jobs = []
    for resp, (is_log, crit) in RESPONSES.items():
        y = tr[resp].to_numpy(float); yh = np.concatenate([s_te[resp].to_numpy(float), e_va[resp].to_numpy(float)])
        jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"ext_{resp}_final", crit))
        for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
            jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"ext_{resp}_cv{k}", crit))
        if resp in ("L_mean", "logR", "logRPSY"):
            for n in CURVE:
                if n - 600 <= n_ext and n < 600 + n_ext + 1 and n != 600 + n_ext:
                    sub = np.arange(600 + (n - 600))       # campaign 600 then the first n - 600 extension training runs in Sobol order
                    jobs.append((is_log, "cv", X[sub], y[sub], XV, e_va[resp].to_numpy(float), gc.CV_STARTS, gc.SEED, f"ext_{resp}_curve{n}", crit))
    jobs.sort(key=lambda j: -len(j[3]))
    log(f"{len(jobs)} fits on {a.workers} workers ({len(X)} training rows: 600 campaign + {n_ext} extension)")
    res = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); res[r["label"]] = r
            log("  %-22s %4d rows loglik %9.3f success %-5s nit %3d held rmse/sd %.3f %4.0fs" % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], r["held"]["rmse_over_sd"], r["seconds"]))
    (arch / "fit_records.json").write_text(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("held_pred", "_pickle")} for k, v in res.items()}, indent=1, default=str), encoding="utf-8")
    summary = {"n_extension_train": n_ext, "n_extension_val": int(len(e_va)), "n_training_rows": int(len(X)), "full": full, "archive_dir": rel_arch, "responses": {}, "learning_curve_fresh60": {}, "effects": {}, "rank_uncertainty_joint": {}}
    models = {}
    U = np.load(HERE / "predictions" / "population_u_8192_equal_shares.npy")
    for resp, (is_log, crit) in RESPONSES.items():
        r = res[f"ext_{resp}_final"]; g = pickle.loads(r.pop("_pickle")); models[resp] = g
        with open(arch / f"static1200_{resp}.pkl", "wb") as fh:
            pickle.dump(g, fh)
        hp = r["held_pred"]; m, s, nv = np.asarray(hp["m"], float), np.asarray(hp["s"], float), float(hp["noise_var"])
        yT, yV = s_te[resp].to_numpy(float), e_va[resp].to_numpy(float); nT = len(yT)
        sc = {}
        for key, sl, y in (("original60", slice(0, nT), yT), ("fresh60", slice(nT, None), yV)):
            mm, ss = m[sl], s[sl]; sp = np.sqrt(ss ** 2 + nv); z = (y - mm) / sp
            d = {"n": int(len(y)), "rmse_over_sd": float(np.sqrt(np.mean((mm - y) ** 2)) / np.std(y, ddof=1)), "picp95_predictive": float(np.mean(np.abs(z) <= Z95)), "criterion": crit}
            if is_log:
                yo = np.exp(y); point, lo, hi = back(True, mm, ss, nv)
                d["rmse_original_over_sd"] = float(np.sqrt(np.mean((point - yo) ** 2)) / np.std(yo, ddof=1)); d["picp95_original_predictive"] = float(np.mean((yo >= lo) & (yo <= hi)))
            d["meets_rmse"] = bool(d["rmse_over_sd"] < crit); d["meets_coverage"] = bool(gc.COVERAGE_BAND[0] <= d["picp95_predictive"] <= gc.COVERAGE_BAND[1]); d["meets"] = bool(d["meets_rmse"] and d["meets_coverage"])
            sc[key] = d
        summary["responses"][resp] = {"scores": sc, "meets_both_holdouts": bool(sc["original60"]["meets"] and sc["fresh60"]["meets"]),
                                      "cv_rmse_over_sd_mean": float(np.mean([res[f"ext_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                      "kept_success": r["kept_success"], "kept_nit": r["kept_nit"], "kept_at_bound": r["kept_at_bound"], "hyperparameters": r["hyperparameters"], "fitted_noise_sd": float(np.sqrt(nv))}
        holdout_frame(resp, is_log, s_te, {"m": m[:nT], "s": s[:nT], "noise_var": nv}).to_csv(arch / f"holdout_predictions_original60_{resp}.csv", index=False)
        holdout_frame(resp, is_log, e_va, {"m": m[nT:], "s": s[nT:], "noise_var": nv}).to_csv(arch / f"holdout_predictions_fresh60_{resp}.csv", index=False)
        log(f"  {resp:8s} original60 {sc['original60']['rmse_over_sd']:.4f} cov {sc['original60']['picp95_predictive']:.3f} | fresh60 {sc['fresh60']['rmse_over_sd']:.4f} cov {sc['fresh60']['picp95_predictive']:.3f} | crit {crit} meets both {summary['responses'][resp]['meets_both_holdouts']}")
        if resp in ("L_mean", "logR", "logRPSY"):
            curve = {}
            g600 = pickle.load(open(HERE / "models" / ("static_logRPSY.pkl" if False else f"static_{resp}.pkl"), "rb")) if resp != "logRPSY" else pickle.load(open(HERE / "models" / "static_remed_RPSY_ratio_of_means_log.pkl", "rb"))
            m6, s6 = gc.predict(g600, XV); curve["600"] = float(np.sqrt(np.mean((m6 - yV) ** 2)) / np.std(yV, ddof=1))
            for n in CURVE:
                if f"ext_{resp}_curve{n}" in res:
                    curve[str(n)] = res[f"ext_{resp}_curve{n}"]["held"]["rmse_over_sd"]
            curve[str(600 + n_ext)] = sc["fresh60"]["rmse_over_sd"]
            summary["learning_curve_fresh60"][resp] = dict(sorted(curve.items(), key=lambda kv: int(kv[0])))
        if summary["responses"][resp]["meets_both_holdouts"] or resp in ("L_mean",):
            log(f"  effects for {resp}" + ("" if summary["responses"][resp]["meets_both_holdouts"] else " (diagnostic)"))
            summary["effects"][resp] = gc.effects(is_log, g, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
            summary["rank_uncertainty_joint"][resp] = gc.coherent_ranks(is_log, g, U[:gc.N_UNC_POINTS // 2], PARAMS, summary["effects"][resp]["ranking"], I_HOURS)
    mL = gc.original_scale_mean(False, models["L_mean"], U)
    cls = np.where(mL < 5.0, "below_5", np.where(mL < 19.99, "5_to_19.99", "at_least_19.99"))
    summary["map"] = {"shares": {k: float(np.mean(cls == k)) for k in ("below_5", "5_to_19.99", "at_least_19.99")}, "median_predicted_L_mean_years": float(np.median(mL)),
                      "label": "completed" if summary["responses"]["L_mean"]["meets_both_holdouts"] else "diagnostic"}
    # registered predictions
    lm = summary["responses"]["L_mean"]["scores"]; rp = summary["responses"]["logRPSY"]["scores"]["fresh60"]; sd = summary["responses"]["L_sd"]["scores"]
    preds = {"P10": {"original60": lm["original60"]["rmse_over_sd"], "fresh60": lm["fresh60"]["rmse_over_sd"], "held": bool(full and lm["original60"]["rmse_over_sd"] < 0.155 and lm["fresh60"]["rmse_over_sd"] < 0.160)},
             "P11": {"original60": sd["original60"]["rmse_over_sd"], "fresh60": sd["fresh60"]["rmse_over_sd"], "held": bool(sd["original60"]["rmse_over_sd"] > 0.25 and sd["fresh60"]["rmse_over_sd"] > 0.25)},
             "P12": {"fresh60_original_scale": rp.get("rmse_original_over_sd"), "fresh60_log": rp["rmse_over_sd"], "held": bool(rp["rmse_over_sd"] < 0.20 and rp["rmse_over_sd"] >= 0.15)},
             "P13": {"difference": abs(lm["original60"]["rmse_over_sd"] - lm["fresh60"]["rmse_over_sd"]), "held": bool(abs(lm["original60"]["rmse_over_sd"] - lm["fresh60"]["rmse_over_sd"]) <= 0.02)},
             "criterion_test_L_mean_0p15": {"original60": lm["original60"]["meets"], "fresh60": lm["fresh60"]["meets"]}}
    if not full:
        for v in preds.values():
            if isinstance(v, dict) and "held" in v:
                v["note"] = "INTERIM below the full extension count; scored for information only"
    summary["predictions_scored"] = preds; summary["validation_set_use_history"] = USE_HISTORY
    summary["seconds_total"] = round(time.time() - t0, 1); summary["machine"] = os.environ.get("COMPUTERNAME", "")
    manifest = {"archive_dir": rel_arch, "stamp": stamp, "n_extension_train": n_ext, "n_extension_val": int(len(e_va)), "extension_runs": used,
                "sources": {f: sha16(HERE / f) for f in ("stage4b_static_extension_fits.py", "gpfit_common.py", "static_extension_design.csv", "predictions/static_train_rows.csv", "predictions/static_test_rows.csv", "predictions/population_u_8192_equal_shares.npy")},
                "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable}
    (arch / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (arch / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    (HERE / f"stage4b_static_extension_summary_n{n_ext}.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    (HERE / "stage4b_static_extension_summary_latest.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    # registry rows (full run only; an interim registers nothing)
    n_rows = 0
    if full and not a.dry_run_registry:
        cond = (f"STEVE_ASUS; static price model; GP on {len(X)} training runs (600 adaptive campaign + {n_ext} space-filling extension, EXTENSION_PLAN.md), same protocol as stage one; scored on the original 60 holdouts "
                f"and on the extension's 60 validation runs; archive {rel_arch}. " + USE_HISTORY)
        def row(id_, value, units, definition, note, outfile, loc="companion Sections 3.1 and 3.2 (static columns), extension of the static arm"):
            return {"id": id_, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                    "computing_script": REL + "stage4b_static_extension_fits.py", "output_file": REL + outfile, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                    "date_computed": time.strftime("%Y-%m-%d"), "note": note + " Written by session Marcus on STEVE_ASUS."}
        rows = []
        for resp, r in summary["responses"].items():
            for key in ("original60", "fresh60"):
                sc = r["scores"][key]
                rows.append(row(f"gpr_static1200_{resp.lower()}_{key}_rmse_over_sd_20260925", sc["rmse_over_sd"], "dimensionless", f"Held-out RMSE over SD of the 1,200-run static GP for {NAMES[resp]} on the {key.replace('60', ' 60')} holdout runs",
                                f"Criterion {sc['criterion']}, RMSE met {sc['meets_rmse']}; predictive coverage {sc['picp95_predictive']:.3f}, in band {sc['meets_coverage']}; jointly {sc['meets']}"
                                + (f"; original scale {sc['rmse_original_over_sd']:.4f}, coverage {sc['picp95_original_predictive']:.3f}" if "rmse_original_over_sd" in sc else "") + f"; CV mean {r['cv_rmse_over_sd_mean']:.4f}; optimizer success {r['kept_success']}, {r['kept_nit']} iterations, at bound {r['kept_at_bound']}.",
                                f"{rel_arch}/holdout_predictions_{key}_{resp}.csv"))
        for resp, curve in summary["learning_curve_fresh60"].items():
            for n, v in curve.items():
                rows.append(row(f"gpr_static1200_{resp.lower()}_learning_curve_fresh60_n{n}_20260925", v, "dimensionless", f"RMSE over SD on the fresh 60 validation runs of the static GP for {NAMES[resp]} trained on {n} runs (600 campaign runs plus the first {int(n) - 600} extension runs in Sobol order)",
                                "One start for the curve fits (600: the stage-one model; the full count: the three-start final).", f"{rel_arch}/summary.json"))
        for resp, ef in summary["effects"].items():
            label = "completed replacement" if summary["responses"][resp]["meets_both_holdouts"] else "DIAGNOSTIC (model below its criteria)"
            cr = summary["rank_uncertainty_joint"][resp]["per_parameter"]
            for k, (p, v) in enumerate(ef["ranking"]):
                pr = ef["params"][p]; q = cr[p]
                rows.append(row(f"gpr_static1200_{resp.lower()}_effect_{p}_mean_abs_per_range_20260925", f"{v:.6g}", UNITS[resp] + " per full swept range", f"{pr['ranking_stat_definition'].capitalize()} of the 1,200-run static GP posterior mean of {NAMES[resp]} with respect to {p}; rank {k + 1} of 12",
                                f"Coherent 90 percent rank interval [{q['rank_p05']}, {q['rank_p95']}], share of draws at the rank {q['share_draws_at_population_rank']:.3f}" + (f"; signed full-range contrast {pr['full_range_contrast']['mean_signed']:.6g}, share positive {pr['full_range_contrast']['share_positive']:.3f}; per unit {pr['derivative_per_unit']['mean_signed']:.6g} ({pr['derivative_per_unit']['unit']})" if "full_range_contrast" in pr else f"; 2 to 4 h contrast {pr['contrast_0_to_1']['mean_signed']:.6g}") + f". {label}.", f"{rel_arch}/summary.json"))
                if "full_range_contrast" in pr:
                    rows.append(row(f"gpr_static1200_{resp.lower()}_effect_{p}_per_unit_20260925", f"{pr['derivative_per_unit']['mean_signed']:.6g}", f"{UNITS[resp]} {pr['derivative_per_unit']['unit']}", f"Mean signed derivative of the 1,200-run static GP posterior mean of {NAMES[resp]} with respect to {p}, {pr['derivative_per_unit']['unit']}", f"Population 5th to 95th {pr['derivative_per_unit']['p05']:.6g} to {pr['derivative_per_unit']['p95']:.6g}. {label}.", f"{rel_arch}/summary.json"))
                    rows.append(row(f"gpr_static1200_{resp.lower()}_effect_{p}_full_range_contrast_20260925", f"{pr['full_range_contrast']['mean_signed']:.6g}", UNITS[resp], f"Mean over the population of the 1,200-run static GP posterior mean of {NAMES[resp]} at the upper bound of {p} minus at its lower bound", f"Share positive {pr['full_range_contrast']['share_positive']:.3f}; population 5th to 95th {pr['full_range_contrast']['p05']:.6g} to {pr['full_range_contrast']['p95']:.6g}. {label}.", f"{rel_arch}/summary.json"))
                else:
                    rows.append(row(f"gpr_static1200_{resp.lower()}_effect_hours_2_to_4_20260925", f"{pr['contrast_0_to_1']['mean_signed']:.6g}", UNITS[resp], f"Mean change in the 1,200-run static GP posterior mean of {NAMES[resp]} when daily discharge duration moves from 2 to 4 h", f"2 to 3 h {pr['contrast_0_to_0.5']['mean_signed']:.6g}, 3 to 4 h {pr['contrast_0.5_to_1']['mean_signed']:.6g}; share positive {pr['contrast_0_to_1']['share_positive']:.3f}. {label}.", f"{rel_arch}/summary.json"))
                rows.append(row(f"gpr_static1200_{resp.lower()}_rank_{p.lower()}_joint_20260925", k + 1, "rank", f"Population point rank of {p} for {NAMES[resp]} under the 1,200-run static GP", f"Coherent interval [{q['rank_p05']}, {q['rank_p95']}]; mode {q['rank_mode']}. {label}.", f"{rel_arch}/summary.json"))
        for k, v in summary["map"]["shares"].items():
            rows.append(row(f"gpr_static1200_map_share_{k.replace('.', 'p')}_20260925", f"{v:.6g}", "fraction", f"Share of the 8,192-point population whose 1,200-run static GP predicted fleet mean truncated lifetime is {k.replace('_', ' ')} years", f"Median predicted {summary['map']['median_predicted_L_mean_years']:.4f} y; {summary['map']['label']}.", f"{rel_arch}/summary.json"))
        for k, v in preds.items():
            if "held" in v:
                rows.append(row(f"gpr_static1200_pred_{k.lower()}_20260925", "HELD" if v["held"] else "FAILED", "verdict", f"Registered prediction {k} of EXTENSION_PLAN.md", json.dumps({kk: vv for kk, vv in v.items() if kk != 'held'})[:500], f"{rel_arch}/summary.json"))
        rp_ = HERE / f"registry_rows_stage4b_static1200_{stamp}.json"; rp_.write_text(json.dumps(rows, indent=1), encoding="utf-8"); n_rows = len(rows)
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip()[-100:])
        if r.returncode == 0:
            r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-replace-0923", "--row-json", str(rp_)], capture_output=True, text=True, cwd=str(CODES))
            print(r.stdout.strip()[-120:], r.stderr.strip()[-200:])
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 4b at {n_ext} extension training runs ({'FULL' if full else 'INTERIM diagnostic'}), archive {rel_arch}: "
                 + "; ".join(f"{r} original60 {v['scores']['original60']['rmse_over_sd']:.3f} fresh60 {v['scores']['fresh60']['rmse_over_sd']:.3f}" for r, v in summary["responses"].items())
                 + f"; L_mean curve on fresh60 {summary['learning_curve_fresh60'].get('L_mean')}; P10 {preds['P10']['held']}; {n_rows} rows; {summary['seconds_total']:.0f} s\n")
    log(f"done in {summary['seconds_total']:.0f} s; archive {rel_arch}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
