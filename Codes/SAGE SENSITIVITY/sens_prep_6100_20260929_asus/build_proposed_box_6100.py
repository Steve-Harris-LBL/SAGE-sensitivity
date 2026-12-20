# -*- coding: utf-8 -*-
"""Write the PROPOSED coordinate box for the 6,100 kWh sensitivity campaign after Steve's two design rulings of 2026-09-29.

Written by Sage 25 (the Asus lane) on STEVE_ASUS. Rulings, both in the Asus chat and relayed as FROM-FAST-520 and 521:
  about 20:50: "Use previously evaluated sensitivities to decide which are most likely to be negligible, and eliminate those."
  about 20:48: "I agree" to the ranges of the price ratio, the calendar amplitude and the efficiency on fixed hardware.
The omission applied here is proposed in OMISSION_FROM_PRIOR_EVIDENCE_6100.md: the cycling rate slope is held at its source
value. Ranges and references are copied from the files that hold them, never typed, and checked against the values quoted in
the relay. The box is a proposal to the sensitivity lane: status PROPOSED_NOT_RULED, and any driver must refuse it while a
coordinate reads ruled false or an open choice remains.

Run from Codes:  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus/build_proposed_box_6100.py"
Output:          SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus/PROPOSED_BOX_6100.json
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root (a folder holding _relay and _env) not found above " + str(start))


ROOT = find_root(HERE)
PROPOSED_PILOT = HERE / "pilot_design_6100_PROPOSED.json"
REDO_BOX = ROOT / "SAGE" / "SAGE SENSITIVITY" / "gp_redo_20260928" / "redo_box.json"
BINDING = HERE / "BINDING_6100.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


pilot = load(PROPOSED_PILOT)
redo = load(REDO_BOX)["coordinates"]
binding = load(BINDING)
src_bg = pilot["backgrounds"]["source"]
cand = pilot["candidates"]
ref_params = binding["reference_parameters"]


def expect(value, wanted, what: str):
    if value != wanted:
        raise ValueError(f"{what}: file holds {value!r}, relay and rulings quote {wanted!r}")
    return value


coordinates = {
    "container_baseline": {
        "bounds": expect(redo["container_baseline"]["bounds"], [20.0, 30.0], "container range"),
        "reference": expect(src_bg["container_baseline"], ref_params["container_baseline"], "container reference"),
        "log": False, "ruled": True,
        "basis": "companion Table 1 range (gp_redo_20260928/redo_box.json, ruled); 25 C reference adopted by Steve 2026-09-28"},
    "num_discharge_hours": {
        "levels": expect(redo["num_discharge_hours"]["levels"], [2, 3, 4], "duration levels"),
        "reference": expect(src_bg["num_discharge_hours"], 4, "duration reference"),
        "integer": True, "ruled": True, "basis": "redo_box.json, ruled"},
    "vertical_temp_gradient_C": {
        "bounds": expect(redo["vertical_temp_gradient_C"]["bounds"], [1.0, 9.0], "gradient range"),
        "reference": expect(src_bg["vertical_temp_gradient_C"], ref_params["vertical_temp_gradient_C"], "gradient reference"),
        "log": False, "ruled": True, "basis": "Steve 2026-09-26: the sweep must be from 1 to 9 degrees (ticket 91)"},
    "calendar_loss_scale": {
        "bounds": [0.5, 2.0], "reference": expect(src_bg["calendar_loss_scale"], ref_params["calendar_loss_scale"], "calendar amplitude reference"),
        "log": True, "ruled": True,
        "basis": "Steve 'I agree', about 20:48 2026-09-29 (FROM-FAST-521): half to twice the model's value; the only calendar direction the release can vary"},
    "cycle_anchor_ratio": {
        "bounds": [0.5, 2.0], "reference": expect(src_bg["cycle_anchor_ratio"], 1.0, "cycling amplitude reference"),
        "log": True, "ruled": False,
        "basis": "FROM-DELL17-744 proposal (cycling_scenarios_20260928/RECOMMENDATION.md), pending adoption by the sensitivity lane; mapped by the hash-pinned adapter through binding_6100.py"},
    "cycle_exponent": {
        "bounds": expect([cand["cycle_exponent"]["low"], cand["cycle_exponent"]["high"]], [0.5, 1.5], "cycling exponent range"),
        "reference": expect(cand["cycle_exponent"]["reference"], ref_params["gasper_beta"], "cycling exponent reference"),
        "log": False, "ruled": False, "basis": "FROM-DELL17-744 proposal, pending adoption by the sensitivity lane"},
    "cycle_depth_slope": {
        "bounds": expect([cand["cycle_depth_slope"]["low"], cand["cycle_depth_slope"]["high"]], [0.5, 1.25], "depth slope range"),
        "reference": expect(cand["cycle_depth_slope"]["reference"], 1.0, "depth slope reference"),
        "log": False, "ruled": False, "basis": "FROM-DELL17-744 proposal, pending adoption by the sensitivity lane"},
    "sigma_manufacturing_quality": {
        "bounds": expect(redo["sigma_manufacturing_quality"]["bounds"], [0.0, 0.2], "manufacturing spread range"),
        "reference": expect(cand["sigma_manufacturing_quality"]["reference"], ref_params["sigma_manufacturing_quality"], "manufacturing spread reference"),
        "log": False, "ruled": True,
        "basis": "redo_box.json, ruled; pair modules by id, seed and rack, not by quality factor"},
    "degradation_price_ratio": {
        "bounds": expect([cand["degradation_price_ratio"]["low"], cand["degradation_price_ratio"]["high"]], [0.5, 2.0], "price ratio range"),
        "reference": 1.0,
        "reference_price_usd_per_unit_fade": expect(pilot["reference_bundle"]["price"], ref_params["degradation_price_usd_per_unit_fade"], "reference price"),
        "log": True, "ruled": True,
        "basis": "Steve 'I agree', about 20:48 2026-09-29 (FROM-FAST-521): half to twice the calibrated reference price",
        "open": "whether the price is held at the reference and varied as an operating choice (proposed) or recalibrated at every point: Steve"},
    "eta_bol": {
        "bounds": expect([cand["eta_bol"]["low"], cand["eta_bol"]["high"]], [0.945, 0.97], "efficiency range"),
        "reference": expect(cand["eta_bol"]["reference"], ref_params["eta_charge_bol"], "efficiency reference"),
        "log": False, "ruled": True,
        "basis": "Steve 'I agree', about 20:48 2026-09-29 (FROM-FAST-521): fixed 6,100 kWh hardware, eta_eol = eta_bol - 0.0333, thermal rise rescaled, capacity unchanged (binding_6100.py); the four-hour retirement screen fails below 0.9441"},
}

fixed_at_reference = {
    "cycle_rate_slope": {
        "value": expect(cand["cycle_rate_slope"]["reference"], 1.0, "rate slope reference"),
        "meaning": "the fitted rate coefficient gasper_a2 unchanged; with the other cycling coordinates at reference this reproduces the bundle exactly (BINDING_6100.json)",
        "basis": "Steve about 20:50 2026-09-29 (FROM-FAST-520); evidence in OMISSION_FROM_PRIOR_EVIDENCE_6100.md and OMISSION_EVIDENCE_6100.json",
        "status": "PROPOSED_OMISSION_PENDING_SENSITIVITY_LANE"},
}

out = {
    "status": "PROPOSED_NOT_RULED",
    "written": dt.datetime.now().isoformat(timespec="seconds"),
    "proposed_by": "Asus lane (Sage 25), STEVE_ASUS",
    "reference_bundle": pilot["reference_bundle"],
    "n_swept": len(coordinates),
    "coordinates": coordinates,
    "fixed_at_reference": fixed_at_reference,
    "reserved_not_defined": {
        "calendar_shape_directions": "up to two places if the target of twelve stands; not defined, and the source law couples temperature and state of charge in both its amplitude and its exponent, so a direction must be constructed and checked like the cycling adapter before it can be proposed (Steve's open choice)"},
    "open_choices_for_steve": [
        "degradation price at each point: held at the reference and varied as an operating choice (proposed), or recalibrated",
        "analysis horizon (25 years proposed) and the tolerances",
        "calendar shape directions: how many, and their definitions from the sensitivity lane",
    ],
    "refuse_rule": "a driver must refuse this box while status is not ruled, any coordinate reads ruled false, or any open choice remains",
    "sources_sha256": {str(p.relative_to(ROOT)): sha(p) for p in (PROPOSED_PILOT, REDO_BOX, BINDING)},
}
target = HERE / "PROPOSED_BOX_6100.json"
target.write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps({"written": str(target.relative_to(ROOT)), "n_swept": out["n_swept"],
                  "ruled": [k for k, v in coordinates.items() if v["ruled"]],
                  "not_ruled": [k for k, v in coordinates.items() if not v["ruled"]],
                  "fixed": list(fixed_at_reference)}, indent=2))
