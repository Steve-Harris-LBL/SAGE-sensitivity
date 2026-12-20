"""Step 1: recompute fleet responses from the 100-module tables and the direct
simulator comparisons (Table 3, main Section 3.3 prose, abstract), for the new
open-evening evolving runs and, as the known-answer control, the October evolving runs.
Writes per_fleet_responses.csv and sim_values.json.
"""
import glob
import os
import numpy as np
import pandas as pd
from ir_common import OCT, OE, HERE, TAU, fleet_responses, jdump

SETS = {
    'static': os.path.join(OCT, 'runs_static', 'fleet_static_{role}_{i:04d}.csv'),
    'evolving_oct': os.path.join(OCT, 'runs_evolving', 'fleet_evolving_{role}_{i:04d}.csv'),
    'evolving_new': os.path.join(OE, 'runs_evolving', 'fleet_evolving_{role}_{i:04d}.csv'),
}

rows = []
store = {}
for arm, pat in SETS.items():
    for role, n in (('tr', 600), ('val', 60)):
        for i in range(n):
            r = fleet_responses(pat.format(role=role, i=i))
            store[(arm, role, i)] = r
            rows.append({'arm': arm, 'role': role, 'index': i,
                         **{k: r[k] for k in ('n', 'rmst', 'var_rmst', 'p05', 'sd', 'frac_op',
                                              'mean_rev', 'rpsy', 'all_tau')}})
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, 'per_fleet_responses.csv'), index=False)

# cross-check against stored summaries (the runs' own responses)
import json
summ_map = {'static': os.path.join(OCT, 'runs_static', 'summary_static_{role}_{i:04d}.json'),
            'evolving_oct': os.path.join(OCT, 'runs_evolving', 'summary_evolving_{role}_{i:04d}.json'),
            'evolving_new': os.path.join(OE, 'runs_evolving', 'summary_evolving_{role}_{i:04d}.json')}
keymap = {'rmst': 'rmst_years', 'p05': 'p05_life_years', 'sd': 'sd_life_years',
          'frac_op': 'frac_operating_at_horizon', 'mean_rev': 'mean_revenue_usd',
          'rpsy': 'revenue_per_service_year_usd', 'var_rmst': 'var_rmst_years'}
maxrel = {k: 0.0 for k in keymap}
for (arm, role, i), r in store.items():
    s = json.load(open(summ_map[arm].format(role=role, i=i)))['responses']
    for k, sk in keymap.items():
        a, b = r[k], s[sk]
        rel = abs(a - b) / max(abs(b), 1e-12) if b != 0 else abs(a)
        maxrel[k] = max(maxrel[k], rel)


def tr(arm, col):
    return df[(df.arm == arm) & (df.role == 'tr')].sort_values('index')[col].to_numpy()


def pct(x, q):
    return float(np.percentile(x, q))


def table3(evo_arm):
    out = {}
    for name, col, scale in (('rmst', 'rmst', 1.0), ('p05', 'p05', 1.0),
                             ('mean_rev_k', 'mean_rev', 1e-3), ('frac_op_pct', 'frac_op', 100.0),
                             ('rpsy_k', 'rpsy', 1e-3)):
        s = tr('static', col) * scale
        e = tr(evo_arm, col) * scale
        d = e - s
        out[name] = {'static_mean': s.mean(), 'evolving_mean': e.mean(), 'mean_diff': d.mean(),
                     'p5_diff': pct(d, 5), 'p95_diff': pct(d, 95)}
    s = tr('static', 'rmst'); e = tr(evo_arm, 'rmst'); d = e - s
    sa = tr('static', 'all_tau'); ea = tr(evo_arm, 'all_tau')
    out['prose'] = {
        'n_longer': int((d > 0).sum()), 'share_longer_pct': 100 * (d > 0).mean(),
        'n_shorter': int((d < 0).sum()), 'share_shorter_pct': 100 * (d < 0).mean(),
        'n_equal': int((d == 0).sum()), 'share_equal_pct': 100 * (d == 0).mean(),
        'n_equal_and_all_modules_25_both': int(((d == 0) & sa & ea).sum()),
        'rev_higher_every_pair': bool((tr(evo_arm, 'mean_rev') > tr('static', 'mean_rev')).all()),
        'n_rev_higher': int((tr(evo_arm, 'mean_rev') > tr('static', 'mean_rev')).sum()),
        'n_settings_majority_operating_at_25': int((tr(evo_arm, 'frac_op') > 0.5).sum()),
        'n_static_settings_majority_operating_at_25': int((tr('static', 'frac_op') > 0.5).sum()),
    }
    return out


res = {'summary_crosscheck_max_rel_diff': maxrel,
       'table3_new': table3('evolving_new'),
       'table3_oct': table3('evolving_oct')}

# rule effect: new (no 21:00 rule) vs October (rule) evolving, 600 training settings
rn, ro = tr('evolving_new', 'mean_rev'), tr('evolving_oct', 'mean_rev')
tn, to = tr('evolving_new', 'rmst'), tr('evolving_oct', 'rmst')
res['rule_effect'] = {
    'mean_rev_ratio_minus_1_pct': 100 * (rn.mean() / ro.mean() - 1),
    'mean_of_pairwise_rev_ratio_minus_1_pct': 100 * (np.mean(rn / ro) - 1),
    'rmst_change_years': tn.mean() - to.mean(),
}

# share of days whose discharge block ends after 21:00 (schedule npz)
des = pd.read_csv(os.path.join(OCT, 'design.csv')).set_index('name')
shares = {}
for f in sorted(glob.glob(os.path.join(OE, 'runs_evolving', 'schedule_evolving_*.npz'))):
    nm = os.path.basename(f)[len('schedule_evolving_'):-4]
    z = np.load(f)
    H = int(des.loc[nm, 'num_discharge_hours'])
    end = z['discharge_start'].astype(int) + H
    shares[nm] = float((end > 21).mean())
sh_tr = [v for k, v in shares.items() if k.startswith('tr_')]
sh_all = list(shares.values())
res['share_days_block_ends_after_21'] = {
    'n_fleets': len(sh_all), 'min_all': min(sh_all), 'max_all': max(sh_all),
    'n_tr': len(sh_tr), 'min_tr': min(sh_tr), 'max_tr': max(sh_tr)}

# pairing: identities, seeds, rack positions, quality draws (660 pairs) new evolving vs static
ident = 0; zexact = 0; zmax = 0.0
for role, n in (('tr', 600), ('val', 60)):
    for i in range(n):
        a = store[('static', role, i)]; b = store[('evolving_new', role, i)]
        if a['ids'] == b['ids'] and a['asset_seed'] == b['asset_seed'] and np.array_equal(a['vertical_pos'], b['vertical_pos']):
            ident += 1
        dz = max(np.max(np.abs(a['quality_z'] - b['quality_z'])), np.max(np.abs(a['quality_factor'] - b['quality_factor'])))
        zmax = max(zmax, dz)
        zexact += int(dz == 0)
res['pairing_new_vs_static'] = {'pairs_identical_ids_seeds_rack': ident, 'pairs_quality_z_exact': zexact,
                                'max_abs_quality_z_diff': zmax}
jdump(res, 'sim_values.json')
print(json.dumps(res, indent=1, default=float))
