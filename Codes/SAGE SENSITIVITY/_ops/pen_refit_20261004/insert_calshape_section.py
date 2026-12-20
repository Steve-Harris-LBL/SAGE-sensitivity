# -*- coding: utf-8 -*-
r"""Insert the calendar-shape screen into the working drafts (Sensitivity 11, DELL-17, 2026-10-05). Framing-independent parts only:
SI Section S13 (methods and results; the references become S14), one Discussion paragraph, and pointers in main Sections 2.1 and Table 1's
caption. The abstract sentence waits for Steve's choice between framings A and B.

Text sources: calendar_shape_20261003/v2/SI_TEXT_PROPOSAL_methods.md (methods, written before results) and
TEXT_PROPOSAL_results_and_framing.md (results and Discussion). Every sentence passes voice_gate.check_text; the census of each draft
(paragraphs, equations, drawings, field characters) must change only by the paragraphs inserted.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import docx

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
from voice_gate import check_text  # noqa: E402

V2 = H.parent / "calendar_shape_20261003" / "v2"


def paras(md: Path, start: str, stop: str | None) -> list[str]:
    t = md.read_text(encoding="utf-8")
    t = t[t.index(start) + len(start):]
    if stop:
        t = t[:t.index(stop)]
    out = [re.sub(r"\s+", " ", b).strip() for b in t.split("\n\n")]
    return [b for b in out if b and not b.startswith("#") and not b.startswith("---")]


methods = paras(V2 / "SI_TEXT_PROPOSAL_methods.md", "## Sx. A test of the fixed calendar shape", None)
methods[0] = methods[0].replace("The rankings of Section 4 are therefore conditional", "The rankings of Section 3 are therefore conditional")
results = paras(V2 / "TEXT_PROPOSAL_results_and_framing.md", "## SI results paragraphs (the same under either framing)", "## Framing A")
fr = (V2 / "TEXT_PROPOSAL_results_and_framing.md").read_text(encoding="utf-8")
disc = re.search(r'Discussion, a paragraph after the one on the leading coordinates:\n"(.*?)"\n', fr, re.S).group(1)
disc = re.sub(r"\s+", " ", disc).strip()
SI_BODY = methods + results
assert len(methods) == 7 and len(results) == 3, (len(methods), len(results))
for t in SI_BODY + [disc]:
    check_text(t)


def census(d):
    x = d.element.xml
    return (len(d.paragraphs), x.count("<m:oMath"), x.count("<w:drawing"), x.count("w:fldChar"))


def clone_after(anchor, template, text):
    new = copy.deepcopy(template._p)
    for r in new.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r")[1:]:
        r.getparent().remove(r)
    anchor._p.addnext(new)
    p = docx.text.paragraph.Paragraph(new, anchor._parent)
    p.runs[0].text = text
    return p


def only(d, pred, what):
    hits = [p for p in d.paragraphs if pred(p.text)]
    if len(hits) != 1:
        raise SystemExit(f"REFUSING: {what} found {len(hits)} times")
    return hits[0]


# ---- SI
si = docx.Document(H / "si_refit_draft.docx")
c0 = census(si)
ref = only(si, lambda t: t.strip() == "S13. Supplementary references", "the references heading")
body_template = only(si, lambda t: t.startswith("These projections show how the observed response"), "a body paragraph of S12")
if len(body_template.runs) < 1:
    raise SystemExit("REFUSING: template has no run")
head = copy.deepcopy(ref._p)
ref._p.addprevious(head)
hp = docx.text.paragraph.Paragraph(head, ref._parent)
for r in hp.runs[1:]:
    r._r.getparent().remove(r._r)
hp.runs[0].text = "S13. Calendar-shape screen"
ref.runs[0].text = "S14. Supplementary references"
for r in ref.runs[1:]:
    r._r.getparent().remove(r._r)
anchor = hp
for t in SI_BODY:
    anchor = clone_after(anchor, body_template, t)
c1 = census(si)
assert c1 == (c0[0] + 1 + len(SI_BODY), c0[1], c0[2], c0[3]), (c0, c1)
si.save(H / "si_refit_draft.docx")

# ---- main
m = docx.Document(H / "main_refit_draft.docx")
c0 = census(m)
lead = only(m, lambda t: t.startswith("Within the adopted laws and ranges, calendar-loss magnitude dominates"), "the Discussion's first paragraph")
if "w:fldChar" in lead._p.xml:
    raise SystemExit("REFUSING: the template paragraph holds a field")
clone_after(lead, lead, disc)
p22 = only(m, lambda t: "The calendar-law shape and cycling rate coefficient are held at their adopted fitted values." in t, "the Section 2.1 sentence")
if len(p22.runs) != 1 or "w:fldChar" in p22._p.xml:
    raise SystemExit("REFUSING: the Section 2.1 paragraph is not a single plain run")
add = " A separate screen tests the choice for the calendar law (Section 4 and Supplementary Section S13)."
check_text(add.strip())
p22.runs[0].text = p22.runs[0].text + add
c1 = census(m)
assert c1 == (c0[0] + 1, c0[1], c0[2], c0[3]), (c0, c1)
m.save(H / "main_refit_draft.docx")
print("inserted:", len(SI_BODY), "SI paragraphs and a heading; 1 Discussion paragraph; 1 sentence in Section 2.1")
