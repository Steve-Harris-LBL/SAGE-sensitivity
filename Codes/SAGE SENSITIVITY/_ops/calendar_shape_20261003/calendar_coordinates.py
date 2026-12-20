"""Candidate calendar transfer coordinates. No simulator imports or execution.

Formula proposal pending source-owner review. Scalar overrides only, preserving
the executed Gasper functional form; intervals are declared scenarios.
"""
from __future__ import annotations

import math

T0_K = 298.15
SOC0 = 0.5
ANCHOR_DAYS = 365.0
NAMES = (
    "calendar_clock_ratio", "calendar_exponent_ratio",
    "calendar_q1_temperature_slope_ratio", "calendar_q1_soc_slope_ratio",
)
BOUNDS = (0.8, 1.25)
CHANGED_KEYS = (
    "gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2",
)


def anode_potential(soc: float, p: dict) -> float:
    """Reference mapping copied algebraically from the pinned executed notebook.

    Verification evaluates the notebook's own separate function, not this helper.
    """
    x = p["gasper_anode_x0"] + soc * (p["gasper_anode_x1"] - p["gasper_anode_x0"])
    u = p["gasper_anode_offset"] + p["gasper_anode_exp_amp"] * math.exp(p["gasper_anode_exp_rate"] * x)
    for j in range(1, 5):
        key = f"gasper_anode_tanh{j}"
        u += p[key + "_amp"] * math.tanh((x - p[key + "_center"]) / p[key + "_width"])
    if not math.isfinite(u) or u <= 0:
        raise ValueError("Anchor anode potential is not positive and finite")
    return u


def to_overrides(coordinates: dict, source: dict) -> dict:
    """Return only five allowed coefficient overrides; never mutate source.

    q1 slope identities apply at the anchor temperature. They are not identities
    for the derivative of the complete loss, which also depends on q3 and age.
    """
    if set(coordinates) != set(NAMES):
        raise ValueError("Supply exactly the four declared calendar coordinates")
    values = [float(coordinates[k]) for k in NAMES]
    if any(not math.isfinite(v) or not BOUNDS[0] <= v <= BOUNDS[1] for v in values):
        raise ValueError("Calendar coordinate outside the declared screening range")
    clock, exponent, temp, soc = values
    out = {k: source[k] for k in CHANGED_KEYS}
    # Preserve the source representation exactly at the declared reference.
    if clock != 1.0 or exponent != 1.0:
        out["gasper_q2"] = clock * math.exp(math.log(source["gasper_q2"] * ANCHOR_DAYS) / exponent) / ANCHOR_DAYS
        out["gasper_q3_b0"] = source["gasper_q3_b0"] * exponent
    if temp != 1.0 or soc != 1.0:
        b1, b2 = source["gasper_q1_b1"], source["gasper_q1_b2"]
        s = b1 / T0_K**2 + b2 / T0_K
        w = -2 * b1 / T0_K**3 - b2 / T0_K**2
        ss, ww = soc * s, temp * w
        out["gasper_q1_b1"] = -T0_K**2 * ss - T0_K**3 * ww
        out["gasper_q1_b2"] = 2 * T0_K * ss + T0_K**2 * ww
        out["gasper_q1_b0"] = source["gasper_q1_b0"] * math.exp(math.sqrt(anode_potential(SOC0, source)) * (s - ss))
    if not all(math.isfinite(v) for v in out.values()):
        raise ValueError("Mapped calendar coefficient is nonfinite")
    if out["gasper_q2"] <= 0 or out["gasper_q3_b0"] == 0 or out["gasper_q1_b0"] == 0:
        raise ValueError("Invalid calendar clock or prefactor")
    return out
