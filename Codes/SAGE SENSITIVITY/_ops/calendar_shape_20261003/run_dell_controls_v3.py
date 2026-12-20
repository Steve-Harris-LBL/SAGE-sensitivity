"""Authorized bounded control: four five-module fleets, one worker, fresh process.

Uses the existing fleet driver unchanged, through a hashed local snapshot, with
observe-only fingerprints. Never launches the 104-fleet scientific screen.
"""
from __future__ import annotations
import argparse
import ast
import csv
import ctypes
import dataclasses
import gzip
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import traceback

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["PYTHONUTF8"] = "1"
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
OUT = HERE / "dell_controls_v3"
PREVIOUS = HERE / "dell_controls_v2"
DEP = OUT / "dependencies"
PREP = ROOT / "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus"
PROD = ROOT / "SAGE_production_6100kWh_total_loss_20260929"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2, default=str)+"\n", encoding="utf-8")


def prepare():
    if platform.node().upper() != "DELL-17":
        raise RuntimeError("This bounded output is owned by DELL-17")
    OUT.mkdir(exist_ok=True)
    DEP.mkdir(exist_ok=True)
    paths = [PREP/"sens_driver_6100.py", PREP/"binding_6100.py", PROD/"run_revision.py", PROD/"hold_recorder.py", HERE/"calendar_coordinates.py", ROOT/"SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/gp_campaign_6100.py"]
    snapshots = {}
    for p in paths:
        target = DEP/p.name
        if target.exists():
            if digest(target) != digest(p):
                raise RuntimeError("A dependency changed; preserve this control and use a new version")
        else:
            shutil.copy2(p, target)
        snapshots[str(p.relative_to(ROOT))] = {"snapshot": str(target.relative_to(ROOT)), "sha256": digest(p)}
    # A freeze binds the concrete controls, separate from scientific screen freeze.
    design = json.loads((HERE/"DESIGN_DRAFT.json").read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("control_binding", DEP/"binding_6100.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    source, _ = b.load_verified_baseline()
    tasks = []
    for arm in ("static", "evolving"):
        j = next(x for x in design["jobs"] if x["background"] == "reference" and x["arm"] == arm and x["variant"] == "source_shape")
        for mode in ("source", "adapter"):
            o = dict(j["overrides"])
            if mode == "source":
                for key in ("gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2"):
                    o.pop(key)
            o.update(fleet_size=5, hourly_records_kept=0)
            run = "control_"+arm+"_"+mode
            task = {**j, "run_name": run, "overrides": o, "out_dir": str(OUT/run),
                    "purpose": "calendar_adapter_bounded_control", "label": "TEST_ONLY_NO_SCIENTIFIC_SCREEN_RESULT"}
            tasks.append(task)
    freeze = {"machine": platform.node(), "scope": "4 sequential five-module controls only",
              "source_review_sha256": digest(HERE/"MODEL_OWNER_REVIEW.md"),
              "headroom_record_sha256": digest(HERE/"DELL_HEADROOM.json"),
              "controller_sha256": digest(__file__), "source_dependencies": snapshots,
              "bundle_sha256": b.EXPECTED, "tasks": tasks}
    fp = OUT/"CONTROL_FREEZE.json"
    if fp.exists():
        old = json.loads(fp.read_text(encoding="utf-8"))
        if old["tasks"] != tasks or old["source_dependencies"] != snapshots or old["controller_sha256"] != freeze["controller_sha256"]:
            raise RuntimeError("Control freeze differs")
        return old
    write(fp, freeze)
    return freeze


def peak_memory_bytes():
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(name, ctypes.c_size_t) for name in
            ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
    x = Counters()
    x.cb = ctypes.sizeof(x)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    p = ctypes.WinDLL("psapi", use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    p.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(x), x.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return x.PeakWorkingSetSize


def fingerprint_sequence(path, seq):
    h = hashlib.sha256()
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
        for item in seq:
            row = dataclasses.asdict(item) if dataclasses.is_dataclass(item) else item
            line = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)+"\n"
            h.update(line.encode())
            f.write(line)
    return h.hexdigest()


def classify_mismatches(mismatches):
    """Execute the campaign's exact functions, without importing its GP driver."""
    import pandas as pd
    path = DEP / "gp_campaign_6100.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    nodes = [x for x in tree.body if isinstance(x, ast.FunctionDef)
             and x.name in ("notebook_parse", "classify_mismatches")]
    if len(nodes) != 2:
        raise RuntimeError("Campaign parser functions changed")
    scope = {"pd": pd, "math": math}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), scope)
    return scope["classify_mismatches"](mismatches)


def audit_completed(folder, task, freeze):
    """Verify artifacts before accepting a saved control, including on resume."""
    report = json.loads((folder/"CONTROL_RESULT.json").read_text(encoding="utf-8"))
    summary = json.loads((folder/("summary_"+task["run_name"]+".json")).read_text(encoding="utf-8"))
    init = json.loads((folder/("run_"+task["run_name"])/"run_initialization.json").read_text(encoding="utf-8"))
    if report["status"] != "OK" or summary["status"] != "OK":
        raise RuntimeError("Saved control did not complete")
    if summary["overrides"] != task["overrides"]:
        raise RuntimeError("Saved control overrides differ from freeze")
    parser, real = classify_mismatches(summary["overrides_not_in_effective_parameters"])
    if real:
        raise RuntimeError("Saved control has unexplained override mismatch: "+repr(real))
    measured = {"fleet": digest(folder/("fleet_"+task["run_name"]+".csv"))}
    for key in ("environment", "commands", "schedule"):
        with gzip.open(folder/(key+".jsonl.gz"), "rb") as f:
            measured[key] = hashlib.sha256(f.read()).hexdigest()
    if measured != report["fingerprints"]:
        raise RuntimeError("Saved fingerprint does not match artifact")
    if not (report["effective_parameters_sha256"] == summary["effective_parameters_sha256"] == init["effective_parameters_sha256"]):
        raise RuntimeError("Effective parameter records disagree")
    nb = folder/("run_"+task["run_name"])/"SAGE.ipynb"
    if digest(nb) != summary["notebook_sha256"]:
        raise RuntimeError("Executed notebook differs from its summary")
    params = folder/("run_"+task["run_name"])/"sage_params.csv"
    if digest(params) != summary["parameter_file_sha256"]:
        raise RuntimeError("Executed parameter file differs from its summary")
    if summary["bundle_sha256"] != freeze["bundle_sha256"]:
        raise RuntimeError("Executed bundle differs from freeze")
    return report


def import_verified_source(freeze):
    """Reuse only the already-complete source control; never a partial run."""
    task = freeze["tasks"][0]
    old_freeze = json.loads((PREVIOUS/"CONTROL_FREEZE.json").read_text(encoding="utf-8"))
    old_task = old_freeze["tasks"][0]
    for key in ("overrides", "coordinates", "arm", "bootstrap_seed"):
        if old_task[key] != task[key]:
            raise RuntimeError("Prior source control has different "+key)
    for key, info in old_freeze["source_dependencies"].items():
        if freeze["source_dependencies"][key]["sha256"] != info["sha256"]:
            raise RuntimeError("Prior source control used a different dependency")
    source = PREVIOUS/task["run_name"]
    report = audit_completed(source, task, freeze)
    target = Path(task["out_dir"])
    if not target.exists():
        shutil.copytree(source, target)
        write(target/"IMPORTED_FROM_V2.json", {
            "source": str(source), "reason": "Avoid repeating a completed verified control",
            "previous_freeze_sha256": digest(PREVIOUS/"CONTROL_FREEZE.json"),
            "original_result_sha256": digest(source/"CONTROL_RESULT.json"),
            "fingerprints_recomputed": report["fingerprints"]})
    audit_completed(target, task, freeze)


def worker(index):
    freeze = json.loads((OUT/"CONTROL_FREEZE.json").read_text(encoding="utf-8"))
    if digest(__file__) != freeze["controller_sha256"]:
        raise RuntimeError("Control runner changed")
    for info in freeze["source_dependencies"].values():
        if digest(ROOT/info["snapshot"]) != info["sha256"]:
            raise RuntimeError("Dependency snapshot changed")
    task = freeze["tasks"][index]
    folder = Path(task["out_dir"])
    folder.mkdir(exist_ok=False)
    sys.path.insert(0, str(DEP))
    import sens_driver_6100 as driver
    driver.RUNNER, driver.HOLD = DEP/"run_revision.py", DEP/"hold_recorder.py"
    captured = {}
    original_loader = driver.load_module
    def loader(name, path):
        module = original_loader(name, path)
        if name == "run_revision_6100":
            old = module.load_run
            def load_run(*args, **kwargs):
                ns, nb = old(*args, **kwargs)
                captured["ns"] = ns
                return ns, nb
            module.load_run = load_run
        return module
    driver.load_module = loader
    begin = time.monotonic()
    result = driver.one(task)
    if result.get("status") != "OK":
        write(folder/"CONTROL_FAILED.json", result)
        raise RuntimeError("Control fleet failed; preserved in "+str(folder))
    ns = captured["ns"]
    summary = json.loads((folder/("summary_"+task["run_name"]+".json")).read_text())
    assert ns["sage_params"].charge_scheduler == "degradation_aware"
    parser_cases, real_mismatches = classify_mismatches(summary["overrides_not_in_effective_parameters"])
    write(folder/"PARSER_CHECK.json", {"explained_by_exact_notebook_parse": parser_cases,
                                      "unexplained_mismatches": real_mismatches})
    if real_mismatches:
        raise RuntimeError("Unexplained override mismatch: "+repr(real_mismatches))
    fingerprints = {
        "fleet": digest(folder/("fleet_"+task["run_name"]+".csv")),
        "environment": fingerprint_sequence(folder/"environment.jsonl.gz", ns["env_ref"]),
        "commands": fingerprint_sequence(folder/"commands.jsonl.gz", ns["cmd_seq_ref"]),
        "schedule": fingerprint_sequence(folder/"schedule.jsonl.gz", ns["shared_schedule_audit"]),
    }
    report = {"status": "OK", "test_only": True, "machine": platform.node(), "pid": os.getpid(),
              "run_name": task["run_name"], "seconds": time.monotonic()-begin,
              "peak_working_set_bytes": peak_memory_bytes(), "fingerprints": fingerprints,
              "thread_caps": {k: os.environ[k] for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")},
              "effective_parameters_sha256": summary["effective_parameters_sha256"]}
    report["explained_by_exact_notebook_parse"] = parser_cases
    write(folder/"CONTROL_RESULT.json", report)
    print(json.dumps(report), flush=True)


def run():
    freeze = prepare()
    lock = OUT/"CONTROL_LOCK.json"
    # Exclusive creation; a stale lock is investigated, never silently overridden.
    with lock.open("x", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "machine": platform.node(), "started": time.strftime("%Y-%m-%d %H:%M:%S")}, f)
    print("START four sequential five-module controls", time.strftime("%Y-%m-%d %H:%M:%S"), flush=True)
    try:
        # The known-parser case must pass; a genuinely wrong value must fail.
        explained, bad = classify_mismatches({"parser": [0.11087338142096997, 0.1108733814209699], "wrong": [1.25, 1.3]})
        if set(explained) != {"parser"} or set(bad) != {"wrong"}:
            raise RuntimeError("Exact-parser classifier positive/negative control failed")
        import_verified_source(freeze)
        reports = []
        for i, task in enumerate(freeze["tasks"]):
            rp = Path(task["out_dir"])/"CONTROL_RESULT.json"
            if not rp.exists():
                print("START", task["run_name"], flush=True)
                subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(i)], check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            reports.append(audit_completed(Path(task["out_dir"]), task, freeze))
            if i % 2:
                a, b = reports[-2:]
                if a["fingerprints"] != b["fingerprints"] or a["effective_parameters_sha256"] != b["effective_parameters_sha256"]:
                    write(OUT/"CONTROL_COMPARISON_FAILED.json", {"source": a, "adapter": b})
                    raise RuntimeError("Source versus adapter control differs")
                print("PAIR IDENTICAL", task["arm"], flush=True)
        write(OUT/"CONTROL_COMPLETE.json", {"passed": True, "controls": reports,
            "limits": "Five-module controls only. Cross-machine equality and full-screen readiness remain separate gates."})
        print("COMPLETE controls identical", flush=True)
    except BaseException as exc:
        write(OUT/"CONTROL_STOPPED.json", {"error": repr(exc), "machine": platform.node()})
        raise
    finally:
        lock.unlink()


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--prepare", action="store_true")
    a.add_argument("--run", action="store_true")
    a.add_argument("--worker", type=int, choices=range(4))
    args = a.parse_args()
    if args.worker is not None:
        try:
            worker(args.worker)
        except BaseException as exc:
            write(OUT/("WORKER_FAILURE_"+str(args.worker)+".json"), {
                "error": repr(exc), "traceback": traceback.format_exc(), "machine": platform.node()})
            raise
    elif args.run:
        run()
    elif args.prepare:
        prepare()
        print("Prepared isolated bounded controls; none launched")
    else:
        a.error("Choose --prepare or --run")
