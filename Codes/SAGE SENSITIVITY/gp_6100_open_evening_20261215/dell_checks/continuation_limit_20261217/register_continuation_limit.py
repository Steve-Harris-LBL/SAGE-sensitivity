"""Registry and ledger rows for round 10 of the companion SI (Sensitivity 16, DELL-17, 2026-12-17); every value read from CONTINUATION_LIMIT.json."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; C = json.load(open(H / 'CONTINUATION_LIMIT.json', encoding='utf-8'))
rel = 'SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/continuation_limit_20261217/'
base = dict(provenance_class='computed_here', computing_script=rel + 'compare_continuation_with_refit.py', output_file=rel + 'CONTINUATION_LIMIT.json', source='', verified_at_source='n/a',
            traced='yes', description_checked='yes', date_computed='2026-12-17', outline_location='companion SI Section S5, paragraph beginning "The evidence that the original fits had stopped early"')
cond = 'L-BFGS-B continued from the registered-rule final models with the same bounds, ftol 1e-12 and at most 250 iterations, on DELL-17 (static models October 2026, evolving models 2026-12-17 with discharge allowed until midnight); 600 training and 60 holdout fleets per scenario'
lab = {'static_logR': 'log mean revenue, static prices', 'static_frac_op': 'fraction still operating, static prices', 'evolving_logRPSY': 'log revenue per service year, evolving prices'}
L = C['reached_250_limit']; assert set(L) == set(lab)
rows = [dict(base, id='oe_contgain_n_at_250_limit_20261217', value=str(C['n_reached_250_limit']), units='count', definition='Number of the six continued emulator searches that stopped at the 250-iteration limit instead of on a stopping test',
             operating_condition=cond, note='The other three (static log revenue per service year and both mean-service-time models) stopped on the relative-improvement test.')]
for k, v in L.items():
    rows.append(dict(base, id='oe_contgain_refit_minus_continuation_' + k + '_20261217', value=repr(v['refit_gain_larger_by']), units='log-likelihood units',
                     definition='Log-likelihood gain of the stricter refit minus that of the 250-iteration continuation, both measured from the same registered fit, for the emulator of ' + lab[k], operating_condition=cond + '; refit ftol 1e-12, gtol 1e-7, at most 1,000 iterations',
                     note='Continuation gain %r, refit gain %r; the refit stopped on the relative-improvement test after %d iterations.' % (v['gain_continuation'], v['gain_refit'], v['refit_nit'])))
g = C['six_models']['evolving_logRPSY']
rows.append(dict(base, id='oe_contgain_dell17_projgrad_evolving_logRPSY_20261217', value=repr(g['projected_gradient_after']), units='log-likelihood units per unit of fitted parameter', outline_location='',
                 definition='Largest absolute projected gradient when the evolving-price log-revenue-per-service-year continuation reached 250 iterations', operating_condition=cond, note='Not in the manuscript; raised by the Asus on 2026-12-17.'))
lo, hi = C['refit_gain_larger_by_range']
json.dump(rows, open(H / 'registry_rows.json', 'w', encoding='utf-8'), indent=1)
json.dump([dict(id='companion_continuation_limit_stated_20261217', finding='Three of the six searches continued from the original emulators reached the 250-iteration limit while still improving, so the 360-unit gain is not a finished value. The stricter refit of those three models stopped on its own and gained %.1f to %.1f units more, so no further run is needed. The other three continued searches, October\'s static one that gained 248 units included, stopped on the relative-improvement test.' % (lo, hi),
     claim_sentence='Three of the six searches, including the one that gained 360 units, were still improving when they reached the 250-iteration limit. We then repeated the full set of fits with the stricter rule, and these three models gained %.1f to %.1f units more than in this check.' % (lo, hi),
     numbers='oe_contgain_n_at_250_limit_20261217; oe_contgain_refit_minus_continuation_*_20261217', provenance=rel + 'CONTINUATION_LIMIT.json', paper_section='companion SI Section S5, paragraph beginning "The evidence that the original fits had stopped early"',
     status='tracked change in the live SI (round 10)', date_found='2026-12-17', blocking='', notes='Raised by Sensitivity 17 on the Asus. Corrects the note in companion_continuation_gain_open_evening_20261217, which held that "at most 250 more iterations" already covered it. Decided under Steve\'s delegation of fix-level judgment; reported to Steve the same day.')],
     open(H / 'ledger_rows.json', 'w', encoding='utf-8'), indent=1)
print([(r['id'], r['value']) for r in rows])
