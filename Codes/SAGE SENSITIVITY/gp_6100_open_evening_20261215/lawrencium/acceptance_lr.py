# -*- coding: utf-8 -*-
"""Is a Lawrencium fleet the same calculation as the Asus fleet? The rule below was written on DELL-17 on 2026-12-15, before any
fleet ran on Lawrencium (PLAN_LAWRENCIUM.md registers it), and is not to be loosened after seeing a result.

For every fleet in the check set (three controls at limit 21:00 and seven fleets at limit 24 the Asus already finished):
  byte_identical    the Lawrencium fleet table equals the Asus table byte for byte.
  within_tolerance  otherwise, all of: the same modules in the same order (id, asset_seed, retired, right_censored equal exactly);
                    every module's service life within one simulated day (1/365.25 year); every module's revenue within 1e-3
                    relative (about one day's revenue over a five-year life); every numeric fleet response in the summary within
                    1e-4 relative (absolute floor 1e-9). All three are set by the same allowance, a retirement shifted by up to one
                    day, and all lie below the three significant figures the companion reports. The number of modules that differ
                    at all is reported either way.
  fail              anything else, a missing table, or a fleet that did not finish OK.
Verdict: byte_identical if every fleet is; within_tolerance if every fleet is at least that; fail otherwise. Exit 0 or 7.
On Lawrencium (--cancel-main) a fail cancels the main array by name, so nothing that counts runs on a machine that failed the check.

Usage: python -B lawrencium/acceptance_lr.py [--root DIR_HOLDING_lr_out] [--cancel-main]
"""
from __future__ import annotations
import argparse, hashlib, json, math, platform, subprocess, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

LR = Path(__file__).resolve().parent
EXACT = ("id", "asset_seed", "retired", "right_censored")
DAY_YEARS, REV_REL, RESP_REL = 1 / 365.25, 1e-3, 1e-4


def _rel_ok(a: float, b: float, floor: float) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    a, b = float(a), float(b)
    if math.isnan(a) and math.isnan(b):
        return True
    return abs(a - b) <= max(RESP_REL * max(abs(a), abs(b)), floor)


def compare(lr_csv: Path, ref_csv: Path, lr_sum: Path | None, ref_sum: Path | None) -> dict:
    if not lr_csv.exists():
        return {"verdict": "fail", "why": "no Lawrencium fleet table"}
    if hashlib.sha256(lr_csv.read_bytes()).digest() == hashlib.sha256(ref_csv.read_bytes()).digest():
        return {"verdict": "byte_identical"}
    a, b = pd.read_csv(lr_csv, float_precision="round_trip"), pd.read_csv(ref_csv, float_precision="round_trip")
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return {"verdict": "fail", "why": "different columns or module count"}
    for c in EXACT:
        if not (a[c].to_numpy() == b[c].to_numpy()).all():
            return {"verdict": "fail", "why": f"column {c} differs"}
    dl = float(np.max(np.abs(a.lifespan_years.to_numpy(float) - b.lifespan_years.to_numpy(float))))
    rv = a.revenue.to_numpy(float), b.revenue.to_numpy(float)
    dr = float(np.max(np.abs(rv[0] - rv[1]) / np.maximum(np.maximum(np.abs(rv[0]), np.abs(rv[1])), 1.0)))
    nd = int(((a.lifespan_years.to_numpy(float) != b.lifespan_years.to_numpy(float)) | (rv[0] != rv[1])).sum())
    out = {"max_service_life_difference_years": dl, "max_revenue_relative_difference": dr, "modules_differing_at_all": nd}
    if dl > DAY_YEARS or dr > REV_REL:
        return out | {"verdict": "fail", "why": "a module's service life or revenue differs by more than the rule allows"}
    if lr_sum is not None and ref_sum is not None and ref_sum.exists():
        ra = json.loads(lr_sum.read_text(encoding="utf-8"))["responses"]
        rb = json.loads(ref_sum.read_text(encoding="utf-8"))["responses"]
        bad = [k for k in rb if isinstance(rb[k], (int, float)) and not _rel_ok(ra.get(k, float("nan")), rb[k], 1e-9)]
        if bad:
            return out | {"verdict": "fail", "why": f"fleet responses differ: {bad[:5]}"}
    return out | {"verdict": "within_tolerance"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LR.parent))
    ap.add_argument("--cancel-main", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    L = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))
    rows = {}
    for idx, j in enumerate(L["check"]):
        run = j["run_name"]
        res_f = root / "lr_out" / "results" / f"check_{idx:04d}_{run}.json"
        res = json.loads(res_f.read_text(encoding="utf-8")) if res_f.exists() else {}
        d = root / "lr_out" / j["out"]
        r = compare(d / f"fleet_{run}.csv", LR / "references" / f"fleet_{run}.csv", d / f"summary_{run}.json", LR / "references" / f"summary_{run}.json")
        if res.get("status") != "OK":
            r = r | {"verdict": "fail", "why": f"the fleet did not finish OK on Lawrencium: {res.get('status')} {res.get('error', '')}"}
        rows[run] = r | {"lawrencium_node": res.get("machine"), "wall_seconds": res.get("wall_seconds")}
    vs = [r["verdict"] for r in rows.values()]
    verdict = "byte_identical" if all(v == "byte_identical" for v in vs) else ("within_tolerance" if all(v != "fail" for v in vs) else "fail")
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "root": str(root), "verdict": verdict, "fleets": rows}
    (root / "lr_out").mkdir(exist_ok=True)
    (root / "lr_out" / f"ACCEPTANCE_{platform.node()}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1), flush=True)
    if verdict == "fail" and a.cancel_main:
        subprocess.run(["scancel", "--name", "sage_oe_main"], check=False)
    return 0 if verdict != "fail" else 7


if __name__ == "__main__":
    sys.exit(main())
