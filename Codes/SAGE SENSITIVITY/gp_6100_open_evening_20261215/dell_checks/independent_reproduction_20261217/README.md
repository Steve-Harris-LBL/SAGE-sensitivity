# Independent reproduction of the revised evolving-price values (DELL-17 second reader, 2026-12-17)

Run on DELL-17 with `_env\dv\Scripts\python.exe` (scipy 1.18.0). Written from the manuscript's own definitions
(main Eq. 1, Sections 2.3-2.5, SI S2, S5, S6, S8, S10, S11, S14), the raw records, the design files and the
validation protocol and amendments. I did not read or import any project scoring code (`score_open_evening.py`,
`score_validation.py`, `score_refit.py`, the revision-number or manuscript-revision scripts, `_ops` scorers), did not
load a pickled model, did not fit anything and ran no simulation. The two project score files were opened only
after all own numbers existed, for Task 4.

## How

- Fleet responses recomputed from every 100-module table (`ir_common.fleet_responses`). They match every stored
  summary to 1e-14 relative.
- Own Gaussian-process posterior (`ir_gp.py`): Matern-3/2, anisotropic, rebuilt from the stored hyperparameters,
  the design coordinates mapped to the unit cube by Table 1 (logs for the three log inputs, duration 0/0.5/1),
  measured sampling variance plus the fitted constant for the three service-time responses, prior mean = mean of
  y. Known-answer check: at the 60 holdouts it returns the stored posterior means to 2e-12 and the stored latent SDs
  to 1e-13 for all 24 final models, new and October (`GP_VALIDATION.json`).
- Effect settings: scrambled Sobol, d = 10, seed 20260930, duration snapped by floor(3u)/2. This reproduces the stored
  posterior-mean effects to 1e-13, which identifies the settings. round(2u)/2 does not reproduce them.
- Posterior-draw statistics (Table 2, S3-S6, the S9 emulator column) are reproduced as their exact expectation
  (folded-normal mean) or with 4,000 to 200,000 draws, plus my own seeded 200-draw run. The project's draw stream
  was not used, so the last printed digit of those values cannot be reproduced exactly here. They are scored
  `yes_within_mc` when the difference is within half a printed unit plus 3 Monte Carlo SD of an estimate with the
  project's draw count.

Scripts: `ir_sim_tables.py` (Table 3, 3.3 prose, pairing, 21:00 shares), `ir_gp.py`, `ir_table4.py`,
`ir_effects.py` (Table 2, S3-S8), `ir_rank_mc.py`, `ir_s9.py`, `ir_s9_emulator.py`, `ir_shape.py`,
`ir_sweep.py`, `ir_compare.py` (printed against mine), `ir_s9_design.py`.

## Result for the revised documents (`REPRODUCTION.json`)

The run checked 356 evolving values in Tables 2, 3, 4, S3 to S9, the abstract, Section 3.3, and also Sections 3.1, 3.2 and 3.5. The 10 design-text cells of S9 are handled separately below.

| | count |
|---|---|
| agree exactly at printed precision | 300 |
| agree within Monte Carlo error (posterior-draw values whose exact last digit depends on the project's draw stream) | 56 |
| disagree | 0 |
| not reproducible here at all | 0 |

The 56 are 35 effects in Table 2 and S3 to S6, 2 rank intervals and 19 S9 emulator means or limits, plus the 0.533 that appears twice in Section 3.1.
- S5 cycling depth slope interval printed [8, 10]: my 200 draws give [8, 9]. 67 of 100 independent 200-draw sets give [8, 10].
- S6 manufacturing spread interval printed [8, 8]: my 200 and 4,000 draws give [8, 9]. 37 of 100 independent sets give [8, 8].
- S9: for the four replicated inputs, the printed emulator means sit 0.003 to 0.007 above the exact expectation.
  Several interval ends differ by 1 to 2 MC SD of a 2,000-draw estimate. The October control shows the same offsets,
  which is what one draw seed reused across both vintages would produce.
- The readings (14 consistent, 6 emulator high) are unchanged by these differences.

## Known-answer control on October (`CONTROL_OCTOBER.json`)

The same code was run on the October evolving runs, the fits `first_block_refit_tight_20261003_171442` and the October
backup documents. It checked 348 values: 285 agree exactly, 63 agree within MC, 0 disagree. The October draw-dependent
mismatches are of the same kind. One is the S6 point ranks of price and spread, printed 9 and 8. The stored effects are
1048.7 and 1050.2, both "1.05" as printed; my expectations reverse them, and 4 of 100 independent draw sets reproduce
the printed order. Another is the S3 ranks of price and efficiency, printed 9 and 10, which 100 of 100 independent sets reproduce. So the code
reproduces October to the same standard, and the agreement on the new values is evidence.

## Table S9 design column (`TABLE_S9_DESIGN.json`)

The printed column is correct for all 20 rows, static and evolving.

- Every input has single-environment pairs at all six block-A locations. The scored files' `locations: 6` counts these,
  for the one-environment statistic.
- Calendar-loss scale and degradation price have three environments at all six locations (block E).
- Cycling depth slope, efficiency and manufacturing spread have three environments only at L0, L2 and L4 (block E2).
  Spread also has two extra fleets there (block F).
- For those three inputs the printed simulator value is the mean over those three locations. Measured in both arms,
  only the three-location value reproduces the print:
  - Evolving depth slope: 0.1625 over three locations (printed 0.162), 0.5445 over six.
  - Static depth slope: 0.1681 (printed 0.168), 0.5105 over six.
  - The same holds for efficiency and spread.
- The scored files list these locations in `locations_with_three_environments`, three entries.

The correct counts are therefore:

| Inputs | Locations | Environments | Fleets |
|---|---|---|---|
| temperature, duration, rack gradient, cycling-loss ratio, cycling exponent | 6 | 1 | |
| calendar-loss scale, degradation price | 6 | 3 | |
| depth slope, efficiency | 3 | 3 | |
| manufacturing spread | 3 | 3 | 3 |

The single-environment pairs of those three inputs at L1, L3 and L5 exist but do not enter the printed values. A reader
of the scored file needs to know that its `locations` field describes a different statistic.

## Other checks made on the way (same files)

- Pairing of the 660 new evolving fleets with the static fleets: identical ids, seeds and rack positions in 660.
  Quality draws are identical in 555, and the other 105 differ by at most 9.3e-14. SI S7 says 555 and less than 1e-13.
- Days whose best discharge block ends after 21:00: 69.5% to 82.0% per fleet, the same over the 600 training fleets and over all 660.
- Holdout counts in Section 3.5 (evolving): 7 average-service predictions above 25, 7 fifth-percentile predictions above 25, 21 operating-fraction predictions outside [0, 1]. The sd model gives 8 negative predictions, as SI S5 says.
- Table 4 error uses the SD with ddof 1. With ddof 0 the evolving holdout error for average service would print 0.063, not 0.062.
