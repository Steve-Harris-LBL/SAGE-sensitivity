"""Calendar-shape ratios (main Section 3.2, abstract), from the fleet tables (own code).
Ratio = |rmst(shape change) - rmst(source shape)| / |rmst(amplitude change, same factor) - rmst(source shape)|
at the same setting and price scenario; 0.8 ('low') and 1.25 ('high'), amplitude only where it was run.
Also: count of shape comparisons (single and joint changes) with |change| > 0.10 years at reference, warm, mixed.
"""
import os
import itertools
import numpy as np
from ir_common import SENS, OE, fleet_responses, jdump

DIRS = {'static': os.path.join(SENS, '_ops', 'calendar_shape_20261003', 'v2', 'runs_static'),
        'evolving_oct': os.path.join(SENS, '_ops', 'calendar_shape_20261003', 'v2', 'runs_evolving'),
        'evolving_new': os.path.join(OE, 'shape', 'runs_evolving')}
SETTINGS = ['reference', 'mixed', 'warm_long_high_scales', 'cool_short_low_scales']
FACTORS = {'exponent': 'calendar_exponent_ratio', 'clock': 'calendar_clock_ratio',
           'temperature': 'calendar_q1_temperature_slope_ratio', 'soc': 'calendar_q1_soc_slope_ratio'}
JOINTS = ['joint_all_high', 'joint_all_low', 'joint_time_high_stress_low', 'joint_time_low_stress_high']


def rmst(arm, s, tag):
    a = 'static' if arm == 'static' else 'evolving'
    p = os.path.join(DIRS[arm], f'fleet_cal_{s}_{a}_{tag}.csv')
    return fleet_responses(p)['rmst'] if os.path.exists(p) else None


res = {'ratios': {}, 'counts': {}}
for arm in DIRS:
    for s in SETTINGS:
        src = rmst(arm, s, 'source_shape')
        for f, tag in FACTORS.items():
            for d in ('low', 'high'):
                sh = rmst(arm, s, f'{tag}_{d}')
                am = rmst(arm, s, f'amplitude_{d}')
                key = f'{arm}|{s}|{f}|{d}'
                if sh is None or am is None or am == src:
                    res['ratios'][key] = None if am is None else ('amp_change_zero' if am == src else None)
                    continue
                res['ratios'][key] = abs(sh - src) / abs(am - src)
        if s != 'cool_short_low_scales':
            n_gt = 0; n = 0
            for tag in [f'{t}_{d}' for t in FACTORS.values() for d in ('low', 'high')] + JOINTS:
                v = rmst(arm, s, tag)
                if v is None:
                    continue
                n += 1; n_gt += int(abs(v - src) > 0.10)
            res['counts'][f'{arm}|{s}'] = [n_gt, n]


def rng_of(arms, settings, factor):
    vals = [v for k, v in res['ratios'].items() if isinstance(v, float)
            and k.split('|')[0] in arms and k.split('|')[1] in settings and k.split('|')[2] == factor]
    return [min(vals), max(vals), len(vals)] if vals else None


summ = {}
for label, arms in (('new', ['static', 'evolving_new']), ('oct', ['static', 'evolving_oct']),
                    ('evolving_new_only', ['evolving_new'])):
    summ[label] = {
        'exponent_reference': rng_of(arms, ['reference'], 'exponent'),
        'exponent_mixed': rng_of(arms, ['mixed'], 'exponent'),
        'exponent_warm': rng_of(arms, ['warm_long_high_scales'], 'exponent'),
        'exponent_ref_mixed_warm': rng_of(arms, ['reference', 'mixed', 'warm_long_high_scales'], 'exponent'),
        'clock': rng_of(arms, ['reference', 'mixed', 'warm_long_high_scales'], 'clock'),
        'temperature': rng_of(arms, ['reference', 'mixed', 'warm_long_high_scales'], 'temperature'),
        'soc': rng_of(arms, ['reference', 'mixed', 'warm_long_high_scales'], 'soc'),
        'count_gt_0p10_of_comparisons': [sum(res['counts'][f'{a}|{s}'][0] for a in arms for s in SETTINGS[:3]),
                                         sum(res['counts'][f'{a}|{s}'][1] for a in arms for s in SETTINGS[:3])],
    }
res['summary'] = summ
jdump(res, 'shape_values.json')
import json
print(json.dumps(summ, indent=1))
