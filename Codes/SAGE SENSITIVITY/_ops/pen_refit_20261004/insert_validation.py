# -*- coding: utf-8 -*-
r"""Insert the simulator validation into the working drafts (Sensitivity 11, DELL-17, 2026-10-05).

Main: a new Section 3.4 before the Discussion heading, and the Discussion sentence that awaited the checks replaced.
SI: a new Section S14 before the references (which become S15), with Table S9 (the 20 primary comparisons) built from Table S7's
table element, the 20 frozen primary sentences, the registered predictions, and the remaining readings.
The frozen sentences come from VALIDATION_TEXT.json (validation_text.py) and are not passed through the voice check, because their
wording was fixed before the run; every sentence written here is checked. Census must change only by what is inserted.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import docx
from docx.text.paragraph import Paragraph

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
from voice_gate import check_text  # noqa: E402

V = json.loads((H / "VALIDATION_TEXT.json").read_text(encoding="utf-8"))
REP = json.loads((H.parents[1] / "gp_6100_total_loss_20260929" / "asus_lane_sage27" / "validation_report" / "VALIDATION_REPORT_20261005_155301.json").read_text(encoding="utf-8"))
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def g3(v: float) -> str:
    s = f"{v:#.3g}"
    return s.rstrip(".")


def census(d):
    x = d.element.xml
    return (len(d.paragraphs), len(d.tables), x.count("<m:oMath"), x.count("<w:drawing"), x.count("w:fldChar"))


def clone_after(anchor_el, template_p, text, parent):
    new = copy.deepcopy(template_p._p)
    for r in new.findall(f".//{W}r")[1:]:
        r.getparent().remove(r)
    anchor_el.addnext(new)
    p = Paragraph(new, parent)
    p.runs[0].text = text
    return p


def only(d, pred, what):
    hits = [p for p in d.paragraphs if pred(p.text)]
    if len(hits) != 1:
        raise SystemExit(f"REFUSING: {what} found {len(hits)} times")
    return hits[0]


high = [r for r in V["rows"] if r["reading"] == "emulator high"]
exp_static = next(r for r in V["rows"] if r["arm"] == "static" and r["coordinate"] == "cycle_exponent")
gap = exp_static["L"] - exp_static["S"]
OWN_MAIN = [
    "After the refit, 710 further fleets tested the emulators against the simulator, mostly at settings the emulators had not seen. The design, the scoring code, and the sentences that report each outcome were fixed before the fleets ran (Supplementary Section S14).",
    "All 710 fleets completed. Both rerun fleets matched their stored tables byte for byte, and every check that paired runs shared their random draws held.",
    f"Five of the six discrepancies concern inputs among the four lowest-ranked in Table 3. The sixth is the cycling exponent under static prices, whose simulator value lay {gap:.2f} year below the lower end of the interval. In all six the emulator's value exceeded the simulator's.",
    "The measured variance of restricted mean service life across environments was a few hundred-thousandths of a square year, which corresponds to standard deviations below 0.01 year, so the understatement by the noise constant is small in absolute terms.",
]
DISC_OLD = "Their final quantitative interpretation awaits direct simulator checks of the local effects at new settings."
DISC_NEW = "Direct simulator checks at new settings were compatible with the emulator in 14 of 20 comparisons, including every leading effect except the cycling exponent under static prices, and showed overstatement in the other six (Section 3.4)."
for t in OWN_MAIN + [DISC_NEW]:
    check_text(t)

m = docx.Document(H / "main_refit_draft.docx")
c0 = census(m)
disc_head = only(m, lambda t: t.strip() == "4. DISCUSSION AND CONCLUSIONS", "the Discussion heading")
h33 = only(m, lambda t: t.strip() == "3.3 Scenario and duration comparisons", "the 3.3 heading")
body = only(m, lambda t: t.startswith("The training design contains 200 settings"), "a body paragraph of 3.3")
if "w:fldChar" in body._p.xml or len(body.runs) != 1:
    raise SystemExit("REFUSING: body template not a plain single run")
head = copy.deepcopy(h33._p)
disc_head._p.addprevious(head)
hp = Paragraph(head, disc_head._parent)
for r in hp.runs[1:]:
    r._r.getparent().remove(r._r)
hp.runs[0].text = "3.4 Direct simulator checks of the emulators"
paras = [OWN_MAIN[0] + " " + OWN_MAIN[1], V["accounting"] + " " + V["directional"] + " " + OWN_MAIN[2],
         V["sweeps"] + " " + V["sweep_emulator"] + " " + V["plateau"], " ".join(V["predictions"]) + " " + V["noise"] + " " + OWN_MAIN[3]]
anchor = hp._p
for t in paras:
    anchor = clone_after(anchor, body, t, disc_head._parent)._p
dp = only(m, lambda t: DISC_OLD in t, "the Discussion sentence")
if len(dp.runs) != 1:
    raise SystemExit("REFUSING: Discussion paragraph not a single run")
dp.runs[0].text = dp.runs[0].text.replace(DISC_OLD, DISC_NEW)
c1 = census(m)
assert c1 == (c0[0] + 1 + len(paras),) + c0[1:], (c0, c1)
m.save(H / "main_refit_draft.docx")

# ---- SI
OWN_SI = [
    "This section reports the direct comparison of the strict-refit emulators with the simulator. The protocol, the design of 710 fleets, the scoring code, and the manuscript sentences for every outcome were frozen before the first fleet ran. The validation is post hoc with respect to the original campaign.",
    "The primary comparisons use restricted mean service life, all ten inputs, and both price scenarios. At each prespecified location a pair of fleets differs only in one input, and the simulator's finite-difference slope is compared with the emulator's posterior distribution of the same statistic at the identical pairs.",
    "Calendar-loss scale and the degradation-price ratio were repeated in three environments at all six locations, the depth-slope multiplier, efficiency, and manufacturing spread at three locations, and manufacturing spread also in three fleets. The other five inputs have one environment at each location. Table S9 gives every comparison.",
]
for t in OWN_SI:
    check_text(t)
si = docx.Document(H / "si_refit_draft.docx")
s0 = census(si)
ref = only(si, lambda t: t.strip() == "S14. Supplementary references", "the references heading")
tmpl = only(si, lambda t: t.startswith("These projections show how the observed response"), "a body paragraph")
cap_tmpl = only(si, lambda t: t.startswith("Table S7. Controlled duration comparison"), "the Table S7 caption")
head = copy.deepcopy(ref._p)
ref._p.addprevious(head)
hp = Paragraph(head, ref._parent)
for r in hp.runs[1:]:
    r._r.getparent().remove(r._r)
hp.runs[0].text = "S14. Direct simulator validation"
ref.runs[0].text = "S15. Supplementary references"
for r in ref.runs[1:]:
    r._r.getparent().remove(r._r)
anchor = hp._p
for t in OWN_SI:
    anchor = clone_after(anchor, tmpl, t, ref._parent)._p
cap_text = ("Table S9. The 20 primary validation comparisons for restricted mean service life with the strict-refit emulator. Simulator: mean absolute finite-difference slope "
            "(duration: two-to-four-hour contrast), in years per full normalized range. Emulator: posterior mean and central 90% interval of the same statistic at the identical pairs.")
check_text(cap_text)
anchor = clone_after(anchor, cap_tmpl, cap_text, ref._parent)._p
t7 = si.tables[6]
tbl = copy.deepcopy(t7._tbl)
anchor.addnext(tbl)
anchor = tbl
from docx.table import Table
T = Table(tbl, ref._parent)
rows = T.rows
while len(T.rows) > 2:
    T._tbl.remove(T.rows[-1]._tr)
body_tr = T.rows[1]._tr
for _ in range(19):
    T._tbl.append(copy.deepcopy(body_tr))


def setc(cell, text):
    p = cell.paragraphs[0]
    if not p.runs:
        p.add_run(text)
    else:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)


for c, h in zip(T.rows[0].cells, ["Input", "Scenario", "Simulator design", "Simulator", "Emulator mean [90% interval]", "Reading"]):
    setc(c, h)
for row, r in zip(T.rows[1:], V["rows"]):
    design = ("3 environments and 3 fleets" if r["fleet_replicates"] else "3 environments") + f", {r['locations']} locations" if r["statistic"] != "one environment" else "1 environment, 6 locations"
    vals = [r["name"][0].upper() + r["name"][1:], r["arm"].capitalize(), design, g3(r["S"]), f"{g3(r['posterior_mean'])} [{g3(r['L'])}, {g3(r['U'])}]",
            "Emulator high" if r["reading"] == "emulator high" else "Consistent"]
    for c, v in zip(row.cells, vals):
        setc(c, v)
after_table = clone_after(anchor, tmpl, "The 20 primary readings, in the wording fixed before the run, follow.", ref._parent)
check_text(after_table.text)
anchor = after_table._p
for r in V["rows"]:
    anchor = clone_after(anchor, tmpl, r["sentence"], ref._parent)._p
tail = [V["accounting"].replace("Supplementary Table S9", "Table S9") + " " + V["directional"],
        V["sweeps"] + " " + V["sweep_emulator"] + " " + V["sweep_coverage"],
        V["plateau"] + " " + " ".join(V["predictions"]),
        V["noise"]]
st = REP["V4b_step_pairs"]
own_tail = (f"For step stability, the restricted-mean-service-life slopes at half-widths 0.01 and 0.02 met the prespecified tolerance relative to 0.05 in {st['step_stable_rmst']} of {st['items']} tested items. "
            f"The operating-share slopes met it in {st['step_stable_frac_op']} of {st['items']}; the other four are the calendar-loss scale at two transition locations in each scenario, where the share changes by hundredths.")
check_text(own_tail.split(". ")[0] + ".")
tail.append(own_tail)
for t in tail:
    anchor = clone_after(anchor, tmpl, t, ref._parent)._p
s1 = census(si)
added = 1 + len(OWN_SI) + 1 + 1 + 20 + len(tail)
assert s1 == (s0[0] + added, s0[1] + 1) + s0[2:], (s0, s1, added)
si.save(H / "si_refit_draft.docx")
print("main: section 3.4 with", len(paras), "paragraphs; SI: S14 with", added, "paragraphs and Table S9")
