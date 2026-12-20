# Sensitivity design implications of the complete Gasper decision

**Current configuration update, September 29:** Steve has now adopted a 25 C nominal container baseline and native 80% service retirement. The applicable sensitivity contract is `SAGE sensitivity/_ops/production_contract_20260929/PROTOCOL_UPDATE.md`, based on `SAGE_production_25C_80_20260929/PLAN.md`. It preserves the Gasper coefficients and physical efficiency curve and requires fresh price calibration. The successful 22 C / 70% calibration discussed below remains historical; its price and parameter hash are not the new reference. Full sensitivity remains held pending the new calibrated release and revised protocol checks.

September 28, 2026. Steve approved Sage 21's recommendation to adopt the complete Gasper 2022 capacity-aging formulation. Sage 21 owns the new versioned model bundle; this lane owns sensitivity design and the companion. This record is a transition plan, not a finalized new parameter box, a model implementation, or permission to launch simulations.

## What remains useful

The target is twelve swept inputs chosen for the scientific questions. Review earlier sensitivities as historical evidence; test suspected omissions with the new simulator; use matched seeds, both price scenarios and multiple relevant outcomes; declare practical tolerances before judging; check omissions jointly; distinguish source-fit uncertainty from assumed transfer scenarios. Preserve all fitted models, versioned execution copies and original result identities. The current hybrid pilot can provide historical or implementation evidence, not new-model negligibility findings.

## What must be reconsidered

The old calendar coordinates `calendar_fade_at_horizon`, `alpha_cal`, `beta_cal` and `E_a_cal` describe the hybrid calendar law. Do not forward them to a new driver as active dimensions without an explicit mathematical mapping supported by the delivered formulation. Verify each coordinate changes the executed model rather than trusting a retained CSV row or name. Preserve source coefficient groups fitted together at the reference case and distinguish any independently imposed scenario variation from their fit uncertainty/covariance.

The four-coordinate cycling adapter was checked for the hybrid's long-term cycling component. Its normalization, single-amplitude redundancy argument and reference control are reusable ideas. They are not a completed sensitivity parameterization of a model that also includes a cycling break-in component or different stress/exposure conventions. Once the release contract arrives, check which coordinates alter each component, whether a common multiplier duplicates another direction, and how any normalization preserves the complete source reference case. Do not silently omit break-in or claim that the old adapter spans all cycling uncertainty.

Operating and heterogeneity coordinates such as temperature, gradient, efficiency co-set, dispatch duration and manufacturing spread remain candidates. Their effects, and the way manufacturing quality is applied to combined components, need new execution checks. Preserve the requested 1–9 degree gradient domain. Twelve is a target count, not evidence that any particular coordinate is negligible.

The delivered scheduler prices predicted CALENDAR damage from the new calendar law; all capacity-loss components advance the candidate/reference state. It does not optimize total cycling damage. Sage 21 confirmed this scope explicitly in the source consultation. The old hybrid-calibrated degradation price and its proposed test range are not the complete-model calibration. Inspect which new input price produces the accepted residual. For the sensitivity sweep, explicitly decide whether degradation price is an independently varied operating choice or recalibrated at each setting; those are different experiments. Do not silently recalibrate each point or reuse the old baseline price as though newly calibrated.

Longer modeled life may increase censoring at the companion's horizon. Check the pilot's censoring, the meaning of reported lifetime summaries and the identifiability of early-retirement comparisons before selecting inputs on those outputs. A surrogate fitting truncated lifetime accurately does not establish an unrestricted lifetime distribution. Reconsider output diagnostics and practical tolerances before new results, if the response regime materially changes; preserve the old declarations as history.

## Contract required from Sage 21 before rebuilding the design

1. Source publication/version and archived author-code identity; exact component equations, combination rule, coefficient values/units and fitted-group relationships.
2. Active, inactive and derived parameter list, with evidence that each active override reaches the executed law.
3. Definitions of SOC/depth, temperature and C-rate stresses, time and throughput exposure, aggregation windows, partial/multi-day cycles, break-in activation and variable-history updates.
4. Application of manufacturing quality, the planning reference and post-retirement policy; distinction between calendar-only scheduling cost and the full capacity-state update.
5. Verified immutable bundle hashes and schema, source-case and numerical controls, remaining source-validation/extrapolation limitations, and the new calibration contract/result.

Then prepare a newly versioned reference configuration and candidate-coordinate proposal; verify normalization/units/identifiability; specify the new pilot before running it; obtain the scoped execution handoff to Asus. Keep old and new results separate. No existing result, rank, pilot pass or campaign authorization is relabeled as belonging to the complete Gasper bundle.

## Immediate coordination

Full sensitivity launch remains held. The already running hybrid Stage A is preserved under its existing authorization; its result cannot automatically trigger Stage B as final complete-model selection. No live source bundle or Asus-owned driver is edited by this lane. Shannon's earlier consultation hold is superseded by the delivered source answer and Steve's bounded-Dell, Shannon-first instruction in FROM-DELL17-758; that owner still must resolve adapter and model-domain readiness before presenting a full comparison.

## Source consultation completed

Sage 21 directly confirmed the frozen contract on September 28, 2026: use the complete Gasper source reference, with independent calendar, long-term cycling and cycling break-in states and the source coefficient groups preserved together. `SAGE_model_revision_20260928_complete_gasper/PARAMETER_CONTRACT.md`, `HANDOFF.md` and `verified_release_manifest.json` govern the implementation. This is a release for porting and domain preflight, not calibrated production lifetimes or field validation. No new sensitivity calculation was launched by this consultation.

Long-term cycling is `(abs(a0 + a1*D + a2*exp(D^2*C^3))*F)^beta`, with finite continuation of its own accumulated loss. Break-in is the separate fitted SOC/depth-dependent sigmoid. A common `cycle_loss_scale` multiplies both cycling curves; quality divides each whole curve. There is no added cycling-temperature term. The former calendar and cycling coordinates identified above are inactive sentinels, not usable sweep directions. The earlier long-term-only adapter is therefore not a complete cycling parameterization.

Paul-facing interpretation questions remain the paper/code break-in gate discrepancy, the energy-throughput proxy for Ah exposure, stress/window extraction, exact finite continuation from zero, external quality/scenario scaling, and the variable-stress calendar inverse. Independent coefficient variations remain transfer scenarios, not source fit uncertainty. Check actual break-in activation across every proposed operating scenario before deciding to omit its parameters.

FROM-DELL17-759 reports an invalid calendar continuation on archived Shannon forcing, with the report at `Funding/results/shannon_calendar_domain_20260928/report.json`. This is now more than an artificial-state witness, but it is still a fixed-history diagnostic, not a new closed-loop SAGE or Shannon lifetime result. Do not repair it by silently clipping, resetting loss or dropping failed design points. The source-model owner must settle continuation before a final sensitivity box or production comparison can rely on it.

## Source rule found after that diagnostic

Sage 21 subsequently located the original paper-linked SimSES calendar implementation in archive DOI `10.14459/2021mp1633017`. This lane independently read the saved `SAGE_model_revision_20260928_complete_gasper/domain_source_review/lfp_sony_gasper.py` and its provenance sidecar. The source explicitly branches on `qLoss >= q1` to set `dq = 0`, then adds the increment to the retained calendar-loss state. It does not reduce accumulated loss to the new asymptote. The preceding strict-refusal release omitted this author-specified continuation.

Sage 21 owns the new version, its hold/resume checks, and replay of the same Shannon forcing with hold-branch exposure recorded. Those results and a new immutable release contract remain pending at this receipt. This source finding alone is not a failed BESS model, validated transfer, a new calibration, or a sensitivity launch authorization. Do not reuse the former frozen hashes for a corrected implementation. In the eventual sensitivity design, record hold activation and duration because changes in those regimes can affect response smoothness and parameter rankings. No arbitrary clipping or source-coefficient retuning is introduced by this note.

## Later verified release and approved finite-horizon calibration

This supersedes the pending-release/calibration status above. The corrected successor is `SAGE_model_revision_20260928_gasper_author_hold/release`, notebook `D3F910EF813C014B...`, with source parameters unchanged. Its manifest records the retained and added checks as passing, and its saved Shannon calendar replay completed. Asus independently checked the files and completed the full-horizon reference preflight. FROM-DELL17-761 and FROM-FAST-469 through 471 distinguish these completed checks from the subsequent censoring decision.

Steve then instructed Asus to use option 2 and rerun calibration. `SAGE_model_revision_20260928_gasper_author_hold_asus/CALIBRATION_OPTION2_PLAN.md` records the approved fixed point: reference net revenue divided by fade at retirement or the declared horizon, whichever is reached first. Since the reference remains in service at the horizon, this is a finite-horizon revenue/fade price, not a retirement-lifetime price. The proposal to extend the calibration reference is not the adopted calibration contract. The separate longer reference is informational only.

This lane read the plan, every note in `registry_rows_calibration_20260928.json`, and `launch_baseline_when_calibrated.log`. The producer's registered calibration converged and the baseline fleet launched. The executable is still `D3F910EF813C014B...`; the calibrated parameters are `44C7ECAE9A5D2531...` and provenance `90711C7C24BF5127...`, in `calibration_20260928_horizon_tol3e-4/calibrated_baseline`. Use the registered `complete_gasper_calibrated_degradation_price_option2_20260928` row and its notes for the price and definition; no numerical result was recomputed here. A fleet launch is not a completed fleet check.

For the sensitivity redesign, the calibrated reference is now available. The revised active coordinates, bounds, response definitions and pilot remain outstanding. Preserve censoring explicitly: a capped duration cannot be labeled an observed full lifetime. Decide the analysis horizon and economic-price treatment in the new design before launch; do not silently substitute the old hybrid pilot's horizon or recalibrate each point. Full sensitivity and hybrid Stage B remain held. Steve assigns the broader physical-transfer assessment to Parameter Transfer; it is not an added execution gate on the authorized numerical work.
