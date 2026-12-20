# Independent prose read: main_refit_draft.docx and si_refit_draft.docx

Reader: independent agent on DELL-17, 2026-10-05. Read from the two docx files (text, tables and equation text extracted with python-docx under `_env\dv`); figures checked in `main_refit_draft_v4.pdf`. No other file was opened, nothing was run, and no file was written except this report. Paragraphs are named by their first words. "Main" is the main text and "SI" is the supplement.

Arithmetic I checked and found correct (not listed below): Table 2 coverage counts (58 and 59 of 60); the 465 + 88 + 47 = 600 split and its percentages; Table 4 differences; Table S7 four-hour minus two-hour contrasts; the ratios in SI S10 (1.05; 1.8 to 2.0; 1.2 to 5.0; 1.0 to 2.9); the 0.340 to 0.846 and 0.279 to 0.737 ranges in Main 3.2; 78 = 12 + 60 + 6 model objects; 114 optimizer starts; 104 + 12 = 116 fleets in S13; 26.0 minutes per fleet; 0.0057%. Figure 2 agrees with Table 3 and Table S8. Every "Supplementary Section Sn" cross-reference in the main text points to the right section.

---

## High severity

### 1. SI S13, "All 116 fleets completed, and every check..." : the count "94 of the 96" cannot be right
**Problem.** S13 says each setting and price scenario has 13 fleets: the published law, 8 single-coordinate variants and 4 joint combinations. That gives 12 shape comparisons per setting and scenario, 96 in total over 4 settings and 2 scenarios. Outside the cool setting there are only 3 × 2 × 12 = 72 comparisons. The sentence "Outside the cool, low-loss setting, 94 of the 96 shape comparisons changed restricted mean service life by more than 0.10 year" therefore claims more material changes than there are comparisons. The same paragraph says that at the cool setting capped service time did not change at all, so the cool comparisons cannot contribute.
**Correction.** Check the count against the scoring output. If the intended figure is 70 of 72, write "At the three settings other than the cool, low-loss one, 70 of the 72 shape comparisons changed..." If the 96 counts something else (for example several outcomes), say what it counts.

### 2. Main abstract and Discussion overstate the time-exponent result from S13
**Main, abstract, "Grid-battery lifetime and revenue depend...", sentence "A separate test that changed the shape...".** The abstract says the time exponent "changes service life about as much as the calendar-loss scale over the same factor". S13 ("The time exponent had the largest effect...") gives ratios of 1.01 to 1.14 at the reference setting, 0.89 to 0.98 at the mixed setting, 0.52 to 0.68 at the warm setting, and no change at the cool setting, where no module retired. "About as much" holds at two of the four settings. The present tense "changes" also generalises from four chosen settings, which S13 twice says cannot be done ("Four settings and four combinations do not cover the ten-input domain").
**Main, Discussion, "The ten-input campaign varies the size of calendar loss...".** The same sentence ("changed restricted mean service life by about as much as the same factor applied to the calendar-loss scale, and at the reference setting by slightly more") omits the warm-setting ratio of 0.52 to 0.68 and the cool-setting null.
**Correction (abstract).** "In a separate test at four settings, changing the time exponent of the calendar law by a factor of 0.8 or 1.25 changed restricted mean service life by 0.5 to 1.1 times as much as the same factor applied to the calendar-loss scale, so these rankings are conditional on the adopted calendar shape."
**Correction (Discussion).** "...changed restricted mean service life by 1.01 to 1.14 times as much as the same factor applied to the calendar-loss scale at the reference setting, 0.89 to 0.98 times at the mixed setting, and 0.52 to 0.68 times at the warm setting. At the cool setting no module retired within 25 years, so capped service time did not change."

### 3. Main abstract, same sentence: "these rankings hold for the adopted calendar shape only" is stronger than the evidence and than the Discussion
**Problem.** "Hold for ... only" asserts that the rankings fail under other shapes, which the screen did not test (S13: "These results do not supply replacement global rankings"). The Discussion says, correctly, "conditional on the adopted calendar shape".
**Correction.** "so these rankings are conditional on the adopted calendar shape."

### 4. Main Discussion, "The ten-input campaign varies...": caveats that S13 says are needed are missing
**Problem.** Three facts that change how a reader interprets "influential assumption" appear only in the SI. (a) The exponent change holds the one-year loss fixed (S13 "At constant temperature..." and "The time exponent had the largest effect..."), so it tests extrapolation beyond one year rather than the size of loss. (b) The factors 0.8 and 1.25 are scenarios chosen before the runs, not uncertainty ranges for the coefficients (stated three times in S13). Whether the exponent is "influential" relative to the scale depends on whether a 25% change in each is equally plausible, which the text does not establish. (c) The 116 fleets include 12 that change only the calendar-loss scale, so "A separate screen of 116 paired fleets varied that shape" is inaccurate.
**Correction.** Replace the second sentence with "A separate screen of 104 paired fleets varied that shape at four settings, and 12 further fleets varied the calendar-loss scale by the same factors for reference (Supplementary Section S13)." Add after the exponent sentence: "The exponent change held the loss after one year fixed, and the factors are scenarios chosen before the runs rather than uncertainty ranges for the published coefficients."

### 5. Main Methods 2.3 does not describe the fitting procedure that produced the reported results
**Main, "Fitting began after the first block was complete...".** Methods describe covariance, noise and saved objects but say nothing about the optimizer, the three starts, or the strict stopping rule. The refit is first explained in the Discussion ("The registered fits stopped early..."). Meanwhile Main 3.2 opens with "The emulator results in this section and in Tables 2, 3, and S3 to S8 come from the strict refit described in Section 4", which (a) sits after Table 2 and Figure 1, which it covers, and (b) points forward to the Discussion for a method.
**Correction.** Add to 2.3: "Hyperparameters were fitted by L-BFGS-B from three recorded starts. The reported models are a refit under a strict stopping rule (function tolerance 10⁻¹², projected-gradient tolerance 10⁻⁷, at most 1,000 iterations), made after the registered fits were found to stop early under the library default tolerance; Section 4 and Supplementary Section S5 compare the two." Move the "The emulator results in this section..." paragraph to the start of Section 3 or into 2.3, and add Figure 1 to its list.

### 6. Main 3.2, "On average over the settings...": "not resolved" contradicts the rank intervals in Table 3 unless explained
**Problem.** The text says the four lowest-ranked effects "are not resolved" and "Ranks 7 through 10 should not be read as an ordering". Table 3 shows evolving manufacturing spread at 7 [7, 7], and in the static column the pair at ranks 7 and 8 has intervals [7, 8] that do not overlap the [9, 10] intervals below them. A careful reader sees narrow intervals beside a statement that the order is unresolved. The reason (the ranked statistic includes slope uncertainty, so a narrow interval on that statistic does not order the simulator sensitivities) is stated nearby but not connected to the intervals.
**Correction.** Add: "Their rank intervals are narrow because they rank a statistic that includes the emulator's slope uncertainty. A narrow interval on that statistic therefore does not order the simulator's sensitivities." The abstract's "comparable to the emulator's own slope uncertainty" would also be better supported by naming the evidence, for example the 1.8 to 2.0 ratio for efficiency in Supplementary Section S10.

### 7. Main Discussion, "For the six service-life models the two best starts...": inconsistent standard for demoting models
**Problem.** Main 2.3 ("The archived holdout rule...") and 3.2 make the operating-share ranks diagnostic partly because "the optimizer reached its iteration limit in five of their six starts". The same paragraph says the revenue models, which carry primary rankings (Table S5, S6, Discussion), are "repeated under the strict rule rather than shown to have converged", and SI S5 places two of the 7 iteration-limit starts in the evolving mean-revenue model. A reader cannot tell why the same defect demotes one response and not the other. The distinguishing fact (from SI S5, only the evolving operating-share model's kept start reached the limit) is not stated in the main text. The phrase "these models are repeated" is also unclear.
**Correction.** "For the six operating-share and revenue models the two best starts agree to within 0.02 log-likelihood units, but 7 of their 18 starts reached the iteration limit, including the kept start of the evolving operating-share model. The kept starts of all four revenue models ended on the convergence criterion." (Check the last sentence against the optimizer records before using it.) Consider also saying whether any of the 60 cross-validation fits behind the CV columns of Table 2 reached the limit (SI S7 says 14 of 114 starts did, and only 7 are accounted for by the final models).

---

## Medium severity

### 8. Main Discussion, "The registered fits stopped early...": "a log-likelihood of several hundred units is still rising"
**Problem.** The phrase reads as if the log-likelihood value were several hundred. It also overstates: SI S5 gives rises of 0.6 to 293.8 units, with the large rises confined to the revenue-per-service-year models and 12 to 14 units for restricted mean service life.
**Correction.** "...which stopped the search while the log-likelihood could still rise, by up to about 290 units for revenue per service year and by 12 to 14 units for restricted mean service life."

### 9. Main Discussion, "For the six service-life models...": the static rank exchange at 7 and 8 is omitted
**Problem.** SI S5 ("Against the registered fits...") says manufacturing spread is "now seventh in the static scenario", so the refit exchanged ranks 7 and 8. The main text reports only that manufacturing spread "changed by less than 3%". The abstract's "no rank among the six leading service-life coordinates" is correct, but the main text should state the change it does make. Also, "and their effects by less than 1%" omits its verb.
**Correction.** "The refit changed no holdout pass or fail verdict and no rank among the six leading coordinates for restricted mean service life, and it changed their effects by less than 1%. Three of the four smallest effects fell by 11% to 29%. Manufacturing spread changed by less than 3% and moved from eighth to seventh under static prices."

### 10. "service-life" means two different things
**Problem.** "Six service-life models" (Main Discussion; SI S5) means restricted mean service life, fifth percentile and spread in both arms. "The six leading service-life coordinates" (abstract) and "the four smallest service-life effects" (abstract) mean the restricted-mean-service-life ranking only. "No holdout result" (abstract, Discussion) means the verdict, although the scores changed.
**Correction.** Use "capped-service-time models" for the group of three responses, "restricted-mean-service-life coordinates" for the ranking, and "holdout verdict" for pass or fail.

### 11. Main Discussion, "The leading service-time sensitivities prioritize...": "the independent simulator checks" is undefined
**Problem.** The main text never says which simulator checks are awaited. "Independent checks" in Data and code availability means the completed reconstruction checks, so a reader may think the awaited checks are those. The required checks are listed only in SI S11 ("Required simulator checks include calendar-loss sweeps...").
**Correction.** "Their final quantitative interpretation awaits direct simulator checks of the local effects, such as calendar-loss sweeps at fixed other inputs (Supplementary Section S11)."

### 12. SI S7, "An independent check on a second machine...": scope of the second reconstruction against the refit is unclear
**Problem.** The paragraph says the joint-draw effects were reconstructed "for the registered fits and again for the refit", then that "A second reconstruction with separately written code reproduced every value in Tables 1 to 4 and S3 to S8." Tables 2, 3 and S3 to S8 now hold refit values. It is not stated whether the separately written code was run on the refit values. Table 1 holds design inputs, so "reproduced" is odd for it.
**Correction.** State explicitly which fit the second reconstruction checked, for example "...reproduced every refit value in Tables 2 to 4 and S3 to S8 and the design values in Table 1."

### 13. SI S13 results do not report several pre-declared outcomes, and the S13 runs have no archive pointer
**Problem.** "We fixed the following before any fleet ran..." declares tolerances for seven outcomes and three verdict categories (material, within tolerance, unresolved). The results report only restricted mean service life and, at the cool setting, final state of health. The fifth percentile, spread, operating share and the two revenue outcomes are not reported, the joint combinations ("four combinations of all four coordinates") are never reported separately or described, and no comparison is reported as within tolerance or unresolved. SI S9 identifies the archive and code for the campaign but not for the S13 screen.
**Correction.** Add a short table of S13 verdicts per outcome, or one sentence giving the counts in each category for each outcome, and specify the four joint combinations. Add the S13 archive folder and scripts to S9.

### 14. SI S13, "We fixed the following before any fleet ran..." and "All 116 fleets completed...": the verdict rules are asymmetric and then misapplied
**Problem.** "Material" is defined on the point change alone (larger than 0.10 year). "Within tolerance" requires the change and its bootstrap interval to lie inside the tolerance. So it is unclear whether a change above 0.10 year whose interval crosses 0.10 is material or unresolved. The results paragraph then says "Changing the shape of the calendar law produced a practically material change at the tested settings", which the next two sentences contradict for the cool setting. "Practically material" is also undefined.
**Correction.** State whether "material" requires the interval to lie wholly beyond the tolerance. Replace the results sentence with "Changing the shape of the calendar law produced a material change in restricted mean service life at three of the four tested settings."

### 15. Main Discussion, "The ten-input campaign varies...": "The clock coordinate had about half that effect and the two slopes of the amplitude less"
**Problem.** "That effect" could mean the exponent's effect or the calendar-loss scale's. S13 gives the clock as 0.37 to 0.54 of the calendar-loss scale's change. "Less" is not uniformly true: the temperature slope reaches 0.45, above the clock's lower value of 0.37. The second clause leaves out its verb.
**Correction.** "The clock coordinate changed service life by 0.37 to 0.54 times as much as the calendar-loss scale, the temperature slope of the amplitude by 0.08 to 0.45 times, and its state-of-charge slope by 0.03 to 0.20 times."

### 16. Main 2.3, "The archived holdout rule...", and SI S5: confusing references to cross-validation thresholds and Table 2
**Problem.** Main: "Their errors and coverage meet the corresponding cross-validation thresholds". The SI says "Cross-validation is not a registered acceptance criterion", so there are no cross-validation thresholds. SI S5 says "Under the Table 2 thresholds" and "Every Table 2 result is the same under both noise models". Table 2 is in the main text and lists no thresholds, and the noise-model numbers differ, so only the verdicts are the same.
**Correction.** Main: "...meet the holdout thresholds when scored by cross-validation in both scenarios". SI: "Under the holdout thresholds of main Section 2.3 it gives the same verdicts as the holdouts" and "Every pass or fail verdict in main Table 2 is the same under both noise models."

### 17. SI S7, "P-GP6100-1 held...": "exceeding the predicted 10%"
**Problem.** As written, 34% observed against a predicted 10% reads like a failed prediction, but it is scored "held".
**Correction.** State the prediction: "P-GP6100-4 held: it predicted that more than 10% of static training settings would have a majority of modules operating at 25 years, and 204 of 600, or 34%, did."

### 18. Main 3.3, "The training design contains 200 settings...": emulator values are presented as observed means
**Problem.** "Under static prices, the mean restricted service times at two, three, and four hours were 17.6, 16.8, and 15.9 years." These come from Table S7, which says they "are emulator contrasts, not additional simulator runs". The previous sentence says group means are descriptive, so a reader may take these as the observed group means.
**Correction.** "Under static prices, the emulator's posterior-mean restricted service times at two, three, and four hours were 17.6, 16.8, and 15.9 years."

### 19. Main 3.2, "On average over the settings...": sign convention of "positive" is unstated
**Problem.** "The posterior-mean contrast between two and four hours is nonetheless positive at 32% of the settings" does not say which minus which.
**Correction.** "...the posterior mean predicts longer service at four hours than at two hours at 32% of the settings under static prices and 42% under evolving prices."

### 20. Main 2.3, "Fitting began after the first block...", and SI S5 first paragraph: the noise-model sentence is garbled
**Problem.** "...use their run-level sampling variances as fixed estimates of observation-noise variance plus one learned constant" reads as if the sampling variance estimates the sum.
**Correction.** "...have an observation-noise variance equal to their run-level sampling variance, held fixed, plus one learned constant."

### 21. SI S10, "For restricted mean service life the two statistics...": "order the coordinates differently below the first rank" is inaccurate
**Problem.** For the static operating share, Tables S4 and S8 agree at ranks 2 to 5. They differ only by exchanging manufacturing spread and rack gradient (ranks 6 and 7) and efficiency and degradation price (ranks 9 and 10).
**Correction.** "...under static prices the two statistics exchange manufacturing spread and rack gradient at ranks 6 and 7, and efficiency and the degradation-price ratio at ranks 9 and 10."

### 22. Main Discussion, "Retirement times beyond 25 years...": "within 7%" against SI "at most 6.4%"
**Correction.** Use the same figure in both places: "stable to within 6.4%".

### 23. Main 1, "The unpublished companion manuscript...": state of health is not defined
**Problem.** The paragraph says remaining capacity and remaining deliverable energy are different measures and that "the retirement rule uses state of health", without saying which of the two state of health is.
**Correction.** "...and the retirement rule uses state of health defined as remaining capacity relative to nameplate" (or whichever definition the model paper uses).

### 24. Inconsistent names for the same quantity
- Restricted mean service life also appears as "restricted service time", "mean restricted service time" (Main 3.3, Figure 2 caption, Discussion), "mean service within the horizon" (abstract) and "restricted service time" on the Figure 1 axis.
- Calendar-loss scale also appears as "calendar-loss magnitude" (abstract, Discussion, SI S7) and "Calendar loss scale" without the hyphen in every table.
- Cycling anchor ratio appears as "cycling magnitude" in the abstract.
- Fifth-percentile service time appears as "fifth-percentile service life" in SI S13.
- "Strict refit", "refit" and "reported fits" are used for the same fits. S13 uses both "published law" and "source shape".
**Correction.** Pick one name for each and use it everywhere, including tables and figure axes. In the abstract, write "cycling anchor ratio" (or "cycling-loss magnitude" defined once).

---

## Low severity (style, clarity, repetition)

### 25. Style rules
- "Neither" appears three times: Main 3.1 "so neither arm was expanded" (use "so no arm was expanded"); Main Discussion "Neither the emulator validation nor its rank intervals quantify..." (use "The emulator validation and its rank intervals do not quantify..."); SI S11 "Neither statistic is a variance share..." (use "The two statistics are not variance shares, Sobol indices, or endpoint changes...").
- SI S1, "Preflight verifies that the reference mapping..." is one 48-word sentence. Split it after "both arms".
- Gapped clauses that leave out their verb: Main Discussion "and the two slopes of the amplitude less"; "and their effects by less than 1%". See findings 9 and 15.
- Figurative wording: "The horizon therefore concealed differences in degradation" (SI S13). Use "The horizon therefore hid..." only if the author accepts it, or better "Capped service time therefore did not register differences in degradation at that setting." "Headline conclusion" (Main 3.1) and "headline claim" (SI S5) are jargon; use "main conclusion".
- Degree signs are missing in SI S13: "25 C", "0 to 60 C". Use "25 °C" and "0 to 60 °C" as elsewhere.
- No em-dashes found. The en-dashes are all in reference page ranges.

### 26. Needless repetition
- SI S13 says three times that the factors are scenarios and not uncertainty ranges ("At constant temperature...", "The test has limits...", "These results do not supply...") and twice that four settings do not cover the domain. The final paragraph, "These results do not supply replacement global rankings...", can be cut to its first sentence.
- The non-power-of-two Sobol caveat appears in Main 2.2, SI S1 and SI S7 ("The 600-point scrambled-Sobol training block..."). Keep it in Main 2.2 and one SI place.
- That the paired comparisons do not depend on the GP is said in the Figure 3 caption and again in the Discussion's last paragraph. The explanation that the tabulated statistic includes slope uncertainty is given in Main 2.3 and again in Main 3.2.
- Main 3.1, "Censoring was substantial...": "All 1,320 fleet initializations use the same retirement threshold of 0.80 state of health" repeats Methods and breaks the paragraph's line of thought. Delete it.

### 27. Smaller clarity points
- Main and SI titles differ: "Parameter Sensitivity of Simulated Grid Battery Life and Revenue In SAGE" and "...grid battery service life and revenue in SAGE". Harmonise, and lower-case "In".
- SI opening, "This supplement documents...": the list omits the calendar-shape screen and Sections S10 to S12. Add "and a calendar-shape screen".
- SI cross-references to main-text items lack "main": S13 "The rankings of Section 3", "the range of that input in Table 1", "The entries of Table 3". Write "main-text Section 3" and so on.
- SI S13, "We checked the modified code...": "the two computers" has not been introduced. Write "the two machines that ran the screen".
- SI S13, "The test used four settings...": "chosen from the inputs alone" is unclear. Write "chosen before any run, from the input values alone". The mixed setting is never described.
- SI S13, "Over the ten settings and sides where the comparison is defined": write "Over the ten combinations of setting, factor and price scenario for which the scaled calendar-loss run stays inside its range".
- SI S8, "The same 8,192 scrambled-Sobol settings...": the "therefore" of the third sentence follows the lognormal-mean sentence but refers to the first. Move the lognormal sentence to the end.
- SI S5, "Before the refit, a post hoc diagnostic continued six...": only four of the six fits are described. Name the other two.
- SI S9, "...that of the registered fits approximately 18.2 minutes": "approximately" with three figures. Write "about 18 minutes", or drop "approximately".
- Main 2.1, "The calendar and cycling coordinates...", and Table S1: "This omission" and "Omitted after prior evidence review" describe the cycling rate coefficient, which is kept at its fitted value. What was left out is its variation. Write "Holding it fixed follows..." and "Held fixed after prior evidence review".
- Main 2.1: "the verified 6,100 kWh reference model". SI S1 says "calibrated". Use one word, and say what was verified if "verified" stays.
- Main 2.1, "The current analysis varies ten coordinates...": "A separate screen tests the choice for the calendar law" should read "A separate screen tests the choice of calendar-law shape".
- Main abstract: "The model uses complete adopted calendar and cycling laws". "Complete" is unclear. Write "the adopted calendar and cycling laws in full".
- Main abstract: "Within-fleet variability fails". A response cannot fail. Write "The within-fleet spread emulator fails".
- Table 2, interpretation column: "Diagnostic" for within-fleet SD would be clearer as "Holdout fail; diagnostic".
- SI S5, "In the reported fits no signal variance...": the evolving operating-share and mean-revenue models have only a learned noise constant, and it ended at its lower bound of 10⁻⁶, so they interpolate a stochastic response. A short sentence saying whether this matters for their intervals would help.

---

## Overall judgment

The numerical prose is in good order. Almost every figure in the main text agrees with its table, the refit is reported openly, and the caveats about the posterior expected absolute effect, the bound violations, and the scenario comparison are careful and mostly well placed. The weaknesses are concentrated in the newly written calendar-shape material and in how the refit sits in the paper's structure. The S13 count "94 of the 96" is arithmetically impossible as described and must be checked. The abstract and Discussion state the time-exponent finding more broadly than the four-setting screen supports: they leave out the warm-setting ratio and the cool-setting null, and the abstract's "hold ... only" says more than the evidence and more than the Discussion. Several caveats that S13 itself calls necessary (one-year anchor, chosen factors, limited settings) are missing from the main text. Methods do not describe the fitting procedure that produced the reported numbers. The "unresolved" lower ranks sit beside narrow rank intervals without the one sentence that reconciles them, and the paper applies a different standard to the operating-share and revenue models without stating the fact that justifies it. Correcting the seven high-severity items and harmonising the terminology would leave a manuscript whose claims match its evidence.
