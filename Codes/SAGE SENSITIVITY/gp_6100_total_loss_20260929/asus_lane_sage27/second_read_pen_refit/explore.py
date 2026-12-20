"""Explore DELL-17's TEXT_FACTS.json and the Asus refit records, read only, to plan the second read."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

CODES = Path(__file__).resolve().parents[5]
PEN = CODES / "SAGE" / "SAGE SENSITIVITY" / "_ops" / "pen_refit_20261004"
LANE = Path(__file__).resolve().parents[1]
REFIT = CODES / "SAGE" / "SAGE SENSITIVITY" / "gp_6100_total_loss_20260929" / "fits" / "first_block_refit_tight_20261003_171442"


def shape(v: object, depth: int = 0) -> str:
    if isinstance(v, dict):
        ks = list(v)
        return "{" + ", ".join(f"{k}: {shape(v[k], depth + 1)}" for k in ks[:6]) + (", ..." if len(ks) > 6 else "") + "}" if depth < 2 else f"dict[{len(ks)}]"
    if isinstance(v, list):
        return f"list[{len(v)}]" + (f" of {type(v[0]).__name__}" if v else "")
    return type(v).__name__


def main() -> None:
    tf = json.loads((PEN / "TEXT_FACTS.json").read_text(encoding="utf-8"))
    facts = tf["facts"]
    print("TEXT_FACTS top keys:", list(tf))
    print("facts:", len(facts))
    stems = Counter()
    tails = Counter()
    for k in facts:
        parts = k.split(" ")
        stems[parts[0]] += 1
        tails[" ".join(parts[1:])] += 1
    print("stems:", dict(stems))
    print("tails:", dict(tails))
    for stem in stems:
        k = next(x for x in facts if x.split(" ")[0] == stem)
        v = facts[k]
        print(f"  {k!r}: {shape(v)}  refit sample: {str(v.get('refit') if isinstance(v, dict) else v)[:160]}")
    print()
    sc = LANE / "refit_score_first_block_refit_tight_20261003_171442.json"
    s = json.loads(sc.read_text(encoding="utf-8"))
    print("Asus refit score top keys:", list(s))
    for k, v in s.items():
        print(f"  {k}: {shape(v)}")
    print()
    print("refit archive files:")
    for p in sorted(REFIT.iterdir()):
        print("  ", p.name, p.stat().st_size if p.is_file() else "<dir>")


if __name__ == "__main__":
    main()
