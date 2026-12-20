# -*- coding: utf-8 -*-
"""Scores the open-evening rerun with the companion's original scoring code. Sensitivity 16, DELL-17, 2026-12-14, written before any
fleet of the rerun existed.

  --control   the same wrappers on the STORED evolving fleets (limit 21:00); every value must equal the stored scores. Writes
              CONTROL_SCORE.json.
  --score     the new fleets. Refuses unless --control passed, and scores only the parts whose runs (and fits) are complete.
              Writes SCORE_OPEN_EVENING.json with the predictions of PLAN.md.

Parts: pairs       evolving minus static at the 600 matched training settings (static fleets as stored)
       validation  score_validation.py unchanged, evolving only, strict refit and registered-rule refit
       shape       score_screen_v2.py unchanged, evolving jobs read from this package, static jobs as stored
       collapse    fleet simplification at the four settings

From Codes: _env/gpcam_env/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/score_open_evening.py" --control
"""
import argparse, copy, hashlib, json, math, platform, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
A = Path(__file__).resolve().parent; P = A.parent; S = P.parent; G = S / 'gp_6100_total_loss_20260929'; V2 = S / '_ops' / 'calendar_shape_20261003' / 'v2'
LANE = G / 'asus_lane_sage27'; VAL = G / 'validation_20261003'; STORED_SCORE = VAL / 'VALIDATION_SCORE_20261005_155255.json'
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
js = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
LIMIT = {'control': 21, 'score': 24}


def differences(a, b, tol=1e-7, path='') -> list:
    """Paths at which two nested results differ (numbers beyond a relative tolerance)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return ([f'{path}: keys {sorted(set(a) ^ set(b))}'] if set(a) != set(b) else []) + [x for k in a if k in b for x in differences(a[k], b[k], tol, f'{path}/{k}')]
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return [f'{path}: length {len(a)} and {len(b)}'] if len(a) != len(b) else [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, tol, f'{path}[{i}]')]
    if isinstance(a, bool) or isinstance(b, bool) or not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return [] if a == b else [f'{path}: {a!r} and {b!r}']
    return [] if a == b or (math.isnan(a) and math.isnan(b)) or abs(a - b) <= tol * max(1.0, abs(a), abs(b)) else [f'{path}: {a!r} and {b!r}']


# ---------------------------------------------------------------- pairs
RESP = {'rmst_years': 'average service within 25 years', 'sd_life_years': 'SD of service among modules', 'p05_life_years': 'fifth percentile of service', 'mean_revenue_usd': 'mean revenue',
        'revenue_per_service_year_usd': 'revenue per year of service', 'frac_operating_at_horizon': 'share operating at 25 years'}


def pairs(mode: str) -> dict:
    d = js(G / 'DESIGN.json'); pts = [p for p in d['points'] if p['role'] == 'tr' and p['index'] < 600]; assert len(pts) == 600
    new = G / 'runs_evolving' if mode == 'control' else P / 'runs_evolving'; T = {'static': [], 'evolving': [], 'evolving_with_limit': []}; hours = []
    for p in pts:
        st, ev, old = js(G / 'runs_static' / f"summary_static_{p['name']}.json"), js(new / f"summary_evolving_{p['name']}.json"), js(G / 'runs_evolving' / f"summary_evolving_{p['name']}.json")
        assert ev['coordinates'] == st['coordinates'] == old['coordinates'] and ev['overrides'].get('dispatch_window_end', 21) == LIMIT[mode] and ev['status'] == 'OK', p['name']
        for k, s in (('static', st), ('evolving', ev), ('evolving_with_limit', old)): T[k].append([float(s['responses'][r]) for r in RESP])
        hours.append(int(ev['coordinates']['num_discharge_hours']))
    T = {k: np.array(v) for k, v in T.items()}; hours = np.array(hours); out = {'settings': 600, 'responses': {}}
    for j, (r, name) in enumerate(RESP.items()):
        s, e, o = (T[k][:, j] for k in ('static', 'evolving', 'evolving_with_limit')); q = lambda v: {'mean': float(v.mean()), 'p05': float(np.quantile(v, .05)), 'p95': float(np.quantile(v, .95)), 'share_positive': float((v > 0).mean()), 'share_negative': float((v < 0).mean())}
        out['responses'][r] = {'name': name, 'static_mean': float(s.mean()), 'evolving_mean': float(e.mean()), 'evolving_minus_static': q(e - s), 'midnight_minus_2100': q(e - o), 'relative_change_of_mean_midnight_over_2100': float(e.mean() / o.mean() - 1),
                               'evolving_minus_static_by_duration': {str(h): float((e - s)[hours == h].mean()) for h in (2, 3, 4)}, 'midnight_minus_2100_by_duration': {str(h): float((e - o)[hours == h].mean()) for h in (2, 3, 4)}}
    return out


# ---------------------------------------------------------------- validation
def validation(mode: str) -> dict:
    sys.path.insert(0, str(P / 'frozen' / 'SAGE' / 'SAGE SENSITIVITY' / G.name))
    import gp_campaign_6100 as camp
    box = A / 'root' / 'SAGE' / 'SAGE SENSITIVITY' / G.name / 'BOX_6100_RULED.json'; assert sha(box) == '1dc51481b35a5b1b2e83366995e50eb5aac1ff66028a7812624baef0b54caab1'
    camp.CODES = A / 'root'                      # only for the design box, whose stored path points to the folder's old place
    sys.path.insert(0, str(VAL))
    import score_validation as sv
    old = js(STORED_SCORE); sv.ARMS = ('evolving',)
    design = js(VAL / 'VALIDATION_DESIGN.json'); supp = [r for p in sorted(VAL.glob('VALIDATION_SUPPLEMENT_*.json')) for r in js(p)['runs']]
    design['runs'] = [r for r in design['runs'] if r['arm'] == 'evolving']; supp = [r for r in supp if r['arm'] == 'evolving']
    if mode == 'control':
        sv.HERE, sv.CAMPAIGN, names = VAL, G, old['emulators']; primary = old['primary_emulator (the strict refit)']; blocks = old['blocks']
    else:
        H = A / 'fit_open_evening'; sv.HERE, sv.CAMPAIGN = P / 'validation', H
        strict, reg = (sorted(p.name for p in (H / 'fits').glob(f'first_block_{t}_*') if (p / 'SUMMARY.json').exists()) for t in ('refit_tight', 'registered_rule'))
        if not strict or not reg: return {'not_scored': 'the refits are not complete'}
        names, primary, blocks = [reg[-1], strict[-1]], strict[-1], old['blocks']
        for r in design['runs']:
            if r['block'] == 'R':                # the stored run to reproduce is the new campaign's
                src = P / 'runs_evolving' / f"fleet_{r['stored_run']}.csv"
                if not src.exists(): return {'not_scored': 'campaign fleets missing'}
                (H / 'runs_evolving' / src.name).write_bytes(src.read_bytes()); r['stored_fleet_table_sha256'] = sha(src)
    rec = sv.Records({r['name']: r for r in design['runs'] + supp}, design['coordinate_order'])
    absent = [r['name'] for r in design['runs'] + supp if r['block'] in blocks and r['block'] != 'G' and not rec.exists(r['name'])]
    if absent: return {'not_scored': f'{len(absent)} direct-check fleets are missing'}
    emus = [sv.Emulator(n) for n in names]; known = sv.emulator_control(emus); assert known['passes'], known['largest_difference']
    res = json.loads(json.dumps({'emulator_known_answer_control': known['largest_difference'], 'primary_emulator': primary, 'blocks': blocks, **sv.score(design, supp, blocks, emus, rec, primary)}, default=str))
    res['predictions']['note'] = 'P-VAL-5 compares with values tabulated for the fleets that stopped at 21:00'
    if mode == 'control':
        ev = lambda rows: [x for x in rows if x.get('arm') == 'evolving']; F, f = old['V4_finite_differences'], res['V4_finite_differences']; a, b = 'pairs_block_A (new locations)', 'pairs_block_D_edge (at training settings; kept apart)'
        chk = {'reproduction': (res['V1_reproduction']['reruns'], [x for x in old['V1_reproduction']['reruns'] if x['run'].startswith('evolving')]), 'sweeps': (res['V2_sweeps']['sweeps'], ev(old['V2_sweeps']['sweeps'])),
               'plateau': (res['V3_plateau']['pairs'], ev(old['V3_plateau']['pairs'])), 'pairs_A': (f[a], ev(F[a])), 'pairs_D': (f[b], ev(F[b])), 'by_input': (f['by_input'], ev(F['by_input'])), 'rankings': (f['rankings']['evolving'], F['rankings']['evolving']),
               'primary': (f['primary_comparisons']['readings'], [x for x in F['primary_comparisons']['readings'] if x[0] == 'evolving']), 'steps': (res['V4b_step_pairs'], ev(old['V4b_step_pairs'])),
               'environment': (res['V5_environment_variance']['by_class'], ev(old['V5_environment_variance']['by_class'])), 'across': (res['V6_pairs_across_environments'], ev(old['V6_pairs_across_environments']))}
        return {k: {'differences': len(x := differences(n, o, 1e-6)), 'first': x[:3], 'items': len(n)} for k, (n, o) in chk.items()}
    return res


# ---------------------------------------------------------------- calendar shape
def shape(mode: str) -> dict:
    sys.path.insert(0, str(V2))
    import score_screen_v2 as s2
    s2.CAMPAIGN_PY = G / 'gp_campaign_6100.py'
    if mode == 'control':
        new = json.loads(json.dumps(s2.score(V2 / 'DESIGN_V2.json', [V2]), default=str)); old = js(V2 / 'SCREEN_SCORE_20261005.json')
        for x in (new, old):
            for k in ('written', 'machine'): x.pop(k)
            for r in x['runs'].values(): r.pop('directory', None)
        d = differences(new, old, 1e-9); return {'all': {'differences': len(d), 'first': d[:3], 'items': len(new['comparisons'])}}
    d = js(V2 / 'DESIGN_V2.json')
    for j in d['jobs']:
        if j['arm'] == 'evolving': j['overrides'] = {**j['overrides'], 'dispatch_window_end': 24}; j['result_directory'] = str(P / 'shape' / 'runs_evolving')
        else: j['result_directory'] = str(V2 / j['result_directory'])
    f = A / 'SHAPE_DESIGN_OPEN_EVENING.json'; f.write_text(json.dumps(d, indent=1), encoding='utf-8')
    try: return json.loads(json.dumps(s2.score(f, [V2], require_freeze=False), default=str))
    except s2.Unattempted as e: return {'not_scored': str(e)}


# ---------------------------------------------------------------- fleet simplification
SETTINGS = ('reference', 'cool_short_low_scales', 'warm_long_high_scales', 'mixed')
KEYS = ('rmst_years', 'p05_life_years', 'sd_life_years', 'frac_operating_at_horizon', 'mean_revenue_usd', 'revenue_per_service_year_usd')


def collapse(mode: str) -> dict:
    out = {}
    for st in SETTINGS:
        d = P / 'collapse' / st / 'runs_evolving' if mode == 'score' else (LANE / 'cost_accuracy_20261005' / 'runs_evolving' if st == 'reference' else LANE / 'checks_20261005_2300' / 'item2_fleets' / st / 'runs_evolving')
        if not all((d / f'summary_{r}_evolving.json').exists() for r in ('ref100', 'collapse100', 'collapse1')): return {'not_scored': f'{st} incomplete'}
        s = {r: js(d / f'summary_{r}_evolving.json') for r in ('ref100', 'collapse100', 'collapse1')}; assert all(x['overrides'].get('dispatch_window_end', 21) == LIMIT[mode] for x in s.values())
        q = {r: x['responses'] for r, x in s.items()}; screen = (P / 'shape' / 'runs_evolving' if mode == 'score' else V2 / 'runs_evolving') / f'fleet_cal_{st}_evolving_source_shape.csv'
        out[st] = {'runs': {r: {**{k: q[r][k] for k in KEYS}, 'seconds': s[r]['seconds']} for r in s}, 'ref100_equals_the_shape_test_fleet': screen.exists() and sha(screen) == sha(d / 'fleet_ref100_evolving.csv'),
                   'service_change_years': q['collapse1']['rmst_years'] - q['ref100']['rmst_years'], 'revenue_change_relative': q['collapse1']['mean_revenue_usd'] / q['ref100']['mean_revenue_usd'] - 1, 'time_ratio': s['ref100']['seconds'] / s['collapse1']['seconds']}
    if mode == 'control':
        c1, c2 = js(LANE / 'cost_accuracy_20261005' / 'CANDIDATE1_RESULT.json')['runs']['evolving'], js(LANE / 'checks_20261005_2300' / 'item2_fleets' / 'ITEM2_SCORED.json')['settings']
        old = {'reference': [c1['rmst_change_collapse1_minus_ref100_years'], c1['revenue_change_collapse1_minus_ref100_relative'], c1['time_ratio_ref100_over_collapse1'], c1['ref100_table_identical_to_dell_reference']]}
        for st in SETTINGS[1:]:
            e = c2[st]['arms']['evolving']; old[st] = [e['change_collapse1_minus_ref100']['rmst_years'], e['runs']['collapse1']['mean_revenue_usd'] / e['runs']['ref100']['mean_revenue_usd'] - 1, e['time_ratio_ref100_over_collapse1'], e['ref100_identical_to_dell_screen_table']]
        d = differences({k: [v['service_change_years'], v['revenue_change_relative'], v['time_ratio'], v['ref100_equals_the_shape_test_fleet']] for k, v in out.items()}, old, 1e-12); return {'all': {'differences': len(d), 'first': d[:3], 'items': 4}}
    return out


# ---------------------------------------------------------------- predictions of PLAN.md
def predictions(r: dict) -> dict:
    jobs = js(P / 'JOBS.json'); all_jobs = jobs['jobs']; done = [j for j in all_jobs if (P / j['out'] / f"summary_{j['run_name']}.json").exists()]; failed = sorted(str(p.relative_to(P)) for p in P.rglob('FAILED_*.json') if 'frozen' not in p.parts)
    share = []
    for j in done:
        di = np.load(P / j['out'] / f"schedule_{j['run_name']}.npz")['discharge_start'].astype(int); share.append(float((di + int(j['overrides'].get('num_discharge_hours', 4)) > 21).mean()))
    ctl = {c['run_name']: (P / 'control' / f"fleet_{c['run_name']}.csv").exists() and sha(P / 'control' / f"fleet_{c['run_name']}.csv") == c['stored_fleet_sha256'] for c in jobs['controls']}
    o = {'P-OE-1': {'finished': len(done), 'of': len(all_jobs), 'failed': failed, 'held': len(done) == len(all_jobs) and not failed}, 'P-OE-2': {'controls': ctl, 'held': all(ctl.values())},
         'P-OE-8': {'smallest': min(share, default=None), 'largest': max(share, default=None), 'held': bool(share) and len(done) == len(all_jobs) and min(share) >= .6 and max(share) <= .9}}
    if 'responses' in r.get('pairs', {}):
        q = r['pairs']['responses']; rv, sv_ = q['mean_revenue_usd'], q['rmst_years']; up, d1, d2, ds = rv['relative_change_of_mean_midnight_over_2100'], rv['evolving_minus_static']['mean'], -sv_['midnight_minus_2100']['mean'], sv_['evolving_minus_static']['mean']
        o['P-OE-3'] = {'relative_rise_of_mean_revenue': up, 'evolving_minus_static_usd': d1, 'held': .15 <= up <= .30 and 435e3 <= d1 <= 560e3}; o['P-OE-4'] = {'fall_of_mean_service_years': d2, 'evolving_minus_static_years': ds, 'held': .1 <= d2 <= .6 and .08 <= ds <= .58}
    fits = sorted((A / 'fit_open_evening' / 'fits').glob('first_block_refit_tight_*/SUMMARY.json'))
    if fits:
        n, w = js(fits[-1]), js(G / 'fits' / 'first_block_refit_tight_20261003_171442' / 'SUMMARY.json'); rk = sorted(n['ranks']['evolving_rmst'], key=lambda x: x[2]); h = n['fits']['evolving_rmst_final']['held']
        dur = [next(x[1] for x in s['ranks']['evolving_rmst'] if x[0] == 'num_discharge_hours') for s in (n, w)]
        o['P-OE-5'] = {'order': [x[0] for x in rk], 'held': [x[0] for x in rk[:4]] == ['calendar_loss_scale', 'container_baseline', 'cycle_exponent', 'cycle_anchor_ratio']}
        o['P-OE-6'] = {'rmse_over_sd': h['rmse_over_sd'], 'coverage': h['picp95_predictive'], 'held': h['rmse_over_sd'] < .15 and .85 <= h['picp95_predictive'] <= .99}; o['P-OE-7'] = {'duration_effect_years': dur[0], 'with_the_limit': dur[1], 'held': dur[0] > dur[1]}
    return o


PARTS = {'pairs': pairs, 'validation': validation, 'shape': shape, 'collapse': collapse}


def main() -> int:
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True); g.add_argument('--control', action='store_true'); g.add_argument('--score', action='store_true'); ap.add_argument('--parts', default=','.join(PARTS)); a = ap.parse_args()
    head = {'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'machine': platform.node(), 'scorer_sha256': sha(__file__)}; out = {}
    if a.control:
        for k in a.parts.split(','):
            t = time.time()
            if k == 'pairs':                       # known answers: the values printed in the companion
                q = pairs('control')['responses']; got = [round(q['rmst_years']['static_mean'], 1), round(q['rmst_years']['evolving_mean'], 1), round(q['rmst_years']['evolving_minus_static']['mean'], 3), round(q['rmst_years']['evolving_minus_static']['p05'], 4), round(q['rmst_years']['evolving_minus_static']['p95'], 2), round(q['mean_revenue_usd']['evolving_minus_static']['mean'], -3)]
                d = differences(got, [16.8, 17.5, 0.680, -0.0899, 2.13, 313000.0], 1e-12); out[k] = {'all': {'differences': len(d), 'first': d, 'items': 6}}
            else: out[k] = PARTS[k]('control')
            print(k, round(time.time() - t), 's', json.dumps(out[k])[:1500], flush=True)
        res = {**head, 'parts': out, 'passes': set(out) == set(PARTS) and all(v['differences'] == 0 and v['items'] > 0 for p in out.values() for v in p.values())}
        (A / 'CONTROL_SCORE.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print('passes', res['passes']); return 0 if res['passes'] else 4
    c = A / 'CONTROL_SCORE.json'
    if not (c.exists() and js(c)['passes'] and js(c)['scorer_sha256'] == head['scorer_sha256']): raise SystemExit('REFUSING: run --control with this version of the script first; it must pass')
    for k in a.parts.split(','):
        try: out[k] = PARTS[k]('score')
        except FileNotFoundError as e: out[k] = {'not_scored': f'missing {Path(e.filename).name}'}
        print(k, 'not scored: ' + out[k]['not_scored'] if 'not_scored' in out[k] else 'scored', flush=True)
    res = {**head, **out, 'predictions': predictions(out)}; res['complete'] = all('not_scored' not in v for v in out.values()) and set(out) == set(PARTS) and len(res['predictions']) == 8
    (A / ('SCORE_OPEN_EVENING.json' if res['complete'] else 'SCORE_PARTIAL.json')).write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps({k: v['held'] for k, v in sorted(res['predictions'].items())}), 'complete', res['complete']); return 0


if __name__ == '__main__':
    sys.exit(main())
