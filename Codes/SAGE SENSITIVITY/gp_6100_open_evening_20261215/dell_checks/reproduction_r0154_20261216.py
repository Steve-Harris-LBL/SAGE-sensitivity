# P-VAL-1 (direct reproduction) under the machine split. Sensitivity 16, DELL-17, 2026-12-16.
# The validation rerun evolving_R_tr_0154 ran on Lawrencium lr8 and the campaign fleet evolving_tr_0154 on STEVE_ASUS, so byte identity
# (the stored test) cannot hold by construction. This applies the pre-registered cross-machine rule of lawrencium/acceptance_lr.py
# unchanged, and checks that the two runs carry the same coordinates and seeds.
import hashlib, json, sys
from pathlib import Path
P = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(P / 'lawrencium')); sys.dont_write_bytecode = True
import acceptance_lr as acc
a, b = P / 'validation' / 'runs_evolving', P / 'runs_evolving'
sa, sb = (json.loads((d / f'summary_evolving_{n}.json').read_text(encoding='utf-8')) for d, n in ((a, 'R_tr_0154'), (b, 'tr_0154')))
r = acc.compare(a / 'fleet_evolving_R_tr_0154.csv', b / 'fleet_evolving_tr_0154.csv', a / 'summary_evolving_R_tr_0154.json', b / 'summary_evolving_tr_0154.json')
out = {'lawrencium_run': 'validation/runs_evolving/fleet_evolving_R_tr_0154.csv', 'asus_run': 'runs_evolving/fleet_evolving_tr_0154.csv',
       'same_coordinates': sa['coordinates'] == sb['coordinates'], 'same_overrides': sa['overrides'] == sb['overrides'],
       'sha256': [hashlib.sha256((a / 'fleet_evolving_R_tr_0154.csv').read_bytes()).hexdigest(), hashlib.sha256((b / 'fleet_evolving_tr_0154.csv').read_bytes()).hexdigest()],
       'rule_result': r}
out['reproduced_under_the_cross_machine_rule'] = out['same_coordinates'] and r.get('verdict') in ('byte_identical', 'within_tolerance')
(P / 'dell_checks' / 'REPRODUCTION_R0154.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print(json.dumps(out, indent=1, default=str)[:2500])
