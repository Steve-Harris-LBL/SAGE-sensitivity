"""Own Gaussian-process posterior, written from SI Section S5 / S11 (Matern-3/2,
anisotropic, signal variance + 10 length scales + constant noise; per-row measured
sampling variance added for the three service-time responses). No gpCAM import,
no pickle load: the posterior is rebuilt from the stored hyperparameters and the
raw training records. Validated against the stored holdout predictions.
"""
import json
import os
import numpy as np
from scipy.linalg import cho_factor, cho_solve
from ir_common import OCT, OE, COORDS, to_unit

SUMKEY = {'rmst': ('rmst_years', 'var_rmst_years'),
          'p05': ('p05_life_years', 'var_p05_life_years'),
          'sd': ('sd_life_years', 'var_sd_life_years'),
          'frac_op': ('frac_operating_at_horizon', None),
          'logR': ('mean_revenue_usd', None),
          'logRPSY': ('revenue_per_service_year_usd', None)}

FITDIR = {
    'new': os.path.join(OE, 'analysis', 'fit_open_evening', 'fits', 'first_block_refit_tight_20261216_182959'),
    'oct': os.path.join(OCT, 'fits', 'first_block_refit_tight_20261003_171442'),
}
RUNDIR = {('new', 'evolving'): os.path.join(OE, 'runs_evolving'),
          ('oct', 'evolving'): os.path.join(OCT, 'runs_evolving'),
          ('new', 'static'): os.path.join(OCT, 'runs_static'),
          ('oct', 'static'): os.path.join(OCT, 'runs_static')}


def load_rows(vintage, arm, role, n, resp):
    d = RUNDIR[(vintage, arm)]
    X, y, nv = [], [], []
    yk, vk = SUMKEY[resp]
    for i in range(n):
        s = json.load(open(os.path.join(d, f'summary_{arm}_{role}_{i:04d}.json')))
        X.append(to_unit(s['coordinates']))
        val = s['responses'][yk]
        if resp.startswith('log'):
            val = np.log(val)
        y.append(val)
        nv.append(s['responses'][vk] if vk else 0.0)
    return np.array(X), np.array(y), np.array(nv)


def matern32(A, B, ls, s2):
    D = (A[:, None, :] - B[None, :, :]) / ls
    r = np.sqrt(np.sum(D * D, axis=-1))
    sr = np.sqrt(3.0) * r
    return s2 * (1.0 + sr) * np.exp(-sr)


class GP:
    def __init__(self, X, y, row_noise, hps, prior_mean='mean'):
        self.X, self.y = X, y
        self.s2 = hps[0]
        self.ls = np.array(hps[1:11])
        self.nc = hps[11]
        self.mu = float(np.mean(y)) if prior_mean == 'mean' else float(prior_mean)
        K = matern32(X, X, self.ls, self.s2) + np.diag(row_noise + self.nc)
        self.cf = cho_factor(K, lower=True)
        self.alpha = cho_solve(self.cf, y - self.mu)

    def mean(self, Xs, chunk=4000):
        out = np.empty(len(Xs))
        for a in range(0, len(Xs), chunk):
            Ks = matern32(Xs[a:a + chunk], self.X, self.ls, self.s2)
            out[a:a + chunk] = self.mu + Ks @ self.alpha
        return out

    def var(self, Xs):
        Ks = matern32(Xs, self.X, self.ls, self.s2)
        V = cho_solve(self.cf, Ks.T)
        return self.s2 - np.sum(Ks * V.T, axis=1)

    def joint(self, Xs):
        Ks = matern32(Xs, self.X, self.ls, self.s2)
        m = self.mu + Ks @ self.alpha
        V = cho_solve(self.cf, Ks.T)
        C = matern32(Xs, Xs, self.ls, self.s2) - Ks @ V
        return m, C


def load_gp(vintage, arm, resp, kind='final', prior_mean='mean'):
    fit = json.load(open(os.path.join(FITDIR[vintage], f'fit_{arm}_{resp}_{kind}.json')))
    X, y, nv = load_rows(vintage, arm, 'tr', 600, resp)
    if fit.get('noise_model', '').startswith('one learned'):
        nv = np.zeros_like(nv)
    return GP(X, y, nv, fit['hyperparameters'], prior_mean), fit


if __name__ == '__main__':
    # validate own GP against stored holdout predictions (m and latent v)
    out = {}
    for vintage in ('new', 'oct'):
        for arm in ('evolving', 'static'):
            for resp in SUMKEY:
                p = os.path.join(FITDIR[vintage], f'fit_{arm}_{resp}_final.json')
                if not os.path.exists(p):
                    continue
                gp, fit = load_gp(vintage, arm, resp)
                Xv, yv, nvv = load_rows(vintage, arm, 'val', 60, resp)
                m = gp.mean(Xv); v = gp.var(Xv)
                hp = fit['held_pred']
                r = {'max_abs_dm': float(np.max(np.abs(m - np.array(hp['m'])))),
                     'max_abs_dy': float(np.max(np.abs(yv - np.array(hp['y']))))}
                if hp.get('v') is not None:
                    r['max_abs_dv'] = float(np.max(np.abs(v - np.array(hp['v']))))
                out[f'{vintage}_{arm}_{resp}'] = r
                print(vintage, arm, resp, r, flush=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'GP_VALIDATION.json'), 'w') as f:
        json.dump(out, f, indent=1)
