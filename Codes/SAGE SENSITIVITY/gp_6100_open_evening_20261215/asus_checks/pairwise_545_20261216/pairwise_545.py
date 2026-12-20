"""Read-only second count of the post-run merge_lr.py dry run (Asus, 2026-12-16).

merge_lr.py keys its comparisons by run_name, and LR_JOBS.json's main list repeats three run names
(ref100_evolving, collapse1_evolving, collapse100_evolving) across the four collapse panels, so its report
holds 536 of the 545 comparisons it makes. This script makes the same comparison with the package's own
compare() for every one of the 545 main entries, keyed by (out, run_name), and writes nothing outside its folder.
Usage (from the package folder): python -B asus_checks/pairwise_545_20261216/pairwise_545.py
"""
from __future__ import annotations
import collections, hashlib, json, platform, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent.parent
LR = PKG / "lawrencium"
sys.path.insert(0, str(PKG)); sys.path.insert(0, str(LR))
from acceptance_lr import compare  # noqa: E402

def sha(p: Path) -> str: return hashlib.sha256(p.read_bytes()).hexdigest()

RET = LR / "returned" / "lr_out"
L = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))
merge_go = json.loads((LR / "MERGE_20261216_115303.json").read_text(encoding="utf-8"))
guard = set(merge_go["skipped"])
rows = []
for j in L["main"]:
    run, out = j["run_name"], j["out"]
    src, dst = RET / out, PKG / out
    r = {"out": out, "run_name": run, "block": j.get("block"),
         "origin_of_asus_copy": "run_on_asus_after_guard" if run in guard else "merged_from_lawrencium_1153"}
    if not (src / f"summary_{run}.json").exists():
        r["verdict"] = "missing_lawrencium_summary"
    elif not (dst / f"summary_{run}.json").exists():
        r["verdict"] = "missing_asus_summary"
    else:
        r |= compare(src / f"fleet_{run}.csv", dst / f"fleet_{run}.csv", src / f"summary_{run}.json", dst / f"summary_{run}.json")
    rows.append(r)

keys = collections.Counter((r["out"], r["run_name"]) for r in rows)
by = collections.Counter(r["verdict"] for r in rows)
by_origin = collections.Counter((r["origin_of_asus_copy"], r["verdict"]) for r in rows)
g = [r for r in rows if r["origin_of_asus_copy"] == "run_on_asus_after_guard"]
rep = {
    "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(),
    "inputs_sha256": {"LR_JOBS.json": sha(LR / "LR_JOBS.json"), "acceptance_lr.py": sha(LR / "acceptance_lr.py"),
                      "merge_lr.py": sha(LR / "merge_lr.py"), "MERGE_20261216_115303.json": sha(LR / "MERGE_20261216_115303.json"),
                      "pairwise_545.py": sha(Path(__file__))},
    "main_entries": len(rows), "distinct_out_run_pairs": len(keys), "distinct_run_names": len({r["run_name"] for r in rows}),
    "verdicts": dict(by), "verdicts_by_origin": {f"{a}|{b}": n for (a, b), n in sorted(by_origin.items())},
    "failing": [r for r in rows if r["verdict"] not in ("byte_identical", "within_tolerance")],
    "guard_fleets": len(g),
    "guard_max_service_life_difference_years": max((r.get("max_service_life_difference_years", 0.0) for r in g), default=None),
    "guard_max_revenue_relative_difference": max((r.get("max_revenue_relative_difference", 0.0) for r in g), default=None),
    "guard_modules_differing_at_all": {r["run_name"]: r.get("modules_differing_at_all") for r in g},
    "rows": rows,
}
out = HERE / f"PAIRWISE_545_{time.strftime('%Y%m%d_%H%M%S')}.json"
out.write_text(json.dumps(rep, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in rep.items() if k not in ("rows", "inputs_sha256", "guard_modules_differing_at_all")} | {"log": out.name}, indent=1))
print("guard modules differing:", rep["guard_modules_differing_at_all"])
sys.exit(1 if rep["failing"] else 0)
