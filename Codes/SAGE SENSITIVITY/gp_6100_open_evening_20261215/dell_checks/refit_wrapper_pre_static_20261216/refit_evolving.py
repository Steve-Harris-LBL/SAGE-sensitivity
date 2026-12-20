# -*- coding: utf-8 -*-
"""Refit of the six evolving-price emulators on the open-evening fleets. Sensitivity 16, DELL-17, 2026-12-14. Runs on STEVE_ASUS after
the fleets have finished.

The fitting code is the companion's own fit_gp6100.py, imported unchanged. Only three of its settings are redirected here: the folder it
reads and writes, the folder that holds the design box (the stored path points to the companion folder's old place), and the price
models it loops over (evolving only, because the static emulators do not change).

From Codes, with the gpCAM environment:
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/refit_evolving.py" --control
      Refits average service on the STORED evolving fleets (limit 21:00) under the strict rule. Must reproduce the stored fit's
      hyperparameters and log-likelihood. Run this before --fit.
  ... --fit [--workers 7]
      Both protocols of the companion: the registered stopping rule and the strict one (ftol 1e-12, gtol 1e-7, 1000 iterations), each
      with five-fold cross-validation, all six responses. Refuses unless all 660 campaign fleets are finished.
  ... --check-inputs
      Loads both sets of rows and checks them against the design. Fits nothing. Any machine.
"""
import argparse, hashlib, json, platform, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
A = Path(__file__).resolve().parent; P = A.parent; S = P.parent; G = S / 'gp_6100_total_loss_20260929'
OLD = G / 'fits' / 'first_block_refit_tight_20261003_171442'
DESIGN, BOX = '20aa90609931d234e83a62f19b28d9848cf122ef81aa4578cf82916bc29cb6d9', '1dc51481b35a5b1b2e83366995e50eb5aac1ff66028a7812624baef0b54caab1'
FITCODE = '481f16db38d33c510c5679dde5b50c8526209949733879a4558ef8ececc12265'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0, str(G))
import fit_gp6100 as fg  # noqa: E402
STRICT = ['--ftol', '1e-12', '--gtol', '1e-7', '--maxiter', '1000']


def place(home: Path, summaries: Path) -> None:
    """Lay out one folder as fit_gp6100 expects it: DESIGN.json and runs_evolving/summary_*.json."""
    assert sha(G / 'fit_gp6100.py') == FITCODE, 'fit_gp6100.py is not the file this wrapper was written for'
    (home / 'runs_evolving').mkdir(parents=True, exist_ok=True)
    for a, b, h in ((G / 'DESIGN.json', home / 'DESIGN.json', DESIGN), (G / 'BOX_6100_RULED.json', A / 'root' / 'SAGE' / 'SAGE SENSITIVITY' / 'gp_6100_total_loss_20260929' / 'BOX_6100_RULED.json', BOX)):
        b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, b); assert sha(b) == h, b
    for f in summaries.glob('summary_evolving_*.json'):
        shutil.copy2(f, home / 'runs_evolving' / f.name)
    fg.HERE, fg.CODES, fg.ARMS = home, A / 'root', ('evolving',)


def check_rows(limit: int) -> dict:
    d, box, names, fr = fg.load_rows(); e = fr['evolving']
    if e.empty: return {'train': 0, 'holdout': 0, 'rows_with_another_limit': 0}
    n = {'train': int(((e.role == 'tr') & (e['index'] < 600)).sum()), 'holdout': int((e.role == 'val').sum())}
    wrong = []
    for f in (fg.HERE / 'runs_evolving').glob('summary_*.json'):
        o = json.loads(f.read_text(encoding='utf-8'))['overrides']
        if o.get('dispatch_window_end', 21) != limit or o['price_model'] != 'basis': wrong.append(f.name)
    return {**n, 'rows_with_another_limit': len(wrong), 'mean_rmst_years': float(e[e.role == 'tr'].rmst.mean()) if n['train'] else None}


def run(argv: list) -> int:
    sys.argv = ['fit_gp6100.py', *argv]
    return fg.main()


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    for m in ('--control', '--fit', '--check-inputs'): g.add_argument(m, action='store_true')
    ap.add_argument('--workers', type=int, default=7); a = ap.parse_args()
    if a.check_inputs:
        place(A / 'control_stored', G / 'runs_evolving'); r1 = check_rows(21)
        place(A / 'fit_open_evening', P / 'runs_evolving'); r2 = check_rows(24)
        print(json.dumps({'stored': r1, 'open_evening': r2}, indent=1)); return 0
    if a.control:
        place(A / 'control_stored', G / 'runs_evolving'); r = check_rows(21); assert r['train'] == 600 and r['holdout'] == 60 and not r['rows_with_another_limit'], r
        rc = run(['--workers', str(a.workers), '--responses', 'rmst', *STRICT, '--tag', 'control'])
        new = sorted((A / 'control_stored' / 'fits').glob('*_control_*'))[-1]; out = {}
        for k in ('final', 'final_onenoise'):
            n, o = (json.loads((p / f'fit_evolving_rmst_{k}.json').read_text(encoding='utf-8')) for p in (new, OLD))
            rel = max(abs(x - y) / abs(y) for x, y in zip(n['hyperparameters'], o['hyperparameters']))
            out[k] = {'loglik_new': n['objective_loglik'], 'loglik_stored': o['objective_loglik'], 'largest_relative_difference_of_hyperparameters': rel, 'holdout_rmse_over_sd': [n['held']['rmse_over_sd'], o['held']['rmse_over_sd']]}
        out['passes'] = rc == 0 and all(abs(v['loglik_new'] - v['loglik_stored']) < 1e-6 and v['largest_relative_difference_of_hyperparameters'] < 1e-4 for v in out.values())
        out['machine'] = platform.node(); (A / 'CONTROL_REFIT.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1)); return 0 if out['passes'] else 4
    c = A / 'CONTROL_REFIT.json'
    if not (c.exists() and json.loads(c.read_text(encoding='utf-8'))['passes']): raise SystemExit('REFUSING: run --control first; it must pass')
    place(A / 'fit_open_evening', P / 'runs_evolving'); r = check_rows(24); print(r)
    if r['train'] != 600 or r['holdout'] != 60 or r['rows_with_another_limit']: raise SystemExit('REFUSING: the 660 campaign fleets are not complete, or some carry another limit')
    rc = run(['--workers', str(a.workers), '--cv', '5', *STRICT, '--tag', 'refit_tight'])
    return rc or run(['--workers', str(a.workers), '--cv', '5', '--tag', 'registered_rule'])


if __name__ == '__main__':
    sys.exit(main())
