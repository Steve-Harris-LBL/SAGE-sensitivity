# -*- coding: utf-8 -*-
"""Supplement 2 to the frozen validation design: block F, fleet replicates of the manufacturing-spread pair (FROM-DELL17-825, item B).
NOTHING IS RUN. Sage 27 (the Asus lane), STEVE_ASUS, 2026-10-03.

Why. Every member of a star shares one fleet_seed, so the slope in sigma_manufacturing_quality measured there is the slope for THAT
fleet's quality draws. Its first-order part is proportional to the fleet's mean draw, which averages to zero over fleets, while the
emulator's latent slope holds only what survives that average. Environment replicates with the same fleet (blocks E, E2) do not
average it. So:
  F  at the first location of each class (L0, L2, L4, the E2 locations), the sigma_manufacturing_quality pair (minus and plus at the
     frozen half-width) at TWO FURTHER FLEET SEEDS, with the location's own random_seed, in both arms: 24 fleets. With block A's pair
     this gives three fleet draws per pair under one environment.
The two fleet seeds per location are the next six values of the frozen design's own run-seed stream (the design used its first 44);
the bootstrap seeds are the next 24 of the stream supplement 1 used (it used 152). Neither file is touched. No model is loaded.

Run from Codes with the dv interpreter:
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/validation_20261003/build_validation_supplement_2.py"
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
sys.path.insert(0, str(CAMPAIGN))
import gp_campaign_6100 as camp  # noqa: E402

bnd, dsd, CODES = camp.bnd, camp.dsd, camp.CODES
DESIGN = HERE / "VALIDATION_DESIGN.json"
SUPP1 = HERE / "VALIDATION_SUPPLEMENT_1.json"
SUPP2 = HERE / "VALIDATION_SUPPLEMENT_2.json"
ARMS = ("static", "evolving")
COORD = "sigma_manufacturing_quality"
N_FLEETS = 2


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    d = json.loads(DESIGN.read_text(encoding="utf-8"))
    s1 = json.loads(SUPP1.read_text(encoding="utf-8"))
    cd = camp.load_design()
    box = json.loads((CODES / cd["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    names = d["coordinate_order"]
    fixed = dict(d["fixed_at_reference"])
    H = d["half_width_unit_cube"]
    j = names.index(COORD)
    base, _ = bnd.load_verified_baseline()
    used_run_seeds = 2 * len(d["A_locations"]) + sum(len(x["further_environment_seeds"]) for x in d["A_locations"]) + 2 * len(d["C_settings"])
    stream = dsd.purpose_seeds(d["seed_label"], d["seed_purposes"]["run_seeds"], used_run_seeds + N_FLEETS * 3)
    frozen = [x for L in d["A_locations"] for x in (L["random_seed"], L["fleet_seed"])] + [e for L in d["A_locations"] for e in L["further_environment_seeds"]] + \
             [x for S in d["C_settings"] for x in (S["random_seed"], S["fleet_seed"])]
    if stream[:used_run_seeds] != frozen:
        raise SystemExit("REFUSING: the run-seed stream does not reproduce the frozen design's seeds")
    new_fleet = stream[used_run_seeds:]
    locs = {x["location"]: x for x in d["A_locations"]}
    f_locations = s1["E2_locations (the first location of each class in the frozen order)"]
    runs: list[dict] = []
    for arm in ARMS:
        for li, L in enumerate(f_locations):
            x = locs[L]
            for k in range(N_FLEETS):
                fs = new_fleet[N_FLEETS * li + k]
                for tag, uu in (("minus", x["u"][j] - H), ("plus", x["u"][j] + H)):
                    u = list(x["u"]); u[j] = uu
                    coords = {nm: camp.unit_to_value(box[nm], float(u[i])) for i, nm in enumerate(names)}
                    coords.update(fixed)
                    runs.append({"name": f"{arm}_F_{L}_fleet{k + 1}_{COORD}_{tag}", "block": "F", "arm": arm, "group": f"{arm}_F_{L}_fleet{k + 1}", "role": tag, "coordinate": COORD,
                                 "u": [float(camp.value_to_unit(box[nm], coords[nm])) for nm in names], "coordinates": coords, "random_seed": int(x["random_seed"]),
                                 "fleet_seed": int(fs), "bootstrap_seed": None, "half_width": H, "location_group": f"{arm}_A_{L}"})
    n1 = len(s1["runs"])
    boots = dsd.purpose_seeds(d["seed_label"], s1["bootstrap_seed_purpose"], n1 + len(runs))
    if boots[:n1] != [r["bootstrap_seed"] for r in s1["runs"]]:
        raise SystemExit("REFUSING: the bootstrap stream does not reproduce supplement 1's seeds")
    for r, b in zip(runs, boots[n1:]):
        r["bootstrap_seed"] = int(b)

    gates: dict = {}
    earlier_names = [r["name"] for r in d["runs"]] + [r["name"] for r in s1["runs"]]
    gates["run_names_distinct_with_the_design_and_supplement_1"] = len(set(earlier_names + [r["name"] for r in runs])) == len(earlier_names) + len(runs)
    ok_map, min_margin = True, float("inf")
    for r in runs:
        try:
            _, rep = bnd.map_settings(r["coordinates"], base, r["arm"], allow_proposed=True)
            min_margin = min(min_margin, rep["discharge_energy_screen"]["margin_kwh"])
            ok_map &= bool(rep["discharge_energy_screen"]["passes"])
        except Exception:  # noqa: BLE001
            ok_map = False
    gates["every_run_maps_and_passes_the_static_discharge_screen"] = ok_map
    gates["min_screen_margin_kwh"] = min_margin
    earlier_seeds = {r[k] for r in d["runs"] + s1["runs"] for k in ("random_seed", "fleet_seed", "bootstrap_seed")}
    old = {k: v for k, v in dsd.earlier_seeds().items() if Path(k).parts[:2] != (CAMPAIGN.name, HERE.name)}
    new = list(new_fleet) + list(boots[n1:])
    gates["new_seeds_distinct_and_new"] = len(set(new)) == len(new) and not (set(new) & earlier_seeds) and not any(set(new) & s for s in old.values())
    gates["same_settings_as_block_A_pairs (only the fleet seed differs)"] = all(
        any(q["block"] == "A" and q["arm"] == r["arm"] and q["coordinate"] == COORD and q["role"] == r["role"] and q["group"] == r["location_group"]
            and np.allclose(q["u"], r["u"], atol=1e-12) and q["random_seed"] == r["random_seed"] and q["fleet_seed"] != r["fleet_seed"] for q in d["runs"]) for r in runs)
    keys = [k for k in gates if k != "min_screen_margin_kwh"]
    gates["passes"] = all(gates[k] for k in keys)
    supp = {"status": "FROZEN" if gates["passes"] else "REFUSED", "supplement": 2, "written_by": "Sage 27 (Asus lane), STEVE_ASUS", "request": "FROM-DELL17-825 item B (the reviewer)",
            "frozen_design_sha256": sha(DESIGN), "supplement_1_sha256": sha(SUPP1), "F_locations": f_locations, "F_input": COORD, "half_width": H,
            "new_fleet_seeds (two per location, the same in both arms)": {L: new_fleet[N_FLEETS * i: N_FLEETS * (i + 1)] for i, L in enumerate(f_locations)},
            "gates": gates, "run_counts": {"F": {arm: sum(1 for r in runs if r["arm"] == arm) for arm in ARMS}}, "runs_F": len(runs), "runs": runs}
    if SUPP2.exists():
        if json.loads(SUPP2.read_text(encoding="utf-8")) != json.loads(json.dumps(supp)):
            raise SystemExit("REFUSING: a different supplement 2 is already written here")
        print("supplement 2 re-derived and identical; sha256 " + sha(SUPP2)[:16])
        return 0
    if not gates["passes"]:
        print(json.dumps(gates, indent=1, default=str))
        raise SystemExit("REFUSING: a gate failed; nothing written")
    SUPP2.write_text(json.dumps(supp, indent=1), encoding="utf-8")
    print(json.dumps({"status": supp["status"], "run_counts": supp["run_counts"], "F_locations": f_locations, "gates": gates, "sha256": sha(SUPP2)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
