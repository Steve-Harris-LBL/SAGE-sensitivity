# One-shot patch of stage5b_gradient_1to9_fits.py for FROM-DELL17-711 (joint rank intervals on more points, subsample ranking recorded,
# count of population ranks outside their interval) and FROM-DELL17-712 (effects and coherent ranks for all six responses, diagnostic
# where the model fails). Kept beside the script as the record of the edit.
from pathlib import Path

p = Path(__file__).resolve().parent / "stage5b_gradient_1to9_fits.py"
s = p.read_text(encoding="utf-8")

# 1. a wrapper around gc.coherent_ranks: more points with a memory fallback, the subsample's own point ranking, and the outside count
old = 'def paired_stats(dv: np.ndarray, label: str) -> dict:\n'
new = '''RANK_POINTS_TRY = (512, 256, 128)     # FROM-DELL17-711: 512 points is a 12,288-square joint covariance, about 1.2 GB; fall back if it does not fit


def subsample_point_ranking(is_log: bool, g, U: np.ndarray, hours_index: int) -> list:
    """The ranking statistic (mean |central difference| per full range; mean |extreme-level contrast| for discharge duration) of the
    POSTERIOR MEAN on exactly the points the joint draws use, so the subsample's own point ranking can sit beside the population's."""
    stats = []
    for i, p in enumerate(PARAMS):
        A, B = U.copy(), U.copy()
        if i == hours_index:
            A[:, i], B[:, i] = 0.0, 1.0; du = np.ones(len(U))
        else:
            A[:, i] = np.clip(U[:, i] - gc.H, 0, 1); B[:, i] = np.clip(U[:, i] + gc.H, 0, 1); du = B[:, i] - A[:, i]
        d = (gc.original_scale_mean(is_log, g, B) - gc.original_scale_mean(is_log, g, A)) / du
        stats.append((p, float(np.abs(d).mean())))
    return sorted(stats, key=lambda t: -t[1])


def coherent_ranks_wide(is_log: bool, g, U: np.ndarray, ranking: list, hours_index: int) -> dict:
    """gc.coherent_ranks on the largest point count that fits, with the subsample point ranking and the outside-interval count recorded."""
    last_err = None
    for n in RANK_POINTS_TRY:
        try:
            out = gc.coherent_ranks(is_log, g, U[:n], PARAMS, ranking, hours_index)
            break
        except (MemoryError, np.linalg.LinAlgError) as e:  # noqa: PERF203
            last_err = f"{type(e).__name__}: {str(e)[:120]}"; out = None
    if out is None:
        raise SystemExit(f"coherent ranks failed at every point count: {last_err}")
    out["fallback_note"] = last_err
    sub = subsample_point_ranking(is_log, g, U[:out["n_points"]], hours_index)
    out["subsample_point_ranking"] = sub
    sub_rank = {p: k + 1 for k, (p, _) in enumerate(sub)}
    outside = []
    for p, r in out["per_parameter"].items():
        r["subsample_point_rank"] = sub_rank[p]
        r["population_rank_outside_interval"] = bool(r["population_point_rank"] < r["rank_p05"] or r["population_point_rank"] > r["rank_p95"])
        if r["population_rank_outside_interval"]:
            outside.append(p)
    out["n_population_ranks_outside_interval"] = len(outside); out["parameters_outside_interval"] = outside
    out["note"] = ("FROM-DELL17-711: the draws rank the statistic on the first n_points population points; the point estimate is the population ranking on 8,192 points; "
                   "subsample_point_ranking is the posterior-mean statistic's own ranking on those n_points, so a disagreement between the interval and the population rank can be read against it")
    return out


''' + old
assert s.count(old) == 1; s = s.replace(old, new)

# 2. effects and coherent ranks for every response, diagnostic where the model fails (FROM-DELL17-712)
old = '''            if A["responses"][resp]["meets_every_holdout"] or resp in ("L_mean", "L_sd"):
                log(f"  effects for {arm} {resp}" + ("" if A["responses"][resp]["meets_every_holdout"] else " (diagnostic)"))
                A["effects"][resp] = gc.effects(is_log, g, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
                A["rank_uncertainty_joint"][resp] = gc.coherent_ranks(is_log, g, U[:gc.N_UNC_POINTS // 2], PARAMS, A["effects"][resp]["ranking"], I_HOURS)
                A["gradient"][resp] = {"slopes": gradient_slopes(is_log, g, U), "baseline": baseline_contrast(is_log, g),
                                       "rank": int([p for p, _ in A["effects"][resp]["ranking"]].index(GRAD) + 1)}
'''
new = '''            # FROM-DELL17-712: every response gets effects and coherent ranks; a model below its criteria is labelled diagnostic, never skipped
            log(f"  effects for {arm} {resp}" + ("" if A["responses"][resp]["meets_every_holdout"] else " (diagnostic)"))
            A["effects"][resp] = gc.effects(is_log, g, U, PARAMS, RANGES, np.random.default_rng(gc.SEED + 7), discrete={I_HOURS: [0.0, 0.5, 1.0]}, log_index=I_PRICE)
            A["effects"][resp]["label"] = "completed" if A["responses"][resp]["meets_every_holdout"] else "diagnostic"
            A["rank_uncertainty_joint"][resp] = coherent_ranks_wide(is_log, g, U, A["effects"][resp]["ranking"], I_HOURS)
            log(f"    joint ranks on {A['rank_uncertainty_joint'][resp]['n_points']} points; population ranks outside their interval: {A['rank_uncertainty_joint'][resp]['parameters_outside_interval']}")
            A["gradient"][resp] = {"slopes": gradient_slopes(is_log, g, U), "baseline": baseline_contrast(is_log, g),
                                   "rank": int([p for p, _ in A["effects"][resp]["ranking"]].index(GRAD) + 1)}
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 3. registry rows for the rank intervals carry the point count, the subsample rank and the outside flag
old = '''                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_rank_{p.lower()}_joint_{tag}", k + 1, "rank", f"Population point rank of {p} for {NAMES[resp]} under the widened-box {arm} GP", cond, label + f". Coherent interval [{q['rank_p05']}, {q['rank_p95']}]", f"{rel_arch}/summary.json"))
'''
new = '''                    rows.append(row(f"gpr_g19_{arm}_{resp.lower()}_rank_{p.lower()}_joint_{tag}", k + 1, "rank", f"Population point rank of {p} for {NAMES[resp]} under the widened-box {arm} GP", cond,
                                    label + f". Coherent 90 percent interval [{q['rank_p05']}, {q['rank_p95']}] from {A['rank_uncertainty_joint'][resp]['n_points']} points and {A['rank_uncertainty_joint'][resp]['n_draws']} joint draws; the subsample's own point rank {q['subsample_point_rank']}; population rank outside the interval: {q['population_rank_outside_interval']}", f"{rel_arch}/summary.json"))
'''
assert s.count(old) == 1; s = s.replace(old, new)

p.write_text(s, encoding="utf-8"); print("patched 711/712")
