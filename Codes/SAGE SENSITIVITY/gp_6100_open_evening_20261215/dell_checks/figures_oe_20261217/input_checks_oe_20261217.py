"""Pre-drawing checks on the inputs the figure copies will be pointed at (read-only). Writes INPUT_CHECKS.json."""
import json, hashlib
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; PKG = H.parents[1]; SENS = PKG.parent
OCT_REFIT = SENS/"gp_6100_total_loss_20260929/fits/first_block_refit_tight_20261003_171442"
NEW_REFIT = PKG/"analysis/fit_open_evening/fits/first_block_refit_tight_20261216_182959"
OCT_V1 = SENS/"_ops/review_loop2_20261003/verify/v1_fleet_table.csv"
NEW_V1 = PKG/"dell_checks/revision_numbers_20261217/runs/v1_new/v1_fleet_table.csv"
CTRL_V1 = PKG/"dell_checks/revision_numbers_20261217/runs/v1_october_control/v1_fleet_table.csv"
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
out = {}
# 1. static fit files: new archive against October (held_pred, effects, ranks)
st = {}
for r in ["rmst","p05","sd","logR","frac_op","logRPSY"]:
    a, b = load(OCT_REFIT/f"fit_static_{r}_final.json")["held_pred"], load(NEW_REFIT/f"fit_static_{r}_final.json")["held_pred"]
    st[r] = {"y_equal": a["y"] == b["y"], "m_equal": a["m"] == b["m"], "max_abs_m_diff": float(np.max(np.abs(np.array(a["m"]) - np.array(b["m"]))))}
out["static_held_pred_new_vs_october"] = st
out["static_effects_ranks_rmst_identical_bytes"] = {f: sha(OCT_REFIT/f) == sha(NEW_REFIT/f) for f in ["effects_static_rmst.json", "ranks_marcus_static_rmst.json"]}
# 2. effect integration sizes (legend says 8,192 and 128 settings)
for arm, F in [("evolving_oct", OCT_REFIT), ("evolving_new", NEW_REFIT)]:
    e = load(F/"effects_evolving_rmst.json"); r = load(F/"ranks_marcus_evolving_rmst.json")
    out[f"effects_meta_{arm}"] = {k: v for k, v in e.items() if k != "params" and not isinstance(v, (dict, list))}
    out[f"ranks_meta_{arm}"] = {k: v for k, v in r.items() if k != "parameters" and not isinstance(v, (dict, list))}
# 3. fleet tables
o, n, c = pd.read_csv(OCT_V1, dtype=str), pd.read_csv(NEW_V1, dtype=str), pd.read_csv(CTRL_V1, dtype=str)
out["october_control_table_equals_october_table"] = bool(o.equals(c))
so, sn = o[o.arm == "static"].reset_index(drop=True), n[n.arm == "static"].reset_index(drop=True)
out["new_table_static_rows_equal_october"] = bool(so.equals(sn))
en = n[n.arm == "evolving"]
bad = []
for _, row in en.iterrows():
    s = load(PKG/f"analysis/fit_open_evening/runs_evolving/summary_evolving_{row.point}.json")["responses"]
    for k in ["rmst_years", "frac_operating_at_horizon", "mean_revenue_usd"]:
        if abs(float(row[k]) - float(s[k])) > 1e-12 * max(1, abs(float(s[k]))): bad.append((row.point, k))
out["new_table_evolving_rows_vs_fit_input_summaries"] = {"rows": len(en), "mismatches": bad[:10], "n_mismatch": len(bad)}
# 4. design coordinates: new DESIGN vs October
do, dn = load(SENS/"gp_6100_total_loss_20260929/DESIGN.json"), load(PKG/"analysis/fit_open_evening/DESIGN.json")
po = {p["name"]: p["coordinates"] for p in do["points"]}; pn = {p["name"]: p["coordinates"] for p in dn["points"]}
out["design_coordinates_equal_on_shared_points"] = all(po[k] == pn[k] for k in pn if k in po)
out["design_points"] = {"october": len(po), "new": len(pn)}
# 5. zero differences for Figure 3's hard-coded label
for tag, t in [("october", o), ("new", n)]:
    t = t[t.role == "tr"]; a = t[t.arm == "static"].astype({"index": int}).sort_values("index"); b = t[t.arm == "evolving"].astype({"index": int}).sort_values("index")
    d = b.rmst_years.astype(float).to_numpy() - a.rmst_years.astype(float).to_numpy()
    out[f"fig3_service_diff_{tag}"] = {"zero": int((abs(d) <= 1e-12).sum()), "negative": int((d < -1e-12).sum()), "positive": int((d > 1e-12).sum()), "min": float(d.min()), "max": float(d.max())}
out["sha256"] = {str(p.relative_to(SENS)): sha(p) for p in [OCT_V1, NEW_V1, CTRL_V1]}
(H/"INPUT_CHECKS.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
