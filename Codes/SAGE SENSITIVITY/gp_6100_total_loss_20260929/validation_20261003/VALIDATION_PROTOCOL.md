# Simulator validation runs for the 6,100 kWh GP sensitivity campaign: protocol, frozen before any run

Written by Sage 27 (the Asus lane) on STEVE_ASUS, 2026-10-03 (Saturday), between 17:25 and 17:45, while the strict refit was still
running. **STATUS: FROZEN, NOT LAUNCHED.** A launch needs Steve's yes typed in the Asus chat, and DELL-17 settles the scope first
(FROM-DELL17-821: one launch, not two competing designs). Nothing in this file is edited after the freeze; corrections go to
`AMENDMENTS.md` beside it with the time they were made.

## What was asked

FROM-DELL17-821 (the pen-holding sensitivity session): a separate, bounded validation protocol recorded before any further data:
finite-difference pairs with common module and environment random streams; environment-only replicates with module identities fixed;
separate from training and the original holdouts; dominant and weak inputs, interior and cap-adjacent regions, both price scenarios;
locations, seeds, step sizes, scoring and the reading of pass and fail frozen before running and not chosen to flatter the emulator; a
check that the runner really holds the streams fixed; a run count and a runtime.

FROM-DELL17-822 (the independent reviewer), three requirements: (i) sweeps along the calendar-loss scale at fixed other inputs and
common streams, several points over the whole range at several settings, so that the simulator itself says whether the share operating
and the service life are monotone in that input; (ii) pairs in each weak input at settings where the fleet record shows every module
operating with margin, where the reviewer infers a true slope of zero, and pairs at the edge of that region; (iii) settings fixed before
any emulator prediction at them is looked at.

## What an emulator was and was not used for

The design builder (`build_validation_design.py`) reads the campaign's frozen design, the simulator's records of the first block (run
summaries and fleet tables) and the parameter mapping. It does not import gpCAM, load a fitted model, or read any prediction, effect or
rank file. One thing does come from the registered fit: the declared split of the ten inputs into four leading ones (calendar_loss_scale,
container_baseline, cycle_exponent, cycle_anchor_ratio) and four weak ones (degradation_price_ratio, sigma_manufacturing_quality,
cycle_depth_slope, eta_bol), which are ranks 1 to 4 and 7 to 10 for restricted mean life in both arms of the registered table. No
emulator prediction at any validation setting had been computed or read by this session when the design was frozen; the scoring code is
the first thing that evaluates an emulator there.

## How the simulator draws its random numbers (read from the bundle notebook 433ee151, cells cited by the campaign runner's numbering)

- `random_seed` seeds one generator inside `generate_sage_environment` (cell 5). It draws, in a fixed order and each time for every hour
  of the horizon: outdoor temperature noise, its forecast error, container temperature noise, its forecast noise, then the price noise,
  spike and forecast draws and the outage flags of the selected price model. No draw's count depends on a parameter. The container
  setpoint enters by addition and consumes no draw. So one `random_seed` gives one weather realization for both price models and one
  price realization per price model, whatever the ten coordinates are.
- `fleet_seed` seeds one generator in the fleet cell (cell 11) that draws each module's `asset_seed`; the module then draws, from its
  own generator, one standard normal (its quality, scaled by sigma_manufacturing_quality) and one uniform (its rack position). A module
  draws nothing else.

So "common module and environment streams" means the same `random_seed` and `fleet_seed`; "environment-only replicate" means a new
`random_seed` with the `fleet_seed` kept. This is a reading of the code. The runner measures it (see the stream check and the
fingerprints below), because a claim about what the model produces is measured from the model.

## The runs (`VALIDATION_DESIGN.json`; one run is one 100-module fleet over 25 years through `sens_driver_6100.one`, unchanged)

Every pair has half-width H = 0.05 in the unit cube of the mapped coordinates (log coordinates in log space), so a pair spans one tenth
of an input's range. The recorded service life is resolved to one hour, so a pair at common streams resolves differences far smaller
than that span produces.

| Block | What | Fleets (static + evolving) |
|---|---|---|
| R | Reproduction: one stored first-block training fleet per arm rerun unchanged. Runs first; the fleet table must be byte-identical or the run stops. | 1 + 1 |
| C | Sweeps along the calendar-loss scale: nine points equally spaced in the log of the scale from 0.5 to 2, at four settings of the other nine inputs (S0: every other input at its reference value; S1 to S3: three points of a new scrambled Sobol sequence). One environment seed and one fleet seed per setting. | 36 + 36 |
| D | Pairs in each of the four weak inputs around stored first-block training settings chosen, per arm, from that arm's fleet records by a seeded draw: three where every module operates at 25 years and the lowest final state of health is at least 0.82 (the reviewer's region; 59 static and 74 evolving settings qualify), two where every module operates and the lowest final state of health is below 0.805 (7 and 8 qualify), two where the share operating is 0.90 to below 1 (52 and 54 qualify). The pair is [u - H, u + H] around the training value u, shifted to stay inside the box, and uses the training run's own two seeds, so the stored training fleet is its common-stream centre. | 56 + 56 |
| A | Stars at six new locations: the centre; minus and plus H on each of the nine continuous inputs; the two other durations. Locations are the first two candidates of each class in a new scrambled Sobol sequence of 256 candidates (continuous inputs in [H, 1 - H]). The class of a candidate is the mean recorded share operating at 25 years of its eight nearest first-block static training settings: retired below 0.05, transition 0.25 to below 0.75, operating at least 0.75. One environment seed and one fleet seed per location, the same in both arms. | 126 + 126 |
| B | Environment-only replicates: the centre of every A location at four further environment seeds, the fleet seed unchanged, so each centre has five environment realizations of the same 100 modules. | 24 + 24 |
| E | OPTIONAL and separable: at every A location, the calendar-loss-scale pair and the price-ratio pair repeated at the first two further environment seeds of block B, so that each of those paired differences is seen under three environments. | 48 + 48 |

Core (R, C, D, A, B): **486 fleets**. With E: 582. The reviewer's requirements alone (R, C, D): 186.

One change was made while building, before anything was chosen or frozen: the operating class of block A was first "above 0.95", which
found one candidate in 256 because a mean over eight neighbours in ten dimensions is smeared (its largest value was 0.958). It was
changed to "at least 0.75" on that count alone. The class only stratifies the locations; the regime of each location is then measured by
its centre run.

Gates passed at the build (recorded in the design file): every run maps in its arm and passes the static retirement discharge screen
(smallest margin 14.67 kWh); all new seeds are distinct and new against every earlier design, the campaign's included; every setting of
blocks A, B, C and E is at least 0.32 from any first-block training or holdout setting in the unit cube (the campaign's tolerance was
0.01); everything is inside the ruled box. Block D sits beside training settings by design and reuses their seeds on purpose; block R
repeats a training run on purpose. No validation run enters any training set. Adding data to a fit would need its own ruling.

## The runner and what it refuses (`validation_runner.py`)

The campaign driver runs every fleet unchanged. The runner adds one observe-only recorder around the notebook's environment generator
(it calls the original and returns its result unchanged) that writes, per run, a fingerprint of the market and weather series and the
price summaries of the executed environment. It refuses to run unless this freeze matches the files, the stream check has passed for
this design, and `LAUNCH_AUTHORIZED.json` quotes Steve's yes typed in the Asus chat, names the blocks, and carries this freeze's hash.
Launch as the campaign was launched: by nohup from Git Bash with the dv interpreter, on mains, with the keep-awake helper on the driver.

Stream check (`--stream-check`, eight five-module fleets, TEST values, minutes): a repeat of one setting in a separate process must be
byte-identical; a pair in the calendar-loss scale, in the container temperature and in the quality spread must share the market and
weather fingerprint, the container noise, the module identities and the quality draws; an environment replicate must change the
environment and keep the modules; a different fleet seed must change the modules (the known-bad control: the identity check can fail);
the evolving arm must keep the modules and the outdoor temperature and change the prices. It runs after the strict refit has finished,
so that it does not slow the fit, and before any launch.

## Scoring, fixed before any run

Responses are the six of the fit on their modelled scales: restricted mean service life, SD and fifth percentile of the capped life,
share operating at 25 years, log mean revenue, log revenue per service year. Both emulators are scored, separately and by the same code:
the registered fit `first_block_20261003_094347` and the strict refit. A slope is a difference between the two members of a pair divided
by their distance in the unit cube, so it is per full swept range; for duration it is the contrast between 2 h and 4 h.

- **V0, streams.** Within a group that shares a `random_seed` and an arm, the market and weather fingerprints must be identical; within a
  group that shares a `fleet_seed`, the module ids, seeds and rack draws must be identical and the quality draws equal to 1e-9. A group
  that fails is void and is reported as void.
- **V1, reproduction.** Both reruns of block R byte-identical to the stored fleet tables.
- **V2, monotonicity along the calendar-loss scale (block C).** For each of the 64 steps between neighbouring sweep points (8 steps, 4
  settings, 2 arms): the change of the share operating and of the restricted mean life, and the number of modules, matched by id, whose
  own capped life rises. The simulator is called monotone in a response if no step raises it; otherwise every rise is listed with its
  size. Then, for each emulator, the posterior mean at the same nine points, the number of steps at which it rises, and how many of the
  nine simulator values fall inside the 95 percent predictive interval.
- **V3, the plateau (block D, the three settings per arm with margin).** For each of the 24 pairs: whether every module operates in both
  members, and the differences of restricted mean life and of the share operating. The reviewer's inference holds at a setting if all four
  of its pairs give exactly zero for both. Then, for each emulator, the posterior expected absolute slope on the same pairs: what the
  tabulated statistic attributes to those inputs there.
- **V4, finite differences (block A, and the edge settings of block D).** For each pair and response: the simulator slope; each emulator's
  posterior mean and SD of the same difference from the joint posterior at the two settings; the standardized difference. For each
  input, arm and response: the mean over the locations of the absolute simulator slope, beside the emulator's posterior mean and 90
  percent interval of the same statistic on the same pairs (2,000 joint draws) and the absolute slope of its posterior mean. Reading:
  **consistent** if the simulator's value lies inside that 90 percent interval, **emulator high** or **emulator low** otherwise. Also: for
  the four leading inputs, at how many of the six locations the sign of the emulator's mean slope equals the simulator's; the simulator's
  own ranking of the ten inputs by mean absolute slope over the six locations beside the emulator's on the same pairs. Six locations per
  arm is a small sample and the report says so with every such number. Second differences from each star are recorded, with no reading.
- **V5, environment-only variance (block B with the A centres).** For each location, arm and response: the sample variance over the five
  environment realizations of the same modules; pooled over the six locations (24 degrees of freedom) with its 95 percent chi-square
  interval. Beside it: each emulator's learned noise constant and, where the fit used it, the mean per-run sampling variance. Reading:
  the noise model **understates** the noise of a response in an arm if the lower end of the pooled interval exceeds the learned
  constant; otherwise it is consistent or conservative. The six locations are stratified two per class, not a uniform sample of the box,
  and the report says so.
- **V6, paired differences across environments (block E, if run).** For each location, arm and the two inputs: the SD over three
  environments of the paired slope, beside the slope's mean. This says how far one environment's pair can be from the mean slope the
  emulator models, and the standardized differences of V4 for those inputs are recomputed with it.

Nothing is tuned after the runs. Every number goes to the registry under the Asus writer label and the findings to the SAGE ledger.

## Predictions, written before any validation run

- P-VAL-1. Both reruns of block R are byte-identical to the stored fleet tables.
- P-VAL-2. At all six plateau settings (three per arm) every one of the four weak-input pairs gives exactly zero difference in restricted
  mean life and in the share operating: the reviewer's inference holds.
- P-VAL-3. The restricted mean life and the share operating do not rise at any of the 64 steps of block C.
- P-VAL-4. In both arms the four leading inputs have the four largest simulator mean absolute slopes of restricted mean life over the six
  A locations.
- P-VAL-5. For each of the four weak inputs in both arms (eight comparisons), the simulator's mean absolute slope of restricted mean life
  over the six A locations is below the registered fit's tabulated posterior expected absolute effect (static 1.118, 1.012, 0.846, 0.798
  years for the price ratio, quality spread, depth slope and efficiency; evolving 0.748, 1.000, 0.885, 0.799).
- P-VAL-6. The SD of restricted mean life over the five environment realizations is below 0.5 years at every A location in both arms.
Each is reported held or failed.

## Run count and runtime

Measured in the first block on seven workers: 1,523 s per static fleet and 1,600 s per evolving fleet on average (95th percentile 2,116 s;
fleets in which every module survives take longest), 572.6 worker-hours for 1,320 fleets. At that rate the core 486 fleets need about 211
worker-hours, **30 to 35 hours on seven workers** on mains without sleep (the upper figure if the 214 fleets of blocks R and D and of the
operating-class locations run at the 95th percentile). Block E adds 96 fleets, about 6 hours. Blocks R, C and D alone are 186 fleets,
12 to 14 hours. These are projections from the measured rate, not measurements of this design. The runner is restartable: a run whose
summary exists is skipped.

## Not changed

The aging law, the 25-year horizon, the ruled box, the hyperparameter bounds, the registered fit and its decision, the strict refit, the
training and holdout sets. No manuscript or companion file is written from the Asus.
