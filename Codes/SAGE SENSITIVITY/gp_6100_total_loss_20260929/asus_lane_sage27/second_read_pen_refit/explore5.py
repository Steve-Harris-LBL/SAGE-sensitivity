"""Read only: unchanged paragraphs without digits, the Table S7 cells in TABLE_CHANGES.json, the time span of each fit log, and the
full list of point ranks that differ for the evolving mean-revenue model."""
from __future__ import annotations

import json
import re
from pathlib import Path

import second_read_facts as srf
from unchanged_paragraphs import paragraphs

HERE = Path(__file__).resolve().parent
PEN = srf.PEN


def main() -> None:
    for label, text_file, item_files in (("MAIN", "text_main_refit_tables.txt", ("items_main.json",)), ("SI", "text_si_refit_tables.txt", ("items_si.json", "items_si_2.json"))):
        prefixes = [it["old_prefix"] for f in item_files for it in json.loads((PEN / f).read_text(encoding="utf-8"))]
        pars = paragraphs(PEN / text_file)
        print(f"##### {label}: unchanged paragraphs without a digit")
        for n, t in pars:
            if not any(t.startswith(p) for p in prefixes) and not re.search(r"\d", t) and len(t) > 60:
                print(f"[{n}] {t}\n")
    tc = json.loads((PEN / "TABLE_CHANGES.json").read_text(encoding="utf-8"))
    print("##### TABLE_CHANGES.json:", type(tc).__name__, list(tc)[:12] if isinstance(tc, dict) else len(tc))
    s = json.dumps(tc)
    i = s.find("S7")
    print("first S7 mention:", s[max(0, i - 300): i + 1800] if i >= 0 else "none")
    for col, arch in srf.ARCHIVE.items():
        lines = (arch / "fit.log").read_text(encoding="utf-8", errors="replace").splitlines()
        stamps = [m.group(0) for l in lines for m in [re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", l)] if m]
        print(f"##### fit.log {col}: {len(lines)} lines; first stamp {stamps[0] if stamps else None}; last stamp {stamps[-1] if stamps else None}")
        print("   first line:", lines[0][:200])
        print("   last line:", lines[-1][:200])
    c = json.loads((HERE / "SECOND_READ_TEXT_CLAIMS.json").read_text(encoding="utf-8"))["claims"]["point_ranks_that_differ_between_the_archives"]
    for k in ("evolving logR", "evolving logRPSY", "static logRPSY", "static p05"):
        print("##### ranks that differ,", k, json.dumps(c[k]))
    for arm in srf.ARMS:
        e = json.loads((srf.ARCHIVE["refit"] / f"effects_{arm}_rmst.json").read_text(encoding="utf-8"))
        print(f"##### effects {arm} rmst top-level keys:", list(e), "| population_mean", e["population_mean"])
        print("   duration record keys:", list(e["params"]["num_discharge_hours"]))
        for kk in ("contrast_0_to_0.5", "contrast_0_to_1", "contrast_0.5_to_1"):
            print("   ", kk, json.dumps(e["params"]["num_discharge_hours"][kk])[:220])


if __name__ == "__main__":
    main()
