# -*- coding: utf-8 -*-
"""Bring returned Lawrencium fleets into the rerun's output folders on STEVE_ASUS, without ever overwriting an Asus file.

Written by Sensitivity 16 on DELL-17, 2026-12-15. Run while the Asus driver keeps running: the driver checks for a finished summary
before it starts each fleet (sens_driver_6100.one returns "skipped" when one exists), so a merged fleet is simply skipped when the
driver reaches it, and no restart is needed.

Refuses unless the returned check set passes acceptance_lr.py. A fleet is merged only if (1) it finished OK on Lawrencium,
(2) the Asus has no summary and no run folder for it, and (3) it is not among the next GUARD unfinished fleets in the Asus's own
order (the driver may be about to start those). Fleets that BOTH machines finished are compared by the same rule as the check set
and reported; any failure there stops the merge before it copies anything. The summary file is copied last, so a fleet is visible
to the driver and the scorers only once all its other files are in place.

Usage: python -B lawrencium/merge_lr.py --returned lawrencium/returned [--go]   (dry run without --go)
"""
from __future__ import annotations
import argparse, json, platform, shutil, sys, time
from pathlib import Path

LR = Path(__file__).resolve().parent
PKG = LR.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(LR))
import run_open_evening as roe  # noqa: E402
from acceptance_lr import compare  # noqa: E402

GUARD = 30


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--returned", required=True)
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()
    ret = Path(a.returned).resolve()
    acc_files = sorted((ret / "lr_out").glob("ACCEPTANCE_*.json"))
    accs = [json.loads(f.read_text(encoding="utf-8")) for f in acc_files]
    if not accs or any(x["verdict"] == "fail" for x in accs):
        raise SystemExit("REFUSING: the returned check set has no passing acceptance (run acceptance_lr.py --root on the returned folder first)")
    L = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))
    order = roe.load_jobs()["jobs"]
    guard = {j["run_name"] for j in [j for j in order if not roe.done(j)][:GUARD]}
    results = {}
    for f in (ret / "lr_out" / "results").glob("main_*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        results[r["run_name"]] = r
    plan, both, skipped = [], {}, {}
    for j in L["main"]:
        run, src, dst = j["run_name"], ret / "lr_out" / j["out"], PKG / j["out"]
        r = results.get(run)
        if not r or r.get("status") != "OK" or not (src / f"summary_{run}.json").exists():
            skipped[run] = "not finished OK on Lawrencium"
            continue
        if (dst / f"summary_{run}.json").exists():
            both[run] = compare(src / f"fleet_{run}.csv", dst / f"fleet_{run}.csv", src / f"summary_{run}.json", dst / f"summary_{run}.json")
            continue
        if (dst / f"run_{run}").exists() or run in guard:
            skipped[run] = "the Asus is running it or about to"
            continue
        plan.append((run, src, dst))
    bad_both = {k: v for k, v in both.items() if v["verdict"] == "fail"}
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "go": a.go, "to_merge": len(plan), "finished_on_both_machines": len(both),
           "both_byte_identical": sum(v["verdict"] == "byte_identical" for v in both.values()), "both_failing_the_rule": bad_both, "skipped": skipped,
           "merged": [p[0] for p in plan] if a.go and not bad_both else []}
    if bad_both:
        rep["refused"] = "a fleet finished on both machines fails the acceptance rule"
    elif a.go:
        for run, src, dst in plan:
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src / f"run_{run}", dst / f"run_{run}")
            for pre, ext in (("env_", "json"), ("fleet_", "csv"), ("schedule_", "npz")):
                shutil.copy2(src / f"{pre}{run}.{ext}", dst / f"{pre}{run}.{ext}")
            shutil.copy2(src / f"summary_{run}.json", dst / f"summary_{run}.json")
    log = LR / f"MERGE_{time.strftime('%Y%m%d_%H%M%S')}{'' if a.go else '_dry'}.json"
    log.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("skipped", "merged")} | {"skipped": len(skipped), "merged": len(rep["merged"]), "log": log.name}, indent=1))
    return 1 if bad_both else 0


if __name__ == "__main__":
    sys.exit(main())
