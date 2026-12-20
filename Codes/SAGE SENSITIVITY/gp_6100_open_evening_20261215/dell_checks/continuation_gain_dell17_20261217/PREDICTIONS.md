# Predictions for the continuation-gain control and run on DELL-17 (written before either runs)

Written by Sensitivity 16 on DELL-17, 2026-12-17, after the Asus control failed on evolving logRPSY (analysis/continuation_gain/CONTINUATION_CONTROL.json, written 08:50:40 on Steve_Asus).

Script: analysis/continuation_gain_evolving_dell17_20261217.py (sha256 3f48f497608311f1c22c762a4ec47ac01ca9a60a085c0da9e3846dceeaa982f3), which imports continuation_gain_evolving.py (sha256 90e78895...) unchanged and lets only DELL-17 run it, with outputs under analysis/continuation_gain/dell17/. Dry runs on DELL-17 at 4 BLAS threads passed for both modes.

P-CG-1. The DELL-17 control passes the base script's rule unchanged (log-likelihood before and after and holdout RMSE/SD after within 1e-6 relative of October's v3_result.json, coverage equal) for both evolving models. Expected exact or near exact, because October's part C ran on DELL-17 with 4 threads.
P-CG-2. In the run, holdout RMSE/SD falls after continuation for both open-evening evolving models, so the sentence's "fell in all six" still holds.
P-CG-3. The evolving logRPSY continuation stops on the convergence criterion before the 250-iteration limit.

If P-CG-1 fails, the run is not started and the 1e-6 rule is not loosened.
