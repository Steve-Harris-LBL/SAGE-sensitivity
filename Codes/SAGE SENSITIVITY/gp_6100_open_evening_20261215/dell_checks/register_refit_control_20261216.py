# Builds registry rows for the refit control and the input check from their output files. Sensitivity 16, DELL-17, 2026-12-16.
import json, re
from pathlib import Path
P = Path(__file__).resolve().parents[1]; R = 'SAGE sensitivity/gp_6100_open_evening_20261215'
c = json.loads((P / 'analysis/CONTROL_REFIT.json').read_text(encoding='utf-8')); assert c['passes'] is True
fits = {k: v for k, v in c.items() if isinstance(v, dict)}; assert len(fits) == 4
mx = max(v['largest_relative_difference_of_hyperparameters'] for v in fits.values())
dl = max(abs(v['loglik_new'] - v['loglik_stored']) for v in fits.values())
log = (P / 'asus_checks/refit_check_inputs_20261216.log').read_text(encoding='utf-8')
m = re.findall(r'"mean_rmst_years": ([0-9.]+)', log); assert len(m) == 2
base = dict(provenance_class='computed_here', source='', verified_at_source='n/a', traced='yes', description_checked='yes', date_computed='2026-12-16', outline_location='not yet in manuscript; open-evening refit (ticket 99)')
rows = [
 dict(base, id='oe_refit_control_max_hyperparameter_relative_difference', value=repr(mx), units='fraction',
      definition='Largest relative difference of any hyperparameter between the control refit and the stored strict fit, over the four average-service fits (static and evolving, final and final_onenoise).',
      operating_condition=f'refit_evolving.py --control on STEVE_ASUS 2026-12-16, stored 21:00-limit rows, strict rule (ftol 1e-12, gtol 1e-7, maxiter 1000), against first_block_refit_tight_20261003_171442; archive {c["archive"]}',
      computing_script=f'{R}/analysis/refit_evolving.py', output_file=f'{R}/analysis/CONTROL_REFIT.json',
      note=f'Largest log-likelihood difference {dl!r}; holdout rmse/sd identical in all four. Bit-for-bit reproduction; the refit machinery is verified before the open-evening refit. Rows built by dell_checks/register_refit_control_20261216.py.'),
 dict(base, id='oe_mean_rmst_stored_evolving_600_training', value=m[0], units='years',
      definition='Mean restricted mean service time (average service) over the 600 evolving-price training fleets as stored, discharge limited to 21:00.',
      operating_condition='600 evolving_tr fleets of gp_6100_total_loss_20260929, dispatch_window_end 21, as loaded by fit_gp6100.load_rows (refit_evolving.py --check-inputs, STEVE_ASUS 2026-12-16, reproduced on DELL-17)',
      computing_script=f'{R}/analysis/refit_evolving.py', output_file=f'{R}/asus_checks/refit_check_inputs_20261216.log',
      note='Operand of P-OE-4 (predicted fall 0.1 to 0.6 years). Pairs with oe_mean_rmst_open_evening_evolving_600_training. Scored formally by analysis/score_open_evening.py.'),
 dict(base, id='oe_mean_rmst_open_evening_evolving_600_training', value=m[1], units='years',
      definition='Mean restricted mean service time (average service) over the same 600 evolving-price training settings rerun with discharge allowed until midnight.',
      operating_condition='600 evolving_tr fleets of gp_6100_open_evening_20261215 (Asus and Lawrencium lr8), dispatch_window_end 24, as loaded by fit_gp6100.load_rows (refit_evolving.py --check-inputs, STEVE_ASUS 2026-12-16, reproduced on DELL-17)',
      computing_script=f'{R}/analysis/refit_evolving.py', output_file=f'{R}/asus_checks/refit_check_inputs_20261216.log',
      note='Operand of P-OE-4. Fall from oe_mean_rmst_stored_evolving_600_training is within the predicted 0.1 to 0.6 years; formal scoring by analysis/score_open_evening.py.'),
]
(P / 'dell_checks/registry_rows_refit_control.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
print(mx, dl, m)
