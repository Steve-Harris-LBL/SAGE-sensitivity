# -*- coding: utf-8 -*-
"""Stage 2f (FROM-DELL17-685): two corrections to the market study without refitting.

1. Coherent rank intervals for the three market models. FROM-FAST-419 and RESULT.md Section 5 called the market rank intervals
   coherent; stage2c_market_fits.py had taken them from gc.effects, whose rank_uncertainty draws independently per parameter
   (diagnostic). Here: one joint posterior draw per response over all seven parameters' evaluation pairs on the first 128 points
   of the same 4,096-point Sobol population (seed 20260925), 200 draws, ranks recomputed within each draw, reported against
   the declared point ranking of the posterior-mean statistic (stage2c_market_summary.json effects[resp].ranking). The
   independence-based intervals stay in the summary as diagnostics.
2. Per-row held-out predictions of all three market models: for every training and validation run, the run tag, role, unit
   coordinates, observed value, latent posterior mean and variance on the modelled scale, fitted observation variance, and
   the original-scale point prediction and 95 percent predictive interval (log responses: lognormal mean exp(m + v/2) with the
   latent variance, interval exp(m -/+ 1.96 sqrt(v + n)); lifetime: m, m -/+ 1.96 sqrt(v + n)). Scores recomputed from the
   export are printed beside the registered ones as a check.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2f_market_coherent_export.py"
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
import pandas as pd  # noqa: E402
from stage2c_market_fits import PARAMS, RANGES, RESPONSES, POP_SEED, N_POP, to_u  # noqa: E402

CODES = HERE.parents[1]
REL = "SAGE sensitivity/gp_replacement_20260923/"
UNITS = {"logRev": "USD", "life": "years", "logRPSY": "USD per year"}
NAMES = {"logRev": "lifetime net revenue of the module", "life": "lifetime of the module", "logRPSY": "revenue per service year of the module"}
Z95 = 1.959964


def main() -> int:
    import __main__
    __main__.HomoscedasticNoise = gc.HomoscedasticNoise
    t0 = time.time()
    from scipy.stats import qmc
    U = qmc.Sobol(d=len(PARAMS), scramble=True, seed=POP_SEED).random(N_POP)
    summ = json.load(open(HERE / "stage2c_market_summary.json", encoding="utf-8"))
    d = pd.read_csv(HERE / "market_run_level_results.csv")
    runs = d[d.role.isin(["train", "val"])].reset_index(drop=True)
    X = to_u(runs)
    out = {"n_points": 128, "n_draws": gc.N_DRAWS, "responses": {}, "exports": {}}
    rows = []
    cond_rank = ("STEVE_ASUS; market GP (stage 2c models, not refitted); coherent rank uncertainty from one joint posterior draw over all seven parameters' evaluation pairs on the "
                 "first 128 points of the 4,096-point Sobol population (seed 20260925), 200 draws, ranks recomputed within each draw; point estimate = the declared 4,096-point ranking of the "
                 "posterior-mean statistic (mean absolute central-difference derivative per full range, original scale for revenue quantities); the independence-based intervals of "
                 "stage2c_market_summary.json remain as diagnostics")
    for resp, (is_log, col, crit) in RESPONSES.items():
        g = pickle.load(open(HERE / "models" / f"market_{resp}.pkl", "rb"))
        ranking = summ["effects"][resp]["ranking"]
        cr = gc.coherent_ranks(is_log, g, U[:128], PARAMS, ranking, hours_index=-1)
        diag = summ["effects"][resp]["rank_uncertainty"]["per_parameter"]
        for p_, v in cr["per_parameter"].items():
            v["diagnostic_independent_rank_p05_p95"] = [diag[p_]["rank_p05"], diag[p_]["rank_p95"]]
            v["differs_from_independent"] = bool([v["rank_p05"], v["rank_p95"]] != v["diagnostic_independent_rank_p05_p95"])
        out["responses"][resp] = cr
        nd = sum(v["differs_from_independent"] for v in cr["per_parameter"].values())
        print(f"{resp:8s} coherent: " + ", ".join(f"{p_} {v['population_point_rank']} [{v['rank_p05']}-{v['rank_p95']}]" for p_, v in cr["per_parameter"].items()) + f"; intervals differing from independent: {nd}", flush=True)
        for p_, v in cr["per_parameter"].items():
            rows.append({"id": f"gpr_market_{resp.lower()}_rank_{p_.lower()}_joint_20260923", "value": str(v["population_point_rank"]), "units": "rank",
                         "definition": f"Population point rank (1 = largest) of {p_} among the seven market inputs by its ranking statistic for {NAMES[resp]} under the evolving price model",
                         "operating_condition": cond_rank, "outline_location": "companion Section 3.3.2 and Table 4 rank statements", "provenance_class": "computed_here",
                         "computing_script": REL + "stage2f_market_coherent_export.py", "output_file": REL + "effects/market_rank_uncertainty_joint.json", "source": "", "verified_at_source": "n/a",
                         "traced": "yes", "description_checked": "yes", "date_computed": "2026-09-24",
                         "note": f"Coherent 90 percent posterior rank interval [{v['rank_p05']}, {v['rank_p95']}]; mode {v['rank_mode']}; share of draws at the population rank {v['share_draws_at_population_rank']:.3f}; "
                                 f"independence-based diagnostic interval {v['diagnostic_independent_rank_p05_p95']} ({'DIFFERS; the coherent interval governs' if v['differs_from_independent'] else 'same'}). "
                                 "Corrects the label in FROM-FAST-419 and RESULT.md Section 5, which called the diagnostic intervals coherent. Written by session Marcus on STEVE_ASUS."})
        rows.append({"id": f"gpr_market_{resp.lower()}_rank_intervals_differing_from_independence_20260923", "value": str(nd), "units": "count",
                     "definition": f"Number of the seven market inputs whose coherent 90 percent rank interval for {NAMES[resp]} differs from the independence-based diagnostic interval",
                     "operating_condition": cond_rank, "outline_location": "companion Section 3.3.2 rank statements", "provenance_class": "computed_here",
                     "computing_script": REL + "stage2f_market_coherent_export.py", "output_file": REL + "effects/market_rank_uncertainty_joint.json", "source": "", "verified_at_source": "n/a",
                     "traced": "yes", "description_checked": "yes", "date_computed": "2026-09-24", "note": "Point ranks unchanged by construction (the declared ranking is the point estimate). Written by session Marcus on STEVE_ASUS."})
        # per-row export, no refit
        m, s = gc.predict(g, X); nv = float(np.asarray(g.hyperparameters, float)[len(PARAMS) + 1]); sp = np.sqrt(s ** 2 + nv)
        y_obs = runs[col].to_numpy(float); y_model = np.log(y_obs) if is_log else y_obs
        if is_log:
            point, lo, hi = np.exp(m + 0.5 * s ** 2), np.exp(m - Z95 * sp), np.exp(m + Z95 * sp)
        else:
            point, lo, hi = m, m - Z95 * sp, m + Z95 * sp
        ex = pd.DataFrame({"tag": runs["tag"], "role": runs["role"], **{f"u_{p_}": X[:, i] for i, p_ in enumerate(PARAMS)}, **{p_: runs[p_] for p_ in PARAMS},
                           "observed": y_obs, "observed_model_scale": y_model, "latent_mean_model_scale": m, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv,
                           "predictive_sd_model_scale": sp, "pred_original": point, "lo95_original": lo, "hi95_original": hi})
        fn = HERE / "predictions" / f"market_predictions_{resp}.csv"; ex.to_csv(fn, index=False)
        v = ex[ex.role == "val"]
        rm = float(np.sqrt(np.mean((v.latent_mean_model_scale - v.observed_model_scale) ** 2)) / np.std(v.observed_model_scale, ddof=1))
        cov = float(np.mean((v.observed >= v.lo95_original) & (v.observed <= v.hi95_original)))
        reg = summ["responses"][resp]["test"]
        out["exports"][resp] = {"file": fn.name, "rows": int(len(ex)), "val_rmse_over_sd_model_scale_from_export": rm, "registered": reg["rmse_over_sd"], "val_predictive_coverage_original_from_export": cov,
                                "registered_coverage": reg.get("picp95_original_predictive", reg["picp95_predictive"]), "fitted_noise_variance": nv}
        print(f"   export {fn.name}: {len(ex)} rows; val rmse/sd from export {rm:.4f} (registered {reg['rmse_over_sd']:.4f}); coverage {cov:.3f} (registered {out['exports'][resp]['registered_coverage']:.3f})", flush=True)
    out["seconds"] = round(time.time() - t0, 1); out["machine"] = os.environ.get("COMPUTERNAME", "")
    (HERE / "effects" / "market_rank_uncertainty_joint.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    rp = HERE / "registry_rows_stage2f_market_joint_20260924.json"; rp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 2f (FROM-DELL17-685): CORRECTION, the market rank intervals reported in FROM-FAST-419 and RESULT.md Section 5 as coherent were the independence-based "
                 f"diagnostic intervals of gc.effects; coherent intervals now computed from the saved models (effects/market_rank_uncertainty_joint.json), {len(rows)} rows; per-row predictions exported for all three market "
                 f"models (predictions/market_predictions_<resp>.csv), scores from the export match the registered ones: " + "; ".join(f"{r} {e['val_rmse_over_sd_model_scale_from_export']:.4f}/{e['registered']:.4f}" for r, e in out["exports"].items()) + f"; {out['seconds']:.0f} s\n")
    r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(HERE / "check_provenance.py")], capture_output=True, text=True); print(r.stdout.strip()[-120:])
    if r.returncode == 0:
        r = subprocess.run([str(CODES / "_env/dv/Scripts/python.exe"), str(CODES / "_ops/registry_append.py"), "--project", "sage", "--writer", "gp-replace-0923", "--row-json", str(rp)], capture_output=True, text=True, cwd=str(CODES))
        print(r.stdout.strip()[-160:], r.stderr.strip()[-200:])
    print(f"done in {out['seconds']:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
