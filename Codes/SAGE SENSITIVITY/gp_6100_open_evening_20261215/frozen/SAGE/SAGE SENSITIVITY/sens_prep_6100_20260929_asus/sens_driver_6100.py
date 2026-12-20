# -*- coding: utf-8 -*-
"""Sensitivity driver on the 6,100 kWh / total-loss-charge SAGE reference (Asus, 2026-09-29; FROM-DELL17-810). PREPARATION ONLY.

Successor of SAGE/SAGE SENSITIVITY/gp_redo_20260928/redo_campaign.py (hybrid model, now a record). What it keeps: one design point =
one fleet in a fresh worker process, initialized by the campaign's own runner (run_revision.load_run on the calibrated bundle with
the point's overrides), then the production schedule and fleet cells 8, 10 and 11 of the frozen notebook; per-run reduction files;
the cycling exposure recorder. What is new:
  - the bundle is the 6,100 kWh reference, bound through binding_6100.py (hashes, certificate, launch gate, clearance, driver
    control); coordinates reach the model only through binding_6100.map_settings, which refuses inactive legacy coordinates and
    raw coefficients and labels the proposed mappings (efficiency co-set on fixed hardware, cycling scenarios);
  - the repository root is found, not assumed;
  - the observe-only calendar-hold recorder of the campaign counts hold steps in the actual module trajectories of every fleet;
  - the exposure recorder also counts module-days that meet the break-in gate, since cycle_loss_scale scales break-in too;
  - per module: id, asset_seed, the rack draw and the standard-normal quality draw z recovered from the quality factor, so fleets
    with different manufacturing spread are paired by identity, seed and rack rather than by the resulting quality;
  - declared responses with per-run sampling variances (RESPONSES below): censoring is explicit and no capped mean is called a life.
Modes: --binding (write BINDING_6100.json); --smoke-reference N (reference point, production seeds, N modules; must equal the
production baseline fleet's first N modules exactly); --smoke-variant N (every candidate moved; overrides must reach the effective
parameters; static and evolving arms paired); --pilot DESIGN --workers W (refuses unless the design carries the lane's authorization).
Run from Codes with the dv interpreter, PYTHONUTF8=1, nohup from Git Bash for anything long.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import math
import os
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONUTF8"] = "1"

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import binding_6100 as bnd  # noqa: E402

CODES = bnd.CODES
CAMPAIGN = bnd.CAMPAIGN
BUNDLE = bnd.BUNDLE
RUNNER = CAMPAIGN / "run_revision.py"
HOLD = CAMPAIGN / "hold_recorder.py"
PRODUCTION_BASELINE_TABLE = CAMPAIGN / "asus_run2" / "scoring_6100" / "baseline_module_summary.csv"
RESPONSES = {
    "rmst_years": "restricted mean service life to the horizon: mean over modules of min(life, horizon); every module contributes; variance = sample variance / n",
    "frac_operating_at_horizon": "share of modules still above the service threshold at the horizon; variance = p(1-p)/n",
    "median_life_years": "sample median of min(life, horizon); an observed life only while fewer than half the modules are censored (flag median_is_observed); variance by bootstrap",
    "p05_life_years": "fifth percentile (numpy linear) of min(life, horizon); observed while fewer than 95 percent are censored; variance by bootstrap",
    "sd_life_years": "sample SD (ddof 1) of min(life, horizon); variance by bootstrap",
    "mean_revenue_usd": "mean net operating revenue to retirement or horizon; variance = sample variance / n",
    "revenue_per_service_year_usd": "mean over modules of revenue / min(life, horizon); variance = sample variance / n",
}
BOOTSTRAP_N = 1000
ZERO_BAND = 0.05


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def install_exposure_recorder(ns: dict, gate: float) -> list:
    """Observe-only: records, for every non-planning daily cycling step (the fleet modules), the day's depth, C-rate, throughput,
    cycling increment and whether it met the break-in gate. Calls the original unchanged and returns its result unchanged."""
    orig = ns["_sage_run_cycle_day"]
    rec: list = []

    def wrapped(*args, **kwargs):
        out = orig(*args, **kwargs)
        if not kwargs.get("planning", False):
            traj = out[0]
            cd = out[2].get("cycle_day") if isinstance(out[2], dict) else None
            if cd and "depth_soc" in cd and traj:
                days = len(traj) / 24.0
                d_fec = float(cd["delta_fec_energy_proxy"])
                rec.append((float(cd["depth_soc"]), float(cd["c_rate_nominal"]), d_fec, float(cd["cycle_loss_increment"]), d_fec / days >= gate))
        return out
    ns["_sage_run_cycle_day"] = wrapped
    return rec


def summarize_exposure(rec: list, o: dict) -> dict:
    if not rec:
        return {"n_module_days": 0}
    a = np.asarray([r[:4] for r in rec], float)
    D, C, dF, dL = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    gate_days = int(sum(1 for r in rec if r[4]))
    zero = -(o["gasper_a0"] + o["gasper_a2"]) / o["gasper_a1"] if o.get("gasper_a1") else float("nan")
    active = dF > 0
    q = lambda x: {f"p{p:02d}": float(np.percentile(x, p)) for p in (0, 5, 50, 95, 100)}
    return {"n_module_days": int(len(a)), "n_active_days": int(active.sum()), "days_meeting_breakin_gate": gate_days,
            "efc_per_day_max": float(dF.max()), "signed_rate_zero_depth": float(zero), "n_active_days_near_zero": int((np.abs(D - zero) <= ZERO_BAND)[active].sum()),
            "depth_active": q(D[active]) if active.any() else None, "crate_active": q(C[active]) if active.any() else None,
            "throughput_efc_total": float(dF.sum()), "cycling_loss_total": float(dL.sum())}


def responses(life: np.ndarray, rev: np.ndarray, censored: np.ndarray, horizon_years: float, seed: int) -> dict:
    n = len(life)
    L = np.minimum(life, horizon_years)
    rps = rev / L
    p = float(censored.mean())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(BOOTSTRAP_N, n))
    boot = {"median_life_years": np.median(L[idx], axis=1), "p05_life_years": np.percentile(L[idx], 5, axis=1), "sd_life_years": L[idx].std(axis=1, ddof=1)}
    return {"n_modules": n, "horizon_years": horizon_years,
            "rmst_years": float(L.mean()), "var_rmst_years": float(L.var(ddof=1) / n),
            "frac_operating_at_horizon": p, "var_frac_operating_at_horizon": p * (1 - p) / n,
            "median_life_years": float(np.median(L)), "median_is_observed": bool(p < 0.5), "var_median_life_years": float(boot["median_life_years"].var(ddof=1)),
            "p05_life_years": float(np.percentile(L, 5)), "p05_is_observed": bool(p < 0.95), "var_p05_life_years": float(boot["p05_life_years"].var(ddof=1)),
            "sd_life_years": float(L.std(ddof=1)), "var_sd_life_years": float(boot["sd_life_years"].var(ddof=1)),
            "mean_revenue_usd": float(rev.mean()), "var_mean_revenue_usd": float(rev.var(ddof=1) / n),
            "revenue_per_service_year_usd": float(rps.mean()), "var_revenue_per_service_year_usd": float(rps.var(ddof=1) / n),
            "bootstrap": {"n": BOOTSTRAP_N, "seed": seed}}


def one(task: dict) -> dict:
    """One fleet in a worker: initialize from the calibrated bundle with the task's overrides, run cells 8, 10, 11, reduce."""
    out_dir = Path(task["out_dir"])
    run = task["run_name"]
    sj = out_dir / f"summary_{run}.json"
    if sj.exists():
        return {"run_name": run, "skipped": True}
    t0 = time.time()
    rr = load_module("run_revision_6100", RUNNER)
    hr = load_module("hold_recorder_6100", HOLD)
    run_dir = out_dir / f"run_{run}"
    try:
        with open(os.devnull, "w", encoding="utf-8") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            ns, nb = rr.load_run(BUNDLE, run_dir, task["overrides"], task.get("purpose", "sensitivity_preparation"))
            hold = hr.HoldRecorder().install(ns)
            rec = install_exposure_recorder(ns, float(ns["sage_params"].gasper_breakin_efc_per_day))
            for idx in (8, 10, 11):
                exec(compile("".join(nb["cells"][idx]["source"]), f"SAGE cell {idx}", "exec"), ns)
        fs = ns["fleet_summaries"]
        sp = ns["sage_params"]
        n = len(fs)
        if n != int(task["overrides"]["fleet_size"]):
            raise RuntimeError(f"{n} modules, expected {task['overrides']['fleet_size']}")
        horizon = float(sp.simulation_years)
        s_q = math.sqrt(math.log1p(float(sp.sigma_manufacturing_quality) ** 2))
        rows = []
        for s in fs:
            q = float(s["quality_factor"])
            z = (math.log(q) - 0.5 * s_q * s_q) / s_q if s_q > 0 else float("nan")
            rows.append({"id": int(s["id"]), "asset_seed": int(s["asset_seed"]), "vertical_pos": float(s["vertical_pos"]), "quality_factor": q, "quality_z": z,
                         "lifespan_years": float(s["lifespan_years"]), "retired": bool(s["retired"]), "right_censored": bool(s["right_censored"]),
                         "final_elapsed_hours": int(s["final_elapsed_hours"]), "final_soh": float(s["final_soh"]), "revenue": float(s["revenue"]),
                         "grid_throughput_kwh": float(s["grid_throughput_kwh"]), "q_loss_cal_terminal": float(s["q_loss_cal_terminal"]),
                         "q_loss_cyc_long_term_terminal": float(s["q_loss_cyc_long_term_terminal"]), "q_loss_cyc_breakin_terminal": float(s["q_loss_cyc_breakin_terminal"]),
                         "derated_block_hours": s.get("derated_block_hours")})
        df = pd.DataFrame(rows)
        df.to_csv(out_dir / f"fleet_{run}.csv", index=False, float_format="%.17g")
        resp = responses(df.lifespan_years.to_numpy(float), df.revenue.to_numpy(float), df.right_censored.to_numpy(bool), horizon, int(task["bootstrap_seed"]))
        init = json.loads((run_dir / "run_initialization.json").read_text(encoding="utf-8"))
        eff = init["effective_parameters"]
        # The notebook reads its parameter file with pandas' default float parser, which can land one unit in the last place away from
        # the written value (seen in the variant smoke of 19:55 for the price and gasper_a1). The model runs the parsed value, which
        # run_initialization.json records; an override counts as reached within two units in the last place, and every such
        # difference is listed separately so it stays visible.
        def _close(v, e):
            if e == v:
                return True
            if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(e, (int, float)) and not isinstance(e, bool):
                return abs(float(e) - float(v)) <= 2 * math.ulp(max(abs(float(e)), abs(float(v))))
            return False
        mism = {k: [v, eff.get(k)] for k, v in task["overrides"].items() if not _close(v, eff.get(k))}
        ulp_diffs = {k: [v, eff.get(k)] for k, v in task["overrides"].items() if eff.get(k) != v and _close(v, eff.get(k))}
        hold_counts = hold.counts.get("actual_reference", {"calendar_steps": 0, "hold_steps": 0})
        pair_key = hashlib.sha256(df[["id", "asset_seed", "vertical_pos"]].to_csv(index=False, float_format="%.17g").encode()).hexdigest()
        summary = {"run_name": run, "status": "OK", "label": task.get("label", "PREPARATION: not a campaign result"), "arm": task["arm"], "coordinates": task["coordinates"],
                   "overrides": task["overrides"], "overrides_not_in_effective_parameters": mism, "overrides_reached_within_two_ulp_only": ulp_diffs, "mapping_report": task.get("mapping_report"),
                   "responses": resp, "response_definitions": RESPONSES, "pairing_key_id_seed_rack_sha256": pair_key,
                   "hold": {"actual_module_calendar_steps": hold_counts["calendar_steps"], "actual_module_hold_steps": hold_counts["hold_steps"],
                            "planning_reference_hold_steps": hold.counts.get("schedule_planning_reference", {}).get("hold_steps", 0)},
                   "exposure": summarize_exposure(rec, eff), "modules_with_breakin": int((df.q_loss_cyc_breakin_terminal > 0).sum()),
                   "notebook_sha256": init.get("notebook_sha256"), "parameter_file_sha256": init.get("parameter_file_sha256"),
                   "effective_parameters_sha256": init.get("effective_parameters_sha256"), "bundle_sha256": bnd.EXPECTED,
                   "seconds": round(time.time() - t0, 1), "machine": platform.node(), "python": sys.version.split()[0]}
        sj.write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
        return {"run_name": run, "skipped": False, "status": "OK", "seconds": summary["seconds"], "rmst": resp["rmst_years"], "frac_operating": resp["frac_operating_at_horizon"],
                "mismatches": len(mism)}
    except Exception as e:  # noqa: BLE001
        import traceback
        (out_dir / f"FAILED_{run}.json").write_text(json.dumps({"run_name": run, "error": f"{type(e).__name__}: {str(e)[:400]}", "traceback": traceback.format_exc()[-3000:],
                                                                "overrides": task["overrides"]}, indent=1, default=str), encoding="utf-8")
        return {"run_name": run, "skipped": False, "status": "FAILED", "seconds": round(time.time() - t0, 1), "error": f"{type(e).__name__}: {str(e)[:200]}"}


def fixed_settings(n_modules: int, years: int, rs: int, fs: int) -> dict:
    return {"fleet_size": n_modules, "hourly_records_kept": 0, "simulation_years": years, "random_seed": rs, "fleet_seed": fs}


def task_for(name: str, coords: dict, arm: str, fixed: dict, out: Path, base: dict, boot_seed: int, label: str) -> dict:
    o, report = bnd.map_settings(coords, base, arm, allow_proposed=True)
    o.update(fixed)
    return {"run_name": name, "arm": arm, "coordinates": coords, "overrides": o, "mapping_report": report, "out_dir": str(out), "bootstrap_seed": boot_seed, "label": label}


def run_tasks(tasks: list, workers: int) -> list:
    todo = [t for t in tasks if not (Path(t["out_dir"]) / f"summary_{t['run_name']}.json").exists()]
    res = []
    with Pool(workers, maxtasksperchild=3) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            res.append(r)
            print(time.strftime("%H:%M:%S") + " " + json.dumps(r), flush=True)
    return res


def smoke_reference(n: int, workers: int) -> int:
    base, _ = bnd.load_verified_baseline()
    out = HERE / "smoke_reference"
    out.mkdir(exist_ok=True)
    t = task_for("ref_static_prodseeds", {}, "static", fixed_settings(n, int(base["simulation_years"]), int(base["random_seed"]), int(base["fleet_seed"])), out, base, 1, "SMOKE: reference equivalence")
    run_tasks([t], 1)
    # round_trip: the default pandas parser can land one unit in the last place away from a 17-digit string (first run, 19:52),
    # which is a property of the reader, not of the model
    mine = pd.read_csv(out / "fleet_ref_static_prodseeds.csv", float_precision="round_trip")
    prod = pd.read_csv(PRODUCTION_BASELINE_TABLE, float_precision="round_trip").sort_values("id").reset_index(drop=True).iloc[:n]
    cols = ["asset_seed", "quality_factor", "vertical_pos", "lifespan_years", "final_soh", "revenue", "grid_throughput_kwh", "q_loss_cal_terminal", "q_loss_cyc_long_term_terminal", "q_loss_cyc_breakin_terminal", "final_elapsed_hours"]
    diffs = {c: float(np.max(np.abs(mine[c].to_numpy(float) - prod[c].to_numpy(float)))) for c in cols}
    s = json.loads((out / "summary_ref_static_prodseeds.json").read_text(encoding="utf-8"))
    res = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "modules_compared": n, "against": str(PRODUCTION_BASELINE_TABLE.relative_to(CODES)).replace("\\", "/"),
           "max_abs_difference_by_column": diffs, "identical": all(v == 0.0 for v in diffs.values()) and mine.id.tolist() == prod.id.tolist(),
           "overrides_not_in_effective_parameters": s["overrides_not_in_effective_parameters"], "seconds": s["seconds"], "hold": s["hold"], "exposure": s["exposure"]}
    (HERE / "SMOKE_REFERENCE.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0 if res["identical"] and not res["overrides_not_in_effective_parameters"] else 1


VARIANT = {"container_baseline": 30.0, "vertical_temp_gradient_C": 9.0, "num_discharge_hours": 3, "sigma_manufacturing_quality": 0.2, "degradation_price_ratio": 1.5,
           "calendar_loss_scale": 1.3, "eta_bol": 0.96, "cycle_anchor_ratio": 1.5, "cycle_exponent": 1.0, "cycle_depth_slope": 0.8, "cycle_rate_slope": 1.6}


def smoke_variant(n: int, workers: int) -> int:
    base, _ = bnd.load_verified_baseline()
    out = HERE / "smoke_variant"
    out.mkdir(exist_ok=True)
    fixed = fixed_settings(n, int(base["simulation_years"]), 7701, 7702)
    tasks = [task_for(f"variant_{arm}", VARIANT, arm, fixed, out, base, 2, "SMOKE: override propagation, TEST VALUES") for arm in ("static", "evolving")]
    run_tasks(tasks, min(workers, 2))
    s = {arm: json.loads((out / f"summary_variant_{arm}.json").read_text(encoding="utf-8")) for arm in ("static", "evolving")}
    f = {arm: pd.read_csv(out / f"fleet_variant_{arm}.csv", float_precision="round_trip") for arm in ("static", "evolving")}
    paired = all(np.array_equal(f["static"][c].to_numpy(), f["evolving"][c].to_numpy()) for c in ("id", "asset_seed", "vertical_pos", "quality_factor", "quality_z"))
    res = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "coordinates": VARIANT, "modules": n,
           "overrides_reached_effective_parameters": {arm: not s[arm]["overrides_not_in_effective_parameters"] for arm in s},
           "mismatches": {arm: s[arm]["overrides_not_in_effective_parameters"] for arm in s}, "arms_paired_by_id_seed_rack_quality": paired,
           "price_model": {arm: s[arm]["overrides"]["price_model"] for arm in s}, "responses": {arm: s[arm]["responses"] for arm in s},
           "hold": {arm: s[arm]["hold"] for arm in s}, "exposure": {arm: s[arm]["exposure"] for arm in s}, "mapping_report": s["static"]["mapping_report"],
           "seconds": {arm: s[arm]["seconds"] for arm in s}}
    (HERE / "SMOKE_VARIANT.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("responses", "exposure")}, indent=1, default=str))
    return 0 if paired and all(res["overrides_reached_effective_parameters"].values()) else 1


def run_pilot(design_path: Path, workers: int) -> int:
    d = json.loads(design_path.read_text(encoding="utf-8"))
    if d.get("status") != "AUTHORIZED_BY_SENSITIVITY_LANE_AND_STEVE":
        raise SystemExit(f"REFUSING: design status is {d.get('status')!r}; a pilot runs only after the sensitivity lane and Steve authorize its design")
    base, _ = bnd.load_verified_baseline()
    out = HERE / "pilot_runs"
    out.mkdir(exist_ok=True)
    tasks = [task_for(j["id"], j["coordinates"], j["arm"], j["fixed"], out, base, int(j["bootstrap_seed"]), "PILOT") for j in d["jobs"]]
    res = run_tasks(tasks, workers)
    return 0 if all(r.get("status") == "OK" for r in res if not r.get("skipped")) else 5


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--smoke-reference", type=int, metavar="N")
    g.add_argument("--smoke-variant", type=int, metavar="N")
    g.add_argument("--pilot", type=Path)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    if a.smoke_reference:
        return smoke_reference(a.smoke_reference, a.workers)
    if a.smoke_variant:
        return smoke_variant(a.smoke_variant, a.workers)
    return run_pilot(a.pilot, a.workers)


if __name__ == "__main__":
    sys.exit(main())
