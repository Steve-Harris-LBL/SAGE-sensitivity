# -*- coding: utf-8 -*-
"""Registry and ledger rows of the DELL-17 checks, values read from the output files."""
import json, time
from pathlib import Path
H = Path(__file__).resolve().parent; R = 'SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/'
s = json.loads((H / 'static_schedule_check.json').read_text()); c = json.loads((H / 'rule_control.json').read_text())
t = json.loads(next(l for l in (H / 'test_limit24.log').read_text(encoding='utf-8').splitlines() if l.startswith('{')))
def row(i, v, u, d, o, script, out, note=''):
    return {'id': i, 'value': str(v), 'units': u, 'definition': d, 'operating_condition': o, 'outline_location': 'SAGE sensitivity companion, Section 3.3 (21:00 discharge limit)', 'provenance_class': 'computed_here', 'computing_script': R + script, 'output_file': R + out,
            'source': '', 'verified_at_source': 'n/a', 'traced': 'yes', 'description_checked': 'yes', 'date_computed': '2026-12-14', 'note': note}
o = f"all {s['fleets']} static-price fleets of the companion, {s['environments']} price histories, each fleet's own seed and discharge duration, 25 years of forecast prices; DELL-17"
a = 'static_schedule_check.py', 'static_schedule_check.json'
rows = [row('companion_static_fleet_days_changed_by_2100_limit_20261214', s['fleet_days_changed'], 'fleet-days', 'Fleet-days on which the highest-priced discharge block differs between a 21:00 and a midnight limit', o, *a, f"of {s['fleet_days']} fleet-days; the rule was first shown to reproduce the simulator's recorded discharge starts (rule_control.json)"),
        row('companion_static_fleet_days_total_2100_limit_check_20261214', s['fleet_days'], 'fleet-days', 'Fleet-days examined in the static-price check of the 21:00 limit', o, *a),
        row('companion_static_most_days_changed_one_schedule_20261214', s['most_days_changed_in_one_schedule'], 'days', 'Largest number of days changed by the limit in any one 25-year static-price schedule', o, *a, 'all changed days are in schedules with 4-hour discharge; none with 2 or 3 hours'),
        row('companion_2100_rule_control_days_equal_20261214', c['24']['days_equal'], 'days', "Days on which the check's rule reproduced the simulator's discharge start, limit at midnight", f"five-module evolving-price fleet, 3 h discharge, {c['24']['days_recorded']} days recorded; DELL-17", 'rule_control.py', 'rule_control.json', f"limit at 21:00: {c['21']['days_equal']} of {c['21']['days_recorded']}"),
        row('companion_open_evening_test_share_days_after_21_20261214', t['share_days_discharge_ends_after_21'], 'fraction', 'Share of days on which discharge ended after 21:00 with the limit at midnight', 'five-module evolving-price test fleet (stream-check setting t8 centre), 3 h discharge; DELL-17', 'test_limit24_five_modules.py', 'test_limit24.log', 'a test of the code path, not a result of the campaign')]
(H / 'registry_rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
led = [{'id': 'companion_static_fleets_unaffected_by_2100_limit_20261214', 'finding': 'Removing the 21:00 discharge limit would change the static-price schedules on almost no days, so the static fleets stand without a rerun.',
        'claim_sentence': 'With static prices the limit changed the discharge hours on at most two days in any 25-year simulation.', 'numbers': f"{s['fleet_days_changed']} of {s['fleet_days']} fleet-days; at most {s['most_days_changed_in_one_schedule']} days in one schedule; 0 with 2 h or 3 h discharge",
        'provenance': R + 'static_schedule_check.json', 'paper_section': 'companion Sections 2.1 and 3.3', 'status': 'to enter the companion with the evolving-price rerun (ticket SAGE 99)', 'date_found': '2026-12-14', 'blocking': 'no', 'notes': 'Schedules were compared from forecast prices; the changed days were not simulated.'}]
(H / 'ledger_rows.json').write_text(json.dumps(led, indent=1), encoding='utf-8'); print(len(rows), [r['value'] for r in rows])
