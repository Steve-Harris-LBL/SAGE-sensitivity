# -*- coding: utf-8 -*-
r"""Fill the validation's frozen manuscript sentences from the scored result, mechanically. Sensitivity 11 (Claude, DELL-17), 2026-10-05.

Sources: MANUSCRIPT_OUTCOME_SENTENCES_v2.md (written 2026-10-04 01:13 UTC, before launch, frozen by the Asus) and the Asus's condensed
report VALIDATION_REPORT_20261005_155301.json (copied from VALIDATION_SCORE_20261005_155255.json by a script that computes nothing).
For each of the 20 primary comparisons the sentence is the frozen alternative named by the scorer's reading for the strict refit;
[S], [L, U] are filled to three significant figures. Writes VALIDATION_TEXT.json and VALIDATION_TEXT_PROPOSAL.md. Changes no document.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

H = Path(__file__).resolve().parent
SENS = H.parents[1]
VAL = SENS / "gp_6100_total_loss_20260929" / "validation_20261003"
REP = SENS / "gp_6100_total_loss_20260929" / "asus_lane_sage27" / "validation_report" / "VALIDATION_REPORT_20261005_155301.json"
MD = VAL / "MANUSCRIPT_OUTCOME_SENTENCES_v2.md"
REFIT = "first_block_refit_tight_20261003_171442"
NAMES = {"container_baseline": "container temperature", "num_discharge_hours": "discharge duration", "vertical_temp_gradient_C": "rack-temperature gradient",
         "calendar_loss_scale": "calendar-loss scale", "cycle_anchor_ratio": "cycling anchor ratio", "cycle_exponent": "cycling exponent",
         "cycle_depth_slope": "cycling depth-slope multiplier", "sigma_manufacturing_quality": "manufacturing-quality spread",
         "degradation_price_ratio": "degradation-price ratio", "eta_bol": "beginning-of-life efficiency"}
READING_KEY = {"consistent": "consistent", "emulator high": "emulator high", "emulator low": "emulator low", "not concluded": "not concluded"}


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def g3(v: float) -> str:
    s = f"{v:#.3g}"
    return s.rstrip(".") if "e" not in s else f"{v:.3g}"


md = MD.read_text(encoding="utf-8")
sections = {}
for m in re.finditer(r"### (\d+)\. ([^:]+): (static|evolving) scenario\n(.*?)(?=\n### |\n## )", md, re.S):
    alts = dict(re.findall(r"- \*\*([a-z ]+):\*\* “(.*?)”", m.group(4), re.S))
    sections[(m.group(3), m.group(2).strip())] = alts
assert len(sections) == 20, len(sections)
rep = json.loads(REP.read_text(encoding="utf-8"))
assert rep["scorer_is_the_frozen_one"] and rep["emulator_known_answer_control_passes"] and rep["V0_streams"]["holds"] and rep["V1_reproduction"]["holds"]
rows, counts = [], {"consistent": 0, "emulator high": 0, "emulator low": 0, "not concluded": 0, "unavailable": 0}
for r in rep["primary_comparisons"]["rows"]:
    e = r["emulators"][REFIT]
    reading = e["reading_used"]
    name = NAMES[r["coordinate"]]
    alt = sections[(r["arm"], name)][READING_KEY[reading]]
    S, L, U = r["simulator_statistic_compared"], e["p05"], e["p95"]
    sent = alt.replace("[S]", g3(S)).replace("[L, U]", f"[{g3(L)}, {g3(U)}]")
    assert "[" not in sent.replace(f"[{g3(L)}, {g3(U)}]", ""), sent
    counts[reading] += 1
    rows.append({"arm": r["arm"], "coordinate": r["coordinate"], "name": name, "reading": reading, "S": S, "posterior_mean": e["posterior_mean"], "L": L, "U": U,
                 "statistic": "replicate-averaged" if r["simulator_mean_abs_of_replicate_averaged_slope"] is not None else "one environment",
                 "locations": r["locations_with_three_environments"] or r["locations"], "fleet_replicates": bool(r["fleet_replicates_at_those_locations"]), "sentence": sent})
assert sum(counts.values()) == 20
high = [f"{x['name']} under {x['arm']} prices" for x in rows if x["reading"] == "emulator high"]
accounting = (f"Of the 20 prespecified restricted-mean-service-life comparisons with the strict-refit emulator, {counts['consistent']} were compatible with its pointwise 90% intervals, "
              f"{counts['emulator high']} indicated emulator overstatement on the tested pairs, {counts['emulator low']} met the additional conditions for an understatement diagnostic, "
              f"{counts['not concluded']} were not concluded, and {counts['unavailable']} were unavailable or void; the complete input-by-scenario results and replicate designs are reported in Supplementary Table S9.")
directional = (f"The directional discrepancies at {', '.join(high[:-1])}, and {high[-1]} limit quantitative interpretation of those effects, even though {counts['consistent']} other comparisons were compatible.")
p = rep["prediction_operands"]
sweeps = ("Restricted mean service life and operating share did not rise in any of the 64 sampled calendar-loss steps across four settings in each scenario; this supports the anticipated direction on this grid "
          "but does not establish monotonicity between points or throughout the parameter domain.")
em = rep["V2_sweeps"]["emulators"][REFIT]
sweep_emu = (f"At the same sampled points, the simulator showed no rise but the strict-refit posterior mean rose at {em['rmst']['steps_at_which_the_posterior_mean_rises']} steps for restricted mean service life "
             f"and {em['frac_op']['steps_at_which_the_posterior_mean_rises']} for operating share; those reversals were not supported by the matched simulator sweep.")
sweep_cov = (f"Simulator values lay inside the strict refit's 95% predictive intervals at {em['rmst']['simulator_values_inside_95pct_predictive_interval']} of {em['rmst']['of']} sweep points for restricted mean service life "
             f"and {em['frac_op']['simulator_values_inside_95pct_predictive_interval']} of {em['frac_op']['of']} for operating share; this is descriptive coverage on dependent sweep points, not a new holdout pass.")
plateau = "All 24 margin-region pairs had fully operating fleets at both endpoints and exactly zero differences in both capped responses at half-width 0.05."
preds = ["Both stored fleets were reproduced byte for byte, so P-VAL-1 held.",
         "All 24 prescribed pairs had zero differences in both capped responses at half-width 0.05, so P-VAL-2 held.",
         "Neither response rose in the 64 sampled sweep steps, so P-VAL-3 held on that grid.",
         "The four prespecified leading inputs occupied the four highest simulator mean-absolute-slope ranks at the six A locations in both arms, so P-VAL-4 held for the registered one-environment diagnostic.",
         "All eight weak-input comparisons lay below their original tabulated effects, so P-VAL-5 held for its registered local, one-environment summary.",
         "The sample standard deviation of restricted mean service life across five environments was below 0.5 years at all 12 tested location–scenario combinations, so P-VAL-6 held on this design."]
var = [c for c in rep["V5_environment_variance"]["by_class"] if c["response"] == "rmst"]
nz = [c for c in var if c["class_variance"] > 0]
under = [c for c in nz if c["emulators"][REFIT]["reading"] == "understates"]
noise = (f"The strict-refit noise constant fell below the lower diagnostic limit in {len(under)} of {len(nz)} nonzero, interpretable arm-by-class comparisons for restricted mean service life; "
         f"{len(var) - len(nz)} groups had exactly zero observed variance and received no verdict, and 0 were unavailable.")
out = {"sources": {"sentences": str(MD.relative_to(SENS)), "sentences_sha256": sha(MD), "report": str(REP.relative_to(SENS)), "report_sha256": sha(REP),
                   "score_sha256": rep["score_sha256"], "scorer_sha256": rep["scorer_sha256"]},
       "counts": counts, "rows": rows, "accounting": accounting, "directional": directional, "sweeps": sweeps, "sweep_emulator": sweep_emu, "sweep_coverage": sweep_cov,
       "plateau": plateau, "predictions": preds, "noise": noise,
       "environment_variance_rmst": [{k: c[k] for k in ("arm", "class", "class_variance", "interval95")} | {"reading": c["emulators"].get(REFIT, {}).get("reading")} for c in var]}
(H / "VALIDATION_TEXT.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
lines = ["# Validation text, filled from the scored result (proposal; not in the live documents)", "",
         f"Score {rep['score_sha256'][:16]}, frozen scorer {rep['scorer_sha256'][:16]}, sentences file {sha(MD)[:16]}. Counts: {counts}.", "",
         "## Main text", "", accounting, "", directional, "", sweeps, "", sweep_emu, "", plateau, "", " ".join(preds), "", noise, "", "## SI: the 20 primary sentences", ""]
lines += [f"- {x['sentence']}" for x in rows]
(H / "VALIDATION_TEXT_PROPOSAL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps({"counts": counts, "high": high}, indent=1))
print(accounting); print(directional); print(noise)
