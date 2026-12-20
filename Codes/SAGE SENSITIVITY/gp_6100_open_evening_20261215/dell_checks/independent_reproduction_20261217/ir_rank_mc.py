"""How often does an independent set of 200 joint draws reproduce a printed rank or rank interval?
For the rank cells where my seeded draws differ from the printed value (new and October revenue per service year),
repeat the 200-draw calculation with 100 independent draw sets and count matches."""
import numpy as np
from scipy.linalg import cholesky
from ir_effects import settings, design_points, ranks_desc_midrank, q_inverted_cdf, SCALE
from ir_gp import load_gp
from ir_common import COORDS, jdump

CASES = [('new', 'logRPSY', 'sigma_manufacturing_quality', 'interval', [8, 8]),
         ('new', 'logR', 'cycle_depth_slope', 'interval', [8, 10]),
         ('oct', 'logRPSY', 'degradation_price_ratio', 'point', 9),
         ('oct', 'logRPSY', 'sigma_manufacturing_quality', 'point', 8),
         ('oct', 'logRPSY', 'cycle_exponent', 'interval', [6, 7]),
         ('oct', 'p05', 'degradation_price_ratio', 'point', 9),
         ('oct', 'p05', 'eta_bol', 'point', 10)]
U = settings()[:128]
out = {}
cache = {}
for vintage, resp, k, what, printed in CASES:
    key = (vintage, resp)
    if key not in cache:
        gp, _ = load_gp(vintage, 'evolving', resp)
        P, idx = design_points(U)
        m, C = gp.joint(P)
        C = 0.5 * (C + C.T) + 1e-10 * np.eye(len(C))
        L = cholesky(C, lower=True)
        rng = np.random.default_rng(777)
        sets = []
        for b in range(100):
            D = m[:, None] + L @ rng.standard_normal((len(C), 200))
            F = np.exp(D) * SCALE[resp] if resp.startswith('log') else D
            E = np.empty((200, 10))
            for j in range(10):
                ip, im, sep = idx[j]
                E[:, j] = np.mean(np.abs((F[ip] - F[im]) / sep[:, None]), axis=0)
            sets.append(E)
        cache[key] = sets
    j = COORDS.index(k)
    hits = 0
    for E in cache[key]:
        if what == 'point':
            A = E.mean(axis=0)
            r = int(np.argsort(np.argsort(-A))[j] + 1)
            hits += int(r == printed)
        else:
            R = ranks_desc_midrank(E)
            iv = [q_inverted_cdf(R[:, j], 0.05), q_inverted_cdf(R[:, j], 0.95)]
            hits += int(iv == printed)
    out[f'{vintage}|{resp}|{k}|{what}'] = {'printed': printed, 'share_of_100_independent_200draw_sets_reproducing_it': hits / 100}
    print(vintage, resp, k, what, printed, hits / 100, flush=True)
jdump(out, 'rank_mc_check.json')
