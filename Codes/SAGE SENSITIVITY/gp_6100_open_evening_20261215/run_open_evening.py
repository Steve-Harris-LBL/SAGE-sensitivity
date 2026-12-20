# -*- coding: utf-8 -*-
"""Rerun of every evolving-price fleet of the sensitivity companion with discharge allowed until midnight (dispatch_window_end 24
instead of 21). Written by Sensitivity 16 on DELL-17, 2026-12-15, on Steve's order: "yes, rerun the evolving-price half without the
21:00 limit". To be run on STEVE_ASUS. Read PLAN.md first.

Every fleet runs through the original campaign driver, sens_driver_6100.one, and the original observe-only environment recorder,
validation_runner.one_v, both byte-for-byte copies in frozen/. This file adds an observe-only record of each day's chosen charge and
discharge start, the job list, the controls and the launch checks. It changes no physics and no seed.

Modes (from Codes, dv interpreter, PYTHONUTF8=1 PYTHONIOENCODING=utf-8; --run only by nohup from Git Bash, on mains):
  --verify               hashes, calibrated bundle, job list, disk space. Minutes or less, runs nothing.
  --control-small        the one-module and five-module control fleets (limit still 21:00): byte-for-byte equal to the stored tables?
  --run [--workers 7]    three control fleets and the 1,085 jobs. Refuses unless --verify passes, this machine is STEVE_ASUS and
                         LAUNCH_AUTHORIZED.json quotes Steve's words typed in the Asus chat. If a control fleet differs from its
                         stored table, everything stops. Restartable: the same command again skips finished fleets and moves a
                         half-written run folder into interrupted/.
  --status               counts of finished, failed and pending fleets.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, os, platform, shutil, sys, time
from multiprocessing import Pool
from pathlib import Path
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONUTF8"] = "1"
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "frozen" / "SAGE" / "SAGE SENSITIVITY" / "gp_6100_total_loss_20260929" / "validation_20261003"))
import numpy as np  # noqa: E402
import validation_runner as vr  # noqa: E402
camp, bnd, drv = vr.camp, vr.bnd, vr.drv
LOCK, AUTH, FREEZE = HERE / "RUN_LOCK.json", HERE / "LAUNCH_AUTHORIZED.json", HERE / "FREEZE.json"
MIN_FREE_GB = 25


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_jobs() -> dict:
    return json.loads((HERE / "JOBS.json").read_text(encoding="utf-8"))


def task_of(j: dict) -> dict:
    out = HERE / j["out"]
    out.mkdir(parents=True, exist_ok=True)
    return {"run_name": j["run_name"], "arm": "evolving", "coordinates": j["coordinates"], "overrides": dict(j["overrides"]), "mapping_report": j["mapping_report"], "out_dir": str(out),
            "bootstrap_seed": int(j["bootstrap_seed"]), "label": "OPEN EVENING RERUN (dispatch_window_end %s)" % j["overrides"].get("dispatch_window_end", "21, as stored"),
            "purpose": "sensitivity_open_evening", "keep_env_arrays": False, "block": j["block"], "stored_fleet_sha256": j["stored_fleet_sha256"]}


def one_w(task: dict) -> dict:
    """validation_runner.one_v with the daily schedule recorded as well (observe only: the notebook's function is called and its result returned unchanged)."""
    seen: list = []
    orig = drv.install_exposure_recorder

    def with_schedule(ns: dict, gate: float) -> list:
        build = ns["build_shared_schedule"]

        def wrapped(*a, **k):
            r = build(*a, **k)
            seen.append(([int(d["charge_start"]) for d in r[1]], [int(d["discharge_start"]) for d in r[1]], int(ns["sage_params"].dispatch_window_end), int(ns["sage_params"].num_discharge_hours)))
            return r
        ns["build_shared_schedule"] = wrapped
        return orig(ns, gate)
    drv.install_exposure_recorder = with_schedule
    try:
        res = vr.one_v(task)
    finally:
        drv.install_exposure_recorder = orig
    res["block"] = task["block"]
    if res.get("skipped") or res.get("status") != "OK":
        return res
    out, run = Path(task["out_dir"]), task["run_name"]
    want = int(task["overrides"].get("dispatch_window_end", 21))
    s = json.loads((out / f"summary_{run}.json").read_text(encoding="utf-8"))
    _, real = camp.classify_mismatches(s["overrides_not_in_effective_parameters"])
    problem = None
    if len(seen) != 1:
        problem = f"build_shared_schedule was called {len(seen)} times, expected 1"
    elif seen[0][2] != want:
        problem = f"dispatch_window_end in the model is {seen[0][2]}, expected {want}"
    elif max(seen[0][1]) + seen[0][3] > want:
        problem = "a discharge block ends after the limit"
    elif real:
        problem = f"overrides that did not reach the model: {real}"
    if problem:
        res.update(status="FAILED", error=problem)
        (out / f"FAILED_{run}.json").write_text(json.dumps({"run_name": run, "error": problem}, indent=1), encoding="utf-8")
        (out / f"summary_{run}.json").rename(out / f"REJECTED_summary_{run}.json")
        return res
    ch, di = np.array(seen[0][0], np.int8), np.array(seen[0][1], np.int8)
    np.savez_compressed(out / f"schedule_{run}.npz", charge_start=ch, discharge_start=di)
    res["share_days_discharge_ends_after_21"] = round(float((di + seen[0][3] > 21).mean()), 4)
    if task["block"] == "control":
        res["equals_stored_table"] = sha(out / f"fleet_{run}.csv") == task["stored_fleet_sha256"]
    return res


def verify() -> dict:
    man = json.loads((HERE / "FROZEN_MANIFEST.json").read_text(encoding="utf-8"))
    bad = [k for k, v in man.items() if not (HERE / k).exists() or sha(HERE / k) != v["sha256"]]
    fz = json.loads(FREEZE.read_text(encoding="utf-8")) if FREEZE.exists() else {"sha256": {}}
    bad_fz = [k for k, v in fz["sha256"].items() if not (HERE / k).exists() or sha(HERE / k) != v]
    base, _ = bnd.load_verified_baseline()
    d = load_jobs()
    only_change = all(j["overrides"].get("dispatch_window_end") == 24 and j["overrides"]["price_model"] == "basis" for j in d["jobs"]) and all("dispatch_window_end" not in c["overrides"] for c in d["controls"])
    free = shutil.disk_usage(HERE).free / 1e9
    rep = {"frozen_files_changed": bad, "freeze_present": FREEZE.exists(), "package_files_changed_since_freeze": bad_fz, "code_root_is_the_package": bnd.CODES == HERE / "frozen",
           "bundle_capacity_kwh": base["capacity_kwh"], "bundle_dispatch_window_end": base["dispatch_window_end"], "job_counts": d["counts"], "jobs_change_only_the_limit": only_change,
           "free_disk_gb": round(free, 1), "machine": platform.node(), "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    rep["passes"] = not bad and not bad_fz and FREEZE.exists() and rep["code_root_is_the_package"] and base["dispatch_window_end"] == 21 and only_change and len(d["jobs"]) == 1085 and free > MIN_FREE_GB
    return rep


def done(j: dict) -> bool:
    return (HERE / j["out"] / f"summary_{j['run_name']}.json").exists()


def clear_interrupted(js: list) -> None:
    for j in js:
        r = HERE / j["out"] / f"run_{j['run_name']}"
        if r.exists() and not done(j):
            to = HERE / "interrupted" / f"{j['out'].replace('/', '_')}__{j['run_name']}__{time.strftime('%m%d_%H%M%S')}"
            to.parent.mkdir(exist_ok=True)
            shutil.move(str(r), str(to))
            print(f"moved a half-written run aside: {j['run_name']}", flush=True)


def take_lock() -> None:
    if LOCK.exists():
        old = json.loads(LOCK.read_text(encoding="utf-8"))
        if old.get("machine") == platform.node() and camp.pid_alive(int(old["pid"])):
            raise SystemExit(f"REFUSING: a driver (pid {old['pid']}) is still alive for this folder")
    LOCK.write_text(json.dumps({"pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node()}), encoding="utf-8")


def execute(js: list, workers: int) -> int:
    clear_interrupted(js)
    todo = [task_of(j) for j in js if not done(j)]
    ok = fail = 0
    stamp = lambda: time.strftime("%Y-%m-%d %H:%M:%S")   # noqa: E731
    print(f"{stamp()} START {len(todo)} fleets to run, {len(js) - len(todo)} already finished, {workers} workers, {platform.node()}", flush=True)
    with Pool(workers, maxtasksperchild=3) as pool:
        for r in pool.imap_unordered(one_w, todo, chunksize=1):
            print(stamp() + " " + json.dumps({k: v for k, v in r.items() if k not in ("rmst", "frac_operating")}), flush=True)
            ok, fail = ok + (r.get("status") == "OK"), fail + (r.get("status") == "FAILED")
            if r.get("block") == "control" and (r.get("status") != "OK" or not r.get("equals_stored_table")):
                pool.terminate()
                print(f"{stamp()} STOPPED: control fleet {r['run_name']} did not reproduce its stored table", flush=True)
                return 6
    print(f"{stamp()} ENDED: {ok} ok, {fail} failed", flush=True)
    return 0 if not fail else 5


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for m in ("--verify", "--control-small", "--run", "--status"):
        g.add_argument(m, action="store_true")
    ap.add_argument("--workers", type=int, default=7)
    a = ap.parse_args()
    d = load_jobs()
    if a.status:
        for b in ("control", "campaign", "validation", "shape", "collapse"):
            js = [j for j in d["controls"] + d["jobs"] if j["block"] == b]
            print(b, "finished", sum(done(j) for j in js), "of", len(js), "failed", sum((HERE / j["out"] / f"FAILED_{j['run_name']}.json").exists() and not done(j) for j in js))
        return 0
    rep = verify()
    print(json.dumps(rep, indent=1), flush=True)
    if a.verify:
        return 0 if rep["passes"] else 3
    if a.control_small:
        js = [{**c, "out": f"control_{platform.node().lower()}"} for c in d["controls"][:2]]
        return execute(js, min(2, a.workers))
    if not rep["passes"]:
        raise SystemExit("REFUSING: --verify does not pass")
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: the campaign runs on STEVE_ASUS")
    au = json.loads(AUTH.read_text(encoding="utf-8")) if AUTH.exists() else {}
    if not au.get("steve_words_typed_in_the_asus_chat") or au.get("freeze_sha256") != sha(FREEZE):
        raise SystemExit("REFUSING: LAUNCH_AUTHORIZED.json must quote Steve's words typed in the Asus chat and carry this freeze's sha256")
    take_lock()
    return execute(d["controls"] + d["jobs"], a.workers)


if __name__ == "__main__":
    sys.exit(main())
