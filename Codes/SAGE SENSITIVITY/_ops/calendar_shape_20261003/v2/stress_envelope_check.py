"""Stress-range and sign checks of every coefficient set in DESIGN_V2.json, with the notebook's own functions. Runs no fleet.

Sensitivity 11 (Claude, DELL-17), 2026-10-03. The model owner's gate: inspect the amplitude, the exponent, the accumulated-loss
update and the derivative signs over the temperature and state-of-charge range of every background, with the actual scale and
quality combinations, and compare any sign reversal with the source before calling it a defect.

For every distinct set of (five calendar scalars, calendar-loss scale) in the design, on a grid of 0 to 60 C by 0 to 100 percent
state of charge:
  - amplitude and exponent positive and finite;
  - the sign of the change of the amplitude with temperature and with state of charge, compared with the source's sign at the
    same point (a difference is recorded, with where);
  - the sign of the change of constant-condition loss at 1, 5, 10 and 25 years with temperature and with state of charge,
    compared with the source's;
  - one-day update: finite, never decreasing, unchanged at zero exposure, and held at and above the scaled amplitude, at quality
    factors spanning the background's spread; any exception the source raises is recorded with its state.
The executed fleets record the range they actually visited (calendar_calls_<run>.json); exposure outside this grid is reported
by the post-run audit. Writes STRESS_ENVELOPE_CHECK.json.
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
CAL = HERE.parent
sys.path.insert(0, str(CAL))
import verify_adapter as va  # noqa: E402  (version 1's extraction of the notebook's four calendar functions, hash-pinned)

CAL_KEYS = ("gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2")
T_C = [0.0 + 2.5 * i for i in range(25)]                 # 0 to 60 C
SOC = [i / 20 for i in range(21)]                        # 0 to 1
YEARS = (1, 5, 10, 25)
Z = (-3.0, -1.0, 0.0, 1.0, 3.0)


def sign(x: float, eps: float = 0.0) -> int:
    return (x > eps) - (x < -eps)


def main() -> int:
    p, ns = va.source_functions()
    rates, advance, anode = ns["gasper_calendar_rates"], ns["gasper_calendar_advance"], ns["gasper_anode_potential"]
    design = json.loads((HERE / "DESIGN_V2.json").read_text(encoding="utf-8"))
    ref = SimpleNamespace(**p)

    def loss(sp, t_c: float, soc: float, years: float) -> float:
        a, e = rates(t_c + 273.15, soc, sp)
        return a * math.tanh((sp.gasper_q2 * 365.0 * years) ** e / 2)

    def d(f, x: float, h: float, lo: float, hi: float) -> float:
        a, b = max(lo, x - h), min(hi, x + h)
        return (f(b) - f(a)) / (b - a)

    def slopes(sp) -> dict:
        """Derivatives of log amplitude and of log constant-condition loss, per kelvin and per unit state of charge."""
        out = {}
        for tc in T_C:
            for s in SOC:
                out[(tc, s)] = (
                    d(lambda x: math.log(rates(x + 273.15, s, sp)[0]), tc, 0.01, 0.0, 60.0),
                    d(lambda x: math.log(rates(tc + 273.15, x, sp)[0]), s, 1e-4, 0.0, 1.0),
                    tuple(d(lambda x: math.log(loss(sp, x, s, y)), tc, 0.01, 0.0, 60.0) for y in YEARS),
                    tuple(d(lambda x: math.log(loss(sp, tc, x, y)), s, 1e-4, 0.0, 1.0) for y in YEARS))
        return out

    def signs_of(sl: dict) -> dict:
        return {pt: (sign(v[0]), sign(v[1]), tuple(sign(x) for x in v[2]), tuple(sign(x) for x in v[3])) for pt, v in sl.items()}

    source_slopes = slopes(ref)
    source_signs = signs_of(source_slopes)
    typical_soc_slope = sorted(abs(x) for v in source_slopes.values() for x in v[3])[len(source_slopes) * len(YEARS) // 2]
    sets: dict = {}
    for j in design["jobs"]:
        key = tuple(j["overrides"][k] for k in CAL_KEYS)
        e = sets.setdefault(key, {"variants": set(), "scales": set(), "sigmas": set(), "jobs": 0})
        e["variants"].add(j["variant"])
        e["scales"].add(float(j["overrides"]["calendar_loss_scale"]))
        e["sigmas"].add(float(j["overrides"]["sigma_manufacturing_quality"]))
        e["jobs"] += 1
    report_sets, problems, exceptions = [], [], []
    points = updates = 0
    for key, e in sets.items():
        sp = SimpleNamespace(**{**p, **dict(zip(CAL_KEYS, key))})
        is_source = all(getattr(sp, k) == p[k] for k in CAL_KEYS)
        positive = True
        for tc in T_C:
            for s in SOC:
                a, x = rates(tc + 273.15, s, sp)
                points += 1
                if not (a > 0 and x > 0 and math.isfinite(a) and math.isfinite(x)):
                    positive = False
                    problems.append({"variants": sorted(e["variants"]), "T_C": tc, "soc": s, "problem": "amplitude or exponent not positive and finite", "values": [a, x]})
        sl = slopes(sp)
        sg = signs_of(sl)
        largest_reversed_soc_slope = max([max(abs(a), abs(b)) for pt in sl for a, b in zip(sl[pt][3], source_slopes[pt][3]) if sign(a) != sign(b)], default=0.0)
        rev = {"amplitude_with_temperature": [], "amplitude_with_soc": [], "loss_with_temperature": [], "loss_with_soc": []}
        for pt, (aT, aS, lT, lS) in sg.items():
            sT, sS, slT, slS = source_signs[pt]
            if aT != sT:
                rev["amplitude_with_temperature"].append(pt)
            if aS != sS:
                rev["amplitude_with_soc"].append(pt)
            if lT != slT:
                rev["loss_with_temperature"].append(pt)
            if lS != slS:
                rev["loss_with_soc"].append(pt)
        qualities = set()
        for sigma in e["sigmas"]:
            s_q = math.sqrt(math.log1p(sigma ** 2))
            qualities |= {round(math.exp(z * s_q + 0.5 * s_q * s_q), 12) for z in Z}
        update_ok = True
        for scale in sorted(e["scales"]):
            for q in sorted(qualities):
                sp2 = SimpleNamespace(**{**vars(sp), "calendar_loss_scale": scale})
                for tc in T_C[::2]:
                    for s in SOC[::2]:
                        T = tc + 273.15
                        amp = (scale / q) * rates(T, s, sp2)[0]
                        for frac in (0.0, 0.1, 0.5, 0.9, 0.999, 1.0, 1.01):
                            x0 = frac * amp
                            updates += 1
                            try:
                                same = advance(x0, 0, T, s, sp2, q)
                                nxt = advance(x0, 24, T, s, sp2, q)
                            except Exception as err:  # noqa: BLE001  (the source's fail-fast; recorded, never bypassed)
                                exceptions.append({"variants": sorted(e["variants"]), "scale": scale, "quality": q, "T_C": tc, "soc": s, "fraction_of_amplitude": frac, "error": f"{type(err).__name__}: {err}"[:200]})
                                continue
                            if not (same == x0 and math.isfinite(nxt) and nxt >= x0 and (frac < 1.0 or nxt == x0)):
                                update_ok = False
                                problems.append({"variants": sorted(e["variants"]), "scale": scale, "quality": q, "T_C": tc, "soc": s, "fraction_of_amplitude": frac,
                                                 "problem": "update not finite, decreasing, changed at zero exposure, or not held at the amplitude", "values": [x0, same, nxt]})
        report_sets.append({"variants": sorted(e["variants"]), "is_source_set": is_source, "jobs": e["jobs"], "scalars": dict(zip(CAL_KEYS, key)), "scales": sorted(e["scales"]),
                            "quality_factors": sorted(qualities), "positive_finite_on_grid": positive, "update_checks_hold": update_ok,
                            "largest_log_loss_slope_per_unit_soc_at_a_point_where_its_sign_differs_from_the_source": largest_reversed_soc_slope,
                            "sign_differences_from_source": {k: {"points": len(v), "first": [list(x) for x in v[:6]],
                                                                 "temperature_range_c": [min(x[0] for x in v), max(x[0] for x in v)] if v else None,
                                                                 "soc_range": [min(x[1] for x in v), max(x[1] for x in v)] if v else None} for k, v in rev.items()}})
    src = {"amplitude_falls_with_temperature_points": sum(1 for v in source_signs.values() if v[0] < 0),
           "amplitude_falls_with_soc_points": sum(1 for v in source_signs.values() if v[1] < 0),
           "loss_falls_with_temperature_points_any_age": sum(1 for v in source_signs.values() if min(v[2]) < 0),
           "loss_falls_with_soc_points_any_age": sum(1 for v in source_signs.values() if min(v[3]) < 0),
           "soc_where_amplitude_falls_with_soc": sorted({pt[1] for pt, v in source_signs.items() if v[1] < 0}),
           "soc_where_loss_falls_with_soc": sorted({pt[1] for pt, v in source_signs.items() if min(v[3]) < 0}),
           "anode_potential_at_soc_0_and_1": [anode(0.0, ref), anode(1.0, ref)], "grid_points": len(source_signs),
           "median_absolute_log_loss_slope_per_unit_soc": typical_soc_slope,
           "temperature_c_where_amplitude_falls_with_soc": sorted({pt[0] for pt, v in source_signs.items() if v[1] < 0}),
           "temperature_c_where_loss_falls_with_soc": sorted({pt[0] for pt, v in source_signs.items() if min(v[3]) < 0})}
    any_rev = any(s["sign_differences_from_source"][k]["points"] for s in report_sets for k in s["sign_differences_from_source"])
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "label": "arithmetic on the notebook's own calendar functions; no fleet, no model output",
           "notebook_sha256": va.PIN, "parameter_sha256": va.PARAM_PIN, "design_sha256": __import__("hashlib").sha256((HERE / "DESIGN_V2.json").read_bytes()).hexdigest(),
           "grid": {"temperature_c": [T_C[0], T_C[-1], len(T_C)], "soc": [SOC[0], SOC[-1], len(SOC)], "ages_years": list(YEARS), "quality_z": list(Z)},
           "distinct_coefficient_sets": len(sets), "grid_points_checked": points, "update_checks": updates,
           "source_behaviour_on_the_grid": src,
           "checks": {"every coefficient set is positive and finite on the grid": all(s["positive_finite_on_grid"] for s in report_sets),
                      "every one-day update is finite, never decreasing, unchanged at zero exposure and held at the amplitude": all(s["update_checks_hold"] for s in report_sets),
                      "no exception from the source's update at the tested states": not exceptions},
           "sign_differences_from_the_source_exist": any_rev,
           "sign_differences_note": "A sign difference is a place where a variant's response to temperature or state of charge has the opposite direction to the source's at the same point. It is recorded for the reader of the results; it is expected where a slope coordinate is moved and the source's own slope is small, and it is not by itself a failure.",
           "problems": problems[:50], "n_problems": len(problems), "exceptions": exceptions[:50], "n_exceptions": len(exceptions), "sets": report_sets,
           "limits": "A grid, not the executed trajectories. The fleets record the ranges they visit; the post-run audit compares them with this grid."}
    out["passes"] = all(out["checks"].values())
    (HERE / "STRESS_ENVELOPE_CHECK.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"passes": out["passes"], "sets": len(sets), "grid_points_checked": points, "update_checks": updates, "n_problems": len(problems), "n_exceptions": len(exceptions),
                      "source": src, "largest_reversed_soc_slope": {",".join(s["variants"])[:40]: round(s["largest_log_loss_slope_per_unit_soc_at_a_point_where_its_sign_differs_from_the_source"], 4) for s in report_sets}}, indent=1))
    return 0 if out["passes"] else 1


if __name__ == "__main__":
    sys.exit(main())
