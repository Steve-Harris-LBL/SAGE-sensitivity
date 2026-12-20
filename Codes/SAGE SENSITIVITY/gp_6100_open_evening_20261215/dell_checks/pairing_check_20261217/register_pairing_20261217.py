import json
from pathlib import Path
H = Path(__file__).resolve().parent; d = json.load(open(H / 'PAIRING_CHECK.json'))
rel = 'SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/pairing_check_20261217/'
lr = sum(v for v in d['mismatch_machines'].values())
base = dict(provenance_class='computed_here', computing_script=rel + 'pairing_check_20261217.py', output_file=rel + 'PAIRING_CHECK.json', source='', verified_at_source='n/a', traced='yes', description_checked='yes', date_computed='2026-12-17', outline_location='companion Section 3.5 (modules the same in all 660 pairs); SI P-GP6100-3')
cond = 'open-evening rerun: 660 evolving runs (dispatch limit 24) against the stored static runs of gp_6100_total_loss_20260929; fleet tables compared column by column'
rows = [
 dict(base, id='oe_pairs_ids_seeds_rack_identical', value=str(sum(r['id_equal'] and r['seed_equal'] and r['vertical_pos_exact'] for r in d['rows'])), units='pairs', definition='Number of the 660 static/evolving pairs whose module ids, module seeds and rack positions are exactly equal', operating_condition=cond, note='All 660. The stored pairing hash differs in 105 pairs, all evolving runs made on Lawrencium nodes; the hash text formatting differs by machine (hashes recomputed on DELL-17 match neither stored copy), not the modules.'),
 dict(base, id='oe_pairs_manufacturing_draws_exact', value=str(sum(r['draws_exact'] for r in d['rows'])), units='pairs', definition='Number of the 660 pairs whose quality_factor and quality_z columns are exactly equal', operating_condition=cond, note=f'The other {lr} are the evolving runs made on Lawrencium; see oe_pairs_manufacturing_draws_max_abs_difference.'),
 dict(base, id='oe_pairs_manufacturing_draws_max_abs_difference', value=repr(d['draws_max_abs_diff']), units='dimensionless', definition='Largest absolute difference of quality_factor or quality_z between paired static and evolving modules over all 660 pairs', operating_condition=cond, note='Nonzero only in the 105 Lawrencium runs; floating-point rounding across machines, same seeds.'),
]
json.dump(rows, open(H / 'registry_rows.json', 'w'), indent=1); print(len(rows), [r['value'] for r in rows])
