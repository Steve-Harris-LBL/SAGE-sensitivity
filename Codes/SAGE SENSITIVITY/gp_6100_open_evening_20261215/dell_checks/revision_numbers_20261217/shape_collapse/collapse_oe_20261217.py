# -*- coding: utf-8 -*-
"""Fleet-collapse scoring for the open-evening revision (DELL-17, 2026-12-17). Scoring only; no fleet is run.

The October scorers are
  asus_lane_sage27/checks_20261005_2300/score_item2.py       (cool, warm, mixed; P-FC-1 to P-FC-5; ITEM2_SCORED.json)
  asus_lane_sage27/cost_accuracy_20261005/score_candidate1.py (reference; CANDIDATE1_RESULT.json)
(the runners item2_fleet_collapse_settings.py and fleet_collapse_runner.py only run fleets). Each is copied once to
<stem>_oe_20261217.py in this folder by oe_common.make_dated_copy, with only these changes: the folder constant points at the October
folder (so a copy reads what the original read), the evolving fleets and the evolving screen table are read from the open-evening
package when OE_MODE=new, and every file the script writes goes to OE_OUT. score_candidate1's SCREEN constant (CODES/SAGE/SAGE SENSITIVITY,
the folder's old place, no longer on disk) is pointed at the screen's present place.

  --control : both copies with OE_MODE=control on the October fleets; every output must equal the stored October output
              (apart from written / machine).
  --new     : both copies with OE_MODE=new (static fleets as stored, evolving fleets from the rerun).
"""
import argparse, json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
import oe_common_20261217 as oc  # noqa: E402

LANE = oc.G / "asus_lane_sage27"
ITEM2, CAND1 = LANE / "checks_20261005_2300" / "score_item2.py", LANE / "cost_accuracy_20261005" / "score_candidate1.py"
SHA = {ITEM2: "225cb1233fb8daca781c9bc8b85688bc0ac226f3930a527ef709eee240974439", CAND1: "a5d1518795533a8ad0ab2d1cd6ab7cd3c3064e8b87a8e4b5ba905b4696536751"}
PY = oc.CODES / "_env" / "dv" / "Scripts" / "python.exe"
NEWV = ('(Path(os.environ["OE_PKG"]) / "collapse" / {st} / "runs_evolving") if (arm == "evolving" and os.environ["OE_MODE"] == "new") else ')


def copies() -> dict:
    lane = str(LANE).replace("\\", "/")
    r_item2 = [
        ("import hashlib\n", "import hashlib\nimport os\n"),
        ("HERE = Path(__file__).resolve().parent\n", f'HERE = Path(r"{lane}/checks_20261005_2300")\n'),
        ('    d = OUT / setting / f"runs_{arm}"\n', '    d = ' + NEWV.format(st="setting") + 'OUT / setting / f"runs_{arm}"\n'),
        ('            dell = SCREEN / f"runs_{arm}" / f"fleet_cal_{st}_{arm}_source_shape.csv"\n',
         '            dell = (Path(os.environ["OE_PKG"]) / "shape" / "runs_evolving" if (arm == "evolving" and os.environ["OE_MODE"] == "new") else SCREEN / f"runs_{arm}") / f"fleet_cal_{st}_{arm}_source_shape.csv"\n'),
        ('    (OUT / "ITEM2_SCORED.json").write_text(', '    (Path(os.environ["OE_OUT"]) / "ITEM2_SCORED.json").write_text('),
        ('    (HERE / "registry_rows_item2_20261006.json").write_text(', '    (Path(os.environ["OE_OUT"]) / "registry_rows_item2_20261006.json").write_text('),
        ('    (HERE / "ledger_row_item2_20261006.json").write_text(', '    (Path(os.environ["OE_OUT"]) / "ledger_row_item2_20261006.json").write_text('),
    ]
    scr = str(oc.OPS / "calendar_shape_20261003" / "v2").replace("\\", "/")
    r_cand = [
        ("import hashlib\n", "import hashlib\nimport os\n"),
        ("HERE = Path(__file__).resolve().parent\n", f'HERE = Path(r"{lane}/cost_accuracy_20261005")\n'),
        ('SCREEN = CODES / "SAGE" / "SAGE SENSITIVITY" / "_ops" / "calendar_shape_20261003" / "v2"\n', f'SCREEN = Path(r"{scr}")\n'),
        ('            p = HERE / f"runs_{arm}" / f"summary_{r}_{arm}.json"\n',
         '            RD = ' + NEWV.format(st='"reference"') + 'HERE / f"runs_{arm}"\n            p = RD / f"summary_{r}_{arm}.json"\n'),
        ('            fl = pd.read_csv(HERE / f"runs_{arm}" / f"fleet_{r}_{arm}.csv", float_precision="round_trip")\n',
         '            fl = pd.read_csv(RD / f"fleet_{r}_{arm}.csv", float_precision="round_trip")\n'),
        ('"fleet_table_sha256": sha(HERE / f"runs_{arm}" / f"fleet_{r}_{arm}.csv")', '"fleet_table_sha256": sha(RD / f"fleet_{r}_{arm}.csv")'),
        ('        dell = SCREEN / "runs_" + arm if False else SCREEN / f"runs_{arm}" / f"fleet_cal_reference_{arm}_source_shape.csv"\n',
         '        dell = (Path(os.environ["OE_PKG"]) / "shape" / "runs_evolving" if (arm == "evolving" and os.environ["OE_MODE"] == "new") else SCREEN / f"runs_{arm}") / f"fleet_cal_reference_{arm}_source_shape.csv"\n'),
        ('    (HERE / "CANDIDATE1_RESULT.json").write_text(', '    (Path(os.environ["OE_OUT"]) / "CANDIDATE1_RESULT.json").write_text('),
        ('    (HERE / "registry_rows_candidate1_20261005.json").write_text(', '    (Path(os.environ["OE_OUT"]) / "registry_rows_candidate1_20261005.json").write_text('),
    ]
    return {"item2": oc.make_dated_copy(ITEM2, r_item2, SHA[ITEM2], H), "cand1": oc.make_dated_copy(CAND1, r_cand, SHA[CAND1], H)}


def run(copy: Path, mode: str, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "OE_MODE": mode, "OE_OUT": str(out), "OE_PKG": str(oc.PKG), "PYTHONUTF8": "1"}
    p = subprocess.run([str(PY), str(copy)], env=env, capture_output=True, text=True, encoding="utf-8")
    (out / f"{copy.stem}.log").write_text(p.stdout + "\n--- stderr\n" + p.stderr, encoding="utf-8")
    return p.returncode


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True); g.add_argument("--control", action="store_true"); g.add_argument("--new", action="store_true"); a = ap.parse_args()
    c = copies()
    if a.new:
        out = H / "collapse_new"; rc = [run(c["item2"], "new", out), run(c["cand1"], "new", out)]; print("return codes", rc); return max(rc)
    out = H / "collapse_control"; rc = [run(c["item2"], "control", out), run(c["cand1"], "control", out)]
    skip = ("written", "machine")
    pairs = [(out / "ITEM2_SCORED.json", LANE / "checks_20261005_2300" / "item2_fleets" / "ITEM2_SCORED.json"),
             (out / "registry_rows_item2_20261006.json", LANE / "checks_20261005_2300" / "registry_rows_item2_20261006.json"),
             (out / "ledger_row_item2_20261006.json", LANE / "checks_20261005_2300" / "ledger_row_item2_20261006.json"),
             (out / "CANDIDATE1_RESULT.json", LANE / "cost_accuracy_20261005" / "CANDIDATE1_RESULT.json"),
             (out / "registry_rows_candidate1_20261005.json", LANE / "cost_accuracy_20261005" / "registry_rows_candidate1_20261005.json")]
    res = []
    for mine, stored in pairs:
        d = oc.differences(oc.js(mine), oc.js(stored), 0.0, skip=skip) if mine.exists() else ["output missing"]
        res.append({"script": oc.rel(ITEM2 if "item2" in mine.name.lower() else CAND1), "original_sha256": SHA[ITEM2 if "item2" in mine.name.lower() else CAND1],
                    "wrapper": oc.rel(c["item2"] if "item2" in mine.name.lower() else c["cand1"]), "october_inputs": "stored October collapse fleets (static and evolving) and screen tables",
                    "compared_against": [oc.rel(stored)], "output": oc.rel(mine), "values_compared": oc.count_leaves(oc.js(stored), skip), "mismatches": d[:30], "tolerance": "exact (written, machine removed)",
                    "passed": not d})
    oc.wjs(H / "CONTROL_collapse.json", {"return_codes": rc, "comparisons": res, "passed": all(r["passed"] for r in res) and not any(rc)})
    print(json.dumps([(r["compared_against"][0].split("/")[-1], r["passed"], r["mismatches"][:3]) for r in res], indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())
