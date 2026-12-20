"""Accepted-view text of every paragraph that is a figure caption or mentions a figure, in the copied live documents. Writes CAPTIONS.json."""
import json, re, zipfile
from pathlib import Path
from lxml import etree
H = Path(__file__).resolve().parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def ptext(p, view):
    out = []
    for el in p.iter():
        anc = [a.tag for a in el.iterancestors()]
        if view == "accepted" and W + "del" in anc: continue
        if view == "rejected" and W + "ins" in anc: continue
        if el.tag == W + "t" or (view == "rejected" and el.tag == W + "delText"): out.append(el.text or "")
        if el.tag == W + "delText" and view == "accepted": pass
    return "".join(out)
res = {}
for tag, f in [("main", "source/live_main_8167ec8f.docx"), ("si", "source/live_si_e7e58edc.docx")]:
    root = etree.fromstring(zipfile.ZipFile(H / f).read("word/document.xml"))
    rows = []
    for i, p in enumerate(root.iter(W + "p")):
        t = ptext(p, "accepted")
        if re.search(r"\bFig(ure|\.)?\s*S?\d", t):
            rows.append({"para": i, "is_caption": bool(re.match(r"\s*Figure S?\d+\.", t)), "has_tracked": p.find(".//" + W + "ins") is not None or p.find(".//" + W + "del") is not None, "text": t})
    res[tag] = rows
(H / "CAPTIONS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
for tag, rows in res.items():
    for r in rows:
        print(f"[{tag} p{r['para']} cap={r['is_caption']} tracked={r['has_tracked']}] {r['text']}\n")
