# Numbers read of the live companion masters, 2026-10-05 evening

Sage 27, STEVE_ASUS, 18:54 to 19:10 Monday. Read only; the masters were copied into this folder (`copy_master_*.docx`, hashes in
`EXTRACT_SUMMARY.json`) and never written.

Masters read: `SAGE/SAGE SENSITIVITY/SAGE sensitivity companion.docx` (sha256 4c98d035..., 18:13) and `SAGE sensitivity companion SI.docx`
(ccf8d355..., 18:13), the versions DELL-17 announced in FROM-DELL17-869. Accepted text = tracked insertions kept, tracked deletions and
the sources of tracked moves dropped (the first pass of `extract_masters.py` kept the sources of moves, which doubled the labels of the
rows that exchanged ranks in Tables 3, S4, S5 and S8; corrected before anything was concluded).

## Against the drafts already checked

Paragraph by paragraph, the masters' accepted text differs from DELL-17's drafts of 15:55 and 15:56 (`_ops/pen_refit_20261004/main_refit_draft.docx`,
`si_refit_draft.docx`) in no paragraph that contains a digit, and all 4 main and 9 SI tables are identical to the drafts' tables. The
refit tables (Tables 2, 3, S3 to S8) were checked cell by cell on Sunday (`asus_lane_sage27/second_read_pen_refit/SECOND_READ_TABLES.json`,
286 cells, 0 differ) and Table S9 and the validation sentences today (`validation_report/SECOND_READ_VALIDATION_TEXT.json`).

## The calendar-shape text, read against the screen's score and my recomputation of it

(`calendar_shape_asus_20261003/second_read_scoring_20261005/SECOND_READ_SCREEN.json`)

- SI S13, results paragraph: 116 fleets; material at three of four settings; 70 of 72 variant-against-published-law comparisons outside the
  cool setting material in restricted mean service life; cool setting every module operating and mean final SoH differing from the source
  shape by up to 0.034 (recomputed 0.0336); 128 shape comparisons material in 94 (restricted mean), 81 (fifth percentile), 55 (SD), 15
  (operating share), 99 (mean revenue), 84 (revenue per service year), 22 (mean final SoH). All recomputed exactly.
- SI S13, exponent paragraph, main Section 4 paragraph and the abstract sentence: 4.0 to 5.3 years; 1.01 to 1.14 (reference), 0.89 to 0.98
  (mixed), 0.52 to 0.68 (warm); clock 0.37 to 0.54; temperature slope 0.08 to 0.45; state-of-charge slope 0.03 to 0.20; opposite signs of the
  state-of-charge slope at the reference setting; a few modules at the horizon under the low factor at reference and mixed. All as recomputed.
  The abstract's "0.5 to 1.1 times" is the range 0.523 to 1.138 at two figures.
- Not checked by me: "every such change had its whole bootstrap interval beyond the tolerance" (S13). I did not recompute the bootstrap
  intervals; that sentence rests on DELL-17's scorer alone.

## The validation text, read against the score

- Main 3.4, main Section 4, SI S14 and the abstract: 14 of 20 compatible, 6 overstated, "all but one of the leading ones" (the static
  cycling exponent), the replicate design sentence (6, 6, 3, 3, 3 locations; fleets for the quality spread), the sweeps (64 steps, 7 and 20,
  67 of 72 and 63 of 72), the 24 plateau pairs, the six predictions, the noise sentence (4 of 4, 2 at zero), step stability (8 of 8, 4 of 8
  at the calendar-loss scale at L2 and L3 in both scenarios). All as the score has them.

## Result

Every number I could check in the two live masters is the number in its record. One sentence in S13 (the bootstrap intervals) is outside
what I recomputed. The read covered the paragraphs and tables that changed since the drafts, the calendar-shape section, the validation
section, the abstract and the Discussion; it did not re-read the rest of the two documents, which were read on Sunday and on 1 October.
