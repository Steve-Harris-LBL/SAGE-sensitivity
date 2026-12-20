# -*- coding: utf-8 -*-
"""Build lawrencium/LR_JOBS.json and lawrencium/references/ on STEVE_ASUS, immediately before the upload to Lawrencium.

Written by Sensitivity 16 on DELL-17, 2026-12-15. Reads the Asus's own finished-fleet state at this moment.

check: the three control fleets (limit 21:00, which must reproduce the stored tables) and seven fleets at limit 24 that the Asus has
       already finished, spread evenly over its finished list. Their Asus tables go to references/ so Lawrencium can be compared
       against them before it is allowed to run anything that counts.
main:  every job the Asus has not finished, except the next HOLD in the Asus's own order (it is running or about to run those),
       listed from the END of the Asus's order backward, so the two machines work toward each other and overlap only at the end.
"""
from __future__ import annotations
import hashlib, json, platform, shutil, sys, time
from pathlib import Path

LR = Path(__file__).resolve().parent
PKG = LR.parent
sys.path.insert(0, str(PKG))
import run_open_evening as roe  # noqa: E402

HOLD, N_DUP = 40, 7


def main() -> int:
    d = roe.load_jobs()
    order = d["jobs"]
    notdone = [j for j in order if not roe.done(j)]
    fin = sorted((j for j in order if roe.done(j)), key=lambda j: j["run_name"])
    if len(fin) < N_DUP or not notdone:
        raise SystemExit(f"nothing sensible to split: {len(fin)} finished, {len(notdone)} to do")
    dups = [fin[round(i * (len(fin) - 1) / (N_DUP - 1))] for i in range(N_DUP)]
    refs = LR / "references"
    if refs.exists():
        shutil.rmtree(refs)
    refs.mkdir()
    ref_sha = {}
    for j in d["controls"]:
        src = PKG / "control" / f"fleet_{j['run_name']}.csv"
        if hashlib.sha256(src.read_bytes()).hexdigest() != j["stored_fleet_sha256"]:
            raise SystemExit(f"the Asus control table {src.name} does not equal its stored table, so it cannot be a reference")
    for j in d["controls"] + dups:
        src = PKG / ("control" if j["block"] == "control" else j["out"]) / f"fleet_{j['run_name']}.csv"
        shutil.copy2(src, refs / src.name)
        ref_sha[src.name] = hashlib.sha256(src.read_bytes()).hexdigest()
        s = PKG / ("control" if j["block"] == "control" else j["out"]) / f"summary_{j['run_name']}.json"
        if s.exists():
            shutil.copy2(s, refs / s.name)
    main_list = list(reversed(notdone[HOLD:]))
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "asus_finished_jobs": len(fin), "asus_jobs_not_finished": len(notdone),
           "hold_left_to_asus": HOLD, "check": d["controls"] + dups, "main": main_list, "reference_sha256": ref_sha,
           "main_stored_core_hours": round(sum(j["stored_seconds"] for j in main_list) / 3600, 1), "main_max_stored_seconds": max(j["stored_seconds"] for j in main_list)}
    (LR / "LR_JOBS.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("check", "main", "reference_sha256")} | {"check": len(rep["check"]), "main": len(main_list)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
