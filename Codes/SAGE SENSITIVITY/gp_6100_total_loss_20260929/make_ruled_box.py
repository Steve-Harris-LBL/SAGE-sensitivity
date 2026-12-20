# -*- coding: utf-8 -*-
"""Write BOX_6100_RULED.json: the proposed ten-coordinate box with Steve's four rulings of 2026-09-29 about 23:29 applied.

Rulings, given by Steve in the Asus chat (his own e-mail text of 23:29, pasted there) and relayed by DELL-17 as FROM-DELL17-816:
  1. ten coordinates; calendar aging varied only through the overall calendar-loss scale;
  2. the calibrated reference price held fixed and its ratio varied as the sensitivity coordinate (0.5 to 2, log);
  3. the 25-year horizon, with restricted mean life and the share still operating as the lifetime responses;
  4. the proposed cycling ranges adopted: amplitude 0.5 to 2 times, exponent 0.5 to 1.5, depth slope 0.5 to 1.25;
and "Proceed with preflight and launch." The cycling rate slope stays at its source value (FROM-FAST-520 ruling; FROM-DELL17-816).
Every range is copied from PROPOSED_BOX_6100.json and checked against the rulings; nothing is typed from memory.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROPOSED = HERE.parent / "sens_prep_6100_20260929_asus" / "PROPOSED_BOX_6100.json"
OUT = HERE / "BOX_6100_RULED.json"

box = json.loads(PROPOSED.read_text(encoding="utf-8"))
c = box["coordinates"]
expected = {"calendar_loss_scale": ([0.5, 2.0], True), "cycle_anchor_ratio": ([0.5, 2.0], True), "cycle_exponent": ([0.5, 1.5], False),
            "cycle_depth_slope": ([0.5, 1.25], False), "degradation_price_ratio": ([0.5, 2.0], True)}
for k, (b, lg) in expected.items():
    if c[k]["bounds"] != b or bool(c[k]["log"]) != lg:
        raise SystemExit(f"REFUSING: {k} in the proposed box is {c[k]['bounds']} log={c[k]['log']}, the ruling says {b} log={lg}")
if len(c) != 10 or box["fixed_at_reference"]["cycle_rate_slope"]["value"] != 1.0:
    raise SystemExit("REFUSING: the proposed box is not the ten-coordinate box with the rate slope held at 1")
ruling = ("Steve 2026-09-29 about 23:29 (his e-mail text pasted in the Asus chat; relayed by DELL-17 as FROM-DELL17-816): ten coordinates, "
          "calendar only through calendar_loss_scale; fixed calibrated price varied by ratio; 25-year horizon with restricted mean life and share "
          "still operating; cycling ranges adopted; proceed with preflight and launch")
for k in ("cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope"):
    c[k]["ruled"] = True
    c[k]["basis"] = c[k]["basis"].replace("pending adoption by the sensitivity lane", "adopted by Steve's ruling of 2026-09-29 about 23:29 (FROM-DELL17-816)")
c["degradation_price_ratio"]["treatment"] = "held at the calibrated reference price and varied by ratio at every point; never recalibrated per point (Steve's ruling)"
c["degradation_price_ratio"].pop("open", None)
c["calendar_loss_scale"]["basis"] += "; the ONLY calendar direction (Steve's ruling of 23:29: ten coordinates, no calendar shape directions)"
box["fixed_at_reference"]["cycle_rate_slope"]["status"] = "OMITTED: Steve's ruling of FROM-FAST-520 applied on the earlier evidence; kept by FROM-DELL17-816"
box.pop("reserved_not_defined", None)
box.pop("open_choices_for_steve", None)
box.pop("refuse_rule", None)
box.update({"status": "RULED", "ruling": ruling, "simulation_years": 25,
            "responses": "the declared censoring-aware responses of sens_driver_6100.py with per-run sampling variances: restricted mean service life to "
                         "25 years, share operating at 25 years, median and fifth percentile (flagged when not observed), SD, mean revenue, revenue per service year",
            "tolerances_note": "the declared tolerances of the proposal apply only to any later statement that an effect is negligible; they do not enter this campaign",
            "seed_label": "gp_6100_total_loss_campaign_20260929",
            "derived_from": {"file": "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus/PROPOSED_BOX_6100.json",
                             "sha256": hashlib.sha256(PROPOSED.read_bytes()).hexdigest()},
            "proposed_by": box.get("proposed_by"), "ruled_box_written_by": "Sage 25 (Asus lane), STEVE_ASUS"})
OUT.write_text(json.dumps(box, indent=2), encoding="utf-8")
print(json.dumps({"written": OUT.name, "status": box["status"], "coordinates": list(c), "all_ruled": all(v["ruled"] for v in c.values()),
                  "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest()}, indent=1))
