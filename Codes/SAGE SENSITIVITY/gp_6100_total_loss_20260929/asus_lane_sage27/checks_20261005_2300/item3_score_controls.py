"""After check 3: score the three control continuations too (they did not all stop at once), with the same scorer as the limit models.
Adds ITEM3_CONTROLS_SCORED.json; changes nothing already written."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import item3_optimizer_continuation as m  # noqa: E402
conts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(m.OUT.glob("continuation_*.json"))]
ctrl = [dict(c, kind="limit") for c in conts if c["kind"] == "control"]   # relabel only in memory so score_models takes them
res = m.score_models(ctrl)
(m.OUT / "ITEM3_CONTROLS_SCORED.json").write_text(json.dumps({"written": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "the three control continuations scored like the limit models", "models": res}, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps({k: {"gain": e["gain_over_saved_kept"], "ranks_changed": e["point_ranks_changed"], "largest_effect_change": e["largest_relative_effect_change"], "holdout": [e["saved"]["holdout"]["rmse_over_sd"], e["continued"]["holdout"]["rmse_over_sd"]]} for k, e in res.items()}, indent=1))
