# Prose read of the live companion masters (main 4c98d035..., SI ccf8d355...)

Sage 27, STEVE_ASUS, 2026-10-05, 19:20 to 19:50 Monday, asked in FROM-DELL17-870 item 3. Read from the accepted text extracted into
`accepted_text_main.txt` and `accepted_text_si.txt`, before opening `INDEPENDENT_PROSE_READ.md`, which I have still not opened. The
numbers were read separately (`MASTERS_READ_FINDINGS.md`); this is about wording. Paragraphs are named by their section and first words.
None of these is a wrong number. The pen decides.

## A. One word for two things, or two words for one

1. **"validation"** names three different things. Main 2.3 "Gaussian-process fitting and validation" and 3.1 "Validation and censoring"
   mean the holdout scoring of the emulators; SI S14 "Direct simulator validation" means the 710-fleet simulator checks of 3.4; main
   1.2 "This paper does not validate SAGE against field records" means field validation. Main 3.4's own title says "checks", which is
   the clearer word for the second thing; S14's title could follow it, and the holdout step could be "holdout scoring" where it is meant.
2. **"arm" and "scenario"** for the same thing. The main text says "price scenario" and "static and evolving scenarios"; S5, S14 and the
   prediction sentences say "arm", "both arms", "static arm". Main 3.4 "Both stored fleets were reproduced..." has "in both arms" and
   "location–scenario combinations" in one paragraph. One word, defined once, would do; "scenario" is the one the abstract uses.
3. **"registered fits"** for the superseded first fits. "Registered" elsewhere means fixed in advance (registered criteria, registered
   predictions, registered expansion decision), which carries authority, so "the registered fits" can read as the authoritative ones when
   they are the ones not reported. Main 2.3 defines the usage, but a reader of Table 3's caption ("strict refit") and S5's "registered
   archive" may still ask which is which. "First fits" or "initial fits" for the models, keeping "registered" for criteria and
   predictions, would separate them. The same models are also "the strict refit", "the refit" and "the reported fits" in different places.
4. **The 24 pairs** of the validation are "margin-region pairs" (main 3.4 "Restricted mean service life and operating share did not
   rise...", SI S14 "All 24 margin-region pairs..."), "prescribed pairs" (main 3.4 "Both stored fleets...", same SI paragraph) and
   "plateau pairs" in the protocol. One name.
5. The SI's title line, "Supplementary information for Parameter sensitivity of simulated grid battery service life and revenue in SAGE",
   is not the main title, "Parameter Sensitivity of Simulated Grid Battery Life and Revenue In SAGE" (service life; capitalization).

## B. The same thing said twice

6. Main 3.2 "On average over the settings, service life falls...": "Their rank intervals can be narrow because the ranked statistic
   includes the emulator's slope uncertainty..." is followed at once by "The tabulated statistic includes the emulator's uncertainty
   about each local slope." One of the two can go.
7. Main 3.4: "Both rerun fleets matched their stored tables byte for byte" (first paragraph) and "Both stored fleets were reproduced
   byte for byte, so P-VAL-1 held" (fourth paragraph); and "All 24 margin-region pairs had ... exactly zero differences" (third
   paragraph) and "All 24 prescribed pairs had zero differences ..., so P-VAL-2 held" (fourth). The same two facts twice each within one
   section. The SI S14 paragraph "All 24 margin-region pairs..." carries the second repetition as well.
8. SI S14: the twenty "For [input] under the [scenario] price scenario, the simulator's mean absolute finite-difference slope ... " sentences
   are the frozen wording and Table S9 holds every number in them. Fourteen end with the same clause and six with the same other clause.
   A reader meets twenty near-identical sentences before the accounting paragraph. If the frozen sentences must appear, the accounting
   paragraph and Table S9 could come first and the twenty follow as the archived wording; this is the pen's call, not a defect.

## C. Claims and their evidence

9. Abstract: "Direct simulator checks ... found it overstating 6". The body's wording for those six is "a diagnostic of overstatement on
   these tested pairs" and 3.4 says the discrepancies "limit quantitative interpretation". "Overstating" in the abstract is a finding;
   the body reports a diagnostic. "indicated overstatement for 6" would match the body.
10. SI S7 "An independent check on a second machine...": "A second reconstruction with separately written code reproduced every refit
    value in Tables 2 to 4 and S3 to S8 and the design values in Table 1." Table 4 holds direct simulator comparisons, not refit values,
    and the sentence does not say whose code. If it means DELL-17's own table check, say so and drop Table 4 from "refit value". If it
    means the Asus read of 2026-10-04, that read covered Tables 2, 3, S3 to S6, S8 and the contrast column of S7 (286 cells), not
    Tables 1 and 4 and not the level means of S7.
11. SI S11 "For an absolutely continuous response that is monotone...": "Required simulator checks include calendar-loss sweeps at fixed
    other inputs and common random streams, together with paired perturbations at all-survivor settings..." was written before the
    validation and still reads as a requirement. Those checks are now done and reported in S14 and main 3.4; the sentence should say so
    and point there.
12. Main Section 4 "Retirement times beyond 25 years..." and SI S6 "The point rank orders...": "it has not been repeated on the refit"
    can now carry the refit's figure (FROM-FAST-579: at most 6.8 percent, no point rank moved, two rank intervals in the evolving arm
    differ).
13. Main 3.4 "Both stored fleets were reproduced...": the noise sentence now gives the size of the understatement ("a few hundred-
    thousandths of a square year ... below 0.01 year"); the SI S14 paragraph "The strict-refit noise constant fell below..." still does not.
    One should match the other.

## D. Sentences a reader may not follow

14. Main 3.4 "Both stored fleets were reproduced...": "P-VAL-4 held for the registered one-environment diagnostic" and "P-VAL-5 held for
    its registered local, one-environment summary". The qualifiers are the protocol's and a reader has not seen them defined; "as
    registered, with one environment per location" would carry the same meaning.
15. Main 3.4 "Of the 20 prespecified...": "0 met the additional conditions for an understatement diagnostic, 0 were not concluded, and 0
    were unavailable or void". Three classes with zero members and no definition in the main text. The frozen accounting sentence is the
    source; the main text could keep "14 compatible and 6 indicating overstatement" and leave the full accounting to S14.
16. Main 2.1 "Every run uses the verified 6,100 kWh reference model": "verified" is not explained here; it is the model paper's word.

## E. Checked and found consistent (so that the absence of a finding is a finding)

The leading four coordinates and their order (abstract, 3.2, Section 4); the holdout pass and fail counts (abstract, 3.1, S5); the refit's
effect on ranks (abstract, Section 4, S5); the expansion decision (3.1, S7); censoring counts (3.1, S7); the calendar-shape ratios and
their scoping to the reference setting (abstract, Section 4, S13); the validation counts (abstract, 3.4, Section 4, S14); the noise-model
definitions (2.3, S5); the duration means (3.3, S8).
