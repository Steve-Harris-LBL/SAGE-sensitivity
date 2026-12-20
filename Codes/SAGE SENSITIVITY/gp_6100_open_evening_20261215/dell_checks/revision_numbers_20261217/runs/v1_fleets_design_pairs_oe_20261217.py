# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE SENSITIVITY/_ops/review_loop2_20261003/verify/v1_fleets_design_pairs.py
# original sha256 0aa8afa7961e11dc564a748ea391c4cc9f606f3622a4b08f1e47fcc2e86585ca
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
r"""Review loop 2, independent check V1 (Sensitivity 10, DELL-17, 2026-10-03): the campaign's raw records against the
companion's statements. Written from the manuscript's own definitions and the driver's documented conventions; it
imports nothing from the campaign, the fit, or the earlier verification (verify_6100_20261003.py).

Reads: gp_6100_total_loss_20260929/{DESIGN.json, BOX_6100_RULED.json, runs_static, runs_evolving}.
Writes: v1_result.json and v1_training_pairs.csv beside this script. Read-only on the archive.

What it checks, each with the manuscript sentence it bears on:
  D  design: counts, roles, ranges, unit mapping, duration balance, holdout-to-training distance, seeds
  F  every fleet: file triplet present, no FAILED file, 100 modules, censoring flags consistent with SoH and life
  R  the seven stored responses and their sampling variances recomputed from module records (bootstrap with the stored seed)
  P  pairing across arms: id, asset seed, rack position, quality factor, quality z
  H  executed notebook and parameter hashes; per-run notebook copies hashed
  B  break-in, hold steps, elapsed time, censoring count
  T  Table 4 and the Section 3.3 sentences from the 600 training pairs; duration group sizes and group means
"""
import csv
import glob
import hashlib
import io
import json
import math
import os
import sys

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.environ["OE_OUT"]                       # oe_20261217: output folder
SENS = os.environ["OE_SENS"]                      # oe_20261217: the SAGE sensitivity folder
RUNS = {"static": os.environ["OE_RUNS_STATIC"], "evolving": os.environ["OE_RUNS_EVOLVING"]}   # oe_20261217: run folders
CAMP = os.path.join(SENS, "gp_6100_total_loss_20260929")
HORIZON = 25.0
ARMS = ("static", "evolving")
out = {"machine": os.environ.get("COMPUTERNAME"), "checks": {}}


def note(key, ok, detail):
    out["checks"][key] = {"ok": bool(ok), "detail": detail}
    print(("PASS " if ok else "FAIL ") + key + ": " + (detail if isinstance(detail, str) else json.dumps(detail)[:600]))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- D: design
D = json.load(io.open(os.path.join(CAMP, "DESIGN.json"), encoding="utf-8"))
BOX = json.load(io.open(os.path.join(CAMP, "BOX_6100_RULED.json"), encoding="utf-8"))["coordinates"]
names = D["coordinate_order"]
pts = D["points"]
tr = [p for p in pts if p["role"] == "tr"]
va = [p for p in pts if p["role"] == "val"]
note("D1 design holds 1,200 training and 60 holdout points, ten coordinates", len(tr) == 1200 and len(va) == 60 and len(names) == 10,
     f"train {len(tr)}, holdout {len(va)}, coordinates {len(names)}")
first = sorted([p for p in tr if p["index"] < 600], key=lambda p: p["index"])
note("D2 first block is training indices 0 to 599", [p["index"] for p in first] == list(range(600)), f"{len(first)} points")


def to_unit(c, v):
    if "levels" in c:
        return c["levels"].index(v) / (len(c["levels"]) - 1)
    lo, hi = c["bounds"]
    return (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) if c.get("log") else (v - lo) / (hi - lo)


bad_range, U = [], {}
for p in pts:
    u = []
    for nm in names:
        c, v = BOX[nm], p["coordinates"][nm]
        if "levels" in c:
            if v not in c["levels"]:
                bad_range.append((p["name"], nm, v))
        else:
            lo, hi = c["bounds"]
            if not (lo - 1e-12 <= v <= hi + 1e-12):
                bad_range.append((p["name"], nm, v))
        u.append(to_unit(c, v))
    U[p["name"]] = np.array(u)
note("D3 every coordinate of every point lies in its ruled range", not bad_range, f"{len(bad_range)} outside")
fixed = {p["coordinates"].get("cycle_rate_slope") for p in pts}
note("D4 cycling rate-slope multiplier is 1 at every point", fixed == {1.0}, str(fixed))
dur = pd.Series([p["coordinates"]["num_discharge_hours"] for p in first]).value_counts().sort_index().to_dict()
note("D5 the 600 first-block training points hold 200 at each duration", dur == {2: 200, 3: 200, 4: 200}, str(dur))
dur_all = pd.Series([p["coordinates"]["num_discharge_hours"] for p in tr]).value_counts().sort_index().to_dict()
dur_val = pd.Series([p["coordinates"]["num_discharge_hours"] for p in va]).value_counts().sort_index().to_dict()
out["duration_counts"] = {"first_600": dur, "all_1200": dur_all, "holdout_60": dur_val}
Utr = np.array([U[p["name"]] for p in tr]); Uva = np.array([U[p["name"]] for p in va]); Ufirst = np.array([U[p["name"]] for p in first])
dist = np.sqrt(((Uva[:, None, :] - Utr[None, :, :]) ** 2).sum(axis=2))
dist_first = np.sqrt(((Uva[:, None, :] - Ufirst[None, :, :]) ** 2).sum(axis=2))
out["holdout_training_min_distance_unit_cube"] = {"against_1200": float(dist.min()), "against_first_600": float(dist_first.min())}
note("D6 minimum holdout-to-training distance in the mapped unit cube is 0.227 (against all 1,200)", abs(dist.min() - 0.22716611368614636) < 1e-9,
     f"{dist.min():.6f} against 1,200; {dist_first.min():.6f} against the first 600")
# the stored u of each point against my own mapping of its physical coordinates (duration: stored u is the raw Sobol coordinate)
dev = max(abs(U[p["name"]][i] - p["u"][i]) for p in pts for i, nm in enumerate(names) if "levels" not in BOX[nm])
note("D7 stored unit coordinates equal the declared linear or logarithmic mapping of the physical values (continuous coordinates)", dev < 1e-9, f"largest deviation {dev:.2e}")

# ---------------------------------------------------------------- F, R, P, H, B over the first block
rows, issues = [], {"missing": [], "failed": [], "n_modules": [], "flag": [], "resp": [], "var": [], "boot": [], "pair": [], "hash": [], "override": []}
nb_hashes, par_hashes, nb_copy_hashes = set(), set(), set()
seeds = {}
block = va + first
for arm in ARMS:
    rd = RUNS[arm]
    if glob.glob(os.path.join(rd, "FAILED_*")):
        issues["failed"] += glob.glob(os.path.join(rd, "FAILED_*"))
for p in block:
    fl = {}
    for arm in ARMS:
        rd = RUNS[arm]
        run = f"{arm}_{p['name']}"
        fcsv, fsum, frun = os.path.join(rd, f"fleet_{run}.csv"), os.path.join(rd, f"summary_{run}.json"), os.path.join(rd, f"run_{run}")
        if not (os.path.exists(fcsv) and os.path.exists(fsum) and os.path.isdir(frun)):
            issues["missing"].append(run); continue
        S = json.load(io.open(fsum, encoding="utf-8"))
        df = pd.read_csv(fcsv, float_precision="round_trip")
        fl[arm] = df
        if len(df) != 100 or S["responses"]["n_modules"] != 100:
            issues["n_modules"].append(run)
        if S["status"] != "OK" or S["arm"] != arm:
            issues["failed"].append(run)
        # coordinates in the summary are the design's
        if any(abs(float(S["coordinates"][nm]) - float(p["coordinates"][nm])) > 0 for nm in names):
            issues["override"].append(run + " coordinates differ from the design")
        if S["overrides_not_in_effective_parameters"]:
            issues["override"].append(run)
        if S["overrides"]["price_model"] != D["arms"][arm]:
            issues["override"].append(run + " price model")
        life = df.lifespan_years.to_numpy(float); rev = df.revenue.to_numpy(float); cens = df.right_censored.to_numpy(bool)
        L = np.minimum(life, HORIZON)
        # censoring flags: censored modules are not retired, have the full horizon, and sit above the threshold; retired ones at or below it
        if not (np.all(cens == ~df.retired.to_numpy(bool)) and np.all(life[cens] >= HORIZON - 1e-9) and np.all(df.final_soh.to_numpy(float)[cens] > 0.80)
                and np.all(df.final_soh.to_numpy(float)[~cens] <= 0.80 + 1e-12) and np.all(life[~cens] <= HORIZON + 1e-9)):
            issues["flag"].append(run)
        R = S["responses"]
        mine = {"rmst_years": L.mean(), "frac_operating_at_horizon": cens.mean(), "median_life_years": np.median(L), "p05_life_years": np.percentile(L, 5),
                "sd_life_years": L.std(ddof=1), "mean_revenue_usd": rev.mean(), "revenue_per_service_year_usd": (rev / L).mean()}
        for k, v in mine.items():
            if not math.isclose(float(v), float(R[k]), rel_tol=1e-12, abs_tol=1e-12):
                issues["resp"].append((run, k, float(v), float(R[k])))
        pfrac = cens.mean()
        myvar = {"var_rmst_years": L.var(ddof=1) / 100, "var_frac_operating_at_horizon": pfrac * (1 - pfrac) / 100,
                 "var_mean_revenue_usd": rev.var(ddof=1) / 100, "var_revenue_per_service_year_usd": (rev / L).var(ddof=1) / 100}
        for k, v in myvar.items():
            if not math.isclose(float(v), float(R[k]), rel_tol=1e-10, abs_tol=1e-14):
                issues["var"].append((run, k, float(v), float(R[k])))
        rng = np.random.default_rng(int(R["bootstrap"]["seed"]))
        idx = rng.integers(0, 100, size=(int(R["bootstrap"]["n"]), 100))
        bv = {"var_median_life_years": np.median(L[idx], axis=1).var(ddof=1), "var_p05_life_years": np.percentile(L[idx], 5, axis=1).var(ddof=1),
              "var_sd_life_years": L[idx].std(axis=1, ddof=1).var(ddof=1)}
        for k, v in bv.items():
            if not math.isclose(float(v), float(R[k]), rel_tol=1e-9, abs_tol=1e-14):
                issues["boot"].append((run, k, float(v), float(R[k])))
        if R["median_is_observed"] != bool(pfrac < 0.5) or R["p05_is_observed"] != bool(pfrac < 0.95):
            issues["flag"].append(run + " quantile flag")
        nb_hashes.add(S["notebook_sha256"]); par_hashes.add(S["parameter_file_sha256"])
        init = json.load(io.open(os.path.join(frun, "run_initialization.json"), encoding="utf-8"))
        h_nb = sha(os.path.join(frun, "SAGE.ipynb")); h_par = sha(os.path.join(frun, "sage_params.csv"))
        nb_copy_hashes.add(h_nb)
        if h_nb != S["notebook_sha256"] or h_par != S["parameter_file_sha256"] or init.get("notebook_sha256") != h_nb:
            issues["hash"].append(run)
        seeds[(p["name"], arm)] = (int(S["overrides"]["random_seed"]), int(S["overrides"]["fleet_seed"]))
        rows.append({"point": p["name"], "role": p["role"], "index": p["index"], "arm": arm, "hours": p["coordinates"]["num_discharge_hours"],
                     **{k: float(v) for k, v in mine.items()}, "seconds": float(S["seconds"]), "hold_steps": int(S["hold"]["actual_module_hold_steps"]),
                     "calendar_steps": int(S["hold"]["actual_module_calendar_steps"]), "breakin_modules": int(S["modules_with_breakin"]),
                     "breakin_gate_days": int(S["exposure"].get("days_meeting_breakin_gate", 0)), "efc_per_day_max": float(S["exposure"].get("efc_per_day_max", float("nan"))),
                     "breakin_loss_max": float(df.q_loss_cyc_breakin_terminal.max()), "pair_key": S["pairing_key_id_seed_rack_sha256"]})
    if len(fl) == 2:
        a, b = fl["static"], fl["evolving"]
        same = all(np.array_equal(a[c].to_numpy(), b[c].to_numpy()) for c in ("id", "asset_seed", "vertical_pos", "quality_factor"))
        za, zb = a.quality_z.to_numpy(float), b.quality_z.to_numpy(float)
        same = same and bool(np.all((za == zb) | (np.isnan(za) & np.isnan(zb))))
        if not same:
            issues["pair"].append(p["name"])
T = pd.DataFrame(rows)
note("F1 all 1,320 first-block fleets have their fleet file, summary and run folder; no FAILED file", not issues["missing"] and not issues["failed"] and len(T) == 1320,
     f"{len(T)} fleets read; missing {len(issues['missing'])}; failed {len(issues['failed'])}")
note("F2 every fleet has 100 modules", not issues["n_modules"], f"{len(issues['n_modules'])} exceptions")
note("F3 censoring flags agree with retirement, horizon and the 0.80 threshold in every module", not issues["flag"], f"{len(issues['flag'])} exceptions: {issues['flag'][:3]}")
note("R1 seven stored responses recomputed from module records agree to 1e-12 relative", not issues["resp"], f"{len(issues['resp'])} disagreements: {issues['resp'][:2]}")
note("R2 the four closed-form sampling variances agree", not issues["var"], f"{len(issues['var'])} disagreements: {issues['var'][:2]}")
note("R3 the three bootstrap variances are reproduced from the stored seeds (1,000 resamples)", not issues["boot"], f"{len(issues['boot'])} disagreements: {issues['boot'][:2]}")
note("P1 all 660 pairs have identical id, asset seed, rack position, quality factor and quality z across arms", not issues["pair"], f"{len(issues['pair'])} unpaired")
pk = T.pivot(index="point", columns="arm", values="pair_key")
note("P2 stored pairing keys equal across arms for all 660 points", bool((pk.static == pk.evolving).all()), f"{int((pk.static != pk.evolving).sum())} differ")
same_seeds = all(seeds[(p["name"], "static")] == seeds[(p["name"], "evolving")] for p in block)
fleet_seeds = [seeds[(p["name"], "static")][1] for p in block]; env_seeds = [seeds[(p["name"], "static")][0] for p in block]
note("P3 both arms of a pair use the same environment seed and fleet seed; fleet seeds distinct over the 660 points",
     same_seeds and len(set(fleet_seeds)) == 660, f"same {same_seeds}; distinct fleet seeds {len(set(fleet_seeds))}; distinct environment seeds {len(set(env_seeds))}")
note("H1 every run executed notebook 433ee151d1ef1c3e (summary field and the hash of each run's own copy)",
     nb_hashes == {"433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61"} and nb_copy_hashes == nb_hashes and not issues["hash"],
     f"summary hashes {sorted(h[:16] for h in nb_hashes)}; copies {sorted(h[:16] for h in nb_copy_hashes)}; per-run mismatches {len(issues['hash'])}")
out["distinct_parameter_files"] = len(par_hashes)
note("H2 overrides reached the effective parameters in every run (driver's own two-ulp rule) and each arm ran its price model", not issues["override"], f"{len(issues['override'])} exceptions")
note("B1 no module accumulated break-in loss and no module-day met the break-in gate", int(T.breakin_modules.sum()) == 0 and int(T.breakin_gate_days.sum()) == 0 and float(T.breakin_loss_max.max()) == 0.0,
     f"modules {int(T.breakin_modules.sum())}, gate days {int(T.breakin_gate_days.sum())}, largest daily throughput {T.efc_per_day_max.max():.3f} EFC against a gate of 2")
out["hold_steps_total"] = int(T.hold_steps.sum()); out["calendar_steps_total"] = int(T.calendar_steps.sum())
out["hold_fleets"] = int((T.hold_steps > 0).sum())
note("B2 held calendar steps total 1,122,780", out["hold_steps_total"] == 1122780, f"{out['hold_steps_total']:,} of {out['calendar_steps_total']:,} module calendar steps ({out['hold_steps_total'] / out['calendar_steps_total']:.3e}), in {out['hold_fleets']} of 1,320 fleets")
hours = float(T.seconds.sum()) / 3600; mean_min = float(T.seconds.mean()) / 60
out["elapsed"] = {"worker_hours": hours, "mean_minutes_per_fleet": mean_min, "min_s": float(T.seconds.min()), "max_s": float(T.seconds.max())}
note("B3 recorded fleet elapsed times sum to 573 worker-hours, mean 26.0 minutes", round(hours) == 573 and round(mean_min, 1) == 26.0, f"{hours:.2f} h, {mean_min:.3f} min")
st_tr = T[(T.arm == "static") & (T.role == "tr")]
n_major = int((st_tr.frac_operating_at_horizon > 0.5).sum())
out["censoring"] = {"static_training_majority_operating": n_major,
                    "evolving_training_majority_operating": int((T[(T.arm == "evolving") & (T.role == "tr")].frac_operating_at_horizon > 0.5).sum()),
                    "static_training_all_operating": int((st_tr.frac_operating_at_horizon == 1.0).sum()),
                    "static_training_none_operating": int((st_tr.frac_operating_at_horizon == 0.0).sum()),
                    "static_training_rmst_at_cap": int((st_tr.rmst_years >= HORIZON - 1e-9).sum())}
note("B4 204 of 600 static training settings have more than half their modules operating at 25 years", n_major == 204, json.dumps(out["censoring"]))

# ---------------------------------------------------------------- T: Table 4 and Section 3.3
W = T[T.role == "tr"].pivot(index="point", columns="arm")
tab = {}
for key, scale, label in (("rmst_years", 1, "Restricted mean service life (years)"), ("p05_life_years", 1, "Fifth percentile capped service time (years)"),
                          ("mean_revenue_usd", 1e-3, "Mean revenue ($ thousands)"), ("frac_operating_at_horizon", 100, "Operating at 25 years (%)"),
                          ("revenue_per_service_year_usd", 1e-3, "Revenue per service year ($ thousands/year)")):
    s, e = W[key]["static"].to_numpy(float) * scale, W[key]["evolving"].to_numpy(float) * scale
    d = e - s
    tab[label] = {"static_mean": float(s.mean()), "evolving_mean": float(e.mean()), "mean_difference": float(d.mean()), "p05_difference": float(np.percentile(d, 5)),
                  "p95_difference": float(np.percentile(d, 95)), "share_positive": float((d > 0).mean()), "share_negative": float((d < 0).mean()), "share_zero": float((d == 0).mean()),
                  "min_difference": float(d.min()), "max_difference": float(d.max()), "n": int(len(d)),
                  "se_of_mean_difference": float(d.std(ddof=1) / math.sqrt(len(d)))}
out["table4"] = tab
print("\nTable 4 recomputed:")
for k, v in tab.items():
    print(f"  {k:48s} static {v['static_mean']:.4g} evolving {v['evolving_mean']:.4g} diff {v['mean_difference']:.4g} range {v['p05_difference']:.4g} to {v['p95_difference']:.4g} | positive {v['share_positive']:.4f} zero {v['share_zero']:.4f} min {v['min_difference']:.4g}")
# holdout pairs, which Table 4 excludes, for the record
WH = T[T.role == "val"].pivot(index="point", columns="arm")
out["holdout_pairs_rmst_mean_difference"] = float((WH["rmst_years"]["evolving"] - WH["rmst_years"]["static"]).mean())
# duration group means (descriptive) in each arm
grp = T[T.role == "tr"].groupby(["arm", "hours"]).agg(n=("rmst_years", "size"), rmst=("rmst_years", "mean"), revenue=("mean_revenue_usd", "mean"), rpsy=("revenue_per_service_year_usd", "mean")).reset_index()
out["duration_group_means_training"] = grp.to_dict(orient="records")
print("\nDuration group means over the training design (descriptive):"); print(grp.to_string(index=False))
T.to_csv(os.path.join(HERE, "v1_fleet_table.csv"), index=False)
io.open(os.path.join(HERE, "v1_result.json"), "w", encoding="utf-8").write(json.dumps(out, indent=1, default=str))
n_fail = sum(1 for c in out["checks"].values() if not c["ok"])
print(f"\n{len(out['checks']) - n_fail} of {len(out['checks'])} checks passed; wrote v1_result.json and v1_fleet_table.csv")
