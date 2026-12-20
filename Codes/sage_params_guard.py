# -*- coding: utf-8 -*-
"""Validate sage_params.csv with the reader its consumers actually use.

WHY THIS EXISTS. On 2026-08-15 at 20:24 a resizing edit on DELL-17 wrote the
`capacity_kwh` comment unquoted. The comment contained commas, so that row
carried 13 fields against the header's 7. `pandas.read_csv` refuses a ragged
file outright, so `morris5_driver` could not import, and the fast machine's
duration triple died on launch at 20:43 and was not diagnosed until 21:03.
Twenty minutes and one campaign launch, from one unquoted string.

THE DEEPER FAULT WAS IN THE CHECKING, NOT THE WRITING. The fast machine DID
verify the file before launching, using `csv.reader`, which tolerates ragged
rows. It read `capacity_kwh = 7055`, reported healthy, and launched into a
file the real consumer would refuse. **A verification performed with a more
permissive reader than the consumer cannot produce the consumer's answer**,
which is the same defect as every other instrument failure this week: an
instrument that could not return the other result.

So this guard reads with pandas, exactly as the drivers do, and additionally
checks what pandas alone would not notice.

USE IT AFTER EVERY WRITE TO sage_params.csv, on either machine:

    python sage_params_guard.py                 # validate, exit 1 on failure
    python sage_params_guard.py --expect capacity_kwh=7055

and in code:

    from sage_params_guard import assert_params_healthy
    assert_params_healthy(expect={"capacity_kwh": 7055})

NOTE ON HOW IT FAILS. `assert_params_healthy` raises `SystemExit`, not a normal
exception, so a caller that wraps it in `except Exception` will NOT catch it
and the process stops. That is deliberate and correct for a pre-flight: a
corrupt parameter file must stop a launch rather than be handled. It does mean
this does not behave like an ordinary library call, which matters because both
machines now call it from inside their manifest builders. If you need the
problems as data rather than as a stop, call `check()` instead, which returns
a list of strings and raises nothing.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional

CODES = Path(__file__).resolve().parent
PARAMS_CSV = CODES / "SAGE" / "sage_params.csv"


def check(path: Path = PARAMS_CSV,
          expect: Optional[Dict[str, float]] = None) -> List[str]:
    """Return a list of problems. Empty list means healthy."""
    problems: List[str] = []

    # 1. THE CONSUMER'S OWN READER. This is the check that matters, because a
    #    file pandas refuses cannot be used by any driver, whatever else is
    #    true of it.
    try:
        import pandas as pd
        df = pd.read_csv(path)
    except Exception as e:  # noqa: BLE001
        problems.append(f"pandas.read_csv REFUSES the file, so no driver can "
                        f"import it: {type(e).__name__}: {str(e)[:200]}")
        return problems  # nothing else is meaningful

    # 2. Field counts, which pandas may silently absorb where csv.reader
    #    reports them as merely different.
    with path.open(newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.reader(fh) if r]
    if not rows:
        problems.append("file is empty")
        return problems
    width = len(rows[0])
    ragged = [(i + 1, len(r)) for i, r in enumerate(rows) if len(r) != width]
    if ragged:
        problems.append(
            f"{len(ragged)} row(s) do not have the header's {width} fields: "
            + ", ".join(f"line {ln} has {n}" for ln, n in ragged[:5])
            + (" ..." if len(ragged) > 5 else "")
            + ". A comment containing a comma must be quoted at write time.")

    if len(df.columns) != width:
        problems.append(f"pandas sees {len(df.columns)} columns, the raw file "
                        f"has {width}")

    # 3. Duplicate parameter names, which would make the winner depend on the
    #    reader rather than on the file.
    names = [r[0] for r in rows[1:]]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        problems.append(f"duplicate parameter rows: {dupes}")

    # 4. Values the caller asserts. A guard that only checks structure would
    #    pass a well-formed file carrying the wrong number.
    if expect:
        by_name = {r[0]: r for r in rows[1:]}
        for k, want in expect.items():
            if k not in by_name:
                problems.append(f"expected parameter {k!r} is absent")
                continue
            raw = by_name[k][2].strip()
            try:
                got = float(raw)
            except ValueError:
                problems.append(f"{k}: value {raw!r} is not numeric")
                continue
            if abs(got - float(want)) > 1e-9:
                problems.append(f"{k}: file has {got!r}, expected {want!r}")

    return problems


def assert_params_healthy(path: Path = PARAMS_CSV,
                          expect: Optional[Dict[str, float]] = None) -> None:
    problems = check(path, expect)
    if problems:
        raise SystemExit("sage_params.csv FAILED validation:\n  - "
                         + "\n  - ".join(problems))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--path", default=str(PARAMS_CSV))
    ap.add_argument("--expect", action="append", default=[],
                    metavar="NAME=VALUE",
                    help="assert a parameter's value; repeatable")
    a = ap.parse_args()

    expect = {}
    for item in a.expect:
        if "=" not in item:
            print(f"bad --expect {item!r}, want NAME=VALUE")
            return 2
        k, v = item.split("=", 1)
        expect[k.strip()] = float(v)

    p = Path(a.path)
    problems = check(p, expect or None)
    print(f"checking {p} with pandas, the reader the drivers use")
    if expect:
        print(f"asserting {expect}")
    if problems:
        print(f"\nFAILED, {len(problems)} problem(s):")
        for x in problems:
            print(f"  - {x}")
        return 1
    import pandas as pd
    df = pd.read_csv(p)
    print(f"\nPASSED: {len(df)} rows, {len(df.columns)} columns, no ragged "
          f"rows, no duplicate names"
          + (", asserted values match" if expect else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
