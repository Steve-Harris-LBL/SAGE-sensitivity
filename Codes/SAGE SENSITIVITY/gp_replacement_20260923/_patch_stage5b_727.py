# One-shot patch of stage5b_gradient_1to9_fits.py for FROM-DELL17-727 (Steve's ruling of 2026-09-27 about 17:30, ticket 93): the three
# lifetime responses carry each run's measured sampling variance plus one learned constant; held-out predictive intervals add the
# held row's own variance; the old-noise fits are made once more for the comparison the paper needs; map_points' predictive SD uses
# the spread model. Kept beside the script as the record of the edit.
from pathlib import Path

p = Path(__file__).resolve().parent / "stage5b_gradient_1to9_fits.py"
s = p.read_text(encoding="utf-8")

# 1. the noise helper (DELL-17's instrument, imported by path so both machines compute identical variances) and constants
old = 'GRAD = "vertical_temp_gradient_C"\n'
new = '''import importlib.util as _ilu
_fn_spec = _ilu.spec_from_file_location("fleet_noise_20260927", HERE.parent / "_ops" / "gp_assembly_20260926" / "fleet_noise_20260927.py")
fn = _ilu.module_from_spec(_fn_spec); _fn_spec.loader.exec_module(fn)      # row_noise, fleet_file, truncated_lifetimes; B = 2000, seeded from the run name
NOISE_RESPONSES = ("L_mean", "L_sd", "L_p5")        # treatment one applies to these; logR, C and logRPSY keep one learned constant (FROM-DELL17-727 item 1)
VCOL = {r: f"var_{r}" for r in NOISE_RESPONSES}
NOISE_STORED_CSV = HERE.parent / "_ops" / "gp_assembly_20260926" / "per_row_noise_stored_20260927.csv"
GRAD = "vertical_temp_gradient_C"
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 2. measured per-row noise for every row frame, checked against the row's own statistics and against DELL-17's stored file
old = 'def u_of_phys(p: str, v: float) -> float:\n'
new = '''def add_row_noise(df: pd.DataFrame) -> pd.DataFrame:
    """Each row's measured sampling variances of L_mean, L_sd and L_p5 from its own fleet file (fleet_noise_20260927.row_noise, B = 2000,
    seeded from the run name). Refuses if the recomputed statistics differ from the row's stored values, which would mean a mis-joined
    fleet file. Returns the frame with var_L_mean, var_L_sd, var_L_p5 added."""
    df = df.copy(); vals = {c: [] for c in VCOL.values()}
    for rn, Lm, Ls, Lp in zip(df["run_name"], df["L_mean"], df["L_sd"], df["L_p5"]):
        life = fn.truncated_lifetimes(fn.fleet_file(rn)); r = fn.row_noise(life, rn)
        if abs(r["L_mean"] - Lm) > 1e-9 or abs(r["L_sd"] - Ls) > 1e-9 or abs(r["L_p5"] - Lp) > 1e-9:
            raise SystemExit(f"REFUSING: {rn}: recomputed statistics {r['L_mean']}, {r['L_sd']}, {r['L_p5']} differ from the row's {Lm}, {Ls}, {Lp}")
        for resp, c in VCOL.items():
            vals[c].append(r[f"var_{resp}"])
    for c, v in vals.items():
        df[c] = v
    return df


def check_noise_against_stored(frames: list) -> dict:
    """Compares the variances computed here with DELL-17's per_row_noise_stored_20260927.csv where a run appears in both; a difference is a finding."""
    if not NOISE_STORED_CSV.exists():
        return {"stored_file": None, "compared": 0}
    st = pd.read_csv(NOISE_STORED_CSV).set_index("run_name")
    n, worst = 0, 0.0
    for d in frames:
        common = d[d["run_name"].isin(st.index)]
        for c in VCOL.values():
            diff = np.abs(common[c].to_numpy(float) - st.loc[common["run_name"], c].to_numpy(float))
            if len(diff):
                worst = max(worst, float(diff.max())); n += int(len(diff))
    return {"stored_file": str(NOISE_STORED_CSV.relative_to(CODES)), "compared": n, "max_abs_difference": worst, "agree_to_1e-12": bool(worst <= 1e-12)}


def u_of_phys(p: str, v: float) -> float:
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 3. scoring and holdout frames carry the held row's own variance
old = '''def score_block(is_log: bool, crit: float, m: np.ndarray, s: np.ndarray, nv: float, y: np.ndarray) -> dict:
    sp = np.sqrt(s ** 2 + nv); z = (y - m) / sp
'''
new = '''def score_block(is_log: bool, crit: float, m: np.ndarray, s: np.ndarray, nv: float, y: np.ndarray, v=None) -> dict:
    vv = np.zeros(len(y)) if v is None else np.asarray(v, float)
    sp = np.sqrt(s ** 2 + nv + vv); z = (y - m) / sp
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''    d["meets_rmse"] = bool(d["rmse_over_sd"] < crit); d["meets_coverage"] = bool(gc.COVERAGE_BAND[0] <= d["picp95_predictive"] <= gc.COVERAGE_BAND[1]); d["meets"] = bool(d["meets_rmse"] and d["meets_coverage"])
    return d
'''
new = '''    d["meets_rmse"] = bool(d["rmse_over_sd"] < crit); d["meets_coverage"] = bool(gc.COVERAGE_BAND[0] <= d["picp95_predictive"] <= gc.COVERAGE_BAND[1]); d["meets"] = bool(d["meets_rmse"] and d["meets_coverage"])
    d["picp95_latent_diagnostic"] = float(np.mean(np.abs(y - m) <= Z95 * np.maximum(s, 1e-12))); d["mean_predictive_sd"] = float(sp.mean())
    d["measured_noise_var_rms_held"] = None if v is None else float(np.sqrt(np.mean(vv ** 2)))
    return d
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = 'def holdout_frame(resp: str, is_log: bool, te: pd.DataFrame, m: np.ndarray, s: np.ndarray, nv: float) -> pd.DataFrame:\n    point, lo, hi = back(is_log, m, s, nv)\n'
new = 'def holdout_frame(resp: str, is_log: bool, te: pd.DataFrame, m: np.ndarray, s: np.ndarray, nv: float, v=None) -> pd.DataFrame:\n    vv = np.zeros(len(m)) if v is None else np.asarray(v, float)\n    point, lo, hi = back(is_log, m, np.sqrt(s ** 2 + vv), nv)\n'
assert s.count(old) == 1; s = s.replace(old, new)
old = '"predictive_sd_model_scale": np.sqrt(s ** 2 + nv),\n'
new = '"predictive_sd_model_scale": np.sqrt(s ** 2 + nv + vv), "measured_noise_var": vv, "predictive_sd": np.sqrt(s ** 2 + nv + vv),\n'
assert s.count(old) == 1; s = s.replace(old, new)

# 4. map_points: predictive SD from the spread model's posterior mean (FROM-DELL17-727 item 5)
old = '''def map_points(arm: str, g, U: np.ndarray, noise_var: float) -> pd.DataFrame:
    """FROM-DELL17-709 item 4: every population point with its coordinates, predicted mean truncated lifetime, predictive SD and class."""
    m, s = gc.predict(g, U); sp = np.sqrt(s ** 2 + noise_var)
'''
new = '''def map_points(arm: str, g, U: np.ndarray, noise_var: float, g_sd=None) -> pd.DataFrame:
    """FROM-DELL17-709 item 4: every population point with its coordinates, predicted mean truncated lifetime, predictive SD and class.
    FROM-DELL17-727 item 5: the predictive SD adds (the spread model's posterior mean at the point)^2 / 100, the measured-noise analogue, to the learned constant."""
    m, s = gc.predict(g, U)
    v = (gc.original_scale_mean(False, g_sd, U) ** 2) / 100.0 if g_sd is not None else np.zeros(len(U))
    sp = np.sqrt(s ** 2 + noise_var + v)
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''                         "pred_L_mean_years": m, "latent_sd_years": s, "predictive_sd_years": sp, "class": cls})
'''
new = '''                         "pred_L_mean_years": m, "latent_sd_years": s, "measured_noise_var_from_sd_model": v, "predictive_sd_years": sp, "class": cls})
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 5. the row noise is computed for every frame after widening
old = '''    s_tr, s_te, x_tr, x_va, e_tr, e_te = (widen(d) for d in (s_tr, s_te, x_tr, x_va, e_tr, e_te))
'''
new = '''    s_tr, s_te, x_tr, x_va, e_tr, e_te = (add_row_noise(widen(d)) for d in (s_tr, s_te, x_tr, x_va, e_tr, e_te))
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''    (n_s, used_s), (n_e, used_e) = new_rows(design, "static"), new_rows(design, "evolving")
'''
new = '''    (n_s, used_s), (n_e, used_e) = new_rows(design, "static"), new_rows(design, "evolving")
    n_s, n_e = (add_row_noise(d) if len(d) else d for d in (n_s, n_e))
    noise_check = check_noise_against_stored([s_tr, s_te, x_tr, x_va, e_tr, e_te, n_s, n_e])
    log(f"per-row noise: {noise_check}")
    if noise_check.get("compared") and not noise_check["agree_to_1e-12"]:
        raise SystemExit(f"REFUSING: per-row noise computed here differs from DELL-17's stored file: {noise_check}")
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 6. jobs: treatment one for the lifetime responses (final and CV), plus the old-noise final for the comparison
old = '''        for resp, (is_log, crit) in RESPONSES.items():
            y = tr[resp].to_numpy(float); yh = np.concatenate([h[resp].to_numpy(float) for h in held.values()])
            jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final", crit))
            for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
                jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"g19_{arm}_{resp}_cv{k}", crit))
'''
new = '''        for resp, (is_log, crit) in RESPONSES.items():
            y = tr[resp].to_numpy(float); yh = np.concatenate([h[resp].to_numpy(float) for h in held.values()])
            if resp in NOISE_RESPONSES:
                v = tr[VCOL[resp]].to_numpy(float); vh = np.concatenate([h[VCOL[resp]].to_numpy(float) for h in held.values()])
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final", crit, 1e-6, v, vh))
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final_oldnoise", crit, 1e-6, None, vh))     # the comparison the paper needs (727 item 7)
                for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
                    jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"g19_{arm}_{resp}_cv{k}", crit, 1e-6, v[itr], v[ite]))
            else:
                jobs.append((is_log, "final", X, y, XH, yh, gc.N_STARTS, gc.SEED, f"g19_{arm}_{resp}_final", crit))
                for k, (itr, ite) in enumerate(gc.folds(len(X), 5, gc.SEED)):
                    jobs.append((is_log, "cv", X[itr], y[itr], X[ite], y[ite], gc.CV_STARTS, gc.SEED + k, f"g19_{arm}_{resp}_cv{k}", crit))
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 7. per-response scoring with the held rows' variances, the noise fields, and the old-noise comparison
old = '''            hp = r["held_pred"]; m, s, nv = np.asarray(hp["m"], float), np.asarray(hp["s"], float), float(hp["noise_var"])
            sc = {}; i0 = 0
            for key, h in held.items():
                n = len(h); y = h[resp].to_numpy(float)
                sc[key] = score_block(is_log, crit, m[i0:i0 + n], s[i0:i0 + n], nv, y)
                holdout_frame(resp, is_log, h, m[i0:i0 + n], s[i0:i0 + n], nv).to_csv(arch / f"holdout_predictions_{arm}_{key}_{resp}.csv", index=False)
                i0 += n
            sc["union"] = score_block(is_log, crit, m, s, nv, np.concatenate([h[resp].to_numpy(float) for h in held.values()]))
            A["responses"][resp] = {"scores": sc, "meets_every_holdout": bool(all(v["meets"] for k, v in sc.items() if k != "union")),
                                    "cv_rmse_over_sd_mean": float(np.mean([res[f"g19_{arm}_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                    "kept_success": r["kept_success"], "kept_nit": r["kept_nit"], "kept_at_bound": r["kept_at_bound"], "hyperparameters": r["hyperparameters"], "fitted_noise_sd": float(np.sqrt(nv))}
'''
new = '''            hp = r["held_pred"]; m, s, nv = np.asarray(hp["m"], float), np.asarray(hp["s"], float), float(hp["noise_var"])
            vh_all = None if hp.get("v") is None else np.asarray(hp["v"], float)
            sc = {}; i0 = 0
            for key, h in held.items():
                n = len(h); y = h[resp].to_numpy(float); vh = None if vh_all is None else vh_all[i0:i0 + n]
                sc[key] = score_block(is_log, crit, m[i0:i0 + n], s[i0:i0 + n], nv, y, vh)
                holdout_frame(resp, is_log, h, m[i0:i0 + n], s[i0:i0 + n], nv, vh).to_csv(arch / f"holdout_predictions_{arm}_{key}_{resp}.csv", index=False)
                i0 += n
            sc["union"] = score_block(is_log, crit, m, s, nv, np.concatenate([h[resp].to_numpy(float) for h in held.values()]), vh_all)
            A["responses"][resp] = {"scores": sc, "meets_every_holdout": bool(all(v["meets"] for k, v in sc.items() if k != "union")),
                                    "cv_rmse_over_sd_mean": float(np.mean([res[f"g19_{arm}_{resp}_cv{k}"]["held"]["rmse_over_sd"] for k in range(5)])),
                                    "kept_success": r["kept_success"], "kept_nit": r["kept_nit"], "kept_at_bound": r["kept_at_bound"], "hyperparameters": r["hyperparameters"], "fitted_noise_sd": float(np.sqrt(nv)),
                                    "noise_model": r.get("noise_model"), "learned_noise_constant_e": nv, "per_row_noise_variance_rms": r.get("per_row_noise_variance_rms"),
                                    "per_row_noise_source": ("fleet_noise_20260927.row_noise on each run's own fleet file, lifetimes truncated at 20 y, B = 2000 seeded from the run name" if resp in NOISE_RESPONSES else None)}
            if resp in NOISE_RESPONSES:
                # FROM-DELL17-727 item 7: the same rows fitted once more under the old noise (one learned constant, floor 1e-6), scored as stage 4b scored and with the measured variance added
                ro = res[f"g19_{arm}_{resp}_final_oldnoise"]; g_old = pickle.loads(ro.pop("_pickle"))
                with open(arch / f"{arm}_{resp}_oldnoise.pkl", "wb") as fh:
                    pickle.dump(g_old, fh)
                hpo = ro["held_pred"]; mo, so, nvo = np.asarray(hpo["m"], float), np.asarray(hpo["s"], float), float(hpo["noise_var"])
                sco, scov = {}, {}; i0 = 0
                for key, h in held.items():
                    n = len(h); y = h[resp].to_numpy(float)
                    sco[key] = score_block(is_log, crit, mo[i0:i0 + n], so[i0:i0 + n], nvo, y); scov[key] = score_block(is_log, crit, mo[i0:i0 + n], so[i0:i0 + n], nvo, y, vh_all[i0:i0 + n]); i0 += n
                yall = np.concatenate([h[resp].to_numpy(float) for h in held.values()])
                sco["union"] = score_block(is_log, crit, mo, so, nvo, yall); scov["union"] = score_block(is_log, crit, mo, so, nvo, yall, vh_all)
                eff_old = gc.effects(is_log, g_old, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
                A.setdefault("noise_comparison", {})[resp] = {"old_noise": {"noise_model": ro.get("noise_model"), "learned_noise_constant_e": nvo, "scores_as_reported": sco, "scores_with_measured_noise": scov,
                                                                            "kept_at_bound": ro["kept_at_bound"], "hyperparameters": ro["hyperparameters"], "ranking": eff_old["ranking"], "model_file": f"{rel_arch}/{arm}_{resp}_oldnoise.pkl"},
                                                              "treatment_one": {"learned_noise_constant_e": nv, "scores": sc}}
                log(f"  {arm:8s} {resp:8s} old noise: " + " | ".join(f"{k} {v['rmse_over_sd']:.4f} cov {v['picp95_predictive']:.3f}" for k, v in sco.items()) + f"; e old {nvo:.3g} new {nv:.3g}")
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 8. after the treatment-one effects exist, record the rank changes against the old-noise fit, and pass the spread model to map_points
old = '''        mL = gc.original_scale_mean(False, models[arm]["L_mean"], U)
        A["map"] = {'''
new = '''        for resp, NC in A.get("noise_comparison", {}).items():
            new_r = [p for p, _ in A["effects"][resp]["ranking"]]; old_r = [p for p, _ in NC["old_noise"]["ranking"]]
            NC["treatment_one"]["ranking"] = A["effects"][resp]["ranking"]
            NC["rank_changes"] = [{"parameter": p, "rank_old_noise": old_r.index(p) + 1, "rank_treatment_one": new_r.index(p) + 1} for p in PARAMS if old_r.index(p) != new_r.index(p)]
            NC["leading_effect_old_noise"] = NC["old_noise"]["ranking"][0]; NC["leading_effect_treatment_one"] = A["effects"][resp]["ranking"][0]
            NC["n_rank_changes"] = len(NC["rank_changes"])
        mL = gc.original_scale_mean(False, models[arm]["L_mean"], U)
        A["map"] = {'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''        map_points(arm, models[arm]["L_mean"], U, A["responses"]["L_mean"]["fitted_noise_sd"] ** 2).to_csv(arch / f"map_points_{arm}.csv", index=False)
'''
new = '''        map_points(arm, models[arm]["L_mean"], U, A["responses"]["L_mean"]["fitted_noise_sd"] ** 2, models[arm]["L_sd"]).to_csv(arch / f"map_points_{arm}.csv", index=False)
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 9. summary carries the noise check; registry rows for the learned constants and the old-noise comparison
old = '''    summary["paired_direct"] = direct
'''
new = '''    summary["paired_direct"] = direct
    summary["per_row_noise_check_against_dell17_file"] = noise_check
    summary["noise_treatment"] = {"ruling": "Steve 2026-09-27 about 17:30 (FROM-DELL17-727, ticket 93): treatment one of FROM-DELL17-726", "responses": list(NOISE_RESPONSES),
                                  "definition": "noise variance of training row i = v_i (measured sampling variance from its own fleet file) + e (one learned constant per response, bounds 1e-6 to 1)"}
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''        for region, d in direct["by_region"].items():
'''
new = '''        for arm, A in summary["arms"].items():
            cond = f"STEVE_ASUS; {arm} price model ({ARMS[arm]}); gradient box 1 to 9 C; GP on {A['n_training_rows']} training rows; archive {rel_arch}"
            for resp, NC in A.get("noise_comparison", {}).items():
                rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_learned_noise_constant_e_{tag}", f"{NC['treatment_one']['learned_noise_constant_e']:.6g}", UNITS[resp] + " squared", f"Learned constant noise variance e of the widened-box {arm} GP for {NAMES[resp]} under treatment one (each training row's measured sampling variance plus e)", cond,
                                f"Bounds 1e-6 to 1; per-row measured variance RMS {A['responses'][resp]['per_row_noise_variance_rms']:.6g}; the old-noise fit's constant was {NC['old_noise']['learned_noise_constant_e']:.6g}", f"{rel_arch}/summary.json"))
                for key, sc in NC["old_noise"]["scores_as_reported"].items():
                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_{key}_rmse_over_sd_oldnoise_{tag}", sc["rmse_over_sd"], "dimensionless", f"Held-out RMSE over SD on the {key.replace('60', ' 60')} rows of the widened-box {arm} GP for {NAMES[resp]} fitted under the OLD noise model (one learned constant), the comparison fit of FROM-DELL17-727 item 7", cond,
                                    f"Predictive coverage as reported {sc['picp95_predictive']:.3f}; with the measured variance added {NC['old_noise']['scores_with_measured_noise'][key]['picp95_predictive']:.3f}; treatment-one fit on the same rows {NC['treatment_one']['scores'][key]['rmse_over_sd']:.4f}", f"{rel_arch}/summary.json"))
                rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_rank_changes_oldnoise_vs_treatment_one_{tag}", NC["n_rank_changes"], "count", f"Number of the twelve parameters whose population rank for {NAMES[resp]} differs between the old-noise fit and the treatment-one fit of the widened-box {arm} GP", cond,
                                json.dumps(NC["rank_changes"])[:400] + f"; leading effect old {NC['leading_effect_old_noise'][0]} {NC['leading_effect_old_noise'][1]:.6g}, new {NC['leading_effect_treatment_one'][0]} {NC['leading_effect_treatment_one'][1]:.6g}", f"{rel_arch}/summary.json"))
        for region, d in direct["by_region"].items():
'''
assert s.count(old) == 1; s = s.replace(old, new)

p.write_text(s, encoding="utf-8"); print("stage5b patched for 727")
