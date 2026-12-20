# Continuation gain, evolving models (open-evening rerun)

Written by Sensitivity 16 on DELL-17, 2026-12-17. Recomputes the SI sentence that begins "We continued six models from their saved
parameters..." for the rerun with discharge allowed until midnight. Script: `continuation_gain_evolving.py` (its header has the details).

October continued six registered-rule models on DELL-17 (static logRPSY, logR, rmst, frac_op; evolving logRPSY, rmst). The static fits did
not change (`STATIC_REPRODUCED.json`), so this script continues only evolving logRPSY and evolving rmst of
`fit_open_evening/fits/first_block_registered_rule_20261216_203711` and carries October's four static results over.

Run on STEVE_ASUS, from `Codes`, in this order:

1. `_env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --control --dry`
2. `_env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --control`
   About 4 to 5 minutes. Writes `continuation_gain/CONTINUATION_CONTROL.json`.
3. `_env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving.py" --run`
   At most about 8 minutes. Writes `continuation_gain/run/CONTINUATION_GAIN.json`; its `sentence` block holds the four gains and whether
   the holdout error fell in all six.

What passes. The control continues October's two evolving models on October's rows and must match `v3_result.json` to 1e-6 relative in
the log-likelihood before and after and the holdout RMSE/SD after, with equal coverage. October ran this on DELL-17 and never reproduced
it, so the control is the first cross-machine reproduction; if it fails, the JSON shows the tolerance it did meet. Do not loosen the rule
in the script. `--run` refuses unless the control passed on STEVE_ASUS with the same thread count.

Threads: 4 by default, because October's script set 4 (`setdefault`) and DELL-17 had no override. Use `--threads N` on both steps if a
different value is ever needed; the run refuses a value that differs from the control's.

Dry runs on DELL-17, 2026-12-17: both passed. At the stored hyperparameters, October's two models matched `v3_result.json` exactly; the
open-evening models matched their fit records to within 1.4e-13 relative. Every model held exactly the training rows that the script
rebuilt.
