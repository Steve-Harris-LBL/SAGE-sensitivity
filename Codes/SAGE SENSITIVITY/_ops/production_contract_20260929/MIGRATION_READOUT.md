# Sensitivity preparation after receipt of the calibrated production bundle

Decisions: use the verified 25 C / native 80% retirement bundle as the new reference; implement Marcus's expected-absolute-effect ranking without interval padding; require separate design seeds and a training/holdout overlap gate. Broad sensitivity and the old hybrid continuation remain held. No simulator, GP fit or live manuscript write was performed in this preparation.

## What is ready

- `baseline_binding.py` reads only the frozen calibrated files and readiness evidence. It checks their hashes, the saved passing input price, retirement/hold evidence and the inherited efficiency, voltage and resistance settings. `BASELINE_BINDING.json` is its reproducible receipt. `check_binding.py` passes the checks archived in `BINDING_CHECKS.json`.
- The dry mapping interface supports direct scenario settings for temperature, gradient, duration, manufacturing spread, economic price, and whole calendar/cycling loss scales. Economic price may also be expressed as a ratio of the received reference. This support declares no approved ranges. It rejects inactive legacy coordinates, raw coefficient changes and unreviewed efficiency/shape mappings. Its energy check uses the supplied bundle and is explicitly only a necessary static discharge-energy screen, not full scheduling feasibility.
- `gp_summary_contract.py` and `check_gp_summary.py` implement and test Marcus's ranking statistic and suggested variance bounds. `GP_SUMMARY_CHECKS.json` records the synthetic checks and source hashes. Each draw must be a jointly sampled, already defined effect statistic, with explicit support, units, weights and response transformation. No fitted posterior has been assessed here.

## Why the old driver cannot simply restart

The old `gp_redo_20260928/redo_box.json` still sweeps inactive calendar coordinates. Its price interval excludes the newly calibrated reference; the exact interval and new reference are traceable through the old box and `BASELINE_BINDING.json`. Its efficiency co-set was designed around a different retirement threshold, and its feasibility helper imports canonical parameter values rather than the frozen production bundle. The existing comparison guards can reject that mismatch; this is not a claim that a mismatched run silently executed.

The earlier normalized cycling-shape adapter also needs review for the complete law: `cycle_loss_scale` scales break-in as well as long-term cycling. Normalizing the long-term law by changing that whole-component scale can unintentionally move break-in. The old pilot's near-zero signed cycling-rate exposure must be monitored in the new design. Old low-impact conclusions are screening clues, not findings about the complete model.

## Remaining steps before a scoped pilot

1. Finalize the active candidate pool and bounds against the complete model with the source owner. Twelve is the target after screening, not permission to fill twelve slots arbitrarily. The unchanged-source baseline and scenario multipliers remain distinct from fitted-coefficient uncertainty supplied by Paul.
2. Define efficiency co-settings, price bounds/treatment, and any normalized calendar or cycling shape coordinates. Preserve the selected hardware unless a separate design explicitly changes it. State whether cycling amplitude affects both cycling components and prevent accidental break-in rescaling under a shape change.
3. Port the execution driver to the frozen bundle and pass its loaded parameters into feasibility calculations. Test actual override propagation and reference equivalence in a bounded source-owner smoke, then implement module pairing by original identity/seed rather than resulting quality factor. The dry checks here do not substitute for that smoke.
4. Declare horizon/censoring responses and how their sampling variances are estimated; choose scalar or per-point observation noise. Wire the summary utility to jointly sampled effects with the same evaluation population and definitions for both point ranks and intervals. Preserve fitted GP checkpoints.
5. Register the pilot's comparisons, practical tolerances and predictions before launch. Record purpose-separated random streams and check final mapped training/validation coordinates before any holdout runs. The new full campaign stays held until the selection and design decisions are made.

## Seed collision evidence received

FROM-FAST-496 and `SAGE sensitivity/gp_replacement_20260923/asus_duplicate_point_20260929/reconstruct_duplicate.py` / `.json` identify reuse of an adaptive candidate-pool seed by the later holdout. The saved reconstruction and code were read here; the generating environment was not rerun. The source report also identifies different duration-snapping conventions between the designs. This motivates both seed inventory and coordinate-overlap gates; neither is supplied by a new calendar-date seed alone. Ticket 87 now has an answer available for its remaining independent closeout.

## Evidence and scope

The numerical production reference and calibration conclusions belong to the producer's `prod25_80_*` registry rows and the controller/independent reviews, not a new fleet analysis by this lane. New local evidence consists of saved-file identity checks and synthetic utility tests, recorded in permanent JSON and registered separately. Preparation code is not yet integrated into an executable new campaign. The companion masters remain unchanged.
