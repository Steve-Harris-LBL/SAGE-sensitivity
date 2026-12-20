# Builds registry rows for the step 3 run on the evolving half of the open-evening refit (analysis/step3_evolving.py --run,
# 2026-12-16 23:43 to 2026-12-17 02:03 on STEVE_ASUS). Values are read from the run's own output files, never typed.
# Definitions of the October rows are copied from the registry so the two vintages are described in the same words.
import csv, glob, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
CODES = PKG.parent.parent
REL = 'SAGE sensitivity/gp_6100_open_evening_20261215'
S3 = PKG / 'analysis' / 'step3'
WRAP = f'{REL}/analysis/step3_evolving.py'
COND = ('STEVE_ASUS; PLAN step 3 on the evolving half of the open-evening rerun (dispatch_window_end 24): analysis/step3_evolving.py --run, '
        'which runs the October scripts unchanged ({script}, hash-checked) against the newest strict archive of analysis/fit_open_evening; '
        'seven workers for checks 1 and 2, three for check 3, OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1 set in the launching shell (fix A after the '
        'failed control, relay FROM-FAST-892); control analysis/STEP3_CONTROL.json passed 2026-12-16 23:42:44')
WRITER = 'Written by Sensitivity 17 on STEVE_ASUS.'

old = {}
for f in [CODES / 'numbers_registry.csv'] + [Path(p) for p in glob.glob(str(CODES / '_registry_pending' / '*.csv'))]:
    with open(f, encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh):
            old.setdefault(r['id'], r)

def oct_def(oid, frm, to):
    d = old[oid]['definition']
    assert frm in d, (oid, frm)
    return d.replace(frm, to)

def row(i, v, units, defn, script, out, date, note):
    return {'id': i, 'value': v, 'units': units, 'definition': defn, 'operating_condition': COND.format(script=script),
            'outline_location': 'sensitivity companion: robustness of the evolving-price results to the open evening (PLAN step 3), if the pen admits it',
            'provenance_class': 'computed_here', 'computing_script': WRAP, 'output_file': f'{REL}/analysis/step3/{out}', 'source': '',
            'verified_at_source': 'n/a', 'traced': 'yes', 'description_checked': 'yes', 'date_computed': date, 'note': note + ' ' + WRITER}

rows = []
RESP = {'rmst': 'rmst', 'logR': 'logR'}
red = json.loads((S3 / 'reduced_inputs' / 'SUMMARY_reduced_inputs.json').read_text(encoding='utf-8'))
for key, c in red['curves'].items():
    _, resp, k = key.split('_')
    by = {str(x['n']): round(x['rmse_over_sd'], 4) for x in c['by_n']}
    sn = c['smallest_n_meeting_criteria']
    rows.append(row(f'oe_step3_cost_inputs_evolving_{resp}_{k}_smallest_n_20261217', 'none' if sn is None else str(sn), 'training rows (grid 100 to 600)',
                    oct_def(f'gp6100_cost_inputs_static_{resp}_{k}_smallest_n_20261005', 'static scenario', 'evolving-price scenario, open evening'),
                    'reduced_inputs_runner.py', 'reduced_inputs/SUMMARY_reduced_inputs.json', red['written'][:10],
                    f'Inputs {c["inputs"]}. Holdout RMSE over SD by n: {json.dumps(by)}. October value (21:00 window): {old.get(f"gp6100_cost_inputs_evolving_{resp}_{k}_smallest_n_20261005", {}).get("value", "not registered")}.'))
    rows.append(row(f'oe_step3_cost_inputs_evolving_{resp}_{k}_rmse_600_20261217', repr(c['rmse_over_sd_at_600']), 'RMSE/SD',
                    oct_def(f'gp6100_cost_inputs_static_{resp}_{k}_rmse_600_20261005', 'static scenario', 'evolving-price scenario, open evening'),
                    'reduced_inputs_runner.py', 'reduced_inputs/SUMMARY_reduced_inputs.json', red['written'][:10],
                    f'October value (21:00 window): {old.get(f"gp6100_cost_inputs_evolving_{resp}_{k}_rmse_600_20261005", {}).get("value", "not registered")}.'))

rep = json.loads((S3 / 'item1_repeated_designs' / 'SUMMARY_repeated_designs.json').read_text(encoding='utf-8'))
for key, c in rep['curves'].items():
    _, resp, k = key.split('_')
    sbd = c['smallest_n_by_design']
    val = '/'.join('none' if sbd[d] is None else str(sbd[d]) for d in ('1', '2', '3'))
    agree = len({sbd[d] for d in sbd}) == 1
    by = {d: {str(x['n']): round(x['rmse_over_sd'], 4) for x in v['by_n']} for d, v in c['designs'].items()}
    rows.append(row(f'oe_step3_repeated_designs_evolving_{resp}_{k}_smallest_n_20261217', val, 'training rows (grid 100 to 500), permutations 1/2/3',
                    oct_def(f'gp6100_repeated_designs_static_{resp}_{k}_smallest_n_20261006', 'static scenario', 'evolving-price scenario, open evening'),
                    'item1_repeated_designs.py', 'item1_repeated_designs/SUMMARY_repeated_designs.json', rep['written'][:10],
                    f'First study\'s Sobol order (design 0): {sbd["0"]}. Agreement across the four designs: {agree}. Holdout RMSE over SD by permutation and n: {json.dumps(by)}. '
                    f'October value (21:00 window): {old.get(f"gp6100_repeated_designs_evolving_{resp}_{k}_smallest_n_20261006", {}).get("value", "not registered")}.'))
    rng = c['rmse_over_sd_range_across_designs']
    r500 = rng['500']
    rows.append(row(f'oe_step3_repeated_designs_evolving_{resp}_{k}_rmse_range_500_20261217', repr(r500['range']), 'RMSE/SD',
                    oct_def(f'gp6100_repeated_designs_static_{resp}_{k}_rmse_range_500_20261006', 'static scenario', 'evolving-price scenario, open evening'),
                    'item1_repeated_designs.py', 'item1_repeated_designs/SUMMARY_repeated_designs.json', rep['written'][:10],
                    f'Min {r500["min"]:.4f}, max {r500["max"]:.4f} over {r500["designs"]} designs. '
                    f'Range by n: {json.dumps({n: (None if v is None else round(v["range"], 4)) for n, v in rng.items()})}. '
                    f'October value (21:00 window): {old.get(f"gp6100_repeated_designs_evolving_{resp}_{k}_rmse_range_500_20261006", {}).get("value", "not registered")}.'))

it3 = json.loads((S3 / 'item3_optimizer' / 'ITEM3_RESULT.json').read_text(encoding='utf-8'))
for c in it3['continuations']:
    tag = f'{c["arm"]}_{c["resp"]}_attempt{c["attempt"]}'
    oid = f'gp6100_refit_continuation_rise_{tag}_20261005'
    rows.append(row(f'oe_step3_continuation_rise_{tag}_20261217', repr(c['rise']), 'log-likelihood units',
                    oct_def(oid, 'strict refit', 'open-evening strict refit') if oid in old else f'Rise of the log-likelihood when the open-evening strict refit\'s {c["arm"]} {c["resp"]} final-model start {c["attempt"]} is continued from its saved end point',
                    'item3_optimizer_continuation.py', 'item3_optimizer/ITEM3_RESULT.json', it3['written'][:10],
                    f'Kind {c["kind"]}; saved nit {c["saved_nit"]} ({c["saved_message"]}); further iterations {c["nit"]}, cap {c["cap"]} reached: {c["hit_cap"]}; stop message {c["message"]}; '
                    f'projected gradient max abs {c["saved_projected_gradient_max_abs"]:.4g} before, {c["projected_gradient_max_abs_after"]:.4g} after; at a bound after: {c["at_bound_after"]}; '
                    f'loglik {c["saved_loglik"]!r} to {c["loglik_after"]!r}; {c["seconds"]} s. October value (21:00 window): {old.get(oid, {}).get("value", "not registered")}.'))
for p, d in it3['predictions'].items():
    oid = f'gp6100_refit_continuation_prediction_{p.replace("-", "_")}_20261005'
    extra = {k: v for k, v in d.items() if k != 'held'}
    rows.append(row(f'oe_step3_continuation_prediction_{p.replace("-", "_")}_20261217', 'held' if d['held'] else 'failed', 'held or failed',
                    old[oid]['definition'] + ' (open-evening rerun, evolving half)', 'item3_optimizer_continuation.py', 'item3_optimizer/ITEM3_RESULT.json',
                    it3['written'][:10], f'{json.dumps(extra)} October outcome (21:00 window, both halves): {old.get(oid, {}).get("value", "not registered")}.'))

(HERE / 'step3_run_registry_rows_20261217.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
print(len(rows), 'rows')
for r in rows:
    print(r['id'], r['value'])
