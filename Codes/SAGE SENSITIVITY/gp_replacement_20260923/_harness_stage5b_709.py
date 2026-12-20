# Exercises the FROM-DELL17-709 additions to stage5b on the stage 4b static 1,200-run models, so they are proven before the campaign lands.
import sys, time
sys.argv = ["x"]
import __main__, pickle
import numpy as np, pandas as pd
import stage5b_gradient_1to9_fits as s5
import gpfit_common as gc

__main__.HomoscedasticNoise = gc.HomoscedasticNoise
U = np.load("predictions/population_u_8192_equal_shares.npy")
g = pickle.load(open("stage4_runs/n600_20260925_205809/static1200_L_mean.pkl", "rb"))
t = time.time(); print("oor", s5.out_of_range_counts("L_mean", False, g, U), round(time.time() - t, 1), "s")
t = time.time(); mp = s5.map_points("static", g, U, 0.01); print("map", mp.shape, mp["class"].value_counts().to_dict(), round(time.time() - t, 1), "s")
print("map phys check: gradient", mp["vertical_temp_gradient_C"].min().round(3), mp["vertical_temp_gradient_C"].max().round(3), "hours", sorted(mp["num_discharge_hours"].unique()), "price", mp["degradation_price_usd_per_unit_fade"].min().round(0), mp["degradation_price_usd_per_unit_fade"].max().round(0))
t = time.time(); cv = s5.response_curves("static", "L_mean", False, g, U); print("curves", cv.shape, cv.parameter.nunique(), "params;", round(time.time() - t, 1), "s")
print(cv[cv.parameter == "vertical_temp_gradient_C"][["u", "value", "mean_of_posterior_mean_original", "mean_latent_sd_model_scale"]].iloc[[0, 20, 40]].to_string())
print(cv[cv.parameter == "num_discharge_hours"][["u", "value", "mean_of_posterior_mean_original"]].to_string())
gl = pickle.load(open("stage4_runs/n600_20260925_205809/static1200_logR.pkl", "rb"))
t = time.time(); cv2 = s5.response_curves("static", "logR", True, gl, U); print("log curves", cv2.shape, round(time.time() - t, 1), "s")
print("oor logR", s5.out_of_range_counts("logR", True, gl, U)["n_below_lower"])
te = s5.widen(pd.read_csv("predictions/static_test_rows.csv")); m, s = gc.predict(g, te[s5.UCOLS].to_numpy(float))
hf = s5.holdout_frame("L_mean", False, te, m, s, 0.01); print("holdout frame", hf.shape); print(list(hf.columns))
xv = s5.widen(pd.read_csv("stage4_runs/n600_20260925_205809/extension_val_rows.csv")); m2, s2 = gc.predict(g, xv[s5.UCOLS].to_numpy(float))
hf2 = s5.holdout_frame("L_mean", False, xv, m2, s2, 0.01); print("holdout frame without phys columns", hf2.shape, "gradient from u:", hf2["vertical_temp_gradient_C"].min().round(3), hf2["vertical_temp_gradient_C"].max().round(3))
