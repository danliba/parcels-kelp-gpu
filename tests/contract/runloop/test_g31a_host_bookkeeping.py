"""P4a G3.1a host_bookkeeping (tolerances.yaml P4a.G3.1a; MERGE_SPEC v1.63 SB1-SB3, OPEN-66 (a); input 10, human rule). CPU build, shared
host code (src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py). Exact count; times are reported, not gated.

SB3 scenario: W10 forcing, dt = 1200 s, 3 days = 216 steps, 10 particles active from t = 0, 1,000,000 particles queued for release at
day 9, no user kernel, `PARCELS_KELP_CAPACITY` = 256 (the SoA holds the active and the lookahead window, not the queue). numpy's
searchsorted, isin, sort, argsort, unique, concatenate and copy are wrapped to record the largest argument length of each call made
from a `parcels.kelp.*` module (the caller's module is read from the calling frame), and the ndarray methods copy / sort / argsort /
searchsorted are seen through a `sys.setprofile` hook on `c_call` events (their `__self__` is the array; the caller's frame is the
event's frame). An array argument counts by its size, a list / tuple of arrays (concatenate) by the sum of the sizes of its elements.
Limits: a function imported by name (`from numpy import isin`) bypasses the wrapper; nothing in the recorded steps may then be seen.

"Per step" is one `execute` call of one step: the first call (K3 setup, the HD2 (i) sync point, including the sort of the 10^6 release
times) is not recorded; calls 2..216 are, each is a step and the per-call work of `execute` is part of the step (CPU build: no sync
point). Gated: in every recorded step no recorded call has an argument of length >= 1,000,000 (G3.1a: count == 0).
Scenario B (SB1 (ii), SB2 (2), (3): "no `np.isin` against the queue per write, no copy of the queue per release write"): the same, with
20 more particles released at day 1.5 (their release writes happen inside the run); gated on every recorded step, release-write steps
included.
Reported (record_property): the mean host time per step at 10^4 and 10^6 queued, and their ratio (1.0 expected; not gated).
"""
import functools
import sys
import tempfile
import time

import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

BIG = 1_000_000
CAPACITY = 256
N_STEPS = 216
FUNCS = ("searchsorted", "isin", "sort", "argsort", "unique", "concatenate", "copy")
METHODS = {"copy", "sort", "argsort", "searchsorted"}


def _size(a) -> int:
    if isinstance(a, np.ndarray):
        return int(a.size)
    if isinstance(a, (list, tuple)):
        return int(sum(x.size if isinstance(x, np.ndarray) else 0 for x in a)) or len(a)
    return 0


class Recorder:
    def __init__(self):
        self.calls = []                                    # (function, largest argument length, caller "module:line") of the current step

    def wrap(self, name, fn):
        rec = self

        def wrapper(*args, **kw):
            f = sys._getframe(1)
            mod = f.f_globals.get("__name__", "")
            if mod.startswith("parcels.kelp"):
                n = max([_size(a) for a in args] + [_size(v) for v in kw.values()] + [0])
                rec.calls.append((f"np.{name}", n, f"{mod}:{f.f_lineno}"))
            return fn(*args, **kw)

        wrapper.__name__ = name
        return wrapper

    def profile(self, frame, event, arg):
        if event == "c_call":
            name = getattr(arg, "__name__", None)
            if name in METHODS:
                me = getattr(arg, "__self__", None)
                if isinstance(me, np.ndarray):
                    mod = frame.f_globals.get("__name__", "")
                    if mod.startswith("parcels.kelp"):
                        self.calls.append((f"ndarray.{name}", int(me.size), f"{mod}:{frame.f_lineno}"))


def _positions(n):
    rel = p2lib.release_set()
    k = np.arange(n) % len(rel)
    return rel[k, 0].copy(), rel[k, 1].copy(), rel[k, 2].copy()


def _scenario(queued: int, extra_release_s=()):
    """-> (lon, lat, z, t_s, n_active): 10 particles at t = 0, one per entry of extra_release_s at that time, `queued` at day 9."""
    n0, ne = 10, len(extra_release_s)
    lon, lat, z = _positions(n0 + ne + queued)
    t = np.concatenate([np.zeros(n0), np.asarray(extra_release_s, dtype=np.float64), np.full(queued, 9 * _rl.DAY)])
    return lon, lat, z, t


def _run(queued: int, extra_release_s=(), instrument=True):
    """One scenario run: first execute call (setup, not recorded), then 215 one-step calls with the recorder on.
    -> {"steps": [calls of step k], "step_s": [seconds of step k], "queue": Q at the end, "clock": ..., "active": ...}"""
    fs = p2lib.shared_fieldset()
    lon, lat, z, t = _scenario(queued, extra_release_s)
    pset = _rl.make_set(fs, lon, lat, z, t, parcels.Particle)
    rec = Recorder()
    originals = {n: getattr(np, n) for n in FUNCS}
    steps, secs = [], []
    with tempfile.TemporaryDirectory() as tmp, _rl.run_env(tmp, CAPACITY):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)                       # setup (K3), step 0: not recorded
        try:
            if instrument:
                for n in FUNCS:
                    setattr(np, n, rec.wrap(n, originals[n]))
                sys.setprofile(rec.profile)
            for _ in range(1, N_STEPS):
                rec.calls = []
                t0 = time.perf_counter()
                _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
                secs.append(time.perf_counter() - t0)
                steps.append(list(rec.calls))
        finally:
            sys.setprofile(None)
            for n, fn in originals.items():
                setattr(np, n, fn)
        clock = kio.kelp_run_clock(pset)
        q = kio.kelp_release_queue(pset)
        soa = ri.kelp_state(pset)
        active = int((soa.slot_state == ri.SlotState.ACTIVE).sum())
    return {"steps": steps, "step_s": secs, "queue": int(q.particle_id.size), "clock": clock, "active": active}


@functools.cache
def run_a_1e6():
    return _run(1_000_000)


@functools.cache
def run_a_1e4():
    return _run(10_000)


@functools.cache
def run_b_1e6():
    return _run(1_000_000, extra_release_s=[1.5 * _rl.DAY] * 20)


def _big(run):
    return [(k + 1, c) for k, calls in enumerate(run["steps"]) for c in calls if c[1] >= BIG]


def test_sb3_no_recorded_call_has_an_argument_of_a_million_or_more_between_release_writes(record_property):
    r = run_a_1e6()
    c = r["clock"]
    assert c.step_next == N_STEPS and r["queue"] == BIG and r["active"] == 10, (c, r["queue"], r["active"])
    assert len(r["steps"]) == N_STEPS - 1
    record_property("n_recorded_calls", sum(len(s) for s in r["steps"]))
    record_property("largest_argument_length", max([c[1] for s in r["steps"] for c in s] + [0]))
    big = _big(r)
    assert not big, f"{len(big)} calls with an argument of length >= {BIG} in steps 1..{N_STEPS - 1}; first: {big[:5]}"


def test_sb3_scenario_b_with_release_writes_inside_the_run_no_call_scales_with_the_queue(record_property):
    r = run_b_1e6()
    c = r["clock"]
    assert c.step_next == N_STEPS and r["queue"] == BIG, (c, r["queue"])
    assert r["active"] == 30, f"the 20 particles released at day 1.5 must be active at day 3 (active {r['active']})"
    record_property("largest_argument_length", max([c[1] for s in r["steps"] for c in s] + [0]))
    big = _big(r)
    assert not big, f"{len(big)} calls with an argument of length >= {BIG}; first: {big[:5]}"


def test_sb3_the_host_time_per_step_at_1e4_and_1e6_queued_is_reported(record_property):
    a, b = run_a_1e4(), run_a_1e6()
    assert a["queue"] == 10_000 and b["queue"] == BIG
    ta, tb = float(np.mean(a["step_s"])), float(np.mean(b["step_s"]))
    record_property("mean_step_s_1e4_queued", ta)
    record_property("mean_step_s_1e6_queued", tb)
    record_property("ratio_1e6_over_1e4", tb / ta)
    assert ta > 0.0 and tb > 0.0


def test_sb3_the_wrapper_sees_calls_from_parcels_kelp_modules():
    """The instrument itself: a call of np.searchsorted from a module named parcels.kelp.* is recorded, one from elsewhere is not;
    a 10^6-element ndarray.copy() from such a module is seen through the profile hook (guards the recorder against being blind)."""
    rec = Recorder()
    orig = np.searchsorted
    np.searchsorted = rec.wrap("searchsorted", orig)
    try:
        g = {"__name__": "parcels.kelp.run._fake", "np": np}
        exec("def f(a, v):\n    return np.searchsorted(a, v)\n", g)
        g["f"](np.arange(BIG), 5)
        assert [(c[0], c[1]) for c in rec.calls] == [("np.searchsorted", BIG)]
        rec.calls = []
        np.searchsorted(np.arange(BIG), 5)                    # called from this test module: not recorded
        assert rec.calls == []
        exec("def h(a):\n    return a.copy()\n", g)
        sys.setprofile(rec.profile)
        try:
            g["h"](np.arange(BIG))
        finally:
            sys.setprofile(None)
        assert [(c[0], c[1]) for c in rec.calls] == [("ndarray.copy", BIG)]
    finally:
        np.searchsorted = orig
