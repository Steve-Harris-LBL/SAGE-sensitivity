# -*- coding: utf-8 -*-
"""Verify the tracked figure replacement in the two output copies. Writes VERIFY.json.
Checks: python-docx opens; rejecting this script's revisions gives back the source document.xml exactly (canonical bytes);
accepted- and rejected-view text unchanged against the source; every new media part equals its new PNG; all revision
authors are "Claude (DELL-17)"; no duplicate revision w:id, docPr id, anchorId or relationship id; one w:del and one
w:ins per figure; the deleted drawing is the old image and the inserted one the new image, with identical extents."""
import hashlib, io, json, re, subprocess, sys, zipfile
from collections import Counter
from pathlib import Path
from lxml import etree
import docx
H = Path(__file__).resolve().parent
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main", "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"}
W = "{%s}" % NS["w"]; R = "{%s}" % NS["r"]
sha = lambda b: hashlib.sha256(b).hexdigest()
log = json.loads((H / "INSERT_LOG.json").read_text(encoding="utf-8"))
VAL = Path(r"C:\Users\harri\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\local-agent-mode-sessions\skills-plugin\ceeb7ffa-fdfa-4072-b62b-7cce0e5cd069\39a0cdda-0f51-4750-844b-59de75bd2a58\skills\docx\scripts\office\validate.py")
def text(root, view):
    out = []
    for p in root.iter(W + "p"):
        s = []
        for el in p.iter(W + "t", W + "delText"):
            anc = {a.tag for a in el.iterancestors()}
            if view == "accepted" and (W + "del" in anc or el.tag == W + "delText"): continue
            if view == "rejected" and W + "ins" in anc: continue
            s.append(el.text or "")
        out.append("".join(s))
    return out
res = {}
for dst, rec in log["docs"].items():
    r = {}
    out_b, src_b = (H / dst).read_bytes(), (H / rec["source"]).read_bytes()
    zo, zs = zipfile.ZipFile(io.BytesIO(out_b)), zipfile.ZipFile(io.BytesIO(src_b))
    try: d = docx.Document(str(H / dst)); r["python_docx_opens"] = True; r["python_docx_paragraphs"] = len(d.paragraphs); r["python_docx_inline_shapes"] = len(d.inline_shapes)
    except Exception as e: r["python_docx_opens"] = False; r["python_docx_error"] = repr(e)
    o, s = etree.fromstring(zo.read("word/document.xml")), etree.fromstring(zs.read("word/document.xml"))
    mine = {f["del_id"] for f in rec["figures"]} | {f["ins_id"] for f in rec["figures"]}
    # reject only my revisions
    rj = etree.fromstring(zo.read("word/document.xml"))
    for el in list(rj.iter(W + "ins", W + "del")):
        if el.get(W + "id") not in mine: continue
        par = el.getparent(); i = par.index(el)
        if el.tag == W + "ins": par.remove(el)
        else:
            for c in reversed(list(el)): par.insert(i, c)
            par.remove(el)
    r["reject_mine_equals_source_xml"] = etree.tostring(rj, method="c14n") == etree.tostring(s, method="c14n")
    r["accepted_text_unchanged"] = text(o, "accepted") == text(s, "accepted")
    r["rejected_text_unchanged"] = text(o, "rejected") == text(s, "rejected")
    r["paragraph_count_unchanged"] = len(list(o.iter(W + "p"))) == len(list(s.iter(W + "p")))
    rels = {x.get("Id"): x.get("Target") for x in etree.fromstring(zo.read("word/_rels/document.xml.rels"))}
    figs = []
    for f in rec["figures"]:
        dl = [e for e in o.iter(W + "del") if e.get(W + "id") == f["del_id"]]; ins = [e for e in o.iter(W + "ins") if e.get(W + "id") == f["ins_id"]]
        ok = len(dl) == 1 and len(ins) == 1 and ins[0].getprevious() is dl[0]
        bd, bi = dl[0].find(".//a:blip", NS).get(R + "embed"), ins[0].find(".//a:blip", NS).get(R + "embed")
        old_bytes, new_bytes = zo.read("word/" + rels[bd]), zo.read("word/" + rels[bi])
        ed, ei = dl[0].find(".//wp:extent", NS).attrib, ins[0].find(".//wp:extent", NS).attrib
        figs.append({"new_part": f["new_part"], "adjacent_del_then_ins": ok, "deleted_is_old_image": sha(old_bytes) == f["old_sha256"],
                     "inserted_is_new_png": sha(new_bytes) == sha((H / f["new_png"]).read_bytes()) == f["new_sha256"],
                     "extent_identical": dict(ed) == dict(ei), "docPr_name_kept": dl[0].find(".//wp:docPr", NS).get("name") == ins[0].find(".//wp:docPr", NS).get("name")})
    r["figures"] = figs
    r["authors"] = sorted({e.get(W + "author") for e in o.iter() if e.get(W + "author")})
    rev_ids = [e.get(W + "id") for e in o.iter(W + "ins", W + "del", W + "moveFrom", W + "moveTo", W + "rPrChange", W + "pPrChange", W + "sectPrChange", W + "tblPrChange", W + "trPrChange", W + "tcPrChange", W + "numberingChange")]
    r["duplicate_revision_ids"] = [k for k, v in Counter(rev_ids).items() if v > 1]
    r["duplicate_docPr_ids"] = [k for k, v in Counter(e.get("id") for e in o.iter("{%s}docPr" % NS["wp"])).items() if v > 1]
    r["duplicate_anchorIds"] = [k for k, v in Counter(e.get("{%s}anchorId" % NS["wp14"]) for e in o.iter() if e.get("{%s}anchorId" % NS["wp14"])).items() if v > 1]
    r["duplicate_rel_ids"] = [k for k, v in Counter(x.get("Id") for x in etree.fromstring(zo.read("word/_rels/document.xml.rels"))).items() if v > 1]
    r["parts_other_than_document_rels_and_new_media_unchanged"] = all(zo.read(n) == zs.read(n) for n in zs.namelist() if n not in ("word/document.xml", "word/_rels/document.xml.rels") and not n.endswith("/"))
    v = subprocess.run([sys.executable, str(VAL), str(H / dst), "--original", str(H / rec["source"]), "--author", "Claude (DELL-17)"], capture_output=True, text=True, cwd=str(VAL.parent))
    r["validator"] = {"returncode": v.returncode, "stdout": v.stdout[-3000:], "stderr": v.stderr[-2000:]}
    res[dst] = r
(H / "VERIFY.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
