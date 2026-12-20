# -*- coding: utf-8 -*-
"""Stage 1f (FROM-DELL17-684, last paragraph): effects and coherent rank uncertainty for the response models FINALLY SELECTED by
stage R1 (stage1d_remediation_summary.json), not only for the failed initial models.

For every response whose selected variant is not the base protocol: effects on the equal-shares population (PLAN.md Section 5:
mean absolute central-difference derivative per full range, signed and absolute full-range contrasts, discrete contrasts for
discharge duration) computed from the posterior mean pushed through the variant's declared point rule (stage1d_remediation_cv.py
docstring), plus coherent joint-draw rank uncertainty as stage 1e (one joint draw over all parameters' evaluation pairs on the
first 128 population points, 200 draws, the point rule applied to every draw). Where the base protocol was selected, the stage-one
effects (effects/static_effects_v2.json) and stage 1e ranks already describe the final model and are referenced, not recomputed.
A model that remains below its criteria has its effects labelled diagnostic, as before.

Run from Codes, after stage R1:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage1f_selected_effects.py"
"""
from __future__ import annotations

import json
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpfit_common as gc  # noqa: E402

gc.set_single_thread()
import numpy as np  # noqa: E402

CODES = HERE.parents[1]
PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal", "calendar_fade_at_horizon", "k_cyc",
          "vertical_temp_gradient_C", "sigma_manufacturing_quality", "degradation_price_usd_per_unit_fade", "eta_bol"]
I_HOURS = PARAMS.index("num_discharge_hours")
SHIFT = 0.05
REL = "SAGE sensitivity/gp_replacement_20260923/"
UNITS = {"L_mean": "years", "L_sd": "years", "RPSY_ratio_of_means": "USD per module per year"}
N_POINTS, N_DRAWS = 128, 200


def point_rule(transform: str, m: np.ndarray, s: np.ndarray) -> np.ndarray:
    if transform == "raw":
        return m
    if transform == "log":
        return np.exp(m + 0.5 * s ** 2)
    if transform == "square":
        return np.sqrt(np.maximum(m, 0.0))
    if transform == "logshift":
        return np.exp(m + 0.5 * s ** 2) - SHIFT
    raise ValueError(transform)


def draw_rule(transform: str, z: np.ndarray) -> np.ndarray:
    """The same rule applied to a latent draw (no variance term: a draw is a realisation, not a mean)."""
    if transform == "raw":
        return z
    if transform == "log":
        return np.exp(z)
    if transform == "square":
        return np.sqrt(np.maximum(z, 0.0))
    if transform == "logshift":
        return np.exp(z) - SHIFT
    raise ValueError(transform)


def mean_original(g, transform: str, X: np.ndarray) -> np.ndarray:
    m, s = gc.predict(g, X)
    return point_rule(transform, m, s)


def effects(g, transform: str, U: np.ndarray, ranges: dict) -> dict:
    """PLAN.md Section 5 quantities from the posterior mean through the point rule; discrete contrasts for discharge duration."""
    m0 = mean_original(g, transform, U)
    out = {"population_size": int(len(U)), "population_mean": float(m0.mean()), "params": {}}
    for i, p in enumerate(PARAMS):
        lo, hi = ranges[p]
        rec = {"unit_range": f"{lo:g} to {hi:g}"}
        U1, U0 = U.copy(), U.copy(); U1[:, i], U0[:, i] = 1.0, 0.0
        F = mean_original(g, transform, U1) - mean_original(g, transform, U0)
        rec["full_range_contrast"] = {"mean_signed": float(F.mean()), "mean_abs": float(np.abs(F).mean()), "share_positive": float(np.mean(F > 0)), "p05": float(np.percentile(F, 5)), "p95": float(np.percentile(F, 95))}
        if i == I_HOURS:
            levels = [0.0, 0.5, 1.0]
            means = {}
            for lv in levels:
                Ul = U.copy(); Ul[:, i] = lv; means[lv] = mean_original(g, transform, Ul)
            for a in range(len(levels)):
                for b in range(a + 1, len(levels)):
                    d = means[levels[b]] - means[levels[a]]
                    rec[f"contrast_{levels[a]:g}_to_{levels[b]:g}"] = {"mean_signed": float(d.mean()), "mean_abs": float(np.abs(d).mean()), "share_positive": float(np.mean(d > 0))}
            rec["ranking_stat_mean_abs_per_range"] = rec["full_range_contrast"]["mean_abs"]
            rec["ranking_stat_definition"] = "mean absolute contrast between the extreme admissible levels"
        else:
            Up, Um = U.copy(), U.copy(); Up[:, i] = np.clip(U[:, i] + gc.H, 0, 1); Um[:, i] = np.clip(U[:, i] - gc.H, 0, 1)
            dper = (mean_original(g, transform, Up) - mean_original(g, transform, Um)) / (Up[:, i] - Um[:, i])
            rec["derivative_per_range"] = {"mean_signed": float(dper.mean()), "mean_abs": float(np.abs(dper).mean()), "p05": float(np.percentile(dper, 5)), "p95": float(np.percentile(dper, 95))}
            rec["ranking_stat_mean_abs_per_range"] = rec["derivative_per_range"]["mean_abs"]
            rec["ranking_stat_definition"] = "mean absolute central-difference derivative per full swept range"
        out["params"][p] = rec
    order = sorted(PARAMS, key=lambda p: -out["params"][p]["ranking_stat_mean_abs_per_range"])
    out["ranking"] = [(p, out["params"][p]["ranking_stat_mean_abs_per_range"]) for p in order]
    return out


def coherent_ranks(g, transform: str, U: np.ndarray, ranking: list) -> dict:
    blocks, dus = [], []
    for i in range(len(PARAMS)):
        A, B = U.copy(), U.copy()
        if i == I_HOURS:
            A[:, i], B[:, i] = 0.0, 1.0; du = np.ones(len(U))
        else:
            A[:, i] = np.clip(U[:, i] - gc.H, 0, 1); B[:, i] = np.clip(U[:, i] + gc.H, 0, 1); du = B[:, i] - A[:, i]
        blocks += [A, B]; dus.append(du)
    Xall = np.vstack(blocks)
    Z = draw_rule(transform, gc.joint_draws(False, g, Xall, N_DRAWS, np.random.default_rng(gc.SEED + 11)))
    stats = np.empty((N_DRAWS, len(PARAMS)))
    for i in range(len(PARAMS)):
        a0 = 2 * i * len(U); b0 = a0 + len(U)
        stats[:, i] = (np.abs(Z[:, b0:b0 + len(U)] - Z[:, a0:a0 + len(U)]) / dus[i][None, :]).mean(axis=1)
    ranks = (-stats).argsort(axis=1).argsort(axis=1) + 1
    pop_rank = {p: k + 1 for k, (p, _) in enumerate(ranking)}
    return {"n_points": len(U), "n_draws": N_DRAWS, "per_parameter": {p: {"population_point_rank_8192": pop_rank[p], "rank_p05": int(np.percentile(ranks[:, i], 5)), "rank_p95": int(np.percentile(ranks[:, i], 95)),
                                                                       "rank_mode": int(np.bincount(ranks[:, i]).argmax()), "share_draws_at_population_rank": float(np.mean(ranks[:, i] == pop_rank[p]))}
                                                                   for i, p in enumerate(PARAMS)}}


def main() -> int:
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    t0 = time.time()
    summ = json.load(open(HERE / "stage1d_remediation_summary.json", encoding="utf-8"))
    from stage1b_rescore_effects import RANGES as plan_ranges   # the swept ranges stage one used (same table in stage1_static_fits.py)
    U = np.load(HERE / "predictions" / "population_u_8192_equal_shares.npy")
    out = {"responses": {}, "seconds": None, "machine": os.environ.get("COMPUTERNAME", "")}
    rows = []
    for resp, sel in summ["selected"].items():
        st = summ["status"][resp]
        if sel["is_base"]:
            out["responses"][resp] = {"selected": sel["variant"], "resolved": st["resolved"], "effects": "stage one (effects/static_effects_v2.json) and stage 1e (effects/static_rank_uncertainty_joint.json) describe the final model",
                                      "label": "diagnostic" if not st["resolved"] else "completed"}
            continue
        lab = sel["variant"]; tf = summ["cv"][lab]["transform"]
        g = pickle.load(open(HERE / "models" / f"static_remed_{lab}.pkl", "rb"))
        t1 = time.time()
        ef = effects(g, tf, U, plan_ranges)
        cr = coherent_ranks(g, tf, U[:N_POINTS], ef["ranking"])
        label = "completed replacement" if st["resolved"] else "diagnostic (model below its criteria)"
        out["responses"][resp] = {"selected": lab, "transform": tf, "resolved": st["resolved"], "label": label, "effects": ef, "coherent_ranks": cr, "seconds": round(time.time() - t1, 1)}
        print(f"{resp}: {lab} ({label}) ranking " + ", ".join(f"{p} {v:.4g} [{cr['per_parameter'][p]['rank_p05']}-{cr['per_parameter'][p]['rank_p95']}]" for p, v in ef["ranking"][:6]), flush=True)
        cond = (f"STEVE_ASUS; static price model; the stage R1 CV-selected variant {lab} (transform {tf}) of {resp}; effects on the 8,192-point equal-shares population from the posterior mean through the "
                f"declared point rule; coherent joint-draw ranks on the first 128 points, 200 draws; model {'meets' if st['resolved'] else 'DOES NOT meet'} its criteria, effects {label}")
        for k, (p, v) in enumerate(ef["ranking"]):
            pr = cr["per_parameter"][p]
            rows.append({"id": f"gpr_remed_{resp.lower()}_effect_{p.lower()}_mean_abs_per_range_20260923", "value": f"{v:.6g}", "units": UNITS[resp] + " per full range",
                         "definition": f"Ranking statistic of {p} for {resp} under the selected variant {lab}: {ef['params'][p]['ranking_stat_definition']}", "operating_condition": cond,
                         "outline_location": "companion Section 3.1 ranking tables (selected models)", "provenance_class": "computed_here", "computing_script": REL + "stage1f_selected_effects.py",
                         "output_file": REL + "effects/selected_models_effects.json", "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes", "date_computed": "2026-09-23",
                         "note": f"Population point rank {k + 1}; coherent 90 percent rank interval [{pr['rank_p05']}, {pr['rank_p95']}], share of draws at the population rank {pr['share_draws_at_population_rank']:.3f}; "
                                 f"signed full-range contrast mean {ef['params'][p]['full_range_contrast']['mean_signed']:.6g}. Effects {label}. Written by session Marcus on STEVE_ASUS."})
    out["seconds"] = round(time.time() - t0, 1)
    (HERE / "effects" / "selected_models_effects.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    if rows:
        rp = HERE / "registry_rows_stage1f_selected_effects_20260923.json"; rp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip()[-120:])
        if r.returncode == 0:
            r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-replace-0923", "--row-json", str(rp)], capture_output=True, text=True, cwd=str(CODES))
            print(r.stdout.strip()[-200:], r.stderr.strip()[-200:])
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 1f effects and coherent ranks for the R1-selected models: " + "; ".join(f"{r}: {v['selected']} ({v['label']})" for r, v in out["responses"].items()) + f"; {len(rows)} rows; {out['seconds']:.0f} s\n")
    print(f"done in {out['seconds']:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
