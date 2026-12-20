"""Second read (Sage 27, STEVE_ASUS, 2026-10-05) of DELL-17's filled validation sentences (_ops/pen_refit_20261004/VALIDATION_TEXT.json)
against the frozen scorer's output and the condensed report. Read only. A transcription check: the score is this machine's own, so this
shows that the numbers carried into the sentences are the score's numbers, not that the score is right.

Compares the 20 rows field by field, the counts, and the hashes DELL-17 recorded; then checks that every number printed in each row's
sentence is one of that row's values at the printed precision, and writes all the text out for a reader.
Writes SECOND_READ_VALIDATION_TEXT.json and validation_text_for_reading.txt beside this file.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMP = HERE.parents[1]
SENS = CAMP.parent
PEN = SENS / "_ops" / "pen_refit_20261004"
REPORT = HERE / "VALIDATION_REPORT_20261005_155301.json"
SCORE = CAMP / "validation_20261003" / "VALIDATION_SCORE_20261005_155255.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sig(x: float, n: int) -> str:
    return f"{x:.{n}g}"


def printed_forms(x: float) -> set[str]:
    """Ways a value may be printed at two to four significant figures, with and without trailing zeros."""
    out = set()
    for n in (2, 3, 4):
        s = f"{float(sig(x, n)):.10f}".rstrip("0").rstrip(".")
        out.add(s)
        e = len(s.split(".")[1]) if "." in s else 0
        for extra in (1, 2):
            out.add(f"{float(s):.{e + extra}f}")
    return out


def main() -> int:
    vt = json.loads((PEN / "VALIDATION_TEXT.json").read_text(encoding="utf-8"))
    rep = json.loads(REPORT.read_text(encoding="utf-8"))
    prim = rep["primary_emulator"]
    mine = {(c["arm"], c["coordinate"]): c for c in rep["primary_comparisons"]["rows"]}
    diffs, checked, sentence_notes = [], 0, []
    for r in vt["rows"]:
        c = mine[(r["arm"], r["coordinate"])]
        e = c["emulators"][prim]
        # the first version of this check compared DELL-17's locations with the count of star locations (6) and its statistic label with this
        # report's wording; the statistic compared is over the locations that have three environments, and the two labels name the same thing
        multi = e["statistic_compared"] == "three environments"
        want = {"reading": e["reading_used"], "S": c["simulator_statistic_compared"], "posterior_mean": e["posterior_mean"], "L": e["p05"], "U": e["p95"],
                "statistic": "replicate-averaged" if multi else "one environment", "locations": c["locations_with_three_environments"] if multi else c["locations"],
                "fleet_replicates": bool(c["fleet_replicates_at_those_locations"])}
        for k, w in want.items():
            checked += 1
            got = r[k]
            if k == "statistic":
                ok = str(got).replace("_", " ").replace("-", " ").lower().startswith(str(w).replace("-", " ").split(" ")[0])
            elif isinstance(w, float):
                ok = abs(float(got) - w) <= 1e-12 * max(abs(w), 1.0)
            else:
                ok = got == w
            if not ok:
                diffs.append({"row": [r["arm"], r["coordinate"]], "field": k, "dell": got, "report": w})
        # numbers printed in the sentence against this row's own values
        nums = re.findall(r"(?<![\w.])\d+\.\d+|(?<![\w.])\d+(?![\w.])", r["sentence"])
        allowed = set()
        for v in (want["S"], want["posterior_mean"], want["L"], want["U"]):
            allowed |= printed_forms(v)
        allowed |= {str(want["locations"]), "90", "95", "20", "25", "2", "3", "4", "5", "6", "10", "0.01", "0.05", "1"}
        odd = [n for n in nums if n not in allowed]
        if odd:
            sentence_notes.append({"row": [r["arm"], r["coordinate"]], "numbers_in_the_sentence_not_among_this_rows_values": odd})
    counts_report = {k: rep["primary_comparisons"]["readings"].get(k, 0) for k in vt["counts"]}
    res = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "by": "Sage 27, the Asus execution lane", "dell_file_sha256": sha(PEN / "VALIDATION_TEXT.json"),
           "hashes_dell_recorded": vt["sources"], "report_sha256_here": sha(REPORT), "score_sha256_here": sha(SCORE),
           "hashes_agree": {"report": vt["sources"].get("report_sha256") == sha(REPORT), "score": vt["sources"].get("score_sha256") == sha(SCORE)},
           "row_fields_checked": checked, "row_field_differences": diffs, "counts_dell": vt["counts"], "counts_report": counts_report, "counts_agree": vt["counts"] == counts_report,
           "sentence_numbers_to_read": sentence_notes}
    (HERE / "SECOND_READ_VALIDATION_TEXT.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    out = []
    for r in vt["rows"]:
        out.append(f"[{r['arm']} {r['coordinate']}] reading {r['reading']}; S {r['S']:.6g}; mean {r['posterior_mean']:.6g}; L {r['L']:.6g}; U {r['U']:.6g}; {r['statistic']}; locations {r['locations']}\n  {r['sentence']}\n")
    for k in ("accounting", "directional", "sweeps", "sweep_emulator", "sweep_coverage", "plateau", "noise"):
        out.append(f"[{k}] {vt[k]}\n")
    for i, p in enumerate(vt["predictions"]):
        out.append(f"[prediction {i + 1}] {p}\n")
    out.append("[environment_variance_rmst] " + json.dumps(vt["environment_variance_rmst"]) + "\n")
    (HERE / "validation_text_for_reading.txt").write_text("\n".join(out), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("hashes_dell_recorded",)}, indent=1, default=str)[:3500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
