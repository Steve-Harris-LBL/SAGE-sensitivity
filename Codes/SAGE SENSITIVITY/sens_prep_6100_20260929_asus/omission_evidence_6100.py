# -*- coding: utf-8 -*-
"""Gather, from their own files, the earlier sensitivity results that decide which candidates to omit.

Written by Sage 25 (the Asus lane) on STEVE_ASUS, 2026-09-29, for Steve's ruling of about 20:50 that day (FROM-FAST-520):
"Use previously evaluated sensitivities to decide which are most likely to be negligible, and eliminate those."

Nothing is simulated here. Every number is read from the file that produced it, except the one bound in part 5, which is
a calculation on the long-term cycling law alone (a component, not a model output) and is labeled as such. It explains
why the hybrid pilot's measured result for the rate slope carries over to the 6,100 kWh model; it is not a measurement of
that model.

Run from Codes:  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus/omission_evidence_6100.py"
Output:          SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus/OMISSION_EVIDENCE_6100.json
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root (a folder holding _relay and _env) not found above " + str(start))


ROOT = find_root(HERE)
SENS = ROOT / "SAGE" / "SAGE SENSITIVITY"
HYBRID = SENS / "selection_pilot_20260928_asus"
HYBRID_DESIGN = SENS / "_ops" / "selection_pilot_20260928" / "pilot_design.json"
MORRIS = SENS / "morris_ticket76_paired_comparison_20260911"
RUN = ROOT / "SAGE_production_6100kWh_total_loss_20260929" / "asus_run2"
PROPOSED = HERE / "pilot_design_6100_PROPOSED.json"
OUTCOMES = ["L_mean", "L_p5", "L_sd", "R_rel", "C"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def num(x: str) -> float:
    return float(x) if x not in ("", None) else float("nan")


sources: dict[str, str] = {}


def src(p: Path) -> Path:
    sources[str(p.relative_to(ROOT))] = sha(p)
    return p


# 1. Hybrid selection pilot of 2026-09-28 (hybrid model, 7,055 kWh, calendar-only charge, 100 modules, 20-year horizon).
elig = {r["candidate"]: r for r in csv.DictReader(src(HYBRID / "eligibility_table.csv").open(encoding="utf-8"))}
hybrid_eligibility = {c: {"status": r["status"], "n_comparisons": int(r["n_comparisons"]),
                          "max_point_ratio_to_tolerance": num(r["max_point_ratio"]),
                          "max_interval_ratio_to_tolerance": num(r["max_interval_ratio"]),
                          "worst_outcome": r["worst_outcome_by_interval"]} for c, r in elig.items()}
rows = list(csv.DictReader(src(HYBRID / "comparisons.csv").open(encoding="utf-8")))
rate = [r for r in rows if r["candidate"] == "cycle_rate_slope"]
rate_by_outcome = {o: max(num(r[f"{o}_ratio_interval"]) for r in rate) for o in OUTCOMES}
rate_by_background: dict[str, float] = {}
censored_backgrounds: set[str] = set()
for r in rate:
    worst = max(num(r[f"{o}_ratio_interval"]) for o in OUTCOMES)
    rate_by_background[r["background"]] = max(rate_by_background.get(r["background"], 0.0), worst)
    if num(r["C_a"]) == 1.0 and num(r["C_b"]) == 1.0:
        censored_backgrounds.add(r["background"])
hybrid_results = load(src(HYBRID / "stage_a_results.json"))
hybrid_design = load(src(HYBRID_DESIGN))
hybrid_ref_job = next(j for j in hybrid_design["jobs"] if j["variant"] == "reference")
hybrid_backgrounds = {b["name"]: {k: b["coordinates"][k] for k in ("container_baseline", "num_discharge_hours", "cycle_anchor_ratio", "cycle_exponent")}
                      for b in hybrid_design["background_definitions"]}

# 2. Morris screening of ticket 76 (superseded model: legacy calendar and cycling laws), static and evolving arms.
morris = {}
for arm in ("static", "evolving"):
    o = load(src(MORRIS / f"ranking_numbers_{arm}.json"))
    morris[arm] = {resp: {p: v["mu_star"] for p, v in o["mu_star"][resp].items()} for resp in o["mu_star"]}

# 3. The 6,100 kWh reference: accepted calibration iterate and the executed cycling coefficients.
cal_lines = [json.loads(x) for x in src(RUN / "calibrate.log").read_text(encoding="utf-8").splitlines() if x.startswith("{")]
accepted = cal_lines[-1]
snap = load(src(RUN / "fleet_baseline" / "sage_params_snapshot.json"))
coef_keys = ["gasper_a0", "gasper_a1", "gasper_a2", "gasper_beta", "cycle_loss_scale"]
coef_new = {k: snap[k] for k in coef_keys}
coef_hybrid = {k: hybrid_ref_job["production_overrides"][k] for k in coef_keys}

# 4. Break-in and calendar hold in the 6,100 kWh fleets (scored by Sage 24; P-6100-2).
score = load(src(RUN / "scoring_6100" / "scoring_6100_20260929_1846.json"))
breakin_modules = score["predictions"]["P-6100-2"]["modules_with_breakin"]

# 5. Component bound: how far the rate slope can move the long-term cycling stress rate anywhere a module can operate.
#    Long-term cycling rate A(D, C) = a0 + a1 D + a2 exp(D^2 C^3), anchor (D*, C*) = (0.6, 0.2) held fixed by the
#    adapter (cycling_coordinates.py): scaling a2 by s moves A by (s - 1) a2 (exp(D^2 C^3) - exp(D*^2 C*^3)).
#    C is the nominal battery-energy C-rate; with fixed power it cannot exceed about P / (eta * capacity). The bound
#    is taken over D in [0, 1] and C in [0, 0.25], wider than any duty in the proposed box.
proposed = load(src(PROPOSED))
a0, a1, a2, beta = (coef_new[k] for k in ("gasper_a0", "gasper_a1", "gasper_a2", "gasper_beta"))
D_ref, C_ref = 0.6, 0.2
x_ref = math.exp(D_ref ** 2 * C_ref ** 3)
A_ref = a0 + a1 * D_ref + a2 * x_ref
c_cap = 0.25
eta_floor = min(proposed["candidates"]["eta_bol"]["low"] - 0.0333, snap["eta_discharge_eol"])
c_nominal_max = max(snap["P_dis"] / eta_floor, snap["P_ch"]) / snap["capacity_kwh"]
grid = [(i / 400, j / 400 * c_cap) for i in range(401) for j in range(401)]
dev = max(abs(math.exp(d * d * c ** 3) - x_ref) for d, c in grid)
slopes = (proposed["candidates"]["cycle_rate_slope"]["low"], proposed["candidates"]["cycle_rate_slope"]["high"])
bound_rate_change = max(abs(s - 1.0) for s in slopes) * a2 * dev / A_ref

out = {
    "written": dt.datetime.now().isoformat(timespec="seconds"),
    "machine": os.environ.get("COMPUTERNAME", ""),
    "author": "Sage 25 (Asus lane)",
    "ruling": "Steve, about 20:50 on 2026-09-29, Asus chat (FROM-FAST-520): use previously evaluated sensitivities to decide which are most likely to be negligible, and eliminate those",
    "hybrid_pilot": {
        "model": "hybrid (legacy calendar, Gasper long-term cycling), 7,055 kWh, calendar-only charge, 100 modules, 20-year horizon",
        "tolerances": hybrid_results["tolerances"],
        "eligibility": hybrid_eligibility,
        "cycle_rate_slope_max_ratio_by_outcome": rate_by_outcome,
        "cycle_rate_slope_max_ratio_by_background": rate_by_background,
        "backgrounds_with_every_module_in_service_at_horizon": sorted(censored_backgrounds),
        "backgrounds": hybrid_backgrounds,
        "max_share_cycling_throughput_near_signed_rate_zero": hybrid_results["exposure"]["max_share_throughput_near_zero"],
    },
    "morris_ticket76_mu_star": morris,
    "reference_6100": {
        "accepted_iterate": {k: accepted[k] for k in ("input_price", "capacity_fade", "calendar_fade", "cycling_fade", "breakin_fade", "elapsed_simulated_hours")},
        "calendar_share_of_fade": accepted["calendar_fade"] / accepted["capacity_fade"],
        "cycling_share_of_fade": accepted["cycling_fade"] / accepted["capacity_fade"],
        "cycling_coefficients_6100": coef_new,
        "cycling_coefficients_hybrid_pilot_reference": coef_hybrid,
        "cycling_coefficients_identical": coef_new == coef_hybrid,
        "modules_with_breakin_in_production_fleets": breakin_modules,
    },
    "rate_slope_component_bound": {
        "label": "calculation on the long-term cycling law alone; explains the transfer of the measured hybrid result, is not a model output",
        "anchor_depth": D_ref, "anchor_c_rate": C_ref, "anchor_rate_A_ref": A_ref,
        "c_rate_cap_of_bound": c_cap, "nominal_c_rate_max_in_box": c_nominal_max,
        "max_abs_exp_term_deviation_from_anchor": dev,
        "rate_slope_range": list(slopes),
        "max_change_of_cycling_stress_rate_relative_to_anchor_rate": bound_rate_change,
        "first_order_change_of_cycling_loss_relative": beta * bound_rate_change,
    },
    "sources_sha256": sources,
}
target = HERE / "OMISSION_EVIDENCE_6100.json"
target.write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps({"written": str(target.relative_to(ROOT)),
                  "rate_slope_max_interval_ratio": hybrid_eligibility["cycle_rate_slope"]["max_interval_ratio_to_tolerance"],
                  "coefficients_identical": out["reference_6100"]["cycling_coefficients_identical"],
                  "calendar_share": out["reference_6100"]["calendar_share_of_fade"],
                  "nominal_c_rate_max_in_box": c_nominal_max,
                  "bound_rate_change": bound_rate_change,
                  "censored_backgrounds": sorted(censored_backgrounds)}, indent=2))
