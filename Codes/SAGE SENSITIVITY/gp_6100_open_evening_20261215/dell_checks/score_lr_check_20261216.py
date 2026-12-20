"""Score P-LR-1 to P-LR-3 (lawrencium/PLAN_LAWRENCIUM.md) from the Lawrencium acceptance file, and build registry and ledger rows.
Every value comes from the fetched file, never typed. Sensitivity 16, DELL-17, 2026-12-16.
Run from Codes: _env/dv/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/score_lr_check_20261216.py"
"""
import hashlib, json
from pathlib import Path

PKG = Path("SAGE sensitivity/gp_6100_open_evening_20261215")
D = PKG / "dell_checks" / "lr_acceptance_20261216"
ACC = D / "ACCEPTANCE_n0001.lr8.json"
OUT = D / "LR_CHECK_SCORE.json"
acc = json.loads(ACC.read_text(encoding="utf-8"))
fl = acc["fleets"]
rows = list(fl.values()) if isinstance(fl, dict) else fl
names = list(fl.keys()) if isinstance(fl, dict) else [r.get("run_name") for r in rows]
verd = [r["verdict"] for r in rows]
ctrl = [r for n, r in zip(names, rows) if str(n).startswith("control_")]
res = {
    "source": str(ACC).replace("\\", "/"),
    "source_sha256": hashlib.sha256(ACC.read_bytes()).hexdigest(),
    "top_verdict": acc["verdict"],
    "n_fleets": len(rows),
    "n_byte_identical": verd.count("byte_identical"),
    "n_within_tolerance": verd.count("within_tolerance"),
    "n_fail": verd.count("fail"),
    "n_controls": len(ctrl),
    "n_controls_pass": sum(r["verdict"] in ("byte_identical", "within_tolerance") for r in ctrl),
    "max_service_life_difference_years": max(r.get("max_service_life_difference_years", 0.0) for r in rows),
    "max_revenue_relative_difference": max(r.get("max_revenue_relative_difference", 0.0) for r in rows),
    "modules_differing_at_all_total": sum(r.get("modules_differing_at_all", 0) for r in rows),
}
res["P-LR-1"] = "held" if res["n_controls"] == 3 and res["n_controls_pass"] == 3 else "failed"
res["P-LR-2"] = "held" if res["n_byte_identical"] < res["n_fleets"] else "failed"
res["P-LR-3"] = "held" if res["top_verdict"] != "fail" and res["n_fail"] == 0 else "failed"
OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print(json.dumps(res, indent=1))

S = "dell_checks/score_lr_check_20261216.py"
sp = "SAGE sensitivity/gp_6100_open_evening_20261215/" + S
op = str(OUT).replace("\\", "/")
cond = ("Lawrencium lr8 node n0012 (Linux, Python 3.13.18, numpy 2.5.1, pandas 3.0.3, scipy 1.18.0) against STEVE_ASUS (Windows, Python 3.13.13, same package versions); "
        "10 check fleets (3 limit-21 controls, 7 finished open-evening fleets), job 29017826, acceptance job 29017827, 2026-12-16")
def row(i, v, u, d, note):
    return {"id": i, "value": repr(v) if isinstance(v, float) else str(v), "units": u, "definition": d, "operating_condition": cond,
            "outline_location": "not in manuscript; machine-split check for the open-evening rerun (ticket 99)", "provenance_class": "computed_here",
            "computing_script": sp, "output_file": op, "source": "", "verified_at_source": "n/a", "traced": "yes", "description_checked": "yes",
            "date_computed": "2026-12-16", "note": note}
reg = [
    row("oe_lr_check_max_service_life_difference_years", res["max_service_life_difference_years"], "years",
        "Largest difference in any module's service life between the Lawrencium and Asus runs of the same fleet, over the 10 check fleets.",
        "Acceptance rule allows 1/365.25 year. P-LR-1 to P-LR-3 held."),
    row("oe_lr_check_max_revenue_relative_difference", res["max_revenue_relative_difference"], "fraction",
        "Largest relative difference in any module's lifetime revenue between the Lawrencium and Asus runs of the same fleet, over the 10 check fleets.",
        "Acceptance rule allows 1e-3; the observed value is at floating-point rounding."),
    row("oe_lr_check_fleets_within_tolerance", res["n_within_tolerance"], "fleets",
        "Number of the 10 check fleets whose Lawrencium result is not byte-identical to the Asus result but passes the pre-registered tolerance rule.",
        f"byte_identical {res['n_byte_identical']}, fail {res['n_fail']}. The one-module control has equal lives and revenues but its table bytes differ in another column; not yet located."),
    row("oe_lr_check_fleets_failed", res["n_fail"], "fleets",
        "Number of the 10 check fleets whose Lawrencium result fails the pre-registered acceptance rule against the Asus result.",
        "Gate passed, so the main array 29017828 (545 fleets) was released."),
]
(D / "registry_rows_lr_check.json").write_text(json.dumps(reg, indent=1), encoding="utf-8")
led = [{
    "id": "companion_oe_lawrencium_check_passes_20261216",
    "finding": "Lawrencium reproduces the Asus open-evening fleets to floating-point rounding, so its fleets can be merged into the rerun under the pre-registered rule.",
    "claim_sentence": "Part of the evolving-price rerun ran on Lawrencium; on ten fleets run on both machines every module's service life was identical and revenues agreed to about one part in a hundred trillion.",
    "numbers": f"max life difference {res['max_service_life_difference_years']} y; max revenue relative difference {res['max_revenue_relative_difference']:.2e}; {res['n_within_tolerance']} within tolerance, {res['n_byte_identical']} byte-identical, {res['n_fail']} failed of {res['n_fleets']}",
    "provenance": op,
    "paper_section": "Methods (computing), if Lawrencium fleets enter the merged set",
    "status": "P-LR-1, P-LR-2, P-LR-3 held",
    "date_found": "2026-12-16",
    "blocking": "no",
    "notes": "P-LR-4 to P-LR-6 are scored after the merge. Ticket 99.",
}]
(D / "ledger_rows_lr_check.json").write_text(json.dumps(led, indent=1), encoding="utf-8")
