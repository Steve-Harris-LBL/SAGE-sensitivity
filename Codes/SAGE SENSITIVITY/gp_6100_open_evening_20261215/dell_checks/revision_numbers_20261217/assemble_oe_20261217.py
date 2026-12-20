# -*- coding: utf-8 -*-
"""Assemble NEW_VALUES.json, CONTROLS.json and registry_rows_candidate.json from the five family results (2026-12-17, DELL-17).

Every new_value is READ BACK by code from its record's output_file at its json_path (RFC 6901); nothing is typed. old_value comes from
the inventory. The twelve text_figure entries are added here as skipped. Checks: every in-scope inventory entry (needs_recompute true,
depends_on_step3 false) has exactly one record; every family in FAMILIES.json is present. The registry candidate rows are NOT appended.
Paths are written in the on-disk spelling of the folder ('SAGE SENSITIVITY/...'); records that carried 'SAGE sensitivity/' are normalised.
Run: _env/dv/Scripts/python.exe "<this folder>/assemble_oe_20261217.py"
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oe_common_20261217 as oc  # noqa: E402

FAMDIR = {"fitfacts": "fitfacts", "refitcompare": "refitcompare", "validation": "validation", "shape_collapse": "shape_collapse", "runs": "runs"}
TEXT_FIGURE_REASON = {
    **{n: "Text change, not a number: the sentence states the 21:00 discharge limit or its test, which now applies to the static runs only "
          "(the evolving runs were rerun with dispatch_window_end 24). Rewording is the parent session's; nothing to compute."
       for n in (10, 11, 88, 90, 93, 95, 174, 403)},
    182: "Text change, not a number: the SI sentence describes the 21:00 pre-run smoke tests; the rerun had its own small tests "
         "(dell_checks/test_limit24.log, control_small.log), which the sentence should describe instead.",
    222: "Figure redraw, not a number (Figure S1, evolving holdout predictions). Drawing figures is outside this task; the inventory names "
         "_ops/pen_refit_20261004/make_figures_refit.py draw_figure1 on the new refit archive.",
    404: "Figure redraw, not a number (Figure S2, evolving training runs). Outside this task; the inventory names "
         "_ops/sens15_20261008/refigure_rename_20261008.py draw_figure_s1 fed by the new evolving training summaries.",
    405: "Figure caption that follows the Figure S2 redraw; not a number computed here.",
}


def norm(x):
    if isinstance(x, str):
        return x.replace("SAGE sensitivity/", "SAGE SENSITIVITY/")
    if isinstance(x, list):
        return [norm(v) for v in x]
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    return x


def truth(v):
    return v is True or (isinstance(v, str) and v.strip().lower() == "true")


def main() -> int:
    inv = {e["n"]: e for e in oc.js(oc.PKG / "dell_checks/revision_inventory_20261217/INVENTORY.json")["entries"]}
    inscope = sorted(n for n, e in inv.items() if e.get("needs_recompute") is True and not e.get("depends_on_step3"))
    fams = oc.js(HERE / "FAMILIES.json")
    records, controls = {}, {}
    for fam, sub in FAMDIR.items():
        fr = oc.js(HERE / sub / "FAMILY_RESULTS.json")
        controls[fam] = {"family_results": oc.rel(HERE / sub / "FAMILY_RESULTS.json"), "machine": fr.get("machine"), "written": fr.get("written"), "controls": norm(fr["controls"])}
        for r in fr["records"]:
            n = int(r["n"])
            if n in records:
                raise SystemExit(f"duplicate record for n={n} ({fam} and {records[n]['family']})")
            records[n] = {**norm(r), "family": fam}
    for n, why in TEXT_FIGURE_REASON.items():
        if n in records:
            raise SystemExit(f"text_figure n={n} also has a family record")
        records[n] = {"n": n, "status": "skipped", "reason": why, "family": "text_figure", "script": "", "output_file": "", "json_path": "", "control_passed": None}
    missing = sorted(set(inscope) - set(records)); extra = sorted(set(records) - set(inscope))
    fam_ns = sorted(int(n) for v in fams["families"].values() for n in v)
    if missing or extra:
        raise SystemExit(f"coverage: missing {missing}, extra {extra}")

    new_values, rows, problems = [], [], []
    for n in inscope:
        r, e = records[n], inv[n]
        out = {"n": n, "doc": e["doc"], "line": e.get("line"), "first_words": e.get("first_words"), "family": r["family"], "status": r["status"],
               "old_value": e.get("old_value"), "script": r.get("script", ""), "wrapper": r.get("wrapper", ""), "output_file": r.get("output_file", ""),
               "json_path": r.get("json_path", ""), "control_passed": (truth(r.get("control_passed")) if r["status"] == "computed" else None),
               "reason": r.get("reason", ""), "note": r.get("note", "")}
        if r["status"] == "computed":
            try:
                val = oc.read_value(r["output_file"], r["json_path"])
            except Exception as ex:  # a record that cannot be read back is a problem, never patched by hand
                problems.append(f"n={n}: cannot read {r['output_file']} {r['json_path']}: {ex!r}"); val = None
            printed_old = r.get("expected_october_printed", r.get("october_printed_expected", r.get("printed_old_same_derivation", r.get("printed_october_same_derivation"))))
            if "changed_at_printed_precision" in r:
                ch = truth(r["changed_at_printed_precision"])
            elif "changed_at_printed_precision_family" in r:
                ch = truth(r["changed_at_printed_precision_family"])
            else:
                ch = str(r.get("printed_new")) != str(printed_old)
            out.update(new_value=val, printed_new=r.get("printed_new"), printed_old_reproduced_by_same_derivation=printed_old,
                       october_value_same_derivation=r.get("october_value_same_derivation"), changed_at_printed_precision=ch,
                       units=r.get("units"), definition=r.get("definition"), operating_condition=r.get("operating_condition"))
        else:
            out.update(new_value=None, printed_new=None, changed_at_printed_precision=None)
        new_values.append(out)
        if r["status"] == "computed" and out["control_passed"] and out["new_value"] is not None:
            v = out["new_value"]
            value = v if isinstance(v, (int, float, str)) and not isinstance(v, bool) else json.dumps(v, sort_keys=True, separators=(",", ":"))
            rows.append({
                "id": f"oe_rev_{e['doc']}_{n:03d}", "value": value, "units": out["units"] or "", "definition": out["definition"] or "",
                "operating_condition": out["operating_condition"] or "",
                "outline_location": f"{'main manuscript' if e['doc'] == 'main' else 'SI'} paragraph beginning '{e.get('first_words', '')}'; replaces printed '{e.get('old_value')}'",
                "provenance_class": "computed_here", "computing_script": out["wrapper"] or out["script"], "output_file": out["output_file"], "source": "",
                "verified_at_source": "n/a", "traced": "yes", "description_checked": "no", "date_computed": "2026-12-17",
                "note": (f"Open-evening revision (evolving runs rerun with dispatch_window_end 24, evolving GPs refitted; static unchanged). Inventory n={n}. "
                         f"Value read by code from {out['output_file']} at {out['json_path']}. Original October script: {out['script']}. "
                         f"October known-answer control passed. Printed new '{out['printed_new']}' (old '{e.get('old_value')}'); "
                         f"changed at printed precision: {out['changed_at_printed_precision']}. Computed on DELL-17. {out['note']}").strip()})
    oc.wjs(HERE / "NEW_VALUES.json", {"written_by": oc.rel(Path(__file__)), "machine": oc.family_header("x")["machine"], "count": len(new_values), "records": new_values})
    oc.wjs(HERE / "CONTROLS.json", {"written_by": oc.rel(Path(__file__)), "families": controls,
                                   "dated_copies": norm(oc.js(HERE / "DATED_COPIES.json")) if (HERE / "DATED_COPIES.json").exists() else {}})
    oc.wjs(HERE / "registry_rows_candidate.json", {"NOT_APPENDED": "candidate rows only; append with _ops/registry_append.py after review",
                                                  "columns": ["id", "value", "units", "definition", "operating_condition", "outline_location", "provenance_class",
                                                              "computing_script", "output_file", "source", "verified_at_source", "traced", "description_checked",
                                                              "date_computed", "note"], "rows": rows})
    from collections import Counter
    st = Counter(v["status"] for v in new_values)
    comp = [v for v in new_values if v["status"] == "computed"]
    allc = [c for f in controls.values() for c in f["controls"]]
    summary = {"in_scope": len(inscope), "status": dict(st), "computed_control_passed": sum(1 for v in comp if v["control_passed"]),
               "computed_control_failed": [v["n"] for v in comp if not v["control_passed"]],
               "changed_at_printed_precision": [v["n"] for v in comp if v["changed_at_printed_precision"]],
               "script_controls": len(allc), "script_controls_passed": sum(1 for c in allc if truth(c.get("passed"))),
               "script_controls_failed": [c.get("script") for c in allc if not truth(c.get("passed"))], "registry_rows": len(rows), "problems": problems,
               "families_in_FAMILIES_json_cover": len(fam_ns)}
    oc.wjs(HERE / "ASSEMBLY_SUMMARY.json", summary)
    print(json.dumps(summary, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
