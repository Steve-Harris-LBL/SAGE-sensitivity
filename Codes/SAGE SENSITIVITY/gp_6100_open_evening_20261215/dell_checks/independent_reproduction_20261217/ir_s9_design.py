"""Task 4: the 'Simulator design' column of Table S9. Counts from the run records (ir_s9.py), which
aggregation reproduces the printed simulator value, and what the scored files' 'locations' field counts
(read only after the own numbers existed)."""
import json
import os
import re
from ir_common import HERE, OCT, OE, COORDS, jdump
from ir_compare import table_rows, LABEL

s9 = json.load(open(os.path.join(HERE, 's9_simulator_values.json')))
si_new = open(os.path.join(HERE, 'SI_accepted.txt'), encoding='utf-8').read().splitlines()
rows, _ = table_rows(si_new, 'Simulator design')
printed = {(LABEL[r[0]], r[1].lower()): (r[2], r[3]) for r in rows}

scored = {
    'evolving': json.load(open(os.path.join(OE, 'analysis', 'SCORE_OPEN_EVENING.json')))['validation']['V4_finite_differences']['by_input'],
    'static': json.load(open(os.path.join(OCT, 'validation_20261003', 'VALIDATION_SCORE_20261005_155255.json')))['V4_finite_differences']['by_input'],
}


def scored_rec(arm, k):
    for r in scored[arm]:
        if r.get('arm') == arm and r.get('coordinate') == k and r.get('response') == 'rmst':
            return r
    return None


out = {}
for arm, key in (('static', 'oct_static'), ('evolving', 'new_evolving')):
    for k in COORDS:
        d = s9[key]['design'][k]
        sv = s9[key]['simulator'][k]
        ptxt, pval = printed[(k, arm)]
        pv = float(pval)
        dec = len(pval.split('.')[1]) if '.' in pval else 0
        tol = 0.5 * 10 ** -dec + 1e-12
        cand = {'six_locations': sv['all_six_locations'], 'three_replicated_locations': sv['replicated_locations_only']}
        matches = [n for n, v in cand.items() if v is not None and abs(v - pv) <= tol]
        n_rep = d['n_locations_with_replicates']
        envs = sorted(set(d['environments_per_location'].values()))
        fleets = sorted(set(d['fleets_per_location'].values()))
        if n_rep == 0:
            stat_locs = 6; desc = '1 environment, 6 locations'
        elif n_rep == 6:
            stat_locs = 6; desc = '3 environments, 6 locations'
        else:
            stat_locs = 3
            desc = '3 environments and 3 fleets, 3 locations' if max(fleets) == 3 else '3 environments, 3 locations'
        sr = scored_rec(arm, k)
        out[f'{arm}|{k}'] = {
            'locations_with_a_single_environment_pair_in_block_A': d['n_locations_with_a_pair'],
            'locations_with_three_environments': n_rep,
            'environments_per_location': d['environments_per_location'],
            'fleets_per_location': d['fleets_per_location'],
            'locations_entering_the_printed_statistic': stat_locs,
            'design_text_from_records': desc,
            'printed_design_text': ptxt,
            'printed_design_text_agrees': ptxt == desc,
            'printed_simulator_value': pval,
            'own_value_six_locations': cand['six_locations'],
            'own_value_three_replicated_locations': cand['three_replicated_locations'],
            'aggregation_that_reproduces_printed_value': matches,
            'scored_file_locations_field': None if sr is None else sr.get('locations'),
            'scored_file_locations_with_three_environments': None if sr is None else sr.get('locations_with_three_environments'),
            'scored_file_simulator_one_environment': None if sr is None else sr.get('simulator_mean_abs_slope_one_environment'),
            'scored_file_simulator_environment_averaged': None if sr is None else sr.get('simulator_mean_abs_of_environment_averaged_slope'),
        }
verdict = {
    'printed_column_correct_for_all_20_rows': all(v['printed_design_text_agrees'] for v in out.values()),
    'explanation': (
        'Every input has a single-environment pair at all six block-A locations (L0-L5), which is what the scored '
        "file's 'locations' field (6) counts. Calendar-loss scale and degradation price were repeated in two further "
        'environments at all six locations (block E). Cycling depth slope, efficiency and manufacturing spread were '
        'repeated only at L0, L2 and L4 (block E2; spread also in two further fleets, block F), and the statistic printed '
        'for them is the mean over those three locations of |environment-averaged slope| (spread: env mean + fleet mean - '
        'common cell). That three-location value reproduces the printed simulator value in both arms; the six-location '
        'single-environment value does not. The scored file records the three locations separately in '
        "'locations_with_three_environments'. So 3 locations is the correct count for those three inputs and the printed "
        'column is right; the 6 in the scored file counts locations of the one-environment statistic, which is not the '
        'one printed for those inputs. The single-environment pairs at L1, L3 and L5 exist but are not used in their printed values.'),
}
jdump({'verdict': verdict, 'rows': out}, 'TABLE_S9_DESIGN.json')
for k, v in out.items():
    print(k, v['printed_design_text'], '|', v['design_text_from_records'], v['printed_design_text_agrees'],
          v['aggregation_that_reproduces_printed_value'], v['scored_file_locations_field'],
          None if v['scored_file_locations_with_three_environments'] is None else len(v['scored_file_locations_with_three_environments']))
print(verdict['printed_column_correct_for_all_20_rows'])
