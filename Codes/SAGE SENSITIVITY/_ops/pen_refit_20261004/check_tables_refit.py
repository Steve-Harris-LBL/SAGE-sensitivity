# -*- coding: utf-8 -*-
r"""Review loop 2, check V4: every numeric cell of the manuscript's and the SI's result tables against the values recomputed
by V1 (fleet records) and V2 (saved models). A printed number passes when it equals the recomputed value rounded to three
significant figures (the documents' own convention); ranks and rank intervals must match exactly. Also lists cells whose
printing drops a significant trailing zero, and e-notation cells.

    _env\dv\Scripts\python.exe "SAGE/SAGE SENSITIVITY/_ops/review_loop2_20261003/verify/v4_tables_against_recomputation.py" [main.docx si.docx]
"""
import io
import json
import os
import re
import sys

import docx

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
FIT_NAME = os.environ.get("SENS_FIT_NAME", "first_block_20261003_094347")
# Third review (Sensitivity 11): this copy READS the second review's recomputation outputs and writes only into this folder.
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "claude_rereview_20261003", "handoff", "reusable", "out", FIT_NAME))
FACTS = os.environ.get("SENS_FACTS_JSON", os.path.join(OUTDIR, "fit_facts.json"))  # pen_refit copy: the refit facts were computed into claude_review3/verify/out
W = HERE
L2 = os.path.abspath(os.path.join(HERE, "..", "review_loop2_20261003", "verify"))
MAIN = os.environ.get("SENS_MAIN_DOCX", os.path.join(W, "reading", "main_accepted.docx"))
SI = os.environ.get("SENS_SI_DOCX", os.path.join(W, "reading", "si_accepted.docx"))
print("documents:", MAIN, "|", SI, "| fit:", FIT_NAME, flush=True)
V1 = json.load(io.open(os.path.join(L2, "v1_result.json"), encoding="utf-8"))
V2 = json.load(io.open(os.path.join(OUTDIR, "fit_models.json"), encoding="utf-8"))
A8ALL = json.load(io.open(FACTS, encoding="utf-8"))
SENS = os.path.abspath(os.path.join(HERE, "..", ".."))
BOX = json.load(io.open(os.path.join(SENS, "gp_6100_total_loss_20260929", "BOX_6100_RULED.json"), encoding="utf-8"))["coordinates"]
problems, style, n_checked = [], [], 0
LABEL = {"Calendar loss scale": "calendar_loss_scale", "Container temperature": "container_baseline", "Cycling exponent": "cycle_exponent", "Cycling anchor ratio": "cycle_anchor_ratio",
         "Discharge duration": "num_discharge_hours", "Rack gradient": "vertical_temp_gradient_C", "Degradation price ratio": "degradation_price_ratio",
         "Manufacturing spread": "sigma_manufacturing_quality", "Cycling depth-slope multiplier": "cycle_depth_slope", "Efficiency": "eta_bol"}


def cells(t):
    return [[re.sub(r"\s+", " ", c.text).strip() for c in r.cells] for r in t.rows]


def num(s):
    return float(s.replace(",", "").replace("−", "-").replace("–", "-"))


def sig3(x):
    return float(f"{x:.3g}")


def check(where, printed, value, sig=3):
    global n_checked
    n_checked += 1
    p = num(printed)
    if abs(p - float(f"{value:.{sig}g}")) > 1e-12 * max(1.0, abs(p)):
        problems.append(f"{where}: printed {printed}, recomputed {value!r} ({value:.{sig}g})")
    full = f"{value:.{sig}g}"
    if "e" not in full:
        digits_needed = len(full.replace("-", "").replace(".", "").lstrip("0")) if "." in full else len(full.replace("-", ""))
        want = f"{value:#.{sig}g}".rstrip(".").replace("-", "−")
        if printed.replace(",", "") != want and "e" not in printed:
            style.append(f"{where}: printed '{printed}', three significant figures would print '{want}'")
    if "e" in printed.lower():
        style.append(f"{where}: e-notation '{printed}'")


def rank_cell(where, printed, rec):
    global n_checked
    n_checked += 1
    m = re.fullmatch(r"(\d+) \[(\d+), (\d+)\]", printed)
    if not m:
        problems.append(f"{where}: unparsed rank cell {printed!r}"); return
    got = (float(m.group(1)), float(m.group(2)), float(m.group(3)))
    want = (rec["point_rank"], rec["rank_interval"][0], rec["rank_interval"][1])
    if got != want:
        problems.append(f"{where}: printed {printed}, recomputed rank {want}")


def effect_table(t, resp, name, scale=1.0):
    C = cells(t)
    assert C[0][0] == "Coordinate", C[0]
    for row in C[1:]:
        key = LABEL[row[0]]
        for arm, ce, cr in (("static", 1, 2), ("evolving", 3, 4)):
            rec = V2["effects_reproduction"][f"{arm}_{resp}"]["parameters"][key]
            check(f"{name} {row[0]} {arm} effect", row[ce], rec["expected_abs_effect"] * scale)
            rank_cell(f"{name} {row[0]} {arm} rank", row[cr], rec)
    # rows must be in static point-rank order
    order = [V2["effects_reproduction"][f"static_{resp}"]["parameters"][LABEL[r[0]]]["point_rank"] for r in C[1:]]
    if order != sorted(order):
        problems.append(f"{name}: rows are not in static rank order")


dm = docx.Document(MAIN); ds = docx.Document(SI)
# ---- main Table 1 against the ruled box
T1 = cells(dm.tables[0])
map1 = {"Container temperature setpoint": "container_baseline", "Daily discharge duration": "num_discharge_hours", "Vertical temperature gradient in the rack": "vertical_temp_gradient_C",
        "Overall calendar-loss scale": "calendar_loss_scale", "Cycling-loss anchor ratio": "cycle_anchor_ratio", "Cycling exponent": "cycle_exponent",
        "Cycling depth-slope multiplier": "cycle_depth_slope", "Manufacturing-quality standard deviation": "sigma_manufacturing_quality", "Degradation-price ratio": "degradation_price_ratio",
        "Beginning-of-life charge and discharge efficiency": "eta_bol"}
for row in T1[1:]:
    c = BOX[map1[row[0]]]
    lo, hi = (c["levels"][0], c["levels"][-1]) if "levels" in c else c["bounds"]
    n_checked += 4
    if abs(num(row[2]) - float(f"{c['reference']:.6g}")) > 1e-9:
        problems.append(f"Table 1 {row[0]} reference: printed {row[2]}, box {c['reference']}")
    if num(row[3]) != lo or num(row[4]) != hi:
        problems.append(f"Table 1 {row[0]} range: printed {row[3]} to {row[4]}, box {lo} to {hi}")
    want_w = "equal over 2, 3, and 4 h" if "levels" in c else ("log-uniform" if c.get("log") else "linear")
    if row[5] != want_w:
        problems.append(f"Table 1 {row[0]} weighting: printed {row[5]!r}, box implies {want_w!r}")
# ---- main Table 2 (live format: holdout and pooled cross-validation, static / evolving)
T2 = cells(dm.tables[1])
assert T2[0] == ["Response", "Holdout error", "CV error", "Holdout coverage", "CV coverage", "Interpretation"], T2[0]
map2 = {"Restricted mean service life": "rmst", "Fifth-percentile service time": "p05", "Within-fleet SD": "sd", "Log mean revenue": "logR",
        "Share operating at 25 years": "frac_op", "Log revenue per service year": "logRPSY"}
CVD = A8ALL["D_cross_validation"]
for row in T2[1:]:
    r = map2[row[0]]
    s_, e_ = V2["holdout_scores"][f"static_{r}_final"], V2["holdout_scores"][f"evolving_{r}_final"]
    want = {1: (s_["rmse_over_sd"], e_["rmse_over_sd"]), 2: (CVD[f"static_{r}"]["pooled_rmse_over_sd"], CVD[f"evolving_{r}"]["pooled_rmse_over_sd"]),
            3: (s_["coverage_predictive"], e_["coverage_predictive"]), 4: (CVD[f"static_{r}"]["pooled_coverage"], CVD[f"evolving_{r}"]["pooled_coverage"])}
    for col, (ws, we) in want.items():
        ps, pe = row[col].split(" / ")
        n_checked += 2
        if abs(num(ps) - round(ws, 3)) > 1e-12 or abs(num(pe) - round(we, 3)) > 1e-12:
            problems.append(f"Table 2 {row[0]} column {T2[0][col]}: printed {row[col]}, recomputed {ws:.5f} / {we:.5f}")
    hold_pass = s_["meets"] and e_["meets"]
    if hold_pass != row[5].startswith("Holdout pass"):
        problems.append(f"Table 2 {row[0]} interpretation: printed {row[5]!r}, registered holdout criteria give pass={hold_pass}")
# ---- main Table 3 and SI Tables S3 to S6
effect_table(dm.tables[2], "rmst", "Table 3")
si_effect = {"fifth-percentile": "p05", "share operating": "frac_op", "mean revenue in": "logR", "revenue per service year in": "logRPSY"}
caps = [p.text for p in ds.paragraphs if p.text.startswith("Table S")]
tabs = ds.tables
for cap in caps:
    for key, resp in si_effect.items():
        if key in cap and "Posterior expected absolute effects" in cap:
            idx = int(re.match(r"Table S(\d+)", cap).group(1)) - 1
            effect_table(tabs[idx], resp, cap[:8], 1e-3 if ("thousands of dollars" in cap or "$ thousands" in cap) else 1.0)
# ---- main Table 4
T4 = cells(dm.tables[3])
for row in T4[1:]:
    v = V1["table4"][row[0]]
    check(f"Table 4 {row[0]} static mean", row[1], v["static_mean"]); check(f"Table 4 {row[0]} evolving mean", row[2], v["evolving_mean"])
    check(f"Table 4 {row[0]} mean difference", row[3], v["mean_difference"])
    lo, hi = row[4].split(" to ")
    check(f"Table 4 {row[0]} range low", lo, v["p05_difference"]); check(f"Table 4 {row[0]} range high", hi, v["p95_difference"])
# ---- SI Table S7 (controlled duration)
TS7 = cells(tabs[6])
map7 = None
map7 = {"Restricted mean service life (years)": "rmst", "mean revenue ($ thousands)": "logR", "revenue per service year ($ thousands)": "logRPSY", "Mean revenue ($ thousands)": "logR", "Revenue per service year ($ thousands/year)": "logRPSY"}
for row in TS7[1:]:
    d = V2["controlled_duration"][f"{row[0].lower()}_{map7[row[1]]}"]
    for j, k in ((2, "2h"), (3, "3h"), (4, "4h"), (5, "4h_minus_2h")):
        check(f"Table S7 {row[0]} {row[1]} {k}", row[j], d[k])
# ---- SI Table S8 (present only in the revised copy): archived posterior-mean effects, static / evolving
if len(tabs) > 7:
    A8 = A8ALL["F_posterior_mean_effects"]
    T8 = cells(tabs[7])
    cols = [("rmst", 1.0), ("p05", 1.0), ("frac_op", 1.0), ("logR", 1e-3), ("logRPSY", 1e-3)]
    for row in T8[1:]:
        key = LABEL[row[0]]
        for j, (resp, k) in enumerate(cols, start=1):
            a, b = row[j].split(" / ")
            check(f"Table S8 {row[0]} {resp} static", a, A8[f"static_{resp}"]["params"][key]["posterior_mean_abs_effect_8192"] * k)
            check(f"Table S8 {row[0]} {resp} evolving", b, A8[f"evolving_{resp}"]["params"][key]["posterior_mean_abs_effect_8192"] * k)
    order8 = [V2["effects_reproduction"]["static_rmst"]["parameters"][LABEL[r[0]]]["point_rank"] for r in T8[1:]]
    if order8 != sorted(order8):
        problems.append("Table S8: rows are not in the order of Table 3")
print(f"{n_checked} table values checked against the recomputation; {len(problems)} disagreements")
for p in problems:
    print("  DISAGREE", p)
print(f"\n{len(style)} presentation notes (values agree):")
for s in style:
    print("  ", s)
io.open(os.path.join(HERE, "check_tables_refit_result.json"), "w", encoding="utf-8").write(json.dumps({"main": os.path.basename(MAIN), "si": os.path.basename(SI), "checked": n_checked, "disagreements": problems, "presentation": style}, indent=1))
