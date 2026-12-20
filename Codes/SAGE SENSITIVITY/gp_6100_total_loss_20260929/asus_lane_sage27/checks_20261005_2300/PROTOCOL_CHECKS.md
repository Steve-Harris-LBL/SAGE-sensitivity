# Three checks on the Asus, 2026-10-05 night: protocol, job lists, seeds, predictions, stopping rules

Sage 27, STEVE_ASUS, written 2026-10-05 from about 22:55, before any job ran. Asked in FROM-DELL17-872 (Codex on DELL-17) relaying Steve's
words there, "complete the calculations"; covered on this machine by Steve's words typed in the Asus chat at about 19:40, "yes, asus
finish all calculations needed for Marcus". Everything runs in this new folder; no campaign, fit, validation or screen file is touched.
The protocol, the three runners and the scorer definitions below are hashed into `FREEZE_CHECKS.json` before launch. No criterion is
relaxed, no run is discarded, every fitted model and every failed attempt is kept.

Common ground: the 6,100 kWh campaign's calibrated bundle and driver (`sens_prep_6100_20260929_asus/sens_driver_6100.py`, through the
frozen validation runner's `make_task` and `one_v`); the fitting code `fit_gp6100.task_fit_all` and `gpfit_common` unchanged; the strict
stopping rule (ftol 1e-12, gtol 1e-7, at most 1,000 iterations per start, three starts, seed `gc.SEED`); the registered holdout criteria
(RMSE over SD below 0.15 for restricted mean service life and log mean revenue, coverage 0.85 to 0.99) on the 60 holdouts. The holdouts
have been inspected many times since 2026-10-03; every use of them here is a post hoc robustness check, not an independent confirmation.

## Check 1: repeated training designs (`item1_repeated_designs.py`)

What: the reduced-input study of `cost_accuracy_20261005` again under three permutations of the 600 first-block training settings,
nested prefixes n in (100, 200, 300, 400, 500), k in (10, 8, 6, 4, 2) leading inputs, responses restricted mean service life and log
mean revenue, both scenarios, strict rule, three starts, campaign noise treatment and bounds. The n = 600 point of every curve is the
whole block in every permutation and is already fitted (`cost_accuracy_20261005/reduced_inputs`); it is reused and marked so.
Input order: the strict refit's point ranks of the posterior expected absolute effect for the response and scenario (`ranks_marcus_*`),
which come from models fitted on the 600 training rows alone; no holdout informs the order. The same three permutations serve both
scenarios. This measures sensitivity to which training runs are used, not to a new Sobol design.
Seeds: permutation i (1, 2, 3) is `numpy.random.default_rng(20261006 + i).permutation(600)` applied to the rows sorted by Sobol index.
Jobs: 3 permutations x 2 scenarios x 2 responses x 5 k x 5 n = 300 fits. Five workers.
Scorer: for each (permutation, scenario, response, k): holdout RMSE over SD and predictive coverage at each n; the smallest n on the
grid at which both criteria hold, read as a grid point and not as a threshold; across the three permutations and the Sobol order of
the first study (four designs): the range of RMSE over SD at each n and k, and whether the smallest passing n agrees.
Predictions:
- P-RD-1: with ten inputs, restricted mean service life meets both criteria at n = 100 in at least two of the three permutations in each scenario.
- P-RD-2: with four inputs, no permutation reaches the criteria at any n for either response in either scenario.
- P-RD-3: with ten inputs, the range of restricted-mean RMSE over SD across the four designs is below 0.03 at n = 300 and at n = 500 in each scenario.
- P-RD-4: at n = 500, RMSE over SD increases from k = 6 to k = 4 to k = 2 in every permutation, scenario and response.

## Check 2: fleet collapse at the screen's cool, warm and mixed settings (`item2_fleet_collapse_settings.py`)

What: as `cost_accuracy_20261005/fleet_collapse_runner.py` at the reference setting, now at the calendar-shape screen's three other
backgrounds, taken verbatim from `_ops/calendar_shape_20261003/v2/DESIGN_V2.json` (`backgrounds`), with that screen's seeds for each
background (one random seed and one fleet seed per background, shared by both scenarios; the bootstrap seed per background and scenario).
At each setting and scenario: `ref100` (100 modules, spread and gradient as the background declares), `collapse100` (100 modules, spread 0,
gradient 0), `collapse1` (one module, spread 0, gradient 0). The collapse keeps the source aging laws and the dispatch; it changes only
the two inputs that make modules differ. A fleet of one module is one 1,000 kW, 6,100 kWh system; its responses are that module's.
Where every module of a fleet survives 25 years the capped responses cannot move and nothing about uncapped life is inferred.
Jobs: 3 settings x 2 scenarios x 3 fleets = 18 fleets. Worker allocation: three processes, one per setting, each running its six fleets
in sequence (static ref100, collapse100, collapse1, then evolving), so that the three timings of a triple are sequential on one process;
the other two processes and the check-1 and check-3 workers share the machine throughout, so the times are specific to this machine
under that load and only their ratios within a triple are read.
Scorer: per fleet, the driver's seconds, restricted mean service life, fifth percentile, spread, share operating, mean final SoH, mean
revenue, revenue per service year; per triple, the ratio of ref100's seconds to collapse1's, the change of each response from ref100
to collapse1 and to collapse100, whether collapse100's modules are identical, whether collapse1 equals collapse100's module, and whether
ref100's fleet table equals DELL-17's `cal_{background}_{arm}_source_shape` table (the screen's published-law fleet, same bundle and seeds).
Predictions:
- P-FC-1: ref100 reproduces DELL-17's screen fleet table byte for byte at all six setting and scenario pairs.
- P-FC-2: collapse100's 100 modules are identical (one distinct lifespan, final SoH and revenue) at all six, and collapse1 equals that module.
- P-FC-3: the time ratio ref100 over collapse1 lies between 3 and 8 at all six.
- P-FC-4: at the cool setting every module of every fleet survives 25 years, so the capped responses do not change while mean final SoH does.
- P-FC-5: at the warm and mixed settings the collapse changes restricted mean service life by between 0.3 and 4 years in magnitude, in
  the same direction (longer under the collapse) in all four, as at the reference setting.

## Check 3: optimizer robustness of the diagnostic models (`item3_optimizer_continuation.py`)

Audit of the saved records first (the strict refit's `fit_{arm}_{resp}_final.json`, six models: share operating, log mean revenue, log
revenue per service year, both scenarios), done before this protocol was written: seven starts stopped at the 1,000-iteration limit
(static share operating attempts 0 and 1; evolving log mean revenue attempts 0 and 2; evolving share operating attempts 0, 1 and 2, the
kept one among them); the other eleven stopped on the relative-reduction criterion. Every start of all six models ended with a projected
gradient far above the gradient tolerance (0.03 to 9.9), so no start stopped on the gradient criterion; the two best starts of each
model agree to within 0.02 log-likelihood units.
What: continue the seven starts that stopped at the limit from their saved end points under the same objective, data, kernel, noise
treatment, bounds and tolerances (ftol 1e-12, gtol 1e-7), with ONE predeclared cap of 3,000 further iterations each. As controls, continue
the kept start of each of the three models whose starts all converged (static log mean revenue attempt 1, static log revenue per service
year attempt 1, evolving log revenue per service year attempt 2): they should stop at once. The original models and records stay.
Jobs: 10 continuations. Three workers, one thread each.
Scorer: per continuation, the stop message, iterations used, whether the cap was reached, the objective before and after and its rise, the
projected gradient after, the hyperparameters at a bound; per model, the best end point among its continued starts against the saved
kept model: holdout RMSE over SD and coverage, the number of holdout posterior means outside the physical range, the posterior expected
absolute effects and point ranks of the ten inputs (the campaign's `marcus_ranks`), and whether any point rank changes. A better stop
does not make a diagnostic model primary; the readings stay diagnostic.
Predictions:
- P-OR-1: every continued start ends on the relative-reduction criterion within 3,000 further iterations.
- P-OR-2: each continued start's objective rises by less than 1 log-likelihood unit.
- P-OR-3: no point rank of the ten inputs changes for any of the three models, best continued start against the saved kept model.
- P-OR-4: the holdout pass or fail result of each model is unchanged.
- P-OR-5: each control continuation stops within 5 iterations and moves the objective by less than 1e-6.

## Order, resources and reporting

All three start together: check 3 with three workers, check 2 with three processes, check 1 with five workers, eleven threads on eight,
so every job runs slower than alone and the only timings read are the ratios within a check-2 triple. Expected to end, in order, check 3,
check 2, check 1; durations are projections and are refined from the first finished jobs. Check 3's optimizer evidence is reported
before any effect result. Every number goes to the registry under writer sage27-asus-1003 with this machine named; one ledger row per
check as JSON for DELL-17. Nothing here changes a document; DELL-17 writes and verifies before incorporation.
