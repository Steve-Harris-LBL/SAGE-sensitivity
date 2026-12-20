# Revision numbers for the open-evening rerun (2026-12-17, DELL-17)

These are the new values for every in-scope entry of `../revision_inventory_20261217/INVENTORY.json`. An entry is in scope when `needs_recompute` is true and `depends_on_step3` is false: 194 entries, the inventory's 156 `derived_preview` entries plus 38 with no value. Each value was produced by the same code that produced the October value, re-pointed at the new evolving runs and fits. The static inputs are unchanged.

Before any script was used on new inputs, the identical wrapper was run on the October inputs and compared with the stored October output (the known-answer control).

Constraints observed:

- No Gaussian process was fitted and no SAGE simulation was run.
- No `.docx`, registry, ledger, relay or ticket file was written.
- No existing script was changed. Re-pointed copies carry the suffix `_oe_20261217`, and their originals' sha256 are in `DATED_COPIES.json`.

## Files

| File | Contents |
|---|---|
| `NEW_VALUES.json` | One record per in-scope n: old_value, new_value (read back by code from output_file at json_path), printed_new, script, control_passed, changed_at_printed_precision |
| `CONTROLS.json` | Every October known-answer control, by family, plus the dated-copy record |
| `registry_rows_candidate.json` | 179 candidate 15-column rows (`oe_rev_<doc>_<n>`), **not appended** |
| `CLAIMS_FITFACTS.json`, `validation/FAMILY_RESULTS.json` (`claim_2`) | The four flagged-claim checks with their numbers |
| `ASSEMBLY_SUMMARY.json` | Counts produced by `assemble_oe_20261217.py` |
| `fitfacts/`, `refitcompare/`, `validation/`, `shape_collapse/`, `runs/` | Wrappers, dated copies, logs, outputs and each family's `FAMILY_RESULTS.json` |

Paths are written in the on-disk spelling `SAGE SENSITIVITY/...`. The registry uses both spellings, and on Windows they name the same folder.

## Counts

| Count | Value |
|---|---|
| In-scope entries | 194 |
| Computed with a new value | 179 (fitfacts 75, shape_collapse 42, validation 28, runs 18, refitcompare 16) |
| Computed entries whose October control passed | 179 of 179 |
| Script-level known-answer controls | 26 run, 26 passed, 0 failed |
| Changed at printed precision | 82 |
| Skipped | 14 |
| needs_compute_elsewhere | 1 |

The 14 skipped entries:

- **Text changes about the 21:00 limit (9):** main 10, 11, 88, 90, 93, 95, 174; SI 403 and 182.
- **Figure redraws (3):** SI 222, 404, 405.
- **498:** a text change. The caveat describes October's cool evolving timing overlap, and the new cool run is a different run.
- **323:** the independent table reproduction compares the printed tables with a recomputation. The tables have not been regenerated yet, so there is nothing to reproduce.

The one needs_compute_elsewhere entry is 216. Continuing the registered-rule optimizer is L-BFGS-B fitting, which is not allowed here.

## Control tolerances (read before trusting any "passed")

Most controls reproduced the October outputs exactly or to a relative difference of 1e-9. Three controls of the **strict** archive did not:

- `fit_models.py` on the October strict archive: 2,791 values compared, 711 not bit-identical, 37 beyond a relative 1e-9, and none beyond 1e-6. The largest relative difference is 9.0e-8; the differences sit mainly in `mc_se` and `signed_mean_effect`.
- `text_facts.py`, which inherits from `fit_models.py`: 122 not bit-identical, 1 beyond 1e-9 (largest 1.1e-9).
- `v3_part_B_on_refit.py` on the October strict archive: 741 not bit-identical, 23 beyond 1e-9 (largest 8.8e-9).

These are floating-point differences in posterior computations on the strict-refit models. The registered-rule controls of the same scripts are bit-identical.

These three controls are recorded as passed at a relative tolerance of 1e-6, and each records its count beyond 1e-9. A difference of one unit in a rank, count or flag is far beyond 1e-6, and booleans and strings are compared exactly. In addition, every October printed value derived from these outputs was reproduced exactly at its printed precision (the per-entry derivation controls).

## Entries a reviewer must read before using

- **Main 52, already wrong in October.** The text says a higher degradation price lowers revenue per year of service, with no arm named. The evolving mean signed slope is positive in the October fit (+440.46 per full range) and the new fit (+491.32); static is negative (-4,862.73). The script output is trusted, and the text has been wrong since October.
- **SI 191, selection rule undetermined.** The October text gives no threshold. Any gap threshold between 0.844 and 7.79 units reproduces "8 to 104; eight". The new evolving log revenue per service year gap of 1.29 falls inside that interval, so the rule decides the new value:
  - a threshold of 1 unit gives "1.3 to 104; eight";
  - a threshold of 5 units gives "18 to 104; seven".

  Both differ from the October text. The reviser must choose the rule and state it.
- **Main 106 and SI 314, pairing.** The module ids, asset seeds and rack positions are identical in all 660 pairs. The quality draws differ by at most 9.3e-14 (z) in the 105 pairs run on Lawrencium, so "identical" holds bit-for-bit in only 555 pairs.
- **Main 160 and SI 473, measured SDs.** See flagged claim 2. Also, the October largest single-location SD was already 0.0113. "Below 0.01" held in October only for the class-pooled SD.
- **SI 477, outside this scope.** "A few hundred-thousandths of a square year" is not in the inventory's in-scope set. The new maximum class variance is 1.10e-4, about eleven hundred-thousandths.

## The four flagged claims

1. **Revenue per year of service: duration ranks first with evolving prices. FAILS.**
   - October strict fit, main statistic A: duration first (21,188), calendar-loss scale second (17,811).
   - New strict fit: calendar-loss scale first (34,047), duration second (32,111). The 90% rank intervals are [1, 1] and [2, 2].
   - The registered-rule fit gives the same order (33,874 against 32,284).
   - The mean-prediction statistic B still puts duration first.
   - Source: `fit_models.py` effects_reproduction.
2. **"Standard deviations below 0.01 year" (main 261, SI 473). FAILS.**
   - October used the class-pooled SD, whose largest value was 0.00847 (evolving retired).
   - New evolving retired: 0.01048 (variance 1.099e-4 square year). Static is unchanged (0.00674 and 0.00343); new evolving transition is 0.00519.
   - Source: the validation family's `claim_2`, `score_validation.py`.
3. **A higher degradation price lowers revenue per year of service, evolving prices. FAILS in both the October and the new fits.** The mean signed derivative per full range is:

   | Fit | October | New |
   |---|---|---|
   | Strict | +440.46 (share of positive contrasts 0.78) | +491.32 (0.71) |
   | Registered rule | +515.71 | +802.72 |

   The claim holds only for static prices (-4,862.73, unchanged).
4. **SI 121 and SI 129.**
   - **SI 121, two best starts agree within 0.02 units: FAILS.** In the new strict refit, two of the six revenue and operating-share models exceed 0.02: evolving log revenue per service year (0.269) and evolving operating fraction (0.0615). October's largest gap was 0.0198.
   - **SI 129, holdout pass/fail unchanged under the registered rule: FAILS.** The new registered-rule evolving log-revenue model fails the coverage criterion (coverage 1.0, RMSE/SD 0.0558), while the strict refit passes (coverage 0.967, RMSE/SD 0.0552). In October, none of the 12 changed.

## How to rerun

Run every command from `Codes` with `_env/dv/Scripts/python.exe`. Use `_env/gpcam_env` for `fit_models` and `v3b`, which the wrappers call themselves.

1. `fitfacts/run_fitfacts_oe_20261217.py`, run with each of these in turn:
   - `--copies`
   - `--run b2|fit_models <set>`
   - `--text-facts control|new`
   - `--controls`
2. `refitcompare/run_refitcompare_oe_20261217.py`, run with each of these in turn:
   - `--b1`, `--sr`, `--v3b-copy`, `--v3b`, `--timing`
   - `--controls`
3. `fitfacts/derive_fitfacts_oe_20261217.py`
4. The forks' scripts in `validation/`, `shape_collapse/` and `runs/`
5. `assemble_oe_20261217.py`
