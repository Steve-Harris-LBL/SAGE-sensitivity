"""Read-only preparation interface for the frozen 25 C / 80% SAGE baseline.

No simulator, canonical SAGE parameter file, GP, or campaign driver is imported.
Mapping support is not approval of a sweep, its coordinates, or its bounds.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODES = HERE.parents[2]
PRODUCTION = CODES / 'SAGE_production_25C_80_20260929'
CALIBRATION = PRODUCTION / 'asus/calibration'
BUNDLE = CALIBRATION / 'calibrated_baseline'
EXPECTED = {
    'SAGE.ipynb': 'd3f910ef813c014b87ccd9f4715b0344189a4fb9e616ebbb9c9fd07f1c910462',
    'sage_params.csv': 'f2de5978fc5b1ccd80a631104afca9df63a6bb77ca0cf665eb995120b2fb354b',
    'parameter_provenance.csv': 'fffddeac4f48757b3f7563c181a6fc70b5e2442bfe461314ced3c54ff3e3fa54',
    'check_provenance.py': 'd2e1b9b55358d72271637dae655e6885b7496f6239fa9d589510b2897c93ca7c',
}
CERTIFICATE_KEYS = {
    'SAGE.ipynb': 'notebook_sha256',
    'sage_params.csv': 'calibrated_parameter_sha256',
    'parameter_provenance.csv': 'calibrated_provenance_sha256',
    'check_provenance.py': 'provenance_checker_sha256',
}
INACTIVE = {
    'calendar_fade_at_horizon': 0.0, 'calendar_anchor_horizon_years': 1.0,
    'beta_cal': 1.0, 'alpha_cal': 0.0, 'E_a_cal': 0.0,
    't_formation_hours': 0.0, 'SoC_ref': 0.5,
    'k_cyc': 0.0, 'beta_cyc': 1.0, 'E_a_cyc': 0.0,
}
DIRECT = {
    'container_baseline', 'vertical_temp_gradient_C', 'num_discharge_hours',
    'sigma_manufacturing_quality', 'degradation_price_usd_per_unit_fade',
    'calendar_loss_scale', 'cycle_loss_scale',
}
ARMS = {'static': 'legacy', 'evolving': 'basis'}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_hashes(observed: dict, certificate: dict) -> None:
    require(observed == EXPECTED, 'Calibrated bundle differs from the reviewed identities')
    require(all(certificate[CERTIFICATE_KEYS[k]] == v for k, v in EXPECTED.items()),
            'Calibration certificate does not bind the reviewed identities')


def read_parameters(path: Path) -> dict:
    params = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            name, kind = row['name'], row['dtype']
            require(name not in params, 'Duplicate parameter: ' + name)
            if kind in ('float', 'int'):
                value = float(row['value_float'])
                require(math.isfinite(value), 'Nonfinite parameter: ' + name)
                if kind == 'int':
                    require(value.is_integer(), 'Noninteger parameter: ' + name)
                    value = int(value)
            elif kind == 'str':
                value = row['value_str']
            elif kind == 'bool':
                token = row['value_bool'].strip().lower()
                require(token in ('true', 'false', '1', '0'), 'Invalid boolean: ' + name)
                value = token in ('true', '1')
            elif kind == 'list':
                value = [float(x.strip()) for x in row['value_list'].split(',') if x.strip()]
                require(all(math.isfinite(x) for x in value), 'Nonfinite list: ' + name)
            else:
                raise ValueError('Unsupported CSV type: ' + kind)
            params[name] = value
    return params


def load_verified_baseline() -> tuple[dict, dict]:
    certificate = read_json(CALIBRATION / 'calibration.json')
    observed = {name: digest(BUNDLE / name) for name in EXPECTED}
    validate_hashes(observed, certificate)
    require(digest(BUNDLE / 'calibration.json') == digest(CALIBRATION / 'calibration.json'),
            'Calibration certificate copies differ')
    clearance = read_json(PRODUCTION / 'RUN_CLEARANCE.json')
    gate = read_json(CALIBRATION / 'LAUNCH_GATE.json')
    audit = read_json(PRODUCTION / 'controller/calibration_check.json')
    require(clearance['cleared'] and gate['pass'] and audit['all_passed'],
            'Production readiness evidence is not passing')
    require(gate['source_clearance_sha256'] == digest(PRODUCTION / 'RUN_CLEARANCE.json'),
            'Launch gate clearance identity differs')
    require(gate['calibration_report_sha256'] == digest(CALIBRATION / 'calibration.json'),
            'Launch gate calibration identity differs')
    require(certificate['converged'], 'Calibration did not converge')
    last = certificate['iterations'][-1]
    require(last['relative_residual'] <= certificate['relative_tolerance'],
            'Calibration residual fails its declared tolerance')
    require(gate['reference_retired'] and gate['reference_hold_exercised']
            and not last['reference_right_censored'], 'Reference retirement/hold gate fails')
    base = read_parameters(BUNDLE / 'sage_params.csv')
    require(base['container_baseline'] == 25 and base['SoH_EOL'] == .8,
            'Wrong temperature or service threshold')
    require(base['capacity_kwh'] == 7055 and base['simulation_years'] == 25,
            'Wrong reference hardware or horizon')
    require(base['calendar_model'] == base['cycle_model'] == 'gasper2022', 'Wrong source model')
    require(base['charge_scheduler'] == 'degradation_aware', 'Wrong reference scheduler')
    require(all(base[k] == v for k, v in INACTIVE.items()), 'Inactive sentinels differ')
    require(base['degradation_price_usd_per_unit_fade'] == last['input_price'],
            'Saved price is not the passing input iterate')
    for key, expected in {
        'eta_charge_eol': .9166666666666666,
        'eta_discharge_eol': .9166666666666666,
        'lli_plateau_drop_v_at_eol': .03333333333333332,
        'resistance_growth_frac_at_eol': .1466666666666666,
    }.items():
        require(math.isclose(base[key], expected, rel_tol=1e-12, abs_tol=1e-15),
                'Missing retirement co-setting: ' + key)
    return base, certificate


def check_discharge_capacity(params: dict) -> None:
    """Only the static retirement energy inequality, not scheduler feasibility."""
    hours = params['num_discharge_hours']
    require(hours in (2, 3, 4) and float(hours).is_integer(),
            'Duration must be one of the declared 2, 3, 4 hour levels')
    available = (params['capacity_kwh'] * params['SoH_EOL'] *
                 (params['SoC_max_EOL'] - params['SoC_min_EOL']) * params['eta_discharge_eol'])
    require(hours * params['P_dis'] <= available + 1e-9,
            'Meter discharge requirement exceeds retained energy at service retirement')


def map_preparation_settings(settings: dict, base: dict, arm: str = 'static') -> dict:
    """Dry parameter mapping; deliberately no fitted bounds or execution approval.

    eta_bol and normalized kinetic-shape coordinates require a revised design.
    Raw source coefficient overrides, legacy fields and global hardware changes
    cannot pass through this preparation interface.
    """
    require(arm in ARMS, 'Unknown price arm')
    unknown = set(settings) - DIRECT - {'degradation_price_ratio'}
    require(not unknown, 'Unreviewed/inactive coordinate mapping: ' + ', '.join(sorted(unknown)))
    require(not {'degradation_price_ratio', 'degradation_price_usd_per_unit_fade'} <= set(settings),
            'Specify price or price ratio, not both')
    overrides = {'price_model': ARMS[arm]}
    for key, value in settings.items():
        require(not isinstance(value, bool), 'Boolean is not a numeric coordinate')
        v = float(value)
        require(math.isfinite(v), 'Nonfinite coordinate: ' + key)
        if key == 'degradation_price_ratio':
            require(v > 0, 'Price ratio must be positive')
            overrides['degradation_price_usd_per_unit_fade'] = v * base['degradation_price_usd_per_unit_fade']
        elif key == 'num_discharge_hours':
            require(v.is_integer(), 'Duration cannot be silently rounded')
            overrides[key] = int(v)
        else:
            if key in ('calendar_loss_scale', 'cycle_loss_scale', 'sigma_manufacturing_quality',
                       'vertical_temp_gradient_C', 'degradation_price_usd_per_unit_fade'):
                require(v >= 0, 'Negative coordinate: ' + key)
            overrides[key] = v
    check_discharge_capacity({**base, **overrides})
    require(all(math.isfinite(v) for v in overrides.values() if isinstance(v, (float, int))),
            'Mapped override is nonfinite')
    return overrides


def build_contract() -> dict:
    base, certificate = load_verified_baseline()
    reference_overrides = map_preparation_settings({}, base)
    require(all(base[k] == v for k, v in reference_overrides.items()), 'Reference mapping changes baseline')
    old_box = read_json(CODES / 'SAGE sensitivity/gp_redo_20260928/redo_box.json')
    old_price = old_box['coordinates']['degradation_price_usd_per_unit_fade']['bounds']
    price = base['degradation_price_usd_per_unit_fade']
    keys = sorted(DIRECT | set(INACTIVE) | {
        'calendar_model', 'cycle_model', 'charge_scheduler', 'SoH_EOL', 'capacity_kwh',
        'P_dis', 'P_ch', 'simulation_years', 'eta_charge_bol', 'eta_discharge_bol',
        'eta_charge_eol', 'eta_discharge_eol', 'lli_plateau_drop_v_at_eol',
        'resistance_growth_frac_at_eol',
    })
    return {
        'status': 'BASELINE_BOUND_PREPARATION_ONLY', 'execution_authorized': False,
        'bundle_relative_path': str(BUNDLE.relative_to(CODES)), 'bundle_sha256': EXPECTED,
        'calibration_report_sha256': digest(CALIBRATION / 'calibration.json'),
        'launch_gate_sha256': digest(CALIBRATION / 'LAUNCH_GATE.json'),
        'controller_audit_sha256': digest(PRODUCTION / 'controller/calibration_check.json'),
        'binding_script_sha256': digest(Path(__file__)),
        'reference_parameters': {k: base[k] for k in keys},
        'price_definition': certificate['definition'],
        'reference_mapping_exact': True,
        'discharge_energy_screen': 'passes at released retirement settings; not a whole scheduler test',
        'inactive_fields_in_old_box': sorted(set(old_box['coordinates']) & set(INACTIVE)),
        'old_price_bounds_contain_new_reference': old_price[0] <= price <= old_price[1],
        'old_price_bounds_are_adopted': False,
        'supported_direct_mapping_only': sorted(DIRECT | {'degradation_price_ratio'}),
        'mapping_decisions_pending': [
            'eta_bol co-set: preserve declared efficiency/thermal relationship and explicitly choose hardware treatment',
            'new calendar amplitude/time/shape directions and bounds',
            'cycling-shape normalization without unintended break-in rescaling, and depth-zero exposure constraints',
            'final candidate pool and paired omission pilot; twelve is a target, not a selected box',
            'horizon/censoring response definitions and GP sampling-variance protocol',
        ],
        'limits': ['No physical trajectory or GP executed.',
                   'No feasibility constants read from canonical SAGE/sage_params.csv.',
                   'A verified baseline does not authorize a design or validate all its overrides.'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=HERE / 'BASELINE_BINDING.json')
    args = parser.parse_args()
    report = build_contract()
    payload = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if args.out.exists() and args.out.read_text(encoding='utf-8') != payload:
        raise SystemExit('Existing binding differs; use a new output path and review the change')
    args.out.write_text(payload, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'output': str(args.out), 'simulation_launched': False}))
