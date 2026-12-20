# -*- coding: utf-8 -*-
"""Builds the self-contained package of the evolving-price rerun without the 21:00 discharge limit (Sensitivity 16, DELL-17).

frozen/   byte-for-byte copies of the code and inputs the original runs used, laid out as a small repository so that the unchanged
          code finds them by its own rules (binding_6100.find_codes_root looks for a folder holding _relay and _env). Nothing in the
          package reads a file outside it, because the companion folder moved after the first campaign and, on 7 December, the
          calibrated bundle was not on the Asus disk.
JOBS.json every evolving-price fleet of the companion, read from its own stored summary: the stored overrides exactly, plus
          dispatch_window_end = 24. Also the control fleets, whose overrides are the stored ones with nothing added.
"""
import glob, hashlib, json, os, shutil, time
from pathlib import Path
H = Path(__file__).resolve().parent; S = H.parent; C = S.parent; F = H / 'frozen'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
P = 'SAGE_production_6100kWh_total_loss_20260929'; G = 'gp_6100_total_loss_20260929'; PR = 'sens_prep_6100_20260929_asus'
SS = Path('SAGE') / 'SAGE SENSITIVITY'
assert not F.exists(), 'frozen/ exists: build once'
copies = [(C / P / r, F / P / r) for r in ('run_revision.py', 'hold_recorder.py', 'RUN_CLEARANCE_RUN2.json', 'verification/CONTROL_DRIVER.json', 'asus_run2/calibration/calibration.json', 'asus_run2/calibration/LAUNCH_GATE.json',
          *('asus_run2/calibration/calibrated_baseline/' + n for n in ('SAGE.ipynb', 'sage_params.csv', 'parameter_provenance.csv', 'check_provenance.py', 'calibration.json')))]
copies += [(S / PR / n, F / SS / PR / n) for n in ('binding_6100.py', 'sens_driver_6100.py', 'design_seeds.py')]
copies += [(S / '_ops/cycling_scenarios_20260928/cycling_coordinates.py', F / SS / '_ops/cycling_scenarios_20260928/cycling_coordinates.py')]
copies += [(S / G / n, F / SS / G / n) for n in ('gp_campaign_6100.py', 'DESIGN.json', 'design.csv')] + [(S / G / 'validation_20261003/validation_runner.py', F / SS / G / 'validation_20261003/validation_runner.py')]
man = {}
for a, b in copies:
    b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, b); assert sha(a) == sha(b)
    man[str(b.relative_to(H)).replace('\\', '/')] = {'sha256': sha(b), 'from': str(a.relative_to(C)).replace('\\', '/')}
for m in ('_relay', '_env'):
    (F / m).mkdir(); (F / m / 'MARKER.txt').write_text('Empty on purpose. The unchanged code recognizes its repository root by this folder.\n')
# --- jobs
def rows(pattern, out_of, block):
    r = []
    for f in sorted(glob.glob(str(S / pattern), recursive=True)):
        d = json.load(open(f, encoding='utf-8')); o = d.get('overrides', {})
        if o.get('price_model') != 'basis': continue
        assert 'dispatch_window_end' not in o and d['status'] == 'OK' and d['notebook_sha256'] == '433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61'
        fl = Path(f).parent / f"fleet_{d['run_name']}.csv"; assert fl.exists(), fl
        r.append({'run_name': d['run_name'], 'block': block, 'out': out_of(Path(f)), 'coordinates': d['coordinates'], 'overrides': {**o, 'dispatch_window_end': 24}, 'mapping_report': d.get('mapping_report'),
                  'bootstrap_seed': d['responses']['bootstrap']['seed'], 'stored_summary': str(Path(f).relative_to(C)).replace('\\', '/'), 'stored_fleet_sha256': sha(fl), 'stored_seconds': d['seconds'], 'stored_machine': d['machine']})
    return r
L = G + '/asus_lane_sage27/'
jobs = rows(G + '/runs_evolving/summary_*.json', lambda p: 'runs_evolving', 'campaign')
jobs.sort(key=lambda j: (0 if '_val_' in j['run_name'] else 1, j['run_name']))
jobs += rows(G + '/validation_20261003/runs_evolving/summary_*.json', lambda p: 'validation/runs_evolving', 'validation')
jobs += rows('_ops/calendar_shape_20261003/v2/runs_evolving/summary_*.json', lambda p: 'shape/runs_evolving', 'shape')
jobs += rows(L + 'cost_accuracy_20261005/runs_evolving/summary_*.json', lambda p: 'collapse/reference/runs_evolving', 'collapse')
jobs += rows(L + 'checks_20261005_2300/item2_fleets/*/runs_evolving/summary_*.json', lambda p: f'collapse/{p.parent.parent.name}/runs_evolving', 'collapse')
keys = [(j['out'], j['run_name']) for j in jobs]; assert len(set(keys)) == len(keys)
cnt = {b: sum(j['block'] == b for j in jobs) for b in ('campaign', 'validation', 'shape', 'collapse')}; assert cnt == {'campaign': 660, 'validation': 355, 'shape': 58, 'collapse': 12}, cnt
def control(name, summary):
    d = json.load(open(S / summary, encoding='utf-8')); fl = (S / summary).parent / f"fleet_{d['run_name']}.csv"
    return {'run_name': name, 'block': 'control', 'out': 'control', 'coordinates': d['coordinates'], 'overrides': d['overrides'], 'mapping_report': d.get('mapping_report'), 'bootstrap_seed': d['responses']['bootstrap']['seed'],
            'stored_summary': str((S / summary).relative_to(C)).replace('\\', '/'), 'stored_fleet_sha256': sha(fl), 'stored_seconds': d['seconds'], 'stored_machine': d['machine']}
controls = [control('control_one_module_limit21', L + 'cost_accuracy_20261005/runs_evolving/summary_collapse1_evolving.json'),
            control('control_five_modules_limit21', G + '/validation_20261003/stream_check/a/summary_t8_centre_evolving.json'),
            control('control_campaign_fleet_limit21', G + '/runs_evolving/summary_evolving_tr_0154.json')]
(H / 'JOBS.json').write_text(json.dumps({'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'change': {'dispatch_window_end': [21, 24]}, 'counts': cnt, 'stored_core_hours': sum(j['stored_seconds'] for j in jobs) / 3600, 'controls': controls, 'jobs': jobs}, indent=0), encoding='utf-8')
(H / 'FROZEN_MANIFEST.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
print(cnt, 'core-h', round(sum(j['stored_seconds'] for j in jobs) / 3600, 1), 'longest path', max(len(str(b)) for _, b in copies), 'max run path', max(len(str(H / j['out'] / ('run_' + j['run_name']) / 'run_initialization.json')) for j in jobs))
