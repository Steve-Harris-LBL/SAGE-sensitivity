"""Prospective paired screen scoring. Refuses to score unattempted jobs.

No emulator fitting. Intervals are descriptive and conditional on the sampled
environment; they are not simultaneous family-wise confidence statements.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
import calendar_coordinates as cc

HERE = Path(__file__).resolve().parent
TOLERANCES = {"rmst_years": .10, "p05_years": .20, "sd_years": .10,
              "operating_share": .01, "relative_revenue": .01,
              "relative_revenue_per_service_year": .01, "mean_final_soh": .005}
PAIR_KEYS = ["id", "asset_seed", "vertical_pos", "quality_factor"]
N_BOOTSTRAP = 10000


def metrics(frame, indices):
    life = np.minimum(frame.lifespan_years.to_numpy(float), 25)[indices]
    rev = frame.revenue.to_numpy(float)[indices]
    soh = frame.final_soh.to_numpy(float)[indices]
    operating = frame.right_censored.to_numpy(bool)[indices]
    if not np.all(life > 0):
        raise ValueError("Nonpositive observed duration")
    return {"rmst_years": life.mean(axis=1), "p05_years": np.quantile(life, .05, axis=1),
            "sd_years": life.std(axis=1, ddof=1), "operating_share": operating.mean(axis=1),
            "revenue": rev.mean(axis=1), "revenue_per_service_year": (rev/life).mean(axis=1),
            "mean_final_soh": soh.mean(axis=1)}


def compare(a, b, seed, n_boot=N_BOOTSTRAP):
    """Signed effects are b minus a, with module identity preserved."""
    a, b = a.sort_values("id").reset_index(drop=True), b.sort_values("id").reset_index(drop=True)
    if len(a) != len(b) or not a[PAIR_KEYS].equals(b[PAIR_KEYS]):
        raise ValueError("Module identities or quality differ within a paired comparison")
    n = len(a)
    rng = np.random.default_rng(seed)
    ix = np.vstack([np.arange(n), rng.integers(0, n, size=(n_boot, n))])
    ma, mb = metrics(a, ix), metrics(b, ix)
    out = {}
    for key, tol in TOLERANCES.items():
        if key.startswith("relative_"):
            raw = key.removeprefix("relative_")
            denom = np.minimum(ma[raw], mb[raw])
            if not np.all(denom > 0):
                out[key] = {"classification": "unresolved", "reason": "nonpositive revenue denominator",
                            "signed_currency_change": float(mb[raw][0]-ma[raw][0]), "tolerance": tol}
                continue
            values = (mb[raw]-ma[raw])/denom
            extra = {"point_denominator": float(denom[0]), "signed_currency_change": float(mb[raw][0]-ma[raw][0])}
        else:
            values = mb[key]-ma[key]
            extra = {}
        point = float(values[0])
        lower, upper = [float(x) for x in np.quantile(values[1:], [.025, .975])]
        category = "material" if abs(point) > tol else "within_tested_tolerance" if max(abs(lower), abs(upper)) <= tol else "unresolved"
        out[key] = {"signed_change": point, "absolute_change": abs(point), "interval95": [lower, upper],
                    "tolerance": tol, "classification": category, **extra}
    out["capped_times_identical"] = bool(np.array_equal(np.minimum(a.lifespan_years.to_numpy(float),25), np.minimum(b.lifespan_years.to_numpy(float),25)))
    out["all_modules_operating_both"] = bool(a.right_censored.all() and b.right_censored.all())
    out["capped_time_hides_soh_difference"] = out["capped_times_identical"] and not np.array_equal(a.final_soh.to_numpy(float), b.final_soh.to_numpy(float))
    out["all_comparisons_within_tolerance"] = all(out[k]["classification"] == "within_tested_tolerance" for k in TOLERANCES)
    return out


def self_test():
    n = 100
    a = pd.DataFrame({"id": range(n), "asset_seed": range(n), "vertical_pos": np.linspace(0,1,n),
        "quality_factor": np.ones(n), "lifespan_years": np.linspace(10,12,n), "revenue": np.full(n,1000.),
        "right_censored": np.zeros(n,dtype=bool), "final_soh": np.full(n,.8)})
    assert compare(a,a,7,200)["all_comparisons_within_tolerance"]
    b = a.copy()
    b["lifespan_years"] += .3
    result = compare(a,b,7,200)
    assert result["rmst_years"]["classification"] == "material"
    assert abs(result["rmst_years"]["signed_change"]-.3) < 1e-12
    c = a.copy()
    c["lifespan_years"], c["right_censored"], c["final_soh"] = 25., True, .85
    d = c.copy()
    d["final_soh"] = .87
    result = compare(c,d,7,200)
    assert result["capped_time_hides_soh_difference"] and result["mean_final_soh"]["classification"] == "material"
    wrong = b.copy()
    wrong.loc[0,"asset_seed"] = -1
    try:
        compare(a,wrong,7,200)
    except ValueError:
        pass
    else:
        raise AssertionError("Wrong-seed negative control accepted")
    return {"passed": True, "machine": platform.node(), "tests": ["identical pairs", "known lifetime shift", "capped-time hidden SoH effect", "wrong-seed negative control"]}


def score(design_path, results_path):
    design = json.loads(design_path.read_text(encoding="utf-8"))
    if not design.get("launch_ready"):
        raise ValueError("Final execution design has not been frozen/cleared")
    tables, failures = {}, {}
    for j in design["jobs"]:
        run = j["run_name"]
        # Final execution manifest records one owner and exact output per job.
        if "result_directory" not in j:
            raise ValueError("Missing assigned result_directory: "+run)
        p = Path(j["result_directory"])
        if not p.is_absolute():
            p = results_path/p
        summary = p/("summary_"+run+".json")
        failed = p/("FAILED_"+run+".json")
        if failed.exists():
            failures[run] = json.loads(failed.read_text(encoding="utf-8"))
        elif summary.exists():
            sj = json.loads(summary.read_text(encoding="utf-8"))
            if sj.get("status") != "OK" or sj.get("overrides_not_in_effective_parameters"):
                raise ValueError("Run did not execute mapped settings: "+run)
            frame = pd.read_csv(p/("fleet_"+run+".csv"), float_precision="round_trip")
            if len(frame) != 100 or frame.id.duplicated().any():
                raise ValueError("Wrong fleet membership: "+run)
            tables[run] = frame
        else:
            raise ValueError("Unattempted/incomplete screen; partial scoring refused: "+run)
    comparisons = []
    for bg in design["backgrounds"]:
        for arm in ("static", "evolving"):
            def name(v): return f"cal_{bg}_{arm}_{v}"
            pairs = [("source_shape", v) for v in design["variants"] if v != "source_shape"]
            pairs += [(k+"_low",k+"_high") for k in cc.NAMES]
            for av, bv in pairs:
                a, b = name(av), name(bv)
                row = {"background": bg, "arm": arm, "from": av, "to": bv}
                if a in failures or b in failures:
                    row.update(classification="unresolved_failed_run", failed_runs=[x for x in (a,b) if x in failures])
                else:
                    seed = int.from_bytes(hashlib.sha256(("calendar_score:"+bg+":"+arm).encode()).digest()[:4],"big")
                    row["outcomes"] = compare(tables[a],tables[b],seed)
                comparisons.append(row)
    return {"machine": platform.node(), "design_sha256": hashlib.sha256(design_path.read_bytes()).hexdigest(),
            "scorer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "n_bootstrap": N_BOOTSTRAP,
            "interval_scope": "descriptive conditional paired module bootstrap; no family-wise coverage guarantee",
            "failures": failures, "comparisons": comparisons,
            "limits": "Four backgrounds and four joint probes do not establish a global omission guarantee or new global ranks."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--design", type=Path)
    parser.add_argument("--results-root", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.self_test:
        report = self_test()
        (HERE/"SCORER_SELF_TEST.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(report))
    else:
        if not all((args.design,args.results_root,args.output)):
            parser.error("Supply --design, --results-root and --output")
        report = score(args.design,args.results_root)
        args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
