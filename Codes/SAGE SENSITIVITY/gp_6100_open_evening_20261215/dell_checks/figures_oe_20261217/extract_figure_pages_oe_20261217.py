"""Word cannot export the whole tracked companion to PDF in reasonable time (killed after 36 min on DELL-17, 2026-12-17).
So for rendering only: build render/<doc>_FIGURES_ONLY.docx from each tracked copy, keeping the figure paragraphs (with the
tracked w:del/w:ins exactly as in the copy) and their caption paragraphs, plus the body's final sectPr; every other body
element removed. Every other package part is copied unchanged. These extracts are for looking at only."""
import io, zipfile, re
from pathlib import Path
from lxml import etree
H = Path(__file__).resolve().parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
for name in ["companion_figures_oe_tracked_20261217", "companion_SI_figures_oe_tracked_20261217"]:
    z = zipfile.ZipFile(H / f"{name}.docx"); root = etree.fromstring(z.read("word/document.xml")); body = root.find(W + "body")
    keep = set()
    kids = list(body)
    for i, el in enumerate(kids):
        if el.tag == W + "p" and el.find(".//" + W + "drawing") is not None:
            keep.add(i)
            for j in range(i + 1, min(i + 4, len(kids))):  # the caption follows within three paragraphs
                t = "".join(x.text or "" for x in kids[j].iter(W + "t"))
                if re.match(r"\s*Figure S?\d+\.", t): keep.update(range(i + 1, j + 1)); break
    for i, el in enumerate(kids):
        if i not in keep and el.tag != W + "sectPr": body.remove(el)
    xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(H / "render" / f"{name}_FIGURES_ONLY.docx", "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            zo.writestr(info, xml if info.filename == "word/document.xml" else z.read(info.filename))
    print(name, "kept body elements", sorted(keep))
