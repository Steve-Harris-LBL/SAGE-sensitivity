# -*- coding: utf-8 -*-
"""Read-only: write the code cells of the calibrated 6,100 kWh bundle notebook to one text file, each line prefixed with its cell
index and line number, so that the handling of the random streams can be read and cited. Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

Run from Codes: _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/asus_lane_sage27/dump_notebook_cells.py"
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found above " + str(start))


CODES = find_root(HERE)
NB = CODES / "SAGE_production_6100kWh_total_loss_20260929" / "asus_run2" / "calibration" / "calibrated_baseline" / "SAGE.ipynb"


def main() -> int:
    raw = NB.read_bytes()
    nb = json.loads(raw.decode("utf-8"))
    out = HERE / "bundle_notebook_cells.txt"
    lines = [f"# {NB.relative_to(CODES).as_posix()} sha256 {hashlib.sha256(raw).hexdigest()}"]
    for i, c in enumerate(nb["cells"]):
        if c.get("cell_type") != "code":
            continue
        src = "".join(c["source"]).split("\n")
        lines.append(f"# ===== cell {i} ({len(src)} lines) =====")
        lines += [f"c{i:02d}:{k + 1:04d}: {ln}" for k, ln in enumerate(src)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out.relative_to(CODES).as_posix()}: {len(lines)} lines; notebook sha256 {hashlib.sha256(raw).hexdigest()[:16]}; cells {len(nb['cells'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
