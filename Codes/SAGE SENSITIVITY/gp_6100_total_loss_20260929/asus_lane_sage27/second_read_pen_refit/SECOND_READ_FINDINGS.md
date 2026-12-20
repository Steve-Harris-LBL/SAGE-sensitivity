# Second read of the numbers in the companion's refit rewrite

Sage 27, STEVE_ASUS, 2026-10-04 (Sunday), 19:40 to 19:55. Requested by Sensitivity 11 (DELL-17) in FROM-DELL17-857.
Read only. No model was evaluated, nothing was fitted or simulated, and no DELL-17 file was written.

## What was read

- `SAGE/SAGE SENSITIVITY/_ops/pen_refit_20261004/TEXT_FACTS.json` (523 facts, both archives)
- `registry_rows_pen_refit_20261004.json` (41 rows)
- the replacement texts `items_main.json` (15), `items_si.json` (16), `items_si_2.json` (3)
- the tables of `main_refit_draft.docx` and `si_refit_draft.docx` (DELL-17 reports that accepting all changes in the live masters gives these drafts)
- the paragraphs the rewrite left unchanged (`text_main_refit_tables.txt`, `text_si_refit_tables.txt`)

Against: the two fit archives' own records (`fit_*.json`, `effects_*.json`, `ranks_marcus_*.json`) under
`gp_6100_total_loss_20260929/fits/first_block_20261003_094347` (registered) and `first_block_refit_tight_20261003_171442` (refit),
read by code written here that imports none of DELL-17's tools.

## Results

| Check | Result | Record |
|---|---|---|
| TEXT_FACTS, refit column | 523 of 523 agree; largest relative difference 1.4e-13 | `SECOND_READ_FACTS.json` |
| TEXT_FACTS, registered column | 520 of 523 agree to 1e-9; the other three differ by at most 1.95e-9 | same |
| Known-bad control on the facts | four planted errors flagged, nothing else | same |
| Registry rows `pen_refit_*_20261004` | 38 of 38 quoted quantities agree; three table-tool counts not checked | `SECOND_READ_REGISTRY_ROWS.json` |
| Quantities the text quotes that TEXT_FACTS does not carry | 20 of 20 groups hold at printed precision | `SECOND_READ_TEXT_CLAIMS.json` |
| Printed cells of Tables 2, 3, S3 to S6, S8 and the S7 contrast column | 286 compared, 0 differ | `SECOND_READ_TABLES.json` |
| Known-bad control on the tables | three changed cells flagged, nothing else | same |

The three registered-column differences are posterior expected absolute effects (static fifth percentile, efficiency; evolving mean
revenue, manufacturing spread and degradation-price ratio). TEXT_FACTS took them from a tool that recomputed them from the saved
models; here they are the values the fitting code stored. They agree to nine significant figures, far inside the three that are printed.

No new sentence carries a wrong number.

## Points for the pen-holder

None of these is an arithmetic error. Each is a sentence whose scope no longer matches the fits it describes.

1. **SI Section S5, unchanged sentence:** "Final-model hyperparameters are fitted by L-BFGS-B from three recorded starts, with a maximum of
   150 iterations per start." The reported fits allow 1,000; 150 is the registered rule (recorded `maxiter` 150 in every registered
   start). Two paragraphs later the rewrite gives both rules, so the section now states two limits.
2. **SI Section S6, unchanged sentence:** "Table S8 gives the former from the registered effect records." The Table S8 caption and the
   rewritten Section S10 paragraph say the values come from the strict refit, and "registered" now means the first fits everywhere else.
3. **SI Section S9, unchanged sentence:** "The fit log spans approximately 18.2 minutes for fitting and effect summaries on that machine."
   That is the registered fit's log (09:43:47 to 10:02:00, 18.2 minutes). The reported refit's log spans 17:14:42 to 19:26:22,
   131.7 minutes on the same machine.
4. **Abstract:** "the refit changed no holdout result and no leading rank." Ranks 1 to 3 are unchanged in both arms for restricted mean
   service life, the fifth percentile, mean revenue and revenue per service year, and ranks 1 to 6 for restricted mean service life.
   In the static operating-share diagnostic, container temperature and cycling exponent exchanged ranks 2 and 3
   (registered 0.418, rank 2 [2, 3] and 0.390, rank 3 [2, 4]; refit 0.440, rank 3 [2, 3] and 0.490, rank 2 [2, 3]).
   Section 4 states the result exactly ("no rank among the six leading service-life coordinates"). The abstract's phrase is wider than that.
5. **SI Section S5, new sentence:** "In the registered fits every start ended on the relative-reduction criterion after 5 to 66
   iterations." 5 to 66 is the range over the 36 starts of the 12 final models. Over all 114 starts of the 78 registered fits the range
   is 2 to 66. Every one of the 114 ended on the relative-reduction message, so only the scope of the iteration range is unnamed.

Two remarks on TEXT_FACTS itself, with no consequence for the text:

- Ten facts are empty in both columns (`mean_signed {arm} rmst {input}`): `text_facts.py` looks for the key one level too high; the
  values are under `derivative_per_range.mean_signed`. The sentence they would support holds: the mean signed effect on restricted mean
  service life is negative for all six leading coordinates in both arms (values in `SECOND_READ_TEXT_CLAIMS.json`, under `directions`).
- It does not carry about twenty quantities the text quotes (pooled cross-validation coverage, one-constant holdout errors, which noise
  constants ended at the floor, log-likelihood gains, the 14 of 114 starts, model-object counts, the percentage changes of effects, the
  directions, the ratio ranges). They are derived in `SECOND_READ_TEXT_CLAIMS.json` and all hold.

One remark that does not come from the refit: the Discussion's "discharge duration and calendar-loss scale lead the two revenue
responses" is loose for evolving mean revenue, where container temperature has point rank 2 and duration 3 (intervals [2, 3] for both)
in both archives. The Results paragraph states it as a set of three leading coordinates, which is right.

## What this read does not cover

- The live masters themselves. I read the drafts and the replacement items.
- Table 1, Table 4, the figures, and every direct paired comparison (they do not depend on the fit).
- The 2 h, 3 h and 4 h level means of Table S7. They need the model evaluated. The recorded population mean and contrasts reproduce 17
  of the 18 printed means if the three durations carry equal weight; the eighteenth (evolving mean revenue at 2 h, printed 638) comes
  out at 638.5 under that approximation, which cannot decide between 638 and 639.
- Independence has a limit. This machine ran the refit, and this session ran the reviewer's tool that produced `fit_models.json`. For the
  hold-out scores and the expected absolute effects the comparison is therefore between that tool's recomputation from the saved models
  and the values the fitting code stored, both executed here. For the optimizer, bound, cross-validation and posterior-mean-effect
  facts both readers read the same records, so agreement shows the reading and arithmetic are right, not that the records are.
- The voice of the prose.
