# -*- coding: utf-8 -*-
"""Supplement 1 to the frozen validation design, after the reviewer's protocol review (FROM-DELL17-824, PROTOCOL_REVIEW.md). NOTHING IS RUN.

Written by Sage 27 (the Asus lane) on STEVE_ASUS, 2026-10-03. The frozen design VALIDATION_DESIGN.json is not touched: this file ADDS
runs at locations and seeds that design already fixed, and chooses nothing new except by the rules written here. Like the design
builder it loads no model and reads no prediction, effect or rank file.

  E2  the three weak inputs that block E leaves out (sigma_manufacturing_quality, cycle_depth_slope, eta_bol): their pairs at the FIRST
      location of each class in the frozen order (L0 retired, L2 transition, L4 operating), at the same two further environment seeds
      block E uses. With block A's pair this gives three environments per pair. Review amendment 1 (the smaller extension, 72 fleets).
  S   step pairs: at the two transition locations (L2, L3), for calendar_loss_scale and eta_bol, minus and plus at half-widths 0.01 and
      0.02, the location's own seeds, beside the 0.05 members of block A. Review amendment 4 (32 fleets).
  G   CONTINGENT, run only for a plateau pair of block D that is NOT exactly zero at half-width 0.05: the same pair at half-width 0.01
      around the same training value with the training run's seeds. Review amendment 3 (at most 48 fleets; none if every pair is zero).

Run from Codes with the dv interpreter:
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/validation_20261003/build_validation_supplement.py"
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
SUPP = HERE / "VALIDATION_SUPPLEMENT_1.json"
ARMS = ("static", "evolving")
E2_COORDS = ["sigma_manufacturing_quality", "cycle_depth_slope", "eta_bol"]
S_COORDS = ["calendar_loss_scale", "eta_bol"]
S_HALF_WIDTHS = [0.01, 0.02]
G_HALF_WIDTH = 0.01
BOOT_PURPOSE = "pilot_bootstrap"        # the one declared purpose the frozen design left unused under its label


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    d = json.loads(DESIGN.read_text(encoding="utf-8"))
    cd = camp.load_design()
    box = json.loads((CODES / cd["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    names = d["coordinate_order"]
    fixed = dict(d["fixed_at_reference"])
    H = d["half_width_unit_cube"]
    base, _ = bnd.load_verified_baseline()
    pts = {p["name"]: p for p in cd["points"]}

    def unit_row(coords: dict) -> list[float]:
        return [float(camp.value_to_unit(box[nm], coords[nm])) for nm in names]

    def coords_from_u(u: list[float]) -> dict:
        c = {nm: camp.unit_to_value(box[nm], float(u[j])) for j, nm in enumerate(names)}
        c.update(fixed)
        return c

    runs: list[dict] = []

    def add(name: str, blk: str, arm: str, group: str, role: str, coordinate: str, coords: dict, rs: int, fs: int, extra: dict) -> None:
        runs.append({"name": f"{arm}_{name}", "block": blk, "arm": arm, "group": f"{arm}_{group}", "role": role, "coordinate": coordinate, "u": unit_row(coords),
                     "coordinates": coords, "random_seed": int(rs), "fleet_seed": int(fs), "bootstrap_seed": None, **extra})

    locs = {x["location"]: x for x in d["A_locations"]}
    first_of_class: dict = {}
    for x in d["A_locations"]:
        first_of_class.setdefault(x["class"], x["location"])
    e2_locations = [first_of_class[c] for c in ("retired", "transition", "operating")]
    s_locations = [x["location"] for x in d["A_locations"] if x["class"] == "transition"]
    for arm in ARMS:
        for L in e2_locations:
            x = locs[L]
            for e, es in enumerate(x["further_environment_seeds"][:2]):
                for nm in E2_COORDS:
                    j = names.index(nm)
                    for tag, uu in (("minus", x["u"][j] - H), ("plus", x["u"][j] + H)):
                        u = list(x["u"]); u[j] = uu
                        add(f"E2_{L}_env{e + 1}_{nm}_{tag}", "E2", arm, f"E_{L}_env{e + 1}", tag, nm, coords_from_u(u), es, x["fleet_seed"], {"half_width": H})
        for L in s_locations:
            x = locs[L]
            for nm in S_COORDS:
                j = names.index(nm)
                for hw in S_HALF_WIDTHS:
                    for tag, uu in (("minus", x["u"][j] - hw), ("plus", x["u"][j] + hw)):
                        u = list(x["u"]); u[j] = uu
                        add(f"S_{L}_{nm}_h{int(round(hw * 100)):02d}_{tag}", "S", arm, f"A_{L}", tag, nm, coords_from_u(u), x["random_seed"], x["fleet_seed"], {"half_width": hw})
        for tr in d["D_selection"][arm]["plateau"]["chosen"]:
            p = pts[tr]
            for w in d["weak_inputs"]:
                ui = float(camp.value_to_unit(box[w], p["coordinates"][w]))
                a = min(max(ui - G_HALF_WIDTH, 0.0), 1.0 - 2 * G_HALF_WIDTH)
                for tag, uu in (("a", a), ("b", a + 2 * G_HALF_WIDTH)):
                    coords = dict(p["coordinates"]); coords[w] = camp.unit_to_value(box[w], uu)
                    add(f"G_plateau_{tr}_{w}_{tag}", "G", arm, f"D_{tr}", tag, w, coords, p["random_seed"], p["fleet_seed"],
                        {"half_width": G_HALF_WIDTH, "region": "plateau", "contingent_on_nonzero_pair": [f"{arm}_D_plateau_{tr}_{w}_a", f"{arm}_D_plateau_{tr}_{w}_b"],
                         "stored_centre_run": f"{arm}_{tr}", "centre_u": ui})
    boots = dsd.purpose_seeds(d["seed_label"], BOOT_PURPOSE, len(runs))
    for r, b in zip(runs, boots):
        r["bootstrap_seed"] = int(b)

    gates: dict = {}
    all_names = [r["name"] for r in d["runs"]] + [r["name"] for r in runs]
    gates["run_names_distinct_with_the_frozen_design"] = len(set(all_names)) == len(all_names)
    fails, screen_fail, min_margin = [], [], float("inf")
    for r in runs:
        try:
            _, rep = bnd.map_settings(r["coordinates"], base, r["arm"], allow_proposed=True)
        except Exception as e:  # noqa: BLE001
            fails.append({"run": r["name"], "error": str(e)[:200]}); continue
        min_margin = min(min_margin, rep["discharge_energy_screen"]["margin_kwh"])
        if not rep["discharge_energy_screen"]["passes"]:
            screen_fail.append(r["name"])
    gates["every_run_maps"] = not fails
    gates["static_discharge_screen_passes_everywhere"] = not screen_fail
    gates["min_screen_margin_kwh"] = min_margin
    frozen_seeds = {r["bootstrap_seed"] for r in d["runs"]} | {r["random_seed"] for r in d["runs"]} | {r["fleet_seed"] for r in d["runs"]}
    old = {k: v for k, v in dsd.earlier_seeds().items() if Path(k).parts[:2] != (CAMPAIGN.name, HERE.name)}
    gates["bootstrap_seeds_distinct_and_new"] = len(set(boots)) == len(boots) and not (set(boots) & frozen_seeds) and not any(set(boots) & s for s in old.values())
    U = np.array([r["u"] for r in runs])
    gates["inside_the_box"] = bool((U >= -1e-12).all() and (U <= 1 + 1e-12).all())
    design_u = {tuple(np.round(r["u"], 12)) for r in d["runs"]}
    gates["no_supplement_setting_repeats_a_frozen_design_setting_with_the_same_seeds"] = not any(
        (tuple(np.round(r["u"], 12)) in design_u) and any(q["random_seed"] == r["random_seed"] and q["arm"] == r["arm"] and np.allclose(q["u"], r["u"], atol=1e-12) for q in d["runs"]) for r in runs)
    keys = [k for k in gates if k != "min_screen_margin_kwh"]
    gates["passes"] = all(gates[k] for k in keys)
    counts = {b: {arm: sum(1 for r in runs if r["block"] == b and r["arm"] == arm) for arm in ARMS} for b in ("E2", "S", "G")}
    supp = {"status": "FROZEN" if gates["passes"] else "REFUSED", "supplement": 1, "written_by": "Sage 27 (Asus lane), STEVE_ASUS", "request": "FROM-DELL17-824 (the reviewer's protocol review)",
            "frozen_design_sha256": sha(DESIGN), "half_width_E2": H, "half_widths_S": S_HALF_WIDTHS, "half_width_G": G_HALF_WIDTH,
            "E2_locations (the first location of each class in the frozen order)": e2_locations, "E2_inputs": E2_COORDS, "S_locations (the transition class)": s_locations, "S_inputs": S_COORDS,
            "G_rule": "contingent: a G pair runs only if its block-D plateau pair at half-width 0.05 is not exactly zero in restricted mean life and share operating",
            "bootstrap_seed_purpose": BOOT_PURPOSE, "gates": gates, "run_counts": counts, "runs_E2_plus_S": sum(1 for r in runs if r["block"] in ("E2", "S")),
            "runs_G_at_most": sum(1 for r in runs if r["block"] == "G"), "runs": runs}
    if SUPP.exists():
        if json.loads(SUPP.read_text(encoding="utf-8")) != json.loads(json.dumps(supp)):
            raise SystemExit("REFUSING: a different supplement is already written here")
        print("supplement re-derived and identical; sha256 " + sha(SUPP)[:16])
        return 0
    if not gates["passes"]:
        print(json.dumps(gates, indent=1, default=str))
        raise SystemExit("REFUSING: a gate failed; nothing written")
    SUPP.write_text(json.dumps(supp, indent=1), encoding="utf-8")
    print(json.dumps({"status": supp["status"], "run_counts": counts, "E2_locations": e2_locations, "S_locations": s_locations, "gates": gates, "sha256": sha(SUPP)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
