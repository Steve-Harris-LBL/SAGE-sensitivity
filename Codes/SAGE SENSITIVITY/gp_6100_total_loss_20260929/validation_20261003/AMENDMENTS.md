# Amendments and additions to the validation protocol (append-only; the protocol text and the design are never edited)

- 2026-10-03 17:41 STEVE_ASUS (Sage 27). ADDITION, not a change: the scoring code `score_validation.py` was written after the freeze of
  17:36:07 and before any validation fleet was run, as the protocol says it would be. sha256 a5b0300f301193be00499032f114dfb19d4614a6d804ffd88de81b2ae5be5958.
  It computes V0 to V6 and P-VAL-1 to 6 as the protocol defines them. Its `--selftest` (17:41, registered models only, stand-in records:
  each validation run given the stored record of an unrelated campaign run) ran every code path and produced the expected counts: 64
  sweep steps, 24 plateau pairs, 152 finite-difference pairs, 120 input-by-response comparisons, 12 environment groups, 24 optional
  groups. On those stand-ins the stream check V0 and the reproduction V1 FAILED and every prediction failed, as they must for unrelated
  runs, which shows that they can fail. `SELFTEST_score.json` holds no validation result and is never cited. The self-test evaluated the
  registered emulator at the validation settings; this session did not read those values (the file was written and not opened), and the
  settings were already frozen.
- 2026-10-03 17:55 STEVE_ASUS (Sage 27). AFTER THE REVIEWER'S PROTOCOL REVIEW (Sensitivity 11 on DELL-17, FROM-DELL17-824 and
  `_ops/claude_review3_20261003/PROTOCOL_REVIEW.md`: "sound in design and honestly frozen; not ready to launch"). No chosen setting or
  seed is changed. No validation fleet has been run. What was done, by the review's own numbering:
  - (b) SCORING CODE rewritten as `score_validation.py` (the 17:41 version is superseded and was never used on data) and exercised on
    made-up data from a known function (`--synthetic-test`, 17:53, `SYNTHETIC_TEST.json`): on clean data the stream, reproduction, sweep and
    plateau checks all hold and the counts are as designed; with six planted failures (an environment fingerprint, a module change, a
    container-noise difference, a failed reproduction, a rise in a sweep, a non-zero plateau pair) every one is caught and only the
    planted groups fail. The first run of that test failed on two of its own checks: my expected count of step items was wrong (16
    written, 8 correct), and the planted reproduction failure was hidden by the 25-year cap at a fully operating setting, so the plant
    was moved after the cap. Both were faults of the test, found by the test, and are fixed.
  - (c) PRIMARY COMPARISONS, as the reviewer proposed: restricted mean service life, both arms, ten inputs, the strict-refit emulator.
    That is 20 readings, of which about 2 fall outside a 90 percent interval by chance. Every other reading is secondary and is
    labelled so. The sentence the paper carries under each outcome is the pen-holding session's to write before a launch.
  - 1. An input seen in ONE environment never gets the reading "emulator low": the mean of absolute single-environment slopes
    overstates the absolute mean slope the emulator models. Where three environments exist (block E, and block E2 of the supplement),
    the slope is averaged over them first and the standardized difference carries the environment standard error.
  - 2. V5 is read per class of location (retired, transition, operating), never pooled over classes. A class whose variance is exactly
    zero at every location gets no reading. The chi-square interval assumes one variance within a class, and says so.
  - 3. The plateau inference is the reviewer's, at half-width 0.01. A zero at 0.05 confirms it. A non-zero at 0.05 leaves it OPEN until
    the same pair is run at 0.01 (contingent block G, two fleets per pair). The emulator's statistic is reported at both steps.
    P-VAL-2 is this session's own prediction and stays exactly as written (zero at 0.05).
  - 4. Step pairs (block S of the supplement) and the STEP-STABILITY RULE, fixed now: at a location, the simulator slope of a response in
    an input is step-stable if the slopes at half-widths 0.01 and 0.02 each differ from the slope at 0.05 by no more than the larger of
    20 percent of its absolute value and a floor of 0.25 years per full range (restricted mean life) or 0.01 per full range (share
    operating). It is read for those two responses.
  - 5. V2's reading is "no rise observed at four settings at steps of one eighth of the range", not "monotone"; total variation is
    reported beside net change for the simulator and each emulator. P-VAL-3 stays as written (no rise at any of the 64 steps).
  - 6. V0 also requires the mean and SD of the container temperature noise to agree to 1e-9 within a group that shares an environment
    seed and an arm.
  - 7. Block D's edge pairs are summarized apart from block A everywhere.
  - (a) THE STREAM CHECK now tests all ten inputs directly (15 five-module fleets instead of 8) and that every override reached the
    model. It has NOT been run yet.
  - SUPPLEMENT 1 (`VALIDATION_SUPPLEMENT_1.json`, sha256 0afc066f7935c3de..., built by `build_validation_supplement.py`; the frozen design
    is untouched): E2, 72 fleets, the pairs of the three other weak inputs at the first location of each class (L0, L2, L4) at the two
    further environment seeds block E uses; S, 32 fleets, minus and plus at half-widths 0.01 and 0.02 for the calendar-loss scale and
    the efficiency at the two transition locations (L2, L3); G, contingent, at most 48 fleets. Core plus E plus E2 plus S is 686 fleets,
    the reviewer's recommended scope; the scope is Steve's decision.
  - RUNNER amended (`validation_runner.py`; the runner as frozen is kept as `validation_runner_AS_FROZEN_173607.py`, beabc889): the
    stream check as above; the freeze check covers every file the freeze names; supplement blocks; block G only by named runs; the
    stream check must have passed for this exact runner; `LAUNCH_AUTHORIZED.json` must also carry the scoring code's hash.
  - NOT YET DONE: `FREEZE.json` still holds the 17:36:07 hashes, so it does not yet cover the scoring code, the supplement or the amended
    runner. The command that amends it (`freeze_validation.py --amend ...`) was blocked by this session's permission system at 17:54
    and is left for Steve to run or allow. Until it is run the runner refuses to launch, which is the safe state.
- 2026-10-03 18:18 STEVE_ASUS (Sage 27). THE REVIEWER'S THREE ADDITIONS OF FROM-DELL17-825, made before the freeze is amended. The
  reviewer had read the 17:55 scoring code in full (sha256 6816eb7d..., kept as `score_validation_AS_REVIEWED_6816eb7d.py`) and accepted
  the amendments above. No chosen setting or seed is changed. No validation fleet has been run.
  - A. KNOWN-ANSWER CONTROL OF THE EMULATOR PATH (`emulator_control` in `score_validation.py`): each arm's 60 holdout settings are mapped
    to the unit cube by the design builder's own `value_to_unit`, and every final model of every emulator must return the posterior mean
    and latent SD that its own fit record stored for those holdouts, to 1e-8, or the scorer refuses to score. Run at 18:17 on the
    registered emulator: 12 of 12 models, largest difference 0.0. With a planted wrong mapping (the log coordinate calendar_loss_scale
    mapped linearly) the control fails, as it must. It will run on the strict refit's models when they exist.
  - B. THE QUALITY-SPREAD INPUT. Reading rule, fixed now: from environment replicates alone (block E2), sigma_manufacturing_quality never
    gets the reading "emulator low", because its slope depends on the fleet's own quality draws, which environment replicates do not
    average. BLOCK F (`VALIDATION_SUPPLEMENT_2.json`, sha256 c541a00dbc312ca1..., built by `build_validation_supplement_2.py`): at L0, L2
    and L4 the sigma pair at two further fleet seeds with the location's own environment seed, both arms, 24 fleets; the fleet seeds are
    the next six values of the frozen design's own run-seed stream. With block F the slope is the mean over three environments plus the
    mean over three fleet draws minus their common cell, its standard error carries both parts, and each fleet draw's mean and SD of the
    quality draws are reported beside the slope.
  - C. Under replicates the reading "emulator low" also needs standardized differences (with the replicate standard error) beyond 2 at
    a majority of that input's locations; otherwise the reading is "not concluded".
  - `--synthetic-test` rerun at 18:17 (`SYNTHETIC_TEST.json`): all 15 checks hold, the two new control checks and the fleet-draw count
    included. The runner loads every supplement, refuses if a supplement is missing from the freeze, and knows block F.
  - SCOPE as the reviewer chose it under Steve's delegation given in the DELL chat (FROM-DELL17-825): R, C, D, A, B, E, E2, S, F, 710
    fleets, and G if its rule calls for it. The launch still needs Steve's yes typed in the Asus chat.
  - STILL NOT DONE: the freeze amendment (blocked at 17:54, Steve's to allow in the Asus chat) and the stream check.
- 2026-10-03 18:21 STEVE_ASUS (Sage 27). THE PEN-HOLDER'S OUTCOME SENTENCES, RECEIVED BEFORE ANY VALIDATION FLEET WAS RUN (FROM-DELL17-828
  and 829; written on DELL-17 by the sensitivity manuscript session into this folder; this session wrote none of them). Present on the
  Asus at 18:19 with the hashes the relay states. Version 2 is the current one: `MANUSCRIPT_OUTCOME_SENTENCES_v2.md` b2cdb324040e6648...,
  `PRIMARY_COMPARISON_SENTENCES_v2.json` 56a14c1ba670ff94..., `OUTCOME_SENTENCES_MANIFEST_v2.json` 72edb63f43f3415a... (version 1:
  04fb05ab..., 1a77b834..., 7cbd56d9..., kept). The three version-2 files go into the amended freeze. No launch authorization file
  exists and no validation fleet has been run, so this is a registration before launch.
  - WORDING LIMIT 1 of 828, applied to the scorer's labels (no number, threshold or rule changes; `asus_lane_sage27/patch_scorer_828.py`):
    a zero at a 0.05 pair is labelled "zero at the two sampled end points of the 0.05 pair (no run at 0.01)", not "confirmed". It is not
    a measurement at 0.01 and, without monotonicity, not proof of zero between the end points. The summary flag is now
    `every_plateau_pair_zero_at_its_sampled_end_points`. Block G still runs only for a pair that is non-zero at 0.05.
  - WORDING LIMIT 2 of 828: V5 is the variance over environment seeds, which change the weather and the price draws together, with the
    modules fixed. The scorer already calls it environment variance and nothing in it isolates weather.
  - THE DISCREPANCY GATE for "emulator low" under replicates is the one fixed at 18:18 (addition C): standardized differences, with
    the replicate standard error, beyond 2 at a majority of the input's locations. For the quality spread the estimate is the mean over
    three environments plus the mean over three fleet draws minus their common cell, from five observed cells, and its squared standard
    error is the sum of the two sample variances each divided by three. That allowance treats the two parts as independent and is not
    claimed to be the exact sampling variance of the estimate.
  - Scorer after this patch: sha256 6030283d367cdee7...; `--synthetic-test` rerun 18:20, all checks hold. Runner c0a9c65627171bb3....
- 2026-10-03 18:25 STEVE_ASUS (Sage 27). THE LABEL RENAME OF 18:21 IS WITHDRAWN (FROM-DELL17-830). The reviewer had read the scoring code
  as it stood before the rename (sha256 8815c4a1240a360eb41b303f03d20b791faf6dba8149c7948a8746f74990b561) and posted that read; the
  pen-holder's outcome sentences, version 2, quote that file's plateau labels and themselves state the limit (a zero at the 0.05 pair is
  zero at its two sampled end points and at the stored centre; it is not a measurement at 0.01). A rename would have forced a third
  version of the sentences and another read for no change of substance, and the sentence document governs what the paper says. So the
  four replacements were applied in reverse (`asus_lane_sage27/revert_patch_scorer_828.py`, which refuses unless the result has the
  reviewed hash). `score_validation.py` is 8815c4a1... again; `--synthetic-test` rerun at 18:24, all checks hold, and
  `SYNTHETIC_TEST.json` names that hash. THE LIMIT STANDS AS A READING RULE: wherever the score file's label says "confirmed (zero at
  0.05, the wider step)", it means zero at the two sampled end points of the 0.05 pair and nothing about 0.01. Everything else in the
  18:21 entry stands (the receipt of the sentence files, wording limit 2, the discrepancy gate and the estimator's allowance).
- 2026-10-03 18:55 STEVE_ASUS (Sage 27). STEVE'S AUTHORIZATION, TYPED IN THE ASUS CHAT (session Sage 27) at about 18:54, verbatim: "Yes,
  run the freeze amendment, and yes, launch as the DELL reviewer specified in the relay." What the DELL reviewer specified is in
  FROM-DELL17-825 and 827: blocks R, C, D, A, B, E, E2, S and F (710 fleets), with G if its rule calls for it, once (1) the refit has
  landed, (2) the stream check over ten inputs has passed, (3) the reviewer's additions A, B, C are in the scoring code and block F is
  in a supplement, (4) the freeze is amended to cover the scoring code, the supplements and the runner, and (5) the reviewer has posted
  that it has read the final scoring code and the stream-check result. At 18:55: (3) done; (4) DONE at 18:54:30, `FREEZE.json` sha256
  c1ecda35a056c4b532fddd812358c7e2d743762d9e306e0a4a578d44c64fe3d9, thirteen files, every one verified against it, the 17:36:07 record
  kept in its history; (5) the read of the scoring code 8815c4a1 is posted (FROM-DELL17-830, 832, 833), the read of the stream check is
  not, because the check is still running (7 of 15 test fleets); (1) the refit is at 76 of 78 fits. NOT LAUNCHED.
- 2026-10-03 20:23 STEVE_ASUS (Sage 27). LAUNCHED AT 20:20:43, with all five conditions holding from files on this machine
  (`write_launch_authorization.py`, 20:20:22, which refuses otherwise): (1) the strict refit landed at 19:26:22 and its twelve final models
  pass the emulator known-answer control (24 of 24 over both emulators, largest difference 3.1e-14; `SYNTHETIC_TEST.json`, 19:27);
  (2) `STREAM_CHECK.json` (19:22:32, sha256 cffb4b34654a86a2...) passes 25 of 25 checks for the frozen design and runner with all ten
  inputs tested directly; (3) the additions are in the scoring code and block F is supplement 2; (4) every one of the thirteen frozen
  files matches `FREEZE.json` c1ecda35...; (5) the reviewer's reads are posted: the scoring code 8815c4a1 in FROM-DELL17-832, the stream
  check cffb4b34 in FROM-DELL17-835 (20:17, with its own recomputation from the synced test fleets). `LAUNCH_AUTHORIZED.json` sha256
  c6936ce2f799fbc7... quotes Steve's words typed in the Asus chat. Command, by nohup from Git Bash with the dv interpreter:
  `validation_runner.py --run --blocks R,C,D,A,B,E,E2,S,F --workers 7`, log `validation_run.log`. Process table at 20:21:13: nohup 20464,
  python 17676, driver 9776 (`RUN_LOCK.json`), two workers on block R. Keep-awake helper on 9776 from 20:21:30. On mains. 710 fleets.
  Block G runs afterwards only for plateau pairs that are not exactly zero. No validation result had been read by anyone when the
  scoring code, the outcome sentences and the freeze were fixed.

- 2026-10-04 10:27 STEVE_ASUS (Sage 27). A SECOND DRIVER NOW RUNS THE TAIL OF THE SAME FROZEN DESIGN ON THE EIGHTH THREAD. Nothing frozen
  changed: `FREEZE.json` c1ecda35... verifies and the design, the runner, the scoring code and the predictions are as launched. What was
  added is a launcher outside the freeze, `aux_tail_driver.py` (version 2, sha256 ba47bffbcc27a9d2129f8969b96931459c69a4bc26543f71e350d6bb1b2ea14e),
  which imports the frozen `validation_runner` and calls its `verify_freeze`, `all_runs`, `make_task` and `one_v` unchanged, so each fleet
  is built and run exactly as the main driver would build and run it (same name, coordinates, seeds, folder, label, purpose). It takes
  block F and then block S in reverse design order with one worker, never starts a run whose summary, failure record or run folder exists,
  and starts nothing more once every fleet of block E has a summary or a failure record or any run of block E2 has a folder or a record.
  The main driver skips a run whose summary exists, so it passes over what this driver finished. Why: to bring the end of the run forward
  by about four hours, at the cost of the spare core and some added heat. Reviewed by the DELL-17 reviewer (FROM-DELL17-854 found that
  version 1's stop line counted summaries only; version 2 fixes it; FROM-DELL17-855 reads version 2 line by line with no objection).
  Self-test passed for this exact file at 09:15:59 (`AUX_SELFTEST.json`: one five-module TEST fleet through `vr.one_v` into `aux_test_090853/`,
  an existing folder not started, the real finished block C stopping it, five made-up stop-line cases). AUTHORIZED BY STEVE in the Asus chat
  at about 10:23: "Yes, start the second driver for the last two blocks." and then "I want the 4 hours" (`AUX_AUTHORIZED.json`, sha256
  ad0089f74d20637a..., written by `write_aux_authorization.py`). LAUNCHED 10:24:39 by nohup from Git Bash with the dv interpreter:
  `aux_tail_driver.py --run`, log `aux_tail.log`. Process table at 10:24:50: nohup 22976, python 27524, driver 20408 (`AUX_LOCK.json`), one
  worker 28380; the main driver 9776 alive with seven workers. First fleet: `evolving_F_L4_fleet2_sigma_manufacturing_quality_plus`. Its log
  prints run names, status, seconds and execution checks and never a response. No validation response had been read by anyone at launch.

- 2026-10-05 11:22 STEVE_ASUS (Sage 27). THE SECOND DRIVER ENDED BY ITS STOP LINE AT 11:19:40, AS DESIGNED. Its closing line in `aux_tail.log`:
  started 54, ok 54, failed 0, not started because present 0; stopped by "the main driver has entered block E2 (9 of its runs have a folder or
  a record)". It ran from 2026-10-04 10:24:39 to 2026-10-05 11:19:40 (24 h 55 min) and finished block F whole (24 of 24, at 20:37:52 Sunday) and
  30 of block S's 32. The two block-S fleets it did not start (`--plan` at 11:02 listed two as free) are left to the main driver, which reaches
  block S after E2 and skips every run whose summary exists. No run was started by both drivers: at the stop the main driver was in blocks E and
  E2 and had no block-S or block-F run folder of its own. Process table at 11:20: no `aux_tail_driver` process, `AUX_LOCK.json` removed by the
  driver, main driver 9776 alive with seven workers. Counts at 11:20:18: 638 of 710 done, 0 failed (E 95/96, E2 3/72, S 30/32, F 24/24). Its
  log lines carry "mismatches": 1 on the block-S fleets: the known decimal-parse case of one written value (classified not real by
  `gp_campaign_6100.classify_mismatches`; the audit's count of real mismatches is 0). No validation response had been read.

- 2026-10-05 16:00 STEVE_ASUS (Sage 27). THE VALIDATION RUN ENDED AT 15:51:35 AND WAS SCORED AT 15:52:55. Main driver closing line: "VALIDATION RUN
  ENDED: 654 ok, 0 failed" (its pool's fleets; the two block-R reruns are counted apart, and the second driver ran 54). Audit at 15:52:10:
  710 of 710 summaries, 0 failure records, 0 real override mismatches. Main driver ran 2026-10-03 20:20:43 to 2026-10-05 15:51:35 (43 h 31 min);
  no sleep, hibernation or restart event in that time. `FREEZE.json` c1ecda35... verified over its 13 files through `validation_runner.verify_freeze`
  immediately before scoring. Scored by the frozen `score_validation.py` (8815c4a1...), blocks R,C,D,A,B,E,E2,S,F, into
  `VALIDATION_SCORE_20261005_155255.json` (sha256 9a888647804c8437...); the emulator known-answer control passed. Outcome as the scorer gives it:
  V0 streams hold, V1 reproduction holds, P-VAL-1 to P-VAL-6 all held, primary comparisons 14 consistent and 6 "emulator high" of 20 under the
  strict refit (and the same counts under the registered fit), 24 of 24 plateau pairs exactly zero, `pairs_open (need block G)` empty. BLOCK G
  THEREFORE DOES NOT RUN and the run is complete as authorized. Condensed by `asus_lane_sage27/report_validation_score.py` (written and tested
  on a synthetic score before any response was read) into `asus_lane_sage27/validation_report/VALIDATION_REPORT_20261005_155301.json`; 96
  registry rows `gp6100_val_*_20261005` appended (writer sage27-asus-1003); ledger row as JSON for DELL-17 beside the report. No validation
  response was read by this session before the run ended. `RUN_LOCK.json` remains and names the exited driver 9776.
