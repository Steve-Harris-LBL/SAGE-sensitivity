# -*- coding: utf-8 -*-
r"""Replace Figures 1 and 2 of the working copy main_refit_draft.docx with the refit images, in place. Sensitivity 11, DELL-17, 2026-10-04.

Each image part is replaced only if its current bytes are exactly the original figure the pen holder inserted on 2026-10-03; the
displayed height is rescaled to the new image's aspect ratio at the same width. Figure 3 (simulator records) is left alone.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import docx
from docx.oxml.ns import qn
from PIL import Image

H = Path(__file__).resolve().parent
DOC = H / "main_refit_draft.docx"
SWAP = {0: (H.parent / "claude_response_20261003/figures/figure1_validation.png", H / "figures_refit/figure1_validation_refit.png"),
        1: (H.parent / "review3_response_20261003/figure2_effects.png", H / "figures_refit/figure2_effects_refit.png")}
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731

d = docx.Document(DOC)
shapes = list(d.inline_shapes)
assert len(shapes) == 3, len(shapes)
log = {}
for i, (old, new) in SWAP.items():
    s = shapes[i]
    rid = s._inline.graphic.graphicData.pic.blipFill.blip.get(qn("r:embed"))
    part = d.part.related_parts[rid]
    if sha(part.blob) != sha(old.read_bytes()):
        raise SystemExit(f"REFUSING: image {i} is not the expected original figure")
    nb = new.read_bytes()
    part._blob = nb
    w, h = Image.open(new).size
    height = int(round(s.width * h / w))
    s.height = height
    s._inline.graphic.graphicData.pic.spPr.find(qn("a:xfrm")).find(qn("a:ext")).set("cy", str(height))
    log[f"figure{i + 1}"] = {"part": part.partname, "old_sha256": sha(old.read_bytes()), "new_sha256": sha(nb), "width_emu": s.width, "height_emu": height}
d.save(DOC)
d2 = docx.Document(DOC)
for i, (_, new) in SWAP.items():
    rid = list(d2.inline_shapes)[i]._inline.graphic.graphicData.pic.blipFill.blip.get(qn("r:embed"))
    assert sha(d2.part.related_parts[rid].blob) == sha(new.read_bytes())
(H / "FIGURE_SWAP.json").write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
print(json.dumps(log, indent=1))
