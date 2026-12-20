# One-shot patch of stage5b_gradient_1to9_fits.py for FROM-DELL17-709 (items 1 to 4); kept beside the script as the record of the edit.
from pathlib import Path

p = Path(__file__).resolve().parent / "stage5b_gradient_1to9_fits.py"
s = p.read_text(encoding="utf-8")

# 1. helpers: physical mapping, out-of-range counts, one-dimensional curves, per-point map
old = 'def paired_stats(dv: np.ndarray, label: str) -> dict:\n'
new = '''PHYS_LIMITS = {"L_mean": (0.0, HORIZON), "L_sd": (0.0, None), "L_p5": (0.0, HORIZON), "C": (0.0, 1.0)}     # logR and logRPSY are positive by construction
N_CURVE_POINTS, N_CURVE_LEVELS = 1024, 41


def phys_of_u(U: np.ndarray) -> np.ndarray:
    """Unit points -> physical values in PARAMS order under the WIDENED ranges (gradient 1 to 9; price in log10; hours 2, 3, 4)."""
    P = np.empty_like(U, dtype=float)
    for i, p in enumerate(PARAMS):
        lo, hi = RANGES[p]
        if i == I_PRICE:
            P[:, i] = 10.0 ** (np.log10(lo) + U[:, i] * (np.log10(hi) - np.log10(lo)))
        elif i == I_HOURS:
            P[:, i] = 2.0 + 2.0 * U[:, i]
        else:
            P[:, i] = lo + U[:, i] * (hi - lo)
    return P


def out_of_range_counts(resp: str, is_log: bool, g, U: np.ndarray) -> dict:
    """FROM-DELL17-709 item 1: population points whose posterior mean (original scale) falls outside the physical limits; unclipped."""
    m = gc.original_scale_mean(is_log, g, U)
    lo, hi = PHYS_LIMITS.get(resp, (None, None))
    return {"n_population": int(len(m)), "lower_limit": lo, "upper_limit": hi,
            "n_below_lower": int(np.sum(m < lo)) if lo is not None else 0, "n_above_upper": int(np.sum(m > hi)) if hi is not None else 0,
            "min_posterior_mean": float(m.min()), "max_posterior_mean": float(m.max()),
            "note": "posterior mean on the original scale over the 8,192-point equal-shares population, left unclipped; a log-modelled response is positive by construction"}


def response_curves(arm: str, resp: str, is_log: bool, g, U: np.ndarray) -> pd.DataFrame:
    """FROM-DELL17-709 item 3: posterior mean and latent SD along each parameter at 41 evenly spaced unit values (the three admissible
    levels for discharge duration), the other eleven coordinates held at the first N_CURVE_POINTS population points, averaged over
    those points: mean of the posterior mean, its 5th and 95th percentiles across the points, and the mean latent SD."""
    Us = U[:N_CURVE_POINTS]; rows = []
    for i, p in enumerate(PARAMS):
        levels = [0.0, 0.5, 1.0] if i == I_HOURS else np.linspace(0.0, 1.0, N_CURVE_LEVELS)
        for lv in levels:
            Ul = Us.copy(); Ul[:, i] = lv
            m_lat, s_lat = gc.predict(g, Ul)
            m_orig = np.exp(m_lat + 0.5 * s_lat ** 2) if is_log else m_lat
            one = np.zeros((1, len(PARAMS))); one[0, i] = lv
            rows.append({"arm": arm, "response": resp, "parameter": p, "u": float(lv), "value": float(phys_of_u(one)[0, i]),
                         "mean_of_posterior_mean_original": float(m_orig.mean()), "p05_of_posterior_mean_original": float(np.percentile(m_orig, 5)), "p95_of_posterior_mean_original": float(np.percentile(m_orig, 95)),
                         "mean_latent_sd_model_scale": float(s_lat.mean()), "n_points": int(len(Us))})
    return pd.DataFrame(rows)


def map_points(arm: str, g, U: np.ndarray, noise_var: float) -> pd.DataFrame:
    """FROM-DELL17-709 item 4: every population point with its coordinates, predicted mean truncated lifetime, predictive SD and class."""
    m, s = gc.predict(g, U); sp = np.sqrt(s ** 2 + noise_var)
    cls = np.where(m < 5.0, "below_5", np.where(m < 19.99, "5_to_19.99", "at_least_19.99"))
    P = phys_of_u(U)
    return pd.DataFrame({"arm": arm, "point_index": np.arange(len(U)), **{"u_" + p: U[:, i] for i, p in enumerate(PARAMS)}, **{p: P[:, i] for i, p in enumerate(PARAMS)},
                         "pred_L_mean_years": m, "latent_sd_years": s, "predictive_sd_years": sp, "class": cls})


''' + old
assert s.count(old) == 1; s = s.replace(old, new)

# 2. holdout frames carry every coordinate and the predictive SD (item 2)
old = '''    return pd.DataFrame({"run_name": te["run_name"], "observed_original": te[ORIGINAL_OF.get(resp, resp)].to_numpy(float), "observed_model_scale": te[resp].to_numpy(float),
                         "latent_mean_model_scale": m, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv, "pred_original": point, "lo95_original": lo, "hi95_original": hi,
                         GRAD: te[GRAD].to_numpy(float)})
'''
new = '''    phys = phys_of_u(te[UCOLS].to_numpy(float))
    return pd.DataFrame({"run_name": te["run_name"], "observed_original": te[ORIGINAL_OF.get(resp, resp)].to_numpy(float), "observed_model_scale": te[resp].to_numpy(float),
                         "latent_mean_model_scale": m, "latent_sd_model_scale": s, "latent_variance_model_scale": s ** 2, "fitted_noise_variance_model_scale": nv, "predictive_sd_model_scale": np.sqrt(s ** 2 + nv),
                         "pred_original": point, "lo95_original": lo, "hi95_original": hi,
                         **{c: te[c].to_numpy(float) for c in UCOLS}, **{p: (te[p].to_numpy(float) if p in te.columns else phys[:, k]) for k, p in enumerate(PARAMS)}})
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 3. per arm: out-of-range counts, curves, map points, and a per-arm summary in stage 4b's top-level layout
old = '''        mL = gc.original_scale_mean(False, models[arm]["L_mean"], U)
        A["map"] = {"shares": {k: float(np.mean(v)) for k, v in (("below_5", mL < 5.0), ("5_to_19.99", (mL >= 5.0) & (mL < 19.99)), ("at_least_19.99", mL >= 19.99))}, "median_predicted_L_mean_years": float(np.median(mL)),
                    "label": "completed" if A["responses"]["L_mean"]["meets_every_holdout"] else "diagnostic"}
        summary["arms"][arm] = A
'''
new = '''        mL = gc.original_scale_mean(False, models[arm]["L_mean"], U)
        A["map"] = {"shares": {k: float(np.mean(v)) for k, v in (("below_5", mL < 5.0), ("5_to_19.99", (mL >= 5.0) & (mL < 19.99)), ("at_least_19.99", mL >= 19.99))}, "median_predicted_L_mean_years": float(np.median(mL)),
                    "label": "completed" if A["responses"]["L_mean"]["meets_every_holdout"] else "diagnostic", "points_file": f"{rel_arch}/map_points_{arm}.csv"}
        # FROM-DELL17-709 items 1, 3, 4: out-of-range counts for every final model, one-dimensional response curves, per-point map classes
        A["out_of_range"] = {resp: out_of_range_counts(resp, RESPONSES[resp][0], models[arm][resp], U) for resp in RESPONSES}
        log(f"  {arm}: out of range " + "; ".join(f"{r} below {v['n_below_lower']} above {v['n_above_upper']}" for r, v in A["out_of_range"].items()))
        pd.concat([response_curves(arm, resp, RESPONSES[resp][0], models[arm][resp], U) for resp in RESPONSES], ignore_index=True).to_csv(arch / f"response_curves_{arm}.csv", index=False)
        map_points(arm, models[arm]["L_mean"], U, A["responses"]["L_mean"]["fitted_noise_sd"] ** 2).to_csv(arch / f"map_points_{arm}.csv", index=False)
        A["curves_file"] = f"{rel_arch}/response_curves_{arm}.csv"
        summary["arms"][arm] = A
        # the same arm in stage 4b's top-level layout, so DELL-17's generators read it unchanged (FROM-DELL17-709)
        (arch / f"summary_{arm}.json").write_text(json.dumps({"arm": arm, "full": full, "archive_dir": rel_arch, "gradient_box": [NEW_LO, NEW_HI], **A}, indent=1, default=str), encoding="utf-8")
'''
assert s.count(old) == 1; s = s.replace(old, new)

p.write_text(s, encoding="utf-8"); print("patched")
