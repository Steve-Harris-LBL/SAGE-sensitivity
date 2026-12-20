# -*- coding: utf-8 -*-
"""Replace the five figure images in COPIES of the live documents as tracked changes by "Claude (DELL-17)":
the old drawing's run wrapped in w:del, the new drawing (same extent, same docPr name and alt text) in w:ins right after it.
Input: source/live_*.docx (copies; live sha256 guarded). Output: companion_figures_oe_tracked_20261217.docx and
companion_SI_figures_oe_tracked_20261217.docx in this folder. Never writes the live documents. DELL-17, 2026-12-17."""
import copy, datetime as dt, hashlib, io, json, random, re, zipfile
from pathlib import Path
from lxml import etree
from PIL import Image
H = Path(__file__).resolve().parent
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main", "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing", "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}
W = "{%s}" % NS["w"]; R = "{%s}" % NS["r"]; WP14 = "{%s}" % NS["wp14"]
AUTHOR = "Claude (DELL-17)"
DATE = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
sha = lambda b: hashlib.sha256(b).hexdigest()
JOBS = [("source/live_main_8167ec8f.docx", "8167ec8ffd104cb44a0a35c0ff95790f3f65cf2c8e2607771ea5216bcf4ab084", "companion_figures_oe_tracked_20261217.docx",
         [("media/image1.png", "new_figures/main_Figure1_effects_oe_20261217.png"), ("media/image2.png", "new_figures/main_Figure2_calendar_oe_20261217.png"),
          ("media/image3.png", "new_figures/main_Figure3_pairs_oe_20261217.png")]),
        ("source/live_si_e7e58edc.docx", "e7e58edcf4008deedbde149815a5a002d712e70db771ead8dfbb470b62b57fef", "companion_SI_figures_oe_tracked_20261217.docx",
         [("media/image1.png", "new_figures/SI_FigureS1_holdout_oe_20261217.png"), ("media/image2.png", "new_figures/SI_FigureS2_projections_oe_20261217.png")])]
random.seed(20261217)
log = {"author": AUTHOR, "date": DATE, "docs": {}}
for src, guard, dst, figs in JOBS:
    raw = (H / src).read_bytes(); assert sha(raw) == guard, src
    z = zipfile.ZipFile(io.BytesIO(raw))
    doc = etree.fromstring(z.read("word/document.xml")); rels = etree.fromstring(z.read("word/_rels/document.xml.rels"))
    rid_of = {r.get("Target"): r.get("Id") for r in rels}
    used_ids = [int(e.get(W + "id")) for e in doc.iter() if e.get(W + "id") is not None and re.fullmatch(r"-?\d+", e.get(W + "id"))]
    next_id = max(used_ids) + 1
    docpr_ids = [int(e.get("id")) for e in doc.iter("{%s}docPr" % NS["wp"])]; next_docpr = max(docpr_ids) + 1
    rids = {r.get("Id") for r in rels}; anchors = {e.get(WP14 + "anchorId") for e in doc.iter() if e.get(WP14 + "anchorId")}
    media_names = {n for n in z.namelist() if n.startswith("word/media/")}
    new_parts, entries = {}, []
    for k, (target, newpng) in enumerate(figs, 1):
        rid_old = rid_of[target]
        blips = [b for b in doc.iter("{%s}blip" % NS["a"]) if b.get(R + "embed") == rid_old]; assert len(blips) == 1, (target, len(blips))
        drawing = next(a for a in blips[0].iterancestors() if a.tag == W + "drawing"); run = drawing.getparent(); assert run.tag == W + "r"
        assert not [a for a in run.iterancestors() if a.tag in (W + "ins", W + "del")], "drawing already inside a revision"
        assert len([c for c in run if c.tag != W + "rPr"]) == 1, "run holds more than the drawing"
        png = (H / newpng).read_bytes()
        old_px, new_px = Image.open(io.BytesIO(z.read("word/" + target))).size, Image.open(io.BytesIO(png)).size
        # new media part and relationship
        n = 1
        while f"word/media/image_oe_{n}.png" in media_names or f"word/media/image_oe_{n}.png" in new_parts: n += 1
        part = f"word/media/image_oe_{n}.png"; new_parts[part] = png
        rid_new = "rIdOE%d" % k
        while rid_new in rids: rid_new += "x"
        rids.add(rid_new)
        rel = etree.SubElement(rels, "{%s}Relationship" % NS["pr"]); rel.set("Id", rid_new)
        rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"); rel.set("Target", part[len("word/"):])
        # new run: deep copy of the old run, re-pointed
        new_run = copy.deepcopy(run)
        nb = [b for b in new_run.iter("{%s}blip" % NS["a"])]; assert len(nb) == 1; nb[0].set(R + "embed", rid_new)
        ext = new_run.find(".//wp:extent", NS); cx, cy = int(ext.get("cx")), int(ext.get("cy"))
        if new_px != old_px:  # keep width, follow the new aspect ratio (not expected: pixel sizes match)
            cy = int(round(cx * new_px[1] / new_px[0])); ext.set("cy", str(cy))
            for e in new_run.iter("{%s}ext" % NS["a"]): e.set("cy", str(cy))
        dp = new_run.find(".//wp:docPr", NS); old_dp = dict(dp.attrib); dp.set("id", str(next_docpr)); next_docpr += 1
        inline = new_run.find(".//wp:inline", NS)
        for att in ("anchorId", "editId"):
            if inline.get(WP14 + att) is not None:
                while True:
                    v = "%08X" % random.randrange(0x10000000, 0x7FFFFFFF)
                    if v not in anchors: break
                anchors.add(v); inline.set(WP14 + att, v)
        # wrap
        idx = run.getparent().index(run); par = run.getparent()
        d = etree.Element(W + "del"); d.set(W + "id", str(next_id)); d.set(W + "author", AUTHOR); d.set(W + "date", DATE); next_id += 1
        i = etree.Element(W + "ins"); i.set(W + "id", str(next_id)); i.set(W + "author", AUTHOR); i.set(W + "date", DATE); next_id += 1
        par.remove(run); d.append(run); i.append(new_run); par.insert(idx, d); par.insert(idx + 1, i)
        entries.append({"old_part": "word/" + target, "old_sha256": sha(z.read("word/" + target)), "old_rId": rid_old, "new_part": part, "new_rId": rid_new,
                        "new_png": newpng, "new_sha256": sha(png), "old_px": old_px, "new_px": new_px, "extent_emu": [cx, cy], "extent_changed": new_px != old_px,
                        "docPr_old": old_dp, "docPr_new": dict(dp.attrib), "alt_text_descr": old_dp.get("descr"), "alt_text_title": old_dp.get("title"),
                        "del_id": d.get(W + "id"), "ins_id": i.get(W + "id")})
    xml = etree.tostring(doc, xml_declaration=True, encoding="UTF-8", standalone=True)
    relsx = etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(H / dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            if info.filename.endswith("/"): continue
            data = xml if info.filename == "word/document.xml" else relsx if info.filename == "word/_rels/document.xml.rels" else z.read(info.filename)
            zo.writestr(info, data)
        for p, b in new_parts.items(): zo.writestr(p, b)
    log["docs"][dst] = {"source": src, "source_sha256": guard, "output_sha256": sha((H / dst).read_bytes()), "figures": entries}
(H / "INSERT_LOG.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
print(json.dumps(log, indent=1)[:3000])
