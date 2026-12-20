"""Registry rows for the independent reproduction (parent session, DELL-17, 2026-12-17); values read from the output files."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; rel = 'SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/independent_reproduction_20261217/'
R = json.load(open(H / 'REPRODUCTION.json', encoding='utf-8')); C = json.load(open(H / 'CONTROL_OCTOBER.json', encoding='utf-8')); S = json.load(open(H / 'TABLE_S9_DESIGN.json', encoding='utf-8'))
base = dict(provenance_class='computed_here', computing_script=rel + 'ir_compare.py (with ir_*.py)', source='', verified_at_source='n/a', traced='yes', description_checked='yes', date_computed='2026-12-17', outline_location='companion SI (independent reproduction of Tables 1-4 and S3-S8)')
cond = 'independent code from raw fleet tables and stored fit parameters; accepted view of the revised companion and SI after the open-evening rerun'
rows = []
for k, v in R['counts'].items():
    rows.append(dict(base, id=f'oe_ir_new_values_{k}', value=str(v), units='values', definition=f'Number of revised evolving-price printed values whose independent reproduction is classed {k}', operating_condition=cond, output_file=rel + 'REPRODUCTION.json', note=f"Of {R['n_values']} values; no value disagreed. yes_within_mc: printed last digit depends on the project's posterior draw sequence."))
for k, v in C['counts'].items():
    rows.append(dict(base, id=f'oe_ir_october_control_{k}', value=str(v), units='values', definition=f'Known-answer control: number of October printed evolving values reproduced by the same independent code, class {k}', operating_condition='same code on the October evolving runs and fits against the October backup documents', output_file=rel + 'CONTROL_OCTOBER.json', note=f"Of {C['n_values']} values; no value disagreed."))
rows.append(dict(base, id='oe_ir_table_s9_design_column_correct', value=str(S['verdict']['printed_column_correct_for_all_20_rows']), units='boolean', definition='Whether the Simulator design column of SI Table S9 is correct for all 20 rows (static and evolving)', operating_condition=cond, output_file=rel + 'TABLE_S9_DESIGN.json', note='Depth slope, efficiency and spread use the three locations with three environments; the score file field locations=6 counts single-environment pairs.'))
json.dump(rows, open(H / 'registry_rows.json', 'w', encoding='utf-8'), indent=1); print(len(rows), [(r['id'], r['value']) for r in rows])
