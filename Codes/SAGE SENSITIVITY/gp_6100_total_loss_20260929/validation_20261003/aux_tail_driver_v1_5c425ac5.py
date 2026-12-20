# -*- coding: utf-8 -*-
"""Auxiliary single-worker driver for the tail of the validation run: blocks F and S, taken from the END of the queue, on the one
logical core the seven-worker main driver leaves free. Sage 27 (the Asus lane), STEVE_ASUS, 2026-10-04.

WHY. The main driver (validation_runner.py --run, launched 2026-10-03 20:20:43) works through the blocks in the order R, C, D, A, B, E,
E2, S, F and is projected to end Tuesday about 02:00. Blocks S and F are last. If their fleets are already finished when the main
driver reaches them, it skips them (its worker returns at once for a run whose summary exists). That saves about four hours.

WHAT THIS FILE IS AND IS NOT. It is outside the freeze. It changes no frozen file and runs every fleet through the frozen runner's own
functions, unchanged: validation_runner.make_task builds the task exactly as validation_runner.run does (same coordinates, seeds,
bootstrap seed, output folder, label and purpose) and validation_runner.one_v runs it. A fleet's result does not depend on which
process ran it (the stream check's repeat in a separate process was byte-identical). It needs its own authorization file.

THE GUARD AGAINST THE TWO DRIVERS MEETING ON A RUN.
  1  Order. This driver takes block F in reverse design order, then block S in reverse; the main driver goes forward and reaches S
     only after E2, and F only after S.
  2  Stop line. Before starting each fleet this driver counts the finished fleets of the stop block (E). Once every fleet of block E has
     a summary, the main driver is in E2 (72 fleets, about five hours of seven workers) and this driver starts nothing more. Its fleet
     in flight then ends hours before the main driver reaches block S.
  3  It never starts a run whose summary, FAILED record or run folder already exists.
  4  If the main driver did reach a run this driver was still running, the campaign runner refuses an existing run folder: that run
     would be recorded as FAILED by the main driver, never run a second time into the same folder. The stop line exists so that
     this does not happen; it is not relied on.
  5  One auxiliary driver at a time (AUX_LOCK.json, checked by process liveness).

REFUSALS. Not on STEVE_ASUS; freeze not matching; stream check not passed for the frozen design and runner; LAUNCH_AUTHORIZED.json not
valid for the frozen files or not naming blocks F and S; AUX_AUTHORIZED.json missing (it must quote Steve's yes typed in the Asus chat
and carry this file's sha256); another auxiliary driver alive.

Modes (from Codes, dv interpreter, by nohup from Git Bash for the real run):
  --plan        print what would run and the guard's present state; runs nothing.
  --selftest    one five-module TEST fleet into aux_test/ (a copy of the last block-F task with fleet_size 5), plus the guard's refusals:
                a run whose folder exists is not started; with the stop block set to a finished block (C) nothing is started.
  --run         the tail.
The log prints run names, status, seconds and execution checks only, never a response.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONUTF8"] = "1"

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validation_runner as vr  # noqa: E402  (frozen; imported only)

camp, bnd = vr.camp, vr.bnd
AUX_BLOCKS = ("F", "S")            # in this order, each in reverse design order
STOP_BLOCK = "E"
AUX_AUTH = HERE / "AUX_AUTHORIZED.json"
AUX_LOCK = HERE / "AUX_LOCK.json"
QUIET_KEYS = ("run_name", "skipped", "status", "seconds", "mismatches", "market_weather_sha256", "error")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def log(msg: str) -> None:
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg, flush=True)


def block_done(runs: list[dict], block: str) -> tuple[int, int]:
    rb = [r for r in runs if r["block"] == block]
    return sum(1 for r in rb if (HERE / f"runs_{r['arm']}" / f"summary_{r['name']}.json").exists()), len(rb)


def state_of(run_dir: Path, name: str) -> str:
    if (run_dir / f"summary_{name}.json").exists():
        return "finished"
    if (run_dir / f"FAILED_{name}.json").exists():
        return "failed record exists"
    if (run_dir / f"run_{name}").exists():
        return "run folder exists (running elsewhere or left over)"
    return "free"


def checks() -> tuple[dict, list[dict], str]:
    fz = vr.verify_freeze()
    d = json.loads(vr.DESIGN_JSON.read_text(encoding="utf-8"))
    runs = vr.all_runs()
    sc = json.loads(vr.STREAM_JSON.read_text(encoding="utf-8")) if vr.STREAM_JSON.exists() else {}
    if not sc.get("passes") or sc.get("design_sha256") != sha(vr.DESIGN_JSON) or sc.get("runner_sha256") != sha(HERE / "validation_runner.py"):
        raise SystemExit("REFUSING: the stream check has not passed for the frozen design and runner")
    au = json.loads(vr.AUTH_JSON.read_text(encoding="utf-8")) if vr.AUTH_JSON.exists() else {}
    if (not au.get("steve_words_typed_in_the_asus_chat") or not set(AUX_BLOCKS) <= set(au.get("blocks", [])) or au.get("freeze_sha256") != sha(vr.FREEZE_JSON)
            or au.get("scorer_sha256") != sha(vr.SCORER)):
        raise SystemExit("REFUSING: LAUNCH_AUTHORIZED.json is not valid for the frozen files or does not name blocks F and S")
    lab = f"VALIDATION 6100 (design {sha(vr.DESIGN_JSON)[:16]}, freeze {fz['written']})"       # the label validation_runner.run writes
    return d, runs, lab


def tail_tasks(d: dict, runs: list[dict], lab: str, base: dict) -> list[dict]:
    tasks = []
    for blk in AUX_BLOCKS:
        for r in reversed([x for x in runs if x["block"] == blk]):
            t = vr.make_task(r["name"], r["coordinates"], r["arm"], d["fleet_size"], d["simulation_years"], r["random_seed"], r["fleet_seed"], r["bootstrap_seed"],
                             HERE / f"runs_{r['arm']}", base, lab, "sensitivity_validation")
            t["_block"] = blk
            tasks.append(t)
    return tasks


def run_one(task: dict) -> dict:
    res = vr.one_v({k: v for k, v in task.items() if k != "_block"})
    return {k: res[k] for k in QUIET_KEYS if k in res}


def drive(tasks: list[dict], runs: list[dict], stop_block: str, tag: str) -> dict:
    started = finished = failed = skipped = 0
    for t in tasks:
        done, n = block_done(runs, stop_block)
        if done >= n:
            log(f"{tag} STOP LINE: every fleet of block {stop_block} is finished ({done} of {n}); nothing more is started")
            break
        st = state_of(Path(t["out_dir"]), t["run_name"])
        if st != "free":
            skipped += 1
            log(f"{tag} not started: {t['run_name']}: {st}")
            continue
        started += 1
        with Pool(1, maxtasksperchild=1) as pool:
            r = pool.apply(run_one, (t,))
        finished += r.get("status") == "OK"
        failed += r.get("status") == "FAILED"
        log(f"{tag} " + json.dumps(r))
    return {"started": started, "ok": finished, "failed": failed, "not_started_because_present": skipped}


def take_lock() -> None:
    if AUX_LOCK.exists() and camp.pid_alive(int(json.loads(AUX_LOCK.read_text(encoding="utf-8"))["pid"])):
        raise SystemExit("REFUSING: an auxiliary driver is still alive")
    AUX_LOCK.write_text(json.dumps({"pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node()}), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true")
    g.add_argument("--selftest", action="store_true")
    g.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    d, runs, lab = checks()
    base, _ = bnd.load_verified_baseline()
    tasks = tail_tasks(d, runs, lab, base)
    if a.plan:
        done, n = block_done(runs, STOP_BLOCK)
        states: dict = {}
        for t in tasks:
            states.setdefault(state_of(Path(t["out_dir"]), t["run_name"]), []).append(t["run_name"])
        print(json.dumps({"tasks_in_order": len(tasks), "first": tasks[0]["run_name"], "last": tasks[-1]["run_name"], "by_block": {b: sum(1 for t in tasks if t["_block"] == b) for b in AUX_BLOCKS},
                          "states": {k: len(v) for k, v in states.items()}, "stop_block": STOP_BLOCK, "stop_block_done": [done, n], "this_file_sha256": sha(Path(__file__).resolve()),
                          "aux_authorization_present": AUX_AUTH.exists()}, indent=1))
        return 0
    if a.selftest:
        out = HERE / "aux_test"
        out.mkdir(exist_ok=True)
        src = tasks[0]
        t1 = dict(src, run_name="auxtest_" + src["run_name"], out_dir=str(out), label="AUX SELFTEST: TEST VALUES, five modules, not a validation result", purpose="validation_aux_selftest")
        t1["overrides"] = dict(src["overrides"], fleet_size=5)
        t2 = dict(t1, run_name="auxtest_present_folder")
        (out / "run_auxtest_present_folder").mkdir(exist_ok=True)                      # a run folder that already exists: must not be started
        r_run = drive([t2, t1], runs, STOP_BLOCK, "SELFTEST")
        r_stop = drive([dict(t1, run_name="auxtest_never_started")], runs, "C", "SELFTEST")   # block C is finished: the stop line must hold
        rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "this_file_sha256": sha(Path(__file__).resolve()),
               "fleet_ran_ok": r_run["ok"] == 1 and (out / f"summary_{t1['run_name']}.json").exists() and (out / f"env_{t1['run_name']}.json").exists(),
               "existing_folder_not_started": r_run["not_started_because_present"] == 1 and not (out / "summary_auxtest_present_folder.json").exists() and not (out / "FAILED_auxtest_present_folder.json").exists(),
               "stop_line_held": r_stop["started"] == 0 and not (out / "run_auxtest_never_started").exists(),
               "block_C_done": list(block_done(runs, "C")), "results": {"run": r_run, "stop": r_stop}, "source_task": src["run_name"]}
        rep["passes"] = bool(rep["fleet_ran_ok"] and rep["existing_folder_not_started"] and rep["stop_line_held"])
        (HERE / "AUX_SELFTEST.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        log("SELFTEST " + json.dumps({k: rep[k] for k in ("passes", "fleet_ran_ok", "existing_folder_not_started", "stop_line_held")}))
        return 0 if rep["passes"] else 4
    aa = json.loads(AUX_AUTH.read_text(encoding="utf-8")) if AUX_AUTH.exists() else {}
    st = json.loads((HERE / "AUX_SELFTEST.json").read_text(encoding="utf-8")) if (HERE / "AUX_SELFTEST.json").exists() else {}
    me = sha(Path(__file__).resolve())
    if not aa.get("steve_words_typed_in_the_asus_chat") or aa.get("aux_driver_sha256") != me:
        raise SystemExit("REFUSING: AUX_AUTHORIZED.json must quote Steve's yes typed in the Asus chat and carry this file's sha256")
    if not st.get("passes") or st.get("this_file_sha256") != me:
        raise SystemExit("REFUSING: the self-test has not passed for this exact file")
    take_lock()
    log(f"AUX TAIL DRIVER START: {len(tasks)} fleets of blocks {AUX_BLOCKS} in reverse order, one worker, stop line block {STOP_BLOCK}; file {me[:16]}")
    try:
        r = drive(tasks, runs, STOP_BLOCK, "AUX")
    finally:
        AUX_LOCK.unlink(missing_ok=True)
    log("AUX TAIL DRIVER ENDED: " + json.dumps(r))
    return 0 if not r["failed"] else 5


if __name__ == "__main__":
    sys.exit(main())
