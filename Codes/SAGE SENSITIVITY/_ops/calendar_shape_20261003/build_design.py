"""Prepare a reviewable design, never execute fleets or change live dependencies."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import calendar_coordinates as cc

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
PREP = ROOT / "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus"


def seed(purpose):
    return int.from_bytes(hashlib.sha256(("calendar_shape_screen_20261003:"+purpose).encode()).digest()[:4], "big")


def build():
    sys.path.insert(0, str(PREP))
    from sens_driver_6100 import fixed_settings
    spec = importlib.util.spec_from_file_location("calendar_screen_binding", PREP / "binding_6100.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    source, _ = b.load_verified_baseline()
    base = dict(container_baseline=25, num_discharge_hours=4, vertical_temp_gradient_C=5,
                calendar_loss_scale=1, sigma_manufacturing_quality=0.02,
                degradation_price_ratio=1, eta_bol=0.95, **b.cycling_reference(source))
    backgrounds = {
        "reference": base,
        "cool_short_low_scales": {**base, "container_baseline": 20, "num_discharge_hours": 2,
            "vertical_temp_gradient_C": 1, "calendar_loss_scale": 0.5, "cycle_anchor_ratio": 0.5,
            "degradation_price_ratio": 2, "eta_bol": 0.97},
        "warm_long_high_scales": {**base, "container_baseline": 30, "num_discharge_hours": 4,
            "vertical_temp_gradient_C": 9, "calendar_loss_scale": 2, "cycle_anchor_ratio": 2,
            "degradation_price_ratio": 0.5, "eta_bol": 0.945},
        "mixed": {**base, "container_baseline": 22.5, "num_discharge_hours": 3,
            "vertical_temp_gradient_C": 9, "calendar_loss_scale": 1.5, "cycle_anchor_ratio": 0.75,
            "cycle_exponent": 1.5, "cycle_depth_slope": 1.25, "sigma_manufacturing_quality": 0.2,
            "degradation_price_ratio": 0.5, "eta_bol": 0.96},
    }
    one = dict.fromkeys(cc.NAMES, 1.0)
    variants = {"source_shape": one}
    for key in cc.NAMES:
        variants[key+"_low"] = {**one, key: 0.8}
        variants[key+"_high"] = {**one, key: 1.25}
    for label, values in (
        ("joint_all_low", [0.8]*4), ("joint_all_high", [1.25]*4),
        ("joint_time_high_stress_low", [1.25, 1.25, 0.8, 0.8]),
        ("joint_time_low_stress_high", [0.8, 0.8, 1.25, 1.25]),
    ):
        variants[label] = dict(zip(cc.NAMES, values))
    jobs = []
    for name, settings in backgrounds.items():
        for arm in ("static", "evolving"):
            operating, mapping = b.map_settings(settings, source, arm, allow_proposed=True)
            assert mapping["discharge_energy_screen"]["passes"]
            for label, cal in variants.items():
                overrides = {**operating, **cc.to_overrides(cal, source),
                             **fixed_settings(100, 25, seed(name+":environment"), seed(name+":modules"))}
                jobs.append({"run_name": f"cal_{name}_{arm}_{label}", "background": name, "arm": arm,
                             "variant": label, "coordinates": {**settings, **cal}, "overrides": overrides,
                             "bootstrap_seed": seed(name+":"+arm+":bootstrap"), "mapping_report": mapping,
                             "purpose": "calendar_shape_screen", "label": "TRANSFER_SCENARIO_SCREEN_NOT_SOURCE_UNCERTAINTY"})
    assert len(jobs) == 104 and len({j["run_name"] for j in jobs}) == 104
    seeds = [seed(n+":"+p) for n in backgrounds for p in ("environment", "modules")]
    assert len(set(seeds)) == 8
    out = {"status": "DRAFT_REVIEW_REQUIRED", "user_authorized": True, "launch_ready": False,
           "machine_allocation": "Asus default; Dell bounded overflow only after headroom and cross-machine controls",
           "bundle": str(b.BUNDLE.relative_to(ROOT)).replace("\\", "/"), "bundle_sha256": b.EXPECTED,
           "adapter_sha256": hashlib.sha256((HERE / "calendar_coordinates.py").read_bytes()).hexdigest(),
           "protocol_sha256": hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest(),
           "backgrounds": backgrounds, "variants": variants, "jobs": jobs,
           "production_fleets": len(jobs), "modules_per_fleet": 100,
           "control_fleets": 4, "modules_per_control": 5,
           "estimate_hours_at_validation_rate": len(jobs)*44/710,
           "controls": "Source driver versus extension all-one mapping at reference background, both arms; independent fresh output directories.",
           "remaining_gates": ["concrete code/design second read", "Asus seed collision and stream checks",
               "executed overrides in planning and aging", "measured operational stress envelope and derivative signs",
               "source/adapter control fleets", "frozen scorer and manifest", "resource allocation and ownership"]}
    return out


if __name__ == "__main__":
    out = build()
    (HERE / "DESIGN_DRAFT.json").write_text(json.dumps(out, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("status", "production_fleets", "control_fleets", "estimate_hours_at_validation_rate")}))
