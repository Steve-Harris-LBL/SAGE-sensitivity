"""Check 2 of PROTOCOL_CHECKS.md: fleet collapse at the calendar-shape screen's cool, warm and mixed settings, both scenarios. One
process per setting (argument --setting), running its six fleets in sequence through the frozen validation runner's make_task and one_v
(the campaign driver unchanged). Backgrounds and seeds verbatim from the screen's DESIGN_V2.json.

Run (from Codes), three times, one per setting:
  PYTHONUTF8=1 nohup _env/dv/Scripts/python.exe -u "<this file>" --setting cool_short_low_scales > "<this folder>/item2_cool.log" 2>&1 &
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAMP = HERE.parents[1]
VAL = CAMP / "validation_20261003"
sys.path.insert(0, str(VAL))
import validation_runner as vr  # noqa: E402  (frozen; imported only)

SCREEN = CAMP.parent / "_ops" / "calendar_shape_20261003" / "v2"
LABEL = "COST-ACCURACY CHECK 2 (fleet collapse at the screen's settings): not a campaign result"
CAMPAIGN_INPUTS = ("container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "sigma_manufacturing_quality", "degradation_price_ratio",
                   "eta_bol", "cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope", "cycle_rate_slope")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--setting", required=True, choices=["cool_short_low_scales", "warm_long_high_scales", "mixed"])
    a = ap.parse_args()
    design = json.loads((SCREEN / "DESIGN_V2.json").read_text(encoding="utf-8"))
    bg = {k: design["backgrounds"][a.setting][k] for k in CAMPAIGN_INPUTS}
    seeds = {j["arm"]: (j["overrides"]["random_seed"], j["overrides"]["fleet_seed"], j["bootstrap_seed"]) for j in design["jobs"] if j["background"] == a.setting and j["variant"] == "source_shape"}
    base, _ = vr.bnd.load_verified_baseline()
    out = HERE / "item2_fleets" / a.setting
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" ITEM2 {a.setting} START: background {json.dumps(bg)} seeds {json.dumps(seeds)}", flush=True)
    results = []
    for arm in ("static", "evolving"):
        rs, fs, boot = seeds[arm]
        for name, n, sig, grad in (("ref100", 100, bg["sigma_manufacturing_quality"], bg["vertical_temp_gradient_C"]), ("collapse100", 100, 0.0, 0.0), ("collapse1", 1, 0.0, 0.0)):
            coords = dict(bg, sigma_manufacturing_quality=sig, vertical_temp_gradient_C=grad)
            t = vr.make_task(f"{name}_{arm}", coords, arm, n, 25, rs, fs, boot, out / f"runs_{arm}", base, LABEL, "cost_accuracy_check2")
            if (Path(t["out_dir"]) / f"summary_{t['run_name']}.json").exists():
                print(time.strftime("%H:%M:%S") + f" {t['run_name']} already has a summary; not rerun", flush=True)
                continue
            r = vr.one_v(t)
            results.append(r)
            print(time.strftime("%H:%M:%S") + " " + json.dumps(r), flush=True)
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" ITEM2 {a.setting} ENDED: " + json.dumps({"ok": sum(1 for r in results if r.get("status") == "OK"), "failed": sum(1 for r in results if r.get("status") == "FAILED")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
