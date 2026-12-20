# GP sensitivity campaign on the 6,100 kWh / total-loss-charge reference: registered design, written before any result

Written by Sage 25 (the Asus lane) on STEVE_ASUS, 2026-09-29 at about 23:50, before the launch. Nothing in this file is edited after
the launch; corrections go to STATUS.md here with the time they were made.

## Authority

Steve's order to start the GP sensitivity campaigns, relayed by DELL-17 as FROM-DELL17-814 and 815 (one order), and his four rulings
of about 23:29, pasted by him in the Asus chat and relayed as FROM-DELL17-816: ten coordinates, the calendar varied only through the
overall calendar-loss scale; the calibrated reference price held fixed and varied by ratio; the 25-year horizon with restricted mean
life and the share still operating; the proposed cycling ranges adopted; "Proceed with preflight and launch." His earlier rulings of the
same evening (FROM-FAST-520 and 521): omissions decided from the sensitivities already evaluated (the cycling rate slope is held at its
source value, OMISSION_FROM_PRIOR_EVIDENCE_6100.md), and the ranges of the price ratio, calendar amplitude and efficiency. Ticket 86
governs; its exclusion stands: no run, design point or measurement of any former Morris campaign enters training, validation or the
reported results, and no earlier GP campaign's runs are mixed in either (they belong to other model versions).

## The model every fleet runs

The calibrated 6,100 kWh bundle `SAGE_production_6100kWh_total_loss_20260929/asus_run2/calibration/calibrated_baseline/`: notebook
433ee151d1ef1c3e, parameters 3dab9e4ea34f92ca, provenance bdd42c9cf0c67d19, checker d2e1b9b55358d722, price 2,654,783.9109476823 USD
per unit fade (accepted by bisection at residual 2.27e-4). 25 C container reference, native service retirement at SoH 0.80, 25-year
horizon, degradation-aware scheduler charging each candidate its total predicted loss. One fleet of 100 modules per point, no hourly
records, through the campaign runner's own initialization and cells 8, 10 and 11 (`sens_driver_6100.py`, unchanged), one fresh worker
process per fleet. Every run keeps its notebook copy, its parameter file and `run_initialization.json` with the hashes.

## The box (`BOX_6100_RULED.json`, sha256 1dc51481b35a5b1b)

| Coordinate | Range | Scale | Reference |
|---|---|---|---|
| container_baseline | 20 to 30 C | linear | 25 |
| num_discharge_hours | 2, 3, 4 h | levels, by thirds of u | 4 |
| vertical_temp_gradient_C | 1 to 9 C | linear | 5 |
| calendar_loss_scale | 0.5 to 2 | log | 1 |
| cycle_anchor_ratio | 0.5 to 2 | log | 1 |
| cycle_exponent | 0.5 to 1.5 | linear | 1.12847759334355 |
| cycle_depth_slope | 0.5 to 1.25 | linear | 1 |
| sigma_manufacturing_quality | 0 to 0.2 | linear | 0.02 |
| degradation_price_ratio | 0.5 to 2 | log | 1 |
| eta_bol (fixed-hardware co-set) | 0.945 to 0.97 | linear | 0.95 |

Held: cycle_rate_slope = 1 (the fitted rate coefficient). The calendar's shape is held at the Gasper fit.

## The design (`DESIGN.json` sha256 20aa90609931d234, `design.csv` 159862aa72311615)

One scrambled Sobol sequence of 1,200 training points whose first 600 form the first block, and 60 holdout points from a second
sequence; seeds from one SeedSequence keyed by the label gp_6100_total_loss_campaign_20260929 with a separate stream per purpose (training
design, holdout design, fleet seeds, bootstrap); every fleet seed distinct and new against eleven earlier design sources. scipy warns that
Sobol balance needs a power of two; 600 and 1,200 are the counts of the registered redo design (REDO_PLAN.md), kept. The static arm
(price_model legacy) and the evolving arm (basis) run the same coordinates and the same seeds, so every run is a matched pair.

Preflight (`PREFLIGHT.json`, all nine checks passing at 23:34): the reference mapping reproduces the bundle; every point maps in both arms
and the arms differ only in the price model; the static retirement discharge screen passes at every point (smallest margin 4.12 kWh);
seeds distinct and new; holdouts at least 0.227 from any training point in the unit cube of the mapped coordinates (tolerance 0.01) and
distinct from each other; the box unchanged since the freeze. Smoke (`SMOKE.json`, 23:35 to 23:39): the first holdout and the first
training point, both arms, five modules each: all four fleets OK, arms paired by id, seed, rack and quality, every override reached the
model, two of them as the notebook's own CSV parser reads the written value (4 and 5 units in the last place, explained exactly, with a
known-bad control caught); no break-in day; smoke values are TEST values and are not campaign results.

## Run order and launch

Holdouts first, then training points 0 to 599 in Sobol order, static then evolving for each point: 660 points, 1,320 fleets. Seven
workers. Launched by nohup from Git Bash with the dv interpreter (the proven path). Restartable: a run whose summary exists is skipped;
one driver per folder (RUN_LOCK.json). Outputs: `runs_static/`, `runs_evolving/`, `campaign_run.log`.

## Responses (declared in sens_driver_6100.py, each with its per-run sampling variance)

Restricted mean service life to 25 years; share still operating at 25 years; median and fifth percentile of the capped life, each
flagged when not observed; SD of the capped life; mean revenue to retirement or horizon; revenue per service year. A capped mean is never
called a lifetime. Also per run: calendar-hold steps in the actual module trajectories, cycling exposure including break-in-gate days.

## Fitting and the expansion rule (carried from REDO_PLAN.md and FROM-DELL17-734, with the new lifetime response)

After the first block lands in both arms, the responses are fitted under ticket 86's protocol, with ticket 93's treatment one (each
run's measured sampling variance plus one learned constant) for the lifetime responses and Marcus's matching posterior
expected-absolute-effect and rank definitions (`_ops/production_contract_20260929/gp_summary_contract.py`), and scored on the 60 holdouts.
If the static restricted-mean-life model's holdout RMSE over SD is below 0.15 with predictive coverage in 0.85 to 0.99, the design is
complete at 600. If not, training points 600 to 1,199 run in the static arm (and in the evolving arm only if its own model fails) and the
fit is repeated at 1,200; a fit that still fails is reported as failing, and no third block is added without a new ruling. Every fitted
model is saved.

## Predictions, registered before any campaign result

- P-GP6100-1. No fleet of the first block fails: 0 FAILED files among 1,320.
- P-GP6100-2. Break-in stays inactive: no module-day meets the 2 EFC/day gate in any fleet of the first block. Reason: at 1,000 kW on
  6,100 kWh the largest daily throughput seen so far is 0.72 EFC, and no coordinate raises the power.
- P-GP6100-3. Every static and evolving pair has identical module ids, seeds, rack positions and quality factors (660 of 660).
- P-GP6100-4. Censoring is substantial: in the static arm at least 10 percent of the 600 first-block training points have more than half
  their modules still operating at 25 years. Reason: the calendar is four-fifths of the fade and the lower half of its log-uniform
  amplitude, with cool containers, lengthens life well past 25 years; the smoke's holdout point (calendar scale 0.87, 21.9 C) had 80 to
  100 percent operating at 25 years.
- P-GP6100-5. The static restricted-mean-life model does NOT meet the expansion criterion at 600, so the static expansion runs. Reason: on
  the earlier code the static model met it only at 1,200, and the 25-year cap adds a plateau to the surface.
- P-GP6100-6. In both arms the calendar amplitude has the largest posterior expected absolute effect on restricted mean life, and
  container temperature is among the three largest.
- P-GP6100-7. The price ratio's effect on restricted mean life is larger in the static arm than in the evolving arm (the earlier Morris
  screening gave 1.15 against 0.32 years).
P-GP6100-1 to 4 are scored when the first block lands; 5 to 7 after the fit. Each is reported held or failed either way.

## Cost

Measured in the smoke, four five-module fleets on four workers: 179 to 230 s each, most of it the shared schedule. A 100-module fleet on
seven workers is not yet measured; the first hours of the campaign replace this with a measured rate. Rough range for the first block:
two to five days. Anything that restarts the machine stops the campaign; the resume is the same command and skips finished runs.
