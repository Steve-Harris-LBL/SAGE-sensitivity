"""Print the structure of the refit archive's own records, read only, to plan the second read."""
from __future__ import annotations

import json
from pathlib import Path

CODES = Path(__file__).resolve().parents[5]
LANE = Path(__file__).resolve().parents[1]
REFIT = CODES / "SAGE" / "SAGE SENSITIVITY" / "gp_6100_total_loss_20260929" / "fits" / "first_block_refit_tight_20261003_171442"


def show(v: object, name: str, depth: int = 0, maxdepth: int = 3) -> None:
    pad = "  " * depth
    if isinstance(v, dict):
        print(f"{pad}{name}: dict[{len(v)}]")
        if depth < maxdepth:
            for i, (k, x) in enumerate(v.items()):
                if i >= 14:
                    print(f"{pad}  ... {len(v) - 14} more")
                    break
                show(x, str(k), depth + 1, maxdepth)
    elif isinstance(v, list):
        head = v[:3]
        print(f"{pad}{name}: list[{len(v)}] {str(head)[:150]}")
    else:
        print(f"{pad}{name}: {str(v)[:150]}")


def main() -> None:
    for f in ("fit_static_rmst_final.json", "fit_static_rmst_cv0.json", "effects_static_rmst.json", "ranks_marcus_static_rmst.json"):
        d = json.loads((REFIT / f).read_text(encoding="utf-8"))
        print("=====", f)
        show(d, "root", 0, 3 if f.startswith("fit_") else 3)
    s = json.loads((REFIT / "SUMMARY.json").read_text(encoding="utf-8"))
    print("===== SUMMARY.json")
    show(s, "root", 0, 2)
    print("===== models dir:", [p.name for p in sorted((REFIT / "models").iterdir())][:8])
    print("===== lane c5 folder:")
    for p in sorted((LANE / "c5").rglob("*")):
        if p.is_file():
            print("  ", p.relative_to(LANE), p.stat().st_size)
    print("===== lane reviewer_tools_refit folder:")
    for p in sorted((LANE / "reviewer_tools_refit").rglob("*")):
        if p.is_file():
            print("  ", p.relative_to(LANE), p.stat().st_size)


if __name__ == "__main__":
    main()
