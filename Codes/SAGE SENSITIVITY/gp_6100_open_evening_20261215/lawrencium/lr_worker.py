# -*- coding: utf-8 -*-
"""One fleet of the open-evening rerun on a Lawrencium compute node (one SLURM array task).

Written by Sensitivity 16 on DELL-17, 2026-12-15, on Steve's order typed on DELL-17: "Take advantage of both Lawrencium and Asus".
It calls the same function the Asus driver calls, run_open_evening.one_w, on the same job entry from JOBS.json, so the physics,
seeds, overrides and in-run checks are the Asus's. The only difference is where the output goes: everything this machine writes
lands under lr_out/, never in the folders the Asus driver writes, so nothing here can overwrite an Asus fleet.

Usage (from the package folder): python -B lawrencium/lr_worker.py {check|main} INDEX
Exit 0 when the fleet is OK (or already finished), 5 otherwise.
"""
from __future__ import annotations
import json, platform, sys, time
from pathlib import Path

LR = Path(__file__).resolve().parent
PKG = LR.parent
sys.path.insert(0, str(PKG))
import run_open_evening as roe  # noqa: E402


def main() -> int:
    which, idx = sys.argv[1], int(sys.argv[2])
    j = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))[which][idx]
    t = roe.task_of(j)
    out = PKG / "lr_out" / j["out"]
    out.mkdir(parents=True, exist_ok=True)
    t["out_dir"] = str(out)
    t0 = time.time()
    res = roe.one_w(t)
    res.update(lr_set=which, lr_index=idx, machine=platform.node(), python=sys.version.split()[0], wall_seconds=round(time.time() - t0, 1),
               written=time.strftime("%Y-%m-%d %H:%M:%S"))
    rd = PKG / "lr_out" / "results"
    rd.mkdir(parents=True, exist_ok=True)
    (rd / f"{which}_{idx:04d}_{j['run_name']}.json").write_text(json.dumps({k: v for k, v in res.items() if k not in ("rmst", "frac_operating")}, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("rmst", "frac_operating")}), flush=True)
    return 0 if (res.get("status") == "OK" or res.get("skipped")) else 5


if __name__ == "__main__":
    sys.exit(main())
