# Sensitivity driver and pilot preparation on the 6,100 kWh reference (Asus, 2026-09-29, answering FROM-DELL17-810)

Prepared by the Asus execution lane (Sage 24, STEVE_ASUS). Preparation only: no pilot, sweep or GP fit was launched, and the old
hybrid pilot and its 7,055 kWh binding are untouched records. Everything here is in this folder.

## What is runnable now

| File | What it does | Evidence |
|---|---|---|
| `binding_6100.py` | Read-only binding of the 6,100 kWh bundle (433ee151 / 3dab9e4e / bdd42c9c / d2e1b9b5) through its certificate, launch gate, second-run clearance and driver control; finds the repository root instead of assuming it; maps coordinates to overrides, refusing the inactive legacy coordinates and raw coefficients; two PROPOSED mappings (efficiency co-set on fixed hardware, the four cycling scenarios through the unchanged, hash-pinned adapter); the static retirement discharge screen on the loaded bundle | `BINDING_6100.json`: reference mapping exact; the cycling scenarios at their reference return the bundle's five scalars with zero difference; the efficiency co-set at 0.95 changes nothing |
| `sens_driver_6100.py` | One fleet per design point through the campaign's own `run_revision.load_run` and cells 8, 10, 11; per-module identity, seed, rack draw and the standard-normal quality draw z; declared censoring-aware responses with per-run sampling variances; hold incidence in actual module trajectories (the campaign's observe-only recorder); cycling exposure including days that meet the break-in gate; refuses a pilot whose design lacks the lane's and Steve's authorization | `SMOKE_REFERENCE.json`: the reference point with production seeds reproduces the production baseline fleet's first five modules EXACTLY (every column 0.0 difference). `SMOKE_VARIANT.json`: every candidate moved at once, both arms; every override reached the executed effective parameters (two within one unit in the last place, from the notebook's own CSV parser, listed); static and evolving modules paired by id, seed, rack and quality |
| `design_seeds.py` | Purpose-separated seeds from one SeedSequence keyed by a declared label; a check against every seed of the earlier designs found under SAGE/SAGE SENSITIVITY (9 sources); the mapped-coordinate holdout-overlap gate | `CONTROLS_SEEDS.json`: streams differ by purpose and reproduce; a planted duplicate holdout point is refused; a known earlier seed is detected |
| `build_pilot_design_6100.py` | Writes the PROPOSED pilot design (status PROPOSED_NOT_AUTHORIZED, which the driver refuses to run) | `pilot_design_6100_PROPOSED.json`: 104 fleets, static and evolving paired, no retirement screen failure, no seed collision |

## Findings the design must take into account

1. **Dead calendar coordinates.** `calendar_fade_at_horizon`, `alpha_cal`, `beta_cal`, `E_a_cal` (and `k_cyc`, `beta_cyc`, `E_a_cyc`)
   are refused by the release and by the binding. The only calendar direction the code can vary today is `calendar_loss_scale`, a
   whole-component amplitude. Source-consistent calendar shape directions (temperature and SOC sensitivity through q1, the time
   constant q2, the exponent q3) are not defined yet.
2. **Efficiency on fixed hardware.** On 6,100 kWh the four-hour retirement screen fails below eta_bol = 0.9441 (the co-set keeps the
   source drop to the 0.80 threshold, so eta_eol = eta_bol - 0.0333). The old range 0.92 to 0.97 would violate the sizing rule
   over its lower third. The proposal uses 0.945 to 0.97; the alternatives are to allow derating at end of life or to co-vary the
   capacity (a hardware change).
3. **Price span.** The old absolute span 530,000 to 2,120,000 excludes the accepted reference 2,654,784. The proposal varies the
   price as a ratio of the reference, 0.5 to 2 (log), as an independent operating choice at every point; never recalibrated per
   point.
4. **Break-in coupling.** The cycling scenario adapter sets `cycle_loss_scale`, which in the complete model multiplies break-in as
   well as long-term cycling. In both smokes no module-day met the break-in gate (largest 0.72 equivalent full cycles per day
   against 2), so the coupling is inert in these duties; the driver records gate days in every run so that stays measured.
5. **Calendar hold.** Counted per fleet in actual module trajectories; 0 in both smokes (and 29 to 194 hours per 1,000 modules in
   the four-hour production fleets, none in the two-hour fleet).
6. **Censoring.** The proposal keeps the production 25-year horizon. Responses: restricted mean service life to the horizon, share
   operating at the horizon, median and fifth percentile (flagged when not observed), SD, mean revenue, revenue per service year,
   each with its per-run sampling variance (for ticket 93's first treatment, measured per row as ruled).

## The proposed pilot (for the lane and Steve to accept, change or reject)

Structure of the approved hybrid pilot: four backgrounds x (reference + six candidates at low and high) x two price arms = 104 fleets
of 100 modules, one seed pair per background. Retained coordinates varied by background: container temperature, duration,
temperature gradient (1 to 9 C), calendar amplitude, cycling amplitude. Candidates screened: manufacturing spread (0 to 0.2),
price ratio (0.5 to 2), efficiency (0.945 to 0.97), cycling exponent (0.5 to 1.5), depth slope (0.5 to 1.25), rate slope (0.5 to 2).
Tolerances declared in the file (restricted mean 0.10 y, fifth percentile 0.20 y, SD 0.10 y, revenue and revenue per service year
1 percent, share operating 0.01).

## Runtime estimate for that pilot

Measured today: a five-module fleet takes 127 to 160 s, of which about 110 to 130 s is the shared schedule; the production fleets
simulated 6.6 to 10.7 s per module with three fleets concurrent. The four backgrounds differ in how long modules live (the cool,
low-aging one runs most modules to 25 years). Estimate: 15 to 25 minutes per 100-module fleet on one worker, so 104 fleets in about
5 to 7 hours on six workers. The hybrid pilot's 104 fleets took 6 hours on five workers beside other work. The first batch's
measured rate would replace this.

## Remaining scientific choices (the lane's and Steve's)

1. The candidate pool and the retained/screened split above; twelve remains a target, not a list.
2. Calendar shape directions beyond the amplitude, their mapping and their ranges; whether they are scenarios or fit uncertainty.
3. The calendar amplitude range (proposed 0.5 to 2, the old anchor's factor-of-two span).
4. The price: independent operating choice (proposed) or recalibrated per point; its range.
5. Efficiency treatment: fixed hardware with the 0.945 floor (proposed), derating allowed, or capacity co-varied.
6. Adoption of the cycling scenario ranges (FROM-DELL17-744) and acceptance of the break-in coupling while break-in stays inactive.
7. The horizon, the response definitions and the tolerances.
8. For the later GP: the noise treatment is ruled (ticket 93, treatment one); the per-row variances are now produced by the driver.
