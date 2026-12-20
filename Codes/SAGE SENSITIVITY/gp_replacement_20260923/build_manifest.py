# -*- coding: utf-8 -*-
"""Manifest for the GP replacement bundle (ticket 86, RESULT.md Section 10): sha256, size and mtime of every file under this
folder except the per-run archives of the campaigns, which are summarised by count and a hash of their sorted hashes.

Run from Codes:
  _env\\dv\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\build_manifest.py"
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BULK = ("evolving_runs", "market_runs", "static_replay_check", "evolving_smoke", "vintage_locate", "static_extension_runs", "static_extension_smoke", "remediation_smoke")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    files, bulk = {}, {}
    for root, dirs, names in os.walk(HERE):
        rel_root = Path(root).relative_to(HERE)
        top = rel_root.parts[0] if rel_root.parts else ""
        if top in BULK:
            continue
        for n in names:
            if n in ("manifest.json",) or n.endswith(".pyc"):
                continue
            p = Path(root) / n
            files[str((rel_root / n).as_posix())] = {"sha256": sha(p), "bytes": p.stat().st_size, "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))}
    for b in BULK:
        d = HERE / b
        if d.exists():
            hs = sorted(sha(p) for p in d.rglob("*") if p.is_file())
            bulk[b] = {"files": len(hs), "sha256_of_sorted_hashes": hashlib.sha256("".join(hs).encode()).hexdigest().upper()}
    out = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": os.environ.get("COMPUTERNAME", ""), "folder": str(HERE), "files": files, "bulk_folders": bulk}
    (HERE / "manifest.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"manifest: {len(files)} files hashed, bulk folders {json.dumps(bulk)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
