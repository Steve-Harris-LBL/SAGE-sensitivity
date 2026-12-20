"""Shared helpers for the independent reproduction (DELL-17 second reader, 2026-12-17).

Written from the manuscript's own definitions (main Eq. 1, SI S2 and S11) and the raw
records only. Does not import or copy any project scoring code.
"""
import json
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SENS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))  # ...\SAGE sensitivity
OCT = os.path.join(SENS, 'gp_6100_total_loss_20260929')
OE = os.path.join(SENS, 'gp_6100_open_evening_20261215')
TAU = 25.0

COORDS = ['container_baseline', 'num_discharge_hours', 'vertical_temp_gradient_C',
          'calendar_loss_scale', 'cycle_anchor_ratio', 'cycle_exponent', 'cycle_depth_slope',
          'sigma_manufacturing_quality', 'degradation_price_ratio', 'eta_bol']
# Table 1 ranges and weighting
RANGES = {
    'container_baseline': (20.0, 30.0, 'lin'),
    'num_discharge_hours': (2.0, 4.0, 'lin'),
    'vertical_temp_gradient_C': (1.0, 9.0, 'lin'),
    'calendar_loss_scale': (0.5, 2.0, 'log'),
    'cycle_anchor_ratio': (0.5, 2.0, 'log'),
    'cycle_exponent': (0.5, 1.5, 'lin'),
    'cycle_depth_slope': (0.5, 1.25, 'lin'),
    'sigma_manufacturing_quality': (0.0, 0.2, 'lin'),
    'degradation_price_ratio': (0.5, 2.0, 'log'),
    'eta_bol': (0.945, 0.97, 'lin'),
}


def to_unit(coords):
    """Map physical coordinates to the unit cube (Table 1 weighting; duration 2,3,4 -> 0,.5,1)."""
    u = []
    for k in COORDS:
        lo, hi, w = RANGES[k]
        v = float(coords[k])
        if w == 'log':
            u.append((np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)))
        else:
            u.append((v - lo) / (hi - lo))
    return np.array(u)


def fleet_responses(csv_path):
    """Six responses recomputed from the 100-module table (main Eq. 1, SI Eqs. S1-S2)."""
    d = pd.read_csv(csv_path)
    t = np.minimum(d['lifespan_years'].to_numpy(float), TAU)
    oper = d['right_censored'].astype(str).str.lower().eq('true').to_numpy()
    R = d['revenue'].to_numpy(float)
    n = len(t)
    return {
        'n': n,
        'rmst': t.mean(),
        'var_rmst': t.var(ddof=1) / n,
        'p05': float(np.percentile(t, 5)),
        'sd': t.std(ddof=1),
        'frac_op': oper.mean(),
        'mean_rev': R.mean(),
        'rpsy': float(np.mean(R / t)),
        'ids': d['id'].tolist(),
        'asset_seed': d['asset_seed'].tolist(),
        'vertical_pos': d['vertical_pos'].to_numpy(float),
        'quality_z': d['quality_z'].to_numpy(float),
        'quality_factor': d['quality_factor'].to_numpy(float),
        'all_tau': bool(np.all(t >= TAU)),
        't': t,
    }


def load_design():
    return pd.read_csv(os.path.join(OCT, 'design.csv'))


def jdump(obj, name):
    def conv(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    with open(os.path.join(HERE, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, default=conv)


def sig(x, n=3):
    """Round to n significant figures (for display only)."""
    if x == 0 or not np.isfinite(x):
        return x
    return float(f'{x:.{n}g}')
