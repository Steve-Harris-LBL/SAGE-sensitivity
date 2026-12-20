"""Audit of the executed calendar-shape fleets BEFORE scoring: identities, statuses, hashes, streams and executed ranges only.

Sensitivity 11 (Claude, DELL-17), written 2026-10-03 while the screen ran and before any fleet had finished. It reads no response:
not the 'responses' block of a summary, not a lifespan, revenue, state of health or loss column of a fleet table. It may be run
while the driver is alive (it then reports how many jobs are unattempted) and again after the driver has ended.

For every attempted job: exactly one of a result or a failure record; executed overrides equal the design's; every override that
did not reach the model is explained exactly by the notebook's parser; bundle and notebook identity; the per-run record of what
the calendar update received (planning and actual calls, parsed scalars, scale, ranges) and its checks. For every background and
arm: one environment fingerprint. For every background: one module pairing key across both arms and all variants. The frozen
files and the bundle are rehashed. Writes POST_RUN_AUDIT_<stamp>.json and prints counts.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
CAMPAIGN_PY = ROOT / "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/gp_campaign_6100.py"
GRID_T_K = (273.15, 333.15)
SAFE_SUMMARY_KEYS = ("run_name", "status", "overrides", "overrides_not_in_effective_parameters", "bundle_sha256", "notebook_sha256", "parameter_file_sha256",
                     "effective_parameters_sha256", "pairing_key_id_seed_rack_sha256", "hold", "seconds", "machine", "arm", "label")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p: Path) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def classifier():
    tree = ast.parse(CAMPAIGN_PY.read_text(encoding="utf-8"))
    nodes = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name in ("notebook_parse", "classify_mismatches")]
    scope = {"pd": pd, "math": math}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(CAMPAIGN_PY), "exec"), scope)
    return scope["classify_mismatches"]


def main() -> int:
    classify = classifier()
    design = read(HERE / "DESIGN_V2.json")
    freeze = read(HERE / "EXECUTION_FREEZE.json")
    frozen_now = {k: sha(ROOT / p) for k, p in freeze["paths"].items()}
    changed = sorted(k for k in frozen_now if frozen_now[k] != freeze["sha256"][k])
    runs, problems = {}, []
    counts = {"ok": 0, "failed": 0, "unattempted": 0, "runner_failure_records": len(list(HERE.glob("RUNNER_FAILURE_*.json")))}
    for j in design["jobs"]:
        n, d = j["run_name"], HERE / j["result_directory"]
        sp, fp = d / f"summary_{n}.json", d / f"FAILED_{n}.json"
        if sp.exists() and fp.exists():
            problems.append({"run": n, "problem": "a result and a failure record both exist"})
        if fp.exists():
            counts["failed"] += 1
            runs[n] = {"state": "failed", "error": read(fp).get("error")}
            continue
        if not sp.exists():
            counts["unattempted"] += 1
            continue
        full = read(sp)
        sm = {k: full.get(k) for k in SAFE_SUMMARY_KEYS}            # nothing else of the summary is used
        del full
        rec = {"state": "ok", "block": j["block"], "background": j["background"], "machine": sm["machine"], "seconds": sm["seconds"]}
        bad = []
        if sm["status"] != "OK":
            bad.append("status not OK")
        if sm["overrides"] != j["overrides"]:
            bad.append("executed overrides differ from the design")
        parser, real = classify({k: tuple(v) for k, v in (sm["overrides_not_in_effective_parameters"] or {}).items()})
        rec["parser_cases"] = sorted(parser)
        if real:
            bad.append("override did not reach the model: " + repr(real))
        if sm["bundle_sha256"] != design["bundle_sha256"] or sm["notebook_sha256"] != design["bundle_sha256"]["SAGE.ipynb"]:
            bad.append("bundle or notebook identity differs")
        rec["pairing_key"] = sm["pairing_key_id_seed_rack_sha256"]
        rec["hold"] = sm["hold"]
        ep = d / f"env_{n}.json"
        rec["environment"] = read(ep).get("market_weather_sha256") if ep.exists() else None
        if not rec["environment"]:
            bad.append("environment fingerprint missing")
        cp = d / f"calendar_calls_{n}.json"
        if not cp.exists():
            bad.append("the record of the calendar update's calls is missing")
        else:
            c = read(cp)
            if not c.get("all_checks_hold"):
                bad.append("per-run execution checks failed: " + ", ".join(k for k, v in c["checks"].items() if not v))
            every = [x for m in c["calls"].values() for x in m]
            rec["calls"] = {m: sum(x["calls"] for x in v) for m, v in c["calls"].items()}
            rec["temperature_k"] = [min(x["temperature_k"][0] for x in every), max(x["temperature_k"][1] for x in every)]
            rec["soc"] = [min(x["soc"][0] for x in every), max(x["soc"][1] for x in every)]
            rec["quality"] = [min(x["quality"][0] for x in every), max(x["quality"][1] for x in every)]
            rec["inside_the_checked_grid"] = GRID_T_K[0] <= rec["temperature_k"][0] and rec["temperature_k"][1] <= GRID_T_K[1] and 0.0 <= rec["soc"][0] and rec["soc"][1] <= 1.0
            if not rec["inside_the_checked_grid"]:
                bad.append("exposure outside the checked grid (reported, not clipped)")
        pp = d / f"proc_{n}.json"
        if pp.exists():
            pr = read(pp)
            rec["wall_seconds"], rec["peak_working_set_mb"] = pr.get("wall_seconds"), pr.get("peak_working_set_mb")
        rec["problems"] = bad
        if bad:
            problems.append({"run": n, "problems": bad})
        counts["ok"] += 1
        runs[n] = rec
    ok = {n: r for n, r in runs.items() if r["state"] == "ok"}
    blocks, backgrounds = {}, {}
    for n, r in ok.items():
        blocks.setdefault(r["block"], set()).add(r["environment"])
        backgrounds.setdefault(r["background"], set()).add(r["pairing_key"])
    stream = {b: {"fingerprints": sorted(x for x in v if x), "one": len(v) == 1} for b, v in blocks.items()}
    pairing = {b: {"keys": sorted(v), "one": len(v) == 1} for b, v in backgrounds.items()}
    for b, v in stream.items():
        if not v["one"]:
            problems.append({"block": b, "problem": "more than one environment fingerprint"})
    for b, v in pairing.items():
        if not v["one"]:
            problems.append({"background": b, "problem": "more than one module pairing key"})
    secs = sorted(r["seconds"] for r in ok.values() if r.get("seconds"))
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "reads_no_response": True, "design_sha256": sha(HERE / "DESIGN_V2.json"),
           "counts": counts, "jobs": len(design["jobs"]), "driver_lock_present": (HERE / "RUN_LOCK.json").exists(),
           "frozen_files_changed_since_the_freeze": changed, "environment_by_block": stream, "module_pairing_by_background": pairing,
           "executed_temperature_range_c": [min((r["temperature_k"][0] for r in ok.values() if "temperature_k" in r), default=None), max((r["temperature_k"][1] for r in ok.values() if "temperature_k" in r), default=None)],
           "executed_soc_range": [min((r["soc"][0] for r in ok.values() if "soc" in r), default=None), max((r["soc"][1] for r in ok.values() if "soc" in r), default=None)],
           "executed_quality_range": [min((r["quality"][0] for r in ok.values() if "quality" in r), default=None), max((r["quality"][1] for r in ok.values() if "quality" in r), default=None)],
           "seconds_per_fleet": {"n": len(secs), "min": secs[0] if secs else None, "median": secs[len(secs) // 2] if secs else None, "max": secs[-1] if secs else None},
           "peak_working_set_mb_max": max((r.get("peak_working_set_mb") or 0 for r in ok.values()), default=None),
           "problems": problems, "runs": runs}
    if out["executed_temperature_range_c"][0] is not None:
        out["executed_temperature_range_c"] = [x - 273.15 for x in out["executed_temperature_range_c"]]
    out["complete"] = counts["unattempted"] == 0
    out["passes"] = out["complete"] and not problems and not changed and counts["failed"] == 0 and counts["runner_failure_records"] == 0
    name = f"POST_RUN_AUDIT_{time.strftime('%Y%m%d_%H%M%S')}.json"
    (HERE / name).write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"file": name, "counts": counts, "complete": out["complete"], "passes": out["passes"], "problems": len(problems), "frozen_files_changed": changed,
                      "seconds_per_fleet": out["seconds_per_fleet"], "peak_working_set_mb_max": out["peak_working_set_mb_max"],
                      "executed_temperature_range_c": out["executed_temperature_range_c"], "executed_soc_range": out["executed_soc_range"],
                      "one_environment_per_block": all(v["one"] for v in stream.values()), "one_pairing_key_per_background": all(v["one"] for v in pairing.values())}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
