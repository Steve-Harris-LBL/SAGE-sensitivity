"""Print the remaining keys of a final and a cross-validation fit record of the refit archive, read only."""
from __future__ import annotations

import json
from pathlib import Path

CODES = Path(__file__).resolve().parents[5]
REFIT = CODES / "SAGE" / "SAGE SENSITIVITY" / "gp_6100_total_loss_20260929" / "fits" / "first_block_refit_tight_20261003_171442"


def main() -> None:
    for f in ("fit_static_rmst_final.json", "fit_static_rmst_cv0.json", "fit_static_frac_op_final.json"):
        d = json.loads((REFIT / f).read_text(encoding="utf-8"))
        print("=====", f)
        for k, v in d.items():
            if k in ("label", "is_log", "n_rows", "noise_floor", "kept_attempt", "optimizer_diagnostics", "objective_loglik", "kept_success", "kept_status", "kept_message", "kept_nit", "stopping"):
                continue
            s = json.dumps(v)
            print(f"  {k}: {s[:900]}")
    e = json.loads((REFIT / "effects_static_rmst.json").read_text(encoding="utf-8"))
    p = e["params"]["num_discharge_hours"]
    print("===== effects num_discharge_hours contrast_0_to_1:", json.dumps(p["contrast_0_to_1"])[:400])
    c = e["params"]["calendar_loss_scale"]
    for k in ("derivative_per_range", "derivative_per_unit", "full_range_contrast"):
        print(f"===== effects calendar_loss_scale {k}:", json.dumps(c[k])[:400])
    print("===== rank_uncertainty calendar:", json.dumps(e["rank_uncertainty"]["per_parameter"]["calendar_loss_scale"])[:400])
    r = json.loads((REFIT / "ranks_marcus_static_rmst.json").read_text(encoding="utf-8"))
    print("===== ranks_marcus parameters[0]:", json.dumps(r["parameters"][0])[:600])
    s = json.loads((REFIT / "SUMMARY.json").read_text(encoding="utf-8"))
    print("===== SUMMARY keys:", list(s))
    print("===== SUMMARY fits static_rmst_final keys:", list(s["fits"]["static_rmst_final"]))
    for k in list(s)[10:]:
        print(f"  {k}: {json.dumps(s[k])[:600]}")


if __name__ == "__main__":
    main()
