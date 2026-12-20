# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE sensitivity/_ops/sens15_20261008/refigure_rename_20261008.py
# original sha256 0bebe9a31cacfb62e6a7110582785d9e833efba4d0cddbf0cbc96a8854d43bf7
# Changed lines are listed in DATED_COPIES.json (relocate / output / inputs); every other line is the original's.
r"""Redraw Figure 2 (main) and Figure S1 (SI) with the renamed input, "Cycling-loss ratio at the reference condition",
from the same archives and the same drawing code as the figures now in the documents, and swap the images into the
live files. Read-only on the archives; no fitting or simulation.

Figure 2: drawing code and archive of _ops/pen_refit_20261004/make_figures_refit.py (strict refit, rows in static
point-rank order). Figure S1: drawing code and sources of _ops/claude_response_20261003/make_figures.py (fleet table
and design; independent of the fit archive).

Control first: each figure is redrawn with the OLD label and must equal, pixel for pixel, the image now embedded in the
document. Only then is it drawn with the new label (on two lines, so the figure keeps nearly its size) and swapped in,
with the drawing extent in the document adjusted to the new image's aspect ratio at unchanged width.
Sensitivity 15 (Claude), DELL-17, 2026-10-08.

    python refigure_rename_20261008.py --go
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lxml import etree
from matplotlib.lines import Line2D
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
SENS = HERE.parents[2]
REFIT = SENS / "gp_6100_total_loss_20260929" / "fits" / "first_block_refit_tight_20261003_171442"
CAMP = SENS / "gp_6100_total_loss_20260929"
import os as _os
_MODE = _os.environ["OE_FIG_INPUTS"]
assert _MODE in ("october", "oe"), _MODE
_OE = SENS / "gp_6100_open_evening_20261215"
_OE_FITS = _OE / "analysis" / "fit_open_evening" / "fits" / "first_block_refit_tight_20261216_182959"
_OE_V1 = _OE / "dell_checks" / "revision_numbers_20261217" / "runs" / "v1_new"
ARM_FITS = {} if _MODE == "october" else {"evolving": _OE_FITS}  # evolving half only; static stays October
V = SENS / "_ops" / "review_loop2_20261003" / "verify" if _MODE == "october" else _OE_V1
O = Path(_os.environ["OE_FIG_OUT"])
O.mkdir(exist_ok=True)
MAIN = HERE / "source" / "live_main_8167ec8f.docx"  # never the live file
SI = HERE / "source" / "live_si_e7e58edc.docx"  # never the live file
NEW_LABEL = "Cycling-loss ratio at\nthe reference condition"
OLD_LABEL = "Cycling anchor ratio"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200})
COLORS = {"static": "#176582", "evolving": "#BC5529"}
LABELS = {"calendar_loss_scale": "Calendar loss scale", "container_baseline": "Container temperature", "cycle_exponent": "Cycling exponent",
          "cycle_anchor_ratio": OLD_LABEL, "num_discharge_hours": "Discharge duration", "vertical_temp_gradient_C": "Rack gradient",
          "degradation_price_ratio": "Degradation price ratio", "sigma_manufacturing_quality": "Manufacturing spread",
          "cycle_depth_slope": "Depth-slope multiplier", "eta_bol": "Efficiency"}
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else Path(b).read_bytes()).hexdigest()  # noqa: E731


def effect_rows(F: Path, order: list[str]) -> list[dict]:
    rows = []
    for arm in COLORS:
        e = load(ARM_FITS.get(arm, F) / f"effects_{arm}_rmst.json")["params"]
        r = {p["name"]: p for p in load(ARM_FITS.get(arm, F) / f"ranks_marcus_{arm}_rmst.json")["parameters"]}
        for k in order:
            rows.append({"arm": arm, "coordinate": k, "expected_absolute_effect": r[k]["posterior_expected_absolute_effect"],
                         "absolute_mean_effect": e[k]["ranking_stat_mean_abs_per_range"]})
    return rows


def static_order(F: Path) -> list[str]:
    r = load(F / "ranks_marcus_static_rmst.json")["parameters"]
    return [p["name"] for p in sorted(r, key=lambda p: p["point_rank"])]


def draw_figure2(rows: list[dict], order: list[str], labels: dict) -> bytes:
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 4.7), sharey=True, layout="constrained")
    for ax, arm in zip(axs, COLORS):
        data = {r["coordinate"]: r for r in rows if r["arm"] == arm}
        for i, k in enumerate(order):
            a, b = float(data[k]["expected_absolute_effect"]), float(data[k]["absolute_mean_effect"])
            ax.plot([b, a], [i, i], color=".7", lw=1)
            ax.scatter(b, i, marker="o", s=26, facecolors="white", edgecolors=COLORS[arm])
            ax.scatter(a, i, marker="s", s=22, c=COLORS[arm])
        ax.set(xscale="log", xlabel="Effect (years; logarithmic axis)", title=arm.capitalize())
        ax.set_xticks([1, 10], ["1", "10"]); ax.grid(axis="x", alpha=.2)
    axs[0].set_yticks(range(len(order)), [labels[k] for k in order]); axs[0].invert_yaxis()
    handles = [Line2D([], [], ls="", marker="o", mfc="white", mec=".25", ms=5), Line2D([], [], ls="", marker="s", mfc=".25", mec=".25", ms=4.5)]
    fig.legend(handles, ["Absolute effect of posterior mean (8,192 settings)", "Posterior expected absolute effect (128 settings)"], loc="outside lower center", fontsize=8, frameon=False)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def draw_figure_s1(labels: dict) -> bytes:
    t = pd.read_csv(V / "v1_fleet_table.csv"); tr = t[t.role == "tr"].copy()
    design = {p["name"]: p["coordinates"] for p in load(CAMP / "DESIGN.json")["points"]}
    keys = ["calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio"]
    for k in keys:
        tr[k] = [design[n][k] for n in tr.point]
    fig, axs = plt.subplots(2, 4, figsize=(8, 4.7), sharey=True, layout="constrained")
    for row, arm in enumerate(COLORS):
        z = tr[tr.arm == arm]
        for col, k in enumerate(keys):
            ax = axs[row, col]; sc = ax.scatter(z[k], z.rmst_years, c=z.frac_operating_at_horizon, s=6, cmap="viridis", vmin=0, vmax=1, alpha=.75)
            if k in ["calendar_loss_scale", "cycle_anchor_ratio"]:
                ax.set_xscale("log"); ax.set_xticks([.5, 1, 2], ["0.5", "1", "2"]); ax.set_xticks([], minor=True)
            ax.axhline(25, c=".4", lw=.6, ls=":"); ax.set_xlabel(labels[k]); ax.set_ylim(0, 26)
            if col == 0:
                ax.set_ylabel(arm.capitalize() + "\nService time (years)")
    fig.colorbar(sc, ax=axs, shrink=.8, label="Share operating at 25 years")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def pixels_equal(a: bytes, b: bytes) -> bool:
    x, y = Image.open(io.BytesIO(a)).convert("RGB"), Image.open(io.BytesIO(b)).convert("RGB")
    return x.size == y.size and np.array_equal(np.asarray(x), np.asarray(y))


def embedded(doc: Path, part: str) -> bytes:
    return zipfile.ZipFile(doc).read(part)


def swap(doc: Path, part: str, png: bytes, out: Path) -> dict:
    """Replace one media part and set the drawing extents of every reference to it to the new aspect ratio at unchanged width."""
    zin = zipfile.ZipFile(doc)
    rels = etree.fromstring(zin.read("word/_rels/document.xml.rels"))
    rid = [r.get("Id") for r in rels if r.get("Target") and "word/" + r.get("Target") == part]
    assert len(rid) == 1, rid
    x = zin.read("word/document.xml")
    root = etree.fromstring(x)
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"; WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
    R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    w_px, h_px = Image.open(io.BytesIO(png)).size
    changed = []
    for blip in root.iter(A + "blip"):
        if blip.get(R + "embed") != rid[0]:
            continue
        anchor = next(a for a in blip.iterancestors() if a.tag in (WP + "inline", WP + "anchor"))
        ext = anchor.find(WP + "extent"); cx = int(ext.get("cx")); cy_old = int(ext.get("cy"))
        cy = int(round(cx * h_px / w_px)); ext.set("cy", str(cy))
        for e in anchor.iter(A + "ext"):
            e.set("cx", str(cx)); e.set("cy", str(cy))
        changed.append({"cx": cx, "cy_old": cy_old, "cy_new": cy})
    assert len(changed) == 1, changed
    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.filename == "word/document.xml":
                zout.writestr(info, data)
            elif info.filename == part[1:] if part.startswith("/") else info.filename == part:
                zout.writestr(info, png)
            else:
                zout.writestr(info, zin.read(info.filename))
    zin.close()
    return {"part": part, "pixels": [w_px, h_px], "extent": changed[0]}


def main(go: bool) -> int:
    order = static_order(REFIT)
    rows = effect_rows(REFIT, order)
    fig2_control = draw_figure2(rows, order, LABELS)
    s1_control = draw_figure_s1(LABELS)
    cur2, curS1 = embedded(MAIN, "word/media/image2.png"), embedded(SI, "word/media/image1.png")
    control = {"figure2_bytes_equal": sha(fig2_control) == sha(cur2), "figure2_pixels_equal": pixels_equal(fig2_control, cur2),
               "figureS1_bytes_equal": sha(s1_control) == sha(curS1), "figureS1_pixels_equal": pixels_equal(s1_control, curS1),
               "embedded_sha256": {"figure2": sha(cur2), "figureS1": sha(curS1)}}
    print(json.dumps(control, indent=1))
    if not (control["figure2_pixels_equal"] and control["figureS1_pixels_equal"]):
        print("CONTROL FAILED: the redraw with the old label does not reproduce the embedded figure; nothing written")
        (O / "CONTROL.json").write_text(json.dumps(control, indent=1), encoding="utf-8")
        return 1
    new = dict(LABELS, cycle_anchor_ratio=NEW_LABEL)
    fig2_new, s1_new = draw_figure2(rows, order, new), draw_figure_s1(new)
    (O / "figure2_effects_renamed.png").write_bytes(fig2_new); (O / "figureS1_response_projections_renamed.png").write_bytes(s1_new)
    (O / "figure2_effects_control_old_label.png").write_bytes(fig2_control); (O / "figureS1_control_old_label.png").write_bytes(s1_control)
    rec = {"control": control, "new_label": NEW_LABEL, "outputs": {"figure2": sha(fig2_new), "figureS1": sha(s1_new)},
           "sources": {"refit_archive": str(REFIT.relative_to(SENS)), "fleet_table": str(V.relative_to(SENS) / "v1_fleet_table.csv"), "design": str((CAMP / "DESIGN.json").relative_to(SENS))},
           "drawing_code": ["_ops/pen_refit_20261004/make_figures_refit.py (Figure 2)", "_ops/claude_response_20261003/make_figures.py (Figure S1)"]}
    if not go:
        (O / "CONTROL.json").write_text(json.dumps(rec, indent=1), encoding="utf-8"); print("dry run; figures drawn, nothing swapped"); return 0
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    HIST = SENS / "Manuscript history"
    for doc, part, png, tag in ((MAIN, "word/media/image2.png", fig2_new, "main"), (SI, "word/media/image1.png", s1_new, "si")):
        lock = SENS / ("~$" + doc.name[2:])
        assert not lock.exists(), f"{doc.name} is open in Word"
        guard = sha(doc)
        out = HERE / f"{tag}_refigure.docx"
        info = swap(doc, part, png, out)
        assert sha(zipfile.ZipFile(out).read(part)) == sha(png)
        b = HIST / f"{doc.stem} backup_{stamp}_before_sens15_refigure.docx"
        shutil.copyfile(doc, b); assert sha(b) == guard
        shutil.copyfile(out, doc); assert sha(doc) == sha(out)
        rec[tag] = {"guard": guard, "held": True, "backup": "Manuscript history/" + b.name, "swap": info, "live_sha256": sha(doc)}
    rec["written"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    (HERE / "MASTER_WRITE_s15_refigure.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("main", "si")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit("dated copy: main() writes the live documents and is disabled; call draw_figure2 / draw_figure_s1")
