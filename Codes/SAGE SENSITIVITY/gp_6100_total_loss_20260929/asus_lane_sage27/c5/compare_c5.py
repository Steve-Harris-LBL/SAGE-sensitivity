# -*- coding: utf-8 -*-
"""Compare two result files of the reviewer's calculation c5 leaf by leaf (cross-machine check asked for in FROM-DELL17-822).
Sage 27 (Asus lane), STEVE_ASUS, 2026-10-03. Reads two JSON files, writes a small comparison beside this script.

  _env/dv/Scripts/python.exe ".../asus_lane_sage27/c5/compare_c5.py" <reference.json> <mine.json> <out.json>
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, x


def main() -> int:
    ref_p, mine_p, out_p = (Path(a) for a in sys.argv[1:4])
    ref = dict(leaves(json.loads(ref_p.read_text(encoding="utf-8"))))
    mine = dict(leaves(json.loads(mine_p.read_text(encoding="utf-8"))))
    only_ref, only_mine = sorted(set(ref) - set(mine)), sorted(set(mine) - set(ref))
    num, other, worst = 0, [], {"path": None, "rel": 0.0, "abs": 0.0}
    exact = 0
    for k in sorted(set(ref) & set(mine)):
        a, b = ref[k], mine[k]
        if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            if a != b:
                other.append({"path": k, "reference": a, "mine": b})
            continue
        num += 1
        if a == b or (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)):
            exact += 1
            continue
        d = abs(a - b)
        r = d / max(abs(a), abs(b), 1e-300)
        if r > worst["rel"]:
            worst = {"path": k, "rel": r, "abs": d, "reference": a, "mine": b}
    res = {"reference": str(ref_p), "mine": str(mine_p), "numeric_leaves_compared": num, "numerically_identical": exact, "largest_relative_difference": worst,
           "leaves_only_in_reference": only_ref[:20], "leaves_only_in_mine": only_mine[:20], "non_numeric_differences": other[:20],
           "n_only_in_reference": len(only_ref), "n_only_in_mine": len(only_mine), "n_non_numeric_differences": len(other)}
    out_p.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
