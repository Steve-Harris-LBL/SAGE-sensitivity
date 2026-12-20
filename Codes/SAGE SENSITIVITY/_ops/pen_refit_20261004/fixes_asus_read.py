# -*- coding: utf-8 -*-
r"""Corrections from the Asus's prose read (FROM-FAST-580) and its step-size check on the refit (FROM-FAST-579, registry rows
gp6100_refit_effect_stability_rmst_*_20261005). Sensitivity 11 (Claude, DELL-17), 2026-10-05. Same mechanism as fixes_independent_read.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import docx

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
from voice_gate import check_text  # noqa: E402

MAIN = [
 ("12", "A post hoc check of the registered fits found the restricted-mean-service-life effects stable to within 6.4% under changes of step, settings, draws, and seeds, and the point ranks did not change. That check covered only restricted mean service life, and it has not been repeated on the refit.",
        "A post hoc check of the refit found the restricted-mean-service-life effects stable to within 6.8% under changes of step, settings, draws, and seeds, and the point ranks did not change. The same check gave 6.4% for the registered fits, and it covered only restricted mean service life."),
 ("6", "The tabulated statistic includes the emulator's uncertainty about each local slope. For these four", "For these four"),
 ("7", "Both rerun fleets matched their stored tables byte for byte, and every check that paired runs shared their random draws held.", "Every check that paired runs shared their random draws held."),
 ("9", "and found it overstating 6, mostly among the weakest inputs.", "and indicated overstatement for 6, mostly among the weakest inputs."),
]
SI = [
 ("12", "A post hoc check on the two restricted-mean-service-life models of the registered fits varied the step between 0.0025 and 0.05, the evaluation settings, the number of draws, and the seeds. The effects changed by at most 6.4% and the point ranks did not change, although some rank intervals changed. The check covered only those two models, and it has not been repeated on the refit.",
        "A post hoc check on the two restricted-mean-service-life models varied the step between 0.0025 and 0.05, the evaluation settings, the number of draws, and the seeds. For the refit the effects changed by at most 6.8% and the point ranks did not change, although two rank intervals in the evolving scenario changed. For the registered fits the largest change was 6.4%. The check covered only those two models."),
 ("11", "Required simulator checks include calendar-loss sweeps at fixed other inputs and common random streams, together with paired perturbations at all-survivor settings selected from fleet records and near their boundary.",
        "The calendar-loss sweeps at fixed other inputs and common random streams, and the paired perturbations at all-survivor settings selected from fleet records and near their boundary, are reported in Section S14."),
 ("10", "A second reconstruction with separately written code reproduced every refit value in Tables 2 to 4 and S3 to S8 and the design values in Table 1.",
        "A second check with separately written code reproduced every printed value in Tables 1 to 4 and S3 to S8 from the design, the fleet records, and the saved refit models."),
 ("13", "2 groups had exactly zero observed variance and received no verdict, and 0 were unavailable.",
        "2 groups had exactly zero observed variance and received no verdict, and 0 were unavailable. The measured variance was a few hundred-thousandths of a square year, which corresponds to standard deviations below 0.01 year, so the understatement is small in absolute terms."),
]


def apply(path: Path, fixes: list, log: list, kind: str) -> None:
    d = docx.Document(path)
    for finding, old, new in fixes:
        own = new.replace(old.split(" The measured")[0], "") if finding == "13" else new
        if finding != "13":
            check_text(new)
        else:
            check_text(own.strip())
        hits = [p for p in d.paragraphs if old in p.text]
        if len(hits) != 1 or hits[0].text.count(old) != 1:
            raise SystemExit(f"REFUSING ({kind}, finding {finding}): found in {len(hits)} paragraphs")
        p = hits[0]
        if len(p.runs) != 1 or "w:fldChar" in p._p.xml:
            raise SystemExit(f"REFUSING ({kind}, finding {finding}): not one plain run")
        p.runs[0].text = p.runs[0].text.replace(old, new)
        log.append({"doc": kind, "asus_finding": finding, "old": old, "new": new})
    d.save(path)


log: list = []
apply(H / "main_refit_draft.docx", MAIN, log, "main")
apply(H / "si_refit_draft.docx", SI, log, "si")
(H / "FIXES_ASUS_READ.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(log), "corrections applied")
