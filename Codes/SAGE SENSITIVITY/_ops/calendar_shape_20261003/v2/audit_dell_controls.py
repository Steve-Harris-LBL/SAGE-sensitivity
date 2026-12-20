"""Independent audit, from the files, of the four five-module controls in dell_controls_v3/. Reads only; writes DELL_CONTROLS_AUDIT.json here.

Sensitivity 11 (Claude, DELL-17), 2026-10-03. A saved OK is not taken as evidence: every fingerprint is recomputed from the stored
artefact, every serialized record is parsed and inspected for values reduced to display text, the executed notebook and the source
bundle are rehashed, and the two pairs are compared again. The Asus's cross-machine results are compared where they exist.
"""
from __future__ import annotations

import ast
import gzip
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAL = HERE.parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
OUT = CAL / "dell_controls_v3"
ASUS = ROOT / "SAGE/SAGE SENSITIVITY/calendar_shape_asus_20261003"
BUNDLE = ROOT / "SAGE_production_6100kWh_total_loss_20260929/asus_run2/calibration/calibrated_baseline"
EXPECTED = {"SAGE.ipynb": "433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61",
            "sage_params.csv": "3dab9e4ea34f92ca0f34e41aa4ddc1e801581c54f770d938afbbb115d67ad660"}
CAL_KEYS = ("gasper_q2", "gasper_q3_b0", "gasper_q1_b0", "gasper_q1_b1", "gasper_q1_b2")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def campaign_parser():
    path = OUT / "dependencies" / "gp_campaign_6100.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    nodes = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name in ("notebook_parse", "classify_mismatches")]
    scope = {"pd": pd, "math": math}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), scope)
    return scope["notebook_parse"], scope["classify_mismatches"]


def inspect_jsonl(path: Path) -> dict:
    """Hash of the decompressed text, record count, and whether any value is display text standing for an array or object."""
    h = hashlib.sha256()
    n, suspicious, keys, types = 0, [], None, {}
    with gzip.open(path, "rb") as f:
        for raw in f:
            h.update(raw)
            row = json.loads(raw)
            n += 1
            items = row.items() if isinstance(row, dict) else enumerate(row if isinstance(row, list) else [row])
            if isinstance(row, dict):
                keys = sorted(row) if keys is None else keys
                if sorted(row) != keys and len(suspicious) < 5:
                    suspicious.append({"line": n, "problem": "keys differ from the first record"})
            for k, v in items:
                types.setdefault(str(k), set()).add(type(v).__name__)
                if isinstance(v, str) and ("..." in v or v.startswith(("array(", "[", "{", "<")) or "object at 0x" in v) and len(suspicious) < 5:
                    suspicious.append({"line": n, "key": str(k), "value": v[:80]})
    return {"sha256_of_decompressed_text": h.hexdigest(), "records": n, "fields": len(types), "value_types": {k: sorted(v) for k, v in types.items()},
            "values_reduced_to_display_text": suspicious, "complete": not suspicious and n > 0}


def main() -> int:
    notebook_parse, classify = campaign_parser()
    freeze = json.loads((OUT / "CONTROL_FREEZE.json").read_text(encoding="utf-8"))
    complete = json.loads((OUT / "CONTROL_COMPLETE.json").read_text(encoding="utf-8"))
    checks, per = {}, {}
    checks["the controller reports both pairs identical"] = bool(complete.get("passed"))
    checks["the controller file equals the hash its freeze names"] = sha(CAL / "run_dell_controls_v3.py") == freeze["controller_sha256"]
    checks["every dependency snapshot equals its live source file now"] = all(sha(ROOT / k) == v["sha256"] == sha(ROOT / v["snapshot"]) for k, v in freeze["source_dependencies"].items())
    checks["the production bundle is unchanged (notebook and parameter file)"] = all(sha(BUNDLE / k) == v for k, v in EXPECTED.items())
    for task in freeze["tasks"]:
        run = task["run_name"]
        d = OUT / run
        rep = json.loads((d / "CONTROL_RESULT.json").read_text(encoding="utf-8"))
        sm = json.loads((d / f"summary_{run}.json").read_text(encoding="utf-8"))
        init = json.loads((d / f"run_{run}" / "run_initialization.json").read_text(encoding="utf-8"))
        ser = {k: inspect_jsonl(d / f"{k}.jsonl.gz") for k in ("environment", "commands", "schedule")}
        measured = {"fleet": sha(d / f"fleet_{run}.csv"), **{k: v["sha256_of_decompressed_text"] for k, v in ser.items()}}
        parser, real = classify({k: tuple(v) for k, v in sm["overrides_not_in_effective_parameters"].items()})
        eff = init["effective_parameters"]
        fleet = pd.read_csv(d / f"fleet_{run}.csv", float_precision="round_trip")
        per[run] = {
            "status_ok": rep["status"] == "OK" and sm["status"] == "OK",
            "recomputed_fingerprints_equal_the_saved_ones": measured == rep["fingerprints"],
            "fingerprints": measured,
            "serialization": {k: {x: v[x] for x in ("records", "fields", "complete", "values_reduced_to_display_text")} for k, v in ser.items()},
            "serialized_records_complete": all(v["complete"] for v in ser.values()),
            "effective_parameter_hash_agrees_in_three_records": rep["effective_parameters_sha256"] == sm["effective_parameters_sha256"] == init["effective_parameters_sha256"],
            "effective_parameters_sha256": sm["effective_parameters_sha256"],
            "executed_notebook_is_the_bundle_notebook": sha(d / f"run_{run}" / "SAGE.ipynb") == EXPECTED["SAGE.ipynb"] == sm["notebook_sha256"],
            "executed_parameter_file_equals_its_summary_hash": sha(d / f"run_{run}" / "sage_params.csv") == sm["parameter_file_sha256"],
            "overrides_equal_the_frozen_task": sm["overrides"] == task["overrides"],
            "overrides_explained_by_the_exact_parser_rule": sorted(parser), "unexplained_override_mismatches": real,
            "calendar_scalars_run": {k: eff.get(k) for k in CAL_KEYS},
            "scheduler_is_degradation_aware": eff.get("charge_scheduler") == "degradation_aware",
            "modules": int(len(fleet)), "fleet_has_component_losses": all(c in fleet.columns for c in ("q_loss_cal_terminal", "q_loss_cyc_long_term_terminal", "q_loss_cyc_breakin_terminal")),
            "seconds": rep["seconds"], "peak_working_set_mb": rep["peak_working_set_bytes"] / 2 ** 20}
    for arm in ("static", "evolving"):
        a, b = per[f"control_{arm}_source"], per[f"control_{arm}_adapter"]
        checks[f"{arm}: source and all-one adapter fleets, environment, commands and schedule are identical"] = a["fingerprints"] == b["fingerprints"]
        checks[f"{arm}: effective parameters identical"] = a["effective_parameters_sha256"] == b["effective_parameters_sha256"]
        checks[f"{arm}: the calendar scalars the two runs used are the same numbers"] = a["calendar_scalars_run"] == b["calendar_scalars_run"]
        src_task = next(t for t in freeze["tasks"] if t["run_name"] == f"control_{arm}_source")
        ad_task = next(t for t in freeze["tasks"] if t["run_name"] == f"control_{arm}_adapter")
        checks[f"{arm}: the source control sets no calendar coefficient and the adapter control sets all five"] = (not set(CAL_KEYS) & set(src_task["overrides"])) and set(CAL_KEYS) <= set(ad_task["overrides"])
        checks[f"{arm}: each calendar scalar run equals the notebook parser's reading of the adapter's value exactly"] = all(notebook_parse(float(ad_task["overrides"][k])) == b["calendar_scalars_run"][k] for k in CAL_KEYS)
    checks["all four completed with status OK"] = all(p["status_ok"] for p in per.values())
    checks["every saved fingerprint is reproduced from its artefact"] = all(p["recomputed_fingerprints_equal_the_saved_ones"] for p in per.values())
    checks["every serialized record is complete (no value reduced to display text)"] = all(p["serialized_records_complete"] for p in per.values())
    checks["effective-parameter hashes agree across result, summary and initialization"] = all(p["effective_parameter_hash_agrees_in_three_records"] for p in per.values())
    checks["every executed notebook is the bundle's notebook"] = all(p["executed_notebook_is_the_bundle_notebook"] for p in per.values())
    checks["every executed parameter file equals its recorded hash"] = all(p["executed_parameter_file_equals_its_summary_hash"] for p in per.values())
    checks["every run's overrides equal its frozen task"] = all(p["overrides_equal_the_frozen_task"] for p in per.values())
    checks["no unexplained override mismatch"] = not any(p["unexplained_override_mismatches"] for p in per.values())
    checks["the scheduler is degradation-aware in all four"] = all(p["scheduler_is_degradation_aware"] for p in per.values())
    cross = {}
    for arm, sub in (("static", "control_static_source"), ("evolving", "control_evolving_source")):
        f = ASUS / "cross_machine_control" / sub / f"fleet_{sub}.csv"
        cross[arm] = {"asus_fleet_file_present_here": f.exists()}
        if f.exists():
            cross[arm]["asus_fleet_sha256"] = sha(f)
            cross[arm]["equal_to_dell"] = sha(f) == per[sub]["fingerprints"]["fleet"]
            checks[f"cross-machine, {arm}: the Asus's fleet table equals DELL-17's byte for byte"] = cross[arm]["equal_to_dell"]
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "auditor": "Sensitivity 11 (Claude), DELL-17; not the author of the controls",
           "label": "TEST: five-module control fleets, not screen results", "checks": checks, "passes": all(checks.values()), "controls": per, "cross_machine": cross,
           "limits": "Five modules, reference background, source coefficients. Fleet tables hold terminal values; hourly module histories were not kept. Planning-path equality is shown by the commands and schedule fingerprints."}
    (HERE / "DELL_CONTROLS_AUDIT.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"passes": out["passes"], "failed": [k for k, v in checks.items() if not v], "n_checks": len(checks),
                      "records": {r: {k: v["records"] for k, v in p["serialization"].items()} for r, p in per.items()}}, indent=1))
    return 0 if out["passes"] else 1


if __name__ == "__main__":
    sys.exit(main())
