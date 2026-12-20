"""Print DELL-17's 41 registry rows and the structure of its text items, read only."""
from __future__ import annotations

import json
from pathlib import Path

CODES = Path(__file__).resolve().parents[5]
PEN = CODES / "SAGE" / "SAGE SENSITIVITY" / "_ops" / "pen_refit_20261004"


def main() -> None:
    rows = json.loads((PEN / "registry_rows_pen_refit_20261004.json").read_text(encoding="utf-8"))
    print("registry rows:", len(rows), "keys:", list(rows[0]))
    for r in rows:
        print(f"  {r['id']} | {r['value']} | {r['units']} | {r['definition'][:150]} | {r['operating_condition'][:90]}")
    for f in ("items_main.json", "items_si.json", "items_si_2.json"):
        d = json.loads((PEN / f).read_text(encoding="utf-8"))
        print("=====", f, type(d).__name__, len(d))
        first = d[0] if isinstance(d, list) else d
        if isinstance(first, dict):
            print("  keys:", list(first))
            print("  first:", json.dumps(first, ensure_ascii=False)[:900])


if __name__ == "__main__":
    main()
