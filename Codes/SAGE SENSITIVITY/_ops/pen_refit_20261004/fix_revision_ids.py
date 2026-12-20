# -*- coding: utf-8 -*-
r"""Give every tracked-change element of a docx a unique w:id, in place on a copy. Sensitivity 11, DELL-17, 2026-10-04.

Word's own comparison produced repeated revision ids (6 in the main text, 22 in the SI); a machine-written docx with repeated
revision ids has hung Word in this repository before. Only the w:id of revision elements (ins, del, moveFrom, moveTo, and the
property-change elements) is rewritten, to numbers above every w:id already in the part; nothing else changes.

    python fix_revision_ids.py IN.docx OUT.docx
"""
from __future__ import annotations

import re
import sys
import zipfile
from collections import Counter

REV = re.compile(r'(<w:(?:ins|del|moveFrom|moveTo|rPrChange|pPrChange|sectPrChange|tblPrChange|trPrChange|tcPrChange|tblGridChange|numberingChange)\b[^>]*?\bw:id=")(\d+)(")')


def fix(xml: str) -> tuple[str, int, int]:
    top = max((int(x) for x in re.findall(r'\bw:id="(\d+)"', xml)), default=0)
    before = Counter(m.group(2) for m in REV.finditer(xml))
    n = iter(range(top + 1, top + 10 ** 7))
    out = REV.sub(lambda m: m.group(1) + str(next(n)) + m.group(3), xml)
    after = Counter(m.group(2) for m in REV.finditer(out))
    return out, sum(1 for v in before.values() if v > 1), sum(1 for v in after.values() if v > 1)


def main(src: str, dst: str) -> int:
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml", "word/header1.xml", "word/footer1.xml"):
                x, b, a = fix(data.decode("utf-8"))
                print(item.filename, "repeated ids before", b, "after", a)
                if a:
                    raise SystemExit("REFUSING: ids still repeat")
                data = x.encode("utf-8")
            zout.writestr(item, data)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
