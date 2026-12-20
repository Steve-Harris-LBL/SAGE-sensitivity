# -*- coding: utf-8 -*-
"""GP sensitivity campaign on the 6,100 kWh / total-loss-charge SAGE reference: design, preflight, smoke and run, two price arms.

Written by Sage 25 (the Asus lane) on STEVE_ASUS, 2026-09-29, on Steve's order to start the GP sensitivity campaigns, relayed as
FROM-DELL17-814 and 815 (one order). Successor of gp_redo_20260928/redo_campaign.py (the hybrid model; a record). It builds only the
campaign layer and imports the tested 6,100 kWh preparation unchanged: binding_6100.py (bundle identities and coordinate mapping),
sens_driver_6100.py (one fleet per point in a fresh worker; censoring-aware responses with per-run sampling variances; hold and
exposure recorders; restartable) and design_seeds.py (purpose-separated seeds, earlier-seed check, holdout-overlap gate).

Modes (run from Codes with the dv interpreter, PYTHONUTF8=1; anything long by nohup from Git Bash):
  --freeze BOX [--test]   Build the design from a coordinate box and freeze it (DESIGN.json, design.csv, hashes). If a design exists it
                          is re-derived and must be identical, or the call refuses. Without --test the box must read status RULED with
                          every coordinate ruled; with --test the design is labelled TEST and --run refuses it.
  --preflight             Mandatory checks before any run, written to PREFLIGHT.json (see preflight() below).
  --smoke N               The first holdout point and the first training point, both arms, N modules each, into smoke/, labelled TEST.
  --run --n-train K --workers W
                          Holdout points, then training points 0 to K-1 in Sobol order; static then evolving for each point, so the
                          two arms advance together. Restartable: a run whose summary exists is skipped. Refuses a TEST design, a
                          design whose preflight has not passed, or a design whose files changed after the preflight.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREP = HERE.parent / "sens_prep_6100_20260929_asus"
sys.path.insert(0, str(PREP))
import binding_6100 as bnd  # noqa: E402
import design_seeds as dsd  # noqa: E402
import sens_driver_6100 as drv  # noqa: E402

CODES = bnd.CODES
DESIGN_JSON = HERE / "DESIGN.json"
DESIGN_CSV = HERE / "design.csv"
PREFLIGHT_JSON = HERE / "PREFLIGHT.json"
N_TRAIN_TOTAL = 1200          # one nested Sobol sequence; the first 600 are the first block (REDO_PLAN.md's expansion rule)
N_HOLDOUT = 60
FLEET_SIZE = 100
OVERLAP_TOL = 0.01            # Euclidean distance in the unit cube of the mapped coordinates (log coordinates in log space)
ARMS = ("static", "evolving")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return str(p.relative_to(CODES)).replace("\\", "/")


def load_box(path: Path) -> dict:
    box = json.loads(path.read_text(encoding="utf-8"))
    for name, c in box["coordinates"].items():
        if "levels" in c:
            if c["levels"] != sorted(c["levels"]) or len(c["levels"]) < 2:
                raise ValueError(f"{name}: levels must be sorted and at least two")
        else:
            lo, hi = c["bounds"]
            if not hi > lo or (c.get("log") and lo <= 0):
                raise ValueError(f"{name}: bad bounds {c['bounds']}")
    return box


def unit_to_value(c: dict, u: float):
    """One coordinate from the unit interval. Integer levels are snapped by equal shares of u (thirds for three levels)."""
    if "levels" in c:
        k = min(int(u * len(c["levels"])), len(c["levels"]) - 1)
        return c["levels"][k]
    lo, hi = c["bounds"]
    if c.get("log"):
        return float(math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo))))
    return float(lo + u * (hi - lo))


def value_to_unit(c: dict, v) -> float:
    """Mapped value back to the unit interval, for the overlap gate; a level maps to its position among the levels."""
    if "levels" in c:
        return c["levels"].index(v) / (len(c["levels"]) - 1)
    lo, hi = c["bounds"]
    if c.get("log"):
        return (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return (v - lo) / (hi - lo)


def build_design(box: dict, label: str, test: bool) -> dict:
    from scipy.stats import qmc

    names = list(box["coordinates"])
    fixed = {k: v["value"] for k, v in box.get("fixed_at_reference", {}).items()}
    s_train = dsd.purpose_seeds(label, "campaign_train_design", 1)[0]
    s_hold = dsd.purpose_seeds(label, "campaign_holdout_design", 1)[0]
    n_pts = N_TRAIN_TOTAL + N_HOLDOUT
    fleet = dsd.purpose_seeds(label, "campaign_fleet_seeds", 2 * n_pts)
    boot = dsd.purpose_seeds(label, "campaign_bootstrap", n_pts)
    points = []
    for role, seed, n, offset in (("val", s_hold, N_HOLDOUT, 0), ("tr", s_train, N_TRAIN_TOTAL, N_HOLDOUT)):
        U = qmc.Sobol(d=len(names), scramble=True, seed=seed).random(n)
        for k in range(n):
            i = offset + k
            coords = {nm: unit_to_value(box["coordinates"][nm], float(U[k, j])) for j, nm in enumerate(names)}
            coords.update(fixed)
            points.append({"name": f"{role}_{k:04d}", "role": role, "index": k, "u": [float(x) for x in U[k]], "coordinates": coords,
                           "random_seed": fleet[2 * i], "fleet_seed": fleet[2 * i + 1], "bootstrap_seed": boot[i]})
    return {"status": "TEST" if test else "FROZEN", "label": label, "written_by": "Sage 25 (Asus lane), STEVE_ASUS",
            "order": "FROM-DELL17-814 and 815 (one order): start the GP sensitivity campaigns on the 6,100 kWh reference",
            "box_file": rel(Path(box["_path"])), "box_sha256": box["_sha256"], "box_status": box.get("status"),
            "coordinate_order": names, "fixed_at_reference": fixed, "fleet_size": FLEET_SIZE,
            "simulation_years": int(box.get("simulation_years", 25)), "arms": {a: bnd.ARMS[a] for a in ARMS},
            "n_holdout": N_HOLDOUT, "n_train_total": N_TRAIN_TOTAL, "first_block": 600,
            "sobol": {"train_seed": s_train, "holdout_seed": s_hold, "scramble": True, "generator": "scipy.stats.qmc.Sobol"},
            "seed_label": label, "overlap_tolerance_unit_cube": OVERLAP_TOL,
            "bundle": {k: v for k, v in bnd.EXPECTED.items()}, "points": points}


def write_design(d: dict) -> None:
    rows = []
    for p in d["points"]:
        r = {"name": p["name"], "role": p["role"], "index": p["index"], "random_seed": p["random_seed"], "fleet_seed": p["fleet_seed"],
             "bootstrap_seed": p["bootstrap_seed"]}
        r.update({f"u_{j}": u for j, u in enumerate(p["u"])})
        r.update(p["coordinates"])
        rows.append(r)
    pd.DataFrame(rows).to_csv(DESIGN_CSV, index=False, float_format="%.17g")
    DESIGN_JSON.write_text(json.dumps(d, indent=1), encoding="utf-8")


def freeze(box_path: Path, test: bool) -> int:
    box = load_box(box_path)
    box["_path"], box["_sha256"] = str(box_path.resolve()), sha(box_path)
    if not test:
        unruled = [k for k, c in box["coordinates"].items() if not c.get("ruled")]
        if box.get("status") != "RULED" or unruled or box.get("open_choices_for_steve"):
            raise SystemExit(f"REFUSING to freeze: box status {box.get('status')!r}, unruled {unruled}, open choices {box.get('open_choices_for_steve')}")
    label = box.get("seed_label") or f"gp_6100_total_loss_{'test' if test else 'campaign'}_20260929"
    d = build_design(box, label, test)
    if DESIGN_JSON.exists():
        old = json.loads(DESIGN_JSON.read_text(encoding="utf-8"))
        if old != d:
            if old.get("status") == "TEST" and test:
                write_design(d)
                print("TEST design replaced")
                return 0
            raise SystemExit("REFUSING: a different design is already frozen here; move it aside by hand if that is intended")
        print("design re-derived and identical")
        return 0
    write_design(d)
    print(json.dumps({"status": d["status"], "points": len(d["points"]), "coordinates": d["coordinate_order"], "fixed": d["fixed_at_reference"],
                      "design_sha256": sha(DESIGN_JSON)}, indent=1))
    return 0


def load_design() -> dict:
    return json.loads(DESIGN_JSON.read_text(encoding="utf-8"))


def preflight() -> int:
    d = load_design()
    base, _ = bnd.load_verified_baseline()
    checks: dict = {}
    # 1. The reference mapping reproduces the bundle (nothing moves at the reference coordinates).
    ref, _ = bnd.map_settings({}, base)
    cyc_ref, _ = bnd.map_settings(bnd.cycling_reference(base), base, allow_proposed=True)
    checks["reference_mapping_exact"] = all(base[k] == v for k, v in ref.items() if k != "price_model") and all(
        base[k] == v for k, v in cyc_ref.items() if k != "price_model")
    # 2. Every point maps in both arms; the arms differ only in price_model; the static screen passes everywhere.
    fails, screen_fail, arm_diff, min_margin = [], [], [], float("inf")
    mapped_rows = []
    for p in d["points"]:
        o = {}
        for arm in ARMS:
            try:
                o[arm], rep = bnd.map_settings(p["coordinates"], base, arm, allow_proposed=True)
            except Exception as e:  # noqa: BLE001
                fails.append({"point": p["name"], "arm": arm, "error": str(e)[:200]})
                continue
            m = rep["discharge_energy_screen"]["margin_kwh"]
            min_margin = min(min_margin, m)
            if not rep["discharge_energy_screen"]["passes"]:
                screen_fail.append({"point": p["name"], "arm": arm, "margin_kwh": m})
        if len(o) == 2:
            diff = sorted(k for k in set(o["static"]) | set(o["evolving"]) if o["static"].get(k) != o["evolving"].get(k))
            if diff != ["price_model"]:
                arm_diff.append({"point": p["name"], "keys": diff})
            mapped_rows.append((p, o["static"]))
    checks["every_point_maps_in_both_arms"] = not fails
    checks["mapping_failures"] = fails[:20]
    checks["static_discharge_screen_passes_everywhere"] = not screen_fail
    checks["screen_failures"] = screen_fail[:20]
    checks["min_screen_margin_kwh"] = min_margin
    checks["arms_differ_only_in_price_model"] = not arm_diff
    # 3. Seeds: purpose-separated streams (by construction), all distinct within the design, new against every earlier design.
    seeds = [p["random_seed"] for p in d["points"]] + [p["fleet_seed"] for p in d["points"]]
    checks["fleet_seeds_all_distinct"] = len(set(seeds)) == len(seeds)
    sobol = [d["sobol"]["train_seed"], d["sobol"]["holdout_seed"]]
    # design_seeds.earlier_seeds() globs every *design*.csv under the companion folder, which includes THIS design's own design.csv;
    # comparing a design with itself would report every seed as a collision, so this design's files are excluded by path, and the
    # proposed 6,100 kWh pilot (a JSON the glob does not read) is added.
    old = {k: v for k, v in dsd.earlier_seeds().items() if Path(k).parts[:1] != (HERE.name,)}
    pilot = PREP / "pilot_design_6100_PROPOSED.json"
    if pilot.exists():
        old["sens_prep_6100_20260929_asus/pilot_design_6100_PROPOSED.json"] = {int(j["fixed"][k]) for j in json.loads(pilot.read_text(encoding="utf-8"))["jobs"]
                                                                                for k in ("random_seed", "fleet_seed")}
    new = set(seeds + sobol)
    hits = {src: sorted(new & s) for src, s in old.items() if new & s}
    checks["seeds_new_against_earlier_designs"] = not hits
    checks["earlier_seed_check"] = {"new_seeds": len(new), "earlier_sources": {k: len(v) for k, v in old.items()}, "collisions": hits}
    # 4. Holdouts disjoint from training, and from each other, in the mapped coordinates.
    box = d["coordinate_order"]
    coords_def = json.loads((CODES / d["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    def unit_row(p: dict) -> list[float]:
        return [value_to_unit(coords_def[nm], p["coordinates"][nm]) for nm in box]
    tr = np.array([unit_row(p) for p in d["points"] if p["role"] == "tr"])
    va = np.array([unit_row(p) for p in d["points"] if p["role"] == "val"])
    ov = dsd.holdout_overlap(tr, va, np.ones(len(box)), tol=OVERLAP_TOL)
    within = dsd.holdout_overlap(va[1:], va[:1], np.ones(len(box)), tol=OVERLAP_TOL)
    dup_val = len({tuple(np.round(r, 12)) for r in va}) != len(va)
    checks["holdout_training_overlap"] = ov
    checks["holdouts_disjoint_from_training"] = ov["passes"]
    checks["holdouts_distinct"] = not dup_val and within["passes"]
    # 5. The design files are the ones this preflight read.
    checks["design_sha256"] = sha(DESIGN_JSON)
    checks["design_csv_sha256"] = sha(DESIGN_CSV)
    checks["box_sha256_now"] = sha(CODES / d["box_file"])
    checks["box_unchanged_since_freeze"] = checks["box_sha256_now"] == d["box_sha256"]
    keys = ["reference_mapping_exact", "every_point_maps_in_both_arms", "static_discharge_screen_passes_everywhere", "arms_differ_only_in_price_model",
            "fleet_seeds_all_distinct", "seeds_new_against_earlier_designs", "holdouts_disjoint_from_training", "holdouts_distinct", "box_unchanged_since_freeze"]
    checks["passes"] = all(checks[k] for k in keys)
    checks["design_status"] = d["status"]
    checks["written"] = time.strftime("%Y-%m-%d %H:%M:%S")
    checks["machine"] = platform.node()
    PREFLIGHT_JSON.write_text(json.dumps(checks, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: checks[k] for k in keys + ["passes", "min_screen_margin_kwh", "design_status"]}, indent=1, default=str))
    return 0 if checks["passes"] else 3


def fixed_for(d: dict, p: dict) -> dict:
    return drv.fixed_settings(d["fleet_size"], d["simulation_years"], int(p["random_seed"]), int(p["fleet_seed"]))


def tasks_for(d: dict, points: list, out_root: Path, label: str, n_modules: int | None = None, arms: tuple = ARMS) -> list:
    base, _ = bnd.load_verified_baseline()
    tasks = []
    for p in points:
        for arm in arms:
            out = out_root / f"runs_{arm}"
            out.mkdir(parents=True, exist_ok=True)
            fx = fixed_for(d, p)
            if n_modules is not None:
                fx["fleet_size"] = n_modules
            t = drv.task_for(f"{arm}_{p['name']}", p["coordinates"], arm, fx, out, base, int(p["bootstrap_seed"]), label)
            t["purpose"] = "sensitivity_campaign" if n_modules is None else "sensitivity_campaign_smoke"
            tasks.append(t)
    return tasks


def notebook_parse(v: float) -> float:
    """The value the notebook runs for an override: its parameter file holds repr(v), which the notebook reads with pandas' default
    float parser. That parser is not correctly rounded; the smoke of 23:35 on 2026-09-29 measured it 4 to 5 units in the last place
    away for two of the written values (e.g. 0.11087338142096997 read as 0.1108733814209699)."""
    import io
    return float(pd.read_csv(io.StringIO("x\n" + repr(float(v))))["x"].iloc[0])


def classify_mismatches(mism: dict) -> tuple[dict, dict]:
    """Split the driver's 'overrides_not_in_effective_parameters' into those explained EXACTLY by the notebook's parser (the effective
    value equals the default parse of the written value, with no tolerance) and those that are not (a real failure to reach the model)."""
    parser, real = {}, {}
    for k, (v, e) in mism.items():
        if isinstance(v, float) and isinstance(e, float) and notebook_parse(v) == e:
            parser[k] = {"written": v, "run": e, "ulps": abs(e - v) / math.ulp(v)}
        else:
            real[k] = [v, e]
    return parser, real


def smoke(n: int, workers: int) -> int:
    d = load_design()
    pts = [next(p for p in d["points"] if p["role"] == "val"), next(p for p in d["points"] if p["role"] == "tr")]
    out = HERE / "smoke"
    res = drv.run_tasks(tasks_for(d, pts, out, f"SMOKE ({d['status']} design): TEST VALUES, not a campaign result", n), workers)
    ok = all(r.get("status") == "OK" for r in res if not r.get("skipped"))
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "modules_per_fleet": n, "results": res, "all_ok": ok}
    for arm in ARMS:
        s = {p["name"]: json.loads((out / f"runs_{arm}" / f"summary_{arm}_{p['name']}.json").read_text(encoding="utf-8")) for p in pts
             if (out / f"runs_{arm}" / f"summary_{arm}_{p['name']}.json").exists()}
        rep[arm] = {}
        for k, v in s.items():
            parser, real = classify_mismatches(v["overrides_not_in_effective_parameters"])
            rep[arm][k] = {"seconds": v["seconds"], "mismatches": real, "explained_exactly_by_notebook_parser": parser,
                           "rmst_years": v["responses"]["rmst_years"], "frac_operating_at_horizon": v["responses"]["frac_operating_at_horizon"],
                           "hold": v["hold"], "breakin_gate_days": v["exposure"].get("days_meeting_breakin_gate"),
                           "notebook_sha256": v["notebook_sha256"], "parameter_file_sha256": v["parameter_file_sha256"]}
    f = {arm: pd.read_csv(out / f"runs_{arm}" / f"fleet_{arm}_{pts[1]['name']}.csv", float_precision="round_trip") for arm in ARMS}
    rep["arms_paired_by_id_seed_rack_quality"] = all(np.array_equal(f["static"][c].to_numpy(), f["evolving"][c].to_numpy())
                                                     for c in ("id", "asset_seed", "vertical_pos", "quality_factor"))
    kp, kr = classify_mismatches({"known_parser_case": [0.11087338142096997, 0.1108733814209699]})
    bp, br = classify_mismatches({"planted_wrong_value": [0.11087338142096997, 0.12]})
    rep["controls"] = {"known_parser_case_explained": bool(kp) and not kr, "planted_wrong_value_caught": bool(br) and not bp}
    rep["passes"] = (ok and rep["arms_paired_by_id_seed_rack_quality"] and all(not v["mismatches"] for a in ARMS for v in rep[a].values())
                     and all(rep["controls"].values()))
    (HERE / "SMOKE.json").write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("all_ok", "arms_paired_by_id_seed_rack_quality", "passes")}, indent=1))
    return 0 if rep["passes"] else 4


LOCK = HERE / "RUN_LOCK.json"


def pid_alive(pid: int) -> bool:
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k32.OpenProcess(0x1000, False, int(pid))      # PROCESS_QUERY_LIMITED_INFORMATION only; cannot terminate anything
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
    k32.CloseHandle(h)
    return bool(ok) and code.value == 259             # STILL_ACTIVE


def take_lock() -> None:
    """One driver per campaign folder: two drivers would start the same runs and one would fail on the existing run directory."""
    import os
    if LOCK.exists():
        old = json.loads(LOCK.read_text(encoding="utf-8"))
        if pid_alive(int(old["pid"])):
            raise SystemExit(f"REFUSING: a campaign driver (pid {old['pid']}, started {old['started']}) is still alive for this folder")
    LOCK.write_text(json.dumps({"pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node()}), encoding="utf-8")


def run(n_train: int, workers: int, arms: tuple = ARMS) -> int:
    """arms: both by default. The registered expansion (PLAN.md) runs training points 600 to 1,199 in the static arm only, and in the
    evolving arm only if its own model also fails, hence --arms static (added 2026-10-01 by Sage 25 for the expansion; the first block
    ran with both arms)."""
    d = load_design()
    if d["status"] != "FROZEN":
        raise SystemExit(f"REFUSING: design status is {d['status']!r}; a campaign runs only a frozen design")
    pf = json.loads(PREFLIGHT_JSON.read_text(encoding="utf-8")) if PREFLIGHT_JSON.exists() else {}
    if not pf.get("passes") or pf.get("design_sha256") != sha(DESIGN_JSON) or pf.get("design_csv_sha256") != sha(DESIGN_CSV):
        raise SystemExit("REFUSING: the preflight has not passed for this exact design; run --preflight")
    if not 1 <= n_train <= d["n_train_total"]:
        raise SystemExit("REFUSING: n_train out of range")
    if not (HERE / "PLAN.md").exists():
        raise SystemExit("REFUSING: PLAN.md (design, expansion rule and predictions registered before the run) is missing")
    take_lock()
    pts = [p for p in d["points"] if p["role"] == "val"] + [p for p in d["points"] if p["role"] == "tr" and p["index"] < n_train]
    tasks = tasks_for(d, pts, HERE, f"GP CAMPAIGN 6100 (design {sha(DESIGN_JSON)[:16]})", arms=arms)
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" RUN {len(tasks)} fleets ({len(pts)} points x {len(arms)} arm(s): {','.join(arms)}), {workers} workers, "
          f"design {sha(DESIGN_JSON)[:16]}", flush=True)
    res = drv.run_tasks(tasks, workers)
    failed = [r for r in res if r.get("status") == "FAILED"]
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" RUN ENDED: {sum(1 for r in res if r.get('status') == 'OK')} ok, {len(failed)} failed, "
          f"{sum(1 for r in res if r.get('skipped'))} skipped", flush=True)
    return 0 if not failed else 5


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze", type=Path, metavar="BOX")
    g.add_argument("--preflight", action="store_true")
    g.add_argument("--smoke", type=int, metavar="N")
    g.add_argument("--run", action="store_true")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--n-train", type=int, default=600)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--arms", default=",".join(ARMS), help="comma-separated subset of static,evolving (the registered expansion: static)")
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    arms = tuple(x for x in a.arms.split(",") if x)
    if not arms or set(arms) - set(ARMS):
        raise SystemExit(f"REFUSING: --arms must be a subset of {ARMS}")
    if a.freeze:
        return freeze(a.freeze, a.test)
    if a.preflight:
        return preflight()
    if a.smoke:
        return smoke(a.smoke, min(a.workers, 4))
    return run(a.n_train, a.workers, arms)


if __name__ == "__main__":
    sys.exit(main())
