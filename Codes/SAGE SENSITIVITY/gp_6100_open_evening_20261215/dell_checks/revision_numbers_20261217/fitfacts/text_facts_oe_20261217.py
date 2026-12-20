# -*- coding: utf-8 -*-
# DATED COPY (oe_20261217) of SAGE SENSITIVITY/_ops/pen_refit_20261004/text_facts.py
# original sha256 8b32465bce8bf1231b3c936d845e313e604e724e6898ae2e6676edb52630031e
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
r"""Every number the companion's prose quotes from the emulator fits, read from the records of BOTH archives side by side.

Sensitivity 11 (Claude, DELL-17), 2026-10-04. Read-only. The original column is the control: it must reproduce the numbers printed
in the current text (checked by eye against the paragraphs, and listed in TEXT_FACTS.json beside each fact's printed form). The refit
column supplies the replacement. Writes TEXT_FACTS.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
H = Path(__file__).resolve().parent
OPS = H.parent
SENS = OPS.parent
FITS = SENS / "gp_6100_total_loss_20260929" / "fits"
SRC = {k: {kk: Path(vv) for kk, vv in v.items()} for k, v in json.loads(os.environ["OE_TEXT_FACTS_SRC"]).items()}
_UNUSED_SRC = {
    "original": {"archive": FITS / "first_block_20261003_094347", "models": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_models.json",
                 "facts": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_facts.json"},
    "refit": {"archive": FITS / "first_block_refit_tight_20261003_171442", "models": OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_refit_tight_20261003_171442/fit_models.json",
              "facts": OPS / "claude_review3_20261003/verify/out/first_block_refit_tight_20261003_171442/fit_facts.json"},
}
ARMS = ("static", "evolving")
RESP = ("rmst", "p05", "sd", "logR", "frac_op", "logRPSY")
LEAD6 = ("calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio", "num_discharge_hours", "vertical_temp_gradient_C")
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731


def facts(kind: str) -> dict:
    s = SRC[kind]
    M, F, A = load(s["models"]), load(s["facts"]), s["archive"]
    out: dict = {}
    for arm in ARMS:
        for r in RESP:
            h = M["holdout_scores"][f"{arm}_{r}_final"]
            out[f"holdout_error {arm} {r}"] = h["rmse_over_sd"]
            out[f"holdout_inside_of_60 {arm} {r}"] = round(h["coverage_predictive"] * 60)
            out[f"cv_error {arm} {r}"] = F["D_cross_validation"][f"{arm}_{r}"]["pooled_rmse_over_sd"]
            c = F["C_physical_range"][f"{arm}_{r}"]
            out[f"outside_physical {arm} {r}"] = c["n_posterior_mean_outside"]
            out[f"above_upper {arm} {r}"] = c.get("n_above_upper")
            out[f"below_zero {arm} {r}"] = c.get("n_below_zero")
            o = F["A_optimizer"][f"{arm}_{r}"]
            out[f"kept_iterations {arm} {r}"] = o["kept_nit"]
            out[f"iterations_all_starts {arm} {r}"] = o["nit_all_starts"]
            out[f"maxiter {arm} {r}"] = o.get("maxiter")
            out[f"kept_message {arm} {r}"] = o["kept_message"]
            ll = sorted(o["loglik_all_starts"], reverse=True)
            out[f"loglik_gap_best_two {arm} {r}"] = ll[0] - ll[1]
            out[f"loglik_gap_best_worst {arm} {r}"] = ll[0] - ll[-1]
            out[f"length_scales_all_equal {arm} {r}"] = o.get("all_length_scales_equal_to_3_sig")
            b = F["B_bounds"][f"{arm}_{r}"]
            out[f"signal {arm} {r}"] = b["signal"]
            out[f"signal_at_upper {arm} {r}"] = b["signal_at_upper_bound"]
            out[f"length_scales_at_upper {arm} {r}"] = b["length_scales_at_upper_bound"]
        for r in ("rmst", "p05", "frac_op", "logR", "logRPSY"):
            st = M["effects_reproduction"][f"{arm}_{r}"]["parameters"]
            for k, v in st.items():
                out[f"A {arm} {r} {k}"] = v["expected_abs_effect"]
                out[f"rank {arm} {r} {k}"] = [v["point_rank"], *v["rank_interval"]]
            pm = F["F_posterior_mean_effects"][f"{arm}_{r}"]["params"]
            for k, v in pm.items():
                out[f"B {arm} {r} {k}"] = v["posterior_mean_abs_effect_8192"]
        e = load(A / f"effects_{arm}_rmst.json")["params"]
        out[f"duration_share_positive_2_to_4 {arm}"] = e["num_discharge_hours"]["contrast_0_to_1"]["share_positive"]
        out[f"duration_mean_signed_2_to_4 {arm}"] = e["num_discharge_hours"]["contrast_0_to_1"]["mean_signed"]
        for k in LEAD6:
            if k == "num_discharge_hours":
                continue
            v = e[k]
            ms = v.get("mean_signed_per_range", v.get("mean_signed"))
            out[f"mean_signed {arm} rmst {k}"] = ms
    # aggregates
    starts = [n for arm in ARMS for r in RESP for n in out[f"iterations_all_starts {arm} {r}"]]
    lim = [out[f"maxiter {arm} {r}"] for arm in ARMS for r in RESP]
    out["starts_total_final_models"] = len(starts)
    out["starts_at_iteration_limit_final_models"] = sum(1 for arm in ARMS for r in RESP for n in out[f"iterations_all_starts {arm} {r}"] if out[f"maxiter {arm} {r}"] and n >= out[f"maxiter {arm} {r}"])
    for arm in ARMS:
        weak = sorted(M["effects_reproduction"][f"{arm}_rmst"]["parameters"].items(), key=lambda kv: kv[1]["point_rank"])[-4:]
        out[f"weak4 {arm} names"] = [k for k, _ in weak]
        out[f"weak4 {arm} A range"] = [min(v["expected_abs_effect"] for _, v in weak), max(v["expected_abs_effect"] for _, v in weak)]
        out[f"weak4 {arm} B range"] = [min(out[f"B {arm} rmst {k}"] for k, _ in weak), max(out[f"B {arm} rmst {k}"] for k, _ in weak)]
        out[f"A_over_B calendar {arm}"] = out[f"A {arm} rmst calendar_loss_scale"] / out[f"B {arm} rmst calendar_loss_scale"]
        out[f"A_over_B efficiency {arm}"] = out[f"A {arm} rmst eta_bol"] / out[f"B {arm} rmst eta_bol"]
    lowest4_both = sorted([out[f"A {arm} rmst {k}"] for arm in ARMS for k in out[f"weak4 {arm} names"]])
    out["weak4 A range both arms"] = [lowest4_both[0], lowest4_both[-1]]
    for name in ("cycle_depth_slope", "degradation_price_ratio", "eta_bol"):
        out[f"models with {name} length scale at upper bound"] = sum(1 for arm in ARMS for r in RESP if name in out[f"length_scales_at_upper {arm} {r}"])
    out["models with signal at upper bound"] = [f"{arm} {r}" for arm in ARMS for r in RESP if out[f"signal_at_upper {arm} {r}"]]
    return out


def main() -> int:
    o, r = facts("original"), facts("refit")
    rows = {k: {"original": o[k], "refit": r.get(k)} for k in o}
    (Path(os.environ["OE_OUTDIR"]) / "TEXT_FACTS.json").write_text(json.dumps({"sources": {k: {a: str(b) for a, b in v.items()} for k, v in SRC.items()}, "facts": rows}, indent=1, default=str) + "\n", encoding="utf-8")
    keys = [k for k in o if not k.startswith(("A ", "B ", "rank ", "kept_message", "iterations_all", "maxiter", "signal ", "length_scales_at"))]
    for k in keys:
        print(f"{k:60s} {str(o[k])[:60]:62s} {str(r.get(k))[:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
