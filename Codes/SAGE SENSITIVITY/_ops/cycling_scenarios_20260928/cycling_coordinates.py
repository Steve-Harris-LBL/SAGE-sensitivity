"""Proposed scenario coordinate map; stdlib only, no I/O or simulation.

Not campaign authorization. The caller supplies the verified source parameters
from the frozen calibrated bundle. Do not also sweep cycle_loss_scale directly.
"""
import math

REFERENCE_FEC = 1000.0
REFERENCE_DEPTH = 0.60
REFERENCE_CRATE = 0.20
BOUNDS = {'cycle_anchor_ratio': (0.5, 2.0), 'cycle_exponent': (0.5, 1.5),
          'cycle_depth_slope': (0.5, 1.25), 'cycle_rate_slope': (0.5, 2.0)}

def to_overrides(coords, source, *, enforce_bounds=True):
    """Map four scenario coordinates to the five existing production scalars.

    source must have gasper_a0/a1/a2/beta and cycle_loss_scale=1.
    At the reference D,C,F, Q = cycle_anchor_ratio * source_Q, for every beta.
    Derive the source model's intercept to preserve its rate at reference stress,
    then derive cycle_loss_scale to preserve its loss at reference exposure.
    """
    if set(coords) != set(BOUNDS):
        raise ValueError('Provide exactly the four declared cycling coordinates')
    values = {k: float(v) for k,v in coords.items()}
    for k,v in values.items():
        if not math.isfinite(v) or v <= 0:
            raise ValueError('All scenario coordinates must be positive and finite')
        if enforce_bounds and not BOUNDS[k][0] <= v <= BOUNDS[k][1]:
            raise ValueError('Outside proposed scenario bounds: '+k)
    keys = ('gasper_a0','gasper_a1','gasper_a2','gasper_beta','cycle_loss_scale')
    src = {k:float(source[k]) for k in keys}
    if not all(math.isfinite(x) for x in src.values()) or src['gasper_beta'] <= 0 or src['cycle_loss_scale'] != 1:
        raise ValueError('Source must have finite coefficients, positive beta and unit scale')
    ref = dict(zip(BOUNDS, (1.0,src['gasper_beta'],1.0,1.0)))
    if values == ref:
        return src
    x = math.exp(REFERENCE_DEPTH**2 * REFERENCE_CRATE**3)
    anchor = src['gasper_a0']+src['gasper_a1']*REFERENCE_DEPTH+src['gasper_a2']*x
    if anchor <= 0:
        raise ValueError('Source anchor must be positive on the signed branch')
    a1 = values['cycle_depth_slope']*src['gasper_a1']
    a2 = values['cycle_rate_slope']*src['gasper_a2']
    return {'gasper_a0':anchor-a1*REFERENCE_DEPTH-a2*x,
            'gasper_a1':a1, 'gasper_a2':a2, 'gasper_beta':values['cycle_exponent'],
            'cycle_loss_scale':values['cycle_anchor_ratio']*(anchor*REFERENCE_FEC)**(src['gasper_beta']-values['cycle_exponent'])}

def assert_screen(overrides):
    """Sufficient analytic check on D >= .28, C >= 0; not an exposure monitor.

    Positive a1/a2 make the signed rate increasing in D and C. Its minimum
    over the stated screen is consequently at D=.28,C=0. Do not extend this
    assertion to all depths: the source case fails such an extension.
    """
    if overrides['gasper_a1'] <= 0 or overrides['gasper_a2'] <= 0:
        raise ValueError('Nonpositive stress coefficient')
    minimum = overrides['gasper_a0']+.28*overrides['gasper_a1']+overrides['gasper_a2']
    if minimum <= 0:
        raise ValueError('Signed-rate zero enters the declared screening region')
    return minimum
