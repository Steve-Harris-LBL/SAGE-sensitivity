"""Numbers read of the live companion masters (Sage 27, STEVE_ASUS, 2026-10-05 evening). Read only: the masters are copied into this
folder first and never written. Extracts the accepted text (insertions kept, deletions dropped) of every paragraph and table of the two
masters and of DELL-17's last drafts, diffs master against draft paragraph by paragraph, and writes out (1) the paragraphs that differ
and contain a digit, (2) the calendar-shape section, its Discussion paragraph and the abstract, for reading against the records.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import shutil
import time
import zipfile
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
SENS = HERE.parents[2]
PEN = SENS / "_ops" / "pen_refit_20261004"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MASTERS = {"main": SENS / "SAGE sensitivity companion.docx", "si": SENS / "SAGE sensitivity companion SI.docx"}
DRAFTS = {"main": PEN / "main_refit_draft.docx", "si": PEN / "si_refit_draft.docx"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def accepted_text(el: etree._Element) -> str:
    s = []
    for x in el.iter():
        if any(a.tag in (W + "del", W + "moveFrom") for a in x.iterancestors()):      # tracked deletions and tracked moves' sources are not accepted text
            continue
        if x.tag == W + "t":
            s.append(x.text or "")
        elif x.tag == W + "tab":
            s.append(" ")
    return "".join(s).strip()


def body(docx: Path) -> tuple[list[str], list[dict]]:
    with zipfile.ZipFile(docx) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    paras, tables, last = [], [], ""
    for el in root.find(W + "body"):
        if el.tag == W + "p":
            t = accepted_text(el)
            if t:
                paras.append(t)
                last = t
        elif el.tag == W + "tbl":
            rows = [[accepted_text(tc) for tc in tr.findall(W + "tc")] for tr in el.findall(W + "tr")]
            tables.append({"preceding_paragraph": last[:200], "rows": rows})
    return paras, tables


def main() -> int:
    out: dict = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "files": {}}
    texts = {}
    for kind, src in MASTERS.items():
        cp = HERE / f"copy_master_{kind}_{time.strftime('%H%M%S')}.docx"
        shutil.copyfile(src, cp)
        out["files"][f"master_{kind}"] = {"path": str(src.relative_to(SENS.parents[1])), "sha256": sha(src), "copy": cp.name, "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(src.stat().st_mtime))}
        texts[("master", kind)] = body(cp)
        out["files"][f"draft_{kind}"] = {"path": str(DRAFTS[kind].relative_to(SENS.parents[1])), "sha256": sha(DRAFTS[kind])}
        texts[("draft", kind)] = body(DRAFTS[kind])
    lines = []
    for kind in ("main", "si"):
        mp, mt = texts[("master", kind)]
        dp, dt = texts[("draft", kind)]
        sm = difflib.SequenceMatcher(a=dp, b=mp, autojunk=False)
        changed = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            for j in range(j1, j2):
                if re.search(r"\d", mp[j]):
                    changed.append({"master_index": j, "kind": tag, "draft_was": dp[i1:i2] if tag != "insert" else [], "master": mp[j]})
        out[f"{kind}_paragraphs_master"] = len(mp)
        out[f"{kind}_paragraphs_draft"] = len(dp)
        out[f"{kind}_changed_paragraphs_with_digits"] = len(changed)
        lines.append(f"########## {kind.upper()}: master {len(mp)} paragraphs, draft {len(dp)}; changed or added paragraphs with a digit: {len(changed)}")
        for c in changed:
            lines.append(f"[{c['kind']} at master paragraph {c['master_index']}]")
            for d in c["draft_was"][:3]:
                lines.append(f"   DRAFT: {d}")
            lines.append(f"  MASTER: {c['master']}")
            lines.append("")
        # tables that differ
        mtab = [t["rows"] for t in mt]
        dtab = [t["rows"] for t in dt]
        out[f"{kind}_tables_master"] = len(mtab)
        out[f"{kind}_tables_draft"] = len(dtab)
        out[f"{kind}_tables_identical_to_draft"] = sum(1 for a in mtab if a in dtab)
        diff_tables = [mt[i]["preceding_paragraph"][:80] for i, a in enumerate(mtab) if a not in dtab]
        out[f"{kind}_tables_differing_from_every_draft_table"] = diff_tables
    # the calendar-shape section and the abstract, from the masters
    mp, _ = texts[("master", "main")]
    sp, st = texts[("master", "si")]
    lines.append("########## ABSTRACT (master main, first paragraphs mentioning the validation or the calendar shape):")
    for p in mp[:12]:
        if re.search(r"calendar|validation|simulator", p, re.I):
            lines.append(f"  {p}")
    lines.append("")
    lines.append("########## MAIN paragraphs mentioning the calendar-shape screen or the validation (outside the abstract):")
    for i, p in enumerate(mp[12:], start=12):
        if re.search(r"calendar-shape|calendar shape|shape of the calendar|screen", p, re.I) or re.search(r"\b3\.4\b|validation", p, re.I) and re.search(r"\d", p):
            lines.append(f"  [{i}] {p}")
    lines.append("")
    lines.append("########## SI Section S13 and S14 (master SI):")
    start = next((i for i, p in enumerate(sp) if re.match(r"S13\.", p)), None)
    end = next((i for i, p in enumerate(sp) if re.match(r"S15\.", p)), len(sp))
    if start is not None:
        for i in range(start, end):
            lines.append(f"  [{i}] {sp[i]}")
    for t in st:
        if re.search(r"Table S9|Table S10|Table S11|calendar-shape|screen", t["preceding_paragraph"], re.I):
            lines.append(f"  TABLE after '{t['preceding_paragraph'][:100]}'")
            for r in t["rows"]:
                lines.append("     " + " | ".join(r))
    (HERE / "masters_read.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "EXTRACT_SUMMARY.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
