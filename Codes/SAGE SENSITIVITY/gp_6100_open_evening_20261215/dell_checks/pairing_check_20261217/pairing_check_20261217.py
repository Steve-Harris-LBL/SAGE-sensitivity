"""Check module identity across static/evolving pairs for the open-evening rerun (DELL-17, 2026-12-17).
The stored pairing hash covers id, asset_seed, vertical_pos written with %.17g. For every one of the 660 pairs compare those
columns numerically, report hash equality, exact equality of id and seed, and the largest absolute vertical_pos difference."""
import hashlib, json, platform, time
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parents[2]; S = H.parent / 'gp_6100_total_loss_20260929' / 'runs_static'; E = H / 'runs_evolving'
COLS = ['id', 'asset_seed', 'vertical_pos']; DRAWS = ['quality_factor', 'quality_z']
key = lambda df: hashlib.sha256(df[COLS].to_csv(index=False, float_format='%.17g').encode()).hexdigest()
out = []
for sf in sorted(E.glob('summary_evolving_*.json')):
    name = sf.stem.replace('summary_evolving_', ''); se = json.load(open(sf)); ss = json.load(open(S / f'summary_static_{name}.json'))
    fe = pd.read_csv(E / f'fleet_evolving_{name}.csv'); fs = pd.read_csv(S / f'fleet_static_{name}.csv')
    r = {'pair': name, 'machine_evolving': se.get('machine'), 'stored_hash_equal': se['pairing_key_id_seed_rack_sha256'] == ss['pairing_key_id_seed_rack_sha256'],
         'recomputed_hash_equal_stored_evolving': key(fe) == se['pairing_key_id_seed_rack_sha256'], 'recomputed_hash_equal_stored_static': key(fs) == ss['pairing_key_id_seed_rack_sha256'],
         'n_modules': [len(fs), len(fe)], 'id_equal': fe['id'].tolist() == fs['id'].tolist(), 'seed_equal': fe['asset_seed'].tolist() == fs['asset_seed'].tolist(),
         'vertical_pos_max_abs_diff': float((fe['vertical_pos'] - fs['vertical_pos']).abs().max()), 'vertical_pos_exact': fe['vertical_pos'].tolist() == fs['vertical_pos'].tolist(), 'draws_exact': fe[DRAWS].values.tolist() == fs[DRAWS].values.tolist(), 'draws_max_abs_diff': float((fe[DRAWS] - fs[DRAWS]).abs().max().max())}
    out.append(r)
bad = [r for r in out if not r['stored_hash_equal']]
res = {'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'machine': platform.node(), 'pairs': len(out), 'stored_hash_equal': len(out) - len(bad),
       'mismatch_machines': pd.Series([r['machine_evolving'] for r in bad]).value_counts().to_dict() if bad else {},
       'mismatch_id_and_seed_equal': sum(r['id_equal'] and r['seed_equal'] for r in bad), 'mismatch_vertical_pos_exact': sum(r['vertical_pos_exact'] for r in bad),
       'mismatch_vertical_pos_max_abs_diff': max((r['vertical_pos_max_abs_diff'] for r in bad), default=None),
       'all_pairs_id_seed_equal': all(r['id_equal'] and r['seed_equal'] for r in out), 'all_pairs_vertical_pos_max_abs_diff': max(r['vertical_pos_max_abs_diff'] for r in out),
       'all_pairs_draws_exact': all(r['draws_exact'] for r in out), 'draws_max_abs_diff': max(r['draws_max_abs_diff'] for r in out), 'recomputed_hashes_match_stored': sum(r['recomputed_hash_equal_stored_evolving'] and r['recomputed_hash_equal_stored_static'] for r in out), 'rows': out}
json.dump(res, open(Path(__file__).with_name('PAIRING_CHECK.json'), 'w'), indent=1)
print({k: v for k, v in res.items() if k != 'rows'})
if bad: print(bad[0])
