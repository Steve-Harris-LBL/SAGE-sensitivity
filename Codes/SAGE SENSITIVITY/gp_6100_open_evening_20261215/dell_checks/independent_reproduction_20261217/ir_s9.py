"""Table S9 simulator column and design counts, from the validation fleet tables (own code),
written from SI Section S14 and the frozen validation protocol + amendments (design documents).

Per location: slope = (rmst(plus) - rmst(minus)) / (u_plus_k - u_minus_k) (unit cube, Table 1 weighting);
duration: rmst(4 h) - rmst(2 h) (the centre run supplies the missing level).
Replicates with a fixed fleet and different environments (E, E2): signed slopes averaged before abs.
Manufacturing spread at replicated locations: mean_env + mean_fleet - common cell, then abs.
Two aggregations are computed for the three E2 inputs, so the design count can be read from which one
reproduces the printed value: (a) mean over all six A locations (replicated ones averaged first),
(b) mean over the three replicated locations only.
"""
import json
import os
import sys
import numpy as np
from ir_common import OCT, OE, HERE, COORDS, to_unit, fleet_responses, jdump

DIRS = {('new', 'evolving'): os.path.join(OE, 'validation', 'runs_evolving'),
        ('oct', 'evolving'): os.path.join(OCT, 'validation_20261003', 'runs_evolving'),
        ('oct', 'static'): os.path.join(OCT, 'validation_20261003', 'runs_static')}
LOCS = [f'L{i}' for i in range(6)]
REP_LOCS = ['L0', 'L2', 'L4']


def run(vintage, arm):
    d = DIRS[(vintage, arm)]
    cache = {}

    def get(name):
        if name not in cache:
            fc = os.path.join(d, f'fleet_{arm}_{name}.csv')
            sj = os.path.join(d, f'summary_{arm}_{name}.json')
            if not os.path.exists(fc):
                cache[name] = None
            else:
                s = json.load(open(sj))
                r = fleet_responses(fc)
                cache[name] = {'rmst': r['rmst'], 'u': to_unit(s['coordinates']),
                               'coords': s['coordinates'],
                               'random_seed': s['overrides'].get('random_seed'),
                               'fleet_seed': s['overrides'].get('fleet_seed')}
        return cache[name]

    def slope(pfx, k):
        p, m = get(f'{pfx}_{COORDS[k]}_plus'), get(f'{pfx}_{COORDS[k]}_minus')
        if p is None or m is None:
            return None
        sep = p['u'][k] - m['u'][k]
        return (p['rmst'] - m['rmst']) / sep, sep

    out = {}
    design = {}
    for k, name in enumerate(COORDS):
        per_loc, per_loc_rep_only = {}, {}
        envs_at, fleets_at = {}, {}
        for L in LOCS:
            if name == 'num_discharge_hours':
                lv = {}
                c = get(f'A_{L}_centre')
                lv[int(round(c['coords']['num_discharge_hours']))] = c['rmst']
                for h in (2, 3, 4):
                    r = get(f'A_{L}_num_discharge_hours_level{h}')
                    if r is not None:
                        lv[h] = r['rmst']
                per_loc[L] = abs(lv[4] - lv[2]); envs_at[L] = 1; fleets_at[L] = 1
                continue
            s0 = slope(f'A_{L}', k)[0]
            env_slopes = [s0]
            for e in ('env1', 'env2'):
                for blk in ('E', 'E2'):
                    s = slope(f'{blk}_{L}_{e}', k)
                    if s is not None:
                        env_slopes.append(s[0])
            fleet_slopes = [s0]
            for fl in ('fleet1', 'fleet2'):
                s = slope(f'F_{L}_{fl}', k)
                if s is not None:
                    fleet_slopes.append(s[0])
            envs_at[L] = len(env_slopes); fleets_at[L] = len(fleet_slopes)
            if len(fleet_slopes) > 1:
                est = np.mean(env_slopes) + np.mean(fleet_slopes) - s0
            else:
                est = np.mean(env_slopes)
            per_loc[L] = abs(est)
            if len(env_slopes) > 1:
                per_loc_rep_only[L] = abs(est)
        out[name] = {
            'all_six_locations': float(np.mean(list(per_loc.values()))),
            'replicated_locations_only': float(np.mean(list(per_loc_rep_only.values()))) if per_loc_rep_only else None,
            'per_location': per_loc,
            'single_env_only_six_locations': None,
        }
        # also: mean over six locations of single-environment |slope| (block A only)
        if name != 'num_discharge_hours':
            out[name]['single_env_only_six_locations'] = float(np.mean([abs(slope(f'A_{L}', k)[0]) for L in LOCS]))
        design[name] = {'environments_per_location': envs_at, 'fleets_per_location': fleets_at,
                        'n_locations_with_a_pair': len(per_loc),
                        'n_locations_with_replicates': sum(1 for L in LOCS if envs_at[L] > 1)}
    # seeds check: environment replicates share fleet seed and differ in random seed
    seeds = {}
    for L in REP_LOCS:
        row = {}
        for tag, nm in (('A', f'A_{L}_eta_bol_plus'), ('E2_env1', f'E2_{L}_env1_eta_bol_plus'),
                        ('E2_env2', f'E2_{L}_env2_eta_bol_plus'),
                        ('F_fleet1', f'F_{L}_fleet1_sigma_manufacturing_quality_plus')):
            r = get(nm)
            row[tag] = None if r is None else [r['random_seed'], r['fleet_seed']]
        seeds[L] = row
    return out, design, seeds


if __name__ == '__main__':
    res = {}
    for key in DIRS:
        out, design, seeds = run(*key)
        res['_'.join(key)] = {'simulator': out, 'design': design, 'seeds': seeds}
        print(key)
        for n, v in out.items():
            print('   ', n, round(v['all_six_locations'], 4), v['replicated_locations_only'] and round(v['replicated_locations_only'], 4),
                  v['single_env_only_six_locations'] and round(v['single_env_only_six_locations'], 4),
                  design[n]['environments_per_location'])
    jdump(res, 's9_simulator_values.json')
