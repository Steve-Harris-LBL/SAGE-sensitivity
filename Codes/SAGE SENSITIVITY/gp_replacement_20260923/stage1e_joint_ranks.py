# -*- coding: utf-8 -*-
"""Coherent rank uncertainty (C06, FROM-DELL17-682): one joint function draw per response over the union of every parameter's
evaluation pairs, so that ranks recomputed within a draw respect the posterior dependence between parameters' effects.

For each static model (mean lifetime, spread, fifth percentile, log revenue, log revenue per service year): 128 population
points (the first 128 of the C01-corrected population); for each continuous parameter the pair (x - h e_i, x + h e_i), for
discharge duration the pair (u = 0, u = 1); 12 x 128 x 2 = 3,072 points in ONE joint posterior draw (200 draws); per draw,
the ranking statistic per parameter (mean absolute derivative per range, or mean absolute extreme-level contrast) and the
ranks; reported beside the independence-based diagnostic ranks of effects/static_effects_v2.json, and governing if they differ.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage1e_joint_ranks.py"
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpfit_common as gc  # noqa: E402

gc.set_single_thread()
import numpy as np  # noqa: E402

PARAMS = ["container_baseline", "E_a_cal", "num_discharge_hours", "beta_cal", "beta_cyc", "alpha_cal", "calendar_fade_at_horizon", "k_cyc",
          "vertical_temp_gradient_C", "sigma_manufacturing_quality", "degradation_price_usd_per_unit_fade", "eta_bol"]
I_HOURS = PARAMS.index("num_discharge_hours")
N_POINTS, N_DRAWS = 128, 200
MODELS = {"L_mean": ("static_L_mean.pkl", False), "L_sd": ("static_L_sd.pkl", False), "L_p5": ("static_L_p5.pkl", False), "logR": ("static_logR.pkl", True), "logRPSY": ("static_logRPSY.pkl", True)}


def main() -> int:
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    t0 = time.time()
    U = np.load(HERE / "predictions" / "population_u_8192_equal_shares.npy")[:N_POINTS]
    blocks, offsets = [], []
    for i in range(len(PARAMS)):
        A, B = U.copy(), U.copy()
        if i == I_HOURS:
            A[:, i], B[:, i] = 0.0, 1.0; du = np.ones(N_POINTS)
        else:
            A[:, i] = np.clip(U[:, i] - gc.H, 0, 1); B[:, i] = np.clip(U[:, i] + gc.H, 0, 1); du = B[:, i] - A[:, i]
        offsets.append((len(blocks) * N_POINTS, du)); blocks.append(A); blocks.append(B)
    Xall = np.vstack(blocks)                     # 12 x 2 x 128 = 3,072 points, ordered A_i, B_i per parameter
    out = {"n_points": N_POINTS, "n_draws": N_DRAWS, "n_joint_points": int(len(Xall)), "responses": {}}
    diag = json.load(open(HERE / "effects" / "static_effects_v2.json", encoding="utf-8"))
    for resp, (fname, is_log) in MODELS.items():
        g = pickle.load(open(HERE / "models" / fname, "rb"))
        t1 = time.time()
        Z = gc.joint_draws(is_log, g, Xall, N_DRAWS, np.random.default_rng(gc.SEED + 11))     # (draws, 3072) on the original scale
        stats = np.empty((N_DRAWS, len(PARAMS)))
        for i, p in enumerate(PARAMS):
            a0 = 2 * i * N_POINTS; b0 = a0 + N_POINTS; du = offsets[i][1]
            d = (Z[:, b0:b0 + N_POINTS] - Z[:, a0:a0 + N_POINTS]) / du[None, :]
            stats[:, i] = np.abs(d).mean(axis=1)
        ranks = (-stats).argsort(axis=1).argsort(axis=1) + 1
        point = stats.mean(axis=0); order = list(np.argsort(-point))
        # FROM-DELL17-684: three orderings, labelled separately. (1) the declared point estimate is the 8,192-point ranking of the
        # POSTERIOR-MEAN statistic (effects/static_effects_v2.json); (2) the same statistic from the posterior mean on THIS 128-point
        # subset, which isolates the subset effect; (3) the mean over draws of the absolute statistic (E|d| rather than |E d|), which
        # adds the operation's effect. Differences between (1) and (2) are the subset; between (2) and (3) the operation.
        mean_all = gc.original_scale_mean(is_log, g, Xall)
        sub_stat = np.empty(len(PARAMS))
        for i in range(len(PARAMS)):
            a0 = 2 * i * N_POINTS; b0 = a0 + N_POINTS
            sub_stat[i] = np.abs((mean_all[b0:b0 + N_POINTS] - mean_all[a0:a0 + N_POINTS]) / offsets[i][1]).mean()
        sub_order = list(np.argsort(-sub_stat))
        rec = {"seconds": round(time.time() - t1, 1), "per_parameter": {}}
        for i, p in enumerate(PARAMS):
            rk = ranks[:, i]
            rec["per_parameter"][p] = {"stat_mean_over_draws": float(point[i]), "stat_p05": float(np.percentile(stats[:, i], 5)), "stat_p95": float(np.percentile(stats[:, i], 95)),
                                       "rank_of_expected_abs_stat_128": int(order.index(i) + 1), "rank_point": int(order.index(i) + 1),                                        "stat_posterior_mean_128": float(sub_stat[i]), "rank_posterior_mean_stat_128": int(sub_order.index(i) + 1),
                                       "rank_p05": int(np.percentile(rk, 5)), "rank_p95": int(np.percentile(rk, 95)), "rank_mode": int(np.bincount(rk).argmax()),
                                       "share_draws_at_point_rank": float(np.mean(rk == order.index(i) + 1))}
            if resp in diag:
                dd = diag[resp]["rank_uncertainty"]["per_parameter"][p]
                rec["per_parameter"][p]["diagnostic_independent_rank_p05_p95"] = [dd["rank_p05"], dd["rank_p95"]]
                # the GOVERNING point rank is the 8,192-point population ranking of effects/static_effects_v2.json; rank_point above is the
                # ordering of the 128-point mean over draws, a noisier point estimate kept only to locate the draws
                rec["per_parameter"][p]["population_point_rank_8192"] = int(dd["rank_point"])
                rec["per_parameter"][p]["share_draws_at_population_rank"] = float(np.mean(rk == dd["rank_point"]))
        rec["ranking_by_mean_stat"] = [(PARAMS[i], float(point[i])) for i in order]
        if resp in diag:
            rec["point_rank_disagreements_128_vs_8192"] = [(p, v["rank_point"], v["population_point_rank_8192"]) for p, v in rec["per_parameter"].items() if v["rank_point"] != v["population_point_rank_8192"]]
            rec["subset_effect_posterior_mean_128_vs_8192"] = [(p, v["rank_posterior_mean_stat_128"], v["population_point_rank_8192"]) for p, v in rec["per_parameter"].items() if v["rank_posterior_mean_stat_128"] != v["population_point_rank_8192"]]
            rec["operation_effect_expected_abs_vs_posterior_mean_128"] = [(p, v["rank_of_expected_abs_stat_128"], v["rank_posterior_mean_stat_128"]) for p, v in rec["per_parameter"].items() if v["rank_of_expected_abs_stat_128"] != v["rank_posterior_mean_stat_128"]]
            rec["intervals_differing_from_independence"] = [p for p, v in rec["per_parameter"].items() if [v["rank_p05"], v["rank_p95"]] != v["diagnostic_independent_rank_p05_p95"]]
        out["responses"][resp] = rec
        print(f"{resp:8s} {rec['seconds']:5.1f}s  coherent ranks: " + ", ".join(f"{PARAMS[i]} {rec['per_parameter'][PARAMS[i]]['rank_point']} [{rec['per_parameter'][PARAMS[i]]['rank_p05']}-{rec['per_parameter'][PARAMS[i]]['rank_p95']}]" for i in order[:6]), flush=True)
    out["seconds"] = round(time.time() - t0, 1); out["machine"] = os.environ.get("COMPUTERNAME", "")
    out["method"] = "one joint posterior draw over all parameters' evaluation pairs per response; ranks recomputed within each draw; supersedes the independence-based diagnostic ranks where they differ"
    (HERE / "effects" / "static_rank_uncertainty_joint.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 1e coherent joint-draw rank uncertainty computed for five static models in {out['seconds']:.0f} s (effects/static_rank_uncertainty_joint.json); governs over the independence-based diagnostic ranks where they differ.\n")
    print(f"done in {out['seconds']:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
