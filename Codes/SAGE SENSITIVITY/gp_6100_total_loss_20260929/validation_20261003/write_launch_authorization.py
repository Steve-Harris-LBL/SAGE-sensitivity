# -*- coding: utf-8 -*-
"""Write LAUNCH_AUTHORIZED.json, and only when every condition of the launch holds on this machine. Sage 27 (Asus lane), STEVE_ASUS,
2026-10-03. It launches nothing; the runner reads the file it writes.

Steve's words, typed in the Asus chat (session Sage 27) on 2026-10-03 at about 18:54: "Yes, run the freeze amendment, and yes, launch
as the DELL reviewer specified in the relay." The DELL reviewer specified, in FROM-DELL17-825 and 827: blocks R, C, D, A, B, E, E2, S
and F, with G if its rule calls for it, once (1) the refit has landed, (2) the stream check over ten inputs has passed, (3) the
reviewer's three additions are in the scoring code and block F is in a supplement, (4) the freeze is amended to cover the scoring code,
the supplements and the runner, (5) the reviewer has posted that it has read the final scoring code and the stream-check result.

This script checks each of the five from files and REFUSES if one fails:
  1  fits/<refit>/SUMMARY.json exists and the scorer's emulator known-answer control has passed on the refit (--refit-control FILE, the
     JSON the control wrote);
  2  STREAM_CHECK.json passes, for this design and this runner, with all ten inputs tested directly;
  3  the scoring code defines emulator_control and VALIDATION_SUPPLEMENT_2.json holds block F;
  4  FREEZE.json names the scoring code, both supplements and the runner, and every frozen file matches it;
  5  the relay entry named by --reviewer-read exists in _relay/from-dell17.md and names both the scoring code's hash prefix and the
     stream check (the entry's id is recorded; a person can read it).

Run from Codes:
  _env/dv/Scripts/python.exe ".../validation_20261003/write_launch_authorization.py" --reviewer-read-code FROM-DELL17-832 --reviewer-read-stream FROM-DELL17-NNN --refit-control <file>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
BLOCKS = ["R", "C", "D", "A", "B", "E", "E2", "S", "F", "G"]
STEVE = "Yes, run the freeze amendment, and yes, launch as the DELL reviewer specified in the relay."
TEN = {"container_baseline", "num_discharge_hours", "vertical_temp_gradient_C", "calendar_loss_scale", "cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope",
       "sigma_manufacturing_quality", "degradation_price_ratio", "eta_bol"}


def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise RuntimeError("repository root not found")


CODES = find_root(HERE)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def relay_entry(entry_id: str) -> str:
    text = (CODES / "_relay" / "from-dell17.md").read_text(encoding="utf-8")
    m = re.search(r"^## " + re.escape(entry_id) + r" \|.*?(?=^## FROM-DELL17-|\Z)", text, flags=re.S | re.M)
    if not m:
        raise SystemExit(f"REFUSING: {entry_id} is not in _relay/from-dell17.md on this machine")
    return m.group(0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer-read-code", required=True)
    ap.add_argument("--reviewer-read-stream", required=True)
    ap.add_argument("--refit-control", required=True)
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: runs on STEVE_ASUS")
    fz = json.loads((HERE / "FREEZE.json").read_text(encoding="utf-8"))
    cond: dict = {}
    refits = sorted(p for p in (CAMPAIGN / "fits").glob("first_block_refit_tight_*") if (p / "SUMMARY.json").exists())
    ctrl = json.loads(Path(a.refit_control).read_text(encoding="utf-8")) if Path(a.refit_control).exists() else {}
    ctrl = ctrl.get("emulator_known_answer_control", ctrl)       # SYNTHETIC_TEST.json carries the control under this key
    cond["1_refit_landed_and_its_models_pass_the_emulator_control"] = bool(refits) and bool(ctrl.get("passes")) and any(k.startswith(refits[-1].name + ":") for k in ctrl.get("models", {})) and \
        sum(1 for k in ctrl.get("models", {}) if k.startswith(refits[-1].name + ":")) == 12
    sc = json.loads((HERE / "STREAM_CHECK.json").read_text(encoding="utf-8")) if (HERE / "STREAM_CHECK.json").exists() else {}
    cond["2_stream_check_passed_for_this_design_and_runner_over_ten_inputs"] = (bool(sc.get("passes")) and sc.get("design_sha256") == sha(HERE / "VALIDATION_DESIGN.json")
                                                                              and sc.get("runner_sha256") == sha(HERE / "validation_runner.py") and set(sc.get("inputs_tested_directly", [])) == TEN)
    s2 = json.loads((HERE / "VALIDATION_SUPPLEMENT_2.json").read_text(encoding="utf-8"))
    cond["3_additions_in_the_scoring_code_and_block_F_in_a_supplement"] = ("def emulator_control(" in (HERE / "score_validation.py").read_text(encoding="utf-8")
                                                                         and s2["status"] == "FROZEN" and all(r["block"] == "F" for r in s2["runs"]) and len(s2["runs"]) == 24)
    need = ["score_validation.py", "VALIDATION_SUPPLEMENT_1.json", "VALIDATION_SUPPLEMENT_2.json", "validation_runner.py", "VALIDATION_PROTOCOL.md", "VALIDATION_DESIGN.json"]
    cond["4_freeze_covers_them_and_every_frozen_file_matches"] = all(n in fz["sha256"] for n in need) and all(sha(HERE / n) == h for n, h in fz["sha256"].items())
    code_entry, stream_entry = relay_entry(a.reviewer_read_code), relay_entry(a.reviewer_read_stream)
    cond["5_reviewer_read_posted_for_the_scoring_code_and_the_stream_check"] = (sha(HERE / "score_validation.py")[:8] in code_entry and "STREAM" in stream_entry.upper()
                                                                               and sha(HERE / "STREAM_CHECK.json")[:8] in stream_entry if (HERE / "STREAM_CHECK.json").exists() else False)
    print(json.dumps(cond, indent=1))
    if not all(cond.values()):
        raise SystemExit("REFUSING: a launch condition does not hold; LAUNCH_AUTHORIZED.json is not written")
    out = {"steve_words_typed_in_the_asus_chat": STEVE, "typed": "2026-10-03 about 18:54, session Sage 27 on STEVE_ASUS",
           "what_the_dell_reviewer_specified": "FROM-DELL17-825 and 827: blocks R, C, D, A, B, E, E2, S and F, with G if its rule calls for it, under five conditions",
           "blocks": BLOCKS, "block_G": "contingent: only the pairs named with --only after block D is scored", "freeze_sha256": sha(HERE / "FREEZE.json"),
           "scorer_sha256": sha(HERE / "score_validation.py"), "stream_check_sha256": sha(HERE / "STREAM_CHECK.json"), "refit_archive": refits[-1].name,
           "conditions_checked_from_files": cond, "reviewer_read_of_the_scoring_code": a.reviewer_read_code, "reviewer_read_of_the_stream_check": a.reviewer_read_stream,
           "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "by": "Sage 27 (Asus lane)"}
    (HERE / "LAUNCH_AUTHORIZED.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("LAUNCH_AUTHORIZED.json written; sha256 " + sha(HERE / "LAUNCH_AUTHORIZED.json")[:16])
    return 0


if __name__ == "__main__":
    sys.exit(main())
