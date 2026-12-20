# -*- coding: utf-8 -*-
"""Provenance check for the GP replacement bundle (PLAN.md Section 11): no cited registry row may trace to a Morris campaign.

Reads the rows this work registered (registry_rows_*.json in this folder, and optionally the registry union filtered by
writer note), and refuses if any row's computing_script or output_file lies under a folder whose name begins with morris_
or drift_screening_, or names a ticket-76 Morris arm. Exit code 1 on refusal, with the offending ids listed.

Run from Codes:
  _env\\dv\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\check_provenance.py"
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORBIDDEN = ("morris_", "drift_screening_", "morris5", "morris2", "morris3", "morris_elementary", "morris_run_level")


def offends(path: str) -> bool:
    p = path.replace("\\", "/").lower()
    return any(seg.startswith(FORBIDDEN) for seg in p.split("/")) or "morris_run_level_results" in p


def main() -> int:
    bad, n = [], 0
    for f in sorted(glob.glob(str(HERE / "registry_rows_*.json"))):
        rows = json.loads(Path(f).read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else [rows]
        for r in rows:
            n += 1
            for col in ("computing_script", "output_file", "source"):
                if offends(str(r.get(col, ""))):
                    bad.append((r.get("id"), col, r.get(col)))
    print(f"checked {n} rows in {len(glob.glob(str(HERE / 'registry_rows_*.json')))} files")
    if bad:
        print("REFUSING: rows tracing to a Morris campaign:")
        for b in bad:
            print("  ", b)
        return 1
    print("provenance OK: no cited row traces to a Morris campaign")
    return 0


if __name__ == "__main__":
    sys.exit(main())
