# Reviewing the earlier twelve inputs before choosing the revised twelve

DELL-17, 2026-09-28. Steve proposes replacing previously unimportant inputs with potentially more influential ones while keeping twelve swept parameters. This is a review of existing archived results and a recommendation, not an adopted parameter selection or launch authorization.

## Evidence and its limits

The earlier twelve are exactly the parameters listed below. The source summaries are `SAGE sensitivity/gp_replacement_20260923/stage4b_static_extension_summary_n600.json` (static, 1,200 training runs) and `stage3_evolving_summary_n600.json` (evolving, 600 training runs). Their three reported responses passed the declared prediction criteria. Effects below are retrieved from `effects.<response>.params.<parameter>.ranking_stat_mean_abs_per_range`, rounded to three significant figures. These are mean absolute slopes scaled by the swept range; duration instead uses the mean absolute two-versus-four-hour contrast. They are neither variance percentages nor, generally, endpoint changes. Revenue is the original-scale lognormal mean, dollars per module.

These results use the superseded cycling law/controller and the old 5–9 degree gradient interval. They provide prior screening evidence only. The incomplete superseded 1–9 campaign has not supplied a validated replacement ranking. Lifetime spread, censoring and revenue per service year did not satisfy the old surrogate's reporting criteria; those diagnostics cannot establish that an input is negligible.

| Earlier parameter | Static mean life (years) | Evolving mean life (years) | Static fifth-percentile life (years) | Evolving fifth-percentile life (years) | Static revenue ($) | Evolving revenue ($) |
|---|---:|---:|---:|---:|---:|---:|
| Calendar anchor | 10.8 | 12.1 | 9.23 | 10.9 | 357,000 | 618,000 |
| Container temperature | 4.02 | 4.43 | 3.16 | 3.64 | 126,000 | 215,000 |
| Calendar SOC-stress coefficient | 2.66 | 2.72 | 2.19 | 2.21 | 188,000 | 109,000 |
| Old cycling exponent | 2.34 | 2.31 | 1.79 | 1.96 | 57,000 | 111,000 |
| Calendar activation energy | 2.26 | 2.47 | 2.87 | 3.17 | 69,700 | 124,000 |
| Degradation price | 1.61 | 0.452 | 1.33 | 0.342 | 46,600 | 32,700 |
| Daily discharge duration | 1.25 | 1.98 | 1.01 | 1.67 | 173,000 | 287,000 |
| Calendar exponent | 1.20 | 1.32 | 0.962 | 1.04 | 38,800 | 62,800 |
| Old cycling rate coefficient | 0.835 | 0.837 | 0.698 | 0.742 | 19,700 | 47,200 |
| Vertical temperature gradient | 0.792 | 0.978 | 1.18 | 1.32 | 22,400 | 43,000 |
| Efficiency and its prescribed thermal/capacity co-set | 0.558 | 0.516 | 0.479 | 0.407 | 34,700 | 60,500 |
| Manufacturing variability | 0.310 | 0.403 | 1.57 | 1.78 | 8,460 | 19,600 |

## Interpretation

The old results do not establish two universally negligible inputs. Manufacturing variability has the smallest mean-lifetime effect but appreciable early-retirement effects. Efficiency is consistently near the bottom for lifetime, but its revenue effects are not automatically negligible. The gradient cannot be discarded on its old narrow-range ranking when the declared range is now 1–9 degrees. The calendar exponent has roughly one-year lifetime effects even over its narrow old interval. The degradation-price effect varies between price scenarios, and the revised controller makes reliance on its old ranking particularly uncertain.

Two replacements are structural: `k_cyc` and `beta_cyc` belong to the retired cycling law. They should be replaced with active Gasper coordinates regardless of old rank. `E_a_cyc` was already fixed, not one of these twelve; it does not free a third slot. This corrects shorthand in earlier relay entries that listed all three inactive legacy parameters together.

## Recommendation for the twelve-input objective

Use the old results to nominate candidates, then check the proposed omissions using small, paired revised-code runs at several representative settings in both price scenarios. Use the same seeds within each pair. Examine mean lifetime, early retirements, revenue and relevant direct fleet-spread diagnostics. Declare acceptable output changes before judging negligibility; use absolute effects and settings-dependent changes so opposite signs cannot cancel. Check the group fixed together before claiming that a reduced design preserves accuracy. Keeping a parameter fixed in the study means fixing it at a declared reference value, not setting it to zero or deleting its physics.

An initial twelve-coordinate option is the ten retained inputs plus Gasper's normalized loss amplitude and accumulation exponent, with depth and rate coefficients held at the source values. This is a restricted cycling-parameter study. The proposed depth and rate coordinates can be compared in the preliminary runs against the weaker retained inputs. If evidence supports a swap, keep the twelve-slot budget; if both shape coordinates warrant inclusion and no two retained inputs meet the omission criterion, explain that tradeoff rather than call two effects zero. The previous fourteen-coordinate proposal remains available for testing but is not adopted as the final campaign design.

No fleet or GP fit was run for this review, no new model-result numbers were generated, and neither manuscript was edited. The quoted values retain their original summary and registry provenance. A pilot is recommended here, not newly launched or specified as a full campaign.
