# -*- coding: utf-8 -*-
"""PLAN.md step 3 for the open-evening rerun: the evolving half of the three checks run on the stored fleets in October.
Sensitivity 16, DELL-17, 2026-12-16. Runs on STEVE_ASUS (fit_gp6100 refuses elsewhere), after refit_evolving.py --fit.

  reduced    cost_accuracy_20261005/reduced_inputs_runner.py: average service and log revenue refit on the k leading inputs and the first
             n training rows, k in (10, 8, 6, 4, 2), n in (100 ... 600), 60 fits.
  repeated   checks_20261005_2300/item1_repeated_designs.py: the same under three predeclared permutations of the training rows, 150 fits.
             Needs reduced (its n = 600 point is shared).
  optimizer  checks_20261005_2300/item3_optimizer_continuation.py: continue every optimizer start of the strict refit that stopped at
             its iteration limit, cap 3,000 further iterations, and score the best end point against the kept model.

All three scripts are imported unchanged (sha256 checked). This wrapper redirects only their inputs and output folders: fit_gp6100 reads
the open-evening placement made by refit_evolving.py, the ranks and saved optimizer starts come from the open-evening strict refit, and
the outputs go to analysis/step3/. Price model: evolving only, since the static rows and fits did not change (STATIC_REPRODUCED.json).

The optimizer check picks its starts by the stored rule, applied to the new fit: every evolving start whose message is the iteration
stop is a "limit" job, and the kept start of log revenue and log revenue per service year is a "control" job, as in October.

From Codes, with the gpCAM environment:
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/step3_evolving.py" --control
      Reproduces one stored fit of each script on the STORED rows (limit 21:00): reduced evolving rmst k2 n100, repeated p1 evolving
      rmst k2 n100, and the stored optimizer control (evolving logRPSY start 2). Must match. About 5 minutes.
  ... --run [--workers 7]
      reduced, then repeated and optimizer. Refuses unless --control passed and the open-evening refit exists.
"""
import argparse, hashlib, importlib.util, json, os, platform, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
A = Path(__file__).resolve().parent; P = A.parent; S = P.parent; G = S / 'gp_6100_total_loss_20260929'; L = G / 'asus_lane_sage27'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
SCRIPTS = {'reduced': (L / 'cost_accuracy_20261005' / 'reduced_inputs_runner.py', 'ec9c6c564c2ab63c60f5014752c8b75ba0e59b1782c2aa07e505bf99714fbaaf'),
           'repeated': (L / 'checks_20261005_2300' / 'item1_repeated_designs.py', '9303464af0106e6fdbd13b2355f9210e139fc63a60221dbf0402ec15e2dff2a0'),
           'optimizer': (L / 'checks_20261005_2300' / 'item3_optimizer_continuation.py', '4177781a2b1a38151344cc5f938a32a2a9e5a6a92eac4dd12f9f6d20f65ad712')}
OLD = G / 'fits' / 'first_block_refit_tight_20261003_171442'
sys.path.insert(0, str(A)); sys.path.insert(0, str(G))
import refit_evolving as rf  # noqa: E402  (placement and the fit_gp6100 hash check)
fg = rf.fg
MODS = {}
for _k, (_p, _h) in SCRIPTS.items():
    assert sha(_p) == _h, f'{_p.name} is not the file this wrapper was written for'
    _spec = importlib.util.spec_from_file_location(f'oe_step3_{_k}', _p); MODS[_k] = importlib.util.module_from_spec(_spec)
    sys.modules[_spec.name] = MODS[_k]; _spec.loader.exec_module(MODS[_k])
red, rep, opt = MODS['reduced'], MODS['repeated'], MODS['optimizer']


def strict_archive() -> Path:
    return rf.newest(A / 'fit_open_evening', 'first_block_refit_tight_*', 'fit_evolving_rmst_final.json')


def redirect(mode: str) -> None:
    """Point the three modules at one placement. Runs in the parent and, through OE_STEP3, again in every spawned worker."""
    home, refit, out = (A / 'control_stored', OLD, A / 'step3_control') if mode == 'control' else (A / 'fit_open_evening', strict_archive(), A / 'step3')
    fg.HERE, fg.CODES, fg.ARMS = home, A / 'root', ('evolving',)
    red.REFIT = rep.REFIT = opt.REFIT = refit
    red.OUT, rep.OUT, opt.OUT = out / 'reduced_inputs', out / 'item1_repeated_designs', out / 'item3_optimizer'
    rep.FIRST = red.OUT if mode == 'run' else L / 'cost_accuracy_20261005' / 'reduced_inputs'
    for d in (red.OUT, rep.OUT, opt.OUT): (d / 'models').mkdir(parents=True, exist_ok=True)
    if mode == 'run':
        jobs = []
        for resp in ('rmst', 'sd', 'p05', 'logR', 'logRPSY', 'frac_op'):
            rec = json.loads((refit / f'fit_evolving_{resp}_final.json').read_text(encoding='utf-8'))
            jobs += [('evolving', resp, i, 'limit') for i, a in enumerate(rec['attempts']) if a['message'].startswith('STOP: TOTAL NO. OF ITERATIONS')]
            if resp in ('logR', 'logRPSY') and rec['attempts'][rec['kept_attempt']]['message'].startswith('CONVERGENCE'):
                jobs.append(('evolving', resp, rec['kept_attempt'], 'control'))
        opt.JOBS = jobs
    else:
        opt.JOBS = [('evolving', 'logRPSY', 2, 'control')]


if os.environ.get('OE_STEP3') in ('control', 'run'):
    redirect(os.environ['OE_STEP3'])


def same(new: dict, old: dict, keys: tuple) -> dict:
    d = {k: (new[k], old[k]) for k in keys}
    hp = max(abs(x - y) / max(abs(y), 1e-300) for x, y in zip(new.get('hyperparameters', new.get('end', [])), old.get('hyperparameters', old.get('end', []))))
    return {'values': d, 'largest_relative_difference_of_hyperparameters': hp, 'passes': all(abs(a - b) <= 1e-6 * max(1.0, abs(b)) for a, b in d.values()) and hp < 1e-4}


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--control', action='store_true'); g.add_argument('--run', action='store_true'); ap.add_argument('--workers', type=int, default=7); a = ap.parse_args()
    mode = 'control' if a.control else 'run'
    if mode == 'run':
        c = A / 'STEP3_CONTROL.json'
        if not (c.exists() and json.loads(c.read_text(encoding='utf-8'))['passes'] and json.loads(c.read_text(encoding='utf-8'))['machine'].upper() == 'STEVE_ASUS'): raise SystemExit('REFUSING: run --control first on STEVE_ASUS; it must pass')
        rf.place(A / 'fit_open_evening', P / 'runs_evolving'); r = rf.check_rows(24)
        if r['train'] != 600 or r['holdout'] != 60 or r['rows_with_another_limit']: raise SystemExit(f'REFUSING: rows {r}')
    else:
        rf.place(A / 'control_stored', G / 'runs_evolving'); r = rf.check_rows(21); assert r['train'] == 600 and r['holdout'] == 60 and not r['rows_with_another_limit'], r
    os.environ['OE_STEP3'] = mode; redirect(mode)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), mode, 'refit archive', red.REFIT.name, 'optimizer jobs', opt.JOBS, flush=True)
    if mode == 'control':
        red.KS, red.NS, red.RESPS = (2,), (100,), ('rmst',); rep.PERMS, rep.KS, rep.NS, rep.RESPS = (1,), (2,), (100,), ('rmst',)
        sys.argv = ['x', '--workers', '1']; red.main(); rep.main()
        o = opt.continue_start(opt.JOBS[0])
        rd = lambda d, n: json.loads((d / n).read_text(encoding='utf-8'))
        out = {'reduced_evolving_rmst_k2_n100': same(rd(red.OUT, 'fit_evolving_rmst_k2_n100.json'), rd(L / 'cost_accuracy_20261005' / 'reduced_inputs', 'fit_evolving_rmst_k2_n100.json'), ('objective_loglik',)),
               'repeated_p1_evolving_rmst_k2_n100': same(rd(rep.OUT, 'fit_p1_evolving_rmst_k2_n100.json'), rd(L / 'checks_20261005_2300' / 'item1_repeated_designs', 'fit_p1_evolving_rmst_k2_n100.json'), ('objective_loglik',)),
               'optimizer_evolving_logRPSY_attempt2': same(o, rd(L / 'checks_20261005_2300' / 'item3_optimizer', 'continuation_evolving_logRPSY_attempt2.json'), ('loglik_after', 'rise', 'nit'))}
        out['passes'] = all(v['passes'] for v in out.values()); out['machine'] = platform.node(); out['written'] = time.strftime('%Y-%m-%d %H:%M:%S')
        (A / 'STEP3_CONTROL.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1)); return 0 if out['passes'] else 4
    sys.argv = ['x', '--workers', str(a.workers)]
    rc = red.main() or rep.main() or opt.main()
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'STEP3 ENDED rc', rc, flush=True); return rc


if __name__ == '__main__':
    sys.exit(main())
