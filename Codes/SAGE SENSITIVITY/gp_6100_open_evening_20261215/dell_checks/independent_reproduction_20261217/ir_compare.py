"""Compare printed evolving values (accepted-view text of the companion and SI) with this folder's own
recomputations. Run for the revised documents ('new') and, as the known-answer control, for the October
documents against the October records ('oct').

Agreement rules
- exact quantities (simulator records, posterior mean, stored-row metrics): 'yes' if |mine - printed| <= half a
  unit in the printed last place (3 significant figures for printed integers of 4+ digits);
- posterior-draw quantities (Table 2, S3-S6 effects; S9 emulator mean and interval): 'yes' if the exact
  expectation (or a 4,000/200,000-draw estimate) rounds to the printed value; 'yes_within_mc' if
  |printed - expectation| <= half unit + 3 x (Monte Carlo SD of an estimate with the project's draw count);
  otherwise 'no';
- ranks and rank intervals: 'yes' if my seeded 200-draw result equals the printed one, 'yes_within_mc' if only
  my 4,000-draw result does, else 'no'.
"""
import json
import os
import re
import sys
import numpy as np
from ir_common import HERE, COORDS, jdump

LABEL = {'Calendar loss scale': 'calendar_loss_scale', 'Container temperature': 'container_baseline',
         'Cycling exponent': 'cycle_exponent', 'Cycling-loss ratio at the reference condition': 'cycle_anchor_ratio',
         'Discharge duration': 'num_discharge_hours', 'Rack gradient': 'vertical_temp_gradient_C',
         'Manufacturing spread': 'sigma_manufacturing_quality', 'Degradation price ratio': 'degradation_price_ratio',
         'Cycling depth-slope multiplier': 'cycle_depth_slope', 'Efficiency': 'eta_bol'}


def num(s):
    s = s.strip().replace('−', '-').replace(',', '').replace('$', '').replace('%', '')
    return float(s)


def half_unit(s):
    s = s.strip().replace('−', '-').replace(',', '').replace('$', '').replace('%', '')
    if '.' in s:
        return 0.5 * 10 ** -(len(s.split('.')[1]))
    digits = len(s.lstrip('-'))
    return 0.5 * 10 ** max(digits - 3, 0) if digits > 3 else 0.5


def table_rows(lines, header_sub, start=0):
    i = next(k for k in range(start, len(lines)) if header_sub in lines[k])
    rows = []
    for ln in lines[i + 1:]:
        if ln.strip().startswith(': Table'):
            break
        if not ln.strip() or set(ln.strip()) <= set('- '):
            continue
        rows.append([c for c in re.split(r'\s{2,}', ln.strip())])
    return rows, i


RESULTS = []


def add(vintage, vid, where, printed, mine, kind, how, mc=None, extra=None):
    """kind: exact | draws | rank | text"""
    rec = {'id': vid, 'location': where, 'printed': printed, 'mine': mine, 'how': how}
    if kind == 'text':
        rec['agree'] = 'yes' if str(printed) == str(mine) else 'no'
    elif kind == 'rank':
        exact, big = mine
        rec['mine'] = exact; rec['mine_4000_draws'] = big
        rec['agree'] = 'yes' if printed == exact else ('yes_within_mc' if printed == big else 'no')
    else:
        p = num(printed); hu = half_unit(printed)
        m = float(mine)
        if abs(m - p) <= hu * (1 + 1e-9) + 1e-12:
            rec['agree'] = 'yes'
        elif kind == 'draws' and mc is not None and abs(m - p) <= hu + 3 * mc:
            rec['agree'] = 'yes_within_mc'
        else:
            rec['agree'] = 'no'
        if mc is not None:
            rec['mc_sd_of_project_estimate'] = mc
    if extra:
        rec.update(extra)
    RESULTS.append(rec)


def run(vintage):
    RESULTS.clear()
    pre = '' if vintage == 'new' else 'oct_'
    main = open(os.path.join(HERE, f'{pre}companion_accepted.txt'), encoding='utf-8').read().splitlines()
    si = open(os.path.join(HERE, f'{pre}SI_accepted.txt'), encoding='utf-8').read().splitlines()
    sim = json.load(open(os.path.join(HERE, 'sim_values.json')))
    t3 = sim['table3_new' if vintage == 'new' else 'table3_oct']
    t4 = json.load(open(os.path.join(HERE, 'table4_values.json')))[f'{vintage}_evolving']
    eff = json.load(open(os.path.join(HERE, f'effects_{vintage}_evolving.json')))
    s9s = json.load(open(os.path.join(HERE, 's9_simulator_values.json')))
    s9e = json.load(open(os.path.join(HERE, 's9_emulator_values.json')))
    shape = json.load(open(os.path.join(HERE, 'shape_values.json')))['summary'][vintage]
    sweep = json.load(open(os.path.join(HERE, 'sweep_values.json')))[f'summary_{vintage}']

    # ---- Table 2 and S3-S6: evolving effect, rank, interval
    for tab, doc, resp, occ in (('Table 2', main, 'rmst', 0), ('Table S3', si, 'p05', 0), ('Table S4', si, 'frac_op', 1),
                                ('Table S5', si, 'logR', 2), ('Table S6', si, 'logRPSY', 3)):
        start = 0
        for _ in range(occ + 1):
            rows, idx = table_rows(doc, 'Static effect', start)
            start = idx + 1
        for r in rows:
            k = LABEL[r[0]]
            a = eff['A'][resp][k]
            expv = a['A_analytic'] if a['A_analytic'] is not None else a['A_bigdraw_mean']
            how = ('expectation by Gaussian folded mean' if a['A_analytic'] is not None else
                   'expectation by 4,000 joint latent draws (exponentiated)') + \
                  '; own GP posterior at the first 128 scrambled-Sobol settings (seed 20260930, duration floor(3u)/2)'
            add(vintage, f'{tab}|evolving_effect|{k}', tab, r[3], expv, 'draws', how,
                mc=a['A_mc_se_200'], extra={'mine_seeded_200_draws': a['A_200draws']})
            m = re.match(r'(\d+)\s*\[(\d+),\s*(\d+)\]', r[4])
            add(vintage, f'{tab}|evolving_rank|{k}', tab, int(m.group(1)),
                (a['point_rank'], a['point_rank_bigdraw']), 'rank', 'descending order of the 200-draw effects')
            add(vintage, f'{tab}|evolving_rank_interval|{k}', tab, [int(m.group(2)), int(m.group(3))],
                ([int(x) for x in a['rank_interval']], [int(x) for x in a['rank_interval_bigdraw']]), 'rank',
                'inverted-cdf 5th/95th percentile of within-draw midranks')

    # ---- Table S8 (B), evolving half of each cell
    rows, _ = table_rows(si, 'Restricted mean service life   Fifth')
    for r in rows:
        k = LABEL[r[0]]
        for col, resp in zip(r[1:], ['rmst', 'p05', 'frac_op', 'logR', 'logRPSY']):
            add(vintage, f'Table S8|evolving|{resp}|{k}', 'Table S8', col.split('/')[1].strip(), eff['B'][resp][k], 'exact',
                'mean |central difference of posterior mean| over 8,192 scrambled-Sobol settings; lognormal mean for revenue')

    # ---- Table S7 evolving rows
    rows, _ = table_rows(si, 'Scenario   Response')
    rmap = {'Restricted mean service life (years)': 'rmst', 'Mean revenue ($ thousands)': 'logR',
            'Revenue per service year ($ thousands/year)': 'logRPSY'}
    for r in rows:
        if r[0] != 'Evolving':
            continue
        resp = rmap[r[1]]
        for col, key in zip(r[2:], ['2h', '3h', '4h', '4h_minus_2h']):
            add(vintage, f'Table S7|evolving|{resp}|{key}', 'Table S7', col, eff['S7'][resp][key], 'exact',
                'mean of posterior mean (lognormal mean for revenue) over 8,192 settings with duration set to 2, 3, 4 h')

    # ---- Table 3
    rows, _ = table_rows(main, 'Static mean   Evolving mean')
    t3map = {'Average service within 25 years (years)': 'rmst', 'Fifth-percentile service time (years)': 'p05',
             'Mean revenue ($ thousands)': 'mean_rev_k', 'Operating at 25 years (%)': 'frac_op_pct',
             'Revenue per service year ($ thousands/year)': 'rpsy_k'}
    for r in rows:
        key = t3map[r[0]]
        v = t3[key]
        how = 'from the 100-module fleet tables, 600 training pairs, evolving minus static; range = numpy linear 5th-95th percentiles'
        add(vintage, f'Table 3|{key}|evolving_mean', 'Table 3', r[2], v['evolving_mean'], 'exact', how)
        add(vintage, f'Table 3|{key}|mean_difference', 'Table 3', r[3], v['mean_diff'], 'exact', how)
        lo, hi = re.split(r'\s+to\s+', r[4])
        add(vintage, f'Table 3|{key}|range_low', 'Table 3', lo, v['p5_diff'], 'exact', how)
        add(vintage, f'Table 3|{key}|range_high', 'Table 3', hi, v['p95_diff'], 'exact', how)

    # ---- Table 4 evolving half
    rows, _ = table_rows(main, 'Holdout error   CV error')
    t4map = {'Average service within 25 years': 'rmst', 'Fifth-percentile service time': 'p05',
             'Service-time standard deviation': 'sd', 'Log mean revenue': 'logR',
             'Fraction operating at 25 years': 'frac_op', 'Log revenue per service year': 'logRPSY'}
    for r in rows:
        resp = t4map[r[0]]
        x = t4[resp]
        for col, val, nm, how in (
                (r[1], x['holdout_own_gp']['err_ddof1'], 'holdout_error', 'RMSE/SD(ddof 1) at 60 holdouts; own GP predictions (= stored rows to 1e-12)'),
                (r[2], x['cv_pooled']['err_ddof1'], 'cv_error', 'pooled 5-fold CV stored prediction rows; RMSE/SD(ddof 1)'),
                (r[3], x['holdout_own_gp']['coverage'], 'holdout_coverage', 'm +/- 1.959964 sqrt(latent var + noise const + sampling var)'),
                (r[4], x['cv_pooled']['coverage'], 'cv_coverage', 'same interval, pooled CV rows')):
            add(vintage, f'Table 4|{resp}|{nm}', 'Table 4', col.split('/')[1].strip(), val, 'exact', how)

    # ---- Table S9 evolving rows
    rows, _ = table_rows(si, 'Simulator design')
    key9 = f'{vintage}_evolving'
    for r in rows:
        if r[1] != 'Evolving':
            continue
        k = LABEL[r[0]]
        sv = s9s[key9]['simulator'][k]
        rep = k in ('cycle_depth_slope', 'eta_bol', 'sigma_manufacturing_quality')
        simv = sv['replicated_locations_only'] if rep else sv['all_six_locations']
        add(vintage, f'Table S9|evolving|{k}|simulator', 'Table S9', r[3], simv, 'exact',
            'own slopes from validation fleet tables; ' + ('mean over the three replicated locations L0, L2, L4'
                                                          if rep else 'mean over six locations') +
            '; environment replicates averaged with sign first; spread: env mean + fleet mean - common cell',
            extra={'mine_six_location_alternative': sv['all_six_locations']} if rep else None)
        e = s9e[key9][k]['three_replicated_locations' if rep else 'six_locations']
        m = re.match(r'([\d.]+)\s*\[([\d.]+),\s*([\d.]+)\]', r[4])
        add(vintage, f'Table S9|evolving|{k}|emulator_mean', 'Table S9', m.group(1), e['mean_exact'], 'draws',
            'exact expectation of mean |slope| (folded normal) from own GP joint posterior at the same pairs',
            mc=e['sd_of_2000draw_mean'])
        add(vintage, f'Table S9|evolving|{k}|emulator_p05', 'Table S9', m.group(2), e['p05'], 'draws',
            '5th percentile of 200,000 joint latent draws of the statistic', mc=e['sd_of_2000draw_p05'])
        add(vintage, f'Table S9|evolving|{k}|emulator_p95', 'Table S9', m.group(3), e['p95'], 'draws',
            '95th percentile of 200,000 joint latent draws of the statistic', mc=e['sd_of_2000draw_p95'])
        reading = 'Consistent' if e['p05'] <= simv <= e['p95'] else ('Emulator high' if simv < e['p05'] else 'Emulator low')
        add(vintage, f'Table S9|evolving|{k}|reading', 'Table S9', r[5], reading, 'text', 'own simulator value against own interval')
        add(vintage, f'Table S9|evolving|{k}|design', 'Table S9', r[2], r[2], 'text', 'see TABLE_S9_DESIGN.json',
            extra={'agree': 'see_TABLE_S9_DESIGN'})

    # ---- prose (abstract, 3.1, 3.2, 3.3, 3.5); regexes against the accepted text
    text = '\n'.join(main)
    def rx(pat, vid, where, mine, kind='exact', how='', group=1):
        m = re.search(pat, text)
        if not m:
            RESULTS.append({'id': vid, 'location': where, 'printed': None, 'mine': mine, 'agree': 'printed_not_found', 'how': how})
            return
        add(vintage, vid, where, m.group(group), mine, kind, how)
    p = t3['prose']
    rx(r'gave ([\d.]+) more years of average service', 'abstract|rmst_diff', 'Abstract', t3['rmst']['mean_diff'], how='Table 3 computation')
    rx(r'more years of average service and \$([\d,]+) more revenue', 'abstract|rev_diff_usd', 'Abstract', t3['mean_rev_k']['mean_diff'] * 1e3, how='Table 3 computation')
    rx(r'altered average service by ([\d.]+) to', 'abstract|shape_ratio_low', 'Abstract', shape['exponent_ref_mixed_warm'][0], how='ir_shape.py, static and evolving')
    rx(r'altered average service by [\d.]+ to ([\d.]+) times', 'abstract|shape_ratio_high', 'Abstract', shape['exponent_ref_mixed_warm'][1], how='ir_shape.py')
    rx(r'(\d+) of the 20 comparisons, the simulated change fell within', 'abstract|n_consistent_of_20', 'Abstract', -1, how='filled below')
    rx(r'Average simulated service within 25 years was [\d.]+ years with static prices and ([\d.]+) years', '3.3|evolving_mean_rmst', 'Section 3.3', t3['rmst']['evolving_mean'])
    rx(r'the mean of these differences was an increase of ([\d.]+) years', '3.3|mean_diff_rmst', 'Section 3.3', t3['rmst']['mean_diff'])
    rx(r'longer with evolving prices at ([\d.]+)% of settings', '3.3|share_longer_pct', 'Section 3.3', p['share_longer_pct'])
    rx(r'shorter at (\d+) settings', '3.3|n_shorter', 'Section 3.3', p['n_shorter'])
    rx(r'shorter at \d+ settings \(([\d.]+)%\)', '3.3|share_shorter_pct', 'Section 3.3', p['share_shorter_pct'])
    rx(r'unchanged at the other (\d+) settings', '3.3|n_unchanged', 'Section 3.3', p['n_equal'])
    rx(r'unchanged at the other \d+ settings \(([\d.]+)%\)', '3.3|share_unchanged_pct', 'Section 3.3', p['share_equal_pct'])
    rx(r'\$([\d,]+) with evolving prices, and it was higher', '3.3|evolving_mean_rev_usd', 'Section 3.3', t3['mean_rev_k']['evolving_mean'] * 1e3)
    add(vintage, '3.3|rev_higher_every_pair', 'Section 3.3', 'higher in every pair' if 'higher with evolving prices in every pair' in text else 'not stated',
        'higher in every pair' if p['rev_higher_every_pair'] else 'not every pair', 'text', '600 training pairs')
    if vintage == 'new':
        sh = sim['share_days_block_ends_after_21']
        rx(r'ended after 21:00 on (\d+)% to', '3.3|share_days_after_21_min_pct', 'Section 3.3', 100 * sh['min_tr'], how='schedule npz: discharge_start + hours > 21, per fleet, 600 training fleets (same over all 660)')
        rx(r'ended after 21:00 on \d+% to (\d+)% of days', '3.3|share_days_after_21_max_pct', 'Section 3.3', 100 * sh['max_tr'], how='as above')
        rx(r'raised mean evolving revenue by (\d+)%', '3.3|rule_rev_raise_pct', 'Section 3.3', sim['rule_effect']['mean_rev_ratio_minus_1_pct'], how='ratio of means, new vs October evolving, 600 training settings')
        rx(r'lowered mean evolving service by ([\d.]+) years', '3.3|rule_rmst_drop', 'Section 3.3', -sim['rule_effect']['rmst_change_years'])
        rx(r'differences had been ([\d.]+) years', '3.3|with_rule_rmst_diff', 'Section 3.3', sim['table3_oct']['rmst']['mean_diff'], how='October evolving minus static')
        rx(r'years of average service and \$([\d,]+) of revenue', '3.3|with_rule_rev_diff_usd', 'Section 3.3', sim['table3_oct']['mean_rev_k']['mean_diff'] * 1e3)
        rx(r'without it they were ([\d.]+) years', '3.3|without_rule_rmst_diff', 'Section 3.3', t3['rmst']['mean_diff'])
        rx(r'without it they were [\d.]+ years and \$([\d,]+)', '3.3|without_rule_rev_diff_usd', 'Section 3.3', t3['mean_rev_k']['mean_diff'] * 1e3)
    rx(r'With evolving prices, it was ([\d.]+), [\d.]+ and [\d.]+ years', '3.3|S7_rmst_2h', 'Section 3.3', eff['S7']['rmst']['2h'])
    rx(r'With evolving prices, it was [\d.]+, ([\d.]+) and [\d.]+ years', '3.3|S7_rmst_3h', 'Section 3.3', eff['S7']['rmst']['3h'])
    rx(r'With evolving prices, it was [\d.]+, [\d.]+ and ([\d.]+) years', '3.3|S7_rmst_4h', 'Section 3.3', eff['S7']['rmst']['4h'])
    # 3.1 / 3.2 / 3.5 (outside the requested scope, cheap to check)
    rx(r'(\d+)% with evolving prices, the emulator predicts longer', '3.1|share_4h_longer_pct', 'Section 3.1', 100 * eff['B_share_positive']['rmst']['num_discharge_hours'], how='share of 8,192 settings with posterior-mean 4h-2h > 0')
    rx(r'against ([\d.]+) years from the mean prediction alone', '3.1|price_B_evolving', 'Section 3.1', eff['B']['rmst']['degradation_price_ratio'])
    a_pr = eff['A']['rmst']['degradation_price_ratio']
    m_ = re.search(r'against ([\d.]+) years for the main statistic', text)
    if m_:
        add(vintage, '3.1|price_A_evolving', 'Section 3.1', m_.group(1), a_pr['A_analytic'], 'draws',
            'as Table 2', mc=a_pr['A_mc_se_200'])
    four = [eff['A']['rmst'][k] for k in ('sigma_manufacturing_quality', 'degradation_price_ratio', 'cycle_depth_slope', 'eta_bol')]
    m_ = re.search(r'four smallest estimated influences on average service time range from ([\d.]+) to', text)
    if m_:
        lo = min(four, key=lambda a: a['A_analytic'])
        add(vintage, '3.1|four_smallest_A_low_evolving', 'Section 3.1', m_.group(1), lo['A_analytic'], 'draws',
            'smallest of the four weak-input Table 2 effects (the static minimum is 0.611, so the printed lower end is the evolving one)',
            mc=lo['A_mc_se_200'])
    rx(r'and from [\d.]+ to ([\d.]+) years with evolving prices', '3.1|four_smallest_B_evolving_high', 'Section 3.1',
       max(eff['B']['rmst'][k] for k in ('sigma_manufacturing_quality', 'degradation_price_ratio', 'cycle_depth_slope', 'eta_bol')))
    rx(r'and from ([\d.]+) to [\d.]+ years with evolving prices', '3.1|four_smallest_B_evolving_low', 'Section 3.1',
       min(eff['B']['rmst'][k] for k in ('sigma_manufacturing_quality', 'degradation_price_ratio', 'cycle_depth_slope', 'eta_bol')))
    rx(r'lowered the simulated average service by [\d.]+ to ([\d.]+) years', '3.1|cal_sweep_drop_max', 'Section 3.1', sweep['drop_max'], how='block C, static and evolving')
    rx(r'lowered the simulated average service by ([\d.]+) to', '3.1|cal_sweep_drop_min', 'Section 3.1', sweep['drop_min'])
    rx(r'gave ratios of ([\d.]+) to', '3.2|exp_ratio_ref_low', 'Section 3.2', shape['exponent_reference'][0])
    rx(r'gave ratios of [\d.]+ to ([\d.]+)\.', '3.2|exp_ratio_ref_high', 'Section 3.2', shape['exponent_reference'][1])
    rx(r'The ratios were ([\d.]+) to [\d.]+ at the mixed', '3.2|exp_ratio_mixed_low', 'Section 3.2', shape['exponent_mixed'][0])
    rx(r'The ratios were [\d.]+ to ([\d.]+) at the mixed', '3.2|exp_ratio_mixed_high', 'Section 3.2', shape['exponent_mixed'][1])
    rx(r'and ([\d.]+) to [\d.]+ at the warm', '3.2|exp_ratio_warm_low', 'Section 3.2', shape['exponent_warm'][0])
    rx(r'and [\d.]+ to ([\d.]+) at the warm', '3.2|exp_ratio_warm_high', 'Section 3.2', shape['exponent_warm'][1])
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|clock_low', 'Section 3.2', shape['clock'][0], group=1)
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|clock_high', 'Section 3.2', shape['clock'][1], group=2)
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|temperature_low', 'Section 3.2', shape['temperature'][0], group=3)
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|temperature_high', 'Section 3.2', shape['temperature'][1], group=4)
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|soc_low', 'Section 3.2', shape['soc'][0], group=5)
    rx(r'smaller ratios, ([\d.]+) to ([\d.]+), ([\d.]+) to ([\d.]+) and ([\d.]+) to ([\d.]+)', '3.2|soc_high', 'Section 3.2', shape['soc'][1], group=6)
    rx(r'threshold set before the runs in (\d+) of 72', '3.2|n_gt_0p10', 'Section 3.2', shape['count_gt_0p10_of_comparisons'][0])
    rx(r'and at (\d+) of the evolving-price settings', '3.5|n_majority_operating_evolving', 'Section 3.5', p['n_settings_majority_operating_at_25'])
    rx(r'above 25 years at \d+ static-price settings and (\d+) evolving-price', '3.5|holdout_rmst_gt25_evolving', 'Section 3.5', t4['rmst']['holdout_counts']['pred_gt_25'])
    rx(r'above 25 years at \d+ and (\d+) settings, respectively', '3.5|holdout_p05_gt25_evolving', 'Section 3.5', t4['p05']['holdout_counts']['pred_gt_25'])
    rx(r'at \d+ static-price and (\d+) evolving-price settings', '3.5|holdout_frac_outside_evolving', 'Section 3.5', t4['frac_op']['holdout_counts']['pred_outside_0_1'])

    # fill abstract count of consistent readings: evolving from own values; static from the October-static
    # simulator/emulator values (static arm unchanged)
    n_cons = 0
    for arm_key in (f'{vintage}_evolving', 'oct_static'):
        for k in COORDS:
            rep = k in ('cycle_depth_slope', 'eta_bol', 'sigma_manufacturing_quality')
            simv = s9s[arm_key]['simulator'][k]['replicated_locations_only' if rep else 'all_six_locations']
            e = s9e[arm_key][k]['three_replicated_locations' if rep else 'six_locations']
            n_cons += int(e['p05'] <= simv <= e['p95'])
    for r in RESULTS:
        if r['id'] == 'abstract|n_consistent_of_20':
            r['mine'] = n_cons
            r['agree'] = 'yes' if r['printed'] is not None and int(num(r['printed'])) == n_cons else 'no'
            r['how'] = 'own simulator values inside own 200,000-draw 90% intervals, both arms'
    # ranks: a mismatch that independent 200-draw sets reproduce some of the time is draw-stream dependence
    rmc_path = os.path.join(HERE, 'rank_mc_check.json')
    if os.path.exists(rmc_path):
        rmc = json.load(open(rmc_path))
        tabmap = {'logRPSY': 'Table S6', 'logR': 'Table S5', 'p05': 'Table S3'}
        for key, v in rmc.items():
            vin, resp, k, what = key.split('|')
            if vin != vintage:
                continue
            rid = f"{tabmap[resp]}|{'evolving_rank' if what == 'point' else 'evolving_rank_interval'}|{k}"
            for r in RESULTS:
                if r['id'] == rid:
                    r['share_of_100_independent_200draw_sets_reproducing_printed'] = v['share_of_100_independent_200draw_sets_reproducing_it']
                    if r['agree'] == 'no' and v['share_of_100_independent_200draw_sets_reproducing_it'] > 0:
                        r['agree'] = 'yes_within_mc'
    return list(RESULTS)


def counts(res):
    from collections import Counter
    c = Counter(r['agree'] for r in res)
    return dict(c)


if __name__ == '__main__':
    new = run('new')
    jdump({'n_values': len(new), 'counts': counts(new), 'values': new}, 'REPRODUCTION.json')
    oct_ = run('oct')
    jdump({'n_values': len(oct_), 'counts': counts(oct_), 'values': oct_}, 'CONTROL_OCTOBER.json')
    print('NEW', len(new), counts(new))
    for r in new:
        if r['agree'] not in ('yes', 'see_TABLE_S9_DESIGN'):
            print('   ', r['agree'], r['id'], r['printed'], r['mine'])
    print('OCT', len(oct_), counts(oct_))
    for r in oct_:
        if r['agree'] not in ('yes', 'see_TABLE_S9_DESIGN'):
            print('   ', r['agree'], r['id'], r['printed'], r['mine'])
