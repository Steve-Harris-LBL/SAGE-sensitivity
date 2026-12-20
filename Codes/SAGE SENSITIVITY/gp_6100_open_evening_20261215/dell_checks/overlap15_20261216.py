"""DELL-17 independent comparison of the 15 guard fleets run on both machines (P-LR-5), keyed by (out, run_name), from synced files.
Sensitivity 16, DELL-17, 2026-12-16. Run from Codes with _env/dv. Writes dell_checks/lr_merge_20261216/OVERLAP15.json."""
import json, sys
from pathlib import Path
PKG = Path("SAGE sensitivity/gp_6100_open_evening_20261215"); LR = PKG / "lawrencium"; RET = LR / "returned" / "lr_out"
sys.path.insert(0, str(LR)); sys.path.insert(0, str(PKG))
from acceptance_lr import compare
L = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))
merged = set(json.loads((LR / "MERGE_20261216_115303.json").read_text(encoding="utf-8"))["merged"])
out = {}
for j in L["main"]:
    run = j["run_name"]
    if run in merged: continue
    s, d = RET / j["out"], PKG / j["out"]
    out[f"{j['out']}/{run}"] = compare(s / f"fleet_{run}.csv", d / f"fleet_{run}.csv", s / f"summary_{run}.json", d / f"summary_{run}.json")
v = [r["verdict"] for r in out.values()]
rep = {"n": len(out), "n_fail": v.count("fail"), "n_byte_identical": v.count("byte_identical"), "n_within_tolerance": v.count("within_tolerance"),
       "max_service_life_difference_years": max(r.get("max_service_life_difference_years", 0.0) for r in out.values()),
       "max_revenue_relative_difference": max(r.get("max_revenue_relative_difference", 0.0) for r in out.values()), "fleets": out}
rep["P-LR-5"] = "held" if rep["n_fail"] == 0 and rep["n"] == 15 else "failed"
(PKG / "dell_checks" / "lr_merge_20261216" / "OVERLAP15.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
print(json.dumps({k: x for k, x in rep.items() if k != "fleets"}, indent=1))
