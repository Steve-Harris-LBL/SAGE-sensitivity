# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE sensitivity/_ops/pen_refit_20261004/make_figures_refit.py
# original sha256 3c43b50111750cc3240b7e03b8ea1bd8366b1bc67250b96e50a92718e9b80b44
# Changed lines are listed in DATED_COPIES.json (relocate / output / inputs); every other line is the original's.
r"""Figures 1 and 2 of the sensitivity companion from a fit archive. Read-only; no fitting or simulation.

Sensitivity 11 (Claude, DELL-17), 2026-10-04. The drawing code is the pen holder's of 2026-10-03, unchanged in style:
Figure 1 from claude_response_20261003/make_figures.py (holdout parity, six responses, two arms), Figure 2 from
review3_response_20261003/plot_figure2.py (the two effect statistics for restricted mean service life). One change: Figure 2's rows
follow the static point ranks of the archive drawn, so that they match Table 3 of the same archive.

Control first: the plot data extracted from the ORIGINAL archive must equal the source tables the current figures were drawn from
(claude_response_20261003/figures/parity_source.csv and effect_comparison_source.csv). Then the refit figures are drawn.
Writes into figures_refit/ and FIGURES_REFIT.json.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
H = Path(__file__).resolve().parent
SENS = H.parents[2]
FITS = SENS / "gp_6100_total_loss_20260929" / "fits"
ORIG, REFIT = FITS / "first_block_20261003_094347", FITS / "first_block_refit_tight_20261003_171442"
OLD = SENS / "_ops" / "claude_response_20261003" / "figures"
import os as _os
_MODE = _os.environ["OE_FIG_INPUTS"]
assert _MODE in ("october", "oe"), _MODE
_OE = SENS / "gp_6100_open_evening_20261215"
_OE_FITS = _OE / "analysis" / "fit_open_evening" / "fits" / "first_block_refit_tight_20261216_182959"
_OE_V1 = _OE / "dell_checks" / "revision_numbers_20261217" / "runs" / "v1_new"
ARM_FITS = {} if _MODE == "october" else {"evolving": _OE_FITS}  # evolving half only; static stays October
O = Path(_os.environ["OE_FIG_OUT"])
O.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200})
COLORS = {"static": "#176582", "evolving": "#BC5529"}
RESPONSES = [("rmst", "Restricted service time (years)"), ("p05", "Fifth-percentile time (years)"), ("sd", "Within-fleet SD (years)"),
             ("logR", "Log mean revenue"), ("frac_op", "Operating share"), ("logRPSY", "Log revenue per service year")]
LABELS = {"calendar_loss_scale": "Calendar loss scale", "container_baseline": "Container temperature", "cycle_exponent": "Cycling exponent",
          "cycle_anchor_ratio": "Cycling anchor ratio", "num_discharge_hours": "Discharge duration", "vertical_temp_gradient_C": "Rack gradient",
          "degradation_price_ratio": "Degradation price ratio", "sigma_manufacturing_quality": "Manufacturing spread",
          "cycle_depth_slope": "Depth-slope multiplier", "eta_bol": "Efficiency"}
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731


def parity_rows(F: Path) -> list[dict]:
    rows = []
    for r, _ in RESPONSES:
        for arm in COLORS:
            hp = load(ARM_FITS.get(arm, F) / f"fit_{arm}_{r}_final.json")["held_pred"]
            rows.extend({"arm": arm, "response": r, "observed": float(a), "predicted": float(b)} for a, b in zip(hp["y"], hp["m"]))
    return rows


def effect_rows(F: Path, order: list[str]) -> list[dict]:
    rows = []
    for arm in COLORS:
        e = load(ARM_FITS.get(arm, F) / f"effects_{arm}_rmst.json")["params"]
        r = {p["name"]: p for p in load(ARM_FITS.get(arm, F) / f"ranks_marcus_{arm}_rmst.json")["parameters"]}
        for k in order:
            rows.append({"arm": arm, "coordinate": k, "expected_absolute_effect": r[k]["posterior_expected_absolute_effect"],
                         "absolute_mean_effect": e[k]["ranking_stat_mean_abs_per_range"], "rank_low": r[k]["rank_interval"][0], "rank_high": r[k]["rank_interval"][1],
                         "point_rank": r[k].get("point_rank")})
    return rows


def static_order(F: Path) -> list[str]:
    r = load(F / "ranks_marcus_static_rmst.json")["parameters"]
    return [p["name"] for p in sorted(r, key=lambda p: p["point_rank"])]


def same(a: pd.DataFrame, b: pd.DataFrame, cols: list[str]) -> bool:
    a, b = a[cols].reset_index(drop=True), b[cols].reset_index(drop=True)
    for c in cols:
        if a[c].dtype.kind in "fc":
            if not np.allclose(a[c].to_numpy(float), b[c].to_numpy(float), rtol=0, atol=0):
                return False
        elif not (a[c].astype(str) == b[c].astype(str)).all():
            return False
    return True


def draw_figure1(rows: list[dict], name: str) -> None:
    df = pd.DataFrame(rows)
    fig, axs = plt.subplots(3, 2, figsize=(7.0, 8.3), layout="constrained")
    for panel, (ax, (r, label)) in enumerate(zip(axs.flat, RESPONSES)):
        vals = []
        for arm in COLORS:
            z = df[(df.arm == arm) & (df.response == r)]
            vals.extend(z.observed); vals.extend(z.predicted)
            ax.scatter(z.observed, z.predicted, s=13, alpha=.75, c=COLORS[arm], label=arm.capitalize(), edgecolors="none")
        lo, hi = min(vals), max(vals)
        ax.plot([lo, hi], [lo, hi], color=".45", ls="--", lw=.8)
        ax.set(xlabel="Simulator", ylabel="GP mean", title=f"({chr(97 + panel)}) {label}")
        if r in ["rmst", "p05"]:
            ax.axhline(25, color=".5", lw=.6, ls=":")
        if r == "frac_op":
            for v in [0, 1]:
                ax.axhline(v, color=".5", lw=.6, ls=":")
    axs[0, 0].legend(frameon=False, fontsize=8)
    for ext in ("png", "pdf"):
        fig.savefig(O / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_figure2(rows: list[dict], order: list[str], name: str) -> None:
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
    axs[0].set_yticks(range(len(order)), [LABELS[k] for k in order]); axs[0].invert_yaxis()
    handles = [Line2D([], [], ls="", marker="o", mfc="white", mec=".25", ms=5), Line2D([], [], ls="", marker="s", mfc=".25", mec=".25", ms=4.5)]
    fig.legend(handles, ["Absolute effect of posterior mean (8,192 settings)", "Posterior expected absolute effect (128 settings)"], loc="outside lower center", fontsize=8, frameon=False)
    for ext in ("png", "pdf"):
        fig.savefig(O / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> int:
    # control on the original archive
    p_old = pd.read_csv(OLD / "parity_source.csv", float_precision="round_trip")
    p_new = pd.DataFrame(parity_rows(ORIG))
    e_old = pd.read_csv(OLD / "effect_comparison_source.csv", float_precision="round_trip")
    e_new = pd.DataFrame(effect_rows(ORIG, list(e_old[e_old.arm == "static"].coordinate)))
    control = {"parity_rows": [len(p_old), len(p_new)], "parity_identical": len(p_old) == len(p_new) and same(p_old, p_new, ["arm", "response", "observed", "predicted"]),
               "effect_rows": [len(e_old), len(e_new)], "effect_identical": len(e_old) == len(e_new) and same(e_old, e_new, ["arm", "coordinate", "expected_absolute_effect", "absolute_mean_effect", "rank_low", "rank_high"])}
    control["passes"] = control["parity_identical"] and control["effect_identical"]
    if not control["passes"]:
        print(json.dumps(control, indent=1)); return 1
    # the refit figures
    order = static_order(REFIT)
    pr, er = parity_rows(REFIT), effect_rows(REFIT, order)
    pd.DataFrame(pr).to_csv(O / "parity_source_refit.csv", index=False)
    pd.DataFrame(er).to_csv(O / "effect_comparison_source_refit.csv", index=False)
    draw_figure1(pr, "figure1_validation_refit")
    draw_figure2(er, order, "figure2_effects_refit")
    sources = {str(p.relative_to(SENS)): sha(p) for p in sorted(REFIT.glob("fit_*_final.json")) + sorted(REFIT.glob("effects_*_rmst.json")) + sorted(REFIT.glob("ranks_marcus_*_rmst.json"))}
    out = {"control_on_original_archive": control, "archive": str(REFIT.relative_to(SENS)), "figure2_row_order_static_point_rank": order, "sources_sha256": sources,
           "outputs": {f.name: sha(f) for f in sorted(O.iterdir()) if f.is_file()}}
    (O / "FIGURES_REFIT.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"control": control, "order": order}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
