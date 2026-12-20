"""Effects from own GP posterior (ir_gp.GP), written from main Section 2.4 and SI S6, S8, S10, S11.

B (Table S8): mean over 8,192 scrambled-Sobol settings of |finite difference of the posterior mean|,
   h = 0.01 clipped to [0,1], divided by the actual separation; duration = f(4h) - f(2h).
   Revenue: lognormal mean exp(m + v/2), v = latent posterior variance.
S7: mean over the same 8,192 settings of the posterior mean (lognormal mean for revenue) at 2, 3, 4 h.
A (Tables 2, S3-S6): 128 first settings, 200 joint latent draws (covariance symmetrized, +1e-10 diag),
   revenue draws exponentiated before differencing; effect = mean over draws of mean over settings |diff|.
   Ranks within each draw (descending, exact ties midrank), interval = inverted-cdf 5th/95th percentiles.
   Also the analytic expectation (Gaussian folded mean) for non-log responses, and a large-draw estimate,
   so Monte Carlo error can be separated from disagreement.
Duration coordinate of a base setting is snapped to {0, 0.5, 1} by floor(3u)/2 (2 + floor(3u) hours,
   the training-design mapping; verified: B for evolving rmst matches the stored effect records to 1e-13,
   while round(2u)/2 does not).
"""
import json
import os
import sys
import numpy as np
from scipy.stats import qmc, norm
from scipy.linalg import cholesky
from ir_gp import load_gp
from ir_common import HERE, COORDS, jdump

H = 0.01
DUR = 1  # index of duration in COORDS
RESPS = ['rmst', 'p05', 'sd', 'frac_op', 'logR', 'logRPSY']
SCALE = {'logR': 1e-3, 'logRPSY': 1e-3}


def settings(n=8192, seed=20260930, snap='floor'):
    U = qmc.Sobol(d=10, scramble=True, seed=seed).random(n)
    if snap == 'floor':
        U[:, DUR] = np.minimum(np.floor(3 * U[:, DUR]), 2) / 2.0
    else:
        U[:, DUR] = np.round(2 * U[:, DUR]) / 2.0
    return U


def design_points(U):
    """Return stacked evaluation points and an index map {k: (plus_idx, minus_idx, sep)}."""
    n = len(U)
    blocks, idx, off = [], {}, 0
    for k in range(10):
        Up, Um = U.copy(), U.copy()
        if k == DUR:
            Up[:, k] = 1.0; Um[:, k] = 0.0
            sep = np.ones(n)
        else:
            Up[:, k] = np.minimum(U[:, k] + H, 1.0)
            Um[:, k] = np.maximum(U[:, k] - H, 0.0)
            sep = Up[:, k] - Um[:, k]
        blocks += [Up, Um]
        idx[k] = (np.arange(off, off + n), np.arange(off + n, off + 2 * n), sep)
        off += 2 * n
    return np.vstack(blocks), idx


def b_effects(gp, resp, U):
    P, idx = design_points(U)
    m = gp.mean(P)
    if resp.startswith('log'):
        v = np.concatenate([gp.var(P[a:a + 4000]) for a in range(0, len(P), 4000)])
        f = np.exp(m + v / 2) * SCALE[resp]
    else:
        f = m
    out, signed_share = {}, {}
    for k in range(10):
        ip, im, sep = idx[k]
        d = (f[ip] - f[im]) / sep
        out[COORDS[k]] = float(np.mean(np.abs(d)))
        signed_share[COORDS[k]] = float(np.mean(d > 0))
    return out, signed_share


def s7(gp, resp, U):
    res = {}
    for lab, val in (('2h', 0.0), ('3h', 0.5), ('4h', 1.0)):
        V = U.copy(); V[:, DUR] = val
        m = gp.mean(V)
        if resp.startswith('log'):
            v = gp.var(V)
            f = np.exp(m + v / 2) * SCALE[resp]
        else:
            f = m
        res[lab] = float(np.mean(f))
    res['4h_minus_2h'] = res['4h'] - res['2h']
    return res


def ranks_desc_midrank(E):
    """E: (draws, inputs). Rank 1 = largest; exact ties share the average rank."""
    from scipy.stats import rankdata
    return np.vstack([rankdata(-e, method='average') for e in E])


def q_inverted_cdf(x, p):
    x = np.sort(x)
    n = len(x)
    j = int(np.ceil(p * n)) - 1
    return float(x[max(j, 0)])


def a_effects(gp, resp, U128, ndraw=200, seed=20260936, big=4000):
    P, idx = design_points(U128)
    m, C = gp.joint(P)
    C = 0.5 * (C + C.T) + 1e-10 * np.eye(len(C))
    L = cholesky(C, lower=True)
    rng = np.random.default_rng(seed)
    Zs = rng.standard_normal((len(C), ndraw))
    out = {}

    def eff_from(draws):
        F = np.exp(draws) * SCALE[resp] if resp.startswith('log') else draws
        E = np.empty((draws.shape[1], 10))
        for k in range(10):
            ip, im, sep = idx[k]
            E[:, k] = np.mean(np.abs((F[ip] - F[im]) / sep[:, None]), axis=0)
        return E
    E = eff_from(m[:, None] + L @ Zs)
    A = E.mean(axis=0)
    R = ranks_desc_midrank(E)
    order = np.argsort(-A)
    point = np.empty(10); point[order] = np.arange(1, 11)
    # large-draw estimate of the expectation (different seed) for MC error
    rng2 = np.random.default_rng(seed + 1000003)
    Eb = []
    for a in range(0, big, 500):
        Eb.append(eff_from(m[:, None] + L @ rng2.standard_normal((len(C), 500))))
    Eb = np.vstack(Eb)
    analytic = None
    if not resp.startswith('log'):
        analytic = {}
        for k in range(10):
            ip, im, sep = idx[k]
            mu = (m[ip] - m[im]) / sep
            var = (C[ip, ip] + C[im, im] - 2 * C[ip, im]) / sep ** 2
            s = np.sqrt(np.maximum(var, 0))
            with np.errstate(divide='ignore', invalid='ignore'):
                ea = np.where(s > 0, s * np.sqrt(2 / np.pi) * np.exp(-0.5 * (mu / s) ** 2) + mu * (1 - 2 * norm.cdf(-mu / s)), np.abs(mu))
            analytic[COORDS[k]] = float(np.mean(ea))
    for k in range(10):
        out[COORDS[k]] = {
            'A_200draws': float(A[k]),
            'A_mc_se_200': float(E[:, k].std(ddof=1) / np.sqrt(ndraw)),
            'A_bigdraw_mean': float(Eb[:, k].mean()),
            'A_analytic': analytic[COORDS[k]] if analytic else None,
            'point_rank': int(point[k]),
            'rank_interval': [q_inverted_cdf(R[:, k], 0.05), q_inverted_cdf(R[:, k], 0.95)],
        }
    # intervals from the big-draw set too (robustness of intervals to the draw stream)
    Rb = ranks_desc_midrank(Eb)
    for k in range(10):
        out[COORDS[k]]['rank_interval_bigdraw'] = [q_inverted_cdf(Rb[:, k], 0.05), q_inverted_cdf(Rb[:, k], 0.95)]
        out[COORDS[k]]['point_rank_bigdraw'] = int(np.argsort(np.argsort(-Eb.mean(axis=0)))[k] + 1)
    return out


if __name__ == '__main__':
    vintage = sys.argv[1] if len(sys.argv) > 1 else 'new'
    arm = sys.argv[2] if len(sys.argv) > 2 else 'evolving'
    U = settings()

    res = {'vintage': vintage, 'arm': arm, 'B': {}, 'B_share_positive': {}, 'S7': {}, 'A': {}}
    for resp in RESPS:
        gp, fit = load_gp(vintage, arm, resp)
        b, sh = b_effects(gp, resp, U)
        res['B'][resp] = b; res['B_share_positive'][resp] = sh

        if resp in ('rmst', 'logR', 'logRPSY', 'p05', 'frac_op', 'sd'):
            res['S7'][resp] = s7(gp, resp, U)
        res['A'][resp] = a_effects(gp, resp, U[:128])
        print(vintage, arm, resp, 'done', flush=True)
    jdump(res, f'effects_{vintage}_{arm}.json')
