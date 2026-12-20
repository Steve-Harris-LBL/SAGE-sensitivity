# -*- coding: utf-8 -*-
"""Freeze the validation protocol, design, builder and runner by hash (FREEZE.json). Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03.

A first call writes FREEZE.json. A later call with --amend REASON, allowed ONLY when the protocol text and the design are unchanged,
re-hashes the runner or builder after a recorded correction and keeps the earlier freeze in the file's history. Without --amend a
second call only verifies and reports.

Run from Codes: _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/validation_20261003/freeze_validation.py"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("VALIDATION_PROTOCOL.md", "VALIDATION_DESIGN.json", "validation_design.csv", "build_validation_design.py", "validation_runner.py",
         "score_validation.py", "VALIDATION_SUPPLEMENT_1.json", "build_validation_supplement.py",
         "VALIDATION_SUPPLEMENT_2.json", "build_validation_supplement_2.py",                             # the last five added by amendment, 2026-10-03
         "MANUSCRIPT_OUTCOME_SENTENCES_v2.md", "PRIMARY_COMPARISON_SENTENCES_v2.json", "OUTCOME_SENTENCES_MANIFEST_v2.json")   # the pen-holder's (DELL-17), FROM-DELL17-829
IMMUTABLE = ("VALIDATION_PROTOCOL.md", "VALIDATION_DESIGN.json", "validation_design.csv")          # and, once in the freeze, the supplement (see below)
FREEZE = HERE / "FREEZE.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--amend", default="")
    a = ap.parse_args()
    now = {n: sha(HERE / n) for n in FILES}
    if not FREEZE.exists():
        d = json.loads((HERE / "VALIDATION_DESIGN.json").read_text(encoding="utf-8"))
        if d["status"] != "FROZEN" or not d["gates"]["passes"]:
            raise SystemExit("REFUSING: the design is not frozen or a gate failed")
        fz = {"status": "FROZEN, NOT LAUNCHED", "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27 (Asus lane)",
              "sha256": now, "runs_core": d["runs_core"], "runs_optional_E": d["runs_optional_E"],
              "statement": "no validation fleet had been run and no emulator prediction at any validation setting had been computed or read by this session when this was written",
              "history": []}
        FREEZE.write_text(json.dumps(fz, indent=1), encoding="utf-8")
        print(json.dumps(fz, indent=1))
        print("FREEZE.json sha256 " + sha(FREEZE))
        return 0
    fz = json.loads(FREEZE.read_text(encoding="utf-8"))
    changed = [n for n in FILES if now[n] != fz["sha256"].get(n)]
    if not changed:
        print("freeze verified: every file matches; FREEZE.json sha256 " + sha(FREEZE))
        return 0
    if not a.amend:
        raise SystemExit(f"REFUSING: changed since the freeze: {changed}; an amendment needs --amend with its reason")
    locked = [n for n in changed if n in IMMUTABLE or (n.startswith("VALIDATION_SUPPLEMENT_") and n in fz["sha256"])]
    if locked:
        raise SystemExit(f"REFUSING: the protocol text, the design and a frozen supplement cannot be amended: {locked}")
    fz["history"].append({"written": fz["written"], "sha256": dict(fz["sha256"]), "superseded": time.strftime("%Y-%m-%d %H:%M:%S"), "changed": changed, "reason": a.amend})
    fz["sha256"] = now
    fz["written"] = time.strftime("%Y-%m-%d %H:%M:%S")
    FREEZE.write_text(json.dumps(fz, indent=1), encoding="utf-8")
    print(f"freeze amended for {changed}: {a.amend}; FREEZE.json sha256 " + sha(FREEZE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
