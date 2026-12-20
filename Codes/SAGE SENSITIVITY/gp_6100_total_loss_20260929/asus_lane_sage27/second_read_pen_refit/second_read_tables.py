"""Second read, part 5 (Sage 27, STEVE_ASUS). Read only.

The printed cells of Tables 2, 3, S3 to S6, S8 and the contrast column of S7 in DELL-17's refit drafts (tables_main_draft.json and
tables_si_draft.json, extracted here by dump_tables.py from main_refit_draft.docx and si_refit_draft.docx), compared with values derived
on this machine from the refit archive's own records and printed to three significant figures (three decimals in Table 2).

Not covered: Table 1 and Table 4 (not emulator results), the 2 h, 3 h and 4 h level means of Table S7 (they need the model evaluated;
for restricted mean service life they are checked for consistency with the recorded population mean and contrasts under equal
weighting of the three durations), and the Interpretation column of Table 2 beyond the pass or fail it implies.

A known-bad control changes three cells in a copy and must flag exactly those.
Writes SECOND_READ_TABLES.json beside this file.
"""
from __future__ import annotations

import copy
import json
import math
import platform
import re
import time
from pathlib import Path

import second_read_facts as srf
from second_read_text_claims import pooled_cv

HERE = Path(__file__).resolve().parent
NAME = {"Calendar loss scale": "calendar_loss_scale", "Container temperature": "container_baseline", "Cycling exponent": "cycle_exponent", "Cycling anchor ratio": "cycle_anchor_ratio",
        "Discharge duration": "num_discharge_hours", "Rack gradient": "vertical_temp_gradient_C", "Manufacturing spread": "sigma_manufacturing_quality",
        "Degradation price ratio": "degradation_price_ratio", "Cycling depth-slope multiplier": "cycle_depth_slope", "Efficiency": "eta_bol"}
EFFECT_TABLES = {"Table 3.": ("rmst", 1.0), "Table S3.": ("p05", 1.0), "Table S4.": ("frac_op", 1.0), "Table S5.": ("logR", 1e-3), "Table S6.": ("logRPSY", 1e-3)}
T2_ROWS = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
S8_COLS = (("rmst", 1.0), ("p05", 1.0), ("frac_op", 1.0), ("logR", 1e-3), ("logRPSY", 1e-3))
MINUS = "−"


def sig3(x: float) -> str:
    """Three significant figures, plain notation, thousands separators, a true minus sign."""
    if x == 0:
        return "0"
    e = math.floor(math.log10(abs(x)))
    d = 2 - e
    r = round(x, d)
    if abs(r) >= 10 ** (e + 1):          # rounding carried into a new decade
        e += 1
        d = 2 - e
        r = round(x, d)
    s = f"{abs(r):,.{max(d, 0)}f}"
    return (MINUS if r < 0 else "") + s


def rank_str(rk: list) -> str:
    return f"{rk[0]:g} [{rk[1]:g}, {rk[2]:g}]"


def find(tables: list[dict], prefix: str) -> list[list[str]]:
    hit = [t for t in tables if t["preceding_paragraph"].startswith(prefix)]
    if len(hit) != 1:
        raise SystemExit(f"table {prefix!r}: {len(hit)} matches")
    return hit[0]["rows"]


def check(tm: list[dict], ts: list[dict], f: dict, arch: Path) -> tuple[list[dict], int, dict]:
    bad, n = [], 0
    notes: dict = {}

    def cmp(table: str, row: str, col: str, printed: str, want: str) -> None:
        nonlocal n
        n += 1
        if printed.strip() != want:
            bad.append({"table": table, "row": row, "column": col, "printed": printed, "derived_here": want})

    # Table 2
    rows = find(tm, "Table 2.")
    for i, r in enumerate(T2_ROWS):
        row = rows[1 + i]
        he = " / ".join(f"{f[f'holdout_error {arm} {r}']:.3f}" for arm in srf.ARMS)
        ce = " / ".join(f"{f[f'cv_error {arm} {r}']:.3f}" for arm in srf.ARMS)
        hc = " / ".join(f"{f[f'holdout_inside_of_60 {arm} {r}'] / 60:.3f}" for arm in srf.ARMS)
        cc = " / ".join(f"{pooled_cv(arch, arm, r)[1]:.3f}" for arm in srf.ARMS)
        for col, printed, want in (("Holdout error", row[1], he), ("CV error", row[2], ce), ("Holdout coverage", row[3], hc), ("CV coverage", row[4], cc)):
            cmp("Table 2", row[0], col, printed, want)
    notes["table_2_row_labels"] = [rows[1 + i][0] for i in range(6)]
    notes["table_2_interpretation"] = [rows[1 + i][5] for i in range(6)]
    # effect tables
    order_t3: list[str] = []
    for prefix, (r, scale) in EFFECT_TABLES.items():
        rows = find(tm if prefix == "Table 3." else ts, prefix)
        names = [NAME[row[0]] for row in rows[1:]]
        if prefix == "Table 3.":
            order_t3 = names
        static_order = sorted(srf.INPUTS, key=lambda k: f[f"rank static {r} {k}"][0])
        n += 1
        if names != static_order:
            bad.append({"table": prefix, "row": "order of rows", "column": "", "printed": names, "derived_here": static_order})
        for row in rows[1:]:
            k = NAME[row[0]]
            cmp(prefix, row[0], "Static effect", row[1], sig3(f[f"A static {r} {k}"] * scale))
            cmp(prefix, row[0], "Static rank", row[2], rank_str(f[f"rank static {r} {k}"]))
            cmp(prefix, row[0], "Evolving effect", row[3], sig3(f[f"A evolving {r} {k}"] * scale))
            cmp(prefix, row[0], "Evolving rank", row[4], rank_str(f[f"rank evolving {r} {k}"]))
    # Table S8
    rows = find(ts, "Table S8.")
    names = [NAME[row[0]] for row in rows[1:]]
    n += 1
    if names != order_t3:
        bad.append({"table": "Table S8", "row": "order of rows (caption: rows follow the order of Table 3)", "column": "", "printed": names, "derived_here": order_t3})
    for row in rows[1:]:
        k = NAME[row[0]]
        for j, (r, scale) in enumerate(S8_COLS):
            cmp("Table S8", row[0], r, row[1 + j], " / ".join(sig3(f[f"B {arm} {r} {k}"] * scale) for arm in srf.ARMS))
    # Table S7: the 4 h minus 2 h column, and the restricted-mean level means for consistency
    rows = find(ts, "Table S7.")
    s7 = {("Static", "rmst"): rows[1], ("Static", "logR"): rows[2], ("Static", "logRPSY"): rows[3], ("Evolving", "rmst"): rows[4], ("Evolving", "logR"): rows[5], ("Evolving", "logRPSY"): rows[6]}
    cons = {}
    for (scen, r), row in s7.items():
        arm = scen.lower()
        e = json.loads((arch / f"effects_{arm}_{r}.json").read_text(encoding="utf-8"))
        d = e["params"]["num_discharge_hours"]
        scale = 1.0 if r == "rmst" else 1e-3
        cmp("Table S7", f"{scen} {row[1]}", "4 h minus 2 h", row[5], sig3(d["contrast_0_to_1"]["mean_signed"] * scale))
        # level means implied by the recorded population mean and contrasts if the three durations carry equal weight
        m2 = e["population_mean"] - (d["contrast_0_to_0.5"]["mean_signed"] + d["contrast_0_to_1"]["mean_signed"]) / 3
        implied = [sig3(m2 * scale), sig3((m2 + d["contrast_0_to_0.5"]["mean_signed"]) * scale), sig3((m2 + d["contrast_0_to_1"]["mean_signed"]) * scale)]
        cons[f"{scen} {r}"] = {"printed_2h_3h_4h": row[2:5], "implied_if_equal_weights": implied, "same": [x.strip() for x in row[2:5]] == implied}
    notes["table_S7_level_means_consistency (not a derivation; revenue population means may be on another scale)"] = cons
    return bad, n, notes


def main() -> int:
    tm = json.loads((HERE / "tables_main_draft.json").read_text(encoding="utf-8"))
    ts = json.loads((HERE / "tables_si_draft.json").read_text(encoding="utf-8"))
    arch = srf.ARCHIVE["refit"]
    f, _ = srf.derive(arch)
    bad, n, notes = check(tm, ts, f, arch)
    # control: three planted errors
    tm2, ts2 = copy.deepcopy(tm), copy.deepcopy(ts)
    t3 = [t for t in tm2 if t["preceding_paragraph"].startswith("Table 3.")][0]["rows"]
    t3[8][1] = "0.996"                                    # an effect off by one in the last digit
    s4 = [t for t in ts2 if t["preceding_paragraph"].startswith("Table S4.")][0]["rows"]
    s4[2][2] = "2 [2, 2]"                                 # a rank interval
    s8 = [t for t in ts2 if t["preceding_paragraph"].startswith("Table S8.")][0]["rows"]
    s8[5][1] = "2.28 / 1.99"                              # one arm of a pair
    cbad, _, _ = check(tm2, ts2, f, arch)
    extra = [b for b in cbad if b not in bad]
    control = {"planted": 3, "flagged_beyond_the_real_comparison": len(extra), "cells": [(b["table"], b["row"], b["column"]) for b in extra], "passes": len(extra) == 3}
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27, the Asus execution lane", "drafts": ["main_refit_draft.docx", "si_refit_draft.docx"],
           "draft_sha256": {x: srf.sha(srf.PEN / x) for x in ("main_refit_draft.docx", "si_refit_draft.docx")}, "archive": str(arch.relative_to(srf.CODES)),
           "cells_compared": n, "cells_that_differ": len(bad), "differences": bad, "notes": notes, "known_bad_control": control}
    (HERE / "SECOND_READ_TABLES.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("notes",)}, indent=1, ensure_ascii=False)[:3500])
    print(json.dumps(notes, indent=1, ensure_ascii=False)[:2500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
