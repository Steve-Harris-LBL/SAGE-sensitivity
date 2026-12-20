# -*- coding: utf-8 -*-
"""Shared helpers for the revision-number wrappers of 2026-12-17 (DELL-17, subagent of the Sensitivity 16 session).

Nothing here computes a manuscript number. It provides:
  - path constants (repository-relative where written to records),
  - sha256 and import-by-path with a hash check (the October script must be the file the wrapper was written for),
  - make_dated_copy(): writes <name>_oe_20261217.py into this folder from an October script, applying exact text replacements
    (each must match exactly once) and recording the original's sha256 in a header and in DATED_COPIES.json,
  - differences(): nested comparison with a relative tolerance (the same rule as analysis/score_open_evening.py),
  - JSON pointer read/write (RFC 6901), so every value in NEW_VALUES.json is read back from its output file by code,
  - the family-result schema writer.

Family result schema (one FAMILY_RESULTS.json per family folder):
  {"family": str, "written": str, "machine": str,
   "controls": [{"script": repo path, "original_sha256": str, "wrapper": repo path, "october_inputs": str, "compared_against": [repo paths],
                 "values_compared": int, "mismatches": [str], "tolerance": str, "passed": bool, "note": str}],
   "records": [{"n": int, "status": "computed" | "needs_compute_elsewhere" | "skipped", "reason": str,
                "script": repo path of the October script, "wrapper": repo path, "derivation": str,
                "output_file": repo path, "json_path": RFC 6901 pointer into output_file,
                "control_script": the "script" key of the control that covers this value, "control_passed": bool,
                "october_value_same_derivation": value the same derivation gives on the October outputs,
                "units": str, "definition": str, "operating_condition": str, "printed_new": str, "note": str}]}
new_value, old_value and changed_at_printed_precision are filled by the assembler (assemble_oe_20261217.py), which reads new_value
from output_file at json_path.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent                       # .../dell_checks/revision_numbers_20261217
PKG = HERE.parent.parent                                     # gp_6100_open_evening_20261215
SENS = PKG.parent                                            # SAGE sensitivity
CODES = SENS.parent                                          # Codes
G = SENS / "gp_6100_total_loss_20260929"                     # October campaign
OPS = SENS / "_ops"
NEWHOME = PKG / "analysis" / "fit_open_evening"
NEWFITS = NEWHOME / "fits"
NEW_STRICT = "first_block_refit_tight_20261216_182959"
NEW_REG = "first_block_registered_rule_20261216_203711"
OCT_STRICT = "first_block_refit_tight_20261003_171442"
OCT_REG = "first_block_20261003_094347"
STAMP = "oe_20261217"


def rel(p) -> str:
    return str(Path(p).resolve().relative_to(CODES)).replace("\\", "/")


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def js(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def wjs(p, obj) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)) + "\n", encoding="utf-8")


def import_by_path(name: str, path, expected_sha: str | None = None):
    path = Path(path)
    if expected_sha is not None:
        got = sha(path)
        assert got == expected_sha, f"{path.name}: sha256 {got} is not {expected_sha}; the wrapper was written for another version"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_dated_copy(original, replacements: list[tuple[str, str]], expected_sha: str, dest_dir=None) -> Path:
    """Copy an October script to <dest_dir>/<stem>_oe_20261217.py with exact replacements, each of which must occur exactly once."""
    original = Path(original)
    got = sha(original)
    assert got == expected_sha, f"{original.name}: sha256 {got} is not {expected_sha}"
    text = original.read_text(encoding="utf-8")
    for old, new in replacements:
        c = text.count(old)
        assert c == 1, f"{original.name}: replacement target occurs {c} times: {old[:80]!r}"
        text = text.replace(old, new)
    dest_dir = Path(dest_dir or HERE)
    dest = dest_dir / f"{original.stem}_{STAMP}.py"
    head = (f"# DATED COPY ({STAMP}) of {rel(original)}\n# original sha256 {got}\n# Only the path constants listed in DATED_COPIES.json were changed; "
            f"every other line is the original's.\n")
    if text.startswith("# -*- coding"):
        first, rest = text.split("\n", 1)
        text = first + "\n" + head + rest
    else:
        text = head + text
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    reg = HERE / "DATED_COPIES.json"
    d = js(reg) if reg.exists() else {}
    d[rel(dest)] = {"original": rel(original), "original_sha256": got, "copy_sha256": sha(dest), "replacements": [{"old": o, "new": n} for o, n in replacements],
                    "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    wjs(reg, d)
    return dest


def differences(a, b, tol=1e-9, path="", skip=()) -> list:
    """Paths at which two nested results differ (numbers beyond a relative tolerance). Keys in `skip` are ignored at any depth."""
    if isinstance(a, dict) and isinstance(b, dict):
        ka, kb = set(a) - set(skip), set(b) - set(skip)
        return ([f"{path}: keys {sorted(ka ^ kb)}"] if ka != kb else []) + [x for k in sorted(ka & kb) for x in differences(a[k], b[k], tol, f"{path}/{k}", skip)]
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} and {len(b)}"]
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, tol, f"{path}[{i}]", skip)]
    if isinstance(a, bool) or isinstance(b, bool) or not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return [] if a == b else [f"{path}: {a!r} and {b!r}"]
    if a == b or (math.isnan(a) and math.isnan(b)):
        return []
    return [] if abs(a - b) <= tol * max(1.0, abs(a), abs(b)) else [f"{path}: {a!r} and {b!r}"]


def count_leaves(a, skip=()) -> int:
    if isinstance(a, dict):
        return sum(count_leaves(v, skip) for k, v in a.items() if k not in skip)
    if isinstance(a, (list, tuple)):
        return sum(count_leaves(v, skip) for v in a)
    return 1


def _esc(k) -> str:
    return str(k).replace("~", "~0").replace("/", "~1")


def pointer(*keys) -> str:
    return "".join("/" + _esc(k) for k in keys)


def get_pointer(obj, ptr: str):
    if ptr == "":
        return obj
    for raw in ptr.split("/")[1:]:
        k = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(obj, list):
            obj = obj[int(k)]
        else:
            obj = obj[k]
    return obj


def read_value(output_file: str, ptr: str):
    return get_pointer(js(CODES / output_file), ptr)


def family_header(family: str) -> dict:
    return {"family": family, "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node()}
