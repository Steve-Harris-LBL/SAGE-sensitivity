# Sensitivity readiness after the production fleets finished

The production-computation wait is over. `SAGE_production_6100kWh_total_loss_20260929/asus_run2/pipeline_completion.json` reports all three arms complete. The Asus reports no campaign running in FROM-FAST-516; the source/release and fleet reviews are recorded in FROM-DELL17-807 and 809. This establishes the production reference, not readiness of a new sensitivity campaign.

The new source is `SAGE_production_6100kWh_total_loss_20260929/asus_run2/calibration/calibrated_baseline/`:

- Notebook SHA256: `433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61`.
- Parameters SHA256: `3dab9e4ea34f92ca0f34e41aa4ddc1e801581c54f770d938afbbb115d67ad660`.
- Provenance SHA256: `bdd42c9cf0c67d19130ce3fa1ba877dc07ec80d1dd95898c91c8574ae857dc5e`.
- Provenance checker SHA256: `d2e1b9b55358d72271637dae655e6885b7496f6239fa9d589510b2897c93ca7c`.

These hashes were recomputed on DELL-17 and agree with this calibration's certificate. It retains 25 C, native 80% retirement and the 25-year horizon, changes the reference capacity to 6100 kWh, and prices total predicted degradation in charging candidates. The producer's accepted calibration input is the reference price; it meets the recorded tolerance, without a claim that an exact fixed point exists.

`BASELINE_BINDING.json`, its source utility and its passing checks remain evidence for the earlier 7055 kWh configuration only. They must not be relabeled as validation of the new bundle. The companion folder's move under `SAGE/SAGE SENSITIVITY/` also requires correcting any relative-root assumptions in the new utility/driver. Preserve the earlier outputs and prepare a separately versioned binding and driver.

## Work to put on Asus now

Prepare the driver migration and a concrete bounded parameter-selection pilot against the source above. Carry forward the approved gradient domain and screening objective. Inventory active coordinates and propose bounds, handle efficiency/duration feasibility using the loaded bundle, preserve module pairing by identity/seed, and implement seed/holdout-overlap checks. Identify any scientific choices that the prepared code cannot resolve. Source-owner consultation has been requested in Sage 21 before any new sensitivity execution.

Known remaining decisions/checks are the active parameter pool and final selection, source-consistent calendar/cycling shape mappings, economic-price range, and response treatment where modules have not retired by the horizon. Censoring now occurs even in the completed two-hour reference arm; an ordinary mean of observed durations must not be reported as mean retirement lifetime. The old 23 preparation checks do not settle these matters.

The previously ruled treatment of per-run sampling variance plus a learned extra term remains the noise-protocol starting point (ticket 93); measure it on the new response definitions and data, and implement it without double counting. Marcus's September 28 recommendations and the tested expected-absolute-effect summaries carry forward. His September 29 email requests another manuscript review after reruns and revision, not another permission step before authorized preparation.

No full campaign launch is ordered by this readiness check. The next execution is the bounded pilot after its actual design and driver checks are ready, followed by review and the final sweep. Request an Asus-side estimate after the actual pilot design is fixed rather than borrowing the obsolete campaign's timing.
