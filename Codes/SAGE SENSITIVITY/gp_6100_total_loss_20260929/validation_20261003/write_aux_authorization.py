"""Write AUX_AUTHORIZED.json for the auxiliary tail driver (aux_tail_driver.py).

Run only after Steve has typed his yes in the Asus chat. The words given with --words must be his, copied from that chat.
Refuses if the words are empty, if the self-test record does not pass for the exact driver file on disk, or if an
authorization already exists (it is written once and never overwritten).

Usage (from Codes):
  _env/dv/Scripts/python.exe "<this file>" --words "<Steve's words, verbatim>" --typed-at "YYYY-MM-DD HH:MM"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE / "aux_tail_driver.py"
SELFTEST = HERE / "AUX_SELFTEST.json"
FREEZE = HERE / "FREEZE.json"
OUT = HERE / "AUX_AUTHORIZED.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", required=True)
    ap.add_argument("--typed-at", required=True)
    a = ap.parse_args()
    if platform.node().upper() != "STEVE_ASUS":
        raise SystemExit("REFUSING: written on STEVE_ASUS only")
    if not a.words.strip():
        raise SystemExit("REFUSING: Steve's words are empty")
    if OUT.exists():
        raise SystemExit("REFUSING: AUX_AUTHORIZED.json already exists; it is written once")
    me = sha(DRIVER)
    st = json.loads(SELFTEST.read_text(encoding="utf-8")) if SELFTEST.exists() else {}
    if not st.get("passes") or st.get("this_file_sha256") != me:
        raise SystemExit("REFUSING: the self-test has not passed for the driver file on disk")
    rec = {
        "written": time.strftime("%Y-%m-%d %H:%M:%S"),
        "machine": platform.node(),
        "written_by": "Sage 27, the Asus execution lane",
        "steve_words_typed_in_the_asus_chat": a.words,
        "typed_at": a.typed_at,
        "what_it_authorizes": "one auxiliary driver, one worker, on the spare core of STEVE_ASUS: blocks F then S of the frozen validation design in reverse order, "
                              "through the frozen runner's own functions, stopping at the stop line (block E fully attempted, or block E2 entered by the main driver)",
        "blocks": ["F", "S"],
        "aux_driver_sha256": me,
        "aux_selftest_sha256": sha(SELFTEST),
        "freeze_sha256": sha(FREEZE),
    }
    OUT.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps({"written": str(OUT.name), "aux_driver_sha256": me[:16], "sha256": sha(OUT)[:16]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
