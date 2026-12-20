# Refit of the first block under a strict stopping rule: AUTHORIZED, RUNNING

Written by Sage 25 (Asus lane) on STEVE_ASUS, 2026-10-03 about 14:00, after Sensitivity 10's review (FROM-DELL17-820) showed that every
optimizer start of the registered fit stopped on the relative reduction of the objective under scipy tol = 1e-4. **Nothing here runs until
Steve orders it** (he may ask Marcus first). When ordered, this file is renamed REFIT_PLAN.md, its status line changed, and the predictions
below stay exactly as written. The registered fit `fits/first_block_20261003_094347/` and its decision stand whatever the refit shows.

## What runs

Fitting only, on the existing 1,320 fleets: the same 600 training and 60 holdout points per arm, the same six responses, kernel (gpCAM 8.4.3
stationary anisotropic Matern 3/2), noise treatment (ticket 93 treatment one for rmst, sd and p05, with the one-constant comparison fits),
hyperparameter bounds, three starts with the same seeds, and five-fold cross-validation. Only the stopping rule changes: L-BFGS-B
ftol 1e-12, gtol 1e-7, maxiter 1000, the settings of Sensitivity 10's continuation with four times its iteration allowance.

    _env\gpcam_env\Scripts\python.exe -u "SAGE\SAGE SENSITIVITY\gp_6100_total_loss_20260929\fit_gp6100.py" --workers 7 --cv 5 --ftol 1e-12 --gtol 1e-7 --maxiter 1000 --tag refit_tight

Output: a NEW folder `fits/first_block_refit_tight_<stamp>/` with every fitted model serialized (folds included), every optimizer attempt
with its stopping settings, and a bound check at a relative tolerance of 1e-3. Keep-awake helper on the fit's process. Controls already run
(2026-10-03 13:5x): with the registered rule the code reproduces the registered static logRPSY fit (same starts, same iterations,
hyperparameters within 1.5e-10 relative); the strict rule is never worse on a synthetic case; the bound check flags 99.99 of 100.

Runtime: not measured. The registered fit took 18 minutes for 78 fits with at most 66 iterations per start; a rough range for the refit is
one to three hours, longer if many starts run to the 1,000-iteration limit.

## Predictions, written before any refit (several are informed by Sensitivity 10's continuation, which is stated)

- P-REFIT-1. For each of the 12 final models, the refit's kept log-likelihood is at least the registered one less 0.01: the same starts,
  followed further.
- P-REFIT-2. Both restricted-mean-life models still meet the registered criterion (holdout RMSE/SD below 0.15, predictive coverage 0.85 to
  0.99).
- P-REFIT-3. The four leading coordinates for restricted mean life (calendar_loss_scale, container_baseline, cycle_exponent,
  cycle_anchor_ratio) keep ranks 1 to 4 in both arms (the continuation moved the six leading effects by under 1 percent).
- P-REFIT-4. The signal variance of all four rmst and p05 final models ends below 99, off the upper bound of 100 (the continuation reached
  36 and 29 for rmst).
- P-REFIT-5. The static logRPSY holdout RMSE/SD falls below 0.10 (registered 0.117; continuation 0.068).
- P-REFIT-6. The SD of life still fails its 0.25 criterion in both arms: a limit of the model's form, not of the optimizer.
- P-REFIT-7. At most 10 of the 114 optimizer starts reach the 1,000-iteration limit.
Each is reported held or failed.

## Order and launch (added at launch; nothing above this section was changed)

Ordered by Steve in the Asus chat (Sage 25) on 2026-10-03 about 17:10, verbatim: "yes, follow dell's recommendations in the relay  strat the
strict refit now". Also relayed from the DELL chat: "Do whatever is the best possible science" (FROM-DELL17-821) and "I want Asus to follow
Dell's recommendations" (FROM-DELL17-823). The file was renamed from REFIT_PLAN_DRAFT.md at launch; the predictions above are exactly as
written at 14:00. Recorded as post hoc remediation beside the registered fit, which stands with its decision. Log: fit_refit_tight.log.
