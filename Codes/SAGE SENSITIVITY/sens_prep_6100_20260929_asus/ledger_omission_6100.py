# -*- coding: utf-8 -*-
"""One ledger row for the omission of the cycling rate slope from the 6,100 kWh sensitivity box (Sage 25, STEVE_ASUS, 2026-09-29).

Same refusals as ledger_prep_6100.py beside it: the ledger must end in a newline, the header must match, the id must be new.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found above " + str(start))


CODES = find_root(HERE)
LEDGER = CODES / "sage_paper_ledger.csv"
reg = [r["id"] for r in json.loads((HERE / "registry_rows_omission_6100_20260929.json").read_text(encoding="utf-8")) if r["id"].startswith("sens6100_")]
F = str(HERE.relative_to(CODES)).replace("\\", "/") + "/"
row = {"id": "sensitivity_6100_rate_slope_omitted_on_prior_evidence_20260929",
       "finding": ("Applying Steve's ruling of 2026-09-29 (decide omissions from the sensitivities already evaluated), the earlier evidence supports omitting one "
                   "candidate from the 6,100 kWh sensitivity box: the cycling rate slope, held at its source value. In the hybrid selection pilot it moved no response by "
                   "more than 1.7 percent of its tolerance in 24 of 24 paired comparisons, and the 6,100 kWh model uses the identical long-term cycling law and "
                   "coefficients; over every depth and every nominal rate up to 0.25 (the box reaches about 0.18) the slope moves the cycling stress factor by at most "
                   "0.25 percent of its anchor value, a calculation on the law alone. Every other candidate had an earlier effect well above its declared tolerance on at "
                   "least one response (manufacturing spread on the spread and fifth percentile, efficiency and price on revenue and life, the depth slope on revenue), "
                   "or, for the Gasper cycling exponent, no test at all and a large effect of the retired law's exponent. Ten coordinates remain; up to two calendar "
                   "shape directions, not yet defined, would reach the target of twelve."),
       "claim_sentence": "Not a claim sentence: design record for the sensitivity companion.",
       "numbers": "; ".join(sorted(reg)),
       "provenance": F + " (OMISSION_FROM_PRIOR_EVIDENCE_6100.md, OMISSION_EVIDENCE_6100.json, PROPOSED_BOX_6100.json)",
       "paper_section": "sensitivity companion Methods (design), pending the sensitivity lane's adoption and Steve's open choices",
       "status": "open: proposal to the sensitivity lane; price treatment, horizon and tolerances, and calendar shape directions await Steve",
       "date_found": "2026-09-29", "blocking": "no",
       "notes": "Ruling relayed in FROM-FAST-520. Evidence quoted from registered rows of the hybrid pilot (sage22-asus-0928) and the ticket 76 Morris screening. Written by Sage 25 on STEVE_ASUS."}
if not LEDGER.read_bytes().endswith(b"\n"):
    sys.exit("REFUSING: the ledger does not end in a newline")
with LEDGER.open(newline="", encoding="utf-8") as fh:
    rd = csv.reader(fh)
    header = next(rd)
    existing = {r[0] for r in rd if r}
if list(row) != header or row["id"] in existing:
    sys.exit("REFUSING: header differs or id exists")
with LEDGER.open("a", encoding="utf-8", newline="") as f:
    csv.DictWriter(f, fieldnames=header, quoting=csv.QUOTE_ALL, lineterminator="\n").writerow(row)
with LEDGER.open(newline="", encoding="utf-8") as fh:
    print("appended once:", [r[0] for r in csv.reader(fh) if r].count(row["id"]) == 1)
