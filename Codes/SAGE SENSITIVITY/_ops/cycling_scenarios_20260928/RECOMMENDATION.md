# Proposed cycling-parameter scenarios for the revised sensitivity study

Prepared on DELL-17, 2026-09-28. This is a tested **design proposal**, not authorization to launch the full campaign. No production notebook, ongoing fleet, or manuscript was changed.

## Recommendation

Adopt Gasper's functional form and reference fit, and sweep four independent coordinates within that family. These ranges are deliberately declared sensitivity scenarios. They are neither confidence intervals on the original fit nor an estimated distribution of BESS properties. No fleet lifetime or financial result was used to choose them.

| Coordinate | Proposed range | Source case | Meaning and basis |
|---|---:|---:|---|
| `cycle_anchor_ratio` | 0.5 to 2, log-uniform | 1 | Half to twice the source's pure cycling loss at a stated reference exposure. A broad factor-of-two scenario, comparable in interpretation to the calendar-anchor scale sweep; no claim that it brackets all batteries. |
| `cycle_exponent` | 0.5 to 1.5, uniform | 1.12847759334355 | Square-root, linear and faster-than-linear accumulation within the same power-law family. The endpoints are chosen mathematical scenarios, not BESS measurements. |
| `cycle_depth_slope` | 0.5 to 1.25, uniform | 1 | Multiplies the depth coefficient while readjusting the intercept to retain the reference loss. Halved through moderately stronger depth dependence. The asymmetric upper limit keeps the signed-rate minimum out of the nominal full-dispatch domain; it is not an empirical upper confidence bound. |
| `cycle_rate_slope` | 0.5 to 2, log-uniform | 1 | Half to twice the coefficient of the exponential rate/depth interaction, with the same anchor constraint. The cubic rate dependence and its coupling to depth remain part of the assumed functional form. |

The baseline is an explicit control, not necessarily the center of each sampling interval. The selected sampling measures define how global sensitivity averages are weighted; they are not population probabilities. Rankings must be reported with those measures and ranges. A narrower-range analysis on the fitted surface can later show how much the rankings depend on these choices, subject to emulator accuracy.

With the ten other coordinates currently listed in Asus's `redo_box.json`, this would be a fourteen-coordinate campaign. Do not retain `cycle_loss_scale` as an additional independent coordinate: it is derived below, and a common rescaling of the three source rate coefficients duplicates its effect. Legacy `k_cyc`, `beta_cyc`, and `E_a_cyc` remain inactive. This does not remove the source law's active exponent.

## Reference point and exact mapping

Choose **1,000 EFC, 60% SOC depth and 0.2C** as a normalization convention. These rounded reference coordinates are selected to make the scenarios interpretable; they are not a measured BESS anchor, a fit to SAGE lifetime, or a claim about the duty's mean stress. In SAGE, EFC is the declared two-sided battery-energy proxy; it is not silently equated with measured Ah-based source exposure.

Let source coefficients be `a0*, a1*, a2*, beta*`, and set:

```text
F* = 1000; D* = 0.6; C* = 0.2
x* = exp(D*^2 C*^3)
A* = a0* + a1* D* + a2* x*
Q* = (A* F*)^beta*

a1 = depth_slope * a1*
a2 = rate_slope  * a2*
a0 = A* - a1 D* - a2 x*
gasper_beta = beta
cycle_loss_scale = anchor_ratio * (A* F*)^(beta* - beta)
```

At constant stress and unit quality, the resulting loss is:

```text
Q(F,D,C) = anchor_ratio * Q*
           * [abs(a0+a1 D+a2 exp(D^2 C^3))/A* * F/F*]^beta
```

Therefore all shape/exponent variants agree at the reference point when the anchor ratio is fixed. The source coordinates reproduce all five production scalars exactly. In variable duty, retain the existing exact virtual-exposure update; do not replace accumulated damage with an evaluation at today's stress. Amplitude and shape are separated at the reference point, not globally orthogonal: the exponent necessarily also changes stress-response elasticities.

The calculated source reference loss is **0.609%** of initial capacity. Across the amplitude scenarios it is **0.305% to 1.22%** at that reference. Those are curve calculations, not simulated fleet outcomes.

`cycling_coordinates.py` is the portable, standard-library-only adapter. It returns existing production parameter names. It requires a source bundle with unit loss scale; its input coefficient gauge is the archived source fit. Keep both the four scenario coordinates and the five derived scalars in each run's provenance. A large or small derived `cycle_loss_scale` when the exponent changes is normalization, not the independently swept damage multiplier.

## Curve checks and the shallow-depth limitation

The implementation uses an absolute value around the signed rate expression, following the archived author code. The source's signed expression crosses zero at **18.1% depth in the zero-rate limit**. The published equation does not print that absolute value. This is a source-implementation convention already carried by SAGE, not a new physical threshold or a finding that shallow cycles cause no damage.

A blanket requirement that the signed rate be positive over all depths from zero to one would reject the source case itself. It must not be used to approve this campaign.

For this proposal, the signed rate is positive and increasing on a screening region of **28% to 90% depth and 0 to 0.2C**. All parameter corners pass; because the signed expression is linear in the two shape coordinates and increases with depth and rate for positive coefficients, the corner/minimum test also bounds the interiors on that region. Loss is finite, nonnegative and nondecreasing with accumulated cycling. We also checked 1,024 interior coordinate sets and the production update directly.

The screening region covers the calculated nominal full-dispatch envelope: the minimum fresh full two-hour discharge swing is **29.8%**, and the maximum rated discharge C-rate under the efficiency/capacity co-set is **0.158C**. These are engineering envelope calculations, not measured exposure minima for every module/day. Partial retirement days, incomplete charging and thermal curtailment can leave that domain.

The tested depth multiplier of 2 moves the zero to **39.0% depth**, within the ordinary full-dispatch region, so it was excluded from the proposal. The selected upper value 1.25 keeps all selected zero crossings at or below **26.5%** in the zero-rate limit. This is a transparent modeling safeguard, not evidence that stronger depth dependence cannot occur in a real battery.

**Before full launch, the pilots must report actual daily depth/rate exposure**, including curtailed/partial days, and count cycling-throughput exposure outside the screen and near the signed-rate zero. Do not clip stresses, discard days, move the guard, or treat out-of-screen exposure as automatically physical or unphysical. If appreciable cycling occurs there, revisit the scenario bounds or the structural limitation in Sage 21 before launch. This design retains the source functional family; it cannot remove every weakness of that family through parameter selection.

The plotted C-rate panel deliberately extends beyond the BESS screening range to make the imposed dependence visible. Its gray band marks the low-rate region. It is not evidence that the current fleets reach 1C. The depth panel displays the inherited shallow-depth behavior explicitly, with the out-of-screen region shaded.

## What was tested

`evaluate_scenarios.py` extracts the actual `GasperLongTerm` class from the calibrated frozen notebook and computes the curves through it. The independent vector equation agrees with that implementation. Checks cover the exact source case, anchor invariance, finite/nonnegative/nondecreasing loss, splitting a constant-stress step, variable-history amplitude scaling, interior coordinates, and refusal of invalid coordinates. No GP was fitted and no fleet was simulated here.

Predictions were written before computation in `PREDICTIONS.md`. P1-P4 held. **P5 failed:** the maximum rate-term-only loss change on the specified grid is **2.74%**, exceeding the predicted 2% limit. This is a maximum on the tested grid, not a proven bound over every stress or a measured fleet sensitivity. The rate coordinate remains included. The failure and its exact value are preserved in `results.json`.

Response calculations past a battery's retirement threshold are mathematical diagnostics; they are not negative capacity forecasts or surviving fleet results. Plots show pure cycling loss only. Calendar damage, module quality variation, scheduling changes and price effects enter the eventual fleet runs, not these curves.

## Files and provenance

- `cycling_scenarios.png` / `.svg`: visually checked four-panel comparison; black is the exact source case.
- `figure_source.csv` and `curve_source.csv`: every plotted or stored curve value.
- `scenario_coefficients.csv`: source and joint-corner parameter mappings.
- `scenario_definition.json`: machine-readable proposed bounds, explicitly `ruled: false`.
- `cycling_coordinates.py`: implementation-ready coordinate mapping and analytic screen.
- `results.json`, `manifest.json`, `registry_rows.json`: checks, hashes and registry records.

Sources: Gasper et al., *JES* 169 (2022) 080518, DOI [10.1149/1945-7111/ac86a8](https://doi.org/10.1149/1945-7111/ac86a8), equations 14-15 and 20, inspected on PDF pages 10-12; archived BLAST-Lite `lfp_gr_SonyMurata3Ah_2018.py` at commit `b093495b47dc40dd96dba865d91f553619501e94`; calibrated SAGE bundle `C2B36A0A/B4905040`. Full hashes are in the manifest. The paper's Table IV omits the depth coefficient; all source coefficients here come from the archived author implementation. SAGE's calendar/cycling hybrid and energy/stress extraction conventions remain declared approximations; the source study's combined-model validation does not transfer automatically.

## Scope of the handoff

Asus may implement and test this proposal under the existing preparation authorization. These bounds are a concrete recommendation for Steve's review; do not label them measured, already ratified, or a reason to lift the campaign hold. The separate degradation-price range and the revised fleet comparisons also remain launch checks. Preserve ongoing frozen runs and masters.
