"""Ticket 92, candidate 1 (fleet collapse): the computing time saved, and the accuracy lost, when the two inputs that make modules differ
(manufacturing-quality spread and rack-temperature gradient) are set to zero so that one module stands for a fleet.

Sage 27, STEVE_ASUS, 2026-10-05 evening, on Steve's words typed in the Asus chat at about 19:40: "yes, asus finish all calculations
needed for Marcus". Six fleets at the campaign's reference setting, through the frozen validation runner's own functions (make_task,
one_v, which wrap the campaign driver sens_driver_6100.one unchanged), with the reference setting's seeds from the calendar-shape screen
so that the 100-module reference fleet is also a cross-machine reproduction of DELL-17's cal_reference_{arm}_source_shape:

  ref100_{arm}       fleet_size 100, spread 0.02, gradient 5 C   (the campaign's reference setting)
  collapse100_{arm}  fleet_size 100, spread 0,    gradient 0 C   (identical modules; the accuracy cost of the collapse at equal count)
  collapse1_{arm}    fleet_size 1,   spread 0,    gradient 0 C   (one module standing for the fleet; the computing-time measurement)

Predictions, written before any run (scored in the write-up either way):
  P-CA-1  ref100 reproduces DELL-17's reference fleet tables exactly (same bundle, overrides and seeds; the screen's all-one adapter equals the unmodified simulator).
  P-CA-2  in collapse100 every module has the same lifespan, final SoH and revenue (identical trajectories), so the spread is exactly zero.
  P-CA-3  collapse1 runs in less than a tenth of ref100's time on the same machine with the same concurrency.
  P-CA-4  collapse1's single-module service life differs from ref100's restricted mean by less than 1.0 year in each arm.
Two workers, one arm each, so that the three runs of an arm are sequential and their times comparable.

Run (from Codes):  PYTHONUTF8=1 nohup _env/dv/Scripts/python.exe -u "<this file>" > "<this folder>/fleet_collapse.log" 2>&1 &
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
VAL = HERE.parents[1] / "validation_20261003"
sys.path.insert(0, str(VAL))
import validation_runner as vr  # noqa: E402  (frozen; imported only)

REF = {"container_baseline": 25, "num_discharge_hours": 4, "vertical_temp_gradient_C": 5, "calendar_loss_scale": 1, "sigma_manufacturing_quality": 0.02,
       "degradation_price_ratio": 1, "eta_bol": 0.95, "cycle_anchor_ratio": 1.0, "cycle_exponent": 1.12847759334355, "cycle_depth_slope": 1.0, "cycle_rate_slope": 1.0}
SEEDS = {"random_seed": 4205826213, "fleet_seed": 4124219977, "bootstrap_seed": 543350458}   # the calendar-shape screen's reference setting, both arms
LABEL = "COST-ACCURACY EXAMPLE (ticket 92, candidate 1, fleet collapse): not a campaign result"


def main() -> int:
    base, _ = vr.bnd.load_verified_baseline()
    tasks = []
    for arm in ("static", "evolving"):
        out = HERE / f"runs_{arm}"
        for name, n, sig, grad in (("ref100", 100, 0.02, 5), ("collapse100", 100, 0.0, 0.0), ("collapse1", 1, 0.0, 0.0)):
            coords = dict(REF, sigma_manufacturing_quality=sig, vertical_temp_gradient_C=grad)
            tasks.append(vr.make_task(f"{name}_{arm}", coords, arm, n, 25, SEEDS["random_seed"], SEEDS["fleet_seed"], SEEDS["bootstrap_seed"], out, base, LABEL, "cost_accuracy_example"))
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" FLEET COLLAPSE START: {len(tasks)} tasks, two workers", flush=True)
    # two workers: the pool hands the first two tasks to two workers; order the list arm by arm so each worker tends to keep one arm
    order = [t for arm in ("static", "evolving") for t in tasks if t["arm"] == arm]
    res = vr.run_pool(order, 2)
    print(time.strftime("%Y-%m-%d %H:%M:%S") + " FLEET COLLAPSE ENDED: " + json.dumps({"ok": sum(1 for r in res if r.get("status") == "OK"), "failed": sum(1 for r in res if r.get("status") == "FAILED")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
