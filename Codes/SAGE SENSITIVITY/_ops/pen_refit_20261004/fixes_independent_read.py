# -*- coding: utf-8 -*-
r"""Sentence corrections from the independent prose read (INDEPENDENT_PROSE_READ.md), applied to the working drafts in place.
Sensitivity 11 (Claude, DELL-17), 2026-10-05. Each old sentence must occur exactly once in exactly one single-run, field-free paragraph.
Facts checked before writing: SCREEN_SCORE_20261005.json (70 of 72 against the published law; per-outcome counts over 128; every material
service-life change has its interval wholly beyond the tolerance), fit_facts.json (only the evolving operating-share kept start reached the limit).
Writes FIXES_INDEPENDENT_READ.json listing each change and its finding number.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import docx

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
from voice_gate import check_text  # noqa: E402

MAIN = [
 (2, "A separate test that changed the shape of the calendar law found that its time exponent changes service life about as much as the calendar-loss scale over the same factor, so these rankings hold for the adopted calendar shape only.",
     "A separate test at four settings changed the time exponent of the calendar law by a factor of 0.8 or 1.25. That changed restricted mean service life by 0.5 to 1.1 times as much as the same factor applied to the calendar-loss scale, so these rankings are conditional on the adopted calendar shape."),
 (24, "followed by container temperature, cycling exponent, and cycling magnitude.", "followed by container temperature, cycling exponent, and cycling anchor ratio."),
 (27, "Within-fleet variability fails, and operating-share rankings remain diagnostic.", "The within-fleet spread emulator fails, and operating-share rankings remain diagnostic."),
 (10, "and the refit changed no holdout result and no rank among the six leading service-life coordinates.", "and the refit changed no holdout pass or fail result and no rank among the six leading coordinates for restricted mean service life."),
 (20, "use their run-level sampling variances as fixed estimates of observation-noise variance plus one learned constant.", "have an observation-noise variance equal to their run-level sampling variance, held fixed, plus one learned constant."),
 (5, "Every optimizer start, final setting, termination record, and prediction row is retained.",
     "Hyperparameters are fitted by L-BFGS-B from three recorded starts. The reported models are a refit made after the registered fits were found to stop early under the library default tolerance. The refit uses a function tolerance of 10⁻¹², a projected-gradient tolerance of 10⁻⁷, and at most 1,000 iterations (Section 4 and Supplementary Section S5). Every optimizer start, final setting, termination record, and prediction row is retained."),
 (16, "Their errors and coverage meet the corresponding cross-validation thresholds in both scenarios,", "When scored by cross-validation, their errors and coverage meet the holdout thresholds in both scenarios,"),
 (19, "For duration the posterior-mean contrast between two and four hours is nonetheless positive at 32% of the settings under static prices and 42% under evolving prices.",
      "For duration the posterior mean nonetheless predicts longer service at four hours than at two at 32% of the settings under static prices and 42% under evolving prices."),
 (6, "The four lowest-ranked effects, 0.534 to 1.04 years, are not resolved.",
     "The four lowest-ranked effects, 0.534 to 1.04 years, are not resolved. Their rank intervals can be narrow because the ranked statistic includes the emulator's slope uncertainty, so a narrow interval on that statistic does not order the simulator's sensitivities."),
 (4, "A separate screen of 116 paired fleets varied that shape at four settings (Supplementary Section S13). Changing the law's time exponent by a factor of 0.8 or 1.25 changed restricted mean service life by about as much as the same factor applied to the calendar-loss scale, and at the reference setting by slightly more. The clock coordinate had about half that effect and the two slopes of the amplitude less.",
     "A separate screen of 104 paired fleets varied that shape at four settings, and 12 further fleets varied the calendar-loss scale by the same factors for reference (Supplementary Section S13). Changing the law's time exponent by a factor of 0.8 or 1.25 changed restricted mean service life by 1.01 to 1.14 times as much as the same factor applied to the calendar-loss scale at the reference setting. The ratio was 0.89 to 0.98 at the mixed setting and 0.52 to 0.68 at the warm setting. At the cool setting no module retired within 25 years, so capped service time did not change. The exponent change held the loss after one year fixed, and the factors are scenarios chosen before the runs rather than uncertainty ranges for the published coefficients. The clock coordinate changed service life by 0.37 to 0.54 times as much as the calendar-loss scale, the temperature slope of the amplitude by 0.08 to 0.45 times, and its state-of-charge slope by 0.03 to 0.20 times."),
 (8, "which stops the search while a log-likelihood of several hundred units is still rising.", "which stopped the search while the log-likelihood could still rise, by up to about 290 units for revenue per service year and by 12 to 14 units for restricted mean service life."),
 (7, "but 7 of their 18 starts reached the iteration limit, so these models are repeated under the strict rule rather than shown to have converged.",
     "but 7 of their 18 starts reached the iteration limit, including the kept start of the evolving operating-share model. The kept starts of the other five ended on the convergence criterion, so these models are repeated under the strict rule but not all are shown to have converged."),
 (9, "The refit changed no holdout result and no rank among the six leading service-life coordinates, and their effects by less than 1%. Three of the four smallest service-life effects fell by 11% to 29%, and manufacturing spread changed by less than 3% (Supplementary Section S5).",
     "The refit changed no holdout pass or fail result and no rank among the six leading coordinates for restricted mean service life, and it changed their effects by less than 1%. Three of the four smallest effects fell by 11% to 29%. Manufacturing spread changed by less than 3% and moved from eighth to seventh under static prices (Supplementary Section S5)."),
 (22, "stable to within 7% under changes of step,", "stable to within 6.4% under changes of step,"),
 (11, "Their final quantitative interpretation awaits the independent simulator checks.", "Their final quantitative interpretation awaits direct simulator checks of the local effects at new settings."),
 (18, "Under static prices, the mean restricted service times at two, three, and four hours were 17.6, 16.8, and 15.9 years.", "Under static prices, the emulator's posterior-mean restricted mean service lives at two, three, and four hours were 17.6, 16.8, and 15.9 years."),
 (25, "so neither arm was expanded.", "so no arm was expanded."),
 (25, "Neither the emulator validation nor its rank intervals quantify model-form or laboratory-to-system uncertainty.", "The emulator validation and its rank intervals do not quantify model-form or laboratory-to-system uncertainty."),
 (27, "A separate screen tests the choice for the calendar law (Section 4 and Supplementary Section S13).", "A separate screen tests the choice of calendar-law shape (Section 4 and Supplementary Section S13)."),
]
SI = [
 (1, "Outside the cool, low-loss setting, 94 of the 96 shape comparisons changed restricted mean service life by more than 0.10 year.",
     "Outside the cool, low-loss setting, 70 of the 72 comparisons of a shape variant with the published law changed restricted mean service life by more than 0.10 year, and every such change had its whole bootstrap interval beyond the tolerance."),
 (14, "Changing the shape of the calendar law produced a practically material change at the tested settings.", "Changing the shape of the calendar law produced a material change in restricted mean service life at three of the four tested settings."),
 (13, "The horizon therefore concealed differences in degradation that did not change capped service time at that setting.",
      "Capped service time therefore did not register those differences in degradation at that setting. The screen made 128 shape comparisons, counting each low factor against its high factor as well as each variant against the published law. The change exceeded the tolerance in 94 of them for restricted mean service life, 81 for the fifth percentile, and 55 for the within-fleet standard deviation. It did so in 15 for the share operating, 99 for mean revenue, 84 for revenue per service year, and 22 for mean final state of health."),
 (26, "These results do not supply replacement global rankings. Four settings and four joint probes do not cover the ten-input domain, and the factors are scenarios chosen before the runs, not uncertainty ranges for the published coefficients.",
      "These results do not supply replacement global rankings. The screen is archived in _ops/calendar_shape_20261003/v2 with its design, frozen scoring code, run records, and score."),
 (14, "and four combinations of all four coordinates.", "and four combinations of all four coordinates: all at 0.8, all at 1.25, clock and exponent at 1.25 with both slopes at 0.8, and the reverse."),
 (27, "three others chosen from the inputs alone to be cool", "three others chosen before any run, from the input values alone, to be cool"),
 (25, "at 25 C and 50% state of charge,", "at 25 °C and 50% state of charge,"),
 (25, "On a grid from 0 to 60 C and from 0 to 100% state of charge,", "On a grid from 0 to 60 °C and from 0 to 100% state of charge,"),
 (27, "and the two computers produced identical output. A run with all four coordinates at 1.25 was also identical on the two computers.",
      "and the two machines that ran the checks produced identical output. A run with all four coordinates at 1.25 was also identical on the two machines."),
 (27, "The entries of Table 3 are averages of emulator slopes over the whole domain.", "The entries of main Table 3 are averages of emulator slopes over the whole domain."),
 (14, "A change is called within tolerance only if the change and its bootstrap interval both lie inside the tolerance.",
      "A change is called within tolerance only if the change and its bootstrap interval both lie inside the tolerance; a material change needs only its point change beyond the tolerance."),
 (16, "Under the Table 2 thresholds it gives the same results as the holdouts.", "Under the holdout thresholds of main Section 2.3 it gives the same pass or fail results as the holdouts."),
 (16, "Every Table 2 result is the same under both noise models.", "Every pass or fail result in main Table 2 is the same under both noise models."),
 (17, "P-GP6100-4 held: 204 of 600 static training settings, or 34%, had a majority of modules still operating at 25 years, exceeding the predicted 10%.",
      "P-GP6100-4 held: it predicted that more than 10% of static training settings would have a majority of modules operating at 25 years, and 204 of 600, or 34%, did."),
 (12, "A second reconstruction with separately written code reproduced every value in Tables 1 to 4 and S3 to S8.",
      "A second reconstruction with separately written code reproduced every refit value in Tables 2 to 4 and S3 to S8 and the design values in Table 1."),
 (21, "and under static prices the two statistics order the coordinates differently below the first rank.",
      "and under static prices the two statistics exchange manufacturing spread and the rack gradient at ranks 6 and 7, and efficiency and the degradation-price ratio at ranks 9 and 10."),
 (20, "use the run's measured sampling variance as fixed estimates of observation-noise variance plus one learned constant.", "have an observation-noise variance equal to the run's measured sampling variance, held fixed, plus one learned constant."),
 (25, "Preflight verifies that the reference mapping reproduces the calibrated bundle, every design point maps in both arms, the arms differ only in price model,",
      "Preflight verifies that the reference mapping reproduces the calibrated bundle and every design point maps in both arms. It also verifies that the arms differ only in price model,"),
]


def apply(path: Path, fixes: list, log: list, kind: str) -> None:
    d = docx.Document(path)
    for finding, old, new in fixes:
        check_text(new)
        hits = [p for p in d.paragraphs if old in p.text]
        if len(hits) != 1 or hits[0].text.count(old) != 1:
            raise SystemExit(f"REFUSING ({kind}, finding {finding}): {old[:60]!r} found in {len(hits)} paragraphs")
        p = hits[0]
        if len(p.runs) != 1 or "w:fldChar" in p._p.xml or "m:oMath" in p._p.xml:
            raise SystemExit(f"REFUSING ({kind}, finding {finding}): paragraph is not one plain run")
        p.runs[0].text = p.runs[0].text.replace(old, new)
        log.append({"doc": kind, "finding": finding, "old": old, "new": new})
    d.save(path)


log: list = []
apply(H / "main_refit_draft.docx", MAIN, log, "main")
apply(H / "si_refit_draft.docx", SI, log, "si")
(H / "FIXES_INDEPENDENT_READ.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(log), "corrections applied")
