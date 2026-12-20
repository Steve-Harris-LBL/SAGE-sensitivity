# Proves coherent_ranks_wide at 512 points (memory and time) on the stage 4b static L_mean model; function test only, not a finding.
import sys, time
sys.argv = ["x"]
import __main__, pickle, json
import numpy as np
import stage5b_gradient_1to9_fits as s5
import gpfit_common as gc

__main__.HomoscedasticNoise = gc.HomoscedasticNoise
U = np.load("predictions/population_u_8192_equal_shares.npy")
g = pickle.load(open("stage4_runs/n600_20260925_205809/static1200_L_mean.pkl", "rb"))
ranking = json.load(open("stage4_runs/n600_20260925_205809/summary.json"))["effects"]["L_mean"]["ranking"]
t = time.time()
out = s5.coherent_ranks_wide(False, g, U, ranking, s5.I_HOURS)
print("n_points", out["n_points"], "fallback", out["fallback_note"], "seconds", round(time.time() - t, 1), flush=True)
print("outside", out["n_population_ranks_outside_interval"], out["parameters_outside_interval"])
for p, r in out["per_parameter"].items():
    print("%-36s pop %2d sub %2d [%2d, %2d] share %.3f" % (p, r["population_point_rank"], r["subsample_point_rank"], r["rank_p05"], r["rank_p95"], r["share_draws_at_population_rank"]))
