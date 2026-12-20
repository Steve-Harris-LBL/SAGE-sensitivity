# Registry rows for the failed continuation control of 2026-12-17 08:50 (values read from the copied CONTINUATION_CONTROL.json, never typed).
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
REL = 'SAGE sensitivity/gp_6100_open_evening_20261215'
SRC = 'CONTINUATION_CONTROL_failed_20261217_085040.json'
d = json.loads((HERE / SRC).read_text(encoding='utf-8'))
COND = ("STEVE_ASUS, 4 BLAS threads set by the wrapper (OpenBLAS reported 4), gpcam_env numpy 2.2.6 scipy 1.16.3; October's "
        "v3_reviewer_diagnostics.py part C continue_fit imported unchanged (sha 2d981a8e), October archive first_block_20261003_094347 and rows, "
        "bounds signal 1e-3..100, length scales 0.02..10, noise 1e-6..1; ftol 1e-12, gtol 1e-7, maxls 40, maxiter 250; compared with October's DELL-17 run (v3_result.json)")
NAMES = {'evolving_logRPSY': 'evolving-price revenue-per-service-year model', 'evolving_rmst': 'evolving-price mean-service-time model'}
rows = []
for key, m in d['models'].items():
    tag = key.replace('evolving_', '')
    for q, val, units, defn in (
            ('nit', m['new']['nit'], 'iterations', f"L-BFGS-B iterations taken when the October registered-rule {NAMES[key]} is continued for at most 250 more iterations"),
            ('gain', m['new']['gain'], 'log-likelihood units', f"Rise in log marginal likelihood when the October registered-rule {NAMES[key]} is continued for at most 250 more iterations"),
            ('loglik_after', m['new']['loglik_after'], 'log-likelihood units', f"Log marginal likelihood after that continuation of the {NAMES[key]}"),
            ('holdout_after', m['new']['holdout_after']['rmse_over_sd'], 'RMSE/SD', f"Holdout RMSE over SD of the {NAMES[key]} after that continuation, 60 holdouts")):
        rows.append({'id': f'oe_contgain_ctl_{tag}_{q}_20261217', 'value': repr(val), 'units': units, 'definition': defn,
                     'operating_condition': COND, 'outline_location': 'sensitivity companion SI: control for the continuation-gain sentence ("We continued six models from their saved parameters...")',
                     'provenance_class': 'computed_here', 'computing_script': f'{REL}/analysis/continuation_gain_evolving.py',
                     'output_file': f'{REL}/asus_checks/continuation_control_20261217/{SRC}', 'source': '', 'verified_at_source': 'n/a',
                     'traced': 'yes', 'description_checked': 'yes', 'date_computed': d['written'][:10],
                     'note': (f"Control {'PASSED' if m['passes'] else 'FAILED'} for this model (rule: {d['rule']}). October on DELL-17: {q} "
                              f"{m['october'][q] if q != 'holdout_after' else m['october']['holdout_after']['rmse_over_sd']!r}; nit {m['october']['nit']} ({m['october']['message']}); "
                              f"here {m['new']['message']}. Differences met: {json.dumps(m['differences_met'])}. Whole control passes: {d['passes']}; --run not started. "
                              "Written by Sensitivity 17 on STEVE_ASUS.")})
(HERE / 'registry_rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8'); print(len(rows), 'rows'); [print(r['id'], r['value']) for r in rows]
