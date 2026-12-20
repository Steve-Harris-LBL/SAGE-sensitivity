# Manuscript sentences fixed before simulator validation: version 2
**Version 2, 2026-10-04T01:15:49.039818+00:00:** This is the current wording. Version 1 is retained unchanged. Only the two manufacturing-spread comparisons and their definition change, because the Asus scorer advanced during drafting. The new source was read as code, without executing it or reading validation results. The launch ordering still requires Asus acknowledgment.

Written by the DELL-17 sensitivity manuscript lane at 2026-10-04T01:13:18.151473+00:00. This is prospective wording, not a report of outcomes. Square-bracketed fields are to be filled mechanically from the final verified score and its source records. No simulator validation result or validation-location emulator prediction was read to write this document. Original campaign findings and the reviewer’s already-known objections informed the validation design and this wording; this is post hoc validation of the original analysis, not a claim that the whole study was preregistered.

The governing records are VALIDATION_PROTOCOL.md, its AMENDMENTS.md through 17:55, and the further requirements in FROM-DELL17-825 (holdout mapping control, block F, and the majority discrepancy condition). FROM-FAST-543 is the latest Asus status read at drafting: no validation fleet launched. DELL-17 has no LAUNCH_AUTHORIZED.json at drafting. Dropbox absence is not remote launch proof. Asus must acknowledge receipt and add these files to its pre-launch freeze to establish their order relative to launch. OUTCOME_SENTENCES_MANIFEST.json records source hashes and the local observations; it does not assert that the pending Asus code amendments are implemented.

## Rules that apply to every outcome

The primary set is exactly restricted mean service life, ten inputs, two scenarios, and the strict-refit emulator: 20 comparisons. Original-fit comparisons, other responses, rankings, signs, sweep emulator diagnostics and step tests are reported separately as secondary. Retain every comparison, including null, contrary, inconclusive and void results. Do not select an interpretation from the original emulator because it is more favorable than the refit.

Use the frozen locations, pairs, transforms, units, posterior draws and scoring rules. The outcome sentences do not change the scoring thresholds or launch scope. Do not substitute a favorable subset if a required run fails. Report the planned denominator, the valid denominator and every exclusion; an incomplete primary comparison remains unavailable unless a missing-data rule was fixed before launch. Genuine defects and corrections require a dated amendment and retained original outputs, not silent rewriting of these sentences.

All interpretation requires valid common streams, exact reproduction where required, and the known-answer emulator mapping control on the stored holdouts. A failed check gives no scientific verdict for affected comparisons. Distinguish a failure of the calculation from evidence against the scientific claim. Any unresolved optimization limitation of the strict refit stays visible even when a validation comparison is compatible.

These are pointwise posterior diagnostics, not 20 independent hypothesis tests or a familywise pass/fail test. We do not declare the campaign successful because a chosen number of comparisons falls inside its intervals. The “about two outside” heuristic presupposes calibrated marginal intervals and matching targets; the inputs share data, and finite environmental and fleet replication leaves sampling error. It is not a license to dismiss two adverse results. No multiple-testing-adjusted discovery claim is made from these readings.

Agreement at a few locations does not validate the aging laws for a field BESS, prove global ranking accuracy, or show that a weak coordinate may safely be fixed or set to zero. A claim of computational savings still requires its own accuracy-versus-runtime experiment.

## The primary reading and its sentence

For the same prespecified pairs, let S be the simulator mean absolute contrast or slope, and [L,U] the emulator’s central 90% posterior interval of that same statistic. For continuous inputs, divide by the actual normalized coordinate separation; for duration use the two-to-four-hour contrast without division by two hours. Average signed replicate slopes within a location before taking the absolute value, then average across the relevant locations. Report the posterior expected statistic and the absolute slope of the posterior mean separately; neither is a variance share.

- **Consistent:** L <= S <= U. Use the consistent sentence. This is compatibility, not equivalence or proof of sufficient accuracy.
- **Emulator high:** S < L under the frozen scorer. Use the high sentence and retain the finite-replication qualification; this is a design-specific diagnostic, not a calibrated estimate of an artificial fraction.
- **Emulator low:** S > U only where the requisite replicate design exists and the additional frozen discrepancy condition holds. For environment-replicated inputs, more than half the tested locations must have |z| > 2 using the environment standard error as required by FROM-DELL17-825. Three environments reduce sampling uncertainty; they do not eliminate the upward bias of an absolute sample mean.
- **Manufacturing spread:** E2 alone never permits “emulator low.” The primary interpretation uses the final scorer’s combined environment-and-fleet estimate at L0, L2 and L4, with its prespecified variance allowance and majority discrepancy gate, as defined in the version-2 amendment below. Report each fleet’s quality-draw mean and SD beside the slope. Environment repeats of one fleet are not a substitute. If the final scorer has not unambiguously fixed this branch before launch, report it as not concluded; do not choose the E2 or F reading after seeing the result. F is conditional on the sampled environment, and E2 is conditional on the sampled fleet; their combined estimate uses a partial crossing and is not an observed full crossing of three environments with three fleets.
- **Not concluded:** S > U with one environment, inadequate required replication, or failure of the permitted-understatement gate. State the specific prespecified reason. For a required block that never runs, use unavailable rather than promoting a secondary comparison.
- **Unavailable or void:** missing required records, failed validity checks, missing refit or unresolved scorer/design mismatch. Retain the entry in the list of 20; it is not consistent.

Calendar scale and price ratio use the six locations with three environments. Depth slope and efficiency use the three E2 locations, not all six as though each had replicates. Manufacturing spread uses the three locations with both E2 and F under the version-2 rule below. The remaining five inputs retain the six one-environment comparisons. Keep their different designs visible and retain the one-environment summaries as secondary. Block D pairs near training settings are never mixed into the new-location primary summaries.

Every primary sentence below has its own input and scenario. The corresponding machine-readable entries for this version are in PRIMARY_COMPARISON_SENTENCES_v2.json. For an ineligible “emulator low” row, the supplied sentence explicitly refuses that conclusion.

### 1. container temperature: static scenario

- **consistent:** “For container temperature under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For container temperature under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For container temperature under the static price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For container temperature under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for container temperature could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 2. discharge duration: static scenario

- **consistent:** “For discharge duration under the static price scenario, the simulator’s mean absolute two-to-four-hour contrast of restricted mean service life over 6 prespecified locations was [S] years, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For discharge duration under the static price scenario, the simulator’s mean absolute two-to-four-hour contrast of restricted mean service life over 6 prespecified locations was [S] years, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For discharge duration under the static price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For discharge duration under the static price scenario, the simulator value [S] years and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for discharge duration could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 3. rack-temperature gradient: static scenario

- **consistent:** “For rack-temperature gradient under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For rack-temperature gradient under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For rack-temperature gradient under the static price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For rack-temperature gradient under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for rack-temperature gradient could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 4. calendar-loss scale: static scenario

- **consistent:** “For calendar-loss scale under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For calendar-loss scale under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For calendar-loss scale under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 6 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For calendar-loss scale under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for calendar-loss scale could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 5. cycling anchor ratio: static scenario

- **consistent:** “For cycling anchor ratio under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For cycling anchor ratio under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For cycling anchor ratio under the static price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For cycling anchor ratio under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for cycling anchor ratio could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 6. cycling exponent: static scenario

- **consistent:** “For cycling exponent under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For cycling exponent under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For cycling exponent under the static price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For cycling exponent under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for cycling exponent could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 7. cycling depth-slope multiplier: static scenario

- **consistent:** “For cycling depth-slope multiplier under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For cycling depth-slope multiplier under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For cycling depth-slope multiplier under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For cycling depth-slope multiplier under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for cycling depth-slope multiplier could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 8. manufacturing-quality spread: static scenario

- **consistent:** “For manufacturing-quality spread under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **emulator high:** “For manufacturing-quality spread under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **emulator low:** “For manufacturing-quality spread under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **not concluded:** “For manufacturing-quality spread under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for manufacturing-quality spread could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 9. degradation-price ratio: static scenario

- **consistent:** “For degradation-price ratio under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For degradation-price ratio under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For degradation-price ratio under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 6 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For degradation-price ratio under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for degradation-price ratio could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 10. beginning-of-life efficiency: static scenario

- **consistent:** “For beginning-of-life efficiency under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For beginning-of-life efficiency under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For beginning-of-life efficiency under the static price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For beginning-of-life efficiency under the static price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned static-scenario comparison for beginning-of-life efficiency could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 11. container temperature: evolving scenario

- **consistent:** “For container temperature under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For container temperature under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For container temperature under the evolving price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For container temperature under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for container temperature could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 12. discharge duration: evolving scenario

- **consistent:** “For discharge duration under the evolving price scenario, the simulator’s mean absolute two-to-four-hour contrast of restricted mean service life over 6 prespecified locations was [S] years, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For discharge duration under the evolving price scenario, the simulator’s mean absolute two-to-four-hour contrast of restricted mean service life over 6 prespecified locations was [S] years, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For discharge duration under the evolving price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For discharge duration under the evolving price scenario, the simulator value [S] years and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for discharge duration could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 13. rack-temperature gradient: evolving scenario

- **consistent:** “For rack-temperature gradient under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For rack-temperature gradient under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For rack-temperature gradient under the evolving price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For rack-temperature gradient under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for rack-temperature gradient could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 14. calendar-loss scale: evolving scenario

- **consistent:** “For calendar-loss scale under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For calendar-loss scale under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For calendar-loss scale under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 6 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For calendar-loss scale under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for calendar-loss scale could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 15. cycling anchor ratio: evolving scenario

- **consistent:** “For cycling anchor ratio under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For cycling anchor ratio under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For cycling anchor ratio under the evolving price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For cycling anchor ratio under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for cycling anchor ratio could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 16. cycling exponent: evolving scenario

- **consistent:** “For cycling exponent under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used one environment and one fleet realization at each location.”

- **emulator high:** “For cycling exponent under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used one environment and one fleet realization at each location.”

- **emulator low:** “For cycling exponent under the evolving price scenario, a simulator value above the emulator interval cannot receive an “emulator low” verdict because this comparison has only one environment per location; it is reported as not concluded.”

- **not concluded:** “For cycling exponent under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for cycling exponent could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 17. cycling depth-slope multiplier: evolving scenario

- **consistent:** “For cycling depth-slope multiplier under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For cycling depth-slope multiplier under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For cycling depth-slope multiplier under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For cycling depth-slope multiplier under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for cycling depth-slope multiplier could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 18. manufacturing-quality spread: evolving scenario

- **consistent:** “For manufacturing-quality spread under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **emulator high:** “For manufacturing-quality spread under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **emulator low:** “For manufacturing-quality spread under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used the prespecified combination of separate environment and fleet replicates at each location, averaging the adjusted signed estimates before taking their absolute values.”

- **not concluded:** “For manufacturing-quality spread under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for manufacturing-quality spread could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 19. degradation-price ratio: evolving scenario

- **consistent:** “For degradation-price ratio under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For degradation-price ratio under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For degradation-price ratio under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 6 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 6 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For degradation-price ratio under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for degradation-price ratio could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

### 20. beginning-of-life efficiency: evolving scenario

- **consistent:** “For beginning-of-life efficiency under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, within the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, which is compatible with the emulator on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator high:** “For beginning-of-life efficiency under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, below the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, a diagnostic of overstatement on these tested pairs; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **emulator low:** “For beginning-of-life efficiency under the evolving price scenario, the simulator’s mean absolute finite-difference slope of restricted mean service life over 3 prespecified locations was [S] years per full normalized input range, above the strict-refit emulator’s 90% posterior interval [L, U] for the identical pairs, and [K] of 3 locations met the prespecified replicate-adjusted discrepancy condition, supporting the protocol’s diagnostic of understatement on this limited design; the comparison used three environment realizations of a fixed fleet at each location, averaging the signed slopes before taking their absolute values.”

- **not concluded:** “For beginning-of-life efficiency under the evolving price scenario, the simulator value [S] years per full normalized input range and strict-refit emulator interval [L, U] did not support a permitted directional conclusion because [prespecified reason]; emulator slope accuracy remains unresolved for this comparison.”

- **unavailable or void:** “The planned evolving-scenario comparison for beginning-of-life efficiency could not be interpreted because [missing block, incomplete run, failed stream/reproduction/model-mapping check, or unresolved scoring discrepancy]; it is reported as unavailable or void and was not counted as agreement.”

## The paragraph covering all 20 primary comparisons

Use this accounting sentence for every combination of outcomes:

“Of the 20 prespecified restricted-mean-service-life comparisons with the strict-refit emulator, [n_consistent] were compatible with its pointwise 90% intervals, [n_high] indicated emulator overstatement on the tested pairs, [n_low] met the additional conditions for an understatement diagnostic, [n_unconcluded] were not concluded, and [n_void] were unavailable or void; the complete input-by-scenario results and replicate designs are reported in Table [X].”

The five counts must sum to 20. Add exactly the applicable sentence below; the first one is never used for a partially complete set.

- **All 20 consistent:** “All 20 comparisons were compatible on the prespecified validation design, supporting these finite-difference predictions at the tested locations; this does not establish global derivative accuracy, resolve weak-input ordering, or validate transfer of the aging laws.”
- **One or more high or low, all comparisons interpretable:** “The directional discrepancies at [complete list of input–scenario pairs] limit quantitative interpretation of those effects, even though [n_consistent] other comparisons were compatible.”
- **Any inconclusive or unavailable, with or without directional discrepancies:** “The validation does not settle every primary comparison; the unresolved entries are [complete list and reasons], and no overall pass is assigned.”

These sentences accompany the original registered predictions and their held/failed/not-evaluable record. They do not replace it with a more favorable success criterion.

## Calendar-loss sweeps: simulator findings first

Apply these branches separately in each arm and response, then give the joint summary. Each complete arm has four settings of the other inputs, nine points per sweep, and 32 adjacent steps; both arms together have 64 steps. The spacing is one eighth of the normalized log-scale range. Report the actual step changes, each path’s total variation, and its signed endpoint change. No interpolation claim is made between evaluated points.

- **No rises in either response, complete design:** “Restricted mean service life and operating share did not rise in any of the 64 sampled calendar-loss steps across four settings in each scenario; this supports the anticipated direction on this grid but does not establish monotonicity between points or throughout the parameter domain.”
- **Rise in restricted mean only:** “Restricted mean service life rose in [n] of the 64 sampled steps, by up to [delta_years] years, whereas operating share did not rise on this grid; the sampled service-time increases rule out a universal nonincreasing service-time response under the tested conditions.”
- **Rise in operating share only:** “Operating share rose in [n] of the 64 sampled steps, by up to [delta_fraction] in fraction units, whereas restricted mean service life did not rise on this grid; the sampled share increases rule out a universal nonincreasing operating-share response under the tested conditions.”
- **Rises in both:** “Restricted mean service life and operating share rose in [n_life] and [n_share] of the 64 sampled steps, respectively, so a universal nonincreasing response is contradicted for both quantities under these tested conditions.”
- **Mixed arms:** “The no-rise result held on the sampled grid under [arm], while [response] rose at [settings and steps] under [other arm]; a no-rise result in one arm does not remove the counterexample in the other.”
- **Some modules live longer while aggregate responses do not rise:** “Although neither fleet response rose at [step], [n_modules] matched modules had longer capped service times, showing that aggregate nonincrease at that step does not imply nonincrease for every module.”
- **Incomplete or invalid:** “The planned sweep comparison was incomplete or failed [check]; [n_valid] of 64 steps are described, and the prediction covering all 64 is not evaluable.”

For an individual path, always report: “For [arm, setting, response], the sampled total variation was [TV] and the signed endpoint change was [NET] [units].” Equality between total variation and absolute net change is a property of those sampled points, not proof about unsampled points.

Secondary emulator sentences, chosen per arm/response/path:

- **Simulator no rise, emulator rises:** “At the same sampled points, the simulator showed no rise but the [original/strict-refit] posterior mean rose at [n] steps; those reversals were not supported by the matched simulator sweep.”
- **Simulator rises, emulator misses rises:** “The simulator increased at [steps], whereas the [original/strict-refit] posterior mean did not reproduce those increases, a directional discrepancy on the sampled path.”
- **Direction agrees:** “The [original/strict-refit] posterior mean reproduced the direction of [n_agree] of [n_steps] sampled changes; directional agreement alone does not establish their magnitude or interval calibration.”

Always add the count of simulator values within the stated predictive intervals, with denominator and nominal level; this is descriptive coverage on dependent sweep points, not a new holdout pass. A no-rise sweep never licenses the sentence “at least a third of the operating-share effect is artificial.”

## Plateau and boundary pairs

Block D has 24 margin-region pairs: four weak inputs at three simulator-selected settings in each arm. Read both restricted mean service life and operating share, retain exact differences, and state whether every module operates at both endpoints. Record P-VAL-2 at its original half-width 0.05 even if a later 0.01 pair is zero. Block G is triggered according to the frozen protocol, not by a favorable emulator prediction.

- **Both endpoints remain fully operating and both differences are zero at 0.05:** “At [arm, setting, input], every module remained operating at both endpoints of the 0.05-half-width pair, and the service-time and operating-share differences were exactly zero; the observed endpoints support a capped-response plateau for this tested pair.”
- **Every margin pair meets that condition:** “All 24 margin-region pairs had fully operating fleets at both endpoints and exactly zero differences in both capped responses at half-width 0.05.”
- **Zero differences but one or both endpoints are not fully operating:** “The two responses had equal endpoint values at [pair], but the fleets were not fully operating at both endpoints, so equality alone does not confirm the proposed capped plateau.”
- **Nonzero at 0.05, no valid 0.01 pair yet:** “The [response] difference at [pair] was [delta] at half-width 0.05, failing the zero-at-0.05 prediction for that pair; the narrower-step claim remains unresolved pending its prescribed 0.01 pair.”
- **Nonzero at 0.05, both responses zero and endpoints fully operating at 0.01:** “The wider pair at [pair] crossed a capped-response boundary, while the 0.01-half-width pair retained fully operating fleets and zero differences in both responses; the narrower sampled pair supports the plateau interpretation although P-VAL-2 at 0.05 failed.”
- **Nonzero at 0.01 in either response:** “At [pair], the [response] difference remained nonzero at half-width 0.01 ([delta] [units]), contradicting the zero-difference inference at the statistic’s step for that setting.”
- **Mixed settings or inputs:** “The sampled capped-response plateau held for [n_cap_zero] pairs, failed at the tested 0.01 step for [n_nonzero] pairs, and remained unresolved for [n_open] pairs; the complete outcomes are reported without discarding the contrary settings.”
- **Invalid or missing pair:** “No plateau verdict is assigned to [pair] because [failure or missing endpoint]; this is not counted as evidence for a zero response.”

**Limit on the “zero at 0.05 confirms 0.01” label:** report what was actually sampled. Equal capped endpoints at a wider spacing do not mathematically prove that every intervening point is capped when monotonicity is unproven. Thus the scorer’s “confirmed (zero at 0.05, the wider step)” is reported with the first sentence above, not as a measured zero at 0.01 or proof of a zero differential derivative. A measured 0.01 statement requires a 0.01 pair. This is a wording limit; it neither silently expands block G nor changes the registered 0.05 prediction.

At each valid tested pair, give the emulator’s expected absolute effect and the absolute effect of its posterior mean at the identical spacing, with the 0.01 emulator evaluation labelled as an emulator evaluation when the simulator was sampled only at 0.05.

- **Simulator zero, emulator expected absolute effect positive:** “The simulator difference was zero for the tested pair, whereas the [original/strict-refit] emulator assigned an expected absolute effect of [A] [units] and an absolute posterior-mean effect of [B] [units]; this distinguishes the emulator statistic from the observed finite difference at that pair.”
- **Simulator zero and emulator effects zero:** “Both the observed finite difference and the [original/strict-refit] emulator effects were zero at the tested pair; this agreement is local to the sampled pair.”
- **Simulator nonzero:** “The simulator effect at [pair] was [S] [units], beside an emulator expected absolute effect of [A] and absolute posterior-mean effect of [B] at the same spacing; a plateau explanation cannot be assigned to this nonzero simulator difference.”

Do not call the entire expected absolute effect “uncertainty” unless the posterior-mean effect is zero. On identical settings with exact expectations, A minus B is the Jensen gap; B can itself differ from the simulator. Do not extend a discrepancy measured at a selected pair to an artificial fraction over the whole input population.

Block D’s 32 boundary-region pairs remain secondary and separate from the primary new-location comparisons. Use: “Among [n_valid] prespecified boundary-region pairs, [n_nonzero] had nonzero [response] differences and [n_zero] had zero differences at half-width 0.05, illustrating [observed change/no observed change] near the selected boundary without estimating a population-wide boundary frequency.” Missing pairs and reasons must accompany this sentence.

## Step-size checks

For each tested arm, transition location and input, compare half-widths 0.01 and 0.02 with 0.05 by the frozen rule: each slope difference must be at most max(20% of the absolute 0.05 slope, 0.25 years per normalized range for service life or 0.01 fraction per normalized range for operating share).

- **Stable:** “For [arm, location, input, response], the slopes at half-widths 0.01 and 0.02 met the prespecified agreement tolerance relative to 0.05, supporting step stability over these three tested spacings.”
- **Unstable:** “For [arm, location, input, response], the slope at [half-width] differed from the 0.05 result by [difference], exceeding the prespecified tolerance [tolerance]; the coarse-pair result is not treated as validation of the statistic at the narrower step.”
- **Incomplete or invalid:** “Step stability was not concluded for [item] because [reason]; no stability claim is inferred from the emulator’s own step check.”

Report all arm/location/input/response results and their actual slopes, rather than selecting the most stable spacing after the run. Duration is a discrete contrast and receives no continuous-derivative claim.

## Environment-variance test, often called the weather test

Changing random_seed changes weather and price stochastic realizations together. Call this **environment-only variance with module identities fixed**, not isolated weather variance. Report static and evolving scenarios and the retired, transition and operating selection classes separately, with each location’s variance visible. The class labels were assigned from neighboring training records; report actual survival at the tested centres as well. Do not pool classes to dilute a nonzero variance with capped zeros.

At each location, five environments give the sample variance on the response’s modeled scale. Within a class, the stated 95% chi-square interval assumes independent approximately Gaussian realizations and a common variance across its two locations; capped or otherwise non-Gaussian responses can violate those assumptions. Report it as an assumption-dependent diagnostic, not assured coverage. Log-revenue quantities stay on their modeled log scale in this comparison. For service-life variance use years squared, and for operating-share variance fraction squared. The comparison is against the fitted noise constant; report the per-run module-sampling variance separately rather than claiming this establishes calibration of the full predictive interval.

Apply these sentences independently to every arm/class/response, with the strict refit first and the original fit labelled secondary:

- **Positive variance, lower interval limit exceeds the learned noise constant:** “For [response] under [arm] in the [class] selection class, the estimated variance across environments was [V] [variance units], with assumption-dependent 95% interval [L,U], whose lower limit exceeded the [original/strict-refit] learned noise constant [N]; that constant understates the measured environment variation by the prespecified diagnostic.”
- **Positive variance, lower limit does not exceed the constant:** “For [response] under [arm] in the [class] selection class, the estimated variance across environments was [V] [variance units] with assumption-dependent 95% interval [L,U], and the learned noise constant [N] was not below its lower limit; the prespecified test did not establish understatement, which does not demonstrate equality or full predictive calibration.”
- **Constant exceeds the upper interval limit, a descriptive refinement of the preceding branch:** “The learned noise constant also exceeded the interval’s upper limit for this class, a conservative comparison with this estimated component of variation under the stated assumptions.”
- **Exactly zero variance at every location in the class:** “All five environment realizations gave the same [response] at each tested location in the [arm, class] group, so the observed within-location variance was zero and no noise-calibration verdict was assigned.” If all modules survived at every realization, append: “The zero service-time variance occurred at the administrative cap; it does not establish that environment variability is absent elsewhere.”
- **One location zero and the other nonzero:** “The two locations in [arm, class] had variances [V1] and [V2], including a zero value; the pooled-within-class diagnostic is reported with its common-variance assumption and is not interpreted as evidence of homogeneous variability.” This accompanies the applicable positive-variance branch.
- **Missing, failed or insufficient replicates:** “Environment-only variability was not evaluated for [arm, class, response] because [reason]; this group supplies no evidence for the noise model.”

Joint accounting sentence: “The strict-refit noise constant fell below the lower diagnostic limit in [n] of [n_nonzero_valid] nonzero, interpretable arm-by-class comparisons for [response]; [n_zero] groups had exactly zero observed variance and received no verdict, and [n_void] were unavailable.” Retain the complete table and the other response-specific counts. Do not turn multiple unadjusted diagnostic comparisons into a global significance claim.

P-VAL-6 is separate from the noise-constant comparison:

- **Held:** “The sample standard deviation of restricted mean service life across five environments was below 0.5 years at all 12 tested location–scenario combinations, so P-VAL-6 held on this design.”
- **Failed:** “The sample standard deviation reached or exceeded 0.5 years at [n] of the 12 combinations ([complete list and values]), so P-VAL-6 failed.”
- **Not evaluable:** “P-VAL-6 was not evaluable for the full design because [reason]; the valid location-specific standard deviations are reported without a whole-design verdict.”

Neither outcome alone determines whether the noise constant is adequate: a value below 0.5 years can still exceed a small noise allowance.

## Registered predictions and changes to the paper’s claims

Report P-VAL-1 through P-VAL-6 exactly as registered, including failures. Use “not evaluable” where records or validity checks prevent the test; a surviving subset never earns a full-design held verdict. Preserve their original reference model, locations and 0.05 step. In particular, P-VAL-4 and P-VAL-5 use the registered one-environment summaries even when the primary interpretation uses replicate averages.

- **P-VAL-1 held/failed:** “Both stored fleets were reproduced byte for byte, so P-VAL-1 held.” / “The [arm] reproduction differed from its archived fleet table, so P-VAL-1 failed and the affected validation was stopped pending diagnosis.”
- **P-VAL-2 held/failed:** “All 24 prescribed pairs had zero differences in both capped responses at half-width 0.05, so P-VAL-2 held.” / “At least one prescribed pair had a nonzero difference at half-width 0.05, so P-VAL-2 failed; its narrower-step outcome is reported separately.”
- **P-VAL-3 held/failed:** “Neither response rose in the 64 sampled sweep steps, so P-VAL-3 held on that grid.” / “At least one sampled step raised a response, so P-VAL-3 failed; every rise and its size are reported.”
- **P-VAL-4 held/failed:** “The four prespecified leading inputs occupied the four highest simulator mean-absolute-slope ranks at the six A locations in both arms, so P-VAL-4 held for the registered one-environment diagnostic.” / “The prespecified leading group did not occupy all four highest simulator ranks in [arm(s)], so P-VAL-4 failed; the complete local rankings are reported.” Ties at the fourth-place boundary must be disclosed; a software tie-break is not evidence of a strict ordering.
- **P-VAL-5 held/failed:** “All eight weak-input comparisons lay below their original tabulated effects, so P-VAL-5 held for its registered local, one-environment summary.” / “The local one-environment value reached or exceeded the original tabulated value for [complete list], so P-VAL-5 failed; this comparison of a local diagnostic with the original whole-domain statistic does not by itself establish emulator understatement.”

A compatible validation permits only the restricted supporting statements above. Directional discrepancies require qualifying the corresponding quantitative effect; unresolved or void comparisons remain unresolved. Plateau agreement does not license deleting an aging term, sweep no-rise does not prove a derivative bound throughout the box, and a noise diagnostic cannot validate laboratory-to-BESS transfer. The final manuscript must continue to distinguish direct simulator evidence, emulator-based summaries, and physical validation.

## Version and launch discipline

This file, its primary-sentence JSON and its manifest are new DELL-17-owned files beside the Asus-owned protocol. No live manuscript, simulator, selected setting, seed, scoring threshold or launch file was changed by this writing task. Asus should freeze these exact files with the final scoring amendments before launch and relay the resulting hashes. Any later edit is an explicit dated amendment retaining this version. If launch precedes receipt, retain these files but label the wording as written after launch; never backdate the registration.

## Version-2 amendment: manufacturing-spread estimator in the advancing scorer

The scorer now forms, at each of L0, L2 and L4 and in each arm, d_adj = mean(d_e0f0, d_e1f0, d_e2f0) + mean(d_e0f0, d_e0f1, d_e0f2) - d_e0f0. Here d is the signed simulator finite-difference slope, e labels an environment realization, and f labels a fleet realization. It then averages |d_adj| over the three locations. This is the combination of two one-factor replicate means with the common observation subtracted once, not the F mean alone and not an observed average over all nine environment–fleet combinations. The five observed cells and both separate means must remain available in the result table.

The scorer uses s_env^2/3 + s_fleet^2/3 as the simulator variance allowance in z = (d_adj - emulator_mean_slope)/sqrt(emulator_slope_variance + variance_allowance). These two sample variances come from the separate three-member replicate series that share the reference observation. The code's allowance is reported as such; this wording does not certify it as the exact sampling variance of d_adj or claim that environment–fleet interactions have been measured by a full crossing. The known-answer/control review and justification of this allowance belong in the review of the final scorer before launch. If that review changes the estimator, record a new pre-launch wording amendment rather than selecting an estimator after its result is seen.

The two manufacturing-spread primary entries use S = mean |d_adj| and the emulator interval for the same three location-pairs. Consistent means S is inside that interval; emulator high means S is below it. Emulator low requires S above it, the E2 and F replicates, and |z| > 2 at a strict majority of the three locations. Otherwise the result is not concluded. Missing or invalid requisite data make that primary comparison unavailable. Agreement or a directional diagnostic remains conditional on this small, partially crossed design.

Use this additional manuscript sentence with either manufacturing-spread verdict: “For manufacturing spread, we combined the mean signed slope across three environments at one fleet with the mean across three fleets at one environment, subtracting the common reference slope once; this partial crossing supplies a replicate-adjusted diagnostic and does not directly measure the full environment-by-fleet interaction.”

No other primary sentence, threshold, location, seed, sweep, plateau, environment-variance or registered-prediction rule changes in this version. This amendment supplies wording for the implementation that arrived after version 1; it is not a new run or a claim that the final scorer has passed review.
