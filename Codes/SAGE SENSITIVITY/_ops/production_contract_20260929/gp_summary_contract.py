"""Preparation utilities for Marcus's effect-ranking and noise recommendations.

No GP fitting or SAGE simulation occurs here. The caller supplies aligned JOINT
posterior draws of the declared nonnegative effect statistic, on a fixed
evaluation population. Array validation cannot establish posterior validity or
jointness. Observation-noise variance and numerical stabilization are separate.
"""
from __future__ import annotations

import numpy as np


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _finite_array(value, label):
    result = np.asarray(value, dtype=float)
    _require(np.all(np.isfinite(result)), label + ' must be finite')
    return result


def average_absolute_effect_draws(signed_draws, weights=None):
    """Reduce (joint draw, evaluation point, parameter) signed effects.

    Effects must already include the desired input-range/unit scaling or
    discrete contrast. This function does not approximate derivatives. Every
    draw uses the SAME evaluation population and weights. For effects with
    different supports, aggregate each parameter on its declared support then
    combine the aligned joint draws before calling summarize_effect_draws.
    """
    signed = _finite_array(signed_draws, 'Signed effects')
    _require(signed.ndim == 3 and all(signed.shape),
             'Expected nonempty (draw, evaluation point, parameter) array')
    n_points = signed.shape[1]
    if weights is None:
        weights = np.full(n_points, 1.0 / n_points)
    weights = _finite_array(weights, 'Quadrature weights')
    _require(weights.shape == (n_points,) and np.all(weights >= 0),
             'Weights must be one nonnegative value per evaluation point')
    _require(np.isclose(weights.sum(), 1.0, rtol=0, atol=1e-12),
             'Weights must sum to one; no silent renormalization')
    with np.errstate(over='ignore', invalid='ignore'):
        result = np.einsum('snp,n->sp', np.abs(signed), weights)
    _require(np.all(np.isfinite(result)), 'Effect aggregation overflowed')
    return result


def _descending_midranks(values):
    # Rank 1 is largest. Ties use their exact mean rank, without jitter/tolerance.
    # Axis -2 indexes each candidate; axis -1 indexes its competitors.
    greater = values[..., None, :] > values[..., :, None]
    tied = values[..., None, :] == values[..., :, None]
    return 1.0 + greater.sum(axis=-1) + (tied.sum(axis=-1) - 1) / 2.0


def summarize_effect_draws(effect_draws, parameter_names, *, evaluation_id,
                           response_definition, effect_definitions,
                           interval_mass=0.9):
    """Point ranks from E[absolute-effect statistic]; intervals from its draws.

    effect_draws has shape (joint draw, parameter). Each row is a single aligned
    posterior realization across parameters. effect_definitions must describe
    scaling, evaluation support/weights, and continuous/discrete convention.
    Intervals are central empirical quantiles using inverted_cdf; they describe
    posterior rank variation, not finite-Monte-Carlo estimation uncertainty.
    """
    effects = _finite_array(effect_draws, 'Effect draws')
    _require(effects.ndim == 2 and effects.shape[0] >= 2 and effects.shape[1] >= 1,
             'Expected at least two draws and one parameter')
    _require(np.all(effects >= 0), 'Absolute-effect statistics cannot be negative')
    names = list(parameter_names)
    _require(all(isinstance(n, str) and n.strip() for n in names),
             'Parameter names must be nonempty strings')
    _require(len(names) == effects.shape[1] and len(set(names)) == len(names),
             'Parameter names must be unique and match columns')
    _require(isinstance(evaluation_id, str) and bool(evaluation_id.strip()),
             'An evaluation-population identifier is required')
    _require(isinstance(response_definition, str) and bool(response_definition.strip()),
             'Declare the response, transformation and effect units')
    _require(isinstance(effect_definitions, dict) and set(effect_definitions) == set(names)
             and all(isinstance(v, str) and v.strip() for v in effect_definitions.values()),
             'Declare the effect and support/weights for every parameter')
    _require(np.isfinite(interval_mass) and 0 < interval_mass < 1,
             'Interval mass must lie strictly between zero and one')
    # Divide before summing to avoid overflowing a representable mean.
    expected = (effects / effects.shape[0]).sum(axis=0)
    _require(np.all(np.isfinite(expected)), 'Expected-effect aggregation overflowed')
    point_ranks = _descending_midranks(expected)
    draw_ranks = _descending_midranks(effects)
    tail = (1 - interval_mass) / 2
    low, high = np.quantile(draw_ranks, [tail, 1 - tail], axis=0, method='inverted_cdf')
    return {
        'schema_version': 1,
        'evaluation_id': evaluation_id,
        'response_definition': response_definition,
        'effect_definitions': effect_definitions.copy(),
        'draw_count': int(effects.shape[0]),
        'point_rule': 'descending posterior expected absolute-effect statistic',
        'interval_rule': 'central empirical rank quantiles; inverted_cdf; no padding',
        'tie_rule': 'exact-equality descending midrank',
        'interval_mass': float(interval_mass),
        'joint_draws_required': True,
        'posterior_validity_verified_by_this_function': False,
        'parameters': [{
            'name': name,
            'posterior_expected_absolute_effect': float(expected[i]),
            'point_rank': float(point_ranks[i]),
            'rank_interval': [float(low[i]), float(high[i])],
            'point_rank_outside_interval': bool(point_ranks[i] < low[i] or point_ranks[i] > high[i]),
        } for i, name in enumerate(names)],
    }


def sampling_variance_bounds(measured_variance, *, upper_multiple=2.0):
    """Return [v, multiplier*v], in the fitted GP response's VARIANCE units.

    This does not choose scalar versus per-point noise, estimate variance,
    transform it, or treat posterior uncertainty as sampling variance. Zero
    measured variance needs an explicit scientific/numerical policy; an
    arbitrary unitful floor would be a new assumption and is refused here.
    """
    variance = _finite_array(measured_variance, 'Measured sampling variance')
    _require(variance.ndim <= 1 and variance.size > 0, 'Supply a scalar or nonempty variance vector')
    _require(np.all(variance > 0),
             'Sampling variance must be positive; zero needs an explicit zero-variance/censoring policy')
    _require(np.isscalar(upper_multiple) and np.isfinite(upper_multiple) and upper_multiple > 1,
             'Upper multiple must be finite and greater than one')
    with np.errstate(over='ignore'):
        upper = variance * upper_multiple
    _require(np.all(np.isfinite(upper)), 'Variance upper bound overflowed')
    return {
        'lower': variance.tolist(), 'upper': upper.tolist(),
        'upper_multiple': float(upper_multiple), 'units': 'fitted-response units squared',
        'numerical_jitter_included': False,
    }
