# -*- coding: utf-8 -*-
r"""Regenerate the emulator result tables of the sensitivity companion and SI from a fit archive's derived records.

Sensitivity 11 (Claude, DELL-17), pen holder since Steve's ruling of 2026-10-04 ("Dell is responsible for all writing").
Reads only; writes working copies into this folder. Never writes a live master.

Tables rebuilt: main Table 2 (holdout and pooled cross-validation, columns 1 to 4), main Table 3 and SI Tables S3 to S6 (posterior
expected absolute effects with ranks and rank intervals, rows in static point-rank order, label cells rewritten in place so that row
formatting stays where it is), SI Table S7 (controlled duration), SI Table S8 (posterior-mean effects, rows in the order of Table 3).
Not touched: Table 1 (the ruled box), Table 4 and Figure 3 (simulator records, unchanged by a refit), SI Tables S1 and S2 (text),
Table 2's interpretation column (a judgment; reported for the writer, not rewritten).

The source mapping is the one the independent table check used (claude_review4_20261003/verify/d4_tables_check.py), which found
437 printed values equal to the recomputation for the original fits.

Modes:
  --control   regenerate every cell from the ORIGINAL fit's records and require the result to equal the printed cell exactly,
              in the current master (main) and the accepted 17:17 SI. This is the known-good control of the formatter and the mapping.
  --apply     regenerate from the STRICT REFIT's records into main_refit_tables.docx and si_refit_tables.docx, and write
              TABLE_CHANGES.json listing every cell that changed (old and new text).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import math
import re
import sys
from pathlib import Path

import docx

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
H = Path(__file__).resolve().parent
OPS = H.parent
SENS = OPS.parent
MAIN = SENS / "SAGE sensitivity companion.docx"
SI_ACCEPTED = OPS / "claude_review4_20261003" / "reading" / "si_accepted.docx"   # the 17:17 SI with its tracked changes accepted
SI_LIVE = SENS / "SAGE sensitivity companion SI.docx"
SI_LIVE_SHA = "b002e3346e63dc7a"                                                  # the 17:17 SI, from which si_accepted.docx was made
FITS = {
    "original": {"models": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_models.json",
                 "facts": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_facts.json"},
    "refit": {"models": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_refit_tight_20261003_171442/fit_models.json",
              "facts": OPS / "claude_review3_20261003/verify/out/first_block_refit_tight_20261003_171442/fit_facts.json"},
}
LABEL = {"calendar_loss_scale": "Calendar loss scale", "container_baseline": "Container temperature", "cycle_exponent": "Cycling exponent",
         "cycle_anchor_ratio": "Cycling anchor ratio", "num_discharge_hours": "Discharge duration", "vertical_temp_gradient_C": "Rack gradient",
         "degradation_price_ratio": "Degradation price ratio", "sigma_manufacturing_quality": "Manufacturing spread",
         "cycle_depth_slope": "Cycling depth-slope multiplier", "eta_bol": "Efficiency"}
MAP2 = {"Restricted mean service life": "rmst", "Fifth-percentile service time": "p05", "Within-fleet SD": "sd", "Log mean revenue": "logR",
        "Share operating at 25 years": "frac_op", "Log revenue per service year": "logRPSY"}
SI_EFFECT = {"fifth-percentile": "p05", "share operating": "frac_op", "mean revenue in": "logR", "revenue per service year in": "logRPSY"}
MAP7 = {"Restricted mean service life (years)": "rmst", "Mean revenue ($ thousands)": "logR", "Revenue per service year ($ thousands/year)": "logRPSY"}
S8_COLS = [("rmst", 1.0), ("p05", 1.0), ("frac_op", 1.0), ("logR", 1e-3), ("logRPSY", 1e-3)]


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(kind: str) -> tuple[dict, dict]:
    f = FITS[kind]
    return json.load(io.open(f["models"], encoding="utf-8")), json.load(io.open(f["facts"], encoding="utf-8"))


def g3(v: float) -> str:
    """Three significant figures, trailing zeros kept, thousands separated, U+2212 for minus (the documents' convention)."""
    if v == 0:
        return "0.00"
    e = math.floor(math.log10(abs(v)))
    if e >= 3:
        r = round(v, -(e - 2))
        s = f"{r:,.0f}"
    else:
        s = f"{v:#.3g}"
        if "e" in s:
            raise ValueError(f"value {v} would print in e-notation")
        s = s.rstrip(".")
    return s.replace("-", "−")


def f3(v: float) -> str:
    return f"{v:.3f}"


def cell_text(c) -> str:
    return re.sub(r"\s+", " ", c.text).strip()


def set_cell(c, text: str) -> None:
    ps = c.paragraphs
    p = ps[0]
    runs = p.runs
    if not runs:
        raise RuntimeError("a table cell without a run: " + repr(c.text))
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for extra in ps[1:]:
        extra._p.getparent().remove(extra._p)


def effects(V2: dict, arm: str, resp: str) -> dict:
    return V2["effects_reproduction"][f"{arm}_{resp}"]["parameters"]


def rank_text(rec: dict) -> str:
    return f"{int(rec['point_rank'])} [{int(rec['rank_interval'][0])}, {int(rec['rank_interval'][1])}]"


def build(V2: dict, F: dict, dm, ds) -> list[tuple]:
    """Every regenerated cell as (document, table label, row, column, cell object, new text)."""
    out = []
    # Table 2, columns 1 to 4
    t = dm.tables[1]
    hdr = [cell_text(c) for c in t.rows[0].cells]
    assert hdr == ["Response", "Holdout error", "CV error", "Holdout coverage", "CV coverage", "Interpretation"], hdr
    cvd = F["D_cross_validation"]
    for i, row in enumerate(t.rows[1:], start=1):
        r = MAP2[cell_text(row.cells[0])]
        s_, e_ = V2["holdout_scores"][f"static_{r}_final"], V2["holdout_scores"][f"evolving_{r}_final"]
        vals = {1: (s_["rmse_over_sd"], e_["rmse_over_sd"]), 2: (cvd[f"static_{r}"]["pooled_rmse_over_sd"], cvd[f"evolving_{r}"]["pooled_rmse_over_sd"]),
                3: (s_["coverage_predictive"], e_["coverage_predictive"]), 4: (cvd[f"static_{r}"]["pooled_coverage"], cvd[f"evolving_{r}"]["pooled_coverage"])}
        for col, (a, b) in vals.items():
            out.append(("main", "Table 2", i, col, row.cells[col], f"{f3(a)} / {f3(b)}"))

    def effect_table(doc, t, resp, name, scale):
        hdr = [cell_text(c) for c in t.rows[0].cells]
        assert hdr[0] == "Coordinate", hdr
        st, ev = effects(V2, "static", resp), effects(V2, "evolving", resp)
        order = sorted(st, key=lambda k: st[k]["point_rank"])
        assert len(order) == len(t.rows) - 1, (name, len(order), len(t.rows))
        for i, (row, key) in enumerate(zip(t.rows[1:], order), start=1):
            out.append((doc, name, i, 0, row.cells[0], LABEL[key]))
            out.append((doc, name, i, 1, row.cells[1], g3(st[key]["expected_abs_effect"] * scale)))
            out.append((doc, name, i, 2, row.cells[2], rank_text(st[key])))
            out.append((doc, name, i, 3, row.cells[3], g3(ev[key]["expected_abs_effect"] * scale)))
            out.append((doc, name, i, 4, row.cells[4], rank_text(ev[key])))
        return order

    t3_order = effect_table("main", dm.tables[2], "rmst", "Table 3", 1.0)
    caps = [p.text for p in ds.paragraphs if p.text.startswith("Table S")]
    for cap in caps:
        for key, resp in SI_EFFECT.items():
            if key in cap and "Posterior expected absolute effects" in cap:
                idx = int(re.match(r"Table S(\d+)", cap).group(1)) - 1
                effect_table("si", ds.tables[idx], resp, cap[:8], 1e-3 if ("thousands of dollars" in cap or "$ thousands" in cap) else 1.0)
    # S7
    t = ds.tables[6]
    for i, row in enumerate(t.rows[1:], start=1):
        d = V2["controlled_duration"][f"{cell_text(row.cells[0]).lower()}_{MAP7[cell_text(row.cells[1])]}"]
        for j, k in ((2, "2h"), (3, "3h"), (4, "4h"), (5, "4h_minus_2h")):
            out.append(("si", "Table S7", i, j, row.cells[j], g3(d[k])))
    # S8, rows in the order of Table 3
    t = ds.tables[7]
    A8 = F["F_posterior_mean_effects"]
    assert len(t3_order) == len(t.rows) - 1
    for i, (row, key) in enumerate(zip(t.rows[1:], t3_order), start=1):
        out.append(("si", "Table S8", i, 0, row.cells[0], LABEL[key]))
        for j, (resp, k) in enumerate(S8_COLS, start=1):
            a = A8[f"static_{resp}"]["params"][key]["posterior_mean_abs_effect_8192"] * k
            b = A8[f"evolving_{resp}"]["params"][key]["posterior_mean_abs_effect_8192"] * k
            out.append(("si", "Table S8", i, j, row.cells[j], f"{g3(a)} / {g3(b)}"))
    return out


def interpretation_report(V2: dict, F: dict, dm) -> list[dict]:
    rep = []
    cvd = F["D_cross_validation"]
    for row in dm.tables[1].rows[1:]:
        r = MAP2[cell_text(row.cells[0])]
        s_, e_ = V2["holdout_scores"][f"static_{r}_final"], V2["holdout_scores"][f"evolving_{r}_final"]
        rep.append({"response": cell_text(row.cells[0]), "printed": cell_text(row.cells[5]), "holdout_meets_both": bool(s_["meets"] and e_["meets"]),
                    "cv_meets_static": cvd[f"static_{r}"].get("meets_error_criterion"), "cv_meets_evolving": cvd[f"evolving_{r}"].get("meets_error_criterion"),
                    "cv_static": cvd[f"static_{r}"]["pooled_rmse_over_sd"], "cv_evolving": cvd[f"evolving_{r}"]["pooled_rmse_over_sd"]})
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--control", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if not sha(SI_LIVE).startswith(SI_LIVE_SHA):
        raise SystemExit("REFUSING: the live SI has changed since 17:17; si_accepted.docx is no longer its accepted form")
    dm, ds = docx.Document(MAIN), docx.Document(SI_ACCEPTED)
    if a.control:
        V2, F = load("original")
        cells = build(V2, F, dm, ds)
        bad = [{"doc": d, "table": n, "row": i, "col": j, "printed": cell_text(c), "regenerated": t} for d, n, i, j, c, t in cells if cell_text(c) != t]
        rep = {"mode": "control (original fit)", "main_sha256": sha(MAIN), "si_accepted_sha256": sha(SI_ACCEPTED), "cells": len(cells), "mismatches": bad,
               "passes": not bad, "sources": {k: str(v) for k, v in FITS["original"].items()}}
        (H / "REGEN_CONTROL.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"cells": len(cells), "mismatches": len(bad), "first": bad[:8]}, indent=1, ensure_ascii=False))
        return 0 if not bad else 1
    V2, F = load("refit")
    cells = build(V2, F, dm, ds)
    changes = []
    for d, n, i, j, c, t in cells:
        old = cell_text(c)
        if old != t:
            changes.append({"doc": d, "table": n, "row": i, "col": j, "old": old, "new": t})
            set_cell(c, t)
    dm.save(H / "main_refit_tables.docx")
    ds.save(H / "si_refit_tables.docx")
    rep = {"mode": "apply (strict refit first_block_refit_tight_20261003_171442)", "main_base": str(MAIN), "main_base_sha256": sha(MAIN),
           "si_base": str(SI_ACCEPTED), "si_base_sha256": sha(SI_ACCEPTED), "sources": {k: str(v) for k, v in FITS["refit"].items()},
           "source_sha256": {k: sha(v) for k, v in FITS["refit"].items()}, "cells_regenerated": len(cells), "cells_changed": len(changes),
           "table2_interpretation_for_the_writer": interpretation_report(V2, F, dm), "changes": changes,
           "outputs": {"main": "main_refit_tables.docx", "si": "si_refit_tables.docx"}}
    (H / "TABLE_CHANGES.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    by = {}
    for ch in changes:
        by[ch["table"]] = by.get(ch["table"], 0) + 1
    print(json.dumps({"cells": len(cells), "changed": len(changes), "by_table": by}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
