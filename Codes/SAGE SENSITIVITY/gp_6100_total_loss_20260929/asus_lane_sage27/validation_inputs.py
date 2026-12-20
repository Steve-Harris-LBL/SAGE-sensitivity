# -*- coding: utf-8 -*-
"""Facts the validation protocol needs, read from the SIMULATOR's records of the first block only (fleet tables and run summaries of the
1,320 fleets) and from the registered fit's rank tables. No emulator prediction at any setting is evaluated or read here.
Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

Writes validation_inputs.json beside this script:
  - wall time per 100-module fleet as the campaign measured it (the 'seconds' of every summary), per arm;
  - the resolution of the recorded service life;
  - per arm, the training settings whose fleet record shows every module operating at 25 years, tabulated by the lowest final state of
    health in the fleet (the reviewer's region is the lowest final SoH at least 0.82), and counts of nearby classes;
  - the registered rank tables for restricted mean life (which inputs are leading and which are weak).

Run from Codes: _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/validation_inputs.py"
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
ARMS = ("static", "evolving")
REGISTERED = CAMPAIGN / "fits" / "first_block_20261003_094347"


def main() -> int:
    d = json.loads((CAMPAIGN / "DESIGN.json").read_text(encoding="utf-8"))
    names = d["coordinate_order"]
    out: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "source": "simulator records of the first block (runs_static, runs_evolving) and the registered rank tables",
                 "coordinate_order": names}
    rows = []
    frac_hours = []
    for p in d["points"]:
        if p["role"] == "tr" and p["index"] >= 600:
            continue
        for arm in ARMS:
            s = json.loads((CAMPAIGN / f"runs_{arm}" / f"summary_{arm}_{p['name']}.json").read_text(encoding="utf-8"))
            f = pd.read_csv(CAMPAIGN / f"runs_{arm}" / f"fleet_{arm}_{p['name']}.csv", float_precision="round_trip")
            if len(frac_hours) < 4000:
                h = f.loc[~f.right_censored, "lifespan_years"].to_numpy(float) * 8760.0
                frac_hours += list(np.abs(h - np.round(h)))
            rows.append({"arm": arm, "name": p["name"], "role": p["role"], "index": p["index"], "seconds": float(s["seconds"]),
                         "frac_op": float(s["responses"]["frac_operating_at_horizon"]), "rmst": float(s["responses"]["rmst_years"]),
                         "min_final_soh": float(f.final_soh.min()), "max_final_soh": float(f.final_soh.max()),
                         "n_censored": int(f.right_censored.sum()), "min_life": float(f.lifespan_years.min()),
                         "final_elapsed_hours_mod24_all_zero": bool((f.final_elapsed_hours % 24 == 0).all()),
                         **{f"u_{nm}": float(u) for nm, u in zip(names, p["u"])}})
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "validation_inputs_fleets.csv", index=False, float_format="%.17g")
    out["fleets_read"] = int(len(df))
    out["seconds_per_fleet"] = {arm: {"n": int((df.arm == arm).sum()), "mean": float(df[df.arm == arm].seconds.mean()), "median": float(df[df.arm == arm].seconds.median()),
                                      "p05": float(df[df.arm == arm].seconds.quantile(0.05)), "p95": float(df[df.arm == arm].seconds.quantile(0.95)),
                                      "max": float(df[df.arm == arm].seconds.max()), "sum_hours": float(df[df.arm == arm].seconds.sum() / 3600.0)} for arm in ARMS}
    out["seconds_per_fleet"]["both_arms_sum_worker_hours"] = float(df.seconds.sum() / 3600.0)
    out["seconds_per_fleet"]["note"] = "measured with seven workers running together on STEVE_ASUS, pauses for hibernation included where they fell inside a fleet"
    fh = np.asarray(frac_hours, float)
    out["life_resolution"] = {"retired_modules_sampled": int(len(fh)), "largest_distance_of_life_in_hours_from_a_whole_hour": float(fh.max()) if len(fh) else None,
                              "share_of_fleets_with_every_final_elapsed_hours_a_multiple_of_24": float(df.final_elapsed_hours_mod24_all_zero.mean())}
    tr = df[df.role == "tr"]
    reg = {}
    for arm in ARMS:
        t = tr[tr.arm == arm]
        allop = t[t.frac_op == 1.0]
        reg[arm] = {"training_settings": int(len(t)), "every_module_operating_at_25y": int(len(allop)),
                    "and_min_final_soh_at_least_0.82 (the reviewer's region)": int((allop.min_final_soh >= 0.82).sum()),
                    "and_min_final_soh_0.81_to_0.82": int(((allop.min_final_soh >= 0.81) & (allop.min_final_soh < 0.82)).sum()),
                    "and_min_final_soh_0.805_to_0.81": int(((allop.min_final_soh >= 0.805) & (allop.min_final_soh < 0.81)).sum()),
                    "and_min_final_soh_below_0.805": int((allop.min_final_soh < 0.805).sum()),
                    "frac_op_0.90_to_below_1": int(((t.frac_op >= 0.90) & (t.frac_op < 1.0)).sum()),
                    "frac_op_0.50_to_below_0.90": int(((t.frac_op >= 0.50) & (t.frac_op < 0.90)).sum()),
                    "frac_op_above_0_to_below_0.50": int(((t.frac_op > 0.0) & (t.frac_op < 0.50)).sum()),
                    "frac_op_0 (every module retired)": int((t.frac_op == 0.0).sum()),
                    "min_final_soh_quantiles_when_all_operating": {q: float(allop.min_final_soh.quantile(float(q))) for q in ("0.0", "0.25", "0.5", "0.75", "1.0")} if len(allop) else None}
    out["regions_from_fleet_records"] = reg
    ranks = {}
    summ = json.loads((REGISTERED / "SUMMARY.json").read_text(encoding="utf-8"))
    for arm in ARMS:
        for resp in ("rmst", "frac_op", "logR", "logRPSY"):
            ranks[f"{arm}_{resp}"] = [{"name": q[0], "expected_abs_effect": q[1], "rank": q[2], "rank_interval": q[3]} for q in sorted(summ["ranks"][f"{arm}_{resp}"], key=lambda q: q[2])]
    out["registered_rank_tables"] = ranks
    (HERE / "validation_inputs.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("fleets_read", "seconds_per_fleet", "life_resolution", "regions_from_fleet_records")}, indent=1))
    for k in ("static_rmst", "evolving_rmst"):
        print(k, [(q["rank"], q["name"], round(q["expected_abs_effect"], 3)) for q in ranks[k]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
