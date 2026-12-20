# -*- coding: utf-8 -*-
"""Direct-check (validation) score over BOTH price scenarios with the companion's own scorer, for the open-evening revision.
DELL-17, 2026-12-17 (validation fork of the revision-numbers subagent). Fits nothing, simulates nothing; evaluates stored models.

The October scorer gp_6100_total_loss_20260929/validation_20261003/score_validation.py is imported unchanged (sha256 checked). Its
module constants HERE (direct-check fleets) and CAMPAIGN (campaign fleets and fit archives) are re-pointed; nothing is written into
any October folder or into the package's analysis folder.

  --control  HERE = validation_20261003 and CAMPAIGN = gp_6100_total_loss_20260929 for both scenarios, the October emulators. Must
             reproduce VALIDATION_SCORE_20261005_155255.json (every V0..V6 block and the predictions) to 1e-9 relative.
  --score    static direct-check fleets as stored (validation_20261003, campaign gp_6100_total_loss_20260929); evolving direct-check
             fleets of the open-evening rerun (gp_6100_open_evening_20261215/validation, campaign analysis/fit_open_evening); emulators
             the two new archives (their static models are byte-identical to October's). Checks: the static half must equal the
             October static half with the emulator names mapped, the evolving half must equal SCORE_OPEN_EVENING.json['validation'].

From Codes:  _env/gpcam_env/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/revision_numbers_20261217/validation/score_validation_both_arms_oe_20261217.py" --control
"""
import argparse, json, platform, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
import importlib.util
_s = importlib.util.spec_from_file_location("oe_common_20261217", OUT.parent / "oe_common_20261217.py"); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)

G, P = C.G, C.PKG
VAL = G / "validation_20261003"
H = C.NEWHOME
STORED = VAL / "VALIDATION_SCORE_20261005_155255.json"
SV_SHA = "8815c4a1240a360eb41b303f03d20b791faf6dba8149c7948a8746f74990b561"
BOX_SHA = "1dc51481b35a5b1b2e83366995e50eb5aac1ff66028a7812624baef0b54caab1"
PARTS = ("V0_streams", "V1_reproduction", "V2_sweeps", "V3_plateau", "V4_finite_differences", "V4b_step_pairs", "V5_environment_variance", "V6_pairs_across_environments", "predictions")

# the campaign module, as analysis/score_open_evening.py does: frozen byte-identical copy, design box read from the analysis/root placement
sys.path.insert(0, str(P / "frozen" / "SAGE" / "SAGE SENSITIVITY" / G.name))
import gp_campaign_6100 as camp  # noqa: E402
assert C.sha(P / "frozen" / "SAGE" / "SAGE SENSITIVITY" / G.name / "gp_campaign_6100.py") == C.sha(G / "gp_campaign_6100.py")
camp.CODES = P / "analysis" / "root"
assert C.sha(camp.CODES / "SAGE" / "SAGE SENSITIVITY" / G.name / "BOX_6100_RULED.json") == BOX_SHA
sv = C.import_by_path("score_validation_oct", VAL / "score_validation.py", SV_SHA)


class ArmRecords(sv.Records):
    """sv.Records with the two module paths chosen by the run's scenario (static: October; evolving: open-evening)."""
    HOMES, CAMPS, DEFAULT = {}, {}, (None, None)

    def _point(self, name):
        arm = self.runs[name]["arm"]
        sv.HERE, sv.CAMPAIGN = self.HOMES[arm], self.CAMPS[arm]

    def _restore(self):
        sv.HERE, sv.CAMPAIGN = self.DEFAULT

    def exists(self, name):
        self._point(name)
        try:
            return super().exists(name)
        finally:
            self._restore()

    def get(self, name, stored=False):
        self._point(name)
        try:
            return super().get(name, stored)
        finally:
            self._restore()


def run(mode: str) -> dict:
    old = C.js(STORED)
    design = C.js(VAL / "VALIDATION_DESIGN.json")
    supp = [r for p in sorted(VAL.glob("VALIDATION_SUPPLEMENT_*.json")) for r in C.js(p)["runs"]]
    blocks = old["blocks"]
    if mode == "control":
        ArmRecords.HOMES, ArmRecords.CAMPS = {"static": VAL, "evolving": VAL}, {"static": G, "evolving": G}
        ArmRecords.DEFAULT = (VAL, G)
        names, primary = old["emulators"], old["primary_emulator (the strict refit)"]
    else:
        ArmRecords.HOMES, ArmRecords.CAMPS = {"static": VAL, "evolving": P / "validation"}, {"static": G, "evolving": H}
        ArmRecords.DEFAULT = (P / "validation", H)
        assert C.sha(H / "DESIGN.json") == C.sha(G / "DESIGN.json")
        names, primary = [C.NEW_REG, C.NEW_STRICT], C.NEW_STRICT
        for r in design["runs"]:
            if r["block"] == "R" and r["arm"] == "evolving":       # the stored run to reproduce is the new campaign's (as score_open_evening.py)
                src, placed = P / "runs_evolving" / f"fleet_{r['stored_run']}.csv", H / "runs_evolving" / f"fleet_{r['stored_run']}.csv"
                assert placed.exists() and C.sha(placed) == C.sha(src), placed
                r["stored_fleet_table_sha256"] = C.sha(src)
    sv.HERE, sv.CAMPAIGN = ArmRecords.DEFAULT
    rec = ArmRecords({r["name"]: r for r in design["runs"] + supp}, design["coordinate_order"])
    absent = [r["name"] for r in design["runs"] + supp if r["block"] in blocks and r["block"] != "G" and not rec.exists(r["name"])]
    assert not absent, f"{len(absent)} direct-check fleets missing, first {absent[:3]}"
    emus = [sv.Emulator(n) for n in names]
    known = sv.emulator_control(emus)
    assert known["passes"], known["largest_difference"]
    t = time.time()
    res = sv.score(design, supp, blocks, emus, rec, primary)
    head = {"wrapper": C.rel(__file__), "wrapper_sha256": C.sha(__file__), "scorer": C.rel(VAL / "score_validation.py"), "scorer_sha256": SV_SHA, "mode": mode,
            "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "seconds": round(time.time() - t, 1), "emulators": names,
            "primary_emulator (the strict refit)": primary, "blocks": blocks, "emulator_known_answer_control": known,
            "fleets": {arm: {"direct_checks": C.rel(ArmRecords.HOMES[arm]), "campaign": C.rel(ArmRecords.CAMPS[arm])} for arm in ("static", "evolving")}}
    return json.loads(json.dumps({**head, **res}, default=str))


def rename(o, m: dict):
    if isinstance(o, dict):
        return {m.get(k, k): rename(v, m) for k, v in o.items()}
    if isinstance(o, list):
        return [rename(v, m) for v in o]
    return m.get(o, o) if isinstance(o, str) else o


def arm_half(score: dict, arm: str) -> dict:
    """The rows of one scenario, by the same selection analysis/score_open_evening.py uses for its control."""
    ev = lambda rows: [x for x in rows if x.get("arm") == arm]  # noqa: E731
    F = score["V4_finite_differences"]; a, b = "pairs_block_A (new locations)", "pairs_block_D_edge (at training settings; kept apart)"
    return {"reproduction": [x for x in score["V1_reproduction"]["reruns"] if x["run"].startswith(arm)], "sweeps": ev(score["V2_sweeps"]["sweeps"]), "plateau": ev(score["V3_plateau"]["pairs"]),
            "pairs_A": ev(F[a]), "pairs_D": ev(F[b]), "by_input": ev(F["by_input"]), "rankings": F["rankings"][arm],
            "primary": [x for x in F["primary_comparisons"]["readings"] if x[0] == arm], "steps": ev(score["V4b_step_pairs"]), "environment": ev(score["V5_environment_variance"]["by_class"]),
            "by_location": ev(score["V5_environment_variance"]["by_location"]), "across": ev(score["V6_pairs_across_environments"]), "second_differences": ev(F["second_differences"]),
            "leading_sign": ev(F["leading_sign_agreement"])}


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True); g.add_argument("--control", action="store_true"); g.add_argument("--score", action="store_true")
    a = ap.parse_args()
    old = C.js(STORED)
    if a.control:
        res = run("control")
        C.wjs(OUT / "VALIDATION_SCORE_CONTROL_OCTOBER_oe_20261217.json", res)
        diffs = {k: C.differences(res[k], old[k], 1e-9) for k in PARTS}
        cmp = {"compared_against": C.rel(STORED), "tolerance": "relative 1e-9 (absolute below magnitude 1)", "parts": {k: {"leaves": C.count_leaves(old[k]), "differences": len(v), "first": v[:5]} for k, v in diffs.items()},
               "emulator_known_answer_control_largest_difference": res["emulator_known_answer_control"]["largest_difference"]}
        cmp["values_compared"] = sum(x["leaves"] for x in cmp["parts"].values()); cmp["passed"] = all(x["differences"] == 0 for x in cmp["parts"].values())
        C.wjs(OUT / "CONTROL_VALIDATION_oe_20261217.json", cmp); print(json.dumps({k: v["differences"] for k, v in cmp["parts"].items()}), "passed", cmp["passed"])
        return 0 if cmp["passed"] else 4
    c = OUT / "CONTROL_VALIDATION_oe_20261217.json"
    if not (c.exists() and C.js(c)["passed"]):
        raise SystemExit("REFUSING: run --control first; it must pass")
    res = run("score")
    C.wjs(OUT / "VALIDATION_SCORE_OPEN_EVENING_BOTH_ARMS_oe_20261217.json", res)
    m = {C.NEW_REG: C.OCT_REG, C.NEW_STRICT: C.OCT_STRICT}
    st_new, st_old = arm_half(rename(res, m), "static"), arm_half(old, "static")
    oe = C.js(P / "analysis" / "SCORE_OPEN_EVENING.json")["validation"]
    ev_new, ev_oe = arm_half(res, "evolving"), arm_half(oe, "evolving")
    chk = {"static_half_equals_october_static_half (emulator names mapped)": {k: len(C.differences(st_new[k], st_old[k], 1e-9)) for k in st_new},
           "evolving_half_equals_SCORE_OPEN_EVENING_validation": {k: len(C.differences(ev_new[k], ev_oe[k], 1e-9)) for k in ev_new}}
    chk["first_static"] = [x for k in st_new for x in C.differences(st_new[k], st_old[k], 1e-9)][:5]
    chk["first_evolving"] = [x for k in ev_new for x in C.differences(ev_new[k], ev_oe[k], 1e-9)][:5]
    chk["passed"] = all(v == 0 for d in list(chk.values())[:2] for v in d.values())
    C.wjs(OUT / "CONSISTENCY_BOTH_ARMS_oe_20261217.json", chk); print(json.dumps(chk, indent=1))
    return 0 if chk["passed"] else 5


if __name__ == "__main__":
    sys.exit(main())
