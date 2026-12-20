"""Check each caption number or statement against what the new figure shows (read-only). Writes CAPTION_CHECKS.json."""
import json
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; PKG = H.parents[1]; SENS = PKG.parent
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
out = {}
# Figure 1: integration sizes; rank intervals of the inputs with the smallest effects
for tag, F in [("october", SENS/"gp_6100_total_loss_20260929/fits/first_block_refit_tight_20261003_171442"), ("new", PKG/"analysis/fit_open_evening/fits/first_block_refit_tight_20261216_182959")]:
    for arm in ["static", "evolving"]:
        r = load(F/f"ranks_marcus_{arm}_rmst.json")
        out[f"fig1_{tag}_{arm}_rank_intervals"] = {p["name"]: [p.get("point_rank"), p["rank_interval"]] for p in r["parameters"]}
    out[f"fig1_{tag}_population_size"] = load(F/"effects_evolving_rmst.json")["population_size"]
    out[f"fig1_{tag}_evaluation_id_and_draws"] = [load(F/"ranks_marcus_evolving_rmst.json")["evaluation_id"], load(F/"ranks_marcus_evolving_rmst.json")["draw_count"]]
# Figure 2: one direction at cool and warm; all modules reach 25 years at cool; 100 modules per fleet
d = load(H/"out/oe/main2/FIGURE_DATA.json")
out["fig2_rows"] = len(d["rows"])
out["fig2_modules_per_fleet"] = sorted({s["modules"] for s in d["sources"].values()})
out["fig2_cool_baseline_service"] = sorted({r["baseline_service_years"] for r in d["rows"] if r["background"] == "cool_short_low_scales"})
out["fig2_cool_changes"] = sorted({r["change_years"] for r in d["rows"] if r["background"] == "cool_short_low_scales"})
out["fig2_unavailable_comparisons"] = [(w["background"], w["arm"], w["side"]) for w in d["unavailable_comparisons"]]
out["fig2_xrange_of_plotted_interval_ends"] = [min(r["interval95"][0] for r in d["rows"]), max(r["interval95"][1] for r in d["rows"])]
# Figure 3: tallest left bar contains the zeros; revenue higher in every pair
p = pd.read_csv(H/"out/oe/main3/paired_source.csv")
cnt, edges = np.histogram(p.service_difference_years, bins=28)
k = int(np.argmax(cnt)); out["fig3_tallest_bin"] = {"count": int(cnt[k]), "edges": [float(edges[k]), float(edges[k+1])], "contains_zero": bool(edges[k] <= 0 <= edges[k+1])}
out["fig3_exact_zero_pairs"] = int((p.service_difference_years.abs() <= 1e-12).sum())
out["fig3_pairs"] = len(p)
out["fig3_revenue_difference_thousand_usd_min_max"] = [float(p.revenue_difference_thousand_usd.min()), float(p.revenue_difference_thousand_usd.max())]
out["fig3_service_difference_min_max"] = [float(p.service_difference_years.min()), float(p.service_difference_years.max())]
# Figure S1: 60 holdouts per arm and response
s1 = pd.read_csv(H/"out/oe/si1/parity_source.csv")
out["figS1_holdouts_per_arm_response"] = sorted(set(s1.groupby(["arm", "response"]).size().tolist()))
# Figure S2: 600 training settings per scenario
t = pd.read_csv(PKG/"dell_checks/revision_numbers_20261217/runs/v1_new/v1_fleet_table.csv")
out["figS2_training_settings_per_arm"] = t[t.role == "tr"].groupby("arm").size().to_dict()
(H/"CAPTION_CHECKS.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, v in out.items():
    if "rank_intervals" in k and "evolving" in k: print(k, {n: v[n] for n in v}); continue
    if "rank_intervals" in k: continue
    print(k, v)
