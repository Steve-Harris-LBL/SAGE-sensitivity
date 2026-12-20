# Figures redrawn for the open-evening rerun (2026-12-17, DELL-17)

Written by a DELL-17 subagent of the Sensitivity 16 session. Nothing here wrote the live documents, the registry, the ledger, the relay or a ticket; no model was fitted and no simulation run. All paths below are relative to this folder (`SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/figures_oe_20261217/`) unless they start with `SAGE sensitivity/`.

Live documents at start (guarded, unchanged): main `8167ec8ffd104cb4…`, SI `e7e58edcf4008dee…`; copies in `source/`.

## Summary

| Figure | Drawn by (original, sha256 prefix) | Known-answer control on October inputs | What changed with the new inputs |
|---|---|---|---|
| Main 1 | `_ops/sens15_20261008/refigure_rename_20261008.py` `draw_figure2` (0bebe9a31cacfb62) | byte-identical to the embedded image | right (evolving) panel only; symbols move by at most 0.13 year; order and rank intervals unchanged |
| Main 2 | `_ops/battery_reader_revision_20261010_codex/figure_calendar.py` (107febacaeeddd8b) | byte-identical | right (evolving) panel only; every non-zero evolving change is a little smaller in magnitude |
| Main 3 | `_ops/claude_response_20261003/make_figures.py` (0147e290d23a586d) | pixel-identical (bytes differ only in the PNG "Software" tag: embedded drawn with Matplotlib 3.11.1, DELL-17 has 3.11.0) | both panels; service spread narrower, revenue differences about twice as large |
| SI S1 | `_ops/pen_refit_20261004/make_figures_refit.py` `draw_figure1` (3c43b50111750cc3) | byte-identical | evolving points in all six panels; revenue panels' axes extend upward |
| SI S2 | `_ops/sens15_20261008/refigure_rename_20261008.py` `draw_figure_s1` (0bebe9a31cacfb62) | byte-identical | bottom (evolving) row only |

Every new image has the same pixel size as the one it replaces, so the drawing extents in the documents are unchanged. Static halves: the new images are pixel-identical to the old ones in the static panels of Figures 1, 2 and S2 (changed pixels lie only inside the evolving panel: x 917 to 1418 of 1463 in Figure 1, x 1362 to 2045 of 2130 in Figure 2, y 497 to 779 of 963 in Figure S2); in Figures 3 and S1 the arms share panels, and the static inputs were checked equal instead (`INPUT_CHECKS.json`).

How each original was identified: the sha256 of every PNG under `SAGE sensitivity/` was compared with the five images extracted from the live documents (`media_main/`, `media_si/`). Matches: `_ops/sens15_20261008/figures_rename/figure2_effects_renamed.png` (main 1), `_ops/battery_reader_revision_20261010_codex/calendar_service_changes.png` (main 2), `_ops/claude_response_20261003/figures/figure3_pairs.png` (main 3), `_ops/pen_refit_20261004/figures_refit/figure1_validation_refit.png` (SI S1), `_ops/sens15_20261008/figures_rename/figureS1_response_projections_renamed.png` (SI S2). Note that SI S1 is the 2026-10-04 refit image itself, never relabelled (its panels carry no input names).

## Dated copies and inputs

`make_copies_oe_20261217.py` writes the four copies (`*_oe_20261217.py`) from the originals; every replacement is exact text occurring once, and all are listed with the originals' full sha256 in `DATED_COPIES.json`. Replacement kinds:

- **relocate**: path constants computed from `__file__` re-anchored so the copy, living here, reads the same files as the original (and the calendar script's recorded run directories `SAGE\SAGE SENSITIVITY\…`, which no longer exist under that name, mapped to `SAGE sensitivity\…`).
- **output**: outputs go to `out/<october|oe>/<figure>/`; the 2026-10-08 script's `main()`, which writes the live documents, is disabled in the copy and its document paths point at `source/`.
- **inputs**: `OE_FIG_INPUTS=october` keeps every October input; `OE_FIG_INPUTS=oe` re-points the evolving half only.

`run_one_oe_20261217.py <october|oe> <figure>` draws one figure per process. New (oe) inputs:

| Figure | Evolving input (new) | Static input (unchanged, October) |
|---|---|---|
| Main 1 | `analysis/fit_open_evening/fits/first_block_refit_tight_20261216_182959/effects_evolving_rmst.json`, `ranks_marcus_evolving_rmst.json` | `gp_6100_total_loss_20260929/fits/first_block_refit_tight_20261003_171442/` (row order = static point ranks) |
| Main 2 | `analysis/SCORE_OPEN_EVENING.json` key `shape`, whose evolving runs are `gp_6100_open_evening_20261215/shape/runs_evolving/fleet_*.csv` | `_ops/calendar_shape_20261003/v2/runs_static/` (the new score points to the same static runs; static rows and intervals came out identical) |
| Main 3 | `dell_checks/revision_numbers_20261217/runs/v1_new/v1_fleet_table.csv` (evolving rows) | same table's static rows, equal cell for cell to `_ops/review_loop2_20261003/verify/v1_fleet_table.csv` |
| SI S1 | `…/first_block_refit_tight_20261216_182959/fit_evolving_*_final.json` `held_pred` | October refit archive (`fit_static_*_final.json`; the new archive's static `held_pred` are identical) |
| SI S2 | `v1_new/v1_fleet_table.csv` evolving rows | static rows as above; design coordinates from `gp_6100_total_loss_20260929/DESIGN.json` (equal to the new `DESIGN.json` on all 1,260 points) |

`v1_new/v1_fleet_table.csv` was written by the revision-numbers session's dated copy of `v1_fleets_design_pairs.py`, whose October control reproduced the October table cell for cell (`dell_checks/revision_numbers_20261217/runs/CONTROLS_RUNS.json`). Here its 660 evolving rows were also checked against the fit's own inputs (`analysis/fit_open_evening/runs_evolving/summary_evolving_*.json`): 0 mismatches in service, operating share and revenue (`INPUT_CHECKS.json`).

## Per figure

### Main Figure 1 (effects on average service, two summaries)
- Old: `media_main/image1.png`; new: `new_figures/main_Figure1_effects_oe_20261217.png`; side by side: `compare/compare_main1.png`.
- Control: October redraw `out/october/main1/figure.png` is byte-identical to the embedded image.
- Visible change: evolving panel only. Largest moves: cycling exponent square 3.961 to 3.827 years, cycling-loss ratio 3.252 to 3.177, container temperature 5.683 to 5.607; all others move by less than 0.08 year. Plotted values in `out/*/main1/rows.json`. Evolving point ranks and 90% rank intervals for service are identical to October's, so nothing in the row ordering or the gaps between rows changes visibly.
- Caption ("Figure 1. Two ways of summarizing…"): 128 and 8,192 settings still correct (`evaluation_id` first128, 200 draws; population 8,192). "do not reliably order the inputs with the smallest estimated influences" still holds (evolving intervals for the last three inputs are 8 to 9, 9 to 10 and 8 to 10). **No caption change.**

### Main Figure 2 (calendar-shape changes)
- Old: `media_main/image2.png`; new: `new_figures/main_Figure2_calendar_oe_20261217.png`; `compare/compare_main2.png`.
- Control: byte-identical.
- Visible change: evolving panel only; every non-zero evolving change shrinks slightly in magnitude (the baselines fall: reference 16.51 to 15.96 years, mixed 10.16 to 9.98, warm 3.36 to 3.32). Reference ×0.8: time exponent +5.325 to +5.064, loss +4.783 to +4.721; ×1.25: −4.866 to −4.601, −4.277 to −4.147; warm ×0.8: +0.698 to +0.669, +1.334 to +1.302; mixed ×0.8: +4.560 to +4.389, +4.644 to +4.582; mixed ×1.25: −3.378 to −3.261, −3.537 to −3.457. Cool ×1.25 stays at zero. All interval ends lie within the script's fixed axis (−5.5 to 6.5). Data in `out/oe/main2/FIGURE_DATA.json`.
- Caption ("Figure 2. Changes in simulated average service…"): one direction at cool and warm still true (same four comparisons out of range); "At the cool setting all modules reached 25 years" still true (cool baseline 25.00 years in both arms, changes 0); 100 paired modules per fleet true. **No caption change.**

### Main Figure 3 (evolving minus static, histograms)
- Old: `media_main/image3.png`; new: `new_figures/main_Figure3_pairs_oe_20261217.png`; `compare/compare_main3.png`.
- Control: pixel-identical (max pixel difference 0); bytes differ only by the Matplotlib version tag in the PNG metadata.
- Visible change: left panel range now −0.57 to 3.75 years (was −0.25 to 5.71), more settings below zero (64, was 47), tallest bar 149 settings (was 172). Right panel: revenue differences now 22 to 1,232 $ thousand per module (was 23 to 661), mean 527 (was 313), with a much broader, several-peaked distribution; the x axis roughly doubles.
- In-figure annotation "88 exact zeros / in the bin containing 0" is typed into the script; it still holds (88 exact zeros; the tallest bin, −0.104 to +0.051 year, contains 0).
- Caption ("Figure 3. Differences between evolving- and static-price SAGE runs…"): 600 training settings true; "The tallest bar in the left panel includes 88 settings with exactly zero difference" true. **No caption change.** Body text near it ("higher with evolving prices in every pair") is still consistent with the figure (smallest revenue difference +22 thousand).

### SI Figure S1 (holdout predictions)
- Old: `media_si/image1.png`; new: `new_figures/SI_FigureS1_holdout_oe_20261217.png`; `compare/compare_si1.png`.
- Control: byte-identical.
- Visible change: evolving points in all six panels. Panels (d) log mean revenue and (f) log revenue per service year extend upward (evolving maximum 14.22 to 14.57 and 11.01 to 11.36), so their axes and ticks change; panels (a) to (c) and (e) look nearly the same.
- Caption ("Figure S1. Emulator predictions compared…"): 60 withheld settings per scenario and response true. **No caption change.**

### SI Figure S2 (training data against leading inputs)
- Old: `media_si/image2.png`; new: `new_figures/SI_FigureS2_projections_oe_20261217.png`; `compare/compare_si2.png`.
- Control: byte-identical.
- Visible change: bottom (evolving) row only (changed pixels lie between rows 497 and 779 of 963); point positions and colours shift slightly; no axis changes.
- Caption ("Figure S2. Simulated mean service within 25 years…"): 600 training settings per scenario true. **No caption change.**

## Caption notes (summary)

No caption number or statement needs to change for any of the five figures. Nothing else in the figures carries a number except the Figure 3 annotation, which still holds. Machine-readable checks: `CAPTION_CHECKS.json`; caption texts as read: `CAPTIONS.json`.

## Tracked insertion

`insert_tracked_oe_20261217.py` wrote `companion_figures_oe_tracked_20261217.docx` and `companion_SI_figures_oe_tracked_20261217.docx` from the copies in `source/`. In each figure paragraph the old drawing's run is wrapped in `w:del` and a copy of it, pointing at the new media part (`word/media/image_oe_<n>.png`, new relationship `rIdOE<n>`), is wrapped in `w:ins` directly after it: same extent, same `docPr` name, new unique `docPr` id and `wp14` ids, author "Claude (DELL-17)". The source drawings carry no alt text (no `descr` or `title`), so there was none to keep or update. Record: `INSERT_LOG.json`.

`verify_tracked_oe_20261217.py` (`VERIFY.json`), both documents:
- python-docx opens both (its `inline_shapes` count is 0 because it only looks for drawings directly under a run of a paragraph, not inside `w:ins`/`w:del`; this is a limit of python-docx, not a defect).
- Rejecting only these revisions gives back the source `document.xml` exactly (canonical XML equal). Accepted-view and rejected-view text are unchanged against the source; paragraph counts unchanged.
- Each deleted drawing is the old image and each inserted drawing's media part equals the new PNG (sha256); extents identical.
- Revision authors in the whole document: only "Claude (DELL-17)" (the earlier text revisions were already under that name). No duplicate revision ids, `docPr` ids, anchor ids or relationship ids. Every other package part is byte-identical to the source.
- The docx skill validator (`validate.py --original … --author "Claude (DELL-17)"`) passed both.

Word itself (COM, `word_check_oe_20261217.ps1`, `word_check_si_oe_20261217.ps1`; log `render/WORD_CHECK.log`) opens both full tracked copies and reads each replacement as one deletion (type 2) and one insertion (type 1) of one picture, author "Claude (DELL-17)": main 283 revisions, 6 inline pictures (3 old, 3 new), 3 pictures after Reject All and 3 after Accept All, none left; SI 385 revisions, 4 pictures, 2 after either. So tracked image replacement worked in Word's format and was not forced.

## Renders (for looking at)

**Word could not produce a PDF on DELL-17 today.** `ExportAsFixedFormat`/`SaveAs2` hung with Word otherwise responsive: the full main copy for 36 minutes with no output (killed), then a two-page extract for 10 minutes (killed); even `SaveAs2` to .docx hung (`render/WORD_STEPS.log`, `WORD_CHECK.log`). Opening, counting, accepting and rejecting all ran in about a second, so the hang is in saving/export, not in the document. The EndNote add-in's window was present in the hung process, and the default printer is a WSD Canon whose status Windows reports as 1 (other/unknown); either could be the cause, and I did not change the default printer or any add-in setting to find out. An attempt to start Word with `/a` (no add-ins) and attach failed to attach (`render/WORD_NOADDINS.log`).

Fallback used, stated plainly: for rendering only, `extract_figure_pages_oe_20261217.py` cut each tracked copy down to its figure paragraphs and their captions (tracked markup kept as is) and `accept_extract_oe_20261217.py` made an XML accepted view of those extracts; LibreOffice converted them to PDF and `render_pages_oe_20261217.py` (fitz, 110 dpi) rendered every page. These pages contain no equations, so LibreOffice's known equation defect does not apply; page breaks differ from the real document because the surrounding text is absent.

- Markup view (old picture struck through, new below, change bar): `render/companion_figures_oe_tracked_20261217_FIGURES_ONLY_p01.png` to `_p04.png`; `render/companion_SI_figures_oe_tracked_20261217_FIGURES_ONLY_p01.png` to `_p03.png`.
- Accepted view with captions: `render/companion_figures_oe_tracked_20261217_FIGURES_ONLY_XML_ACCEPTED_p01.png` (Figure 1) to `_p03.png` (Figure 3); `render/companion_SI_figures_oe_tracked_20261217_FIGURES_ONLY_XML_ACCEPTED_p01.png` (S1), `_p02.png` (S2).
- Side-by-side old and new images at full resolution: `compare/compare_*.png` and `compare/FIGURES_old_vs_new_oe_20261217.pdf`.

The parent session (or Steve, in Word) should open the two tracked copies and look at the five figure pages in Word's own layout, which I could not render.

## Files

- Tracked copies: `companion_figures_oe_tracked_20261217.docx`, `companion_SI_figures_oe_tracked_20261217.docx`
- New images: `new_figures/*.png`; old images: `media_main/`, `media_si/`
- Scripts: `inspect_docx_oe_20261217.py`, `input_checks_oe_20261217.py`, `make_copies_oe_20261217.py`, the four `*_oe_20261217.py` copies, `run_one_oe_20261217.py`, `compare_controls_oe_20261217.py`, `side_by_side_oe_20261217.py`, `captions_oe_20261217.py`, `caption_checks_oe_20261217.py`, `insert_tracked_oe_20261217.py`, `verify_tracked_oe_20261217.py`, the Word and render scripts above
- Records: `DATED_COPIES.json`, `INPUT_CHECKS.json`, `CONTROLS.json`, `CAPTIONS.json`, `CAPTION_CHECKS.json`, `INSERT_LOG.json`, `VERIFY.json`, `render/RENDERS.json`, `drawings_live_20261217.json`
- Draw outputs per input set: `out/october/<fig>/`, `out/oe/<fig>/` (plot data: `rows.json`, `FIGURE_DATA.json`, `paired_source.csv`, `parity_source.csv`)

## Unsure or worth a second look

1. The Word layout of the new pages is unseen (above). Image extents are unchanged, so pagination should be too.
2. Figure 3's right panel changes character (several separated peaks, range doubled). The caption does not describe its shape, so nothing in it is wrong, but the body text around Figure 3 may want a look by whoever owns the prose.
3. The rerun's pairing-key flag from the inventory (105 Lawrencium-run pairs whose stored pairing key differs from the static run's) is not addressed here; Figure 3 pairs runs by design index, as the original did.
4. Nothing was registered: these figures produce no new manuscript number (the only number drawn into a figure, the 88 zeros, is already in the round-1 recomputation).
