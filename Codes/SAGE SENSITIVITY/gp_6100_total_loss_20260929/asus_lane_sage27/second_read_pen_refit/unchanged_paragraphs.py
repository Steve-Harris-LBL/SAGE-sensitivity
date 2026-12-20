"""Second read, part 4 (Sage 27, STEVE_ASUS). Read only.

Lists the paragraphs of the companion and its SI that the refit rewrite left UNCHANGED and that contain a number, so that a reader can ask
of each one whether it quotes an emulator result that the strict refit changed. A replaced paragraph is one whose start matches an item's
old_prefix in DELL-17's items_main.json, items_si.json or items_si_2.json.

Writes unchanged_paragraphs_with_numbers.txt beside this file.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import second_read_facts as srf

HERE = Path(__file__).resolve().parent
PEN = srf.PEN


def paragraphs(p: Path) -> list[tuple[str, str]]:
    out = []
    for block in p.read_text(encoding="utf-8").split("\n\n"):
        block = block.strip()
        m = re.match(r"\[(\d+)\]\s*(.*)", block, flags=re.S)
        if m and m.group(2).strip():
            out.append((m.group(1), m.group(2).strip()))
    return out


def main() -> int:
    lines = []
    for label, text_file, item_files in (("MAIN", "text_main_refit_tables.txt", ("items_main.json",)), ("SI", "text_si_refit_tables.txt", ("items_si.json", "items_si_2.json"))):
        items = [it for f in item_files for it in json.loads((PEN / f).read_text(encoding="utf-8"))]
        prefixes = [it["old_prefix"] for it in items]
        pars = paragraphs(PEN / text_file)
        matched = {pf: [n for n, t in pars if t.startswith(pf)] for pf in prefixes}
        replaced = {n for v in matched.values() for n in v}
        unmatched_prefixes = [pf for pf, v in matched.items() if len(v) != 1]
        kept = [(n, t) for n, t in pars if n not in replaced and re.search(r"\d", t)]
        lines.append(f"########## {label}: {len(pars)} paragraphs, {len(replaced)} replaced by {len(items)} items, {len(kept)} unchanged paragraphs contain a digit")
        lines.append(f"item prefixes that do not match exactly one paragraph: {unmatched_prefixes}")
        for n, t in kept:
            lines.append(f"[{n}] {t}")
            lines.append("")
    (HERE / "unchanged_paragraphs_with_numbers.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(l for l in lines if l.startswith(("#####", "item prefixes"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
