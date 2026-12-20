# -*- coding: utf-8 -*-
"""Drift screening: a Morris screening of the evolving price model's seven scenario parameters on ONE battery
(FROM-DELL17-649; Steve's word 2026-09-20 20:1x "go ahead with the single-battery screening"). Specification: DESIGN.md and
PREDICTIONS.md beside this file (Sensitivity 6, DELL-17). Runs on STEVE_ASUS.

MODES
  --check-negative      a zero-drift run and a negative-drift run; prints the mean daily price shape in year 1 and year 20 of
                        each, the series' extremes and whether anything raised or clipped (the first thing 649 asks for)
  --smoke               one 3-run trajectory end to end, the outputs written under runs/smoke_ (the second thing 649 asks for)
  --reference           the zero-drift reference run and the static (legacy) run at the same seed and battery
  --worker I --of N     run trajectories I, I+N, I+2N, ... of the 100 (resumable: a run whose JSON exists is skipped)
  --analyze             elementary effects, bootstrap SEs, shares, ranking, P1 to P5, CSVs, registry rows

THE RUN. Every run re-executes the notebook's production spine in a fresh namespace exactly as the ticket-76 Morris drivers
do: labelled cells 0, 1, then the override dictionary injected as params_dict, then 2, 3, 4, 5, 7, 9 (the unit-test cell 6
and the diagnostic cell 8 skipped, the fleet cell 10 never run, so nothing in SAGE\\ is written or deleted). Cell 7 rebuilds
the environment under the run's price parameters at the committed random_seed (one seed for the whole screening) and the
reference command sequence. Then simulate_single_asset (cell 9) is called once with the fleet cell's own argument
derivations: sigma_manufacturing_quality 0, so the quality factor is exactly 1.0 by the lognormal's construction; and the
rack offset pinned at exactly 2.5 C by overriding vertical_temp_gradient_C to 2.5 divided by the position that asset seed 43
draws (the physics applies vertical_temp_gradient_C times the drawn position, cell 5), so the battery sits at the fleet's
mean thermal offset. Twenty-year horizon (simulation_years and export_years 20, as the campaigns). price_model "basis" is the
notebook's name for the evolving model; the static model is "legacy".

MORRIS, the 2026-09-07 driver's conventions: three grid levels per parameter (lo, mid, hi), a trajectory starts at level 0 or
1 in each coordinate and moves each coordinate up one level once, in a random order, so every move is one half-range and both
halves are sampled; 100 trajectories of 8 runs; elementary effect EE = (y_after - y_before) / ((x_after - x_before) / (hi - lo)),
in response units per full swept range; mu* = mean |EE|, mu = mean EE (signed), sigma = std of EE; the bootstrap resamples
trajectories (the sampling unit), 4,000 draws, rng seed 20260809, one index matrix shared across parameters.

    _env\\dv\\Scripts\\python.exe "SAGE sensitivity\\drift_screening_20260920\\drift_screening_driver.py" --check-negative
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import traceback
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from pathlib import Path

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[v] = "1"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
CODES = HERE.parent.parent
SAGE = CODES / "SAGE"
RUNS = HERE / "runs"
EXPECT_NB, EXPECT_PARAMS = "F15D9854239D2FFC", "F478D8221944EB1D"  # the live pair on 2026-09-23; the only edit to the 2026-09-20 driver, see single_module_runner.diff
PARAMS = ["delta_mu_eve_max", "k_mu_eve", "delta_A_solar_max", "k_solar", "delta_A_shoulder_max", "k_shoulder", "A_eve"]
BOUNDS = {"delta_mu_eve_max": (-4.0, 4.0), "k_mu_eve": (0.03, 0.30), "delta_A_solar_max": (-30.0, 30.0), "k_solar": (0.03, 0.30),
          "delta_A_shoulder_max": (-20.0, 20.0), "k_shoulder": (0.03, 0.30), "A_eve": (20.0, 60.0)}
GRID_LEVELS = 3
N_TRAJ = 100
MORRIS_SEED = 20260920
BOOT_N, BOOT_SEED = 4000, 20260809
ASSET_SEED = 43
SIM_YEARS = 20
TARGET_OFFSET_C = 2.5
PRODUCTION = [0, 1, 2, 3, 4, 5, 7, 9]      # labelled cells; 6 (tests), 8 (diagnostics), 10 (fleet) never executed


def sha16(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()[:16]


def log(msg):
    print(msg, flush=True)


def extract_cells():
    nb = json.loads((SAGE / "SAGE.ipynb").read_text(encoding="utf-8"))
    out = {}
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        src = "".join(c["source"])
        lines = [ln for ln in src.splitlines() if not ln.strip().startswith("%matplotlib") and not ln.strip().startswith("# Commented out IPython magic")]
        for ln in lines:
            s = ln.strip().strip('"').strip("'").strip()
            if s.startswith("SAGE Cell "):
                try:
                    out[int(s.split("SAGE Cell ")[1].split(":")[0].strip())] = "\n".join(lines)
                except (ValueError, IndexError):
                    pass
                break
    missing = [k for k in PRODUCTION if k not in out]
    if missing:
        raise SystemExit("REFUSING: labelled cells %s not found in the notebook" % missing)
    return out


NB_HASH, PR_HASH = sha16(SAGE / "SAGE.ipynb"), sha16(SAGE / "sage_params.csv")
if NB_HASH != EXPECT_NB or PR_HASH != EXPECT_PARAMS:
    raise SystemExit("REFUSING: expected notebook %s and params %s, found %s and %s" % (EXPECT_NB, EXPECT_PARAMS, NB_HASH, PR_HASH))
os.environ["SAGE_PARAMS_FILE"] = str(SAGE / "sage_params.csv"); os.chdir(SAGE)
CELLS = extract_cells()

# the position asset seed 43 draws, reproduced from simulate_single_asset's own two draws (a normal, then a uniform)
_rng = np.random.default_rng(ASSET_SEED); _rng.normal(); G_FACTOR = float(_rng.uniform(0.0, 1.0))
GRADIENT_OVERRIDE = TARGET_OFFSET_C / G_FACTOR     # vertical_temp_gradient_C so that gradient * position = 2.5 exactly


def grid_value(p, idx):
    lo, hi = BOUNDS[p]
    return float(np.linspace(lo, hi, GRID_LEVELS)[idx])


def make_trajectories(seed=MORRIS_SEED, n=N_TRAJ):
    rng = np.random.default_rng(seed)
    k, p = len(PARAMS), GRID_LEVELS
    trajs = []
    for t in range(n):
        start = rng.integers(low=0, high=p - 1, size=k)
        order = rng.permutation(k)
        pts = [start.copy()]
        cur = start.copy()
        for j in order:
            cur = cur.copy(); cur[j] += 1; pts.append(cur)
        trajs.append({"trajectory": t, "move_order": [PARAMS[j] for j in order],
                      "points": [{PARAMS[i]: grid_value(PARAMS[i], int(pt[i])) for i in range(k)} for pt in pts]})
    return trajs


def run_one(overrides, tag, price_model="basis", keep_env=False):
    """One battery under the given price-parameter overrides. Returns the summary dict (and the env if asked)."""
    t0 = time.time()
    g = {"__name__": "__main__"}
    sink = io.StringIO()
    with redirect_stdout(sink), redirect_stderr(sink):
        exec(compile(CELLS[0], "<cell0>", "exec"), g)
        exec(compile(CELLS[1], "<cell1>", "exec"), g)
        params = deepcopy(g["params_dict"])
        params["price_model"] = price_model
        params["simulation_years"] = SIM_YEARS
        params["export_years"] = SIM_YEARS
        params["sigma_manufacturing_quality"] = 0.0
        params["vertical_temp_gradient_C"] = GRADIENT_OVERRIDE
        params["hourly_records_kept"] = 0
        for k, v in overrides.items():
            if k not in params:
                raise KeyError("override %r is not a parameter" % k)
            params[k] = v
        g["params_dict"] = params
        for c in (2, 3, 4, 5, 7, 9):
            exec(compile(CELLS[c], "<cell%d>" % c, "exec"), g)
    t_env = time.time() - t0
    sp = g["sage_params"]; sim = g["simulate_single_asset"]; HPY = int(g["HOURS_PER_YEAR"])
    with redirect_stdout(sink), redirect_stderr(sink):
        summary, monthly, _ = sim(asset_id=0, env_base_seq=g["env_ref"], cmd_base_seq=g["cmd_seq_ref"], total_hours_needed=SIM_YEARS * HPY,
                                  sim_years=SIM_YEARS, hours_per_year=HPY, cap_nom=sp.capacity_kwh, soc_min=sp.SoC_min_BOL, soc_max=sp.SoC_max_BOL,
                                  eol_threshold=sp.SoH_EOL, T_amb_mean=sp.container_baseline, init_soc=sp.initial_soc,
                                  grad_scale=float(sp.vertical_temp_gradient_C), sigma_qual=0.0, asset_seed=ASSET_SEED)
    life = float(summary["lifespan_years"]); rev = float(summary["revenue"])
    rec = {"tag": tag, "price_model": price_model, "overrides": overrides, "lifespan_years": life, "revenue_usd": rev,
           "revenue_per_service_year_usd": rev / life if life > 0 else None, "censored_at_horizon": bool(life >= SIM_YEARS - 1e-9),
           "cycles": float(summary["cycles"]), "quality_factor": float(summary["quality_factor"]), "temp_offset_applied_C": float(summary["temp_offset_applied"]),
           "final_soh": float(summary["final_soh"]), "derated_hours_therm": float(summary["derated_hours_therm"]),
           "env_seconds": round(t_env, 1), "seconds": round(time.time() - t0, 1), "notebook": NB_HASH, "params": PR_HASH,
           "asset_seed": ASSET_SEED, "random_seed": int(sp.random_seed), "gradient_override_C": GRADIENT_OVERRIDE, "position": G_FACTOR}
    if keep_env:
        rec["_env"] = g["env_ref"]
    return rec


def daily_shape(env, year):
    HPY = 8760
    seg = env[year * HPY:(year + 1) * HPY]
    p = np.array([float(h.p_market) for h in seg])
    return [float(np.mean(p[i::24])) for i in range(24)], float(p.min()), float(p.max())


def cmd_check_negative():
    log("check-negative: position %.6f, gradient override %.6f C -> offset %.6f C" % (G_FACTOR, GRADIENT_OVERRIDE, G_FACTOR * GRADIENT_OVERRIDE))
    zero = {"delta_mu_eve_max": 0.0, "delta_A_solar_max": 0.0, "delta_A_shoulder_max": 0.0}
    neg = {"delta_mu_eve_max": -4.0, "delta_A_solar_max": -30.0, "delta_A_shoulder_max": -20.0}
    res = {}
    for name, ov in (("zero_drift", zero), ("negative_drift", neg)):
        try:
            r = run_one(ov, name, keep_env=True)
            env = r.pop("_env")
            y1, lo1, hi1 = daily_shape(env, 0); y20, lo20, hi20 = daily_shape(env, 19)
            r["daily_mean_price_year1"] = [round(x, 2) for x in y1]; r["daily_mean_price_year20"] = [round(x, 2) for x in y20]
            r["price_min_max_year1"] = [lo1, hi1]; r["price_min_max_year20"] = [lo20, hi20]
            r["status"] = "OK"
            log("%-15s OK: life %.4f y, revenue %.0f USD, offset applied %.4f C, %.0f s" % (name, r["lifespan_years"], r["revenue_usd"], r["temp_offset_applied_C"], r["seconds"]))
            log("   year 1  daily mean price by hour: %s" % [round(x) for x in y1])
            log("   year 20 daily mean price by hour: %s" % [round(x) for x in y20])
            log("   argmax hour year1 %d, year20 %d; min/max year20 %.1f / %.1f" % (int(np.argmax(y1)), int(np.argmax(y20)), lo20, hi20))
        except Exception:
            r = {"status": "RAISED", "traceback": traceback.format_exc()[-2000:]}
            log("%-15s RAISED: %s" % (name, r["traceback"][-400:]))
        res[name] = r
    (HERE / "check_negative_20260920.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    log("written check_negative_20260920.json")


def run_point(traj_i, pt_i, point, prefix=""):
    RUNS.mkdir(exist_ok=True)
    name = "%smorris__traj%03d__pt%d" % (prefix, traj_i, pt_i)
    path = RUNS / (name + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8")), True
    r = run_one(dict(point), name)
    r["trajectory"] = traj_i; r["point"] = pt_i
    path.write_text(json.dumps(r, indent=1), encoding="utf-8")
    return r, False


def cmd_smoke():
    trajs = make_trajectories(seed=MORRIS_SEED + 1, n=1)
    t = trajs[0]
    log("smoke: one trajectory, first three points; move order %s" % t["move_order"])
    for i, pt in enumerate(t["points"][:3]):
        r, skipped = run_point(0, i, pt, prefix="smoke_")
        log("  pt%d %s -> life %.4f y, revenue %.0f USD, rev/yr %.0f, offset %.4f C, %.0f s (env %.0f s)%s"
            % (i, {k: round(v, 3) for k, v in pt.items()}, r["lifespan_years"], r["revenue_usd"], r["revenue_per_service_year_usd"], r["temp_offset_applied_C"], r["seconds"], r["env_seconds"], " (skipped)" if skipped else ""))


def cmd_reference():
    RUNS.mkdir(exist_ok=True)
    zero = {"delta_mu_eve_max": 0.0, "delta_A_solar_max": 0.0, "delta_A_shoulder_max": 0.0}
    for name, ov, pm in (("reference_zero_drift", zero, "basis"), ("reference_static_legacy", {}, "legacy")):
        path = RUNS / (name + ".json")
        if path.exists():
            log("%s exists, skipped" % name); continue
        r = run_one(ov, name, price_model=pm)
        path.write_text(json.dumps(r, indent=1), encoding="utf-8")
        log("%-24s life %.4f y, revenue %.0f USD, rev/yr %.0f, %.0f s" % (name, r["lifespan_years"], r["revenue_usd"], r["revenue_per_service_year_usd"], r["seconds"]))


def cmd_worker(i, n):
    trajs = make_trajectories()
    (HERE / "trajectories.json").write_text(json.dumps(trajs, indent=1), encoding="utf-8") if i == 0 else None
    mine = [t for t in trajs if t["trajectory"] % n == i]
    log("worker %d of %d: %d trajectories, %d runs; launched %s" % (i, n, len(mine), 8 * len(mine), time.strftime("%Y-%m-%dT%H:%M:%S")))
    t0 = time.time(); done = 0
    for t in mine:
        for k, pt in enumerate(t["points"]):
            r, skipped = run_point(t["trajectory"], k, pt)
            done += 1
            if not skipped:
                log("  traj %03d pt %d: life %.4f revenue %.0f (%.0f s)  [%d done, %.0f s elapsed]" % (t["trajectory"], k, r["lifespan_years"], r["revenue_usd"], r["seconds"], done, time.time() - t0))
    log("WORKER %d DONE: %d runs, %.0f s" % (i, done, time.time() - t0))


def cmd_analyze():
    trajs = json.loads((HERE / "trajectories.json").read_text(encoding="utf-8"))
    ref = json.loads((RUNS / "reference_zero_drift.json").read_text(encoding="utf-8"))
    static = json.loads((RUNS / "reference_static_legacy.json").read_text(encoding="utf-8"))
    rows, ees = [], []
    missing = 0
    for t in trajs:
        pts = []
        for k in range(len(t["points"])):
            p = RUNS / ("morris__traj%03d__pt%d.json" % (t["trajectory"], k))
            if not p.exists():
                missing += 1; pts.append(None); continue
            pts.append(json.loads(p.read_text(encoding="utf-8")))
        for k, r in enumerate(pts):
            if r is None:
                continue
            rows.append({"trajectory": t["trajectory"], "point": k, **{p: r["overrides"][p] for p in PARAMS}, "lifespan_years": r["lifespan_years"],
                         "revenue_usd": r["revenue_usd"], "revenue_per_service_year_usd": r["revenue_per_service_year_usd"],
                         "d_revenue_vs_zero_drift": r["revenue_usd"] - ref["revenue_usd"], "d_life_vs_zero_drift": r["lifespan_years"] - ref["lifespan_years"],
                         "censored": r["censored_at_horizon"], "seconds": r["seconds"]})
        for k in range(1, len(pts)):
            a, b = pts[k - 1], pts[k]
            if a is None or b is None:
                continue
            changed = [p for p in PARAMS if a["overrides"][p] != b["overrides"][p]]
            if len(changed) != 1:
                raise RuntimeError("trajectory %d move %d changes %s" % (t["trajectory"], k, changed))
            p = changed[0]; lo, hi = BOUNDS[p]
            dn = (b["overrides"][p] - a["overrides"][p]) / (hi - lo)
            ees.append({"trajectory": t["trajectory"], "move": k, "changed_param": p, "x_a": a["overrides"][p], "x_b": b["overrides"][p], "delta_normalized": dn,
                        "EE_rev": (b["revenue_usd"] - a["revenue_usd"]) / dn, "EE_life": (b["lifespan_years"] - a["lifespan_years"]) / dn,
                        "EE_rev_per_year": (b["revenue_per_service_year_usd"] - a["revenue_per_service_year_usd"]) / dn,
                        "rev_rose": bool(b["revenue_usd"] > a["revenue_usd"])})
    df = pd.DataFrame(rows); ee = pd.DataFrame(ees)
    df.to_csv(HERE / "morris_run_level_results.csv", index=False); ee.to_csv(HERE / "morris_elementary_effects_full.csv", index=False)
    log("runs %d (missing %d), elementary effects %d" % (len(df), missing, len(ee)))
    rng = np.random.default_rng(BOOT_SEED)
    per = {}
    for p in PARAMS:
        sub = ee[ee["changed_param"] == p]
        per[p] = sub.groupby("trajectory")[["EE_rev", "EE_life", "EE_rev_per_year"]].mean().sort_index()
    n_traj = min(len(v) for v in per.values())
    idx = rng.integers(0, n_traj, size=(BOOT_N, n_traj))
    out = []
    for p in PARAMS:
        sub = ee[ee["changed_param"] == p]; v = per[p].iloc[:n_traj]
        rec = {"param": p, "lo": BOUNDS[p][0], "hi": BOUNDS[p][1], "n_moves": int(len(sub)), "share_moves_revenue_rose": float(sub["rev_rose"].mean())}
        for col, lab in (("EE_rev", "rev"), ("EE_life", "life"), ("EE_rev_per_year", "rev_per_year")):
            x = sub[col].to_numpy(); tv = v[col].to_numpy()
            rec["mu_star_%s" % lab] = float(np.mean(np.abs(x))); rec["mu_%s" % lab] = float(np.mean(x)); rec["sigma_%s" % lab] = float(np.std(x, ddof=1))
            rec["mu_star_%s_se" % lab] = float(np.std(np.mean(np.abs(tv[idx]), axis=1), ddof=1)); rec["mu_%s_se" % lab] = float(np.std(np.mean(tv[idx], axis=1), ddof=1))
            rec["mu_%s_per_unit" % lab] = rec["mu_%s" % lab] / (BOUNDS[p][1] - BOUNDS[p][0]); rec["mu_star_%s_per_unit" % lab] = rec["mu_star_%s" % lab] / (BOUNDS[p][1] - BOUNDS[p][0])
        out.append(rec)
    fx = pd.DataFrame(out).sort_values("mu_star_rev", ascending=False); fx.to_csv(HERE / "morris_final_mu_sigma.csv", index=False)
    rank = list(fx["param"])
    by = {r["param"]: r for r in out}
    P = {"P1_delta_mu_eve_max_largest_mu_star_revenue": {"ranking": rank, "held": rank[0] == "delta_mu_eve_max"},
         "P2_solar_and_A_eve_positive_and_over_80pct_rising": {"solar_mu": by["delta_A_solar_max"]["mu_rev"], "solar_share": by["delta_A_solar_max"]["share_moves_revenue_rose"],
                                                               "A_eve_mu": by["A_eve"]["mu_rev"], "A_eve_share": by["A_eve"]["share_moves_revenue_rose"],
                                                               "held": bool(by["delta_A_solar_max"]["mu_rev"] > 0 and by["delta_A_solar_max"]["share_moves_revenue_rose"] > 0.8 and by["A_eve"]["mu_rev"] > 0 and by["A_eve"]["share_moves_revenue_rose"] > 0.8)},
         "P3_life_mu_star_below_0p5y_all": {"mu_star_life": {p: by[p]["mu_star_life"] for p in PARAMS}, "held": all(by[p]["mu_star_life"] < 0.5 for p in PARAMS)},
         "P4_each_rate_under_half_its_amplitude_mu_star_rev": {"pairs": {"k_mu_eve/delta_mu_eve_max": by["k_mu_eve"]["mu_star_rev"] / by["delta_mu_eve_max"]["mu_star_rev"],
                                                                        "k_solar/delta_A_solar_max": by["k_solar"]["mu_star_rev"] / by["delta_A_solar_max"]["mu_star_rev"],
                                                                        "k_shoulder/delta_A_shoulder_max": by["k_shoulder"]["mu_star_rev"] / by["delta_A_shoulder_max"]["mu_star_rev"]},
                                                              "held": bool(by["k_mu_eve"]["mu_star_rev"] < 0.5 * by["delta_mu_eve_max"]["mu_star_rev"] and by["k_solar"]["mu_star_rev"] < 0.5 * by["delta_A_solar_max"]["mu_star_rev"] and by["k_shoulder"]["mu_star_rev"] < 0.5 * by["delta_A_shoulder_max"]["mu_star_rev"])},
         "P5_some_param_share_rising_between_20_and_80pct": {"shares": {p: by[p]["share_moves_revenue_rose"] for p in PARAMS}, "held": any(0.2 < by[p]["share_moves_revenue_rose"] < 0.8 for p in PARAMS)}}
    summary = {"runs": int(len(df)), "missing": missing, "trajectories": n_traj, "reference_zero_drift": {k: ref[k] for k in ("lifespan_years", "revenue_usd", "revenue_per_service_year_usd")},
               "static_legacy": {k: static[k] for k in ("lifespan_years", "revenue_usd", "revenue_per_service_year_usd")}, "censored_runs": int(df["censored"].sum()),
               "effects": out, "ranking_mu_star_rev": rank, "predictions": P, "notebook": NB_HASH, "params": PR_HASH, "machine": os.environ.get("COMPUTERNAME", ""),
               "gradient_override_C": GRADIENT_OVERRIDE, "position": G_FACTOR, "offset_C": G_FACTOR * GRADIENT_OVERRIDE, "analyzed_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (HERE / "drift_screening_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    log("reference zero-drift: life %.4f, revenue %.0f; static: life %.4f, revenue %.0f" % (ref["lifespan_years"], ref["revenue_usd"], static["lifespan_years"], static["revenue_usd"]))
    for r in out:
        log("  %-22s mu*rev %9.0f +-%6.0f  mu rev %9.0f +-%6.0f  sigma %9.0f  rose %.2f | mu*life %.3f  mu life %+.3f" % (
            r["param"], r["mu_star_rev"], r["mu_star_rev_se"], r["mu_rev"], r["mu_rev_se"], r["sigma_rev"], r["share_moves_revenue_rose"], r["mu_star_life"], r["mu_life"]))
    for k, v in P.items():
        log("  %-52s %s" % (k, "HELD" if v["held"] else "FAILED"))
    # registry rows (SAGE registry: the companion's)
    common = {"provenance_class": "computed_here", "computing_script": "SAGE sensitivity\\drift_screening_20260920\\drift_screening_driver.py",
              "output_file": "SAGE sensitivity\\drift_screening_20260920\\drift_screening_summary.json", "source": "", "verified_at_source": "n/a",
              "traced": "yes", "description_checked": "yes", "date_computed": time.strftime("%Y-%m-%d"), "outline_location": "companion 3.3 or a new subsection (drift screening)"}
    cond = ("Morris screening, 3 levels, %d trajectories of 8 single-battery runs, seed %d; evolving price model (basis) with the seven drift parameters swept over DESIGN.md's ranges, "
            "everything else committed (notebook %s, params %s); one battery through simulate_single_asset, quality factor 1.0, rack offset 2.5 C, EOL 0.70, 20 years, asset seed 43, "
            "environment seed committed; EE per full swept range; bootstrap over trajectories, %d draws; STEVE_ASUS" % (n_traj, MORRIS_SEED, NB_HASH, PR_HASH, BOOT_N))
    rrows = []
    def row(rid, value, units, definition, note):
        r = dict(common); r.update({"id": rid, "value": str(value), "units": units, "definition": definition, "operating_condition": cond, "note": note}); rrows.append(r)
    for r in out:
        p = r["param"]
        row("drift_mu_star_revenue_%s_20260920" % p, "%.2f" % r["mu_star_rev"], "USD per full range", "Morris mean absolute elementary effect of %s on the battery's lifetime net revenue, per full swept range" % p,
            "bootstrap SE %.2f; sigma %.2f; rank %d of 7; per unit of the parameter %.4f USD" % (r["mu_star_rev_se"], r["sigma_rev"], rank.index(p) + 1, r["mu_star_rev_per_unit"]))
        row("drift_mu_signed_revenue_%s_20260920" % p, "%.2f" % r["mu_rev"], "USD per full range", "Morris mean SIGNED elementary effect of %s on the battery's lifetime net revenue, per full swept range" % p,
            "bootstrap SE %.2f; share of moves in which revenue rose %.3f; per unit %.4f USD" % (r["mu_rev_se"], r["share_moves_revenue_rose"], r["mu_rev_per_unit"]))
        row("drift_mu_star_life_%s_20260920" % p, "%.4f" % r["mu_star_life"], "years per full range", "Morris mean absolute elementary effect of %s on the battery's lifetime, per full swept range" % p,
            "bootstrap SE %.4f; signed mean %.4f" % (r["mu_star_life_se"], r["mu_life"]))
        row("drift_share_moves_revenue_rose_%s_20260920" % p, "%.3f" % r["share_moves_revenue_rose"], "fraction", "Share of the Morris moves of %s (each one half-range upward) in which the battery's lifetime revenue rose" % p, "n moves %d" % r["n_moves"])
    row("drift_reference_zero_drift_revenue_20260920", "%.2f" % ref["revenue_usd"], "USD", "Lifetime net revenue of the screening's battery under the evolving model with all three drift amplitudes zero", "life %.4f y; the reference every difference is taken from" % ref["lifespan_years"])
    row("drift_reference_zero_drift_life_20260920", "%.4f" % ref["lifespan_years"], "years", "Lifetime of the screening's battery under the evolving model with all three drift amplitudes zero", "revenue %.2f USD" % ref["revenue_usd"])
    row("drift_static_legacy_revenue_20260920", "%.2f" % static["revenue_usd"], "USD", "Lifetime net revenue of the same battery under the static (legacy) price model at the same seed, for information", "life %.4f y; not the reference" % static["lifespan_years"])
    (HERE / "registry_rows_drift_screening_20260920.json").write_text(json.dumps(rrows, indent=1), encoding="utf-8")
    log("registry rows: %d" % len(rrows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-negative", action="store_true"); ap.add_argument("--smoke", action="store_true"); ap.add_argument("--reference", action="store_true")
    ap.add_argument("--worker", type=int, default=None); ap.add_argument("--of", type=int, default=4); ap.add_argument("--analyze", action="store_true")
    a = ap.parse_args()
    if a.check_negative: cmd_check_negative()
    if a.smoke: cmd_smoke()
    if a.reference: cmd_reference()
    if a.worker is not None: cmd_worker(a.worker, a.of)
    if a.analyze: cmd_analyze()
