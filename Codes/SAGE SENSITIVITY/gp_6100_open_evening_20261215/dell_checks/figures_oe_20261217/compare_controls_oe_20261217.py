"""Known-answer control: October-input redraws against the images embedded in the live documents (copied in source/). Writes CONTROLS.json."""
import json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parent
EMB = {"main1": "media_main/image1.png", "main2": "media_main/image2.png", "main3": "media_main/image3.png", "si1": "media_si/image1.png", "si2": "media_si/image2.png"}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
res = {}
for fig, emb in EMB.items():
    a, b, n = H / emb, H / "out/october" / fig / "figure.png", H / "out/oe" / fig / "figure.png"
    A, B = np.asarray(Image.open(a).convert("RGB")).astype(int), np.asarray(Image.open(b).convert("RGB")).astype(int)
    r = {"embedded": emb, "embedded_sha256": sha(a), "control_sha256": sha(b), "bytes_identical": sha(a) == sha(b),
         "embedded_px": list(Image.open(a).size), "control_px": list(Image.open(b).size), "new_px": list(Image.open(n).size), "new_sha256": sha(n)}
    if A.shape == B.shape:
        d = np.abs(A - B); r.update(pixel_identical=bool(d.max() == 0), max_pixel_diff=int(d.max()), n_pixels_differing=int((d.max(axis=2) > 0).sum()))
    else:
        r.update(pixel_identical=False, max_pixel_diff=None)
    N = np.asarray(Image.open(n).convert("RGB")).astype(int)
    r["new_differs_from_control_pixels"] = int((np.abs(N - B).max(axis=2) > 0).sum()) if N.shape == B.shape else "size differs"
    res[fig] = r; print(fig, json.dumps(r))
(H / "CONTROLS.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
