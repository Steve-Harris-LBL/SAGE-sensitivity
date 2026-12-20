# Rerun of the evolving-price fleets with discharge allowed until midnight

Written by Sensitivity 16 on DELL-17, 2026-12-14/15, before any fleet of this campaign ran. Nothing in this file is edited after the
launch; later facts go to STATUS.md here.

## Authority

Steve, in the Sensitivity 16 chat on DELL-17, 2026-12-14: "yes, rerun the evolving-price half without the 21:00 limit". He was told it
would take about three days on the Asus plus refitting the statistical models. The Asus lane's rule stands: the launch needs his words
typed in the Asus chat, quoted in LAUNCH_AUTHORIZED.json.

## Why

SAGE places each day's discharge in the block of consecutive hours with the highest forecast prices, among blocks that end by 21:00
(`dispatch_window_end = 21`). That value is assumed and has no recorded reason. With static prices it changes nothing at the reference
(Asus, 2026-12-07). With evolving prices the evening peak moves later, and for the reference module the best block ended after 21:00 on
70, 76 and 81 percent of days for 2, 3 and 4 hour discharge. Allowing it raised revenue by 17, 22 and 27 percent and shortened service
by 0.30, 0.35 and 0.57 years (`../_ops/manuscript_review_20261214/window_end_evolving_20261214/`).

## What runs

1,085 fleets: every evolving-price fleet behind the companion's results. 660 campaign fleets (60 holdouts, then 600 training settings), 355
direct-check fleets, 58 calendar-shape fleets, 12 fleet-simplification fleets. Each job takes the overrides stored in the original run's own
summary, including both random seeds, and changes one value: `dispatch_window_end` from 21 to 24. Each fleet runs through the original driver
and the original environment recorder, byte-for-byte copies in `frozen/`. The new runner adds a record of each day's charge and discharge
start. The static fleets are not rerun; `dell_checks/static_schedule_check.json` counts the days on which the limit would change their
schedule.

Not included: the contingent block G of the direct checks (it depends on these results), and anything with static prices.

## Controls

1. Three fleets with the limit still at 21:00 run first (one module, five modules, and the campaign's training setting 154 with 100
   modules). Their tables must equal the stored ones byte for byte, or the run stops.
2. Every fleet: the limit the model read must be 24, no discharge block may end after it, and every override must have reached the model.
   A fleet that fails any of these is rejected.
3. The direct-check design repeats training setting 154, so two runs of this campaign must agree byte for byte.

## Predictions

- P-OE-1. No fleet of the 1,085 fails.
- P-OE-2. The three control fleets reproduce their stored tables byte for byte.
- P-OE-3. At the 600 training settings, mean revenue with evolving prices rises by 15 to 30 percent, so the mean evolving minus static
  difference rises from $313,000 to between $435,000 and $560,000 per module.
- P-OE-4. Mean average service with evolving prices falls by 0.1 to 0.6 years, so the mean evolving minus static difference falls from
  0.680 years to between 0.08 and 0.58 years and stays positive.
- P-OE-5. The four inputs with the largest effects on average service keep their order: calendar-loss scale, container temperature, cycling
  exponent, cycling-loss ratio.
- P-OE-6. The emulator of average service meets its holdout criteria (RMSE over SD below 0.15, coverage 0.85 to 0.99).
- P-OE-7. The estimated effect of discharge duration on average service is larger than with the limit, because four-hour discharge lost
  more service than two-hour discharge in the reference runs.
- P-OE-8. The share of days on which discharge ends after 21:00 lies between 0.6 and 0.9 in every fleet.

Each is reported held or failed.

## After the runs

1. Refit the six evolving-price emulators by the original protocol and the strict stopping rule (`fit_gp6100.py`, `--ftol 1e-12 --gtol 1e-7
   --maxiter 1000 --cv 5`), then score on the 60 holdouts. The static emulators do not change.
2. Score the direct checks, the calendar-shape test and the fleet simplification with the original scoring code, static tables unchanged.
3. Repeat the evolving half of the reduced-input and learning-curve refits.
4. Register every number; DELL-17 revises the manuscript. The results with the limit stay on file as the comparison.

DELL-17 prepares the analysis layer while the fleets run.

## Cost

The 1,085 original fleets took 504 core-hours (464 on the Asus, 40 on DELL-17). With seven workers that is about three days. The schedule search
is somewhat longer with the later limit: 13 percent for the four-hour reference module.
