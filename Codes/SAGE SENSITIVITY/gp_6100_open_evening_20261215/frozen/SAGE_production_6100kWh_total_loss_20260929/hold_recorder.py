"""Observe-only recorder of the author calendar-hold branch (FROM-DELL17-761/763), installed into a loaded notebook namespace.

The frozen notebook (d3f910ef) returns accumulated calendar loss unchanged, without calling gasper_sigmoid_continue, when the
new stress-dependent asymptote is at or below the accumulated loss (cell 6, gasper_calendar_advance). This module wraps
gasper_calendar_advance and gasper_sigmoid_continue by name in the namespace, calls the originals unchanged and returns their
values unchanged, and classifies each calendar step as a HOLD when hours > 0, calendar_loss_scale != 0, it returned without
error, and the sigmoid continuation was not called inside it. Nothing in the physics is altered; the only cost is a flag.

Contexts, so that candidate forecast calls are never counted as realized operating hours:
  candidate_forecast            inside select_shared_day (the controller scoring candidate charge blocks on forecasts)
  schedule_planning_reference   inside build_shared_schedule but outside select_shared_day (the planning reference's own day)
  actual_reference              inside sage_simulate_trajectory (calibration's actual quality-one mean-rack module)
  preflight_reference           none of the above (preflight_asus.py advancing its planning reference directly)
For the three reference contexts every calendar step is one reference hour; hold spells (runs of consecutive hold hours) are
recorded with their start hour and length. The actual_reference hour counter restarts at each sage_simulate_trajectory call
(one per calibration iteration) and its spells are kept per call.
"""
from __future__ import annotations
import json
from pathlib import Path

REFERENCE_CONTEXTS = ("preflight_reference", "schedule_planning_reference", "actual_reference")


class HoldRecorder:
    def __init__(self) -> None:
        self.stack: list[str] = []
        self.counts: dict[str, dict[str, int]] = {}
        self.segments: list[dict] = []          # one per reference path: {"context", "index", "hours", "hold_hours", "spells": [[start, length], ...]}
        self._current: dict[str, dict] = {}
        self.trajectory_calls = 0
        self.schedule_calls = 0

    def _segment(self, ctx: str) -> dict:
        seg = self._current.get(ctx)
        if seg is None:
            seg = {"context": ctx, "index": len([s for s in self.segments if s["context"] == ctx]), "hours": 0, "hold_hours": 0, "spells": [], "_open": None}
            self.segments.append(seg); self._current[ctx] = seg
        return seg

    def _close(self, ctx: str) -> None:
        seg = self._current.pop(ctx, None)
        if seg is not None and seg["_open"] is not None:
            seg["spells"].append(seg["_open"]); seg["_open"] = None

    def record(self, hold: bool, hours: float) -> None:
        ctx = self.stack[-1] if self.stack else "preflight_reference"
        c = self.counts.setdefault(ctx, {"calendar_steps": 0, "hold_steps": 0})
        c["calendar_steps"] += 1; c["hold_steps"] += int(hold)
        if ctx in REFERENCE_CONTEXTS:
            seg = self._segment(ctx)
            h = seg["hours"]
            if hold:
                seg["hold_hours"] += 1
                if seg["_open"] is None:
                    seg["_open"] = [h, 1]
                else:
                    seg["_open"][1] += 1
            elif seg["_open"] is not None:
                seg["spells"].append(seg["_open"]); seg["_open"] = None
            seg["hours"] += 1

    def install(self, ns: dict) -> "HoldRecorder":
        orig_cal, orig_sig = ns["gasper_calendar_advance"], ns["gasper_sigmoid_continue"]
        flag = {"sig": False}
        rec = self

        def sig_wrap(*a, **k):
            flag["sig"] = True
            return orig_sig(*a, **k)

        def cal_wrap(*a, **k):
            names = ("loss", "hours", "temperature_kelvin", "soc", "sp", "quality")
            args = dict(zip(names, a)); args.update(k)
            outer = flag["sig"]; flag["sig"] = False
            out = orig_cal(*a, **k)
            sig_called = flag["sig"]; flag["sig"] = outer
            hold = float(args["hours"]) > 0 and float(args["sp"].calendar_loss_scale) != 0 and not sig_called
            rec.record(hold, float(args["hours"]))
            return out

        def ctx_wrap(fn, ctx, on_enter=None):
            def w(*a, **k):
                if on_enter:
                    on_enter()
                rec.stack.append(ctx)
                try:
                    return fn(*a, **k)
                finally:
                    rec.stack.pop()
                    if ctx in REFERENCE_CONTEXTS:
                        rec._close(ctx)
            return w

        def enter_traj():
            rec.trajectory_calls += 1

        def enter_sched():
            rec.schedule_calls += 1

        ns["gasper_calendar_advance"] = cal_wrap
        ns["gasper_sigmoid_continue"] = sig_wrap
        ns["select_shared_day"] = ctx_wrap(ns["select_shared_day"], "candidate_forecast")
        ns["build_shared_schedule"] = ctx_wrap(ns["build_shared_schedule"], "schedule_planning_reference", enter_sched)
        ns["sage_simulate_trajectory"] = ctx_wrap(ns["sage_simulate_trajectory"], "actual_reference", enter_traj)
        ns["_hold_recorder"] = self
        return self

    def report(self) -> dict:
        for ctx in list(self._current):
            self._close(ctx)
        segs = []
        for s in self.segments:
            spells = s["spells"]
            segs.append({"context": s["context"], "index": s["index"], "reference_hours": s["hours"], "hold_hours": s["hold_hours"], "n_spells": len(spells),
                         "longest_spell_hours": max((l for _, l in spells), default=0), "first_hold_hour": spells[0][0] if spells else None, "spells_start_length": spells})
        return {"method": "observe-only wrappers on gasper_calendar_advance and gasper_sigmoid_continue; a hold is a calendar step with hours > 0 and nonzero scale that returned without calling the sigmoid continuation",
                "counts_by_context": self.counts, "reference_segments": segs, "trajectory_calls": self.trajectory_calls, "schedule_calls": self.schedule_calls,
                "note": "candidate_forecast steps are the controller's scoring on forecasts and are not realized operating hours"}

    def write(self, path: Path) -> None:
        Path(path).write_text(json.dumps(self.report(), indent=1), encoding="utf-8")
