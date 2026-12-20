# -*- coding: utf-8 -*-
"""Stage 5b of the GP replacement (ticket 91): both arms refitted over the WIDENED gradient box, 1 to 9 degrees Celsius.

GRADIENT_1TO9_PLAN.md (registered before the campaign) declares this analysis. In one paragraph: every stored row keeps its
physical gradient and its responses and moves to the upper half of the widened unit coordinate, u_new = (g - 1)/8 = 0.5 + 0.5
u_old; the 660 new coordinates of gradient_1to9_design.csv (gradient confined to 1 to 5 C, both arms on the same seeds) are
read from gradient_1to9_static_runs/ and gradient_1to9_evolving_runs/ with the same response definitions as stages 1 to 4;
the static arm refits the six responses on 600 campaign + 600 extension + 600 new training rows (1,800, declared a mixture of
adaptive, space-filling in 5 to 9 and space-filling in 1 to 5), the evolving arm on 600 + 600 new (1,200); each arm is scored
SEPARATELY on every held-out set it has (static: the original 60, the extension's 60, the new region's 60; evolving: the
original 60 pairs and the new region's 60) and on the union, so a score that describes only the old half cannot pass as the
model's; effects on the 8,192-point equal-shares population (the same unit points, now mapped over 1 to 9 in the gradient), with
the per-degree slope beside the per-full-range figure for the gradient and the slope reported on each half of the population
separately so that the definitional doubling of a per-range effect is separable from the response; the paired comparison
extended to 1,320 direct pairs; and predictions P-G1 to P-G4 scored. Protocol as stage one (gpfit_common). Runs at any
completion count (an interim below 600 new training runs in either arm is diagnostic and says so); every execution is archived
whole under stage5_runs/s<static new train>_e<evolving new train>_<stamp>/.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage5b_gradient_1to9_fits.py" --workers 7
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
from stage1b_rescore_effects import PARAMS, RANGES as OLD_RANGES, I_HOURS, I_PRICE  # noqa: E402

import importlib.util as _ilu
_fn_spec = _ilu.spec_from_file_location("fleet_noise_20260927", HERE.parent / "_ops" / "gp_assembly_20260926" / "fleet_noise_20260927.py")
fn = _ilu.module_from_spec(_fn_spec); _fn_spec.loader.exec_module(fn)      # row_noise, fleet_file, truncated_lifetimes; B = 2000, seeded from the run name
NOISE_RESPONSES = ("L_mean", "L_sd", "L_p5")        # treatment one applies to these; logR, C and logRPSY keep one learned constant (FROM-DELL17-727 item 1)
VCOL = {r: f"var_{r}" for r in NOISE_RESPONSES}
NOISE_STORED_CSV = HERE.parent / "_ops" / "gp_assembly_20260926" / "per_row_noise_stored_20260927.csv"
GRAD = "vertical_temp_gradient_C"
I_GRAD = PARAMS.index(GRAD)
OLD_LO, OLD_HI, NEW_LO, NEW_HI = 5.0, 9.0, 1.0, 9.0
RANGES = dict(OLD_RANGES); RANGES[GRAD] = (NEW_LO, NEW_HI)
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
ARMS = {"static": "legacy", "evolving": "basis"}
Z95 = 1.959964
STAGE4_ARCHIVE = HERE / "stage4_runs" / "n600_20260925_205809"       # the full static extension (STATUS.md 2026-09-25 21:31)
STAGE3_ARCHIVE = HERE / "stage3_runs" / "n600_20260924_204523"       # the full evolving campaign (STATUS.md 2026-09-24 20:56); predictions/evolving_train_rows.csv is the 407-row interim
PREVIOUS_STATIC_L_MEAN = {"original60": 0.1491, "fresh60": 0.1325}      # P-G4's reference, registry gpr_static1200_l_mean_*_rmse_over_sd_20260925
PREVIOUS_GRAD_CONTRAST = 0.7919                                          # P-G2's reference, gpr_check87_l_mean_full_range_contrast_vertical_temp_gradient_c_magnitude_20260926
# the committed baseline configuration, sage_params.csv F478D822 (checked against the file at run time)
BASELINE_PHYS = {"container_baseline": 22.0, "E_a_cal": 53000.0, "num_discharge_hours": 4.0, "beta_cal": 1.0, "beta_cyc": 1.0, "alpha_cal": 1.5,
                 "calendar_fade_at_horizon": 0.0472803699, "k_cyc": 5.0e-5, "vertical_temp_gradient_C": 5.0, "sigma_manufacturing_quality": 0.02,
                 "degradation_price_usd_per_unit_fade": 1047818.115971566, "eta_bol": 0.95}


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def widen(df: pd.DataFrame) -> pd.DataFrame:
    """Stored rows drawn in the (5, 9) box: recompute the gradient's unit coordinate under (1, 9). Physical value unchanged."""
    df = df.copy()
    u_old = df["u_" + GRAD].to_numpy(float)
    if GRAD in df.columns:
        g = df[GRAD].to_numpy(float)
        if not np.allclose(g, OLD_LO + (OLD_HI - OLD_LO) * u_old, atol=1e-9):
            raise SystemExit("REFUSING: a stored row's physical gradient does not match its (5, 9) unit coordinate")
    else:
        g = OLD_LO + (OLD_HI - OLD_LO) * u_old
        df[GRAD] = g
    df["u_" + GRAD + "_old_box"] = u_old
    df["u_" + GRAD] = (g - NEW_LO) / (NEW_HI - NEW_LO)
    return df


def add_row_noise(df: pd.DataFrame) -> pd.DataFrame:
    """Each row's measured sampling variances of L_mean, L_sd and L_p5 from its own fleet file (fleet_noise_20260927.row_noise, B = 2000,
    seeded from the run name). Refuses if the recomputed statistics differ from the row's stored values, which would mean a mis-joined
    fleet file. Returns the frame with var_L_mean, var_L_sd, var_L_p5 added."""
    df = df.copy(); vals = {c: [] for c in VCOL.values()}
    for rn, Lm, Ls, Lp in zip(df["run_name"], df["L_mean"], df["L_sd"], df["L_p5"]):
        life = fn.truncated_lifetimes(fn.fleet_file(rn)); r = fn.row_noise(life, rn)
        if abs(r["L_mean"] - Lm) > 1e-9 or abs(r["L_sd"] - Ls) > 1e-9 or abs(r["L_p5"] - Lp) > 1e-9:
            raise SystemExit(f"REFUSING: {rn}: recomputed statistics {r['L_mean']}, {r['L_sd']}, {r['L_p5']} differ from the row's {Lm}, {Ls}, {Lp}")
        for resp, c in VCOL.items():
            vals[c].append(r[f"var_{resp}"])
    for c, v in vals.items():
        df[c] = v
    return df


def check_noise_against_stored(frames: list) -> dict:
    """Compares the variances computed here with DELL-17's per_row_noise_stored_20260927.csv where a run appears in both; a difference is a finding."""
    if not NOISE_STORED_CSV.exists():
        return {"stored_file": None, "compared": 0}
    st = pd.read_csv(NOISE_STORED_CSV).set_index("run_name")
    n, worst = 0, 0.0
    for d in frames:
        common = d[d["run_name"].isin(st.index)]
        for c in VCOL.values():
            diff = np.abs(common[c].to_numpy(float) - st.loc[common["run_name"], c].to_numpy(float))
            if len(diff):
                worst = max(worst, float(diff.max())); n += int(len(diff))
    return {"stored_file": str(NOISE_STORED_CSV.relative_to(CODES)), "compared": n, "max_abs_difference": worst, "agree_to_1e-12": bool(worst <= 1e-12)}


def u_of_phys(p: str, v: float) -> float:
    lo, hi = RANGES[p]
    if p == "degradation_price_usd_per_unit_fade":
        return (np.log10(v) - np.log10(lo)) / (np.log10(hi) - np.log10(lo))
    if p == "num_discharge_hours":
        return {2.0: 0.0, 3.0: 0.5, 4.0: 1.0}[float(v)]
    return (v - lo) / (hi - lo)


def check_baseline_against_params() -> None:
    sp = pd.read_csv(CODES / "SAGE" / "sage_params.csv", usecols=[0, 1, 2], names=["name", "type", "value"], header=0, dtype=str, keep_default_na=False)
    vals = dict(zip(sp["name"], sp["value"]))
    for p, v in BASELINE_PHYS.items():
        key = "eta_discharge_bol" if p == "eta_bol" else p
        got = float(vals[key])
        if abs(got - v) > 1e-9 * max(1.0, abs(v)):
            raise SystemExit(f"REFUSING: sage_params.csv has {key} = {got}, this script assumes {v}")


def new_rows(design: pd.DataFrame, arm: str) -> tuple[pd.DataFrame, dict]:
    runs = HERE / f"gradient_1to9_{arm}_runs"; prefix = "" if arm == "static" else "evo_"
    rows, used = [], {}
    for _, s in design.iterrows():
        rn = prefix + s["design_name"]; fj, sj = runs / f"fleet_{rn}.csv", runs / f"summary_{rn}.json"
        if not (fj.exists() and sj.exists()):
            continue
        meta = json.loads(sj.read_text(encoding="utf-8"))
        for k, v in EXPECTED_LIVE.items():
            if meta.get(k) != v:
                raise SystemExit(f"REFUSING: {rn} records {k}={meta.get(k)}, not the guaranteed pair")
        if meta.get("price_model") != ARMS[arm] or meta.get("hourly_records_kept") != 0 or meta.get("arm") != arm:
            raise SystemExit(f"REFUSING: {rn} did not run as the {arm} arm with price_model {ARMS[arm]} and hourly_records_kept 0")
        if meta.get("gradient_box") != [NEW_LO, NEW_HI]:
            raise SystemExit(f"REFUSING: {rn} records gradient box {meta.get('gradient_box')}")
        g = float(s[GRAD])
        if not (NEW_LO <= g < OLD_LO) or abs(float(s["u_" + GRAD]) - (g - NEW_LO) / (NEW_HI - NEW_LO)) > 1e-9:
            raise SystemExit(f"REFUSING: {rn} has gradient {g} or a unit coordinate outside the new region's mapping")
        f = pd.read_csv(fj); life = np.minimum(f["lifespan_years"].to_numpy(float), HORIZON); rev = f["revenue"].to_numpy(float)
        if len(life) != 100:
            raise SystemExit(f"REFUSING: {rn} has {len(life)} modules")
        rows.append({"run_name": rn, "design_name": s["design_name"], "role": s["role"], "design_index": int(s["design_index"]), "random_seed": int(s["random_seed"]), "fleet_seed": int(s["fleet_seed"]),
                     "L_mean": float(life.mean()), "L_sd": float(life.std(ddof=1)), "L_p5": float(np.percentile(life, 5)), "R": float(rev.mean()), "logR": float(np.log(rev.mean())),
                     "C": float(np.mean(life >= HORIZON - 1e-9)), "RPSY": float(rev.mean() / life.mean()), "logRPSY": float(np.log(rev.mean() / life.mean())),
                     "seconds": meta.get("seconds"), **{c: float(s[c]) for c in UCOLS}, **{p: float(s[p]) for p in PARAMS}})
        used[rn] = {"summary_sha256_16": sha16(sj), "fleet_sha256_16": sha16(fj)}
    return pd.DataFrame(rows), used


def back(is_log: bool, m: np.ndarray, s: np.ndarray, nv: float):
    sp = np.sqrt(s ** 2 + nv)
    if is_log:
        return np.exp(m + 0.5 * s ** 2), np.exp(m - Z95 * sp), np.exp(m + Z95 * sp)
    return m, m - Z95 * sp, m + Z95 * sp


def holdout_frame(resp: str, is_log: bool, te: pd.DataFrame, m: np.ndarray, s: np.ndarray, nv: float, v=None) -> pd.DataFrame:
    vv = np.zeros(len(m)) if v is None else np.asarray(v, float)
    point, lo, hi = back(is_log, m, np.sqrt(s ** 2 + vv), nv)
    phys = phys_of_u(te[UCOLS].to_numpy(float))
    return pd.DataFrame({"run_name": te["run_name"], "observed_original": te[ORIGINAL_OF.get(resp, resp)].to_numpy(float), "observed_model_scale": te[resp].to_numpy(float),
                         "latent_mean_model_scale": m, "latent_sd_model_scale": s, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv, "predictive_sd_model_scale": np.sqrt(s ** 2 + nv + vv), "measured_noise_var": vv, "predictive_sd": np.sqrt(s ** 2 + nv + vv),
                         "pred_original": point, "lo95_original": lo, "hi95_original": hi,
                         **{c: te[c].to_numpy(float) for c in UCOLS}, **{p: (te[p].to_numpy(float) if p in te.columns else phys[:, k]) for k, p in enumerate(PARAMS)}})


def score_block(is_log: bool, crit: float, m: np.ndarray, s: np.ndarray, nv: float, y: np.ndarray, v=None) -> dict:
    vv = np.zeros(len(y)) if v is None else np.asarray(v, float)
    sp = np.sqrt(s ** 2 + nv + vv); z = (y - m) / sp
    d = {"n": int(len(y)), "rmse_over_sd": float(np.sqrt(np.mean((m - y) ** 2)) / np.std(y, ddof=1)), "rmse": float(np.sqrt(np.mean((m - y) ** 2))), "sd": float(np.std(y, ddof=1)),
         "picp95_predictive": float(np.mean(np.abs(z) <= Z95)), "criterion": crit}
    if is_log:
        yo = np.exp(y); point, lo, hi = back(True, m, s, nv)
        d["rmse_original_over_sd"] = float(np.sqrt(np.mean((point - yo) ** 2)) / np.std(yo, ddof=1)); d["picp95_original_predictive"] = float(np.mean((yo >= lo) & (yo <= hi)))
    d["meets_rmse"] = bool(d["rmse_over_sd"] < crit); d["meets_coverage"] = bool(gc.COVERAGE_BAND[0] <= d["picp95_predictive"] <= gc.COVERAGE_BAND[1]); d["meets"] = bool(d["meets_rmse"] and d["meets_coverage"])
    d["picp95_latent_diagnostic"] = float(np.mean(np.abs(y - m) <= Z95 * np.maximum(s, 1e-12))); d["mean_predictive_sd"] = float(sp.mean())
    d["measured_noise_var_rms_held"] = None if v is None else float(np.sqrt(np.mean(vv ** 2)))
    return d


PHYS_LIMITS = {"L_mean": (0.0, HORIZON), "L_sd": (0.0, None), "L_p5": (0.0, HORIZON), "C": (0.0, 1.0)}     # logR and logRPSY are positive by construction
N_CURVE_POINTS, N_CURVE_LEVELS = 1024, 41


def phys_of_u(U: np.ndarray) -> np.ndarray:
    """Unit points -> physical values in PARAMS order under the WIDENED ranges (gradient 1 to 9; price in log10; hours 2, 3, 4)."""
    P = np.empty_like(U, dtype=float)
    for i, p in enumerate(PARAMS):
        lo, hi = RANGES[p]
        if i == I_PRICE:
            P[:, i] = 10.0 ** (np.log10(lo) + U[:, i] * (np.log10(hi) - np.log10(lo)))
        elif i == I_HOURS:
            P[:, i] = 2.0 + 2.0 * U[:, i]
        else:
            P[:, i] = lo + U[:, i] * (hi - lo)
    return P


def out_of_range_counts(resp: str, is_log: bool, g, U: np.ndarray) -> dict:
    """FROM-DELL17-709 item 1: population points whose posterior mean (original scale) falls outside the physical limits; unclipped."""
    m = gc.original_scale_mean(is_log, g, U)
    lo, hi = PHYS_LIMITS.get(resp, (None, None))
    return {"n_population": int(len(m)), "lower_limit": lo, "upper_limit": hi,
            "n_below_lower": int(np.sum(m < lo)) if lo is not None else 0, "n_above_upper": int(np.sum(m > hi)) if hi is not None else 0,
            "min_posterior_mean": float(m.min()), "max_posterior_mean": float(m.max()),
            "note": "posterior mean on the original scale over the 8,192-point equal-shares population, left unclipped; a log-modelled response is positive by construction"}


def response_curves(arm: str, resp: str, is_log: bool, g, U: np.ndarray) -> pd.DataFrame:
    """FROM-DELL17-709 item 3: posterior mean and latent SD along each parameter at 41 evenly spaced unit values (the three admissible
    levels for discharge duration), the other eleven coordinates held at the first N_CURVE_POINTS population points, averaged over
    those points: mean of the posterior mean, its 5th and 95th percentiles across the points, and the mean latent SD."""
    Us = U[:N_CURVE_POINTS]; rows = []
    for i, p in enumerate(PARAMS):
        levels = [0.0, 0.5, 1.0] if i == I_HOURS else np.linspace(0.0, 1.0, N_CURVE_LEVELS)
        for lv in levels:
            Ul = Us.copy(); Ul[:, i] = lv
            m_lat, s_lat = gc.predict(g, Ul)
            m_orig = np.exp(m_lat + 0.5 * s_lat ** 2) if is_log else m_lat
            one = np.zeros((1, len(PARAMS))); one[0, i] = lv
            rows.append({"arm": arm, "response": resp, "parameter": p, "u": float(lv), "value": float(phys_of_u(one)[0, i]),
                         "mean_of_posterior_mean_original": float(m_orig.mean()), "p05_of_posterior_mean_original": float(np.percentile(m_orig, 5)), "p95_of_posterior_mean_original": float(np.percentile(m_orig, 95)),
                         "mean_latent_sd_model_scale": float(s_lat.mean()), "n_points": int(len(Us))})
    return pd.DataFrame(rows)


def map_points(arm: str, g, U: np.ndarray, noise_var: float, g_sd=None) -> pd.DataFrame:
    """FROM-DELL17-709 item 4: every population point with its coordinates, predicted mean truncated lifetime, predictive SD and class.
    FROM-DELL17-727 item 5: the predictive SD adds (the spread model's posterior mean at the point)^2 / 100, the measured-noise analogue, to the learned constant."""
    m, s = gc.predict(g, U)
    v = (gc.original_scale_mean(False, g_sd, U) ** 2) / 100.0 if g_sd is not None else np.zeros(len(U))
    sp = np.sqrt(s ** 2 + noise_var + v)
    cls = np.where(m < 5.0, "below_5", np.where(m < 19.99, "5_to_19.99", "at_least_19.99"))
    P = phys_of_u(U)
    return pd.DataFrame({"arm": arm, "point_index": np.arange(len(U)), **{"u_" + p: U[:, i] for i, p in enumerate(PARAMS)}, **{p: P[:, i] for i, p in enumerate(PARAMS)},
                         "pred_L_mean_years": m, "latent_sd_years": s, "measured_noise_var_from_sd_model": v, "predictive_sd_years": sp, "class": cls})


RANK_POINTS_TRY = (128,)     # HELD at stage 4b's 128 points on FROM-DELL17-714 (the point set is not the cause of the interval gap; the method question is with Marcus).
                             # 512 points was proven to fit on 2026-09-27 (106 s, no fallback, _harness_stage5b_711.py) and can be restored here when he answers.


def subsample_point_ranking(is_log: bool, g, U: np.ndarray, hours_index: int) -> list:
    """The ranking statistic (mean |central difference| per full range; mean |extreme-level contrast| for discharge duration) of the
    POSTERIOR MEAN on exactly the points the joint draws use, so the subsample's own point ranking can sit beside the population's."""
    stats = []
    for i, p in enumerate(PARAMS):
        A, B = U.copy(), U.copy()
        if i == hours_index:
            A[:, i], B[:, i] = 0.0, 1.0; du = np.ones(len(U))
        else:
            A[:, i] = np.clip(U[:, i] - gc.H, 0, 1); B[:, i] = np.clip(U[:, i] + gc.H, 0, 1); du = B[:, i] - A[:, i]
        d = (gc.original_scale_mean(is_log, g, B) - gc.original_scale_mean(is_log, g, A)) / du
        stats.append((p, float(np.abs(d).mean())))
    return sorted(stats, key=lambda t: -t[1])


def coherent_ranks_wide(is_log: bool, g, U: np.ndarray, ranking: list, hours_index: int) -> dict:
    """gc.coherent_ranks on the largest point count that fits, with the subsample point ranking and the outside-interval count recorded."""
    last_err = None
    for n in RANK_POINTS_TRY:
        try:
            out = gc.coherent_ranks(is_log, g, U[:n], PARAMS, ranking, hours_index)
            break
        except (MemoryError, np.linalg.LinAlgError) as e:  # noqa: PERF203
            last_err = f"{type(e).__name__}: {str(e)[:120]}"; out = None
    if out is None:
        raise SystemExit(f"coherent ranks failed at every point count: {last_err}")
    out["fallback_note"] = last_err
    sub = subsample_point_ranking(is_log, g, U[:out["n_points"]], hours_index)
    out["subsample_point_ranking"] = sub
    sub_rank = {p: k + 1 for k, (p, _) in enumerate(sub)}
    outside = []
    for p, r in out["per_parameter"].items():
        r["subsample_point_rank"] = sub_rank[p]
        r["population_rank_outside_interval"] = bool(r["population_point_rank"] < r["rank_p05"] or r["population_point_rank"] > r["rank_p95"])
        if r["population_rank_outside_interval"]:
            outside.append(p)
    out["n_population_ranks_outside_interval"] = len(outside); out["parameters_outside_interval"] = outside
    out["note"] = ("FROM-DELL17-711: the draws rank the statistic on the first n_points population points; the point estimate is the population ranking on 8,192 points; "
                   "subsample_point_ranking is the posterior-mean statistic's own ranking on those n_points, so a disagreement between the interval and the population rank can be read against it")
    return out


def paired_stats(dv: np.ndarray, label: str) -> dict:
    return {"label": label, "n": int(len(dv)), "mean": float(dv.mean()), "median": float(np.median(dv)), "p05": float(np.percentile(dv, 5)),
            "p95": float(np.percentile(dv, 95)), "min": float(dv.min()), "max": float(dv.max()), "share_positive": float(np.mean(dv > 0)), "share_negative": float(np.mean(dv < 0))}


def gradient_slopes(is_log: bool, g, U: np.ndarray) -> dict:
    """Per-degree local slope of the posterior mean in the gradient, on the whole population and on each half (1 to 5, 5 to 9)."""
    h = gc.H
    Up, Um = U.copy(), U.copy(); Up[:, I_GRAD] = np.clip(U[:, I_GRAD] + h, 0, 1); Um[:, I_GRAD] = np.clip(U[:, I_GRAD] - h, 0, 1)
    dper = (gc.original_scale_mean(is_log, g, Up) - gc.original_scale_mean(is_log, g, Um)) / (Up[:, I_GRAD] - Um[:, I_GRAD])
    per_deg = dper / (NEW_HI - NEW_LO)
    lower = U[:, I_GRAD] < 0.5
    out = {"unit": "response units per degree Celsius", "definition": "central-difference derivative of the posterior mean in the gradient, per degree, step 0.01 in u"}
    for key, mask in (("whole_1_to_9", np.ones(len(U), bool)), ("lower_half_1_to_5", lower), ("upper_half_5_to_9", ~lower)):
        v = per_deg[mask]
        out[key] = {"n": int(mask.sum()), "mean_signed": float(v.mean()), "mean_abs": float(np.abs(v).mean()), "p05": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95)), "sd": float(v.std(ddof=1))}
    # contrast over each half and over the whole range, at every population point
    U0, U1, U5 = U.copy(), U.copy(), U.copy(); U0[:, I_GRAD], U1[:, I_GRAD], U5[:, I_GRAD] = 0.0, 1.0, 0.5
    m0, m1, m5 = gc.original_scale_mean(is_log, g, U0), gc.original_scale_mean(is_log, g, U1), gc.original_scale_mean(is_log, g, U5)
    out["contrast_1_to_9"] = paired_stats(m1 - m0, "posterior mean at 9 C minus at 1 C")
    out["contrast_1_to_5"] = paired_stats(m5 - m0, "posterior mean at 5 C minus at 1 C")
    out["contrast_5_to_9"] = paired_stats(m1 - m5, "posterior mean at 9 C minus at 5 C")
    out["linearity_ratio_lower_over_upper"] = float(np.mean(m5 - m0) / np.mean(m1 - m5)) if abs(np.mean(m1 - m5)) > 1e-12 else None
    return out


def baseline_contrast(is_log: bool, g) -> dict:
    """P-G3: posterior mean at the committed baseline with the gradient at 1 and at 5 degrees (and at 9 for the record), with the latent SD of each."""
    u = np.array([u_of_phys(p, BASELINE_PHYS[p]) for p in PARAMS], float)
    out = {"baseline_u": u.tolist(), "baseline_phys": BASELINE_PHYS}
    X = np.vstack([u, u, u]); X[0, I_GRAD], X[1, I_GRAD], X[2, I_GRAD] = 0.0, 0.5, 1.0
    m, s = gc.predict(g, X)
    mo = gc.original_scale_mean(is_log, g, X)
    for k, (deg, i) in enumerate((("1", 0), ("5", 1), ("9", 2))):
        out[f"mean_at_{deg}_C"] = float(mo[i]); out[f"latent_sd_at_{deg}_C_model_scale"] = float(s[i])
    out["difference_1_minus_5"] = float(mo[0] - mo[1]); out["difference_5_minus_9"] = float(mo[1] - mo[2])
    # joint draws for the uncertainty of the 1-minus-5 difference
    Z = gc.joint_draws(is_log, g, X[:2], gc.N_DRAWS, np.random.default_rng(gc.SEED + 91))
    d = Z[:, 0] - Z[:, 1]
    out["difference_1_minus_5_draws"] = {"mean": float(d.mean()), "p05": float(np.percentile(d, 5)), "p95": float(np.percentile(d, 95)), "n_draws": gc.N_DRAWS}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=7); ap.add_argument("--dry-run-registry", action="store_true"); a = ap.parse_args()
    marker = HERE / "SUPERSEDED_VINTAGE_do_not_fit.txt"
    if marker.exists():
        raise SystemExit(f"REFUSING: {marker.name} is present: " + marker.read_text(encoding='utf-8')[:300])
    t0 = time.time(); stamp = time.strftime("%Y%m%d_%H%M%S")
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    check_baseline_against_params()
    # stored rows, widened
    s_tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); s_te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    for d in (s_tr, s_te):
        d["RPSY"] = d["R"] / d["L_mean"]; d["logRPSY"] = np.log(d["RPSY"])
    x_tr = pd.read_csv(STAGE4_ARCHIVE / "extension_train_rows.csv"); x_va = pd.read_csv(STAGE4_ARCHIVE / "extension_val_rows.csv")
    e_tr = pd.read_csv(STAGE3_ARCHIVE / "evolving_train_rows.csv"); e_te = pd.read_csv(STAGE3_ARCHIVE / "evolving_test_rows.csv")
    for d in (e_tr, e_te):
        if "RPSY" not in d.columns:
            d["RPSY"] = d["R"] / d["L_mean"]; d["logRPSY"] = np.log(d["RPSY"])
    s_tr, s_te, x_tr, x_va, e_tr, e_te = (add_row_noise(widen(d)) for d in (s_tr, s_te, x_tr, x_va, e_tr, e_te))
    if not (len(s_tr) == 600 and len(s_te) == 60 and len(x_tr) == 600 and len(x_va) == 60 and len(e_tr) == 600 and len(e_te) == 60):
        raise SystemExit(f"REFUSING: stored row counts are not 600/60/600/60/600/60: {len(s_tr)}, {len(s_te)}, {len(x_tr)}, {len(x_va)}, {len(e_tr)}, {len(e_te)}")
    # new rows
    design = pd.read_csv(HERE / "gradient_1to9_design.csv")
    (n_s, used_s), (n_e, used_e) = new_rows(design, "static"), new_rows(design, "evolving")
    n_s, n_e = (add_row_noise(d) if len(d) else d for d in (n_s, n_e))
    noise_check = check_noise_against_stored([s_tr, s_te, x_tr, x_va, e_tr, e_te, n_s, n_e])
    log(f"per-row noise: {noise_check}")
    if noise_check.get("compared") and not noise_check["agree_to_1e-12"]:
        raise SystemExit(f"REFUSING: per-row noise computed here differs from DELL-17's stored file: {noise_check}")
    ns_tr = n_s[n_s.role == "train"].sort_values("design_index").reset_index(drop=True); ns_va = n_s[n_s.role == "val"].sort_values("design_index").reset_index(drop=True)
    ne_tr = n_e[n_e.role == "train"].sort_values("design_index").reset_index(drop=True); ne_va = n_e[n_e.role == "val"].sort_values("design_index").reset_index(drop=True)
    full = bool(len(ns_tr) >= 600 and len(ns_va) >= 60 and len(ne_tr) >= 600 and len(ne_va) >= 60)
    log(f"new-region runs: static train {len(ns_tr)} of 600, val {len(ns_va)} of 60; evolving train {len(ne_tr)} of 600, val {len(ne_va)} of 60; {'FULL' if full else 'INTERIM, diagnostic'}")
    if len(ns_va) < 30 or len(ns_tr) < 100:
        raise SystemExit("REFUSING: too few new-region static runs to score anything (need 30 val and 100 train)")
    have_evo = bool(len(ne_va) >= 30 and len(ne_tr) >= 100)
    arch = HERE / "stage5_runs" / f"s{len(ns_tr)}_e{len(ne_tr)}_{stamp}"; arch.mkdir(parents=True, exist_ok=False); rel_arch = f"stage5_runs/{arch.name}"
    for nm, d in (("static_new_train_rows", ns_tr), ("static_new_val_rows", ns_va), ("evolving_new_train_rows", ne_tr), ("evolving_new_val_rows", ne_va)):
        d.to_csv(arch / f"{nm}.csv", index=False)
    # training and held sets per arm
    tr_s = pd.concat([s_tr.assign(source="campaign"), x_tr.assign(source="extension"), ns_tr.assign(source="new_region")], ignore_index=True)
    held_s = {"original60": s_te, "extension60": x_va, "new_region60": ns_va}
    tr_e = pd.concat([e_tr.assign(source="evolving_campaign"), ne_tr.assign(source="new_region")], ignore_index=True)
    held_e = {"original60": e_te, "new_region60": ne_va}
    tr_s.to_csv(arch / "static_training_rows_mixture.csv", index=False); tr_e.to_csv(arch / "evolving_training_rows_mixture.csv", index=False)
    arms = {"static": (tr_s, held_s)}
    if have_evo:
        arms["evolving"] = (tr_e, held_e)
    jobs = []
    for arm, (tr, held) in arms.items():
        X = tr[UCOLS].to_numpy(float); XH = np.vstack([h[UCOLS].to_numpy(float) for h in held.values()])
        for resp, (is_log, crit) in RESPONSES.items():
            y = tr[resp].to_numpy(float); yh = np.concatenate([h[resp].to_numpy(float) for h in held.values()])
            if resp in NOISE_RESPONSES:
                v = tr[VCOL[resp]].to_numpy(float); vh = np.concatenate([h[VCOL[resp]].to_numpy(float) for h in held.values()])
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final", crit, 1e-6, v, vh))
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final_oldnoise", crit, 1e-6, None, vh))     # the comparison the paper needs (727 item 7)
                for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
                    jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"g19_{arm}_{resp}_cv{k}", crit, 1e-6, v[itr], v[ite]))
            else:
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final", crit))
                for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
                    jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"g19_{arm}_{resp}_cv{k}", crit))
    jobs.sort(key=lambda j: -len(j[3]))
    log(f"{len(jobs)} fits on {a.workers} workers (static {len(tr_s)} training rows: 600 campaign + 600 extension + {len(ns_tr)} new; evolving {len(tr_e)}: 600 + {len(ne_tr)} new)")
    res = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for fut in as_completed([ex.submit(gc.task_fit, j) for j in jobs]):
            r = fut.result(); res[r["label"]] = r
            log("  %-30s %4d rows loglik %9.3f success %-5s nit %3d held rmse/sd %.3f %4.0fs" % (r["label"], r["n_rows"], r["objective_loglik"], r["kept_success"], r["kept_nit"], r["held"]["rmse_over_sd"], r["seconds"]))
    (arch / "fit_records.json").write_text(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("held_pred", "_pickle")} for k, v in res.items()}, indent=1, default=str), encoding="utf-8")
    U = np.load(HERE / "predictions" / "population_u_8192_equal_shares.npy")
    summary = {"full": full, "archive_dir": rel_arch, "gradient_box": [NEW_LO, NEW_HI], "unit_mapping": "u = (g - 1)/8; stored rows recomputed from their (5, 9) coordinate as 0.5 + 0.5 u_old",
               "n_new_static_train": int(len(ns_tr)), "n_new_static_val": int(len(ns_va)), "n_new_evolving_train": int(len(ne_tr)), "n_new_evolving_val": int(len(ne_va)),
               "arms": {}, "population": {"file": "predictions/population_u_8192_equal_shares.npy", "n": int(len(U)), "share_gradient_below_5": float(np.mean(U[:, I_GRAD] < 0.5))}}
    models = {}
    for arm, (tr, held) in arms.items():
        A = {"n_training_rows": int(len(tr)), "sources": tr["source"].value_counts().to_dict(), "responses": {}, "effects": {}, "rank_uncertainty_joint": {}, "gradient": {}}
        models[arm] = {}
        for resp, (is_log, crit) in RESPONSES.items():
            r = res[f"g19_{arm}_{resp}_final"]; g = pickle.loads(r.pop("_pickle")); models[arm][resp] = g
            with open(arch / f"{arm}_{resp}.pkl", "wb") as fh:
                pickle.dump(g, fh)
            hp = r["held_pred"]; m, s, nv = np.asarray(hp["m"], float), np.asarray(hp["s"], float), float(hp["noise_var"])
            vh_all = None if hp.get("v") is None else np.asarray(hp["v"], float)
            sc = {}; i0 = 0
            for key, h in held.items():
                n = len(h); y = h[resp].to_numpy(float); vh = None if vh_all is None else vh_all[i0:i0 + n]
                sc[key] = score_block(is_log, crit, m[i0:i0 + n], s[i0:i0 + n], nv, y, vh)
                holdout_frame(resp, is_log, h, m[i0:i0 + n], s[i0:i0 + n], nv, vh).to_csv(arch / f"holdout_predictions_{arm}_{key}_{resp}.csv", index=False)
                i0 += n
            sc["union"] = score_block(is_log, crit, m, s, nv, np.concatenate([h[resp].to_numpy(float) for h in held.values()]), vh_all)
            A["responses"][resp] = {"scores": sc, "meets_every_holdout": bool(all(v["meets"] for k, v in sc.items() if k != "union")),
                                    "cv_rmse_over_sd_mean": float(np.mean([res[f"g19_{arm}_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                    "kept_success": r["kept_success"], "kept_nit": r["kept_nit"], "kept_at_bound": r["kept_at_bound"], "hyperparameters": r["hyperparameters"], "fitted_noise_sd": float(np.sqrt(nv)),
                                    "noise_model": r.get("noise_model"), "learned_noise_constant_e": nv, "per_row_noise_variance_rms": r.get("per_row_noise_variance_rms"),
                                    "per_row_noise_source": ("fleet_noise_20260927.row_noise on each run's own fleet file, lifetimes truncated at 20 y, B = 2000 seeded from the run name" if resp in NOISE_RESPONSES else None)}
            if resp in NOISE_RESPONSES:
                # FROM-DELL17-727 item 7: the same rows fitted once more under the old noise (one learned constant, floor 1e-6), scored as stage 4b scored and with the measured variance added
                ro = res[f"g19_{arm}_{resp}_final_oldnoise"]; g_old = pickle.loads(ro.pop("_pickle"))
                with open(arch / f"{arm}_{resp}_oldnoise.pkl", "wb") as fh:
                    pickle.dump(g_old, fh)
                hpo = ro["held_pred"]; mo, so, nvo = np.asarray(hpo["m"], float), np.asarray(hpo["s"], float), float(hpo["noise_var"])
                sco, scov = {}, {}; i0 = 0
                for key, h in held.items():
                    n = len(h); y = h[resp].to_numpy(float)
                    sco[key] = score_block(is_log, crit, mo[i0:i0 + n], so[i0:i0 + n], nvo, y); scov[key] = score_block(is_log, crit, mo[i0:i0 + n], so[i0:i0 + n], nvo, y, vh_all[i0:i0 + n]); i0 += n
                yall = np.concatenate([h[resp].to_numpy(float) for h in held.values()])
                sco["union"] = score_block(is_log, crit, mo, so, nvo, yall); scov["union"] = score_block(is_log, crit, mo, so, nvo, yall, vh_all)
                eff_old = gc.effects(is_log, g_old, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
                A.setdefault("noise_comparison", {})[resp] = {"old_noise": {"noise_model": ro.get("noise_model"), "learned_noise_constant_e": nvo, "scores_as_reported": sco, "scores_with_measured_noise": scov,
                                                                            "kept_at_bound": ro["kept_at_bound"], "hyperparameters": ro["hyperparameters"], "ranking": eff_old["ranking"], "model_file": f"{rel_arch}/{arm}_{resp}_oldnoise.pkl"},
                                                              "treatment_one": {"learned_noise_constant_e": nv, "scores": sc}}
                log(f"  {arm:8s} {resp:8s} old noise: " + " | ".join(f"{k} {v['rmse_over_sd']:.4f} cov {v['picp95_predictive']:.3f}" for k, v in sco.items()) + f"; e old {nvo:.3g} new {nv:.3g}")
            log(f"  {arm:8s} {resp:8s} " + " | ".join(f"{k} {v['rmse_over_sd']:.4f} cov {v['picp95_predictive']:.3f}" for k, v in sc.items()) + f" | crit {crit} meets every {A['responses'][resp]['meets_every_holdout']}")
            # FROM-DELL17-712: every response gets effects and coherent ranks; a model below its criteria is labelled diagnostic, never skipped
            log(f"  effects for {arm} {resp}" + ("" if A["responses"][resp]["meets_every_holdout"] else " (diagnostic)"))
            A["effects"][resp] = gc.effects(is_log, g, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
            A["effects"][resp]["label"] = "completed" if A["responses"][resp]["meets_every_holdout"] else "diagnostic"
            A["rank_uncertainty_joint"][resp] = coherent_ranks_wide(is_log, g, U, A["effects"][resp]["ranking"], I_HOURS)
            log(f"    joint ranks on {A['rank_uncertainty_joint'][resp]['n_points']} points; population ranks outside their interval: {A['rank_uncertainty_joint'][resp]['parameters_outside_interval']}")
            A["gradient"][resp] = {"slopes": gradient_slopes(is_log, g, U), "baseline": baseline_contrast(is_log, g),
                                   "rank": int([p for p, _ in A["effects"][resp]["ranking"]].index(GRAD) + 1)}
        for resp, NC in A.get("noise_comparison", {}).items():
            new_r = [p for p, _ in A["effects"][resp]["ranking"]]; old_r = [p for p, _ in NC["old_noise"]["ranking"]]
            NC["treatment_one"]["ranking"] = A["effects"][resp]["ranking"]
            NC["rank_changes"] = [{"parameter": p, "rank_old_noise": old_r.index(p) + 1, "rank_treatment_one": new_r.index(p) + 1} for p in PARAMS if old_r.index(p) != new_r.index(p)]
            NC["leading_effect_old_noise"] = NC["old_noise"]["ranking"][0]; NC["leading_effect_treatment_one"] = A["effects"][resp]["ranking"][0]
            NC["n_rank_changes"] = len(NC["rank_changes"])
        mL = gc.original_scale_mean(False, models[arm]["L_mean"], U)
        A["map"] = {"shares": {k: float(np.mean(v)) for k, v in (("below_5", mL < 5.0), ("5_to_19.99", (mL >= 5.0) & (mL < 19.99)), ("at_least_19.99", mL >= 19.99))}, "median_predicted_L_mean_years": float(np.median(mL)),
                    "label": "completed" if A["responses"]["L_mean"]["meets_every_holdout"] else "diagnostic", "points_file": f"{rel_arch}/map_points_{arm}.csv"}
        # FROM-DELL17-709 items 1, 3, 4: out-of-range counts for every final model, one-dimensional response curves, per-point map classes
        A["out_of_range"] = {resp: out_of_range_counts(resp, RESPONSES[resp][0], models[arm][resp], U) for resp in RESPONSES}
        log(f"  {arm}: out of range " + "; ".join(f"{r} below {v['n_below_lower']} above {v['n_above_upper']}" for r, v in A["out_of_range"].items()))
        pd.concat([response_curves(arm, resp, RESPONSES[resp][0], models[arm][resp], U) for resp in RESPONSES], ignore_index=True).to_csv(arch / f"response_curves_{arm}.csv", index=False)
        map_points(arm, models[arm]["L_mean"], U, A["responses"]["L_mean"]["fitted_noise_sd"] ** 2, models[arm]["L_sd"]).to_csv(arch / f"map_points_{arm}.csv", index=False)
        A["curves_file"] = f"{rel_arch}/response_curves_{arm}.csv"
        summary["arms"][arm] = A
        # the same arm in stage 4b's top-level layout, so DELL-17's generators read it unchanged (FROM-DELL17-709)
        (arch / f"summary_{arm}.json").write_text(json.dumps({"arm": arm, "full": full, "archive_dir": rel_arch, "gradient_box": [NEW_LO, NEW_HI], **A}, indent=1, default=str), encoding="utf-8")
    # paired comparison, direct, extended to the new region
    old_pairs = e_tr.merge(s_tr, left_on="static_run_name", right_on="run_name", suffixes=("_evo", "_sta")).assign(region="5_to_9", role="train")
    old_pairs_te = e_te.merge(s_te, left_on="static_run_name", right_on="run_name", suffixes=("_evo", "_sta")).assign(region="5_to_9", role="test")
    new_pairs = n_e.merge(n_s, on="design_name", suffixes=("_evo", "_sta")).assign(region="1_to_5")
    new_pairs["role"] = new_pairs["role_sta"]
    pairs = pd.concat([old_pairs, old_pairs_te, new_pairs], ignore_index=True)
    pairs.to_csv(arch / "paired_runs_1to9.csv", index=False)
    direct = {"n_pairs": int(len(pairs)), "by_region": {}}
    for region, sub in (("all", pairs), ("5_to_9", pairs[pairs.region == "5_to_9"]), ("1_to_5", pairs[pairs.region == "1_to_5"])):
        d = {}
        for resp in ("L_mean", "L_sd", "L_p5", "R", "RPSY"):
            d[resp] = paired_stats(sub[f"{resp}_evo"].to_numpy(float) - sub[f"{resp}_sta"].to_numpy(float), f"{resp} evolving minus static, {region}")
        d["R_ratio"] = paired_stats(sub["R_evo"].to_numpy(float) / sub["R_sta"].to_numpy(float), f"revenue ratio evolving over static, {region}")
        direct["by_region"][region] = d
    summary["paired_direct"] = direct
    summary["per_row_noise_check_against_dell17_file"] = noise_check
    summary["noise_treatment"] = {"ruling": "Steve 2026-09-27 about 17:30 (FROM-DELL17-727, ticket 93): treatment one of FROM-DELL17-726", "responses": list(NOISE_RESPONSES),
                                  "definition": "noise variance of training row i = v_i (measured sampling variance from its own fleet file) + e (one learned constant per response, bounds 1e-6 to 1)"}
    # campaign timing from the summaries
    timing = {}
    for arm, rows_ in (("static", n_s), ("evolving", n_e)):
        if len(rows_):
            sj = sorted((HERE / f"gradient_1to9_{arm}_runs").glob("summary_*.json"), key=lambda p: p.stat().st_mtime)
            timing[arm] = {"n_runs": int(len(rows_)), "sum_run_seconds": float(rows_["seconds"].astype(float).sum()), "mean_run_seconds": float(rows_["seconds"].astype(float).mean()),
                           "first_summary_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(sj[0].stat().st_mtime)), "last_summary_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(sj[-1].stat().st_mtime)),
                           "wall_seconds_first_to_last_summary": float(sj[-1].stat().st_mtime - sj[0].stat().st_mtime)}
    summary["campaign_timing"] = timing
    # predictions
    S = summary["arms"]["static"]
    gS = S["gradient"].get("L_mean", {}); sdS = S["gradient"].get("L_sd", {})
    lm = S["responses"]["L_mean"]["scores"]
    preds = {}
    if sdS:
        rk = sdS["rank"]; rke = summary["arms"].get("evolving", {}).get("gradient", {}).get("L_sd", {}).get("rank")
        preds["P-G1"] = {"static_rank_on_L_sd": rk, "evolving_rank_on_L_sd": rke, "held": bool(4 <= rk <= 6), "statement": "gradient's rank on fleet lifetime spread between 4th and 6th (static arm scored; evolving reported)"}
    if gS:
        F = S["effects"]["L_mean"]["params"][GRAD]["full_range_contrast"]["mean_signed"]
        preds["P-G2"] = {"full_range_contrast_1_to_9_years": F, "previous_5_to_9_magnitude": PREVIOUS_GRAD_CONTRAST, "held": bool(1.6 <= abs(F) <= 2.4),
                         "per_degree_slope_lower_half": gS["slopes"]["lower_half_1_to_5"]["mean_signed"], "per_degree_slope_upper_half": gS["slopes"]["upper_half_5_to_9"]["mean_signed"],
                         "statement": "full-range contrast on fleet mean lifetime between 1.6 and 2.4 years in magnitude"}
        d15 = gS["baseline"]["difference_1_minus_5"]
        preds["P-G3"] = {"baseline_L_mean_at_1_C": gS["baseline"]["mean_at_1_C"], "baseline_L_mean_at_5_C": gS["baseline"]["mean_at_5_C"], "difference_1_minus_5": d15,
                         "draws_p05_p95": [gS["baseline"]["difference_1_minus_5_draws"]["p05"], gS["baseline"]["difference_1_minus_5_draws"]["p95"]], "held": bool(d15 > 0.4),
                         "statement": "mean fleet lifetime at 1 C exceeds that at 5 C by more than 0.4 years at the baseline configuration (static arm)"}
    preds["P-G4"] = {"original60": lm["original60"]["rmse_over_sd"], "extension60": lm["extension60"]["rmse_over_sd"], "new_region60": lm["new_region60"]["rmse_over_sd"],
                     "previous": PREVIOUS_STATIC_L_MEAN, "held": bool(lm["original60"]["rmse_over_sd"] <= PREVIOUS_STATIC_L_MEAN["original60"] + 0.02 and lm["extension60"]["rmse_over_sd"] <= PREVIOUS_STATIC_L_MEAN["fresh60"] + 0.02),
                     "statement": "static mean-lifetime RMSE over SD degrades by no more than 0.02 on the original 60 and the extension's 60; the new-region 60 is reported beside them"}
    preds["P-G4b"] = {"new_region60": lm["new_region60"]["rmse_over_sd"], "threshold": 0.17, "held": bool(lm["new_region60"]["rmse_over_sd"] <= 0.17),
                      "statement": "second clause registered 2026-09-26 22:5x on FROM-DELL17-706: static mean-lifetime RMSE over SD on the new-region 60 at most 0.17"}
    if not full:
        for v in preds.values():
            v["note"] = "INTERIM below the full new-region count; scored for information only"
    summary["predictions_scored"] = preds
    summary["seconds_total"] = round(time.time() - t0, 1); summary["machine"] = os.environ.get("COMPUTERNAME", "")
    manifest = {"archive_dir": rel_arch, "stamp": stamp, "new_static_runs": used_s, "new_evolving_runs": used_e,
                "sources": {f: sha16(HERE / f) for f in ("stage5b_gradient_1to9_fits.py", "stage5_gradient_1to9_campaign.py", "gpfit_common.py", "gradient_1to9_design.csv", "predictions/static_train_rows.csv",
                                                          "predictions/static_test_rows.csv", "stage3_runs/n600_20260924_204523/evolving_train_rows.csv", "stage3_runs/n600_20260924_204523/evolving_test_rows.csv", "predictions/population_u_8192_equal_shares.npy",
                                                          "stage4_runs/n600_20260925_205809/extension_train_rows.csv", "stage4_runs/n600_20260925_205809/extension_val_rows.csv")},
                "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "interpreter": sys.executable}
    (arch / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (arch / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    (HERE / "stage5b_gradient_1to9_summary_latest.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    # registry rows (full run only)
    n_rows = 0
    if full and not a.dry_run_registry:
        date = time.strftime("%Y-%m-%d"); tag = time.strftime("%Y%m%d")
        def row(id_, value, units, definition, cond, note, outfile, loc="companion, gradient-dependent quantities (ticket 91)"):
            return {"id": id_, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "outline_location": loc, "provenance_class": "computed_here",
                    "computing_script": REL + "stage5b_gradient_1to9_fits.py", "output_file": REL + outfile, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
                    "date_computed": date, "note": note + " Written by session Asus GP gradient campaign 1-to-9 on STEVE_ASUS."}
        rows = []
        for arm, A in summary["arms"].items():
            cond = (f"STEVE_ASUS; {arm} price model ({ARMS[arm]}); gradient box 1 to 9 C, u = (g - 1)/8; GP on {A['n_training_rows']} training runs ({A['sources']}), GRADIENT_1TO9_PLAN.md, protocol of stage one; "
                    f"held-out sets scored separately; archive {rel_arch}")
            for resp, r in A["responses"].items():
                for key, sc in r["scores"].items():
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_{key}_rmse_over_sd_{tag}", sc["rmse_over_sd"], "dimensionless", f"Held-out RMSE over SD of the widened-box {arm} GP for {NAMES[resp]} on the {key.replace('60', ' 60')} holdout rows", cond,
                                    f"Criterion {sc['criterion']}, RMSE met {sc['meets_rmse']}; predictive coverage {sc['picp95_predictive']:.3f}, in band {sc['meets_coverage']}; jointly {sc['meets']}"
                                    + (f"; original scale {sc['rmse_original_over_sd']:.4f}" if "rmse_original_over_sd" in sc else "") + f"; CV mean {r['cv_rmse_over_sd_mean']:.4f}; optimizer success {r['kept_success']}",
                                    f"{rel_arch}/holdout_predictions_{arm}_{key}_{resp}.csv" if key != "union" else f"{rel_arch}/summary.json"))
            for resp, ef in A["effects"].items():
                label = "completed" if A["responses"][resp]["meets_every_holdout"] else "DIAGNOSTIC (model below its criteria on at least one holdout set)"
                cr = A["rank_uncertainty_joint"][resp]["per_parameter"]
                for k, (p, v) in enumerate(ef["ranking"]):
                    pr = ef["params"][p]; q = cr[p]
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_effect_{p}_mean_abs_per_range_{tag}", f"{v:.6g}", UNITS[resp] + " per full swept range", f"{pr['ranking_stat_definition'].capitalize()} of the widened-box {arm} GP posterior mean of {NAMES[resp]} with respect to {p}, over the 8,192-point equal-shares population; population rank {k + 1} of 12", cond,
                                    f"{label}. Coherent 90 percent rank interval [{q['rank_p05']}, {q['rank_p95']}]" + (f"; signed full-range contrast {pr['full_range_contrast']['mean_signed']:.6g}, share positive {pr['full_range_contrast']['share_positive']:.3f}" if "full_range_contrast" in pr else ""), f"{rel_arch}/summary.json"))
                    if "full_range_contrast" in pr:
                        rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_effect_{p}_per_unit_{tag}", f"{pr['derivative_per_unit']['mean_signed']:.6g}", f"{UNITS[resp]} {pr['derivative_per_unit']['unit']}", f"Mean signed derivative of the widened-box {arm} GP posterior mean of {NAMES[resp]} with respect to {p} per physical unit, over the population", cond, label + f". p05 {pr['derivative_per_unit']['p05']:.6g}, p95 {pr['derivative_per_unit']['p95']:.6g}", f"{rel_arch}/summary.json"))
                        rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_effect_{p}_full_range_contrast_{tag}", f"{pr['full_range_contrast']['mean_signed']:.6g}", UNITS[resp], f"Mean over the population of the widened-box {arm} GP posterior mean of {NAMES[resp]} at the top of {p}'s range minus at its bottom", cond, label + f". Share positive {pr['full_range_contrast']['share_positive']:.3f}; draws p05 {pr['full_range_mean_effect_draws']['p05']:.6g}, p95 {pr['full_range_mean_effect_draws']['p95']:.6g}", f"{rel_arch}/summary.json"))
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_rank_{p.lower()}_joint_{tag}", k + 1, "rank", f"Population point rank of {p} for {NAMES[resp]} under the widened-box {arm} GP", cond,
                                    label + f". Coherent 90 percent interval [{q['rank_p05']}, {q['rank_p95']}] from {A['rank_uncertainty_joint'][resp]['n_points']} points and {A['rank_uncertainty_joint'][resp]['n_draws']} joint draws; the subsample's own point rank {q['subsample_point_rank']}; population rank outside the interval: {q['population_rank_outside_interval']}", f"{rel_arch}/summary.json"))
            for resp, G in A["gradient"].items():
                label = "completed" if A["responses"][resp]["meets_every_holdout"] else "DIAGNOSTIC"
                for half in ("whole_1_to_9", "lower_half_1_to_5", "upper_half_5_to_9"):
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_gradient_slope_per_degree_{half}_{tag}", f"{G['slopes'][half]['mean_signed']:.6g}", UNITS[resp] + " per degree Celsius", f"Mean signed per-degree local slope of the widened-box {arm} GP posterior mean of {NAMES[resp]} in the vertical temperature gradient, over the population points whose gradient lies in the {half.replace('_', ' ')}", cond,
                                    label + f". n {G['slopes'][half]['n']}, p05 {G['slopes'][half]['p05']:.6g}, p95 {G['slopes'][half]['p95']:.6g}; beside the per-full-range figure so the definitional doubling is separable from the response", f"{rel_arch}/summary.json"))
                for c in ("contrast_1_to_9", "contrast_1_to_5", "contrast_5_to_9"):
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_gradient_{c}_{tag}", f"{G['slopes'][c]['mean']:.6g}", UNITS[resp], f"Mean over the population of the widened-box {arm} GP posterior mean of {NAMES[resp]}: {G['slopes'][c]['label']}", cond, label + f". Share positive {G['slopes'][c]['share_positive']:.3f}", f"{rel_arch}/summary.json"))
                rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_baseline_1c_minus_5c_{tag}", f"{G['baseline']['difference_1_minus_5']:.6g}", UNITS[resp], f"Widened-box {arm} GP posterior mean of {NAMES[resp]} at the committed baseline configuration with the gradient at 1 C minus at 5 C", cond,
                                label + f". At 1 C {G['baseline']['mean_at_1_C']:.6g}, at 5 C {G['baseline']['mean_at_5_C']:.6g}, at 9 C {G['baseline']['mean_at_9_C']:.6g}; draws p05 {G['baseline']['difference_1_minus_5_draws']['p05']:.6g}, p95 {G['baseline']['difference_1_minus_5_draws']['p95']:.6g}", f"{rel_arch}/summary.json"))
        for arm, A in summary["arms"].items():
            cond = f"STEVE_ASUS; {arm} price model ({ARMS[arm]}); gradient box 1 to 9 C; GP on {A['n_training_rows']} training rows; archive {rel_arch}"
            for resp, NC in A.get("noise_comparison", {}).items():
                rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_learned_noise_constant_e_{tag}", f"{NC['treatment_one']['learned_noise_constant_e']:.6g}", UNITS[resp] + " squared", f"Learned constant noise variance e of the widened-box {arm} GP for {NAMES[resp]} under treatment one (each training row's measured sampling variance plus e)", cond,
                                f"Bounds 1e-6 to 1; per-row measured variance RMS {A['responses'][resp]['per_row_noise_variance_rms']:.6g}; the old-noise fit's constant was {NC['old_noise']['learned_noise_constant_e']:.6g}", f"{rel_arch}/summary.json"))
                for key, sc in NC["old_noise"]["scores_as_reported"].items():
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_{key}_rmse_over_sd_oldnoise_{tag}", sc["rmse_over_sd"], "dimensionless", f"Held-out RMSE over SD on the {key.replace('60', ' 60')} rows of the widened-box {arm} GP for {NAMES[resp]} fitted under the OLD noise model (one learned constant), the comparison fit of FROM-DELL17-727 item 7", cond,
                                    f"Predictive coverage as reported {sc['picp95_predictive']:.3f}; with the measured variance added {NC['old_noise']['scores_with_measured_noise'][key]['picp95_predictive']:.3f}; treatment-one fit on the same rows {NC['treatment_one']['scores'][key]['rmse_over_sd']:.4f}", f"{rel_arch}/summary.json"))
                rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_rank_changes_oldnoise_vs_treatment_one_{tag}", NC["n_rank_changes"], "count", f"Number of the twelve parameters whose population rank for {NAMES[resp]} differs between the old-noise fit and the treatment-one fit of the widened-box {arm} GP", cond,
                                json.dumps(NC["rank_changes"])[:400] + f"; leading effect old {NC['leading_effect_old_noise'][0]} {NC['leading_effect_old_noise'][1]:.6g}, new {NC['leading_effect_treatment_one'][0]} {NC['leading_effect_treatment_one'][1]:.6g}", f"{rel_arch}/summary.json"))
        for region, d in direct["by_region"].items():
            for resp in ("L_mean", "L_sd", "L_p5", "R", "RPSY", "R_ratio"):
                st = d[resp]
                rows.append(row(f"gpr_g19_paired_{resp.lower()}_{region}_mean_{tag}", f"{st['mean']:.6g}", ("dimensionless" if resp == "R_ratio" else UNITS.get(resp, "USD per module")), f"Mean over the {st['n']} direct pairs ({region.replace('_', ' ')} C) of {st['label']}",
                                f"STEVE_ASUS; direct pairs of the evolving (basis) and static (legacy) runs at identical coordinates and seeds; archive {rel_arch}", f"median {st['median']:.6g}, p05 {st['p05']:.6g}, p95 {st['p95']:.6g}, share positive {st['share_positive']:.3f}", f"{rel_arch}/paired_runs_1to9.csv"))
        for arm, tm in timing.items():
            rows.append(row(f"gpr_g19_{arm}_campaign_mean_run_seconds_{tag}", f"{tm['mean_run_seconds']:.1f}", "seconds", f"Mean wall time of one fleet run in the {arm} arm of the 1-to-9 gradient campaign", f"STEVE_ASUS; {tm['n_runs']} runs; seven pool workers recycled every five fleets", f"sum {tm['sum_run_seconds']:.0f} s; first to last summary {tm['wall_seconds_first_to_last_summary']:.0f} s ({tm['first_summary_mtime']} to {tm['last_summary_mtime']})", f"gradient_1to9_{arm}_runs/"))
        for k, v in preds.items():
            rows.append(row(f"gpr_g19_pred_{k.lower().replace('-', '')}_{tag}", "HELD" if v["held"] else "FAILED", "verdict", f"Registered prediction {k} of GRADIENT_1TO9_PLAN.md: {v['statement']}", f"STEVE_ASUS; archive {rel_arch}", json.dumps({kk: vv for kk, vv in v.items() if kk not in ('held', 'statement')})[:600], f"{rel_arch}/summary.json"))
        rp_ = HERE / f"registry_rows_stage5b_gradient_1to9_{stamp}.json"; rp_.write_text(json.dumps(rows, indent=1), encoding="utf-8"); n_rows = len(rows)
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip()[-100:])
        if r.returncode == 0:
            r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-gradient-0926", "--row-json", str(rp_)], capture_output=True, text=True, cwd=str(CODES))
            print(r.stdout.strip()[-120:], r.stderr.strip()[-200:])
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 5b ({'FULL' if full else 'INTERIM diagnostic'}; static new {len(ns_tr)}/{len(ns_va)}, evolving new {len(ne_tr)}/{len(ne_va)}), archive {rel_arch}: "
                 + "; ".join(f"{arm} {resp} " + "/".join(f"{k} {v['rmse_over_sd']:.3f}" for k, v in r["scores"].items()) for arm, A in summary["arms"].items() for resp, r in A["responses"].items())
                 + f"; predictions {[(k, v['held']) for k, v in preds.items()]}; {n_rows} rows; {summary['seconds_total']:.0f} s\n")
    log(f"done in {summary['seconds_total']:.0f} s; archive {rel_arch}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
