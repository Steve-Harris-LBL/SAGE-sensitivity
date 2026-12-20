"""Append the record of the auxiliary tail driver's launch to AMENDMENTS.md, STATUS.md and the Asus handoff (append only)."""
from __future__ import annotations

from pathlib import Path

CAMP = Path(__file__).resolve().parents[1]
VAL = CAMP / "validation_20261003"

AMEND = """
- 2026-10-04 10:27 STEVE_ASUS (Sage 27). A SECOND DRIVER NOW RUNS THE TAIL OF THE SAME FROZEN DESIGN ON THE EIGHTH THREAD. Nothing frozen
  changed: `FREEZE.json` c1ecda35... verifies and the design, the runner, the scoring code and the predictions are as launched. What was
  added is a launcher outside the freeze, `aux_tail_driver.py` (version 2, sha256 ba47bffbcc27a9d2129f8969b96931459c69a4bc26543f71e350d6bb1b2ea14e),
  which imports the frozen `validation_runner` and calls its `verify_freeze`, `all_runs`, `make_task` and `one_v` unchanged, so each fleet
  is built and run exactly as the main driver would build and run it (same name, coordinates, seeds, folder, label, purpose). It takes
  block F and then block S in reverse design order with one worker, never starts a run whose summary, failure record or run folder exists,
  and starts nothing more once every fleet of block E has a summary or a failure record or any run of block E2 has a folder or a record.
  The main driver skips a run whose summary exists, so it passes over what this driver finished. Why: to bring the end of the run forward
  by about four hours, at the cost of the spare core and some added heat. Reviewed by the DELL-17 reviewer (FROM-DELL17-854 found that
  version 1's stop line counted summaries only; version 2 fixes it; FROM-DELL17-855 reads version 2 line by line with no objection).
  Self-test passed for this exact file at 09:15:59 (`AUX_SELFTEST.json`: one five-module TEST fleet through `vr.one_v` into `aux_test_090853/`,
  an existing folder not started, the real finished block C stopping it, five made-up stop-line cases). AUTHORIZED BY STEVE in the Asus chat
  at about 10:23: "Yes, start the second driver for the last two blocks." and then "I want the 4 hours" (`AUX_AUTHORIZED.json`, sha256
  ad0089f74d20637a..., written by `write_aux_authorization.py`). LAUNCHED 10:24:39 by nohup from Git Bash with the dv interpreter:
  `aux_tail_driver.py --run`, log `aux_tail.log`. Process table at 10:24:50: nohup 22976, python 27524, driver 20408 (`AUX_LOCK.json`), one
  worker 28380; the main driver 9776 alive with seven workers. First fleet: `evolving_F_L4_fleet2_sigma_manufacturing_quality_plus`. Its log
  prints run names, status, seconds and execution checks and never a response. No validation response had been read by anyone at launch.
"""

STATUS = ("- 2026-10-04 10:27 (Sage 27) SECOND DRIVER LAUNCHED 10:24:39 on Steve's yes typed in the Asus chat (\"Yes, start the second driver for "
          "the last two blocks.\"; AUX_AUTHORIZED.json ad0089f7): aux_tail_driver.py ba47bffb --run, nohup 22976 -> python 27524 -> driver 20408 "
          "(AUX_LOCK.json) -> one worker; blocks F then S in reverse order; log validation_20261003/aux_tail.log. Main driver 9776 alive with seven "
          "workers; 179 of 710 done at 10:04, 0 failed. Expected end with both drivers: Monday 2026-10-05 about 21:30 to 22:00 (projection).\n")

HANDOFF = """
## Added 2026-10-04 10:27: a second driver runs blocks F and S

- Launched 10:24:39 on Steve's yes typed in the Asus chat. `validation_20261003/aux_tail_driver.py --run` (sha256 ba47bffb...), nohup 22976,
  python 27524, driver 20408 (`AUX_LOCK.json`), one worker. Log `validation_20261003/aux_tail.log` (run names, status, seconds; no responses,
  so it may be read). Record in `validation_20261003/AMENDMENTS.md`, last entry.
- It stops by itself when block E is fully attempted or the main driver enters block E2, and writes "AUX TAIL DRIVER ENDED". The main driver
  then skips every F and S run that has a summary and runs the rest.
- If the machine restarts: restart the MAIN driver first with the resume command above. Restart the second driver only if block E is not yet
  fully attempted and block E2 is not entered (`aux_tail_driver.py --plan` prints the stop line), with the same nohup command; it needs no new
  authorization while its file hash is unchanged. A run folder left without a summary by a killed driver is NOT rerun by either driver (the
  second driver refuses an existing folder; the main driver's attempt records a failure): list such folders with `--plan`, and move a
  leftover folder aside by hand only after checking in the process table that no driver or worker is alive on it.
- Do not edit `aux_tail_driver.py`: `--run` refuses unless the self-test record and the authorization both carry the file's hash.
"""


def main() -> int:
    with (VAL / "AMENDMENTS.md").open("a", encoding="utf-8") as f:
        f.write(AMEND)
    with (CAMP / "STATUS.md").open("a", encoding="utf-8") as f:
        f.write(STATUS)
    with (CAMP / "HANDOFF_asus_lane_20261003_2030.md").open("a", encoding="utf-8") as f:
        f.write(HANDOFF)
    print("appended to AMENDMENTS.md, STATUS.md, HANDOFF")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
