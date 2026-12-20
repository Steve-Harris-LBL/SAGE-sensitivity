# -*- coding: utf-8 -*-
"""Stage 2e (ticket 86, optional evidence for C04): where does the last-digit difference enter the vintage chain?

The replay check (stage 2d) finds every static coordinate reproduced at the live pair with identical module lifetimes and
revenue and final SOH differing in the last binary digits. This script replays ONE hot-corner coordinate with the static
driver's own run_sage but with the notebook cells read from an intermediate vintage on disk, so that the archived run
(50B9B818), the intermediate and the live-pair replay can be compared: identity with the archive places the rounding
change in the guard-only patch (288E9C03 -> F15D9854); identity with the live replay places it earlier (the per-hour
temperature guard or the hourly-records change), which the baseline proofs could not see. Static price model, same
seeds, hourly_records_kept 0, surrogate environment. Writes into vintage_locate/<vintage16>/.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe -u "SAGE sensitivity\\gp_replacement_20260923\\stage2e_locate_difference.py" --notebook manuscript_checks_20260922/guard_effect/SAGE.before_guards.ipynb
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
SENS = HERE.parent
CODES = SENS.parent
CAMP = SENS / "gp_static_v5box_coset2_infogain_20260911"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--notebook", required=True); ap.add_argument("--coordinate", default=None); a = ap.parse_args()
    nb = (CODES / a.notebook).resolve()
    v16 = sha256(nb)[:16]
    sys.path.insert(0, str(CAMP)); sys.path.insert(0, str(CODES))
    spec = importlib.util.spec_from_file_location("gp_static_v5box_coset2", CAMP / "gp_static_v5box_coset2.py")
    d = importlib.util.module_from_spec(spec); sys.modules["gp_static_v5box_coset2"] = d; spec.loader.exec_module(d)
    assert d.PRICE_MODEL == "legacy"
    d.BASE_PARAMS["hourly_records_kept"] = 0
    cells = d.extract_notebook_cells(nb)
    d.verify_cells(cells)
    d.ALL_CELLS = cells              # run_sage reads the module global at call time
    sel = pd.read_csv(HERE / "static_replay_selection.csv")
    rec = sel.iloc[0] if a.coordinate is None else sel[sel.run_name == a.coordinate].iloc[0]
    order = list(d.GP_PARAMS)
    src = pd.concat([pd.read_csv(CAMP / "gp_surrogate_data_v5box.csv"), pd.read_csv(CAMP / "gp_validation_data_v5box.csv")], ignore_index=True)
    row = src[src.run_name == rec["run_name"]].iloc[0]
    phys = np.asarray([float(row[p]) for p in order], float)
    out = HERE / "vintage_locate" / v16; out.mkdir(parents=True, exist_ok=True)
    rn = "locate_" + rec["run_name"]
    print(time.strftime("%H:%M:%S") + f" replaying {rec['run_name']} at notebook {v16} ({nb.name}), static price model, one worker", flush=True)
    t0 = time.time()
    if not (out / f"params_{rn}.json").exists():
        d.run_sage(phys, rn, int(row["random_seed"]), int(row["fleet_seed"]), out)
    arch = pd.read_csv(CAMP / "runs_v5box" / f"fleet_{rec['run_name']}.csv")
    live = pd.read_csv(HERE / "static_replay_check" / f"fleet_replay_{rec['run_name']}.csv")
    new = pd.read_csv(out / f"fleet_{rn}.csv")
    res = {"coordinate": rec["run_name"], "notebook": str(nb), "notebook_sha256_16": v16, "seconds": round(time.time() - t0, 1),
           "vs_archive_50B9B818": {c: float(np.max(np.abs(arch[c].to_numpy(float) - new[c].to_numpy(float)))) for c in ("lifespan_years", "revenue", "final_soh")},
           "vs_live_replay_F15D9854": {c: float(np.max(np.abs(live[c].to_numpy(float) - new[c].to_numpy(float)))) for c in ("lifespan_years", "revenue", "final_soh")},
           "byte_identical_to_archive": sha256(CAMP / "runs_v5box" / f"fleet_{rec['run_name']}.csv") == sha256(out / f"fleet_{rn}.csv"),
           "byte_identical_to_live_replay": sha256(HERE / "static_replay_check" / f"fleet_replay_{rec['run_name']}.csv") == sha256(out / f"fleet_{rn}.csv")}
    (out / "locate_result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("RESULT", json.dumps(res), flush=True)
    with open(HERE / "STATUS.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d %H:%M')} STEVE_ASUS: stage 2e locate: {rec['run_name']} at notebook {v16}: byte-identical to archive {res['byte_identical_to_archive']}, to live replay {res['byte_identical_to_live_replay']}; max diffs vs archive {res['vs_archive_50B9B818']}, vs live {res['vs_live_replay_F15D9854']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
