# -*- coding: utf-8 -*-
"""The feasible operating region of the committed SAGE asset, as executable code.

ONE SOURCE FOR BOTH MACHINES. Agreed in FROM-DELL17-114 and FROM-FAST-126 after
2026-08-15 established that the swept range of `num_discharge_hours` contained
commands the pack could not deliver, and that two of the swept levels were the
same operating point wearing different labels. Bounds were agreed between the
machines several times that day; LEVELS were not, and a four-level Morris grid
snapped to integers reproduces the same degeneracy inside a corrected range.
So this module exports the inequalities AND the admissible level set, and the
one-box gate hash-compares its fingerprint, exactly as it already hash-compares
the swept bounds.

THE TWO INEQUALITIES.

  DISCHARGE.  A command of D hours at rated power is deliverable only while
  the cells hold enough energy to supply it. The command is at the METER and
  the cells must supply P/eta, so

      D * P_dis / eta_dis(soh)  <=  capacity * (SoC_max - SoC_min) * soh

  The right side declines with state of health, so the constraint TIGHTENS
  through every run and "feasible" for a coordinate held fixed over a 20-year
  simulation must mean feasible at the worst moment it is claimed, which is
  the retirement threshold SoH_EOL.

  CHARGE.  Refilling that energy daily must fit in the hours before the
  dispatch window opens:

      usable_energy / (eta_ch * P_ch)  <=  hours available before the window

  This one does not bind for the committed asset, but a declaration that omits
  it would let a future sweep of P_ch or the window reproduce this defect on
  the other side.

NOTHING IS HARD-CODED. Every constant is read from `SAGE\\sage_params.csv` at
import, so the admissible levels FOLLOW the committed asset rather than
recording a snapshot of it. When Steve resized the pack from 5000 to 7055 kWh
on 2026-08-15, the whole-life-feasible duration moved from 2.84 h to 4.00 h and
the admissible integers from {2, 3} to {2, 3, 4}; a module that hard-coded the
level set would have gone stale silently at that moment, which is the failure
this file exists to prevent.

USAGE

    import sage_feasible_region as fr
    fr.assert_feasible("num_discharge_hours", 4)      # raises if not
    levels = fr.admissible_integer_levels("num_discharge_hours")   # (2, 3, 4)
    print(fr.declaration_fingerprint())               # for the one-box gate
    python sage_feasible_region.py                    # self-test and report
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Dict, Tuple

CODES = Path(__file__).resolve().parent
PARAMS_CSV = CODES / "SAGE" / "sage_params.csv"

# Coordinates SAGE requires to be whole hours. SAGE.ipynb asserts
# "Hourly-only: num_discharge_hours must be an integer"; the dispatch loop is
# hourly, so this is load-bearing rather than a convenience, and a finer grid
# would be a simulator change.
INTEGER_COORDINATES = ("num_discharge_hours",)


def _read_params() -> Dict[str, float]:
    """Committed scalars from sage_params.csv. Format: name,type,value,...,comment."""
    want = {"capacity_kwh", "P_dis", "P_ch", "SoC_min_EOL", "SoC_max_EOL",
            "SoC_min_BOL", "SoC_max_BOL", "SoH_EOL", "eta_discharge_bol",
            "eta_discharge_eol", "eta_charge_bol", "eta_charge_eol",
            "dispatch_window_start", "dispatch_window_end",
            "num_discharge_hours"}
    out: Dict[str, float] = {}
    with PARAMS_CSV.open(newline="", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            if row and row[0] in want and len(row) > 2 and row[2].strip():
                out[row[0]] = float(row[2])
    missing = want - set(out)
    if missing:
        raise RuntimeError(
            f"sage_params.csv is missing {sorted(missing)}; the feasible "
            f"region cannot be declared from an incomplete asset.")
    return out


P = _read_params()

CAPACITY_KWH = P["capacity_kwh"]
P_DIS, P_CH = P["P_dis"], P["P_ch"]
SOH_EOL = P["SoH_EOL"]
WINDOW_EOL = P["SoC_max_EOL"] - P["SoC_min_EOL"]
WINDOW_BOL = P["SoC_max_BOL"] - P["SoC_min_BOL"]
ETA_DIS_BOL, ETA_DIS_EOL = P["eta_discharge_bol"], P["eta_discharge_eol"]
ETA_CH_BOL, ETA_CH_EOL = P["eta_charge_bol"], P["eta_charge_eol"]
HOURS_BEFORE_WINDOW = P["dispatch_window_start"]
COMMITTED_DURATION_H = P["num_discharge_hours"]


def eta_discharge(soh: float) -> float:
    """Linear in degradation progress, per SAGE.ipynb Cell 6 line 280."""
    deg = 0.0 if soh >= 1.0 else min(1.0, (1.0 - soh) / (1.0 - SOH_EOL))
    return ETA_DIS_BOL - (ETA_DIS_BOL - ETA_DIS_EOL) * deg


def eta_charge(soh: float) -> float:
    deg = 0.0 if soh >= 1.0 else min(1.0, (1.0 - soh) / (1.0 - SOH_EOL))
    return ETA_CH_BOL - (ETA_CH_BOL - ETA_CH_EOL) * deg


def _window(soh: float) -> float:
    """SoC window; committed BOL and EOL windows are equal, so this is flat."""
    return WINDOW_EOL if soh <= SOH_EOL else WINDOW_BOL


def usable_energy_kwh(soh: float) -> float:
    """Energy the CELLS can lend at this state of health."""
    return CAPACITY_KWH * _window(soh) * soh


def max_grid_duration_h(soh: float) -> float:
    """Longest deliverable command AT THE METER at this state of health."""
    return usable_energy_kwh(soh) * eta_discharge(soh) / P_DIS


def whole_life_max_duration_h() -> float:
    """Longest command deliverable for the ENTIRE life, i.e. at retirement."""
    return max_grid_duration_h(SOH_EOL)


def charge_hours_needed(soh: float = 1.0) -> float:
    """Hours at rated charge power to refill the usable window."""
    return usable_energy_kwh(soh) / (eta_charge(soh) * P_CH)


def charge_side_feasible(soh: float = 1.0) -> bool:
    return charge_hours_needed(soh) <= HOURS_BEFORE_WINDOW


def is_feasible(name: str, value: float) -> bool:
    if name != "num_discharge_hours":
        return True
    if name in INTEGER_COORDINATES and float(value) != int(value):
        return False
    return 0 < value <= whole_life_max_duration_h() + 1e-9


def assert_feasible(name: str, value: float) -> None:
    if not is_feasible(name, value):
        raise ValueError(
            f"INFEASIBLE: {name} = {value!r}. Whole-life-feasible maximum is "
            f"{whole_life_max_duration_h():.4f} h at the meter, set by "
            f"capacity {CAPACITY_KWH:g} kWh, SoC window {WINDOW_EOL:g}, "
            f"SoH_EOL {SOH_EOL:g} and eta_discharge_eol {ETA_DIS_EOL:g}. "
            f"Admissible integer levels: "
            f"{admissible_integer_levels('num_discharge_hours')}.")


def admissible_integer_levels(name: str) -> Tuple[int, ...]:
    """The levels a design may use. Derived, never declared by hand.

    Morris must step BETWEEN these and nothing else. A four-level grid snapped
    to integers over a narrow range produces duplicate levels and structurally
    zero elementary effects, which is the defect of 2026-08-15 rebuilt inside
    its own correction.
    """
    if name not in INTEGER_COORDINATES:
        raise KeyError(f"{name} is not an integer coordinate; use bounds.")
    return tuple(range(1, int(whole_life_max_duration_h() + 1e-9) + 1))[1:]


def declaration() -> dict:
    """The canonical declaration the one-box gate compares."""
    lv = admissible_integer_levels("num_discharge_hours")
    return {
        "capacity_kwh": CAPACITY_KWH, "P_dis": P_DIS, "P_ch": P_CH,
        "soc_window_eol": WINDOW_EOL, "soh_eol": SOH_EOL,
        "eta_discharge_eol": ETA_DIS_EOL, "eta_charge_bol": ETA_CH_BOL,
        "hours_before_window": HOURS_BEFORE_WINDOW,
        "whole_life_max_duration_h": round(whole_life_max_duration_h(), 6),
        "bol_max_duration_h": round(max_grid_duration_h(1.0), 6),
        "num_discharge_hours_levels": list(lv),
        "charge_hours_needed_bol": round(charge_hours_needed(1.0), 6),
    }


def declaration_fingerprint() -> str:
    return hashlib.sha256(
        json.dumps(declaration(), sort_keys=True).encode("utf-8")).hexdigest()


def _self_test() -> int:
    d, lv = declaration(), admissible_integer_levels("num_discharge_hours")
    print("COMMITTED ASSET, read from sage_params.csv")
    print(f"  capacity {CAPACITY_KWH:g} kWh, P_dis {P_DIS:g} kW, "
          f"SoC window {WINDOW_EOL:g}, SoH_EOL {SOH_EOL:g}")
    print(f"  eta_discharge {ETA_DIS_BOL:g} new to {ETA_DIS_EOL:g} retired\n")
    print("DISCHARGE FEASIBILITY, at the meter")
    for soh in (1.0, 0.90, 0.80, SOH_EOL):
        print(f"  SoH {soh:.2f}: usable {usable_energy_kwh(soh):8.1f} kWh, "
              f"eta {eta_discharge(soh):.4f}, max {max_grid_duration_h(soh):.4f} h")
    print(f"\n  whole-life maximum = {whole_life_max_duration_h():.4f} h")
    print(f"  committed command  = {COMMITTED_DURATION_H:g} h")
    print(f"  admissible integer levels = {lv}\n")
    print("CHARGE FEASIBILITY")
    print(f"  refill needs {charge_hours_needed(1.0):.4f} h at {P_CH:g} kW, "
          f"{HOURS_BEFORE_WINDOW:g} h available before the window: "
          f"{'OK' if charge_side_feasible() else 'BINDING'}\n")

    fails = []
    if not is_feasible("num_discharge_hours", COMMITTED_DURATION_H):
        fails.append(f"the COMMITTED command {COMMITTED_DURATION_H:g} h is "
                     f"infeasible for the whole life")
    if int(COMMITTED_DURATION_H) not in lv:
        fails.append(f"the committed command is not among the admissible "
                     f"levels {lv}")
    if len(lv) < 2:
        fails.append(f"only {len(lv)} admissible level; a sweep needs at least 2")
    if len(set(lv)) != len(lv):
        fails.append("duplicate levels")
    if not charge_side_feasible():
        fails.append("the charge side does not fit before the window")
    try:
        assert_feasible("num_discharge_hours", max(lv) + 1)
        fails.append("a command above the ceiling was accepted")
    except ValueError:
        pass
    try:
        assert_feasible("num_discharge_hours", 2.5)
        fails.append("a non-integer command was accepted")
    except ValueError:
        pass

    for f in fails:
        print(f"  FAIL: {f}")
    print(f"self-test: {'PASSED' if not fails else str(len(fails)) + ' FAILURES'}")
    print(f"fingerprint {declaration_fingerprint()[:16]}...")
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(_self_test())


# ---------------------------------------------------------------------------
# Per-design-point extension (ticket 61, Steve's capacity co-set ruling of
# 2026-08-19). The committed constants above describe the committed asset; a
# CAMPAIGN design point carries its own efficiency, and under the ruling its
# own capacity, derived from the same sizing rule the committed asset obeys:
#
#     capacity(eta_bol) = P_dis * rated_duration / (window_eol * soh_eol * eta_eol)
#
# which reproduces the committed 7055 kWh at the committed eta exactly
# (4000 / 0.567 / 0.90 = 7054.67, Steve's resize of 2026-08-15 restated).
# The eta gap is the driver expansion's declared convention, eta_eol =
# eta_bol - 0.05. These functions let a driver assert every manifest row
# rather than only the committed asset, which is the gap the 2026-08-19 audit
# found: the committed 4 h level was feasible with 0.0002 h of margin, so any
# swept eta below committed broke it, silently.
# ---------------------------------------------------------------------------

ETA_GAP_ABSOLUTE = ETA_DIS_BOL - ETA_DIS_EOL   # 0.05 committed; the expansion's convention


def coset_capacity_kwh(eta_bol: float,
                       rated_duration_h: float = None) -> float:
    """Capacity the sizing rule assigns a design point at this efficiency."""
    if rated_duration_h is None:
        rated_duration_h = COMMITTED_DURATION_H
    eta_eol = eta_bol - ETA_GAP_ABSOLUTE
    if eta_eol <= 0:
        raise ValueError(f"eta_bol {eta_bol} gives non-positive eta_eol")
    return P_DIS * rated_duration_h / (WINDOW_EOL * SOH_EOL * eta_eol)


def max_grid_duration_h_at(soh: float, eta_bol: float,
                           capacity_kwh: float) -> float:
    """max_grid_duration_h for an arbitrary design point, same inequality."""
    eta_eol = eta_bol - ETA_GAP_ABSOLUTE
    deg = 0.0 if soh >= 1.0 else min(1.0, (1.0 - soh) / (1.0 - SOH_EOL))
    eta = eta_bol - (eta_bol - eta_eol) * deg
    return capacity_kwh * _window(soh) * soh * eta / P_DIS


def assert_design_point_feasible(duration_h: float, eta_bol: float,
                                 capacity_kwh: float) -> None:
    """Refuse a design point whose command is not whole-life deliverable.

    Called per manifest row at build time and per snapshot row at resume.
    Under the capacity co-set this must pass for every row; a failure means
    a row was built off the sizing rule, which is the 2026-08-19 corner
    defect reappearing.
    """
    ceiling = max_grid_duration_h_at(SOH_EOL, eta_bol, capacity_kwh)
    if duration_h > ceiling + 1e-9:
        raise ValueError(
            f"INFEASIBLE DESIGN POINT: duration {duration_h} h exceeds the "
            f"whole-life ceiling {ceiling:.4f} h at eta_bol {eta_bol:g} with "
            f"capacity {capacity_kwh:g} kWh. Under the capacity co-set "
            f"(ticket 61) the sizing-rule capacity for this efficiency is "
            f"{coset_capacity_kwh(eta_bol):.1f} kWh.")
