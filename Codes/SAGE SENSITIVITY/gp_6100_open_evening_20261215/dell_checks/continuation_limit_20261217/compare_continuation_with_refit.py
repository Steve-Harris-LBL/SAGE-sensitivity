# -*- coding: utf-8 -*-
"""Sensitivity 16, DELL-17, 2026-12-17. Reads stored records only; fits nothing.
Question from the Asus: is the 360-unit gain in SI Section S5 a finished value? Lists the stopping status of the six
continued models and compares the evolving log-revenue-per-service-year continuation with the stricter refit of that model."""
import json, os
R = r'C:/Dropbox/Steve/Projects/OpenBESS/Bidding/Codes/SAGE sensitivity/'
OE = R + 'gp_6100_open_evening_20261215/analysis/'
J = lambda p: json.load(open(p, encoding='utf-8'))
out = {'source_files': {}}
def src(k, p):
    out['source_files'][k] = p.replace(R, 'SAGE sensitivity/'); return J(p)
oct_ = src('october', R + '_ops/review_loop2_20261003/verify/v3_result.json')['C_continuation_same_bounds']
run = src('dell17_run', OE + 'continuation_gain/dell17/run/CONTINUATION_GAIN.json')
fits = OE + 'fit_open_evening/fits/'
refit = src('refit', fits + 'first_block_refit_tight_20261216_182959/fit_evolving_logRPSY_final.json')
reg = src('registered', fits + 'first_block_registered_rule_20261216_203711/fit_evolving_logRPSY_final.json')
later = src('refit_continued', OE + 'step3/item3_optimizer/continuation_evolving_logRPSY_attempt2.json')
def find(d, key):
    """first dict holding both a gain and a message for this model, wherever the run file keeps it"""
    if isinstance(d, dict):
        if key in d and isinstance(d[key], dict) and 'message' in d[key]: return d[key]
        for v in d.values():
            r = find(v, key)
            if r: return r
    return None
rows = []
for k in ['static_logRPSY', 'static_logR', 'static_rmst', 'static_frac_op']:
    v = oct_[k]; rows.append((k, 'October 2026-10-03', v))
new = run.get('evolving_rerun') or run.get('models') or run
for k in ['evolving_logRPSY', 'evolving_rmst']:
    v = find(new, k); rows.append((k, 'DELL-17 2026-12-17', v))
out['six_models'] = {k: dict(run=w, gain=v['gain'], nit=v['nit'], message=v['message'],
      projected_gradient_after=v.get('projected_gradient_inf_norm_after'),
      rmse_over_sd=[v['holdout_before']['rmse_over_sd'], v['holdout_after']['rmse_over_sd']]) for k, w, v in rows}
c = find(new, 'evolving_logRPSY')
out['evolving_logRPSY'] = dict(registered_loglik=c['loglik_before'], continuation_loglik=c['loglik_after'],
    refit_loglik=later['saved_loglik'], refit_nit=later['saved_nit'], refit_message=later['saved_message'],
    refit_projected_gradient=later['saved_projected_gradient_max_abs'],
    refit_continued_loglik=later['loglik_after'], refit_continued_nit=later['nit'], refit_continued_message=later['message'],
    refit_continued_projected_gradient=later['projected_gradient_max_abs_after'],
    gain_continuation=c['loglik_after'] - c['loglik_before'], gain_refit=later['saved_loglik'] - c['loglik_before'],
    gain_refit_continued=later['loglik_after'] - c['loglik_before'],
    hyper_continuation=c['hyper_after'], hyper_refit=later['saved_end'], hyper_refit_continued=later['end'])
e = out['evolving_logRPSY']; e['continuation_short_of_refit'] = e['gain_refit'] - e['gain_continuation']
# The stricter refit of every model whose continuation reached the 250-iteration limit. Static fits: the open-evening refit archive
# holds October's static fits unchanged, checked here against October's own archive rather than assumed.
REG = {'static': R + 'gp_6100_total_loss_20260929/fits/first_block_20261003_094347/', 'evolving': fits + 'first_block_registered_rule_20261216_203711/'}
REF = {'static': R + 'gp_6100_total_loss_20260929/fits/first_block_refit_tight_20261003_171442/', 'evolving': fits + 'first_block_refit_tight_20261216_182959/'}
lim = {}
for k, v in out['six_models'].items():
    if 'LIMIT' not in v['message']: continue
    arm = k.split('_')[0]; f = 'fit_%s_final.json' % k
    a, b = src('registered_' + k, REG[arm] + f), src('refit_' + k, REF[arm] + f)
    src_row = find(new, k) if arm == 'evolving' else oct_[k]
    assert abs(a['objective_loglik'] - src_row['loglik_before']) < 1e-6, k
    if arm == 'static':
        c2 = src('refit_copy_' + k, fits + 'first_block_refit_tight_20261216_182959/' + f)
        assert c2['objective_loglik'] == b['objective_loglik'], 'static refit differs between archives'
    lim[k] = dict(gain_continuation=v['gain'], gain_refit=b['objective_loglik'] - a['objective_loglik'], refit_nit=b['kept_nit'], refit_message=b['kept_message'],
                  refit_gain_larger_by=b['objective_loglik'] - a['objective_loglik'] - v['gain'])
out['reached_250_limit'] = lim; out['n_reached_250_limit'] = len(lim); out['n_continued'] = len(out['six_models'])
d = [x['refit_gain_larger_by'] for x in lim.values()]; out['refit_gain_larger_by_range'] = [min(d), max(d)]
for k, x in lim.items(): print('LIMIT', k, x)
print('n', len(lim), 'of', len(out['six_models']), 'range', min(d), max(d))
p = os.path.dirname(os.path.abspath(__file__)) + '/CONTINUATION_LIMIT.json'
json.dump(out, open(p, 'w', encoding='utf-8'), indent=1)
for k, v in out['six_models'].items(): print('%-17s gain %9.3f  nit %4d  proj.grad %s  %s  RMSE/SD %.4f -> %.4f' % (k, v['gain'], v['nit'], v['projected_gradient_after'], v['message'], *v['rmse_over_sd']))
for k, v in e.items():
    print(k, [round(x, 4) for x in v] if isinstance(v, list) else v)
print('refit record keys', list(refit)[:40])
