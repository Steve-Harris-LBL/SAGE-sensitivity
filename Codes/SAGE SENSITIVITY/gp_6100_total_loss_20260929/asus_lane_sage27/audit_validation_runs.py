# -*- coding: utf-8 -*-
"""Progress audit of the live validation run: COUNTS AND FAILURES ONLY. It reads no response of any validation fleet (the protocol's
scoring is not run before the end and the scorer refuses a partial score). Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

Per block: fleets finished, FAILED files, run folders in flight; overrides that did not reach the model other than the notebook parser's
exact cases (the campaign's own classification); wall time per fleet and a projected end. Writes validation_progress/PROGRESS_<stamp>.json
beside this script and prints one line.

Run from Codes with the dv interpreter:
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/audit_validation_runs.py"
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
V = CAMPAIGN / "validation_20261003"
sys.path.insert(0, str(CAMPAIGN))
import gp_campaign_6100 as camp  # noqa: E402

LAUNCHED = ["R", "C", "D", "A", "B", "E", "E2", "S", "F"]
WORKERS = 7


def main() -> int:
    runs = list(json.loads((V / "VALIDATION_DESIGN.json").read_text(encoding="utf-8"))["runs"])
    for sp in sorted(V.glob("VALIDATION_SUPPLEMENT_*.json")):
        runs += json.loads(sp.read_text(encoding="utf-8"))["runs"]
    runs = [r for r in runs if r["block"] in LAUNCHED]
    by_block: dict = {b: {"planned": 0, "done": 0, "failed": 0, "in_flight": 0} for b in LAUNCHED}
    seconds, real_mismatch, failed_names, not_ok = [], {}, [], []
    for r in runs:
        d = V / f"runs_{r['arm']}"
        b = by_block[r["block"]]
        b["planned"] += 1
        sj = d / f"summary_{r['name']}.json"
        if sj.exists():
            s = json.loads(sj.read_text(encoding="utf-8"))
            b["done"] += 1
            seconds.append(float(s["seconds"]))
            if s.get("status") != "OK":
                not_ok.append(r["name"])
            _, real = camp.classify_mismatches(s["overrides_not_in_effective_parameters"])
            if real:
                real_mismatch[r["name"]] = real
            if not (d / f"env_{r['name']}.json").exists():
                not_ok.append(r["name"] + " (no environment record)")
        elif (d / f"FAILED_{r['name']}.json").exists():
            b["failed"] += 1
            failed_names.append(r["name"])
        elif (d / f"run_{r['name']}").exists():
            b["in_flight"] += 1
    done = sum(b["done"] for b in by_block.values())
    failed = sum(b["failed"] for b in by_block.values())
    planned = len(runs)
    log = (V / "validation_run.log").read_text(encoding="utf-8", errors="replace").splitlines()
    ended = any("VALIDATION RUN ENDED" in ln for ln in log)
    mean_s = sum(seconds) / len(seconds) if seconds else None
    remaining = planned - done - failed
    eta_h = (remaining * mean_s / WORKERS / 3600.0) if mean_s else None
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "planned": planned, "done": done, "failed": failed, "in_flight": sum(b["in_flight"] for b in by_block.values()),
           "by_block": by_block, "failed_runs": failed_names, "summaries_not_ok": not_ok, "overrides_not_reaching_the_model": real_mismatch,
           "seconds_per_fleet_mean": mean_s, "seconds_per_fleet_max": max(seconds) if seconds else None, "projected_hours_remaining_at_seven_workers": eta_h,
           "projected_end": (time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() + eta_h * 3600)) if eta_h is not None else None),
           "log_says_ended": ended, "reproduction_line": next((ln for ln in log if "REPRODUCTION" in ln), None),
           "note": "counts and failures only; no response of any validation fleet is read here"}
    dst = HERE / "validation_progress"
    dst.mkdir(exist_ok=True)
    (dst / f"PROGRESS_{time.strftime('%Y%m%d_%H%M')}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{out['written']} validation: {done} of {planned} done, {failed} failed, {out['in_flight']} in flight; "
          f"mean {mean_s and round(mean_s)} s per fleet; projected end {out['projected_end']}; real override mismatches {len(real_mismatch)}; not ok {len(not_ok)}; ended {ended}")
    print("   by block: " + "; ".join(f"{b} {v['done']}/{v['planned']}" + (f" ({v['failed']} failed)" if v["failed"] else "") for b, v in by_block.items()))
    return 0 if not failed and not real_mismatch and not not_ok else 3


if __name__ == "__main__":
    sys.exit(main())
