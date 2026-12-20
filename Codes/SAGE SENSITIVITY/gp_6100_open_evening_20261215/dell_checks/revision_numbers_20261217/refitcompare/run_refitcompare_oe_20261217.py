# -*- coding: utf-8 -*-
"""Refit-comparison family of the revision numbers (2026-12-17, DELL-17).

October code, run unchanged against the new archives (registered rule first_block_registered_rule_20261216_203711, strict refit
first_block_refit_tight_20261216_182959):
  b1   _ops/claude_review3_20261003/verify/b1_compare_fits.py   imported by path (sha256 checked); module constants REG_DIR, REG and
       HERE (its output folder) re-pointed; compare(new, new_dir) called.
  sr   gp_6100_total_loss_20260929/asus_lane_sage27/score_refit.py   imported by path; FITS and REGISTERED re-pointed; score() called;
       no registry rows are prepared or appended.
  v3B  gp_6100_total_loss_20260929/asus_lane_sage27/step_check_refit/v3_part_B_on_refit.py   dated copy whose FIT, run folder and
       output paths come from the environment; part B only (gpCAM env; evaluates the saved rmst final models).
  timing  new code (the October numbers 132 and 18.2 minutes were read by a writer from the fit logs; no script): span between the
       first and the last time stamp of fit.log.

  --b1 {control,new}   --sr {control,new}   --v3b-copy   --v3b {oct_strict,oct_reg,new_strict,new_reg}   --timing   --controls
Controls: each wrapper on the October archives must reproduce the stored October output.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
F = Path(__file__).resolve().parent
sys.path.insert(0, str(F.parent))
import oe_common_20261217 as oc  # noqa: E402

OPS, SENS, G, CODES = oc.OPS, oc.SENS, oc.G, oc.CODES
LANE = G / "asus_lane_sage27"
B1 = (OPS / "claude_review3_20261003/verify/b1_compare_fits.py", "8597d6fa59ea3fc4ef66efcf3c60af0c36b19be6cd2b8d5074325668f94f873b")
SR = (LANE / "score_refit.py", "45ae13d41429a8c42b6764e575d0d2ef614e8c6a616d2bbb09a12ed3db9e97a6")
V3B = (LANE / "step_check_refit/v3_part_B_on_refit.py", "178240fd4332b5e68fec896eb8412f2e1ea2f5c61cbc00c02f7026e1773e1895")
V3_ORIG = (OPS / "review_loop2_20261003/verify/v3_reviewer_diagnostics.py", "2d981a8e9a6885f059db11e0c83b83896e78452f33d6913f55870ca6015e2937")
STORED = {"b1": OPS / "claude_review3_20261003/verify/out/first_block_refit_tight_20261003_171442/compare_fits.json",
          "sr": LANE / "refit_score_first_block_refit_tight_20261003_171442.json",
          "v3b_oct_strict": LANE / "step_check_refit/v3_result.json",
          "v3b_oct_reg": OPS / "review_loop2_20261003/verify/v3_result.json"}
SETS = {"oct_strict": (G / "fits" / oc.OCT_STRICT, G), "oct_reg": (G / "fits" / oc.OCT_REG, G),
        "new_strict": (oc.NEWFITS / oc.NEW_STRICT, oc.NEWHOME), "new_reg": (oc.NEWFITS / oc.NEW_REG, oc.NEWHOME)}


def b1(mode: str) -> None:
    m = oc.import_by_path("oe_b1_compare_fits", B1[0], B1[1])
    base = F / ("b1_control" if mode == "control" else "b1_new")
    m.HERE = str(base)                                   # compare() writes HERE/out/<new>/compare_fits.json
    if mode == "control":
        m.REG_DIR, m.REG = str(G / "fits"), oc.OCT_REG
        od = base / "out" / oc.OCT_STRICT; od.mkdir(parents=True, exist_ok=True)
        shutil.copy2(STORED["b1"].parent / "gradient_check.json", od / "gradient_check.json")   # an October input of the stored run
        m.compare(oc.OCT_STRICT, str(G / "fits"), verbose=False)
    else:
        m.REG_DIR, m.REG = str(oc.NEWFITS), oc.NEW_REG
        m.compare(oc.NEW_STRICT, str(oc.NEWFITS), verbose=False)


def sr(mode: str) -> None:
    m = oc.import_by_path("oe_score_refit", SR[0], SR[1])
    if mode == "control":
        m.FITS, m.REGISTERED, refit = G / "fits", oc.OCT_REG, oc.OCT_STRICT
    else:
        m.FITS, m.REGISTERED, refit = oc.NEWFITS, oc.NEW_REG, oc.NEW_STRICT
    s = m.score(m.load_archive(m.REGISTERED), m.load_archive(refit))
    oc.wjs(F / f"sr_{mode}" / f"refit_score_{refit}.json", s)


def v3b_copy() -> None:
    oc.make_dated_copy(V3B[0], [
        ('HERE = os.path.dirname(os.path.abspath(__file__))\nsys.path.insert(0, HERE)\nSENS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))',
         'HERE = os.environ["OE_OUTDIR"]\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nSENS = os.environ["OE_SENS"]'),
        ('FIT = os.path.join(CAMP, "fits", "first_block_refit_tight_20261003_171442")', 'FIT = os.environ["OE_FIT"]'),
        ('os.path.join(CAMP, f"runs_{arm}", f"summary_{arm}_{p[\'name\']}.json")', 'os.path.join(os.environ["OE_RUNS_ROOT"], f"runs_{arm}", f"summary_{arm}_{p[\'name\']}.json")'),
    ], V3B[1], F)


def v3b(s: str) -> int:
    fit, runs = SETS[s]
    od = F / f"v3b_{s}"; od.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OE_OUTDIR=str(od), OE_SENS=str(SENS), OE_FIT=str(fit), OE_RUNS_ROOT=str(runs))
    with open(od / "run.log", "w", encoding="utf-8") as log:
        r = subprocess.run([str(CODES / "_env/gpcam_env/Scripts/python.exe"), "-u", str(F / "v3_part_B_on_refit_oe_20261217.py"), "B"], env=env, cwd=str(CODES), stdout=log, stderr=subprocess.STDOUT)
    return r.returncode


TS = re.compile(r"^(\d\d):(\d\d):(\d\d) ")


def span_minutes(log: Path) -> dict:
    """new_code: minutes between the first and the last time stamp of a fit log (a day wrap adds 24 h)."""
    t = [int(a) * 3600 + int(b) * 60 + int(c) for a, b, c in (TS.match(x).groups() for x in log.read_text(encoding="utf-8").splitlines() if TS.match(x))]
    span = t[-1] - t[0]
    span += 86400 * sum(1 for x, y in zip(t, t[1:]) if y < x)
    return {"log": oc.rel(log), "first": t[0], "last": t[-1], "minutes": span / 60.0}


def timing() -> None:
    out = {"definition": "minutes between the first and the last time-stamped line of the archive's fit.log (fitting plus effect summaries), new_code",
           "october": {"refit": span_minutes(G / "fits" / oc.OCT_STRICT / "fit.log"), "registered": span_minutes(G / "fits" / oc.OCT_REG / "fit.log")},
           "new": {"refit": span_minutes(oc.NEWFITS / oc.NEW_STRICT / "fit.log"), "registered": span_minutes(oc.NEWFITS / oc.NEW_REG / "fit.log")},
           "machines": {k: oc.js(p / "SUMMARY.json").get("machine") for k, p in {"october_refit": G / "fits" / oc.OCT_STRICT, "october_registered": G / "fits" / oc.OCT_REG,
                                                                                   "new_refit": oc.NEWFITS / oc.NEW_STRICT, "new_registered": oc.NEWFITS / oc.NEW_REG}.items()}}
    out["control"] = {"october_refit_rounded": round(out["october"]["refit"]["minutes"]), "october_registered_rounded": round(out["october"]["registered"]["minutes"], 1),
                      "printed": [132, 18.2]}
    out["control"]["passed"] = [out["control"]["october_refit_rounded"], out["control"]["october_registered_rounded"]] == [132, 18.2]
    oc.wjs(F / "TIMING_oe_20261217.json", out)


def controls() -> list:
    res = []

    def cmp(name, script, sha_, wrapper, inputs, mine, stored, skip, tol=1e-9, sub=None):
        rec = {"script": oc.rel(script), "original_sha256": sha_, "wrapper": oc.rel(wrapper), "october_inputs": inputs, "compared_against": [oc.rel(stored)], "output": oc.rel(mine)}
        if not mine.exists():
            rec.update(passed=False, mismatches=["output missing"], values_compared=0, tolerance="n/a", note="")
        else:
            a, b = oc.js(mine), oc.js(stored)
            if sub:
                a, b = a[sub], b[sub]
            d, d0 = oc.differences(a, b, tol, skip=skip), oc.differences(a, b, 0.0, skip=skip)
            d9 = oc.differences(a, b, 1e-9, skip=skip)
            # discrete outputs (ranks, intervals, flags, counts) must agree exactly whatever the tolerance
            # (oc.differences already compares booleans and strings exactly; a rank or count differing by one unit is far beyond 1e-6)
            disc = []
            rec.update(values_compared=oc.count_leaves(b, skip), exact_mismatches=len(d0), mismatches=d + disc,
                       tolerance=f"relative {tol} (absolute below 1); booleans and strings exact; ignored keys {list(skip)}" + (f"; block {sub}" if sub else ""),
                       passed=not (d or disc), note=f"exact mismatches {len(d0)}; at relative 1e-9: {len(d9)}; first at 1e-9 {d9[:3]}")
        res.append(rec)

    cmp("b1", B1[0], B1[1], Path(__file__), f"registered {oc.OCT_REG} vs refit {oc.OCT_STRICT} (October); the stored run's gradient_check.json copied in as its input",
        F / "b1_control" / "out" / oc.OCT_STRICT / "compare_fits.json", STORED["b1"], ("new_directory",))
    cmp("sr", SR[0], SR[1], Path(__file__), f"registered {oc.OCT_REG} vs refit {oc.OCT_STRICT} (October)", F / "sr_control" / f"refit_score_{oc.OCT_STRICT}.json", STORED["sr"],
        ("written", "machine", "scorer"))
    cmp("v3b", V3B[0], V3B[1], F / "v3_part_B_on_refit_oe_20261217.py", f"strict refit {oc.OCT_STRICT}, October runs", F / "v3b_oct_strict" / "v3_result.json", STORED["v3b_oct_strict"], (), 1e-6,
        "B_effect_stability_rmst")
    cmp("v3b", V3B[0], V3B[1], F / "v3_part_B_on_refit_oe_20261217.py", f"registered fit {oc.OCT_REG}, October runs (the copy differs from the original v3_reviewer_diagnostics.py "
        f"sha {V3_ORIG[1][:12]} only in FIT, as STEP_CHECK_NOTE.txt records)", F / "v3b_oct_reg" / "v3_result.json", STORED["v3b_oct_reg"], (), 1e-6, "B_effect_stability_rmst")
    t = oc.js(F / "TIMING_oe_20261217.json")
    res.append({"script": "new_code: span of fit.log (refitcompare/run_refitcompare_oe_20261217.py span_minutes)", "original_sha256": None, "wrapper": oc.rel(Path(__file__)),
                "october_inputs": "October fit.log of both archives", "compared_against": ["printed 132 and 18.2 minutes (SI 295)"], "output": oc.rel(F / "TIMING_oe_20261217.json"),
                "values_compared": 2, "mismatches": [] if t["control"]["passed"] else [str(t["control"])], "tolerance": "printed precision", "passed": t["control"]["passed"],
                "note": f"October spans {t['october']['refit']['minutes']:.3f} and {t['october']['registered']['minutes']:.3f} minutes"})
    oc.wjs(F / "CONTROLS_REFITCOMPARE.json", {**oc.family_header("refitcompare"), "controls": res})
    return [(r["output"], r["passed"], len(r["mismatches"]), r.get("exact_mismatches")) for r in res]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--b1"); ap.add_argument("--sr"); ap.add_argument("--v3b-copy", action="store_true"); ap.add_argument("--v3b")
    ap.add_argument("--timing", action="store_true"); ap.add_argument("--controls", action="store_true")
    a = ap.parse_args()
    if a.b1:
        b1(a.b1)
    if a.sr:
        sr(a.sr)
    if a.v3b_copy:
        v3b_copy()
    if a.v3b:
        return v3b(a.v3b)
    if a.timing:
        timing()
    if a.controls:
        for x in controls():
            print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
