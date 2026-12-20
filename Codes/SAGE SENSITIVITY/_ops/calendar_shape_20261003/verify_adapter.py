"""Short algebra/source tests only: never run a schedule, fleet, or GP fit."""
from __future__ import annotations
import ast
import csv
import hashlib
import itertools
import json
import math
import platform
from pathlib import Path
from types import SimpleNamespace
import calendar_coordinates as cc

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
BUNDLE = ROOT / "SAGE_production_6100kWh_total_loss_20260929/asus_run2/calibration/calibrated_baseline"
PIN = "433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61"
PARAM_PIN = "3dab9e4ea34f92ca0f34e41aa4ddc1e801581c54f770d938afbbb115d67ad660"


def source_functions():
    assert hashlib.sha256((BUNDLE / "SAGE.ipynb").read_bytes()).hexdigest() == PIN
    assert hashlib.sha256((BUNDLE / "sage_params.csv").read_bytes()).hexdigest() == PARAM_PIN
    rows = list(csv.DictReader((BUNDLE / "sage_params.csv").open(encoding="utf-8-sig", newline="")))
    p = {r["name"]: float(r["value_float"]) for r in rows if r["dtype"] in ("float", "int")}
    nb = json.loads((BUNDLE / "SAGE.ipynb").read_text(encoding="utf-8"))
    tree = ast.parse("".join(nb["cells"][6]["source"]))
    names = {"gasper_anode_potential", "gasper_calendar_rates", "gasper_sigmoid_continue", "gasper_calendar_advance"}
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in selected} == names
    ns = {"math": math, "SAGEParams": object, "HOURS_PER_DAY": 24}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(BUNDLE / "SAGE.ipynb"), "exec"), ns)
    return p, ns


def check():
    p, ns = source_functions()
    rates, advance = ns["gasper_calendar_rates"], ns["gasper_calendar_advance"]
    ref = SimpleNamespace(**p)
    one = dict.fromkeys(cc.NAMES, 1.0)
    report = {"machine": platform.node(), "test_only": True, "notebook_sha256": PIN,
              "parameter_sha256": PARAM_PIN, "adapter_sha256": hashlib.sha256((HERE / "calendar_coordinates.py").read_bytes()).hexdigest(),
              "stress_grid": {"temperature_c": list(range(0, 61, 5)), "soc": [i / 20 for i in range(1, 20)]},
              "checks": {}, "max_relative_anchor_error": 0.0, "max_relative_slope_error": 0.0,
              "mapped_scenarios": 0, "stress_points_checked": 0}
    assert cc.to_overrides(one, p) == {k: p[k] for k in cc.CHANGED_KEYS}
    assert cc.anode_potential(cc.SOC0, p) == ns["gasper_anode_potential"](cc.SOC0, ref)
    report["checks"]["reference_scalars_exact"] = True
    report["checks"]["anode_anchor_equals_notebook"] = True
    def derivative(params, which):
        h = 0.001 if which == "T" else 0.00001
        if which == "T":
            return (math.log(rates(cc.T0_K+h, cc.SOC0, params)[0]) - math.log(rates(cc.T0_K-h, cc.SOC0, params)[0])) / (2*h)
        return (math.log(rates(cc.T0_K, cc.SOC0+h, params)[0]) - math.log(rates(cc.T0_K, cc.SOC0-h, params)[0])) / (2*h)
    dT0, dS0 = derivative(ref, "T"), derivative(ref, "SOC")
    report["source_local_log_q1_derivatives"] = {"per_kelvin": dT0, "per_soc_fraction": dS0}
    source_copy = p.copy()
    for values in itertools.product((0.8, 1.0, 1.25), repeat=4):
        coordinates = dict(zip(cc.NAMES, values))
        o = cc.to_overrides(coordinates, p)
        assert p == source_copy and set(o) == set(cc.CHANGED_KEYS)
        sp = SimpleNamespace(**{**p, **o})
        q1, _ = rates(cc.T0_K, cc.SOC0, sp)
        q10, _ = rates(cc.T0_K, cc.SOC0, ref)
        assert math.isclose(q1, q10, rel_tol=2e-13)
        for got, want in ((derivative(sp, "T"), values[2]*dT0), (derivative(sp, "SOC"), values[3]*dS0)):
            err = abs(got-want) / abs(want)
            report["max_relative_slope_error"] = max(report["max_relative_slope_error"], err)
            assert err < 2e-6
        for tc in report["stress_grid"]["temperature_c"]:
            for soc in report["stress_grid"]["soc"]:
                T = tc + 273.15
                q1, q3 = rates(T, soc, sp)
                q10, q30 = rates(T, soc, ref)
                assert q1 > 0 and q3 > 0 and math.isfinite(q1+q3)
                assert math.isclose(q3/q30, values[1], rel_tol=3e-13)
                if values[0] == values[2] == values[3] == 1.0:
                    got = q1*math.tanh((sp.gasper_q2*365)**q3/2)
                    want = q10*math.tanh((ref.gasper_q2*365)**q30/2)
                    error = abs(got-want)/want
                    report["max_relative_anchor_error"] = max(report["max_relative_anchor_error"], error)
                    assert error < 5e-13
                amplitude = (p["calendar_loss_scale"]/1.1)*q1
                for loss in (0, 0.1*amplitude, 0.999*amplitude, amplitude, 1.01*amplitude):
                    assert advance(loss, 0, T, soc, sp, 1.1) == loss
                    nxt = advance(loss, 24, T, soc, sp, 1.1)
                    assert math.isfinite(nxt) and nxt >= loss
                    if loss >= amplitude:
                        assert nxt == loss
                report["stress_points_checked"] += 1
        # Stress drop across the source hold boundary; accumulated damage retained.
        A1 = rates(303.15, 0.9, sp)[0]*p["calendar_loss_scale"]
        A2 = rates(293.15, 0.1, sp)[0]*p["calendar_loss_scale"]
        lowT, lowSOC, smallA = (303.15, 0.9, A1) if A1 < A2 else (293.15, 0.1, A2)
        largeA = max(A1, A2)
        loss = (smallA+largeA)/2
        assert advance(loss, 1, lowT, lowSOC, sp, 1.0) == loss
        report["mapped_scenarios"] += 1
    for bad in (0, float("nan"), 1.3):
        try:
            cc.to_overrides({**one, cc.NAMES[0]: bad}, p)
        except ValueError:
            pass
        else:
            raise AssertionError("Bad coordinate accepted")
    report["checks"].update(anchor_and_slope_tests=True, unchanged_source_dictionary=True,
        finite_positive_grid=True, source_hold_at_and_above_boundary=True,
        nondecreasing_and_zero_exposure=True, stress_drop_hold=True, bad_inputs_refused=True)
    # The inverse can round a value one representable step below the scaled
    # asymptote back to the unscaled asymptote. Record this source limitation
    # separately rather than widening the reference equality fixture.
    edges = []
    for label, params in (("source", ref), ("all_low", SimpleNamespace(**{**p, **cc.to_overrides(dict.fromkeys(cc.NAMES, 0.8), p)}))):
        for tc in report["stress_grid"]["temperature_c"]:
            for soc in report["stress_grid"]["soc"]:
                a = (params.calendar_loss_scale/1.1)*rates(tc+273.15, soc, params)[0]
                loss = math.nextafter(a, 0.0)
                try:
                    advance(loss, 24, tc+273.15, soc, params, 1.1)
                except ValueError as err:
                    edges.append({"variant": label, "temperature_c": tc, "soc": soc,
                                  "quality": 1.1, "loss": loss, "scaled_asymptote": a, "error": str(err)})
    report["near_boundary_source_precision_exceptions"] = edges
    report["near_boundary_exceptions_require_review"] = bool(edges)
    report["passed"] = True
    report["limits"] = "Algebra and source-function checks only. No scheduler, fleet, global plausibility, full stress envelope or runtime is verified."
    return report


if __name__ == "__main__":
    result = check()
    (HERE / "ADAPTER_CHECKS_DELL.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("passed", "mapped_scenarios", "stress_points_checked", "max_relative_anchor_error", "max_relative_slope_error")}))
