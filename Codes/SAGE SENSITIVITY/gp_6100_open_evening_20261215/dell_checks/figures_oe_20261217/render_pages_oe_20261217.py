"""Render the PDF pages that carry a figure caption (Figure 1-3, S1, S2) to PNG with fitz, from the Word-exported PDFs in render/."""
import json, re
from pathlib import Path
import fitz
H = Path(__file__).resolve().parent / "render"
res = {}
for pdf in sorted(H.glob("*.pdf")):
    d = fitz.open(pdf); pages = []
    for i, pg in enumerate(d):
        t = pg.get_text()
        caps = re.findall(r"Figure (S?\d)\. ", t)
        imgs = len(pg.get_images())
        if True:
            pages.append({"page": i + 1, "captions": caps, "images_on_page": imgs})
            pg.get_pixmap(dpi=110).save(H / f"{pdf.stem}_p{i+1:02d}.png")
    res[pdf.name] = {"n_pages": len(d), "figure_pages": pages}
(H / "RENDERS.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
