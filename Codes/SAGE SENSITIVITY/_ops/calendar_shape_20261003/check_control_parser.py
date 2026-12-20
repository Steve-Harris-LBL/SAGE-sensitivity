"""Read-only diagnosis of v2 results and preparation of bounded v3 controls."""
import json
from pathlib import Path
import run_dell_controls_v3 as control

HERE = Path(__file__).resolve().parent
freeze = control.prepare()
source = HERE/"dell_controls_v2/control_static_source"
adapter = HERE/"dell_controls_v2/control_static_adapter"
a = json.loads((source/"summary_control_static_source.json").read_text())
b = json.loads((adapter/"summary_control_static_adapter.json").read_text())
parser, real = control.classify_mismatches(b["overrides_not_in_effective_parameters"])
positive, negative = control.classify_mismatches({
    "known_parser_case": [0.11087338142096997, 0.1108733814209699],
    "known_wrong_value": [1.25, 1.3]})
assert set(positive) == {"known_parser_case"}
assert set(negative) == {"known_wrong_value"}
assert not real
ia = json.loads((source/"run_control_static_source/run_initialization.json").read_text())
ib = json.loads((adapter/"run_control_static_adapter/run_initialization.json").read_text())
assert ia["effective_parameters"] == ib["effective_parameters"]
assert control.digest(source/"fleet_control_static_source.csv") == control.digest(adapter/"fleet_control_static_adapter.csv")
report = control.audit_completed(source, freeze["tasks"][0], freeze)
control.write(HERE/"CONTROL_PARSER_DIAGNOSIS.json", {
    "machine": control.platform.node(), "status": "diagnosed",
    "failure": "v2 rejects any reported override mismatch, including the notebook parser's exact value",
    "adapter_summary_status": b["status"], "explained_exactly": parser,
    "unexplained": real, "known_good_control": positive, "known_bad_control": negative,
    "source_adapter_effective_parameter_dictionaries_equal": True,
    "source_adapter_fleet_sha256": report["fingerprints"]["fleet"],
    "source_saved_artifacts_rehashed": True,
    "remaining": "repeat adapter to capture missing forcing fingerprints; run both evolving controls",
    "controller_sha256": control.digest(HERE/"run_dell_controls_v3.py")})
print("Exact parser explains both differences; known-wrong value rejected; fleet and effective parameters identical; v3 prepared.")
