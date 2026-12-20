# Builds registry rows for the open-evening scoring from SCORE_OPEN_EVENING.json and REPRODUCTION_R0154.json. Sensitivity 16, DELL-17, 2026-12-16.
import json
from pathlib import Path
P = Path(__file__).resolve().parents[1]; R = 'SAGE sensitivity/gp_6100_open_evening_20261215'
s = json.loads((P / 'analysis/SCORE_OPEN_EVENING.json').read_text(encoding='utf-8')); assert s['complete']
rep = json.loads((P / 'dell_checks/REPRODUCTION_R0154.json').read_text(encoding='utf-8'))
pr, q = s['predictions'], s['pairs']['responses']; SC, OUT = f'{R}/analysis/score_open_evening.py', f'{R}/analysis/SCORE_OPEN_EVENING.json'
COND = 'open-evening rerun (dispatch_window_end 24), 600 matched training settings, static fleets as stored, scored on DELL-17 2026-12-16'
FIT = 'evolving average-service emulator refit under the strict rule (first_block_refit_tight_20261216_182959, STEVE_ASUS), 60 holdout fleets'
def row(i, v, u, d, c, note, script=SC, out=OUT):
    return dict(id=i, value=repr(v), units=u, definition=d, operating_condition=c, outline_location='not yet in manuscript; open-evening rerun (ticket 99), PLAN.md predictions',
                provenance_class='computed_here', computing_script=script, output_file=out, source='', verified_at_source='n/a', traced='yes', description_checked='yes', date_computed='2026-12-16', note=note)
rows = [
 row('oe_fleets_finished', pr['P-OE-1']['finished'], 'fleets', 'Open-evening fleets with a stored summary, of the 1,085 planned; failures listed in the same file.', 'Asus plus Lawrencium lr8, all four parts', f"failed {len(pr['P-OE-1']['failed'])}; P-OE-1 held."),
 row('oe_revenue_relative_rise_midnight_over_2100', pr['P-OE-3']['relative_rise_of_mean_revenue'], 'fraction', 'Relative rise of mean lifetime revenue of the evolving-price fleets when discharge is allowed until midnight instead of 21:00.', COND, 'P-OE-3 predicted 0.15 to 0.30; held.'),
 row('oe_revenue_evolving_minus_static_mean', pr['P-OE-3']['evolving_minus_static_usd'], 'USD', 'Mean over the 600 matched settings of evolving-price minus static-price lifetime revenue, open evening.', COND, 'P-OE-3 predicted 435,000 to 560,000; held. With the 21:00 limit the companion printed about 313,000.'),
 row('oe_service_fall_midnight_vs_2100', pr['P-OE-4']['fall_of_mean_service_years'], 'years', 'Fall in mean average service (restricted mean service time) of the evolving fleets when discharge is allowed until midnight.', COND, 'P-OE-4 predicted 0.1 to 0.6; held. Equals oe_mean_rmst_stored_evolving_600_training minus oe_mean_rmst_open_evening_evolving_600_training.'),
 row('oe_service_evolving_minus_static_mean', pr['P-OE-4']['evolving_minus_static_years'], 'years', 'Mean over the 600 matched settings of evolving-price minus static-price average service, open evening.', COND, 'P-OE-4 predicted 0.08 to 0.58; held. The companion printed 0.680 with the 21:00 limit.'),
 row('oe_service_evolving_minus_static_p05', q['rmst_years']['evolving_minus_static']['p05'], 'years', 'Fifth percentile over the 600 matched settings of evolving minus static average service, open evening.', COND, 'The companion printed -0.0899 with the 21:00 limit.'),
 row('oe_service_evolving_minus_static_p95', q['rmst_years']['evolving_minus_static']['p95'], 'years', '95th percentile over the 600 matched settings of evolving minus static average service, open evening.', COND, 'The companion printed 2.13 with the 21:00 limit.'),
 row('oe_service_evolving_minus_static_share_negative', q['rmst_years']['evolving_minus_static']['share_negative'], 'fraction', 'Share of the 600 matched settings where the evolving fleet serves less on average than the static fleet, open evening.', COND, ''),
 row('oe_emulator_rmst_holdout_rmse_over_sd', pr['P-OE-6']['rmse_over_sd'], 'fraction', 'Holdout RMSE over holdout SD of the refit evolving average-service emulator.', FIT, 'P-OE-6 predicted below 0.15; held. The stored 21:00 fit gave 0.06348234594252002 (CONTROL_REFIT.json).'),
 row('oe_emulator_rmst_holdout_coverage95', pr['P-OE-6']['coverage'], 'fraction', 'Share of the 60 holdout fleets inside the 95 percent predictive interval of the refit evolving average-service emulator.', FIT, 'P-OE-6 predicted 0.85 to 0.99; held.'),
 row('oe_emulator_rmst_duration_effect', pr['P-OE-7']['duration_effect_years'], 'years', 'Posterior expected absolute effect of discharge duration on evolving average service (Marcus rank statistic), refit emulator.', FIT, f"P-OE-7 predicted larger than with the limit ({pr['P-OE-7']['with_the_limit']!r}); held, but only by 0.3 percent. P-OE-5 held: top four calendar_loss_scale, container_baseline, cycle_exponent, cycle_anchor_ratio."),
 row('oe_share_days_discharge_after_2100_min', pr['P-OE-8']['smallest'], 'fraction', 'Smallest share, over all open-evening fleets, of days whose discharge ends after 21:00.', 'all 1,085 open-evening fleets, from their stored schedules', 'P-OE-8 predicted 0.6 to 0.9 in every fleet; held.'),
 row('oe_share_days_discharge_after_2100_max', pr['P-OE-8']['largest'], 'fraction', 'Largest share, over all open-evening fleets, of days whose discharge ends after 21:00.', 'all 1,085 open-evening fleets, from their stored schedules', 'P-OE-8; held.'),
 row('oe_collapse_reference_service_change', s['collapse']['reference']['service_change_years'], 'years', 'Change in average service when the 100-module reference fleet at the reference setting is collapsed to one module, evolving prices, open evening.', 'reference setting, ref100 versus collapse1, dispatch_window_end 24', ''),
 row('oe_reproduction_r0154_max_revenue_relative_difference', rep['rule_result']['max_revenue_relative_difference'], 'fraction', 'Largest relative revenue difference between the validation rerun of training fleet 0154 (Lawrencium) and its campaign fleet (Asus).', 'evolving_R_tr_0154 versus evolving_tr_0154, open evening, cross-machine rule of acceptance_lr.py',
     'Byte identity (stored P-VAL-1) fails by construction across machines; under the pre-registered cross-machine rule it is within tolerance, service lives identical.', script=f'{R}/dell_checks/reproduction_r0154_20261216.py', out=f'{R}/dell_checks/REPRODUCTION_R0154.json'),
]
(P / 'dell_checks/registry_rows_score_open_evening.json').write_text(json.dumps(rows, indent=1), encoding='utf-8'); print(len(rows))
for r in rows: print(r['id'], r['value'])
