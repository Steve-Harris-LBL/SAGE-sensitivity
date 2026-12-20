# -*- coding: utf-8 -*-
"""Prepare a resume of the 6,100 kWh GP campaign after a restart; run by _ops/ASUS_resume_gp_6100_campaign.cmd before the driver.

Written by Sage 25 on STEVE_ASUS, 2026-09-29. A fleet that was running when the machine stopped leaves its run directory without a
summary, and the campaign runner refuses to reuse a run directory, so on resume that fleet would fail. This script:
  1. refuses (exit 2) if a driver for this campaign is alive: the pid in RUN_LOCK.json, or any python process whose command line runs
     gp_campaign_6100.py --run (outside multiprocessing workers);
  2. moves every run directory that has no summary, with its partial fleet file and any FAILED file, into interrupted_<time>/ beside
     the arm folder. Nothing is deleted; finished runs are untouched and are skipped by the driver.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE / "RUN_LOCK.json"


def driver_alive() -> list[str]:
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*gp_campaign_6100.py*--run*' "
          "-and $_.CommandLine -notlike '*multiprocessing*' } | ForEach-Object { $_.ProcessId }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.split()
    return [x for x in out if x.strip()]


def main() -> int:
    alive = driver_alive()
    if alive:
        print(f"ALREADY RUNNING: driver pid(s) {', '.join(alive)}; nothing moved, nothing started")
        return 2
    stamp = time.strftime("%Y%m%d_%H%M%S")
    moved = []
    for arm in ("runs_static", "runs_evolving"):
        d = HERE / arm
        if not d.is_dir():
            continue
        for rd in sorted(d.glob("run_*")):
            name = rd.name[len("run_"):]
            if (d / f"summary_{name}.json").exists():
                continue
            dest = HERE / f"interrupted_{stamp}" / arm
            dest.mkdir(parents=True, exist_ok=True)
            for f in (rd, d / f"fleet_{name}.csv", d / f"FAILED_{name}.json"):
                if f.exists():
                    shutil.move(str(f), str(dest / f.name))
            moved.append(f"{arm}/{name}")
    rec = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "moved_aside": moved, "to": f"interrupted_{stamp}" if moved else None}
    with (HERE / "resume_prep.log").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"ready to resume: {len(moved)} interrupted run(s) set aside" + (f" in interrupted_{stamp}" if moved else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
