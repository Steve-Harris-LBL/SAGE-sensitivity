# The Asus side of FROM-DELL17-727 item 8: stage 4b's 1,200 static training rows refitted for L_mean, L_sd and L_p5 under treatment one
# THROUGH STAGE 5B'S OWN CODE PATH (gpfit_common.task_fit with per-row noise, stage5b's add_row_noise and score_block), scored on the
# original 60 and the extension's 60 with each held row's own variance, beside the stored 1e-6 models. DELL-17's independent proof
# (proof_treatment_one_20260927.py, FROM-DELL17-728) reports: L_mean 0.1497 / 0.1353, coverage 0.917 / 0.917, e at 1e-6, all twelve
# ranks identical; L_p5 0.1642 / 0.1622, coverage 0.933 / 0.933; L_sd 0.4084 / 0.3981, ranks 9 and 10 swapped. The two must agree to
# the reported digits; a disagreement is a finding. Serial on one core beside the campaign. Output: _proof_treatment_one_asus_20260927.json.
import sys, time, json, pickle
sys.argv = ["x"]
import __main__
import numpy as np, pandas as pd
import stage5b_gradient_1to9_fits as s5
import gpfit_common as gc

__main__.HomoscedasticNoise = gc.HomoscedasticNoise
DELL = {"L_mean": {"original60": 0.1497, "fresh60": 0.1353, "cov": (0.917, 0.917)}, "L_p5": {"original60": 0.1642, "fresh60": 0.1622, "cov": (0.933, 0.933)},
        "L_sd": {"original60": 0.4084, "fresh60": 0.3981, "cov": None}}
t0 = time.time()
s_tr = pd.read_csv("predictions/static_train_rows.csv"); s_te = pd.read_csv("predictions/static_test_rows.csv")
x_tr = pd.read_csv(str(s5.STAGE4_ARCHIVE / "extension_train_rows.csv")); x_va = pd.read_csv(str(s5.STAGE4_ARCHIVE / "extension_val_rows.csv"))
# stage 4b's unit box (5 to 9), NOT widened: this proof reproduces stage 4b's fits, so the coordinates must be stage 4b's
frames = [s5.add_row_noise(d) for d in (s_tr, s_te, x_tr, x_va)]
s_tr, s_te, x_tr, x_va = frames
chk = s5.check_noise_against_stored(frames); print("noise check against DELL-17's file:", chk, flush=True)
tr = pd.concat([s_tr, x_tr], ignore_index=True)
X = tr[s5.UCOLS].to_numpy(float); XH = np.vstack([s_te[s5.UCOLS].to_numpy(float), x_va[s5.UCOLS].to_numpy(float)])
s4 = json.load(open(str(s5.STAGE4_ARCHIVE / "summary.json"), encoding="utf-8"))
U = np.load("predictions/population_u_8192_equal_shares.npy")
out = {"noise_check": chk, "responses": {}}
for resp in ("L_mean", "L_p5", "L_sd"):
    crit = s5.RESPONSES[resp][1]; y = tr[resp].to_numpy(float); yh = np.concatenate([s_te[resp].to_numpy(float), x_va[resp].to_numpy(float)])
    v = tr[s5.VCOL[resp]].to_numpy(float); vh = np.concatenate([s_te[s5.VCOL[resp]].to_numpy(float), x_va[s5.VCOL[resp]].to_numpy(float)])
    t = time.time()
    r = gc.task_fit((False, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"proof_t1_{resp}", crit, 1e-6, v, vh))
    g = pickle.loads(r.pop("_pickle")); hp = r["held_pred"]; m, s, e = np.asarray(hp["m"]), np.asarray(hp["s"]), float(hp["noise_var"])
    sc = {"original60": s5.score_block(False, crit, m[:60], s[:60], e, yh[:60], vh[:60]), "fresh60": s5.score_block(False, crit, m[60:], s[60:], e, yh[60:], vh[60:])}
    eff = gc.effects(False, g, U, s5.PARAMS, s5.OLD_RANGES, np.random.default_rng(gc.SEED + 7), discrete={s5.I_HOURS: [0.0, 0.5, 1.0]}, log_index=s5.I_PRICE)
    new_rank = [p for p, _ in eff["ranking"]]; old_rank = [p for p, _ in s4["effects"][resp]["ranking"]] if resp in s4["effects"] else None
    rec = {"e": e, "kept_at_bound": r["kept_at_bound"], "per_row_noise_variance_rms": r["per_row_noise_variance_rms"], "fit_seconds": r["seconds"],
           "rmse_over_sd": {k: sc[k]["rmse_over_sd"] for k in sc}, "picp95_predictive": {k: sc[k]["picp95_predictive"] for k in sc},
           "dell17_reported": DELL[resp], "ranking_new": eff["ranking"][:12], "ranking_stage4b": s4["effects"].get(resp, {}).get("ranking"),
           "ranks_identical_to_stage4b": (new_rank == old_rank) if old_rank else None,
           "rank_changes": ([p for p in s5.PARAMS if old_rank.index(p) != new_rank.index(p)] if old_rank else None)}
    rec["agrees_with_dell17_to_4_decimals"] = bool(abs(sc["original60"]["rmse_over_sd"] - DELL[resp]["original60"]) < 5e-5 and abs(sc["fresh60"]["rmse_over_sd"] - DELL[resp]["fresh60"]) < 5e-5)
    out["responses"][resp] = rec
    print(f"{resp}: e {e:.3g} at_bound {r['kept_at_bound']} rmse/sd {sc['original60']['rmse_over_sd']:.4f} / {sc['fresh60']['rmse_over_sd']:.4f} (DELL-17 {DELL[resp]['original60']} / {DELL[resp]['fresh60']}) "
          f"cov {sc['original60']['picp95_predictive']:.3f} / {sc['fresh60']['picp95_predictive']:.3f} ranks identical {rec['ranks_identical_to_stage4b']} changes {rec['rank_changes']} {time.time() - t:.0f} s", flush=True)
out["seconds_total"] = round(time.time() - t0, 1)
json.dump(out, open("_proof_treatment_one_asus_20260927.json", "w", encoding="utf-8"), indent=1, default=str)
print("done", out["seconds_total"], "s", flush=True)
