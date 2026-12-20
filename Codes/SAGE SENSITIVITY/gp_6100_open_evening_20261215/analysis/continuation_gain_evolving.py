# -*- coding: utf-8 -*-
r"""Continuation gain for the open-evening rerun: the evolving half of review-loop-2 diagnostic C. Sensitivity 16, DELL-17, 2026-12-17.
Runs on STEVE_ASUS. Fits nothing new from scratch: it continues L-BFGS-B from two saved models and scores them.

The SI sentence it recomputes (paragraph "The evidence that the original fits had stopped early..."): "We continued six models from their
saved parameters with the same bounds, a function tolerance of 10^-12 and at most 250 more iterations. The log-likelihood increased by 12
and 14 units for the mean-service-time models and by 248 and 294 units for the revenue-per-service-year models, and the holdout error fell
in all six."

October's computation is part C of _ops/review_loop2_20261003/verify/v3_reviewer_diagnostics.py, run on DELL-17 on 2026-10-03 (12:16 to
12:28; log v3_log_CD.txt, output v3_result.json, key C_continuation_same_bounds; registry rows sens10r2_continuation_same_bounds_*_20261003).
It continued SIX registered-rule final models of archive gp_6100_total_loss_20260929/fits/first_block_20261003_094347, in this order:
static logRPSY, static logR, static rmst, static frac_op, evolving logRPSY, evolving rmst (bounds: signal 1e-3..100, length scales
0.02..10, noise 1e-6..1; ftol 1e-12, gtol 1e-7, maxls 40, maxiter 250). The sentence's "12 and 14" are static and evolving rmst, "248 and
294" static and evolving logRPSY; "fell in all six" covers all six.

This wrapper continues only the TWO EVOLVING models (logRPSY, rmst) of the open-evening registered-rule archive
analysis/fit_open_evening/fits/first_block_registered_rule_20261216_203711. The four static models are unchanged: STATIC_REPRODUCED.json
(Asus, 2026-12-16) shows that archive's static fits equal October's to the last digit, so October's four static continuation results stand
and are carried into the run output from v3_result.json, not recomputed.

The October script is imported unchanged (sha256 2d981a8e9a6885f059db11e0c83b83896e78452f33d6913f55870ca6015e2937, file dated
2026-10-03 12:14, before part C ran) with no part selected, so its module body only loads the October design, rows and Sobol settings.
Its continue_fit() is then called directly. Redirected module globals: OUTD (models go here, never to October's diagnostic_models/),
and for --run also CAMP, D, FIT and data (evolving rows from analysis/fit_open_evening/runs_evolving, all with dispatch_window_end 24).

THREADS. October's script sets OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS with os.environ.setdefault(..., "4"), and DELL-17 has no such
variable in its user or machine environment, so part C ran with 4 BLAS threads. (The single-thread lesson of step3_evolving.py comes from
item3_optimizer_continuation.py, which forces "1"; it does not apply to this script.) This wrapper therefore SETS all four variables before
numpy is imported, to 4 by default, or to --threads N. Thread count changes the floating-point path of an optimizer, so the control and
the run must use the same value; --run refuses otherwise. After import the wrapper reads the thread count from numpy's and scipy's OpenBLAS
through ctypes (threadpoolctl is not installed in gpcam_env) and records it.

THE CONTROL IS A CROSS-MACHINE REPRODUCTION. October's part C ran on DELL-17; the control runs on STEVE_ASUS. October has no recorded
reproduction of part C on any machine, so there is no reproduction tolerance from October to borrow. The control passes only if, for both
evolving models, the log-likelihood before and after continuation, the holdout RMSE/SD after, agree with v3_result.json to 1e-6 relative
and the holdout coverage after is equal. It records the largest relative differences actually met, the iteration counts and the
hyperparameters, so a failure says what tolerance was reached. If it fails, try --threads 4 first (the default) and report; do not loosen
the rule inside this script.

EXPECTED RUNTIME, from October's own records (DELL-17, 4 threads, v3_log_CD.txt and the diagnostic_models/ file times): the optimizer
took 161.3 s (212 iterations) for evolving logRPSY and 60.0 s (73 iterations) for evolving rmst; the pickles landed 163 s and 62 s apart,
so scoring before and after adds about 2 s per model. Module import (reads 1,320 October summaries) takes well under a minute.
  --control   about 4 to 5 minutes on DELL-17 speed; less on the Asus.
  --run       the new models may need up to 250 iterations; at October's 0.76 to 0.82 s per iteration that is at most about 3.5 minutes
              per model, so at most about 8 minutes in all, probably less on the Asus.
  --dry       under a minute; evaluates each model's log-likelihood and holdout score once at its STORED hyperparameters, no optimizer.

From Codes, with the gpCAM environment:
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --control --dry
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --control
      Continues October's evolving logRPSY and rmst from archive first_block_20261003_094347 on October's rows, compares with
      v3_result.json, writes analysis/continuation_gain/CONTINUATION_CONTROL.json. Refuses on any machine except STEVE_ASUS.
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --run --dry
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --run
      Refuses unless CONTINUATION_CONTROL.json passed on STEVE_ASUS with the same thread count and the same October script. Continues the
      two open-evening evolving models and writes analysis/continuation_gain/run/CONTINUATION_GAIN.json, which also assembles the six-model
      sentence (October's four static results plus the two new evolving ones).
Append  > "<analysis>/continuation_gain/<mode>.log" 2>&1  to keep a log. Nothing here writes the registry, ledger, relay, tickets or a docx.
"""
import os
import sys

THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")


def _threads_from_argv(argv):
    """Read --threads before numpy is imported (argparse runs later)."""
    t = "4"
    for i, a in enumerate(argv):
        if a == "--threads" and i + 1 < len(argv):
            t = argv[i + 1]
        elif a.startswith("--threads="):
            t = a.split("=", 1)[1]
    if not t.isdigit() or int(t) < 1:
        raise SystemExit(f"--threads must be a positive integer, got {t!r}")
    return t


THREADS = _threads_from_argv(sys.argv[1:])
for _v in THREAD_VARS:
    os.environ[_v] = THREADS                     # SET, not setdefault: must win over the October module's setdefault("4") and any shell value

import argparse  # noqa: E402
import ctypes  # noqa: E402
import glob  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.dont_write_bytecode = True
A = Path(__file__).resolve().parent; P = A.parent; S = P.parent; G = S / "gp_6100_total_loss_20260929"
V3 = S / "_ops" / "review_loop2_20261003" / "verify" / "v3_reviewer_diagnostics.py"
V3_SHA = "2d981a8e9a6885f059db11e0c83b83896e78452f33d6913f55870ca6015e2937"
V3_RESULT = V3.parent / "v3_result.json"
V3_RESULT_SHA = "30ae0484857c2fda02a0122e13a572272a6553c1c395834e537580738fed1eb9"
OCT_FIT = G / "fits" / "first_block_20261003_094347"
NEW_HOME = A / "fit_open_evening"
NEW_FIT = NEW_HOME / "fits" / "first_block_registered_rule_20261216_203711"
DESIGN_SHA = "20aa90609931d234e83a62f19b28d9848cf122ef81aa4578cf82916bc29cb6d9"
BOX_SHA = "1dc51481b35a5b1b2e83366995e50eb5aac1ff66028a7812624baef0b54caab1"
GPFIT_COMMON_SHA = "bfe45291969ace0a0ea83262a6aec95803b7ae775b56e70f0193e3c79c03a75d"
MODEL_SHA = {  # final models continued, frozen at the time of writing
    ("control", "logRPSY"): (OCT_FIT / "models" / "evolving_logRPSY_final.pkl", "e89319030159416462ef1f0818e1a780c09a4b84f7081e63035fe77e931dae27"),
    ("control", "rmst"): (OCT_FIT / "models" / "evolving_rmst_final.pkl", "a05389b6dbc0a165b58a3819de211d95da2c068a53afa72085e23bb0b940be7c"),
    ("run", "logRPSY"): (NEW_FIT / "models" / "evolving_logRPSY_final.pkl", "435cc575119fc0208c5a690a3541b01a86010eb1e5e91e66a68d7f15619303ad"),
    ("run", "rmst"): (NEW_FIT / "models" / "evolving_rmst_final.pkl", "1f7c15ef2a520baed2cdaf523b4d0e6c3ca8f0ea8060448fe757584b5ab0edd3"),
}
EVOLVING = (("evolving", "logRPSY"), ("evolving", "rmst"))                       # October's order within part C
STATIC_OCT = (("static", "logRPSY"), ("static", "logR"), ("static", "rmst"), ("static", "frac_op"))
OUT = A / "continuation_gain"; OUT_RUN = OUT / "run"
CONTROL_JSON = OUT / "CONTINUATION_CONTROL.json"
REL = 1e-6
ASUS = "STEVE_ASUS"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def blas_threads() -> dict:
    """Thread count reported by every OpenBLAS loaded from numpy.libs and scipy.libs (ctypes; threadpoolctl is not installed)."""
    import numpy, scipy
    found = {}
    for pkg in (numpy, scipy):
        for f in sorted(glob.glob(os.path.dirname(pkg.__file__) + ".libs/*openblas*.dll") + glob.glob(os.path.dirname(pkg.__file__) + ".libs/*openblas*.so*")):
            try:
                lib = ctypes.CDLL(f)
            except OSError as e:
                found[os.path.basename(f)] = f"not loadable: {e}"; continue
            for s in ("scipy_openblas_get_num_threads64_", "scipy_openblas_get_num_threads", "openblas_get_num_threads64_", "openblas_get_num_threads"):
                if hasattr(lib, s):
                    found[os.path.basename(f)] = int(getattr(lib, s)()); break
            else:
                found[os.path.basename(f)] = "no thread query symbol"
    return found


def import_v3():
    assert sha(V3) == V3_SHA, f"{V3.name} is not the file this wrapper was written for"
    argv = sys.argv
    sys.argv = [str(V3), "__no_part__"]          # parts = {"__no_part__"}: the module body loads inputs and runs none of A to F
    try:
        spec = importlib.util.spec_from_file_location("v3_reviewer_diagnostics", V3)
        mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)
    finally:
        sys.argv = argv
    return mod


def environment(v3) -> dict:
    import numpy, scipy, gpcam, fvgp
    t = blas_threads()
    ok = all(v == int(THREADS) for v in t.values() if isinstance(v, int)) and any(isinstance(v, int) for v in t.values())
    return {"machine": platform.node(), "processor": platform.processor(), "python": sys.version.split()[0], "numpy": numpy.__version__,
            "scipy": scipy.__version__, "gpcam": getattr(gpcam, "__version__", "?"), "fvgp": getattr(fvgp, "__version__", "?"),
            "threads_requested": int(THREADS), "thread_env": {v: os.environ.get(v) for v in THREAD_VARS}, "openblas_threads_reported": t,
            "openblas_threads_match_request": ok, "v3_sha256": sha(V3), "v3_result_sha256": sha(V3_RESULT),
            "gpfit_common_sha256": sha(S / "gp_replacement_20260923" / "gpfit_common.py")}


def check_summaries(v3, home: Path, limit: int) -> dict:
    """The rows v3.rows() will read: counts by role and the dispatch limit each summary carries."""
    pts = [p for p in v3.D["points"] if (p["role"] == "tr" and p["index"] < 600) or p["role"] == "val"]
    wrong, missing = [], []
    for p in pts:
        f = home / "runs_evolving" / f"summary_evolving_{p['name']}.json"
        if not f.exists():
            missing.append(f.name); continue
        o = json.loads(f.read_text(encoding="utf-8")).get("overrides", {})
        if o.get("dispatch_window_end", 21) != limit or o.get("price_model") != "basis":
            wrong.append(f.name)
    return {"train": sum(p["role"] == "tr" for p in pts), "holdout": sum(p["role"] == "val" for p in pts), "missing": missing,
            "rows_with_another_limit_or_price_model": wrong, "limit_expected": limit}


def model_against_rows(v3, resp: str) -> dict:
    """The pickled model must hold exactly the training rows v3.rows() rebuilt, in the same order."""
    import numpy as np
    g = v3.load("evolving", resp)
    Xtr, Ytr, _, _ = v3.data["evolving"]["tr"]
    try:
        gx, gy = np.asarray(g.x_data, float), np.asarray(g.y_data, float).ravel()
    except Exception as e:  # noqa: BLE001
        return {"checked": False, "reason": repr(e)}
    same_shape = gx.shape == Xtr.shape and gy.shape == Ytr[resp].shape
    return {"checked": True, "same_shape": same_shape, "x_max_abs_diff": float(np.abs(gx - Xtr).max()) if same_shape else None,
            "y_max_abs_diff": float(np.abs(gy - Ytr[resp]).max()) if same_shape else None,
            "passes": bool(same_shape and np.allclose(gx, Xtr, rtol=0, atol=1e-12) and np.allclose(gy, Ytr[resp], rtol=0, atol=1e-12))}


def rel(a: float, b: float) -> float:
    return abs(a - b) / max(abs(b), 1e-300)


def stored_point(v3, resp: str) -> dict:
    """Log-likelihood and holdout score at the STORED hyperparameters (one evaluation each, no optimizer)."""
    import numpy as np
    g = v3.load("evolving", resp); h = np.clip(np.asarray(g.hyperparameters, float), v3.bounds()[:, 0], v3.bounds()[:, 1])
    return {"loglik": float(g.log_likelihood(h)), "holdout": v3.holdout_score(g, "evolving", resp, v3.data),
            "clipped_to_bounds": bool(np.any(h != np.asarray(g.hyperparameters, float)))}


def setup(mode: str):
    v3 = import_v3()
    assert sha(V3_RESULT) == V3_RESULT_SHA, "v3_result.json changed since this wrapper was written"
    assert sha(G / "DESIGN.json") == DESIGN_SHA and sha(G / "BOX_6100_RULED.json") == BOX_SHA
    assert sha(S / "gp_replacement_20260923" / "gpfit_common.py") == GPFIT_COMMON_SHA, "gpfit_common.py (unpickles the noise model) changed"
    for (m, resp), (p, h) in MODEL_SHA.items():
        if m == mode:
            assert sha(p) == h, f"{p} is not the model this wrapper was written for"
    if mode == "control":
        assert Path(v3.FIT) == OCT_FIT, v3.FIT
        v3.OUTD = str(OUT / "models")
        rows = check_summaries(v3, G, 21)
    else:
        assert sha(NEW_HOME / "DESIGN.json") == DESIGN_SHA
        v3.CAMP = str(NEW_HOME); v3.FIT = str(NEW_FIT); v3.OUTD = str(OUT_RUN / "models")
        v3.D = json.loads((NEW_HOME / "DESIGN.json").read_text(encoding="utf-8"))
        rows = check_summaries(v3, NEW_HOME, 24)
        v3.data = {"evolving": {"tr": v3.rows("evolving", "tr"), "val": v3.rows("evolving", "val")}}
    Path(v3.OUTD).mkdir(parents=True, exist_ok=True)
    return v3, rows


def stored_c() -> dict:
    return json.loads(V3_RESULT.read_text(encoding="utf-8"))["C_continuation_same_bounds"]


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)), encoding="utf-8")


def dry(mode: str, v3, rows: dict, env: dict) -> int:
    C = stored_c(); out = {"mode": mode, "dry": True, "environment": env, "rows": rows, "models": {}, "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["paths"] = {"v3": str(V3), "v3_result": str(V3_RESULT), "fit_archive": str(v3.FIT), "rows_from": str(v3.CAMP),
                    "models_out": str(v3.OUTD), "control_json": str(CONTROL_JSON), "run_json": str(OUT_RUN / "CONTINUATION_GAIN.json")}
    for arm, resp in EVOLVING:
        sp = stored_point(v3, resp); key = f"{arm}_{resp}"
        if mode == "control":
            ref = {"loglik": C[key]["loglik_before"], "holdout_rmse_over_sd": C[key]["holdout_before"]["rmse_over_sd"], "source": "v3_result.json C loglik_before/holdout_before"}
        else:
            fj = json.loads((NEW_FIT / f"fit_{arm}_{resp}_final.json").read_text(encoding="utf-8"))
            ref = {"loglik": fj["objective_loglik"], "holdout_rmse_over_sd": fj["held"]["rmse_over_sd"], "source": f"{NEW_FIT.name}/fit_{arm}_{resp}_final.json"}
        out["models"][key] = {"model": str(MODEL_SHA[(mode, resp)][0]), "model_sha256_ok": True, "training_rows": model_against_rows(v3, resp),
                              "at_stored_hyperparameters": sp, "reference": ref, "rel_diff_loglik": rel(sp["loglik"], ref["loglik"]),
                              "rel_diff_holdout_rmse_over_sd": rel(sp["holdout"]["rmse_over_sd"], ref["holdout_rmse_over_sd"])}
    if mode == "run":
        c = json.loads(CONTROL_JSON.read_text(encoding="utf-8")) if CONTROL_JSON.exists() else None
        out["control_status"] = None if c is None else {k: c.get(k) for k in ("passes", "machine", "threads_requested", "written")}
        sr = json.loads((A / "STATIC_REPRODUCED.json").read_text(encoding="utf-8"))
        out["static_reproduced"] = {"passes": sr.get("passes"), "has_registered_rule_archive": NEW_FIT.name in sr, "machine": sr.get("machine")}
    dump(OUT / f"DRY_{mode}.json", out); print(json.dumps(out, indent=1, default=str)); return 0


def control(v3, env: dict) -> int:
    C = stored_c(); res = {}
    for arm, resp in EVOLVING:
        key = f"{arm}_{resp}"; rows_ok = model_against_rows(v3, resp)
        rec = v3.continue_fit(arm, resp, v3.bounds(), "C_same_bounds_CONTROL"); old = C[key]
        import numpy as np
        d = {"loglik_before": rel(rec["loglik_before"], old["loglik_before"]), "loglik_after": rel(rec["loglik_after"], old["loglik_after"]),
             "holdout_rmse_over_sd_after": rel(rec["holdout_after"]["rmse_over_sd"], old["holdout_after"]["rmse_over_sd"]),
             "gain_abs": abs(rec["gain"] - old["gain"]),
             "hyperparameters_after_max_rel": float(np.max(np.abs(np.asarray(rec["hyper_after"]) - np.asarray(old["hyper_after"])) / np.maximum(np.abs(np.asarray(old["hyper_after"])), 1e-300)))}
        ok = (d["loglik_before"] <= REL and d["loglik_after"] <= REL and d["holdout_rmse_over_sd_after"] <= REL
              and rec["holdout_after"]["coverage"] == old["holdout_after"]["coverage"] and rows_ok.get("passes", False))
        res[key] = {"new": {k: rec[k] for k in ("loglik_before", "loglik_after", "gain", "nit", "message", "seconds", "holdout_before", "holdout_after", "hyper_after")},
                    "october": {k: old[k] for k in ("loglik_before", "loglik_after", "gain", "nit", "message", "seconds", "holdout_before", "holdout_after", "hyper_after")},
                    "differences_met": d, "nit_equal": rec["nit"] == old["nit"], "training_rows": rows_ok, "passes": bool(ok)}
    out = {"models": res, "passes": all(v["passes"] for v in res.values()), "rule": f"loglik before/after and holdout RMSE/SD after within {REL} relative, coverage equal",
           "october_machine": "DELL-17", "threads_requested": int(THREADS), "machine": platform.node(), "environment": env,
           "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    dump(CONTROL_JSON, out); print(json.dumps({k: v for k, v in out.items() if k != "environment"}, indent=1, default=str)); return 0 if out["passes"] else 4


def run(v3, env: dict, rows: dict) -> int:
    c = json.loads(CONTROL_JSON.read_text(encoding="utf-8")) if CONTROL_JSON.exists() else {}
    if not (c.get("passes") and str(c.get("machine", "")).upper() == ASUS):
        raise SystemExit("REFUSING: run --control first on STEVE_ASUS; it must pass")
    if c.get("threads_requested") != int(THREADS) or c.get("environment", {}).get("v3_sha256") != V3_SHA:
        raise SystemExit(f"REFUSING: the control ran with threads {c.get('threads_requested')}; this run asks for {THREADS} (or the October script differs)")
    if rows["train"] != 600 or rows["holdout"] != 60 or rows["missing"] or rows["rows_with_another_limit_or_price_model"]:
        raise SystemExit(f"REFUSING: rows {rows}")
    sr = json.loads((A / "STATIC_REPRODUCED.json").read_text(encoding="utf-8"))
    if not (sr.get("passes") and NEW_FIT.name in sr):
        raise SystemExit("REFUSING: STATIC_REPRODUCED.json does not show the registered-rule static fits equal to October's")
    C = stored_c(); res = {}
    for arm, resp in EVOLVING:
        key = f"{arm}_{resp}"; rows_ok = model_against_rows(v3, resp)
        if not rows_ok.get("passes"):
            raise SystemExit(f"REFUSING: {key} model does not hold the open-evening training rows: {rows_ok}")
        fj = json.loads((NEW_FIT / f"fit_{arm}_{resp}_final.json").read_text(encoding="utf-8"))
        rec = v3.continue_fit(arm, resp, v3.bounds(), "C_same_bounds_OPEN_EVENING")
        rec["fit_record_loglik"] = fj["objective_loglik"]; rec["fit_record_holdout_rmse_over_sd"] = fj["held"]["rmse_over_sd"]
        rec["rel_diff_loglik_before_vs_fit_record"] = rel(rec["loglik_before"], fj["objective_loglik"]); rec["training_rows"] = rows_ok
        rec["model"] = str(MODEL_SHA[("run", resp)][0]); rec["model_sha256"] = MODEL_SHA[("run", resp)][1]
        res[key] = rec
    six = {f"{a}_{r}": {"gain": C[f"{a}_{r}"]["gain"], "holdout_before": C[f"{a}_{r}"]["holdout_before"]["rmse_over_sd"],
                        "holdout_after": C[f"{a}_{r}"]["holdout_after"]["rmse_over_sd"], "source": "October v3_result.json (static fits unchanged)"} for a, r in STATIC_OCT}
    for key, rec in res.items():
        six[key] = {"gain": rec["gain"], "holdout_before": rec["holdout_before"]["rmse_over_sd"], "holdout_after": rec["holdout_after"]["rmse_over_sd"],
                    "source": f"this run, {NEW_FIT.name}"}
    for v in six.values():
        v["holdout_fell"] = v["holdout_after"] < v["holdout_before"]
    sentence = {"gain_rmst_static_evolving": [six["static_rmst"]["gain"], six["evolving_rmst"]["gain"]],
                "gain_logRPSY_static_evolving": [six["static_logRPSY"]["gain"], six["evolving_logRPSY"]["gain"]],
                "rounded": f"{round(six['static_rmst']['gain'])} and {round(six['evolving_rmst']['gain'])} units (mean service time); "
                           f"{round(six['static_logRPSY']['gain'])} and {round(six['evolving_logRPSY']['gain'])} units (revenue per service year)",
                "holdout_fell_in_all_six": all(v["holdout_fell"] for v in six.values()),
                "october_evolving_for_comparison": {k: C[k]["gain"] for k in ("evolving_rmst", "evolving_logRPSY")}}
    out = {"evolving_continued": res, "six_models": six, "sentence": sentence, "archive": NEW_FIT.name, "rows": rows,
           "control": {k: c.get(k) for k in ("passes", "machine", "written", "threads_requested")}, "environment": env,
           "machine": platform.node(), "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    dump(OUT_RUN / "CONTINUATION_GAIN.json", out)
    print(json.dumps({"sentence": sentence, "six_models": six}, indent=1, default=str)); return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Continuation gain, evolving models, open-evening rerun (see the module docstring).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--control", action="store_true", help="continue October's two evolving models and compare with v3_result.json")
    g.add_argument("--run", action="store_true", help="continue the two open-evening evolving models (needs a passed control)")
    ap.add_argument("--dry", action="store_true", help="resolve paths and hashes, check rows, evaluate each model once at its stored point; no optimizer")
    ap.add_argument("--threads", type=int, default=4, help="BLAS threads, set before numpy loads (October part C: 4)")
    a = ap.parse_args()
    mode = "control" if a.control else "run"
    if not a.dry and platform.node().upper() != ASUS:
        raise SystemExit(f"REFUSING: --{mode} continues an optimizer and runs only on STEVE_ASUS (this is {platform.node()}); use --dry here")
    t0 = time.time()
    print(time.strftime("%Y-%m-%d %H:%M:%S"), mode, "dry" if a.dry else "", "threads", THREADS, flush=True)
    v3, rows = setup(mode)
    env = environment(v3)
    if not env["openblas_threads_match_request"]:
        print("WARNING: OpenBLAS reports", env["openblas_threads_reported"], "threads; requested", THREADS, flush=True)
        if not a.dry:
            raise SystemExit("REFUSING: the thread setting did not take effect")
    rc = dry(mode, v3, rows, env) if a.dry else control(v3, env) if mode == "control" else run(v3, env, rows)
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "ENDED rc", rc, f"{time.time() - t0:.0f} s", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
