"""Table S9 emulator column from own GP (ir_gp.GP), for the same pairs as the simulator column.
Statistic per draw: mean over locations of |slope| (continuous; per full normalized range) or |4h-2h|.
Emulator mean = expectation of the statistic (analytic folded-normal mean, exact) and the mean of draws;
90% interval = 5th and 95th percentiles of 200,000 joint latent draws; the Monte Carlo spread of a
2,000-draw percentile (the protocol's draw count) is reported so last-digit differences can be judged.
Both aggregations (six locations, and the three replicated locations L0, L2, L4) for the E2 inputs.
"""
import json
import os
import numpy as np
from scipy.stats import norm
from scipy.linalg import cholesky
from ir_common import COORDS, to_unit, jdump
from ir_gp import load_gp
from ir_s9 import DIRS, LOCS, REP_LOCS

NDRAW = 200000


def pair_units(vintage, arm, k, L):
    d = DIRS[(vintage, arm)]
    name = COORDS[k]

    def u(nm):
        return to_unit(json.load(open(os.path.join(d, f'summary_{arm}_{nm}.json')))['coordinates'])
    if name == 'num_discharge_hours':
        c = u(f'A_{L}_centre')
        up, um = c.copy(), c.copy()
        up[k] = 1.0; um[k] = 0.0
        return up, um, 1.0
    up, um = u(f'A_{L}_{name}_plus'), u(f'A_{L}_{name}_minus')
    return up, um, up[k] - um[k]


def emulate(gp, vintage, arm, k, locs, rng):
    P, seps = [], []
    for L in locs:
        up, um, sep = pair_units(vintage, arm, k, L)
        P += [up, um]; seps.append(sep)
    P = np.array(P); seps = np.array(seps)
    m, C = gp.joint(P)
    C = 0.5 * (C + C.T) + 1e-10 * np.eye(len(C))
    n = len(locs)
    A = np.zeros((n, 2 * n))
    for i in range(n):
        A[i, 2 * i] = 1 / seps[i]; A[i, 2 * i + 1] = -1 / seps[i]
    mu = A @ m; S = A @ C @ A.T
    sd = np.sqrt(np.diag(S))
    folded = sd * np.sqrt(2 / np.pi) * np.exp(-0.5 * (mu / sd) ** 2) + mu * (1 - 2 * norm.cdf(-mu / sd))
    L = cholesky(0.5 * (S + S.T) + 1e-14 * np.eye(n), lower=True)
    D = mu[:, None] + L @ rng.standard_normal((n, NDRAW))
    stat = np.mean(np.abs(D), axis=0)
    # MC spread of a 2,000-draw estimate
    q5s, q95s, ms = [], [], []
    for b in range(100):
        s = stat[b * 2000:(b + 1) * 2000]
        q5s.append(np.percentile(s, 5)); q95s.append(np.percentile(s, 95)); ms.append(s.mean())
    return {'mean_exact': float(np.mean(folded)), 'mean_draws': float(stat.mean()),
            'p05': float(np.percentile(stat, 5)), 'p95': float(np.percentile(stat, 95)),
            'sd_of_2000draw_p05': float(np.std(q5s)), 'sd_of_2000draw_p95': float(np.std(q95s)),
            'sd_of_2000draw_mean': float(np.std(ms)),
            'abs_slope_of_posterior_mean': float(np.mean(np.abs(mu)))}


if __name__ == '__main__':
    res = {}
    for key in DIRS:
        vintage, arm = key
        gp, _ = load_gp(vintage, arm, 'rmst')
        rng = np.random.default_rng(20261217)
        out = {}
        for k, name in enumerate(COORDS):
            out[name] = {'six_locations': emulate(gp, vintage, arm, k, LOCS, rng)}
            if name in ('cycle_depth_slope', 'eta_bol', 'sigma_manufacturing_quality'):
                out[name]['three_replicated_locations'] = emulate(gp, vintage, arm, k, REP_LOCS, rng)
            print(key, name, {a: {b: round(c, 4) for b, c in v.items() if b in ('mean_exact', 'p05', 'p95')} for a, v in out[name].items()}, flush=True)
        res['_'.join(key)] = out
    jdump(res, 's9_emulator_values.json')
