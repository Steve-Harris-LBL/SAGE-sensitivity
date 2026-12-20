# -*- coding: utf-8 -*-
"""Progress and audit of the 6,100 kWh GP campaign, read-only over its own files; writes PROGRESS.json beside this script.

Written by Sage 25 on STEVE_ASUS, 2026-09-29. For every finished fleet it re-checks what the driver records: overrides reached the model
(exactly, or exactly as the notebook's CSV parser reads the written value; see gp_campaign_6100.classify_mismatches), static and evolving
runs of one point paired by the module identity key, break-in gate days, calendar-hold steps, failures. It also measures throughput from
the log, so the runtime estimate is a measurement, and it scores P-GP6100-1 to 4 of PLAN.md once the first block is complete.
Run from Codes with the dv interpreter; it can run while the campaign runs (it only reads).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gp_campaign_6100 as gc  # noqa: E402

LOG = HERE / "campaign_run.log"
FIRST_BLOCK = 1320


def main() -> int:
    d = gc.load_design()
    launched = None
    done_times: list[dt.datetime] = []
    day = None
    for line in LOG.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) RUN ", line)
        if m and launched is None:
            launched = dt.datetime.fromisoformat(f"{m.group(1)} {m.group(2)}")
            day = launched.date()
        m2 = re.match(r"(\d{2}:\d{2}:\d{2}) \{", line)
        if m2 and launched is not None:
            t = dt.datetime.combine(day, dt.time.fromisoformat(m2.group(1)))
            while done_times and t < done_times[-1] - dt.timedelta(hours=12):
                t += dt.timedelta(days=1)          # the log prints clock times only; carry the date past midnight
            if t < launched:
                t += dt.timedelta(days=1)
            done_times.append(t)
            day = t.date()
    arms: dict = {}
    for arm in gc.ARMS:
        folder = HERE / f"runs_{arm}"
        s = {}
        for f in sorted(folder.glob("summary_*.json")):
            j = json.loads(f.read_text(encoding="utf-8"))
            s[j["run_name"][len(arm) + 1:]] = j
        arms[arm] = {"summaries": s, "failed": sorted(p.name for p in folder.glob("FAILED_*.json")),
                     "in_progress": sorted(p.name[4:] for p in folder.glob("run_*") if not (folder / f"summary_{p.name[4:]}.json").exists())}
    real_mismatch, parser_ulps, breakin, hold_steps, seconds = [], [], [], 0, []
    for arm in gc.ARMS:
        for name, j in arms[arm]["summaries"].items():
            parser, real = gc.classify_mismatches(j["overrides_not_in_effective_parameters"])
            if real:
                real_mismatch.append({"run": j["run_name"], "keys": real})
            parser_ulps += [v["ulps"] for v in parser.values()]
            if j["exposure"].get("days_meeting_breakin_gate", 0) or j.get("modules_with_breakin", 0):
                breakin.append(j["run_name"])
            hold_steps += int(j["hold"]["actual_module_hold_steps"])
            seconds.append(float(j["seconds"]))
    both = sorted(set(arms["static"]["summaries"]) & set(arms["evolving"]["summaries"]))
    unpaired = [n for n in both if arms["static"]["summaries"][n]["pairing_key_id_seed_rack_sha256"] != arms["evolving"]["summaries"][n]["pairing_key_id_seed_rack_sha256"]]
    n_done = sum(len(arms[a]["summaries"]) for a in gc.ARMS)
    n_failed = sum(len(arms[a]["failed"]) for a in gc.ARMS)
    now = dt.datetime.now()
    rate = None
    eta = None
    if launched and done_times:
        hours = (max(done_times) - launched).total_seconds() / 3600.0
        if hours > 0:
            rate = len(done_times) / hours
            remaining = FIRST_BLOCK - n_done - n_failed
            eta = (now + dt.timedelta(hours=remaining / rate)).isoformat(timespec="minutes") if rate > 0 else None
    tr_static = {n: j for n, j in arms["static"]["summaries"].items() if n.startswith("tr_") and int(n[3:]) < 600}
    majority_censored = sum(1 for j in tr_static.values() if j["responses"]["frac_operating_at_horizon"] > 0.5)
    complete = n_done == FIRST_BLOCK
    out = {
        "written": now.isoformat(timespec="seconds"), "design_sha256": gc.sha(gc.DESIGN_JSON)[:16], "launched": launched.isoformat() if launched else None,
        "fleets_done": n_done, "fleets_failed": n_failed, "first_block": FIRST_BLOCK,
        "by_arm": {a: {"done": len(arms[a]["summaries"]), "failed": arms[a]["failed"], "in_progress": arms[a]["in_progress"]} for a in gc.ARMS},
        "fleet_seconds": {"min": min(seconds), "max": max(seconds), "mean": sum(seconds) / len(seconds)} if seconds else None,
        "throughput_fleets_per_hour": rate, "eta_first_block_at_this_rate": eta,
        "rate_caveat": "a rate over the early fleets; fleets whose modules live longer take longer, so the estimate moves as the design fills in",
        "overrides_real_mismatches": real_mismatch, "parser_explained_max_ulps": max(parser_ulps) if parser_ulps else 0.0,
        "pairs_checked": len(both), "pairs_with_different_module_identity": unpaired,
        "runs_with_breakin": breakin, "actual_module_hold_steps_total": hold_steps,
        "static_first_block_training_done": len(tr_static), "static_first_block_training_majority_in_service_at_25y": majority_censored,
        "predictions": None,
    }
    if complete:
        out["predictions"] = {
            "P-GP6100-1": {"statement": "no fleet of the first block fails", "failed": n_failed, "held": n_failed == 0},
            "P-GP6100-2": {"statement": "no module-day meets the break-in gate in any fleet", "runs_with_breakin": len(breakin), "held": not breakin},
            "P-GP6100-3": {"statement": "every static/evolving pair has identical module identities", "pairs": len(both), "unpaired": len(unpaired),
                           "held": len(both) == FIRST_BLOCK // 2 and not unpaired},
            "P-GP6100-4": {"statement": "at least 10 percent of the 600 static first-block training points have a majority in service at 25 years",
                           "count": majority_censored, "share": majority_censored / 600, "held": majority_censored >= 60},
        }
    (HERE / "PROGRESS.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("fleets_done", "fleets_failed", "fleet_seconds", "throughput_fleets_per_hour", "eta_first_block_at_this_rate",
                                          "overrides_real_mismatches", "pairs_checked", "pairs_with_different_module_identity", "runs_with_breakin",
                                          "actual_module_hold_steps_total")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
