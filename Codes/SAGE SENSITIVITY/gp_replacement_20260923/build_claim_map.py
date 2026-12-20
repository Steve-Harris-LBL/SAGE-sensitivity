# -*- coding: utf-8 -*-
"""First pass of the claim map for the GP replacement (ticket 86): one row per item of DELL-17's census.

Reads SAGE sensitivity/_ops/gp_replacement_20260923/claim_inventory.json (818 paragraphs and table cells of the companion
main text and SI, with source hashes) and writes claim_map.csv with, for every item: whether it carries a number, whether
it mentions the screening method, the disposition the protocol assigns to its section (replace, retain, remove, rewrite,
review), which stage of this work produces the replacement, and blank columns gp_result and validation_evidence to be
filled by the registration passes. This is a classification by section and keyword, not a review: an item's final status
is set only when a registered row is written into its gp_result column.

Run from Codes:
  _env\\dv\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\build_claim_map.py"
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
INV = HERE.parent / "_ops" / "gp_replacement_20260923" / "claim_inventory.json"
OUT = HERE / "claim_map.csv"

SCREEN_RE = re.compile(r"\b(morris|elementary effect|elementary-effect|screening|trajector|campolongo|mu\*|mean absolute elementary)", re.I)
NUM_RE = re.compile(r"\d")

# (document, section prefix) -> (disposition, replacement stage, reason)
RULES = [
    ("main", "2.2 The screening design", ("remove_or_replace", "stage1 methods text", "Morris method section; Table 1 declared values are retained as definitions")),
    ("main", "3.1 Parameter effects", ("replace", "stage1 static effects; stage3 evolving effects", "Table 2 and its prose are elementary effects")),
    ("main", "3.1.1", ("retain_gp_native", "existing fade-deletion analysis (codes-56)", "GP-native; remove the comparison with the screening")),
    ("main", "3.1.2", ("replace", "stage1 and stage3 per-unit effects", "Table 3 slopes are elementary-effect means")),
    ("main", "3.2 Mapping", ("replace_with_direct_model", "stage1 direct mean-lifetime map; fade proxy retained as comparison", "PLAN.md Section 6")),
    ("main", "3.3 The measured", ("rewrite", "stage3", "section lead")),
    ("main", "3.3.1", ("replace", "stage3 direct pairs and modelled differences", "current pairs are the Morris design's coordinates")),
    ("main", "3.3.2", ("replace", "stage2c market effects", "Table 4 is the drift screening's elementary effects")),
    ("main", "3.4", ("rewrite_from_accepted_results", "all stages", "implications follow the checked effects")),
    ("main", "4. CONCLUSIONS", ("rewrite_from_accepted_results", "all stages", "")),
    ("main", "Front matter", ("rewrite_from_accepted_results", "all stages", "abstract and keywords")),
    ("main", "1.", ("retain_review_citations", "", "literature; method-only citations of the screening reviewed")),
    ("main", "2.1", ("retain_definitions", "", "inputs, ranges, responses; edit references to the screening")),
    ("main", "2.3", ("retain_gp_native", "", "surrogate methods; add the new scalar-response models")),
    ("main", "2. METHODS", ("retain", "", "")),
    ("main", "3. RESULTS", ("retain", "", "")),
    ("main", "References", ("retain_review_citations", "", "screening method references reviewed")),
    ("si", "S1.", ("remove", "", "Morris-specific")),
    ("si", "S3.", ("remove_or_retain_fact", "", "grid statement; retain only facts about data locations if needed")),
    ("si", "S4.", ("remove_or_retain_fact", "", "screening cost; retain computing measurements only with honest provenance")),
    ("si", "S5.", ("remove", "", "Morris-specific")),
    ("si", "S6.", ("remove_or_retain_fact", "", "grid average against uniform sample")),
    ("si", "S15.", ("remove", "", "Morris-specific caveat")),
    ("si", "S20.", ("replace", "stage1 and stage3 full effect tables", "Tables S1 and S2 are elementary effects")),
    ("si", "S21.", ("replace", "stage2c market design and effects", "drift screening design")),
    ("si", "S2.", ("retain_gp_native", "", "deletion ranking; review comparisons")),
    ("si", "S7.", ("retain_gp_native", "", "")), ("si", "S8.", ("retain_gp_native", "", "")), ("si", "S9.", ("retain_gp_native", "", "")),
    ("si", "S10.", ("retain_gp_native", "", "")), ("si", "S11.", ("retain_gp_native", "", "")), ("si", "S17.", ("retain_gp_native", "", "")),
    ("si", "S22.", ("retain_update_table", "all stages", "add the new models to Table S3")),
    ("si", "S12.", ("retain", "", "pairing facts, direct measurements")),
    ("si", "S13.", ("retain_check_provenance", "", "direct measurement or identity; keep its actual scope")),
    ("si", "S14.", ("retain_check_provenance", "", "")), ("si", "S16.", ("retain_check_provenance", "", "")),
    ("si", "S18.", ("replace_or_retain", "stage1 direct map validation", "twenty-year boundary; label the target")),
    ("si", "S19.", ("retain_gp_native", "stage1 P2 consistency", "revenue surrogate of 2026-09-19")),
    ("si", "S23.", ("retain_definitions", "", "basis of ranges")), ("si", "S24.", ("retain_review_citations", "", "literature")),
    ("si", "S25.", ("update_manifest", "final bundle", "")), ("si", "Front matter", ("retain", "", "")),
]


def rule_for(doc: str, section: str):
    for d, pre, r in RULES:
        if d == doc and section.startswith(pre):
            return r
    return ("review", "", "no section rule")


def main() -> int:
    inv = json.loads(INV.read_text(encoding="utf-8"))
    items = inv["items"]
    rows = []
    for it in items:
        text = it.get("text", "") or ""
        disp, stage, reason = rule_for(it["document"], it.get("section", ""))
        mentions = bool(SCREEN_RE.search(text))
        has_num = bool(NUM_RE.search(text))
        if mentions and disp.startswith("retain"):
            disp = disp + "_edit_screening_mention"
        rows.append({"id": it["id"], "document": it["document"], "location": it.get("location", ""), "section": it.get("section", ""),
                     "opening": (it.get("opening", "") or text)[:80], "has_number": "yes" if has_num else "no", "mentions_screening": "yes" if mentions else "no",
                     "disposition": disp, "replacement_stage": stage, "reason": reason, "gp_result": "", "validation_evidence": "",
                     "status": "pending" if (disp.startswith(("replace", "rewrite", "remove", "review", "update")) or mentions) else "retained_pending_read",
                     "source_xml_sha256": it.get("source_xml_sha256", "")})
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    c = Counter(r["disposition"] for r in rows)
    print(f"{len(rows)} items -> {OUT.name}")
    for k, v in c.most_common():
        print(f"  {v:4d}  {k}")
    print(f"items mentioning the screening: {sum(r['mentions_screening'] == 'yes' for r in rows)}; items carrying a number: {sum(r['has_number'] == 'yes' for r in rows)}")
    print(f"pending (need a registered replacement, a rewrite or a removal): {sum(r['status'] == 'pending' for r in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
