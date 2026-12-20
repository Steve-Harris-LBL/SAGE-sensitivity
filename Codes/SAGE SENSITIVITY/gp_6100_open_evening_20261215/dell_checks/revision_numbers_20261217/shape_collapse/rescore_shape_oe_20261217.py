# -*- coding: utf-8 -*-
"""Re-run the October calendar-shape scorer (score_screen_v2.score, imported unchanged with a sha256 check) on
  --control : the October design DESIGN_V2.json (static and evolving fleets as stored, limit 21:00), frozen as in October;
              must equal SCREEN_SCORE_20261005.json apart from written / machine / run directories.
  --new     : the open-evening design built here exactly as analysis/score_open_evening.py builds it (evolving jobs get
              dispatch_window_end 24 and read the package's shape/runs_evolving; static jobs read the stored October fleets);
              must equal analysis/SCORE_OPEN_EVENING.json['shape'] apart from written / machine / directory / design hash.
score() writes nothing; this wrapper writes only into its own folder. DELL-17, 2026-12-17.

From Codes:  _env/dv/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/revision_numbers_20261217/shape_collapse/rescore_shape_oe_20261217.py" --control|--new
"""
import argparse, json, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
import oe_common_20261217 as oc  # noqa: E402

V2 = oc.OPS / "calendar_shape_20261003" / "v2"
SCORER_SHA = "693dab9d396f5af0f4d4aafc47c712394f23c96e838aa6f21a5c5b0fcb59dd49"


def strip(x: dict) -> dict:
    x = json.loads(json.dumps(x, default=str))
    for k in ("written", "machine"):
        x.pop(k, None)
    for r in x["runs"].values():
        r.pop("directory", None)
    return x


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True); g.add_argument("--control", action="store_true"); g.add_argument("--new", action="store_true"); a = ap.parse_args()
    sys.path.insert(0, str(V2))
    s2 = oc.import_by_path("score_screen_v2", V2 / "score_screen_v2.py", SCORER_SHA)
    s2.CAMPAIGN_PY = oc.G / "gp_campaign_6100.py"      # the stored path points at the folder's old place; same file (hash checked by the freeze)
    t = time.time()
    if a.control:
        new = strip(s2.score(V2 / "DESIGN_V2.json", [V2])); old = strip(oc.js(V2 / "SCREEN_SCORE_20261005.json"))
        d = oc.differences(new, old, 1e-9)
        oc.wjs(H / "shape_control_rescore.json", new)
        res = {"script": oc.rel(V2 / "score_screen_v2.py"), "original_sha256": SCORER_SHA, "wrapper": oc.rel(__file__), "october_inputs": oc.rel(V2 / "DESIGN_V2.json"),
               "compared_against": [oc.rel(V2 / "SCREEN_SCORE_20261005.json")], "values_compared": oc.count_leaves(old), "mismatches": d[:50], "n_mismatches": len(d),
               "tolerance": "relative 1e-9 (written, machine, run directory removed)", "passed": not d, "seconds": round(time.time() - t)}
        oc.wjs(H / "CONTROL_shape.json", res); print(json.dumps({k: v for k, v in res.items() if k != "mismatches"}), res["mismatches"][:5]); return 0 if res["passed"] else 4
    d = oc.js(V2 / "DESIGN_V2.json")
    for j in d["jobs"]:
        if j["arm"] == "evolving":
            j["overrides"] = {**j["overrides"], "dispatch_window_end": 24}; j["result_directory"] = str(oc.PKG / "shape" / "runs_evolving")
        else:
            j["result_directory"] = str(V2 / j["result_directory"])
    f = H / "SHAPE_DESIGN_OPEN_EVENING_rescore.json"; f.write_text(json.dumps(d, indent=1), encoding="utf-8")
    same_design = oc.js(f) == oc.js(oc.PKG / "analysis" / "SHAPE_DESIGN_OPEN_EVENING.json")
    new = strip(s2.score(f, [V2], require_freeze=False))
    oc.wjs(H / "shape_new_rescore.json", new)
    stored = strip(oc.js(oc.PKG / "analysis" / "SCORE_OPEN_EVENING.json")["shape"])
    a_, b_ = dict(new), dict(stored)
    for x in (a_, b_):
        x["sha256"] = {k: v for k, v in x["sha256"].items() if k != "design"}
    dd = oc.differences(a_, b_, 1e-12)
    res = {"design_equals_analysis_SHAPE_DESIGN_OPEN_EVENING": same_design, "equals_SCORE_OPEN_EVENING_shape": not dd, "n_mismatches": len(dd), "mismatches": dd[:50],
           "runs_ok": new["runs_ok"], "jobs": new["jobs"], "runs_failed": new["runs_failed"], "runs_invalid": new["runs_invalid"], "execution_check_failures": len(new["execution_check_failures"]),
           "seconds": round(time.time() - t)}
    oc.wjs(H / "NEW_shape_vs_stored.json", res); print(json.dumps(res)[:2000]); return 0 if (same_design and not dd) else 5


if __name__ == "__main__":
    sys.exit(main())
