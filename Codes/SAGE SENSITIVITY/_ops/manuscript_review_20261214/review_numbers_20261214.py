# -*- coding: utf-8 -*-
"""Numbers added to the companion in the review of 2026-12-14 (DELL-17, Sensitivity 16). Reads the stored score of the
710 direct-check fleets and writes (1) the change in simulated average service when calendar-loss scale goes from 0.5 to 2
at each of the eight sweeps and (2), for the six comparisons outside the emulator's 90% interval, whether the mean
prediction alone was closer to the simulated change than the posterior expected absolute effect."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
SRC = 'gp_6100_total_loss_20260929/validation_20261003/VALIDATION_SCORE_20261005_155255.json'
s = json.load(open(os.path.join(ROOT, SRC)))
sw = []
for w in s['V2_sweeps']['sweeps']:
    c, m = w['calendar_loss_scale'], w['restricted_mean_life']
    assert abs(c[0]-.5) < 1e-9 and abs(c[-1]-2) < 1e-9 and len(m) == 9 and all(b <= a for a, b in zip(m, m[1:]))
    sw.append({'sweep': w['group'], 'service_at_0.5': m[0], 'service_at_2': m[-1], 'decrease_years': m[0]-m[-1]})
P = 'first_block_refit_tight_20261003_171442'
fd = s['V4_finite_differences']; out = [tuple(x[:2]) for x in fd['primary_comparisons']['not_consistent']] \
    if isinstance(fd['primary_comparisons']['not_consistent'][0], list) else None
if out is None: out = [tuple(x[:2]) for x in fd['primary_comparisons']['readings'] if x[2] != 'consistent']
mi = []
for r in fd['by_input']:
    if r['response'] != 'rmst' or (r['arm'], r['coordinate']) not in out: continue
    e = r['emulators'][P]; k = 'three_environments' if 'three_environments' in e else 'one_environment'
    sim = r['simulator_mean_abs_of_environment_averaged_slope'] if k == 'three_environments' else r['simulator_mean_abs_slope_one_environment']
    a, b = e[k]['posterior_mean'], e[k]['abs_slope_of_posterior_mean']
    mi.append({'scenario': r['arm'], 'input': r['coordinate'], 'design': k, 'simulator': sim, 'posterior_expected_absolute': a,
               'mean_prediction_alone': b, 'mean_prediction_closer': abs(b-sim) < abs(a-sim)})
res = {'source': SRC, 'emulator': P, 'sweeps': sw, 'decrease_min': min(x['decrease_years'] for x in sw),
       'decrease_max': max(x['decrease_years'] for x in sw), 'service_at_0.5_min': min(x['service_at_0.5'] for x in sw),
       'misses': mi, 'misses_mean_prediction_closer': sum(x['mean_prediction_closer'] for x in mi)}
json.dump(res, open(os.path.join(HERE, 'review_numbers_20261214.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ('sweeps',)}, indent=1))
