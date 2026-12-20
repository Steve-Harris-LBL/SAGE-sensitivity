# -*- coding: utf-8 -*-
"""Asus diagnostic, 2026-12-16 (Sensitivity 17 Asus). The step 3 control failed only on the optimizer continuation
(evolving logRPSY attempt 2): nit 59 against the stored 41, from an identical starting log-likelihood. Hypothesis: in --control the
continuation runs in the parent process, where numpy's BLAS was loaded multi-threaded before gpfit_common.set_single_thread() (which
only sets environment variables) could take effect; in October it ran in a pool worker spawned with OMP_NUM_THREADS=1.
This script runs the same unchanged October continue_start on the stored archive, once per thread setting, each in a fresh process,
and writes nothing outside this folder.  Usage: diag_threads.py --threads 1 | --threads default"""
import os, sys
if '--threads' in sys.argv and sys.argv[sys.argv.index('--threads') + 1] == '1':
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = "1"          # before numpy is imported, as in an October pool worker
mode = sys.argv[sys.argv.index('--threads') + 1]
import hashlib, importlib.util, json, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; P = HERE.parents[1]; S = P.parent; G = S / 'gp_6100_total_loss_20260929'; L = G / 'asus_lane_sage27'
f = L / 'checks_20261005_2300' / 'item3_optimizer_continuation.py'
assert hashlib.sha256(f.read_bytes()).hexdigest() == '4177781a2b1a38151344cc5f938a32a2a9e5a6a92eac4dd12f9f6d20f65ad712'
import numpy as np  # noqa: E402  (loaded here, BEFORE the October module sets its environment variables, as in the wrapper's parent)
spec = importlib.util.spec_from_file_location('diag_item3', f); m = importlib.util.module_from_spec(spec); sys.modules['diag_item3'] = m; spec.loader.exec_module(m)
m.REFIT = G / 'fits' / 'first_block_refit_tight_20261003_171442'
m.OUT = HERE / f'out_threads_{mode}'; (m.OUT / 'models').mkdir(parents=True, exist_ok=True)
try:
    from threadpoolctl import threadpool_info
    pools = [{k: d.get(k) for k in ('user_api', 'internal_api', 'num_threads')} for d in threadpool_info()]
except Exception as e:
    pools = f'threadpoolctl unavailable: {e}'
o = m.continue_start(('evolving', 'logRPSY', 2, 'control'))
s = json.loads((L / 'checks_20261005_2300' / 'item3_optimizer' / 'continuation_evolving_logRPSY_attempt2.json').read_text(encoding='utf-8'))
res = {'mode': mode, 'blas_pools': pools, 'cpu_count': os.cpu_count(),
       'new': {k: o[k] for k in ('loglik_at_saved_end_recomputed', 'loglik_after', 'rise', 'nit', 'nfev', 'seconds')},
       'stored': {k: s[k] for k in ('loglik_at_saved_end_recomputed', 'loglik_after', 'rise', 'nit', 'nfev', 'seconds')},
       'largest_relative_difference_of_end': max(abs(a - b) / max(abs(b), 1e-300) for a, b in zip(o['end'], s['end'])),
       'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'machine': os.environ.get('COMPUTERNAME')}
(HERE / f'DIAG_threads_{mode}.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1), flush=True)
