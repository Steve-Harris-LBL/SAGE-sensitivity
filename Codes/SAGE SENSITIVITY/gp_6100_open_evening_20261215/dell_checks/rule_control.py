# -*- coding: utf-8 -*-
"""Control of static_schedule_check.py: its rule must reproduce the discharge starts the simulator itself chose, in the recorded
five-module fleets at both limits (evolving prices, seed and overrides as stored)."""
import contextlib, json, math, os, sys
from pathlib import Path
import numpy as np
P = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(P))
import run_open_evening as r
if __name__ == '__main__':
    c = r.load_jobs()['controls'][1]; o = c['overrides']; rr = r.drv.load_module('rr', r.drv.RUNNER)
    with open(os.devnull, 'w') as q, contextlib.redirect_stdout(q), contextlib.redirect_stderr(q):
        ns, _ = rr.load_run(r.drv.BUNDLE, P / 'dell_checks' / 'static_init' / f'rule_{os.getpid()}', {'price_model': 'basis'}, 'rule_control')
        sp = ns['sage_params']; e = ns['generate_sage_environment'](int(sp.simulation_years) * 8760, sp, seed=int(o['random_seed']), verbose=False)
    f = np.array([x.p_forecast for x in e], float).reshape(-1, 24); d = int(o['num_discharge_hours'])
    first = min(int(math.ceil(d / (o['eta_discharge_eol'] * o['eta_charge_eol']) - 1e-12)), 24 - d); res = {}
    s = np.stack([f[:, h:h+d].sum(1) for h in range(first, 24-d+1)], 1)
    for lim, z in ((21, 'control_dell-17/schedule_control_five_modules_limit21.npz'), (24, 'dell_checks/limit24/schedule_test_five_modules_limit24.npz')):
        got = np.load(P / z)['discharge_start'].astype(int); a = s[:, :lim-d-first+1].argmax(1) + first
        res[lim] = {'days_recorded': len(got), 'days_equal': int((a[:len(got)] == got).sum()), 'recorded_first_start_min': int(got.min()), 'rule_first_allowed_start': first}
    (P / 'dell_checks' / 'rule_control.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res))
