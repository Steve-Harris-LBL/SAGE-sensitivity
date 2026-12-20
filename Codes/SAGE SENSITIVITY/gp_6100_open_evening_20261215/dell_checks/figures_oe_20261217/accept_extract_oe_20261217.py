"""Accepted view of the figure-only extracts, made in XML for rendering only (Word's own save hung on DELL-17 on 2026-12-17):
remove every w:del with its content and every paragraph-mark deletion marker, unwrap every w:ins, drop w:rPrChange/w:pPrChange."""
import zipfile
from pathlib import Path
from lxml import etree
H = Path(__file__).resolve().parent / "render"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
for name in ["companion_figures_oe_tracked_20261217_FIGURES_ONLY", "companion_SI_figures_oe_tracked_20261217_FIGURES_ONLY"]:
    z = zipfile.ZipFile(H / f"{name}.docx"); root = etree.fromstring(z.read("word/document.xml"))
    for el in list(root.iter(W + "rPrChange", W + "pPrChange")): el.getparent().remove(el)
    for el in list(root.iter(W + "del")): el.getparent().remove(el)
    for el in list(root.iter(W + "ins")):
        par = el.getparent()
        if par.tag == W + "rPr": par.remove(el); continue
        i = par.index(el)
        for c in reversed(list(el)): par.insert(i, c)
        par.remove(el)
    xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(H / f"{name}_XML_ACCEPTED.docx", "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist(): zo.writestr(info, xml if info.filename == "word/document.xml" else z.read(info.filename))
    print(name, "drawings left", len(list(root.iter(W + "drawing"))))
