# -*- coding: utf-8 -*-
"""Does the 21:00 limit change the discharge block on any day of any STATIC-price fleet of the companion? DELL-17, 2026-12-15.
The block is chosen from the forecast prices alone (notebook cell 6, select_shared_day), so the static environments are regenerated
from each fleet's seed and the rule is evaluated with the limit at 21 and at 24. No battery is simulated."""
import contextlib, glob, json, math, os, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
P = Path(__file__).resolve().parent.parent; S = P.parent; sys.path.insert(0, str(P))
import run_open_evening as r
_N = {}
def init(tag):
    rr = r.drv.load_module('rr', r.drv.RUNNER); d = P / 'dell_checks' / 'static_init' / f'{tag}_{os.getpid()}'
    with open(os.devnull, 'w') as q, contextlib.redirect_stdout(q), contextlib.redirect_stderr(q):
        _N['ns'], _ = rr.load_run(r.drv.BUNDLE, d, {'price_model': 'legacy'}, 'static_schedule_check')
def one(a):
    seed, cases = a; ns = _N['ns']; sp = ns['sage_params']; n = int(sp.simulation_years) * 8760
    with open(os.devnull, 'w') as q, contextlib.redirect_stdout(q), contextlib.redirect_stderr(q):
        e = ns['generate_sage_environment'](n, sp, seed=seed, verbose=False)
    f = np.array([x.p_forecast for x in e], float).reshape(-1, 24); out = []
    for dur, first in cases:
        s = np.stack([f[:, h:h+dur].sum(1) for h in range(first, 24-dur+1)], 1)
        a24, a21 = s.argmax(1) + first, s[:, :21-dur-first+1].argmax(1) + first
        out.append((seed, dur, first, int((a24 != a21).sum()), len(f)))
    return out
if __name__ == '__main__':
    G = 'gp_6100_total_loss_20260929'; L = G + '/asus_lane_sage27/'; need = {}; fleets = 0
    for pat in (G + '/runs_static/summary_*.json', G + '/validation_20261003/runs_static/summary_*.json', '_ops/calendar_shape_20261003/v2/runs_static/summary_*.json',
                L + 'cost_accuracy_20261005/runs_static/summary_*.json', L + 'checks_20261005_2300/item2_fleets/*/runs_static/summary_*.json'):
        for f in glob.glob(str(S / pat)):
            o = json.load(open(f, encoding='utf-8'))['overrides']; assert o['price_model'] == 'legacy'; fleets += 1
            dur = int(o.get('num_discharge_hours', 4)); ed, ec = o.get('eta_discharge_eol', 0.9166666666666666), o.get('eta_charge_eol', 0.9166666666666666)
            res = int(math.ceil(1000 * dur / (ed * ec * 1000) - 1e-12)); first = min(max(0, 0, res), 24 - dur); assert first <= 21 - dur
            need.setdefault(int(o['random_seed']), {}).setdefault((dur, first), 0); need[int(o['random_seed'])][(dur, first)] += 1
    t = time.time(); w = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with Pool(w, initializer=init, initargs=(time.strftime('%H%M%S'),)) as p:
        rows = [x for b in p.imap_unordered(one, [(s, sorted(c)) for s, c in need.items()], chunksize=4) for x in b]
    days = sum(x[4] * need[x[0]][(x[1], x[2])] for x in rows); ch = sum(x[3] * need[x[0]][(x[1], x[2])] for x in rows)
    res = {'fleets': fleets, 'environments': len(need), 'fleet_days': days, 'fleet_days_changed': ch, 'share_changed': ch / days, 'most_days_changed_in_one_schedule': max(x[3] for x in rows), 'schedules_with_any_change': sum(x[3] > 0 for x in rows), 'schedules': len(rows),
           'by_duration': {d: {'schedules': sum(x[1] == d for x in rows), 'days_changed': sum(x[3] for x in rows if x[1] == d)} for d in (2, 3, 4)}, 'seconds': round(time.time() - t), 'machine': 'DELL-17', 'written': time.strftime('%Y-%m-%d %H:%M:%S')}
    (P / 'dell_checks' / 'static_schedule_check.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
