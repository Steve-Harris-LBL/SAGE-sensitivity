# Builds registry rows for the thread-count diagnosis from the DIAG_threads_*.json files (values read from files, never typed).
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REL = 'SAGE sensitivity/gp_6100_open_evening_20261215/asus_checks/step3_control_diag_20261216'
COND = ('stored strict archive first_block_refit_tight_20261003_171442, evolving logRPSY optimizer start 2, unchanged October '
        'item3_optimizer_continuation.continue_start (cap 3000, ftol 1e-12, gtol 1e-7), gpcam_env, STEVE_ASUS 8 logical CPUs, fresh process; threads: {t}')
rows = []
for mode, tag, tdesc in (('1', 'threads1', 'OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1 set before numpy loads'), ('default', 'threadsdefault', 'BLAS default thread count (variables unset when numpy loads)')):
    d = json.loads((HERE / f'DIAG_threads_{mode}.json').read_text(encoding='utf-8'))
    n = d['new']
    for key, val, units, defn in (
            ('nit', n['nit'], 'iterations', 'L-BFGS-B iterations taken by the continued optimizer start'),
            ('loglik_after', n['loglik_after'], 'log-likelihood', 'log marginal likelihood at the continued end point'),
            ('rise', n['rise'], 'log-likelihood', 'rise in log marginal likelihood from the saved end point to the continued end point'),
            ('end_reldiff', d['largest_relative_difference_of_end'], 'fraction', 'largest relative difference between the continued end point hyperparameters and the stored October continuation (asus_lane_sage27/checks_20261005_2300/item3_optimizer)')):
        rows.append({'id': f'oe_step3ctl_diag_{tag}_{key}', 'value': repr(val), 'units': units, 'definition': defn,
                     'operating_condition': COND.format(t=tdesc), 'outline_location': '', 'provenance_class': 'computed_here',
                     'computing_script': f'{REL}/diag_threads.py', 'output_file': f'{REL}/DIAG_threads_{mode}.json', 'source': '', 'verified_at_source': 'n/a',
                     'traced': 'yes', 'description_checked': 'yes', 'date_computed': d['written'][:10],
                     'note': (f"Thread-count diagnosis of the failed step 3 control (relay FROM-FAST-892). Stored October values: nit {d['stored']['nit']}, loglik_after {d['stored']['loglik_after']!r}, rise {d['stored']['rise']!r}; "
                              f"starting loglik recomputed {n['loglik_at_saved_end_recomputed']!r} equals stored. Single thread reproduces October exactly; default threads reproduce the failing control (analysis/STEP3_CONTROL.json of 23:33:52, copy in this folder).")})
(HERE / 'registry_rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8'); print(len(rows), 'rows'); [print(r['id'], r['value']) for r in rows]
