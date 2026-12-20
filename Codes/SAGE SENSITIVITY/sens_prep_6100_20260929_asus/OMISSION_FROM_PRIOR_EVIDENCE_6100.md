# Omitting candidates on the evidence already evaluated (6,100 kWh reference)

Written by Sage 25, the Asus lane (STEVE_ASUS), on 2026-09-29 at about 21:10. It applies Steve's ruling of about 20:50 that day,
given in the Asus chat and relayed as FROM-FAST-520: "Use previously evaluated sensitivities to decide which are most likely to be
negligible, and eliminate those." This is a proposal to the sensitivity lane, which owns the design. No simulation, pilot or fit was
run for it, and nothing was launched. Every number below is in `OMISSION_EVIDENCE_6100.json`, which `omission_evidence_6100.py`
reads from each number's own source file, with that file's hash.

## Proposal

Omit one candidate: the cycling rate slope. Hold it at its source value, a slope of 1, which leaves the fitted rate coefficient
unchanged and reproduces the reference exactly (`BINDING_6100.json`). Keep the other ten coordinates.

## Why the rate slope can go

1. **Measured.** In the hybrid selection pilot of 2026-09-28, moving the rate slope from half to twice its source value changed no
   response by more than 1.7 percent of that response's tolerance. That held in all 24 paired comparisons: four backgrounds, two
   price arms, three comparisons each. The largest effect was in the two-hour, high-cycling background, where cycling matters most.
2. **Why the result carries over to the 6,100 kWh model.** The long-term cycling law in the 6,100 kWh model has the same form and the
   same four coefficients as the pilot's, checked digit for digit. The rate term of that law changes appreciably only at charge and
   discharge rates far above what a module reaches here. With 1,000 kW on 6,100 kWh, no module in the proposed box exceeds a rate of
   about 0.18 of its nominal capacity per hour. At every depth and at every rate up to 0.25, the rate slope moves the stress factor of
   the cycling law by at most 0.25 percent of its value at the reference stress. That is a calculation on the cycling law alone and
   not a model output; the measured effect is the pilot's.
3. **Limits.** The pilot ran the hybrid model (the old calendar law), at 7,055 kWh, with calendar-only charging, fleets of 100
   modules and a 20-year horizon. In its cool background every module was still in service at 20 years, so there only revenue could
   show an effect. None of these differences acts on the cycling rate term, which is why the omission rests on them so little.

## Why each of the others stays

Tolerances as declared: 0.10 years on mean life, 0.20 years on the fifth-percentile life, 0.10 years on the spread, 1 percent on
revenue. "Morris" is the ticket 76 screening on the superseded model, static and evolving arms; its effects are mean absolute
elementary effects over each parameter's old range.

| Coordinate | Earlier evidence | Source |
|---|---|---|
| Manufacturing spread | Smallest effect on mean life (0.25 to 0.28 years), but 0.95 to 0.96 years on the spread, the second largest spread effect of the twelve, and about 1 year on the fifth percentile. The hybrid pilot could not judge it, because its comparison rule matched modules by quality factor, which this coordinate changes. | Morris; hybrid pilot |
| Efficiency | Up to 73 times the revenue tolerance over 0.92 to 0.97. The agreed range, 0.945 to 0.97, is half as wide, so still many times the tolerance. | Hybrid pilot |
| Degradation price | Up to 38 times the mean-life tolerance. In the 6,100 kWh production fleets, charging degradation at the calibrated price instead of not at all lengthened mean life by 0.97 years. | Hybrid pilot; registry `prod6100_pair_price_minus_baseline_service_life_years_20260929` |
| Cycling depth slope | Up to 6.1 times the revenue tolerance. | Hybrid pilot |
| Cycling exponent | Never tested on this law. The retired law's exponent had the fourth largest effect on mean life, 2.2 years. | Morris |
| Cycling amplitude | Cycling is about a fifth of the fade at the reference (0.042 of 0.200). The retired law's cycling coefficient, which set its amplitude, moved mean life by 0.56 years. | 6,100 kWh calibration; Morris |
| Container temperature, duration, calendar amplitude, temperature gradient | Among the largest effects: mean life 3.5, 1.3 to 1.6, 9.8 to 10.6 and 0.58 to 0.59 years. The gradient's figure is over the narrow old range of 5 to 9 degrees; the ruled range is 1 to 9. | Morris |

## What this leaves

Ten swept coordinates, with the cycling rate slope held at its source value. If the target of twelve stands, two places remain for
calendar shape directions, which are not yet defined; that is one of Steve's open choices. The calendar is about four-fifths of the
fade at the reference (0.158 of 0.200), and today the model can vary it only as a whole.

The proposed pilot of FROM-FAST-519 was built to test candidates for omission. Under the ruling that purpose is settled from the
earlier evidence, so it is not proposed to run as designed. `PROPOSED_BOX_6100.json` lists the ten coordinates, their ranges and
whether each range is ruled.
