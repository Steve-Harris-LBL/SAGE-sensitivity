"""The arithmetic behind section 3 of PROTOCOL_V2_ADDENDUM.md, stored. Constant-condition loss from the notebook's own calendar
functions; no fleet and no model output. First computed inline at about 22:28 on 2026-10-03, before the addendum was written;
this file recomputes the same quantities and writes PREDICTION_BASIS.json. Sensitivity 11 (Claude, DELL-17).
"""
from __future__ import annotations

import json
import math
import platform
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import calendar_coordinates as cc  # noqa: E402
import verify_adapter as va  # noqa: E402

p, ns = va.source_functions()
rates = ns["gasper_calendar_rates"]
ref = SimpleNamespace(**p)
one = dict.fromkeys(cc.NAMES, 1.0)


def loss(sp, tc: float, soc: float, years: float) -> float:
    a, e = rates(tc + 273.15, soc, sp)
    return a * math.tanh((sp.gasper_q2 * 365 * years) ** e / 2)


rows = []
for tc, soc in ((25, 0.5), (20, 0.5), (30, 0.5), (35, 0.5), (25, 0.2), (25, 0.9), (39, 0.9)):
    q1, q3 = rates(tc + 273.15, soc, ref)
    row = {"temperature_c": tc, "soc": soc, "amplitude_q1": q1, "exponent_q3": q3, "loss_at_10_years": loss(ref, tc, soc, 10), "loss_at_25_years": loss(ref, tc, soc, 25),
           "ratio_of_10_year_loss_to_source": {"calendar_loss_scale": {"0.8": 0.8, "1.25": 1.25}}}
    for name in cc.NAMES:
        row["ratio_of_10_year_loss_to_source"][name] = {}
        for r in (0.8, 1.25):
            sp = SimpleNamespace(**{**p, **cc.to_overrides({**one, name: r}, p)})
            row["ratio_of_10_year_loss_to_source"][name][str(r)] = loss(sp, tc, soc, 10) / loss(ref, tc, soc, 10)
    rows.append(row)
out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "label": "arithmetic on the source calendar law at constant conditions; not model output",
       "notebook_sha256": va.PIN, "parameter_sha256": va.PARAM_PIN, "q2_per_day": p["gasper_q2"], "q2_times_365": p["gasper_q2"] * 365,
       "temperature_c_where_the_q1_state_of_charge_response_changes_sign": -p["gasper_q1_b1"] / p["gasper_q1_b2"] - 273.15, "conditions": rows}
(HERE / "PREDICTION_BASIS.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
r = rows[0]["ratio_of_10_year_loss_to_source"]
print(json.dumps({"at 25 C and 50 percent": {k: {a: round(b, 4) for a, b in v.items()} for k, v in r.items()},
                  "sign change temperature C": round(out["temperature_c_where_the_q1_state_of_charge_response_changes_sign"], 3)}, indent=1))
