# -*- coding: utf-8 -*-
"""Second pass of the claim map (ticket 86): point every replaced table cell and prose item at the registry rows that replace it.

Reads claim_map.csv (first pass) and the census, parses each replaced table's header row and first column, and writes the
expected registry ids into gp_result; with --verify it checks every expected id against the rows this work has written
(registry_rows_*.json) and marks each item verified, missing, or manual. Prose items in replaced sections get the row-id
prefixes they must draw from. Items whose statistic has no GP replacement (the former "gap to the next rank in thresholds",
revenue per service year at fleet level, trajectory-bootstrap standard errors) are marked withdraw_or_derive with the reason,
never silently filled.

Run from Codes:
  _env\\dv\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\fill_claim_map.py" [--verify]
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
INV = HERE.parent / "_ops" / "gp_replacement_20260923" / "claim_inventory.json"
MAP = HERE / "claim_map.csv"

PARAM_NAMES = [("calendar anchor", "calendar_fade_at_horizon"), ("container temperature setpoint", "container_baseline"), ("container setpoint", "container_baseline"),
               ("calendar activation energy", "E_a_cal"), ("cycle exponent", "beta_cyc"), ("calendar stress coefficient", "alpha_cal"),
               ("calendar state-of-charge stress", "alpha_cal"), ("daily discharge duration", "num_discharge_hours"), ("discharge duration", "num_discharge_hours"),
               ("degradation price", "degradation_price_usd_per_unit_fade"), ("calendar exponent", "beta_cal"), ("vertical temperature gradient", "vertical_temp_gradient_C"),
               ("rack gradient", "vertical_temp_gradient_C"), ("cycle rate constant", "k_cyc"), ("one-way efficiency", "eta_bol"), ("efficiency", "eta_bol"),
               ("variability in manufacturing quality", "sigma_manufacturing_quality"), ("manufacturing variability", "sigma_manufacturing_quality")]
MARKET_NAMES = [("evening peak amplitude", "A_eve"), ("evening amplitude", "A_eve"), ("a_eve", "A_eve"), ("midday", "delta_A_solar_max"), ("solar", "delta_A_solar_max"),
                ("peak shift", "delta_mu_eve_max"), ("peak-shift", "delta_mu_eve_max"), ("timing", "delta_mu_eve_max"), ("shoulder", "delta_A_shoulder_max")]
RATE_NAMES = [("k_mu_eve", "k_mu_eve"), ("k_solar", "k_solar"), ("k_shoulder", "k_shoulder"), ("peak-shift rate", "k_mu_eve"), ("dip rate", "k_solar"), ("shoulder rate", "k_shoulder")]


def param_of(text: str, names) -> str | None:
    t = text.lower()
    for name, key in names:
        if name in t:
            return key
    return None


def response_of(header: str) -> tuple[str | None, str]:
    h = header.lower()
    if "gap to the next rank" in h:
        # the column sits beside "Lifetime (years)": rank separation in the mean-lifetime ranking, replaced by the coherent
        # joint-draw rank interval of the parameter (stage 1e rows gpr_static_l_mean_rank_<param>_joint_20260923; evolving from stage 3)
        return "l_mean", "gap"
    if "revenue per year" in h or "per service year" in h:
        # the manuscript's quantity (ratio of fleet means per run) was fitted in stage R1 and its effects computed in stage 1f; the model
        # is BELOW its criterion (holdout 0.220 against 0.15), so the pointer is to a DIAGNOSTIC row, marked as such in the status
        return "rpsy_ratio_of_means", "remed_diagnostic"
    if "spread" in h:
        return "l_sd", ""
    if "fifth" in h:
        return "l_p5", ""
    if "revenue" in h:
        return "logr", ""
    if "life" in h:
        return "l_mean", ""
    return None, "manual"


def scenario_of(header: str, table_key: str) -> str:
    h = header.lower()
    if "evolving" in h or table_key == "si_t02":
        return "evolving"
    return "static"


EVO_N = "{N}"


def static1200_passing() -> set:
    """Static responses whose 1,200-run model (stage 4b, the extension) meets its criteria on BOTH holdout sets in a FULL execution.
    Rule (RESULT.md Section 4, 2026-09-25): for those responses the paper's static column comes from the 1,200-run model, the better
    validated estimate under the same protocol; the 600-run rows stay registered as the first pass. Responses not passing at 1,200
    keep their 600-run pointers (diagnostic where the 600-run model failed too)."""
    fs = HERE / "stage4b_static_extension_summary_latest.json"
    if not fs.exists():
        return set()
    s = json.loads(fs.read_text(encoding="utf-8"))
    if not s.get("full"):
        return set()
    return {r.lower() for r, v in s["responses"].items() if v.get("meets_both_holdouts") and r in s.get("effects", {})}


STATIC1200 = set()


def evolving_final_count() -> str:
    fs = HERE / "stage3_evolving_summary_latest.json"
    if fs.exists():
        s = json.loads(fs.read_text(encoding="utf-8"))
        if s.get("at_or_above_N_min"):
            return str(s["n_train_complete"])
    return "{N}"


def main() -> int:
    global EVO_N, STATIC1200
    ap = argparse.ArgumentParser(); ap.add_argument("--verify", action="store_true"); a = ap.parse_args()
    EVO_N = evolving_final_count(); STATIC1200 = static1200_passing()
    inv = {i["id"]: i for i in json.loads(INV.read_text(encoding="utf-8"))["items"]}
    rows = list(csv.DictReader(MAP.open(encoding="utf-8")))
    have = set()
    for f in glob.glob(str(HERE / "registry_rows_*.json")):
        for r in json.loads(Path(f).read_text(encoding="utf-8")):
            have.add(r["id"])
    # table headers and first columns
    headers, firstcol = {}, {}
    for iid, it in inv.items():
        m = re.match(r"(main|si)_t(\d+)_r(\d+)_c(\d+)", iid)
        if not m:
            continue
        key, r, c = f"{m.group(1)}_t{m.group(2)}", int(m.group(3)), int(m.group(4))
        if r == 1:
            headers.setdefault(key, {})[c] = it["text"]
        if c == 1:
            firstcol.setdefault(key, {})[r] = it["text"]
    n_filled = n_manual = 0
    for row in rows:
        iid = row["id"]; it = inv[iid]; text = it["text"]
        m = re.match(r"(main|si)_t(\d+)_r(\d+)_c(\d+)", iid)
        if row["disposition"].startswith("replace") and m:
            key, r, c = f"{m.group(1)}_t{m.group(2)}", int(m.group(3)), int(m.group(4))
            if r == 1 or c == 1:
                row["gp_result"] = "header or label cell: retained wording, edited to name the GP statistic"; row["status"] = "wording"
                continue
            hdr = headers.get(key, {}).get(c, ""); lab = firstcol.get(key, {}).get(r, "")
            sec = it["section"]
            if sec.startswith("3.3.2") or key == "main_t04":
                p = param_of(lab, RATE_NAMES) or param_of(lab, MARKET_NAMES)
                hl = hdr.lower()
                if p is None:
                    row["gp_result"] = "manual: parameter label not recognised"; n_manual += 1; continue
                if "per unit" in hl:
                    ids = [f"gpr_market_logrev_effect_{p}_per_unit_20260923"]
                elif "life" in hl:
                    ids = [f"gpr_market_life_effect_{p}_full_range_contrast_20260923", f"gpr_market_life_effect_{p}_mean_abs_per_range_20260923"]
                elif "signed" in hl or "revenue" in hl:
                    ids = [f"gpr_market_logrev_effect_{p}_full_range_contrast_20260923"]
                elif "share" in hl or "rising" in hl or "positive" in hl:
                    ids = [f"gpr_market_logrev_effect_{p}_full_range_contrast_20260923"]
                elif "standard error" in hl or "sigma" in hl or "range" in hl:
                    row["gp_result"] = "withdraw_or_derive: trajectory-bootstrap standard errors and swept-range cells have no GP counterpart; the contrast row carries draw percentiles"; row["status"] = "withdraw_or_derive"; continue
                else:
                    row["gp_result"] = "manual: column not recognised (%s)" % hdr[:40]; n_manual += 1; continue
            else:
                p = param_of(lab, PARAM_NAMES)
                resp, why = response_of(hdr)
                if p is None:
                    row["gp_result"] = "manual: parameter label not recognised (%s)" % lab[:40]; n_manual += 1; continue
                if resp is None:
                    row["gp_result"] = why; row["status"] = "withdraw_or_derive" if why.startswith("withdraw") else "manual"; continue
                scen = scenario_of(hdr, key)
                # evolving ids carry the final training count and the day stage 3 computed them (2026-09-24); until the final
                # summary exists (at or above N_min) the count stays the placeholder {N} and the cell waits
                prefix = f"gpr_static_{resp}" if scen == "static" else f"gpr_evolving_n{EVO_N}_{resp}"
                if scen == "static" and resp in STATIC1200:
                    prefix = f"gpr_static1200_{resp}"       # the extension's 1,200-run model governs this response (see static1200_passing)
                if why == "gap":
                    ids = [f"{prefix}_rank_{p.lower()}_joint_20260923"]     # the rank rows (stage 1e, stage 3) carry the parameter in lower case
                elif why == "remed_diagnostic":
                    if scen != "static":
                        row["gp_result"] = "withdraw_or_derive: no evolving model of revenue per service year yet (stage 3 fits the manuscript's definition; diagnostic if below criterion)"; row["status"] = "withdraw_or_derive"; continue
                    ids = [f"gpr_remed_{resp}_effect_{p.lower()}_mean_abs_per_range_20260923"]
                    row["gp_result"] = ";".join(ids) + " [DIAGNOSTIC: model below its criterion]"; n_filled += 1
                    if a.verify:
                        row["status"] = "verified_diagnostic" if all(i in have for i in ids) else "missing_row"
                    continue
                elif sec.startswith("3.1.2") or key == "main_t03":
                    ids = [f"{prefix}_effect_{p}_per_unit_20260923"] if p != "num_discharge_hours" else [f"{prefix}_effect_hours_2_to_4_h_20260923"]
                else:
                    ids = [f"{prefix}_effect_{p}_mean_abs_per_range_20260923"] if p != "num_discharge_hours" else [f"{prefix}_effect_hours_2_to_4_h_20260923"]
            ids = [i.replace("_20260923", "_20260924") if i.startswith("gpr_evolving_") else i for i in ids]
            ids = [i.replace("_20260923", "_20260925").replace("_effect_hours_2_to_4_h_", "_effect_hours_2_to_4_") if i.startswith("gpr_static1200_") else i for i in ids]
            ids = [i.replace("_effect_hours_2_to_4_h_", "_effect_hours_2_to_4_") if i.startswith("gpr_evolving_") else i for i in ids]   # the evolving hours rows carry no "_h"
            row["gp_result"] = ";".join(ids); n_filled += 1
            if a.verify:
                ok = all(("{N}" in i) or (i in have) for i in ids)
                row["status"] = "verified" if ok and not any("{N}" in i for i in ids) else ("awaiting_evolving_count" if any("{N}" in i for i in ids) else "missing_row")
        elif row["disposition"].startswith("replace") or row["disposition"].startswith("rewrite"):
            sec = it["section"]
            if sec.startswith("3.3.2") or sec.startswith("S21"):
                row["gp_result"] = "draw from gpr_market_* rows (stage 2c)"
            elif sec.startswith("3.3"):
                row["gp_result"] = "draw from gpr_paired_* and gpr_evolving_* rows (stage 3)"
            elif sec.startswith("3.2") or sec.startswith("S18"):
                row["gp_result"] = "draw from gpr_static_map_* rows (stage 1b)"
            elif sec.startswith("3.1") or sec.startswith("S20"):
                row["gp_result"] = "draw from gpr_static_*_effect_* and gpr_evolving_* rows"
            else:
                row["gp_result"] = "rewrite from the accepted rows of every stage"
    with MAP.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    c = Counter(r["status"] for r in rows)
    print(f"table cells pointed at rows: {n_filled}; manual: {n_manual}; status counts: {dict(c)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
