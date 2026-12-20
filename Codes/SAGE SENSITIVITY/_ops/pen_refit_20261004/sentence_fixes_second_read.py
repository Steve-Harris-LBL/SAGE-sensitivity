# -*- coding: utf-8 -*-
r"""Build batch items for the six sentence corrections from the Asus's second read (relay FROM-FAST-569). Sensitivity 11, DELL-17, 2026-10-04.
Each old sentence must occur exactly once in exactly one paragraph of the draft; the item replaces that paragraph with the same text
except for the one sentence. Writes items_second_read_main.json and items_second_read_si.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import docx

H = Path(__file__).resolve().parent
FIX = {
    "main": [
        ("The emulators were refitted under a strict stopping rule after the registered fits were found to stop early, and the refit changed no holdout result and no leading rank.",
         "The emulators were refitted under a strict stopping rule after the registered fits were found to stop early, and the refit changed no holdout result and no rank among the six leading service-life coordinates.",
         "point 4: the abstract's claim is limited to what holds; the static operating-share diagnostic exchanged ranks 2 and 3"),
        ("Manufacturing spread ranks third for early retirement within a fleet, and discharge duration and calendar-loss scale lead the two revenue responses.",
         "Manufacturing spread ranks third for early retirement within a fleet. Calendar-loss scale, discharge duration, and container temperature lead mean revenue, and discharge duration and calendar-loss scale lead revenue per service year.",
         "the Asus's remark: under evolving prices container temperature ranks second for mean revenue"),
    ],
    "si": [
        ("Final-model hyperparameters are fitted by L-BFGS-B from three recorded starts, with a maximum of 150 iterations per start.",
         "Final-model hyperparameters are fitted by L-BFGS-B from three recorded starts. The registered fits allowed at most 150 iterations per start, and the reported fits allow 1,000.",
         "point 1: two iteration limits, each named"),
        ("Table S8 gives the former from the registered effect records.",
         "Table S8 gives the former from the effect records of the strict refit.",
         "point 2"),
        ("The fit log spans approximately 18.2 minutes for fitting and effect summaries on that machine.",
         "The log of the reported refit spans approximately 132 minutes for fitting and effect summaries on that machine, and that of the registered fits approximately 18.2 minutes.",
         "point 3: the refit log spans 131.7 minutes (Asus registry row sage27_refit_fit_log_span_minutes_20261004)"),
        ("In the registered fits every start ended on the relative-reduction criterion after 5 to 66 iterations, the two best starts of eight final models ended 8 to 104 units apart, and both revenue-per-service-year models stopped with all ten length scales equal to three significant figures.",
         "In the registered fits every start of the 78 fits ended on the relative-reduction criterion, and the starts of the 12 final models used 5 to 66 iterations. The two best starts of eight registered final models ended 8 to 104 units apart, and both registered revenue-per-service-year models stopped with all ten length scales equal to three significant figures.",
         "point 5: the scope of the 5 to 66 range named"),
    ],
}
for kind, fixes in FIX.items():
    d = docx.Document(H / f"{kind}_refit_draft.docx")
    items = []
    for old, new, why in fixes:
        hits = [p.text for p in d.paragraphs if old in p.text]
        if len(hits) != 1 or hits[0].count(old) != 1:
            raise SystemExit(f"REFUSING: {old[:50]!r} found {len(hits)} times")
        items.append({"old": re.sub(r"\s+", " ", hits[0]).strip(), "new": re.sub(r"\s+", " ", hits[0].replace(old, new)).strip(), "why": why})
    (H / f"items_second_read_{kind}.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(kind, len(items), "items")
