# -*- coding: utf-8 -*-
"""Fit-facts family of the revision numbers (2026-12-17, DELL-17): the October chain
    reusable/fit_models.py  ->  fit_models.json   (gpCAM: evaluates the SAVED models; holdout scores, CV, effects, controlled duration)
    claude_review3/verify/b2_fit_facts.py -> fit_facts.json (archive records only)
    pen_refit_20261004/text_facts.py -> TEXT_FACTS.json (both archives side by side)
run as dated copies (*_oe_20261217.py in this folder) whose only change is where they read runs and write outputs.

  --copies     write the three dated copies (original sha256 checked and recorded in ../DATED_COPIES.json)
  --run KIND ARCHIVE_SET   KIND in fit_models | b2 ; ARCHIVE_SET in oct_strict | oct_reg | new_strict | new_reg
  --text-facts SET         SET in control | new
  --controls   compare every control output with the stored October output; writes CONTROLS_FITFACTS.json

The control is the same dated copy on the October archive and October runs; it must reproduce the stored October output.
Interpreters: fit_models needs _env/gpcam_env (pickled gpCAM models); b2 and text_facts run under _env/dv.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
F = Path(__file__).resolve().parent
sys.path.insert(0, str(F.parent))
import oe_common_20261217 as oc  # noqa: E402

OPS, SENS, G, CODES = oc.OPS, oc.SENS, oc.G, oc.CODES
ORIG = {
    "fit_models": (OPS / "claude_rereview_20261003/handoff/reusable/fit_models.py", "a7d4c4e342cedac39c5a1d06c427022d79b51b942f14e753736bf46a85627aa1"),
    "b2": (OPS / "claude_review3_20261003/verify/b2_fit_facts.py", "ccfd9533802985930ab1374746450da9e3009671c1c26cf7ca419cad653b476f"),
    "text_facts": (OPS / "pen_refit_20261004/text_facts.py", "8b32465bce8bf1231b3c936d845e313e604e724e6898ae2e6676edb52630031e"),
}
SETS = {"oct_strict": (G / "fits", oc.OCT_STRICT, G), "oct_reg": (G / "fits", oc.OCT_REG, G),
        "new_strict": (oc.NEWFITS, oc.NEW_STRICT, oc.NEWHOME), "new_reg": (oc.NEWFITS, oc.NEW_REG, oc.NEWHOME)}
# stored October outputs each control must reproduce
STORED = {
    ("fit_models", "oct_strict"): OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_refit_tight_20261003_171442/fit_models.json",
    ("fit_models", "oct_reg"): OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_models.json",
    ("b2", "oct_strict"): OPS / "claude_review3_20261003/verify/out/first_block_refit_tight_20261003_171442/fit_facts.json",
    ("b2", "oct_reg"): OPS / "claude_rereview_20261003/handoff/reusable/out/first_block_20261003_094347/fit_facts.json",
}
PY = {"gpcam": CODES / "_env/gpcam_env/Scripts/python.exe", "dv": CODES / "_env/dv/Scripts/python.exe"}


def copies() -> None:
    p, h = ORIG["fit_models"]
    oc.make_dated_copy(p, [
        ('SENS = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))', 'SENS = os.environ["OE_SENS"]'),
        ('OUTDIR = os.path.join(HERE, "out", FIT_NAME)', 'OUTDIR = os.environ["OE_OUTDIR"]'),
        ('os.path.join(CAMP, f"runs_{arm}", f"summary_{arm}_{p[\'name\']}.json")', 'os.path.join(os.environ["OE_RUNS_ROOT"], f"runs_{arm}", f"summary_{arm}_{p[\'name\']}.json")'),
    ], h, F)
    p, h = ORIG["b2"]
    oc.make_dated_copy(p, [
        ('SENS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))   # third review: this copy lives in claude_review3_20261003/verify and writes only there', 'SENS = os.environ["OE_SENS"]'),
        ('OUTDIR = os.path.join(HERE, "out", FIT_NAME)', 'OUTDIR = os.environ["OE_OUTDIR"]'),
    ], h, F)
    p, h = ORIG["text_facts"]
    oc.make_dated_copy(p, [
        ('import json\n', 'import json\nimport os\n'),
        ('SRC = {\n    "original"', 'SRC = {k: {kk: Path(vv) for kk, vv in v.items()} for k, v in json.loads(os.environ["OE_TEXT_FACTS_SRC"]).items()}\n_UNUSED_SRC = {\n    "original"'),
        ('(H / "TEXT_FACTS.json")', '(Path(os.environ["OE_OUTDIR"]) / "TEXT_FACTS.json")'),
    ], h, F)


def outdir(kind: str, s: str) -> Path:
    return F / "out" / f"{kind}_{s}"


def run(kind: str, s: str) -> int:
    fits_dir, name, runs_root = SETS[s]
    od = outdir(kind, s); od.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OE_SENS=str(SENS), OE_OUTDIR=str(od), OE_RUNS_ROOT=str(runs_root), SENS_FITS_DIR=str(fits_dir), SENS_FIT_NAME=name)
    script = F / ("fit_models_oe_20261217.py" if kind == "fit_models" else "b2_fit_facts_oe_20261217.py")
    py = PY["gpcam" if kind == "fit_models" else "dv"]
    with open(od / "run.log", "w", encoding="utf-8") as log:
        r = subprocess.run([str(py), "-u", str(script)], env=env, cwd=str(CODES), stdout=log, stderr=subprocess.STDOUT)
    return r.returncode


def text_facts(which: str) -> int:
    if which == "control":
        src = {"original": {"archive": G / "fits" / oc.OCT_REG, "models": outdir("fit_models", "oct_reg") / "fit_models.json", "facts": outdir("b2", "oct_reg") / "fit_facts.json"},
               "refit": {"archive": G / "fits" / oc.OCT_STRICT, "models": outdir("fit_models", "oct_strict") / "fit_models.json", "facts": outdir("b2", "oct_strict") / "fit_facts.json"}}
    else:
        src = {"original": {"archive": oc.NEWFITS / oc.NEW_REG, "models": outdir("fit_models", "new_reg") / "fit_models.json", "facts": outdir("b2", "new_reg") / "fit_facts.json"},
               "refit": {"archive": oc.NEWFITS / oc.NEW_STRICT, "models": outdir("fit_models", "new_strict") / "fit_models.json", "facts": outdir("b2", "new_strict") / "fit_facts.json"}}
    od = outdir("text_facts", which); od.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OE_OUTDIR=str(od), OE_TEXT_FACTS_SRC=json.dumps({k: {kk: str(vv) for kk, vv in v.items()} for k, v in src.items()}))
    with open(od / "run.log", "w", encoding="utf-8") as log:
        r = subprocess.run([str(PY["dv"]), "-u", str(F / "text_facts_oe_20261217.py")], env=env, cwd=str(CODES), stdout=log, stderr=subprocess.STDOUT)
    return r.returncode


def controls() -> dict:
    out = []
    skip = ("machine", "started", "finished")
    for (kind, s), stored in STORED.items():
        mine = outdir(kind, s) / ("fit_models.json" if kind == "fit_models" else "fit_facts.json")
        rec = {"script": oc.rel(ORIG[kind][0]), "original_sha256": ORIG[kind][1], "wrapper": oc.rel(F / ("fit_models_oe_20261217.py" if kind == "fit_models" else "b2_fit_facts_oe_20261217.py")),
               "october_inputs": f"archive {SETS[s][1]}, runs {oc.rel(SETS[s][2])}", "compared_against": [oc.rel(stored)], "output": oc.rel(mine)}
        if not mine.exists():
            rec.update(passed=False, mismatches=["output missing"], values_compared=0, tolerance="n/a", note="run did not finish")
        else:
            a, b = oc.js(mine), oc.js(stored)
            # fit_models evaluates posterior covariances and Cholesky factors of 2,560-point blocks: floating-point differences at 1e-10 are
            # expected between runs; 1e-6 relative (absolute below 1) is far below any printed precision and discrete results (ranks,
            # intervals, counts, flags) must still agree exactly because they differ by whole units.
            tol = 1e-6 if kind == "fit_models" else 1e-9
            d0 = oc.differences(a, b, 0.0, skip=skip)
            d9 = oc.differences(a, b, 1e-9, skip=skip)
            d = oc.differences(a, b, tol, skip=skip)
            rec["mismatches_at_relative_1e-9"] = len(d9)
            rec.update(values_compared=oc.count_leaves(b, skip), exact_mismatches=len(d0), mismatches=d,
                       tolerance=f"relative {tol} (absolute below 1; keys machine/started/finished ignored)",
                       passed=not d, note=f"exact (zero-tolerance) mismatches: {len(d0)}; at 1e-9: {len(d9)}; first at 1e-9: {d9[:3]}")
        out.append(rec)
    tf_mine, tf_stored = outdir("text_facts", "control") / "TEXT_FACTS.json", OPS / "pen_refit_20261004/TEXT_FACTS.json"
    rec = {"script": oc.rel(ORIG["text_facts"][0]), "original_sha256": ORIG["text_facts"][1], "wrapper": oc.rel(F / "text_facts_oe_20261217.py"),
           "october_inputs": "this folder's control outputs of fit_models and b2 on the two October archives (tests the whole chain)", "compared_against": [oc.rel(tf_stored)], "output": oc.rel(tf_mine)}
    if tf_mine.exists():
        a, b = oc.js(tf_mine)["facts"], oc.js(tf_stored)["facts"]
        d = oc.differences(a, b, 1e-6); d0 = oc.differences(a, b, 0.0); d9 = oc.differences(a, b, 1e-9)
        rec["mismatches_at_relative_1e-9"] = [str(x) for x in d9]
        rec.update(values_compared=oc.count_leaves(b), exact_mismatches=len(d0), mismatches=d, tolerance="relative 1e-6 (absolute below 1) on the facts block, the tolerance of its fit_models input (the sources block names paths)", passed=not d,
                   note=f"exact mismatches: {len(d0)}; first: {d0[:3]}")
    else:
        rec.update(passed=False, mismatches=["output missing"], values_compared=0, tolerance="n/a", note="")
    out.append(rec)
    oc.wjs(F / "CONTROLS_FITFACTS.json", {**oc.family_header("fitfacts"), "controls": out})
    return {r["output"]: (r["passed"], len(r["mismatches"]), r.get("exact_mismatches")) for r in out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--copies", action="store_true")
    ap.add_argument("--run", nargs=2)
    ap.add_argument("--text-facts")
    ap.add_argument("--controls", action="store_true")
    a = ap.parse_args()
    if a.copies:
        copies(); print("copies written")
    if a.run:
        rc = run(*a.run); print(a.run, "exit", rc); return rc
    if a.text_facts:
        rc = text_facts(a.text_facts); print("text_facts", a.text_facts, "exit", rc); return rc
    if a.controls:
        print(json.dumps(controls(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
