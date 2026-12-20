# Cost against accuracy: the two candidate examples of ticket 92, measured

Sage 27, STEVE_ASUS, written 2026-10-05 at about 19:55 (Monday), before any result of either candidate was read. Authorization: Steve's
words typed in the Asus chat at about 19:40, "yes, asus finish all calculations needed for Marcus"; the example is Steve's idea of
2026-09-27 (ticket 92) and the companion's abstract still says that computational savings "have not been demonstrated". Both candidates
are measured because Steve had not chosen between them; what enters the paper, if anything, is his decision and the pen's.

Everything here uses the 6,100 kWh campaign's own code and archives: the calibrated bundle through the campaign driver for the fleets,
`fit_gp6100.fit_one_opts` under the strict stopping rule (ftol 1e-12, gtol 1e-7, at most 1,000 iterations, three starts, seed gc.SEED)
for the fits, `gpfit_common.score` for the holdout scores. Nothing in the campaign, the validation or the screen is touched.

## Candidate 1: fleet collapse (runs: `fleet_collapse_runner.py`, started 19:44:57)

The two inputs that make the modules of a fleet differ are the manufacturing-quality spread and the rack-temperature gradient. With both
at zero every module follows one trajectory, so one module stands for the fleet. Six fleets at the campaign's reference setting
(container 25 C, four hours, calendar-loss scale 1, price ratio 1, efficiency 0.95, cycling at the source), both price scenarios, with
the seeds of the calendar-shape screen's reference fleets: `ref100` (100 modules, spread 0.02, gradient 5 C), `collapse100` (100
modules, spread 0, gradient 0) and `collapse1` (one module, spread 0, gradient 0). Two workers, one scenario each, so that the three
runs of a scenario are sequential on one core and their times comparable; nothing else was computing when they started except the
other worker.

Measured: the wall time of each run from its summary (`seconds`); restricted mean service life, the fifth percentile, the spread, the
share operating, mean revenue and revenue per service year of each fleet; whether collapse100's modules are identical.
The computing saving is `seconds(ref100) / seconds(collapse1)`. The accuracy cost is `rmst(collapse100) - rmst(ref100)` (the collapse
at equal module count) and `rmst(collapse1) - rmst(ref100)` (one module standing for the fleet), with the spread and fifth percentile
lost outright. The fitted effects of the two inputs from Table 3 (static 1.04 and 2.09 years per full range; evolving 1.00 and 2.22)
are the emulator's statement of the same cost and are quoted beside the measurement, not added to it.

Predictions, before any run:
- P-CA-1: ref100 reproduces DELL-17's `cal_reference_{arm}_source_shape` fleet tables exactly in both scenarios.
- P-CA-2: in collapse100 every module has the same capped life, final SoH and revenue, so the spread is exactly zero.
- P-CA-3: collapse1 runs in less than a tenth of ref100's time.
- P-CA-4: collapse1's single-module service life differs from ref100's restricted mean by less than 1.0 year in each scenario.

## Candidate 2: fewer inputs for the emulator (runs: `reduced_inputs_runner.py`)

Refit the restricted-mean-service-life model and the mean-revenue model on the k leading inputs only, k in (10, 8, 6, 4, 2), on the
first n training rows of the first block in Sobol order, n in (100, 200, 300, 400, 500, 600), both scenarios, and score each fit on the
60 holdouts. "Leading" is by the strict refit's posterior expected absolute effect for that response and scenario (`ranks_marcus_*`
point ranks). The dropped inputs still vary in the data; the model sees them as noise. The noise treatment, bounds, starts, seeds and
stopping rule are the campaign's, so that the only change is the input set and the row count. 120 fits; every fitted model is saved.

Measured, per scenario, response and k: the learning curve of holdout RMSE over SD and predictive coverage against n; the smallest n on
the grid at which the registered criteria hold (RMSE over SD below 0.15 and coverage between 0.85 and 0.99); the RMSE over SD at n = 600;
the learned noise constant and whether it ends at its bound; the fit time.
The computing saving is the difference in the smallest n (simulator runs the emulator needs) between k and 10. The accuracy cost is the
rise of holdout RMSE over SD at n = 600 as inputs are dropped.

Predictions, before any run:
- P-CA-5: with all ten inputs, the restricted-mean model meets the registered criteria at n of 400 or fewer in both scenarios.
- P-CA-6: with the four leading inputs, the restricted-mean model at n = 600 fails the RMSE criterion in both scenarios.
- P-CA-7: with the six leading inputs, the restricted-mean model at n = 600 meets the RMSE criterion in both scenarios.
- P-CA-8: with four or fewer inputs, the restricted-mean model's learned noise constant ends at its upper bound (1.0 year squared) in both
  scenarios, because the variance of the dropped inputs exceeds it.
- P-CA-9: with the four leading inputs, the mean-revenue model at n = 600 fails the RMSE criterion in both scenarios.

## What is not claimed

The computing saving of candidate 1 is a measurement on one machine at one setting; the saving of candidate 2 is read from a grid of six
row counts and one seed. Neither is a timed comparison of a reduced simulator against withheld full-model runs, which is what the
companion's Discussion says such a claim needs; the write-up will say which of the two statements each number supports.
