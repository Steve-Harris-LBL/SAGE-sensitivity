# -*- coding: utf-8 -*-
"""DELL-17 execution layer of the calendar-shape screen, version 2. Sensitivity 11 (Claude, DELL-17), 2026-10-03.

Every fleet runs through the campaign driver's one() unchanged, reached through the frozen validation runner's observe-only
environment recorder (validation_runner.one_v), exactly as the Asus's calendar_screen_runner.py does. Two things are added here:
an observe-only recorder of the calendar update (which scalars each call received, in planning and in actual module days, and
the range of temperature, state of charge and quality it was called with), and a supervisor that runs each fleet in a fresh
process. The supervisor uses no multiprocessing pool: it starts each fleet the way the controls of this evening were started on
this machine (a child interpreter, no window, output to a file), which is the launch path already proven here.

Modes (from Codes, dv interpreter):
  --verify-design     Re-derive every job's overrides from its coordinates by the three maps and require equality; seeds, blocks,
                      yardstick jobs and source-shape scalars checked. Writes DESIGN_VERIFY_DELL_<design sha16>.json. Runs nothing.
  --pool-test [--workers 3]
                      Three five-module TEST fleets through the same supervisor and child path as the screen, with a planted
                      interrupted folder. Passes only if the fleets equal, byte for byte, fleets produced by two other runners
                      (the DELL controls and the Asus's non-unit control). Writes POOL_TEST.json.
  --write-freeze      Writes EXECUTION_FREEZE.json once every piece of evidence is on file and passing. Never overwrites.
  --run [--workers 3] The screen. Refuses unless the freeze matches every frozen file, the evidence passes for this runner,
                      LAUNCH_AUTHORIZED.json quotes Steve's words typed in the DELL-17 chat and carries the freeze's hash, the
                      machine is DELL-17 and no other driver holds the folder. Its log holds run names, status, seconds and
                      failures only, never a response.
  --one RUN / --one-test NAME   A single fleet in this process (started by the supervisor).
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

THIS = Path(__file__).resolve()
HERE = THIS.parent
CAL = HERE.parent
SENS = CAL.parent.parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
CAMPAIGN = SENS / "gp_6100_total_loss_20260929"
VAL = CAMPAIGN / "validation_20261003"
PREP = SENS / "sens_prep_6100_20260929_asus"
PROD = ROOT / "SAGE_production_6100kWh_total_loss_20260929"
BUNDLE = PROD / "asus_run2" / "calibration" / "calibrated_baseline"
ASUS = SENS / "calendar_shape_asus_20261003"
DESIGN = HERE / "DESIGN_V2.json"
FREEZE = HERE / "EXECUTION_FREEZE.json"
AUTH = HERE / "LAUNCH_AUTHORIZED.json"
KEEPAWAKE = ROOT / "_ops" / "campaign_keepawake.ps1"
CAL_KEYS = ("gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2")
REFUSAL_EXIT = 77
MACHINE = "DELL-17"
POOL_LABEL = "POOL TEST: TEST VALUES, five modules, not a screen result"
POOL_TESTS = {"t_static_source": "cal_reference_static_source_shape", "t_static_all_high": "cal_reference_static_joint_all_high",
              "t_evolving_source": "cal_reference_evolving_source_shape"}
GRID_T_K = (273.15, 333.15)          # the range STRESS_ENVELOPE_CHECK.json covers
FROZEN = {
    "design": DESIGN, "runner": THIS, "adapter": CAL / "calendar_coordinates.py", "scorer_v1": CAL / "score_screen.py",
    "scorer_v2": HERE / "score_screen_v2.py", "campaign_parser_source": CAMPAIGN / "gp_campaign_6100.py", "protocol": CAL / "PROTOCOL.md",
    "addendum": HERE / "PROTOCOL_V2_ADDENDUM.md", "validation_runner": VAL / "validation_runner.py", "driver": PREP / "sens_driver_6100.py",
    "binding": PREP / "binding_6100.py", "design_seeds": PREP / "design_seeds.py", "run_revision": PROD / "run_revision.py",
    "hold_recorder": PROD / "hold_recorder.py", "cycling_adapter": SENS / "_ops" / "cycling_scenarios_20260928" / "cycling_coordinates.py",
    "bundle_notebook": BUNDLE / "SAGE.ipynb", "bundle_parameters": BUNDLE / "sage_params.csv",
}
EVIDENCE = {"controls_audit": HERE / "DELL_CONTROLS_AUDIT.json", "stress_envelope_check": HERE / "STRESS_ENVELOPE_CHECK.json",
            "scorer_tests": HERE / "SCORER_V2_TESTS.json", "pool_test": HERE / "POOL_TEST.json"}


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(path: Path, data) -> None:
    Path(path).write_text(json.dumps(data, indent=1, default=str) + "\n", encoding="utf-8")


def read(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rel(p: Path) -> str:
    return str(Path(p).relative_to(ROOT)).replace("\\", "/")


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def refuse(msg: str) -> None:
    print("REFUSING: " + msg, flush=True)
    raise SystemExit(REFUSAL_EXIT)


def pid_alive(pid: int) -> bool:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k32.OpenProcess(0x1000, False, int(pid))          # query only; cannot terminate anything
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
    k32.CloseHandle(h)
    return bool(ok) and code.value == 259


def peak_memory_bytes() -> int:
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
            "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
    x = Counters()
    x.cb = ctypes.sizeof(x)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    p = ctypes.WinDLL("psapi", use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    p.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(x), x.cb):
        return -1
    return int(x.PeakWorkingSetSize)


def frozen_hashes() -> dict:
    return {k: sha(p) for k, p in FROZEN.items()}


def verify_freeze() -> dict:
    if not FREEZE.exists():
        refuse("EXECUTION_FREEZE.json is absent")
    fz = read(FREEZE)
    cur = frozen_hashes()
    changed = sorted(k for k in cur if fz.get("sha256", {}).get(k) != cur[k])
    if changed:
        refuse("files differ from the execution freeze: " + ", ".join(changed))
    return fz


def load_design() -> dict:
    d = read(DESIGN)
    if not d.get("launch_ready"):
        refuse("the design does not say it is ready to launch")
    return d


def asus_verification_passes(design_sha: str) -> bool:
    f = ASUS / f"DESIGN_VERIFY_{design_sha[:16]}.json"
    if not f.exists():
        return False
    try:
        v = read(f)
    except Exception:
        return False
    return bool(v.get("passes")) and v.get("design_sha256") == design_sha


# ---------------------------------------------------------------- one fleet, in this process

def make_task(job: dict, out: Path, n_modules: int | None = None, name: str | None = None, label: str | None = None, purpose: str | None = None) -> dict:
    """The task the Asus's runner builds (calendar_screen_runner.make_task), field for field."""
    o = dict(job["overrides"])
    if n_modules is not None:
        o["fleet_size"] = n_modules
    out.mkdir(parents=True, exist_ok=True)
    return {"run_name": name or job["run_name"], "arm": job["arm"], "coordinates": job["coordinates"], "overrides": o, "mapping_report": job.get("mapping_report"),
            "out_dir": str(out), "bootstrap_seed": int(job["bootstrap_seed"]), "label": label or job.get("label", "calendar-shape screen"),
            "purpose": purpose or job.get("purpose", "calendar_shape_screen"), "keep_env_arrays": False}


def one_recorded(task: dict) -> dict:
    """validation_runner.one_v, plus an observe-only recorder of what the calendar update received. Returns no response."""
    sys.path.insert(0, str(VAL))
    import validation_runner as vr                     # frozen file, imported only
    drv, camp = vr.drv, vr.camp
    run = task["run_name"]
    out_dir = Path(task["out_dir"])
    rec = {"planning": {}, "actual": {}, "outside": {}}
    state = {"mode": "outside"}
    info: dict = {}
    orig_install = drv.install_exposure_recorder

    def install_all(ns: dict, gate: float) -> list:
        out = orig_install(ns, gate)                   # the driver's own recorder first
        day = ns["_sage_run_cycle_day"]
        adv = ns["gasper_calendar_advance"]

        def day_wrapped(*args, **kwargs):
            prev = state["mode"]
            state["mode"] = "planning" if kwargs.get("planning", False) else "actual"
            try:
                return day(*args, **kwargs)
            finally:
                state["mode"] = prev

        def adv_wrapped(loss, hours, temperature_kelvin, soc, sp, quality):
            m = rec[state["mode"]]
            key = (sp.gasper_q2, sp.gasper_q3_b0, sp.gasper_q1_b0, sp.gasper_q1_b1, sp.gasper_q1_b2, sp.calendar_loss_scale)
            e = m.get(key)
            if e is None:
                e = m[key] = [0, temperature_kelvin, temperature_kelvin, soc, soc, quality, quality]
            e[0] += 1
            if temperature_kelvin < e[1]:
                e[1] = temperature_kelvin
            elif temperature_kelvin > e[2]:
                e[2] = temperature_kelvin
            if soc < e[3]:
                e[3] = soc
            elif soc > e[4]:
                e[4] = soc
            if quality < e[5]:
                e[5] = quality
            elif quality > e[6]:
                e[6] = quality
            return adv(loss, hours, temperature_kelvin, soc, sp, quality)

        ns["_sage_run_cycle_day"] = day_wrapped
        ns["gasper_calendar_advance"] = adv_wrapped
        sp = ns["sage_params"]
        rates = []
        for t in (283.15, 293.15, 298.15, 303.15, 313.15):
            for s in (0.1, 0.3, 0.5, 0.7, 0.9):
                a, e = ns["gasper_calendar_rates"](t, s, sp)
                u = ns["gasper_anode_potential"](s, sp)
                a2 = abs(sp.gasper_q1_b0 * math.exp(sp.gasper_q1_b1 * u ** 0.5 / t ** 2 + sp.gasper_q1_b2 * u ** 0.5 / t))
                e2 = abs(sp.gasper_q3_b0 * math.exp(sp.gasper_q3_b1 * u ** (1 / 3) / t ** 4 + sp.gasper_q3_b2 * t ** 3 * u ** 0.25 + sp.gasper_q3_b3 * u ** (1 / 3) / t ** 3 + sp.gasper_q3_b4 * t ** 2 * u ** 0.25))
                rates.append({"T_K": t, "soc": s, "amplitude": float(a), "exponent": float(e), "amplitude_independent": a2, "exponent_independent": e2})
        info.update(rates=rates, parsed_calendar_scalars=[float(getattr(sp, k)) for k in CAL_KEYS], parsed_calendar_loss_scale=float(sp.calendar_loss_scale),
                    charge_scheduler=str(sp.charge_scheduler), price_model=str(sp.price_model))
        return out

    drv.install_exposure_recorder = install_all
    t0 = time.time()
    try:
        res = vr.one_v(task)
    finally:
        drv.install_exposure_recorder = orig_install
    line = {k: res[k] for k in ("run_name", "skipped", "status", "seconds", "mismatches", "market_weather_sha256", "error") if k in res}
    if res.get("status") == "OK" and info:
        calls = {mode: [{"scalars": [float(x) for x in k[:5]], "calendar_loss_scale": float(k[5]), "calls": int(v[0]), "temperature_k": [float(v[1]), float(v[2])],
                         "soc": [float(v[3]), float(v[4])], "quality": [float(v[5]), float(v[6])]} for k, v in d.items()] for mode, d in rec.items()}
        mapped = [float(task["overrides"][k]) for k in CAL_KEYS]
        sm = read(out_dir / f"summary_{run}.json")
        parser, real = camp.classify_mismatches({k: tuple(v) for k, v in sm["overrides_not_in_effective_parameters"].items()})
        want = info["parsed_calendar_scalars"]
        checks = {
            "planning and actual module days both called the calendar update": sum(c["calls"] for c in calls["planning"]) > 0 and sum(c["calls"] for c in calls["actual"]) > 0,
            "every call in every mode received the parsed scalars of this run": all(c["scalars"] == want for m in calls.values() for c in m),
            "the parsed scalars equal the notebook parser's reading of the mapped values exactly": all(camp.notebook_parse(b) == a for a, b in zip(want, mapped)),
            "the calendar-loss scale every call received equals the notebook parser's reading of the design's": all(c["calendar_loss_scale"] == camp.notebook_parse(float(task["overrides"]["calendar_loss_scale"])) for m in calls.values() for c in m),
            "executed rates equal the independent evaluation on the grid (1e-12)": max(max(abs(x["amplitude"] - x["amplitude_independent"]), abs(x["exponent"] - x["exponent_independent"])) for x in info["rates"]) <= 1e-12,
            "no unexplained override mismatch": not real,
            "the scheduler is degradation-aware": info["charge_scheduler"] == "degradation_aware",
            "every call was inside the checked temperature and state-of-charge grid": all(GRID_T_K[0] <= c["temperature_k"][0] and c["temperature_k"][1] <= GRID_T_K[1] and 0.0 <= c["soc"][0] and c["soc"][1] <= 1.0 for m in calls.values() for c in m),
        }
        write(out_dir / f"calendar_calls_{run}.json", {"run_name": run, "machine": platform.node(), **info, "mapped_calendar_scalars": mapped, "calls": calls,
                                                       "overrides_explained_by_the_exact_parser_rule": sorted(parser), "unexplained_override_mismatches": real,
                                                       "checks": checks, "all_checks_hold": all(checks.values())})
        line.update(execution_checks_hold=all(checks.values()), failed_checks=[k for k, v in checks.items() if not v],
                    planning_calls=sum(c["calls"] for c in calls["planning"]), actual_calls=sum(c["calls"] for c in calls["actual"]))
    write(out_dir / f"proc_{run}.json", {"run_name": run, "machine": platform.node(), "pid": os.getpid(), "status": res.get("status"), "wall_seconds": round(time.time() - t0, 1),
                                         "peak_working_set_mb": round(peak_memory_bytes() / 2 ** 20, 1), "ended": now(), "python": sys.version.split()[0],
                                         "threads": {k: os.environ[k] for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")}})
    return line


def child(run_name: str, test: bool) -> int:
    if platform.node().upper() != MACHINE:
        refuse("this runner runs on DELL-17")
    design = load_design() if not test else read(DESIGN)
    jobs = {j["run_name"]: j for j in design["jobs"]}
    if test:
        if run_name not in POOL_TESTS:
            refuse("unknown pool test name")
        job, out = jobs[POOL_TESTS[run_name]], HERE / "pool_test"
        task = make_task(job, out, 5, name=run_name, label=POOL_LABEL, purpose="calendar_shape_pool_test")
    else:
        verify_freeze()
        if run_name not in jobs:
            refuse("unknown run name")
        job = jobs[run_name]
        if job.get("owner", "").upper() != MACHINE:
            refuse("this job is not owned by DELL-17")
        if job.get("starts_only_after_asus_verification") and not asus_verification_passes(sha(DESIGN)):
            refuse("this job waits for the Asus's verification of the frozen design")
        out = HERE / job["result_directory"]
        task = make_task(job, out)
    if (out / f"summary_{run_name}.json").exists() or (out / f"FAILED_{run_name}.json").exists():
        print(json.dumps({"run_name": run_name, "skipped": True}), flush=True)
        return 0
    if (out / f"run_{run_name}").exists():
        refuse("a run folder without a result exists; the supervisor moves it aside before a fleet starts")
    line = one_recorded(task)
    print(json.dumps(line), flush=True)
    return 0


# ---------------------------------------------------------------- the supervisor

def log(path: Path, text: str) -> None:
    stamp = now() + " " + text
    with open(path, "a", encoding="utf-8") as f:
        f.write(stamp + "\n")
    print(stamp, flush=True)


def supervise(names: list[str], out_of: dict, workers: int, child_flag: str, folder: Path, startable=None) -> dict:
    """Run each named fleet in a fresh child process, at most `workers` at once. One driver per folder."""
    folder.mkdir(parents=True, exist_ok=True)
    lock, beat, logf, stop = folder / "RUN_LOCK.json", folder / "RUN_HEARTBEAT.json", folder / "RUN_LOG.txt", folder / "STOP_REQUESTED"
    (folder / "logs").mkdir(exist_ok=True)
    if lock.exists():
        old = read(lock)
        if pid_alive(int(old["pid"])):
            refuse("a driver is alive for this folder (pid %s)" % old["pid"])
        live = [n for n, c in (read(beat).get("active", {}) if beat.exists() else {}).items() if pid_alive(int(c["pid"]))]
        if live:
            refuse("fleets started by an earlier driver are still running: " + ", ".join(live))
        lock.unlink()
    with lock.open("x", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "machine": platform.node(), "started": now()}, f)
    helper = None
    summary = {"ok": [], "failed": [], "runner_failures": [], "moved_aside": [], "refused": False}
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)       # hold the system awake while this process lives; changes no setting
        if KEEPAWAKE.exists():
            helper = subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(KEEPAWAKE), "-WatchPid", str(os.getpid())],
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            write(folder / "KEEP_AWAKE.json", {"watchPid": os.getpid(), "helperPid": helper.pid, "started": now()})

        def done(n: str) -> bool:
            return (out_of[n] / f"summary_{n}.json").exists() or (out_of[n] / f"FAILED_{n}.json").exists()
        pending = [n for n in names if not done(n)]
        for n in pending:                                               # a folder left by a fleet that was cut off: keep it, out of the way
            rd = out_of[n] / f"run_{n}"
            if rd.exists():
                target = folder / "interrupted" / f"{n}__{time.strftime('%d%H%M%S')}"
                target.parent.mkdir(exist_ok=True)
                shutil.move(str(rd), str(target))
                summary["moved_aside"].append(n)
                log(logf, f"MOVED ASIDE the folder of an interrupted fleet: {n} -> interrupted/{target.name}")
        log(logf, f"START {len(pending)} of {len(names)} fleets to do, {workers} at a time, driver pid {os.getpid()}, {platform.node()}")
        active: dict = {}
        waiting_logged = stop_logged = False
        last_beat = 0.0
        while pending or active:
            if stop.exists() and not stop_logged:
                log(logf, f"STOP REQUESTED: no new fleet starts; {len(active)} running fleets finish")
                stop_logged = True
            while len(active) < workers and pending and not stop_logged and not summary["refused"]:
                i = next((i for i, n in enumerate(pending) if startable is None or startable(n)), None)
                if i is None:
                    if not active and not waiting_logged:
                        log(logf, f"WAITING: {len(pending)} fleets wait for the Asus's verification of the frozen design")
                        waiting_logged = True
                    break
                n = pending.pop(i)
                fh = open(folder / "logs" / f"{n}.log", "a", encoding="utf-8")
                p = subprocess.Popen([sys.executable, str(THIS), child_flag, n], stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT,
                                     cwd=str(ROOT), creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                active[n] = {"proc": p, "fh": fh, "pid": p.pid, "started": now(), "t0": time.time()}
                last_beat = 0.0
                log(logf, f"STARTED {n} pid {p.pid}")
            for n, a in list(active.items()):
                rc = a["proc"].poll()
                if rc is None:
                    continue
                a["fh"].close()
                del active[n]
                last_beat = 0.0
                secs = round(time.time() - a["t0"])
                if (out_of[n] / f"summary_{n}.json").exists():
                    tail = ""
                    try:
                        last = json.loads((folder / "logs" / f"{n}.log").read_text(encoding="utf-8").strip().splitlines()[-1])
                        tail = f" execution_checks_hold={last.get('execution_checks_hold')} mismatches={last.get('mismatches')} env={last.get('market_weather_sha256')}"
                    except Exception:
                        tail = " (child line unreadable)"
                    summary["ok"].append(n)
                    log(logf, f"OK {n} {secs}s{tail}")
                elif (out_of[n] / f"FAILED_{n}.json").exists():
                    summary["failed"].append(n)
                    log(logf, f"FAILED {n} {secs}s (the model raised; the record is kept and the fleet is not retried)")
                elif rc == REFUSAL_EXIT:
                    summary["refused"] = True
                    pending.insert(0, n)
                    log(logf, f"CHILD REFUSED {n}: no further fleet starts; see logs/{n}.log")
                else:
                    summary["runner_failures"].append(n)
                    write(folder / f"RUNNER_FAILURE_{n}.json", {"run_name": n, "exit_code": rc, "seconds": secs, "written": now(),
                                                                 "meaning": "the fleet's process ended without a result and without a failure record; its folder is left in place; not retried by this driver"})
                    log(logf, f"RUNNER FAILURE {n} exit code {rc} after {secs}s (no result, no failure record)")
            if summary["refused"] and not active:
                break
            if stop_logged and not active:
                break
            if time.time() - last_beat > 60:
                write(beat, {"pid": os.getpid(), "machine": platform.node(), "written": now(), "workers": workers, "pending": len(pending),
                             "active": {n: {"pid": a["pid"], "started": a["started"]} for n, a in active.items()},
                             "ok": len(summary["ok"]), "failed": len(summary["failed"]), "runner_failures": len(summary["runner_failures"])})
                last_beat = time.time()
            time.sleep(5 if active else 60)
        summary["left_unstarted"] = list(pending)
        write(beat, {"pid": os.getpid(), "machine": platform.node(), "written": now(), "ended": True, "pending": len(pending), "active": {},
                     "ok": len(summary["ok"]), "failed": len(summary["failed"]), "runner_failures": len(summary["runner_failures"])})
        log(logf, f"ENDED: {len(summary['ok'])} ok, {len(summary['failed'])} failed, {len(summary['runner_failures'])} runner failures, {len(pending)} not started")
    finally:
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        except Exception:
            pass
        if lock.exists():
            lock.unlink()
    return summary


# ---------------------------------------------------------------- checks that run nothing

def verify_design() -> int:
    sys.path.insert(0, str(VAL))
    sys.path.insert(0, str(CAL))
    import validation_runner as vr
    import calendar_coordinates as cc
    camp, bnd, drv = vr.camp, vr.bnd, vr.drv
    d = read(DESIGN)
    base, _ = bnd.load_verified_baseline()
    box = read(CAMPAIGN / "BOX_6100_RULED.json")["coordinates"]
    diffs, by_bg, problems = [], {}, []
    for j in d["jobs"]:
        cal = {k: j["coordinates"][k] for k in cc.NAMES}
        ten = {k: v for k, v in j["coordinates"].items() if k not in cc.NAMES}
        o, rep = bnd.map_settings(ten, base, j["arm"], allow_proposed=True)
        o = {**o, **cc.to_overrides(cal, base)}
        o.update(drv.fixed_settings(100, 25, int(j["overrides"]["random_seed"]), int(j["overrides"]["fleet_seed"])))
        if o != j["overrides"]:
            diffs.append(j["run_name"])
        if rep != j["mapping_report"] or not rep["discharge_energy_screen"]["passes"]:
            problems.append(j["run_name"] + ": mapping report differs or the discharge screen fails")
        by_bg.setdefault(j["background"], set()).add((j["overrides"]["random_seed"], j["overrides"]["fleet_seed"]))
        if j["overrides"]["price_model"] != bnd.ARMS[j["arm"]]:
            problems.append(j["run_name"] + ": price model does not match the arm")
        if "charge_scheduler" in j["overrides"]:
            problems.append(j["run_name"] + ": the job overrides the scheduler")
        for k, v in ten.items():
            spec = box.get(k)
            if spec and "bounds" in spec and not (spec["bounds"][0] <= float(v) <= spec["bounds"][1]):
                problems.append(f"{j['run_name']}: {k}={v} is outside the ruled range")
            if spec and "levels" in spec and v not in spec["levels"]:
                problems.append(f"{j['run_name']}: {k}={v} is not a ruled level")
        for k in cc.NAMES:
            if not (cc.BOUNDS[0] <= float(cal[k]) <= cc.BOUNDS[1]):
                problems.append(f"{j['run_name']}: {k} outside the declared factors")
        if j["variant"] == "source_shape" or j["kind"] == "yardstick":
            if any(j["overrides"][k] != base[k] for k in CAL_KEYS):
                problems.append(j["run_name"] + ": a source-shape job does not carry the source's calendar scalars exactly")
        if j["kind"] == "yardstick":
            c = next(x for x in d["jobs"] if x["block"] == j["block"] and x["variant"] == "source_shape")
            if sorted(k for k in j["overrides"] if j["overrides"][k] != c["overrides"][k]) != ["calendar_loss_scale"]:
                problems.append(j["run_name"] + ": differs from its centre in more than the scale")
            if abs(j["overrides"]["calendar_loss_scale"] / c["overrides"]["calendar_loss_scale"] - j["yardstick_factor"]) > 1e-12:
                problems.append(j["run_name"] + ": the scale's factor is not the declared one")
    seeds = sorted({j["overrides"][k] for j in d["jobs"] for k in ("random_seed", "fleet_seed")} | {j["bootstrap_seed"] for j in d["jobs"]})
    old = camp.dsd.earlier_seeds()
    val: set = set()
    for f in [VAL / "VALIDATION_DESIGN.json"] + sorted(VAL.glob("VALIDATION_SUPPLEMENT_*.json")):
        for r in read(f)["runs"]:
            val |= {int(r["random_seed"]), int(r["fleet_seed"]), int(r["bootstrap_seed"])}
    old["validation_20261003 (design and supplements)"] = val
    hits = {src: sorted(set(seeds) & s) for src, s in old.items() if set(seeds) & s}
    names = [j["run_name"] for j in d["jobs"]]
    blocks: dict = {}
    for j in d["jobs"]:
        blocks.setdefault(j["block"], []).append(j["variant"])
    out = {"design": rel(DESIGN), "design_sha256": sha(DESIGN), "launch_ready": d.get("launch_ready"), "jobs": len(names), "written": now(), "machine": platform.node(),
           "runner_sha256": sha(THIS), "adapter_sha256": sha(CAL / "calendar_coordinates.py"),
           "overrides_equal_the_three_maps_for_every_job": not diffs, "jobs_with_differences": diffs[:10],
           "run_names_distinct": len(set(names)) == len(names), "execution_order_is_the_job_list": d.get("execution_order") == names,
           "one_seed_pair_per_background": {k: len(v) == 1 for k, v in by_bg.items()},
           "seed_collisions_with_earlier_designs": hits, "earlier_sources_compared": len(old),
           "every_job_is_100_modules_25_years_no_hourly_records": all(j["overrides"]["fleet_size"] == 100 and j["overrides"]["simulation_years"] == 25 and j["overrides"]["hourly_records_kept"] == 0 for j in d["jobs"]),
           "eight_blocks_with_thirteen_shape_variants_each": len(blocks) == 8 and all(sum(not v.startswith("amplitude_") for v in vs) == 13 for vs in blocks.values()),
           "yardstick_jobs": sum(j["kind"] == "yardstick" for j in d["jobs"]), "yardstick_jobs_last_in_order": all(j["kind"] == "yardstick" for j in d["jobs"][104:]) and all(j["kind"] == "shape" for j in d["jobs"][:104]),
           "every_job_owned_by_dell_with_a_result_folder": all(j["owner"] == MACHINE and j["result_directory"] == "runs_" + j["arm"] for j in d["jobs"]),
           "other_problems": problems}
    out["passes"] = bool(out["overrides_equal_the_three_maps_for_every_job"] and out["run_names_distinct"] and out["execution_order_is_the_job_list"]
                         and all(out["one_seed_pair_per_background"].values()) and not hits and out["every_job_is_100_modules_25_years_no_hourly_records"]
                         and out["eight_blocks_with_thirteen_shape_variants_each"] and out["yardstick_jobs"] == 12 and out["yardstick_jobs_last_in_order"]
                         and out["every_job_owned_by_dell_with_a_result_folder"] and not problems)
    write(HERE / f"DESIGN_VERIFY_DELL_{out['design_sha256'][:16]}.json", out)
    print(json.dumps({k: v for k, v in out.items()}, indent=1, default=str))
    return 0 if out["passes"] else 3


def pool_test(workers: int) -> int:
    if platform.node().upper() != MACHINE:
        refuse("this runner runs on DELL-17")
    folder = HERE / "pool_test"
    if (HERE / "POOL_TEST.json").exists():
        refuse("POOL_TEST.json exists; a repeat is run in a renamed folder after the old one is kept")
    names = list(POOL_TESTS)
    folder.mkdir(exist_ok=True)
    planted = folder / "run_t_static_source"                            # stands for a fleet cut off by a restart
    if not planted.exists() and not (folder / "summary_t_static_source.json").exists():
        planted.mkdir()
        (planted / "PLANTED_INTERRUPTED_MARKER.txt").write_text("planted before the pool test to exercise the move-aside path\n", encoding="utf-8")
    t0 = time.time()
    s = supervise(names, {n: folder for n in names}, workers, "--one-test", folder)
    wall = round(time.time() - t0)
    sys.path.insert(0, str(VAL))
    import validation_runner as vr
    camp = vr.camp
    S = {n: read(folder / f"summary_{n}.json") for n in names if (folder / f"summary_{n}.json").exists()}
    chk: dict = {"three fleets completed with status OK": len(S) == 3 and all(x.get("status") == "OK" for x in S.values()) and not s["failed"] and not s["runner_failures"]}
    if chk["three fleets completed with status OK"]:
        C = {n: read(folder / f"calendar_calls_{n}.json") for n in names}
        E = {n: read(folder / f"env_{n}.json") for n in names}
        P = {n: read(folder / f"proc_{n}.json") for n in names}
        refs = {"t_static_source": CAL / "dell_controls_v3" / "control_static_adapter" / "fleet_control_static_adapter.csv",
                "t_evolving_source": CAL / "dell_controls_v3" / "control_evolving_adapter" / "fleet_control_evolving_adapter.csv",
                "t_static_all_high": ASUS / "nonunit_control" / "fleet_t_all_high.csv"}
        asus_nc = read(ASUS / "NONUNIT_CONTROL.json")
        asus_env = read(ASUS / "nonunit_control" / "env_t_source.json")
        calls = {n: {m: sum(c["calls"] for c in C[n]["calls"][m]) for m in ("planning", "actual", "outside")} for n in names}
        chk.update({
            "static source fleet equals the DELL control's all-one adapter fleet byte for byte (recorder is observe-only)": sha(folder / "fleet_t_static_source.csv") == sha(refs["t_static_source"]),
            "evolving source fleet equals the DELL control's all-one adapter fleet byte for byte": sha(folder / "fleet_t_evolving_source.csv") == sha(refs["t_evolving_source"]),
            "static all-high fleet equals the Asus's non-unit control fleet byte for byte (cross-machine, non-unit)": sha(folder / "fleet_t_static_all_high.csv") == sha(refs["t_static_all_high"]),
            "static environment fingerprint equals the Asus's": E["t_static_source"]["market_weather_sha256"] == asus_env["market_weather_sha256"] == E["t_static_all_high"]["market_weather_sha256"],
            "the evolving arm's environment differs from the static arm's (prices differ by design)": E["t_evolving_source"]["market_weather_sha256"] != E["t_static_source"]["market_weather_sha256"],
            "every per-run execution check holds": all(C[n]["all_checks_hold"] for n in names),
            "the all-high run's scalars differ from the source run's": C["t_static_all_high"]["parsed_calendar_scalars"] != C["t_static_source"]["parsed_calendar_scalars"],
            "call counts by mode equal the Asus's for the source and all-high runs": calls["t_static_source"] == asus_nc["calls_by_mode"]["t_source"] and calls["t_static_all_high"] == asus_nc["calls_by_mode"]["t_all_high"],
            "no unexplained override mismatch": not any(camp.classify_mismatches({k: tuple(v) for k, v in S[n]["overrides_not_in_effective_parameters"].items()})[1] for n in names),
            "the planted interrupted folder was moved aside whole and the fleet rerun": "t_static_source" in s["moved_aside"] and any((p / "PLANTED_INTERRUPTED_MARKER.txt").exists() for p in (folder / "interrupted").glob("t_static_source__*")),
            "the lock was released and the heartbeat says ended": not (folder / "RUN_LOCK.json").exists() and read(folder / "RUN_HEARTBEAT.json").get("ended") is True,
            "one numerical thread in every child": all(set(P[n]["threads"].values()) == {"1"} for n in names),
        })
        extra = {"calls_by_mode": calls, "seconds_per_fleet": {n: S[n]["seconds"] for n in names}, "peak_working_set_mb": {n: P[n]["peak_working_set_mb"] for n in names},
                 "fleet_sha256": {n: sha(folder / f"fleet_{n}.csv") for n in names},
                 "temperature_range_k": {n: [min(c["temperature_k"][0] for m in C[n]["calls"].values() for c in m), max(c["temperature_k"][1] for m in C[n]["calls"].values() for c in m)] for n in names},
                 "soc_range": {n: [min(c["soc"][0] for m in C[n]["calls"].values() for c in m), max(c["soc"][1] for m in C[n]["calls"].values() for c in m)] for n in names},
                 "quality_range": {n: [min(c["quality"][0] for m in C[n]["calls"].values() for c in m), max(c["quality"][1] for m in C[n]["calls"].values() for c in m)] for n in names}}
    else:
        extra = {"supervisor_summary": s}
    chk = {k: bool(v) for k, v in chk.items()}
    rep = {"written": now(), "machine": platform.node(), "label": POOL_LABEL, "workers": workers, "wall_seconds": wall, "runner_sha256": sha(THIS), "design_sha256": sha(DESIGN),
           "adapter_sha256": sha(CAL / "calendar_coordinates.py"), "checks": chk, "passes": all(chk.values()), **extra}
    write(HERE / "POOL_TEST.json", rep)
    print(json.dumps({"passes": rep["passes"], "failed": [k for k, v in chk.items() if not v], "wall_seconds": wall}, indent=1))
    return 0 if rep["passes"] else 4


def evidence_state() -> dict:
    me, dsha = sha(THIS), sha(DESIGN)
    out = {}
    dv = HERE / f"DESIGN_VERIFY_DELL_{dsha[:16]}.json"
    out["design_verify_dell"] = dv.exists() and read(dv).get("passes") is True and read(dv).get("runner_sha256") == me
    for k, p in EVIDENCE.items():
        ok = p.exists() and (read(p).get("passes") is True or read(p).get("passed") is True)
        if ok and k == "pool_test":
            ok = read(p).get("runner_sha256") == me and read(p).get("design_sha256") == dsha
        if ok and k == "scorer_tests":
            ok = read(p).get("scorer_v2_sha256") == sha(HERE / "score_screen_v2.py")
        out[k] = bool(ok)
    return out


def write_freeze() -> int:
    if FREEZE.exists():
        refuse("EXECUTION_FREEZE.json exists and is never overwritten")
    ev = evidence_state()
    if not all(ev.values()):
        refuse("evidence not on file and passing: " + ", ".join(k for k, v in ev.items() if not v))
    dsha = sha(DESIGN)
    files = {"design_verify_dell": HERE / f"DESIGN_VERIFY_DELL_{dsha[:16]}.json", **EVIDENCE}
    write(FREEZE, {"written": now(), "machine": platform.node(), "written_by": "Sensitivity 11 (Claude), DELL-17",
                   "statement": "No screen fleet had run and no screen result existed when this freeze was written. Nothing named here changes after it; a change needs a new version, written and dated, before the affected fleets start.",
                   "sha256": frozen_hashes(), "paths": {k: rel(p) for k, p in FROZEN.items()},
                   "evidence_sha256": {k: sha(p) for k, p in files.items()}, "evidence_paths": {k: rel(p) for k, p in files.items()},
                   "asus_verification_of_this_design_on_file_at_freeze": asus_verification_passes(dsha),
                   "jobs": len(read(DESIGN)["jobs"]), "yardstick_jobs_wait_for_the_asus_verification": True})
    print(json.dumps({"written": str(FREEZE), "sha256": sha(FREEZE)}))
    return 0


def run(workers: int) -> int:
    if platform.node().upper() != MACHINE:
        refuse("this runner runs on DELL-17")
    design = load_design()
    verify_freeze()
    ev = evidence_state()
    if not all(ev.values()):
        refuse("evidence not on file and passing for this runner and design: " + ", ".join(k for k, v in ev.items() if not v))
    au = read(AUTH) if AUTH.exists() else {}
    if not au.get("steve_words_typed_in_the_dell_chat") or au.get("freeze_sha256") != sha(FREEZE):
        refuse("LAUNCH_AUTHORIZED.json must quote Steve's words typed in the DELL-17 chat and carry this freeze's sha256")
    dsha = sha(DESIGN)
    jobs = {j["run_name"]: j for j in design["jobs"]}
    names = [n for n in design["execution_order"] if jobs[n].get("owner", "").upper() == MACHINE]
    out_of = {n: HERE / jobs[n]["result_directory"] for n in names}

    def startable(n: str) -> bool:
        return not jobs[n].get("starts_only_after_asus_verification") or asus_verification_passes(dsha)
    s = supervise(names, out_of, workers, "--one", HERE, startable)
    return 0 if not (s["failed"] or s["runner_failures"] or s["refused"] or s.get("left_unstarted")) else 5


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-design", action="store_true")
    g.add_argument("--pool-test", action="store_true")
    g.add_argument("--write-freeze", action="store_true")
    g.add_argument("--run", action="store_true")
    g.add_argument("--one")
    g.add_argument("--one-test")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    if a.verify_design:
        return verify_design()
    if a.pool_test:
        return pool_test(a.workers)
    if a.write_freeze:
        return write_freeze()
    if a.run:
        return run(a.workers)
    if a.one:
        return child(a.one, test=False)
    return child(a.one_test, test=True)


if __name__ == "__main__":
    sys.exit(main())
