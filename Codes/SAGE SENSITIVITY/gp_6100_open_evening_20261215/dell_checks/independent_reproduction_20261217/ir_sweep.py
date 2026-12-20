"""Block C calendar-loss sweeps (main Section 3.1 prose '19.0 to 20.8 years', 'within 0.05 years of 25';
Section 3.6 'did not increase at any of the 64 steps'). Own code from fleet tables."""
import os
import numpy as np
from ir_common import OCT, OE, fleet_responses, jdump

DIRS = {'static': os.path.join(OCT, 'validation_20261003', 'runs_static'),
        'evolving_oct': os.path.join(OCT, 'validation_20261003', 'runs_evolving'),
        'evolving_new': os.path.join(OE, 'validation', 'runs_evolving')}
res = {}
for arm, d in DIRS.items():
    a = 'static' if arm == 'static' else 'evolving'
    drops, lows, rises_r, rises_p = [], [], 0, 0
    for S in range(4):
        r = [fleet_responses(os.path.join(d, f'fleet_{a}_C_S{S}_cal{i}.csv')) for i in range(9)]
        rm = [x['rmst'] for x in r]; fp = [x['frac_op'] for x in r]
        drops.append(rm[0] - rm[8]); lows.append(25 - rm[0])
        rises_r += sum(1 for i in range(8) if rm[i + 1] > rm[i])
        rises_p += sum(1 for i in range(8) if fp[i + 1] > fp[i])
    res[arm] = {'drop_0p5_to_2': drops, 'gap_to_25_at_0p5': lows, 'n_rmst_rises': rises_r, 'n_frac_rises': rises_p}
for label, arms in (('new', ['static', 'evolving_new']), ('oct', ['static', 'evolving_oct'])):
    dr = sum((res[a]['drop_0p5_to_2'] for a in arms), [])
    gp = sum((res[a]['gap_to_25_at_0p5'] for a in arms), [])
    res[f'summary_{label}'] = {'drop_min': min(dr), 'drop_max': max(dr), 'max_gap_to_25_at_lower_end': max(gp),
                               'rises_rmst': sum(res[a]['n_rmst_rises'] for a in arms),
                               'rises_frac': sum(res[a]['n_frac_rises'] for a in arms)}
jdump(res, 'sweep_values.json')
print(res['summary_new'], res['summary_oct'])
