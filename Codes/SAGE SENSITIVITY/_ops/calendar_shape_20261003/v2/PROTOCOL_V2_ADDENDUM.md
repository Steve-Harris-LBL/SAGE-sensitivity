# Calendar-shape screen: version 2 addendum to PROTOCOL.md

Written 2026-10-03 from about 22:40 by Sensitivity 11 (Claude, DELL-17), who took the work over from the Codex session signing
Sensitivity 10 on Steve's instruction typed in the DELL-17 chat at about 22:15 to 22:20: "I want Claude to take over from here, ok?",
"I'm going to bed now;  I want you, Claude, to run this overnight", "good night.  Make sure to run overnight".

PROTOCOL.md (sha256 recorded in the execution freeze) stays in force unchanged. This file adds to it. Every file of the first
version is kept beside this folder as provenance and none is edited. No screen fleet had run, and no screen result existed, when
this addendum, the version 2 design and the version 2 scorer were written. The author of this addendum reviewed the first version
earlier the same day and now holds the pen, so the second reader of version 2 is the Asus lane (execution side); a further
independent read of the scientific text is owed before any of it enters the manuscript.

## 1. What changed from the first version, and why

1. **The scorer applies the campaign's exact-parser rule.** The notebook reads its parameter file with pandas' default parser,
   which is not correctly rounded, so two calendar coefficients run at values 5.67e-13 and 2.31e-13 (relative) from the written
   text in every run made from this bundle (measured on both machines 2026-10-03). The first scorer refused any run listing such an
   entry, which would have refused all 104 runs. Version 2 accepts an entry only when the value the run used equals the default parse
   of the written value exactly (`gp_campaign_6100.classify_mismatches`, the rule the campaign and the validation already use).
   This is not a tolerance. Any other mismatch makes the run invalid. The statement about size applies to the measured settings
   only; it is not a proved bound for every value.
2. **A failed or invalid run is recorded and the rest is scored.** The first scorer raised on a run with a bad status. Version 2
   records the run as failed (a `FAILED_` file) or invalid (bad status, an unexplained override mismatch, overrides that differ from
   the design, wrong bundle identity, wrong fleet membership, a missing table or a missing environment fingerprint), marks every
   comparison that needs it unresolved, and scores the others. It still refuses to score while any job is unattempted, and it
   refuses a job that was attempted in two places.
3. **A within-range yardstick is added (12 fleets, 116 in all).** A tolerance of 0.10 year says whether a change is practically
   material; it does not say how large the change is beside the campaign's leading input. Version 2 adds, at each background and in
   each arm, the source shape with the calendar-loss scale multiplied by 0.8 and by 1.25, the same factors as the shape
   coordinates, with the same seeds. Where a product leaves the ruled range of the calendar-loss scale (0.5 to 2), that side is
   omitted: the cool background (scale 0.5) has only the 1.25 side and the warm background (scale 2) only the 0.8 side. The
   reference (1) and mixed (1.5) backgrounds have both. That is 6 variants in each arm, 12 fleets. Each shape coordinate's change
   is compared with the scale's change on the matching side only.
4. **Every job names its owner and its result folder**, and the design says it is ready to launch. The scientific content of the
   104 original jobs is unchanged; the builder proves this by rebuilding them with the first builder and comparing with the draft
   the Asus verified (sha256 683b339b2b5899a0...).
5. **Per-run evidence that the mapped law ran.** On DELL-17 every screen fleet runs with an observe-only recorder around the
   notebook's calendar update. It records, separately for planning calls and actual module-day calls, which calendar scalars each
   call received and the range of temperature, state of charge and quality it was called with. The recorder returns the original
   result unchanged; the pooled test requires three recorded fleets to equal, byte for byte, fleets produced without it by two other
   runners. The executed ranges are compared afterwards with the grid on which positivity, monotone accumulation and the hold were
   checked (STRESS_ENVELOPE_CHECK.json), and exposure outside that grid is reported, not clipped.

## 2. Notes the first version did not state

- **Shared bootstrap draws.** All comparisons within one background and arm use one bootstrap seed, so their intervals share
  resampled modules. The intervals are descriptive, conditional on the sampled environment, and not independent of each other.
- **The two classifications are not symmetric.** "Material" needs only the point change to exceed the tolerance. "Within the
  tested tolerance" needs the point change and both ends of the interval inside it. Anything else is "unresolved". A material
  verdict therefore carries no interval requirement, and this is stated wherever the counts are reported.
- **Mean final SoH is read beside the number of modules still operating.** Retired modules end at the retirement threshold by
  construction, so a mean final SoH over a fleet in which most modules retired is nearly a constant. The scorer reports the count
  of operating modules in both fleets of every comparison.
- **No numerical comparison with Table 3 or Figure 2.** Those report averages over the ten-input domain of an emulator's slope.
  The screen reports paired simulator changes at four chosen settings over chosen factors. The screen's changes are not placed in
  Table 3 or Figure 2 and are not compared with their entries. The only bridge is the yardstick of item 3, which moves the
  campaign's own calendar-loss scale by the same factor at the same setting.
- **Arms.** "Static" is the legacy price model and "evolving" is the basis price model. Both use the degradation-aware charge
  scheduler. Comparisons are within an arm.

## 3. Predictions added before any result (P-CAL1 to P-CAL4 of PROTOCOL.md stand)

Basis, stated so the predictions can be judged: at constant conditions the source law gives, for ten years at 25 C and 50 percent
state of charge, a calendar loss that changes by a factor of 0.80 and 1.25 for the scale, 0.81 and 1.28 for the exponent
coordinate, 0.905 and 1.10 for the clock coordinate, and exactly 1 for the two q1 slope coordinates, whose factors reach about
0.91 to 1.12 at 39 C and 90 percent. These are arithmetic on the law, not model output, and the fleets may differ because the
schedule responds, cycling adds loss and stress varies.

The yardstick ratio of a shape coordinate on a side is the absolute change in restricted mean service life from the source shape
to that coordinate's endpoint on that side, divided by the absolute change from the source shape to the scale's endpoint on the
same side, at the same background and arm. It is defined only where the scale's change exceeds the tolerance (0.10 year);
elsewhere it is reported as not defined in capped service life and the same ratio is given for mean final SoH where the scale's
change in that exceeds 0.005.

- **P-CAL5.** Wherever at least one module retires before the horizon under the source shape, the scale's change over the factor
  exceeds 0.10 year in restricted mean service life on every side tested.
- **P-CAL6.** In at least one background and arm, the exponent coordinate's yardstick ratio is at least 0.5 on at least one side.
- **P-CAL7.** The clock coordinate's yardstick ratio is below 1 wherever it is defined.
- **P-CAL8.** The yardstick ratios of the q1 temperature-slope and q1 state-of-charge-slope coordinates are below 0.5 wherever
  they are defined.

Each is scored held or failed by the frozen scorer and reported either way.

## 4. Sentences for the yardstick, fixed before any result (those of PROTOCOL.md stand for the tolerance outcomes)

- A ratio of 1 or more somewhere: "At N of M tested settings and sides, changing [coordinate] by the same factor changed
  restricted mean service life at least as much as changing the calendar-loss scale."
- Every defined ratio below 1 and at least one of 0.5 or more: "Each shape coordinate changed restricted mean service life less
  than the same factor applied to the calendar-loss scale; the largest was X of the scale's change ([coordinate], [setting])."
- Every defined ratio below 0.5: "Each shape coordinate changed restricted mean service life by less than half of the change
  produced by the same factor applied to the calendar-loss scale."
- No ratio defined: "The same factor applied to the calendar-loss scale did not change capped service life beyond the tolerance
  at the tested settings, so the yardstick does not size the shape changes there; the comparison is reported in mean final SoH."
- A yardstick fleet failed or was invalid: "The yardstick is missing at [setting]; shape changes there are reported without it."

## 5. Execution, failures and reading

- Allocation: every job is owned by DELL-17 at the freeze. The Asus has no free worker before its validation ends. A job that has
  not started may be moved to the Asus only by a written, dated allocation amendment made before that job starts; nothing else
  about a job may change. A launch on the Asus needs Steve's yes typed in the Asus chat.
- The 12 yardstick fleets are new in version 2 and run last. They do not start until the Asus's own check of this design
  (`--verify-design`, its runner) is on file and passing for the frozen design's hash.
- One driver per results folder. A fleet runs in a fresh process. Numerical libraries are held to one thread.
- A fleet that raises is preserved as a `FAILED_` file with its traceback and is not retried. A fleet cut off by a restart of the
  machine leaves a run folder with no result; on resume that folder is moved aside whole into `interrupted/`, recorded, and the
  fleet is run again from its design entry. A fleet whose process exits without a result for any other reason is recorded as
  failed and not retried without a written, dated decision.
- The source's fail-fast at the scaled asymptote is kept. An occurrence is a failed run, never zero fade, a clipped value or a
  dropped module.
- No result of the screen is read until every job has been attempted and the scorer's hash is in the freeze. The driver's log
  holds run names, status, seconds and failures only. Audits before scoring read identities, statuses and hashes, not responses.
- No coefficient, range, seed, tolerance or background is changed after the freeze. No fit and no expansion follows automatically.
