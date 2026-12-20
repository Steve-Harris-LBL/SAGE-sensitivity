"""Read only: dump every table of DELL-17's two refit drafts (cell text, tracked insertions kept, tracked deletions dropped) so that the
printed table values can be read against the refit's records. Writes tables_main_draft.json and tables_si_draft.json beside this file."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from lxml import etree

import second_read_facts as srf

HERE = Path(__file__).resolve().parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def cell_text(tc: etree._Element) -> str:
    parts = []
    for p in tc.iter(W + "p"):
        s = []
        for el in p.iter():
            if el.tag == W + "t":
                # skip text inside a tracked deletion (w:del holds w:delText, not w:t, but guard anyway)
                if any(a.tag == W + "del" for a in el.iterancestors()):
                    continue
                s.append(el.text or "")
            elif el.tag == W + "tab":
                s.append(" ")
        parts.append("".join(s))
    return " ".join(x for x in parts if x).strip()


def tables(docx: Path) -> list[dict]:
    with zipfile.ZipFile(docx) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    out, last_par = [], ""
    for el in body:
        if el.tag == W + "p":
            t = "".join((x.text or "") for x in el.iter(W + "t") if not any(a.tag == W + "del" for a in x.iterancestors())).strip()
            if t:
                last_par = t
        elif el.tag == W + "tbl":
            rows = [[cell_text(tc) for tc in tr.findall(W + "tc")] for tr in el.findall(W + "tr")]
            out.append({"preceding_paragraph": last_par[:160], "rows": rows})
    return out


def main() -> None:
    for name, f in (("main", "main_refit_draft.docx"), ("si", "si_refit_draft.docx")):
        t = tables(srf.PEN / f)
        (HERE / f"tables_{name}_draft.json").write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"===== {f}: {len(t)} tables")
        for i, tb in enumerate(t):
            print(f"--- table {i}: after '{tb['preceding_paragraph'][:90]}' | {len(tb['rows'])} rows x {max(len(r) for r in tb['rows'])} cols")
            for r in tb["rows"][:14]:
                print("    ", " | ".join(c[:26] for c in r)[:230])


if __name__ == "__main__":
    main()
