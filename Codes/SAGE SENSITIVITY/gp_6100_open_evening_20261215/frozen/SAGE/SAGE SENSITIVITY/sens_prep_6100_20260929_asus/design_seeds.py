"""Purpose-separated seeds, a seed inventory, and the mapped-coordinate holdout-overlap gate (Asus, 2026-09-29; FROM-DELL17-810).

The requirement adopted by the sensitivity lane after the seed collision of FROM-FAST-496 (a later holdout reused an adaptive round's
candidate-pool seed, so one holdout point equalled a training point): every stream is drawn from one numpy SeedSequence whose root
entropy is a hash of a declared label, not a calendar date, with a distinct spawn key per purpose; every integer seed a design uses is
recorded; a design is refused if any of its seeds equals a seed of an earlier design found in the repository; and a holdout is
refused, before any run, if any of its MAPPED coordinates (after snapping the duration) lies within a tolerance of a training point.

  purpose_seeds(label, purpose, n)   n distinct integers in [1, 2**31 - 1) for one purpose
  earlier_seeds()                    integer seeds of the earlier sensitivity designs found under SAGE/SAGE SENSITIVITY
  holdout_overlap(train, holdout)    smallest scaled distance from each holdout point to the training set; refuses at or below tol
  controls()                         known-bad and known-good cases for each of the three; run as a script to write CONTROLS_SEEDS.json
"""
from __future__ import annotations

import glob
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
COMPANION = HERE.parent
PURPOSES = ("pilot_background_seeds", "pilot_bootstrap", "campaign_train_design", "campaign_holdout_design", "campaign_fleet_seeds", "campaign_bootstrap")


def root_entropy(label: str) -> int:
    return int.from_bytes(hashlib.sha256(label.encode("utf-8")).digest()[:16], "big")


def purpose_seeds(label: str, purpose: str, n: int) -> list[int]:
    if purpose not in PURPOSES:
        raise ValueError(f"unknown purpose {purpose!r}; declared purposes are {PURPOSES}")
    ss = np.random.SeedSequence(entropy=root_entropy(label), spawn_key=(PURPOSES.index(purpose),))
    rng = np.random.default_rng(ss)
    out: list[int] = []
    while len(out) < n:
        s = int(rng.integers(1, 2**31 - 1))
        if s not in out:
            out.append(s)
    return out


def earlier_seeds() -> dict[str, set[int]]:
    """Integer seeds found in earlier design files: every *design*.csv with seed columns, and the old pilot design."""
    found: dict[str, set[int]] = {}
    for f in glob.glob(str(COMPANION / "**" / "*design*.csv"), recursive=True):
        try:
            d = pd.read_csv(f, nrows=200000)
        except Exception:
            continue
        cols = [c for c in d.columns if c in ("random_seed", "fleet_seed", "seed", "asset_seed", "lhs_seed", "design_seed")]
        if cols:
            found[str(Path(f).relative_to(COMPANION))] = {int(v) for c in cols for v in d[c].dropna().astype("int64")}
    pj = COMPANION / "_ops" / "selection_pilot_20260928" / "pilot_design.json"
    if pj.exists():
        j = json.loads(pj.read_text(encoding="utf-8"))
        found[str(pj.relative_to(COMPANION))] = {int(x["production_overrides"][k]) for x in j["jobs"] for k in ("random_seed", "fleet_seed")}
    found["literal seeds named in earlier drivers and relay entries"] = {20260806, 20260927, 20260928, 20261001, 20261002, 20261003, 202609280, 202609281, 202609290, 20260929, 43}
    return found


def check_against_earlier(seeds: list[int]) -> dict:
    old = earlier_seeds()
    hits = {src: sorted(set(seeds) & s) for src, s in old.items() if set(seeds) & s}
    return {"new_seeds": len(seeds), "earlier_sources": {k: len(v) for k, v in old.items()}, "collisions": hits, "passes": not hits}


def holdout_overlap(train: np.ndarray, holdout: np.ndarray, spans: np.ndarray, tol: float = 1e-9) -> dict:
    """Coordinates are the MAPPED physical values (duration snapped); each column is divided by its span before the distance."""
    t = np.asarray(train, float) / spans
    h = np.asarray(holdout, float) / spans
    d = np.sqrt(((h[:, None, :] - t[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
    bad = np.flatnonzero(d <= tol)
    return {"n_train": int(len(t)), "n_holdout": int(len(h)), "min_distance": float(d.min()), "tolerance": tol, "holdout_points_too_close": bad.tolist(), "passes": len(bad) == 0}


def controls() -> dict:
    a = purpose_seeds("control label", "campaign_train_design", 50)
    b = purpose_seeds("control label", "campaign_holdout_design", 50)
    c = purpose_seeds("control label", "campaign_train_design", 50)
    rng = np.random.default_rng(1)
    train = rng.random((200, 4))
    spans = np.ones(4)
    good = holdout_overlap(train, rng.random((20, 4)), spans)
    dup = np.vstack([rng.random((19, 4)), train[[37]]])
    bad = holdout_overlap(train, dup, spans)
    known_old = next(iter(earlier_seeds()["literal seeds named in earlier drivers and relay entries"]))
    return {"purpose_streams_differ": set(a).isdisjoint(b), "same_purpose_reproducible": a == c,
            "known_good_holdout_passes": good["passes"], "known_bad_holdout_refused": (not bad["passes"]) and bad["holdout_points_too_close"] == [19],
            "known_bad_seed_detected": not check_against_earlier([known_old])["passes"], "all_hold": None}


if __name__ == "__main__":
    c = controls()
    c["all_hold"] = all(v for k, v in c.items() if k != "all_hold")
    (HERE / "CONTROLS_SEEDS.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
    print(json.dumps(c, indent=1))
    sys.exit(0 if c["all_hold"] else 1)
