"""G4.2 prefetch_determinism (tolerances.yaml P4.G4.2 prefetch_determinism; MERGE_SPEC v1.50 RT4, RT6, RT7, v1.59 RR4, D-118 / D-120 `loads`). Exact: abs 0.

Four runs of the W10 10k set in this process, each as the same two execute calls (36 steps, then 72 steps of 1200 s): (1) default; (2) the reader delayed
2 s per read (wrapper of the module attribute `parcels.gpu.device._device.read_record_host`, D-127 (1); called on the thread `parcels-kelp-prefetch`); (3) ring depth 3
(plan_device_memory wrapped to a budget just below the depth-4 total); (4) pageable staging (numba.cuda.pinned_array monkeypatched to raise). Per particle_id,
lon, lat, z (as uint64), kelp_status, failure_reason, state, elem equal the default run's bit for bit.
DEVIATION from "a 1-day W10 run (72 steps)", needed by the row's own test of the test: a run of 72 steps from t = 0 holds records 0 and 1 for its whole length
(both are cold loads at setup, RT6), so no bracket change occurs and the delayed run could not have late_count > 0. Here the window is 1.5 days (36 + 72 steps),
so the bracket changes to (1, 2) at t = 86400 s, where the delayed record 2 is late. Reported to the conductor as a contract note.
RT4  exactly one thread `parcels-kelp-prefetch` while a run executes; pageable fallback: the run completes, a WARNING names the failure, pinned is False
     (default: True); a reader exception is re-raised on the main thread (no silent fallback) naming a record.
RT6  cold loads at setup are idx_a then idx_b (loads begins 0, 1; cold >= 2); the delayed run has late_count > 0, late_total_s > 0; missing == 0 in every run;
     wait_s has one entry per step.
RT7  see above; `loads`: Counter(loads) == kelp_record_builds, every record of the window loaded once, plus at most RT3's next record.
"""
import functools
import gc
import logging
from collections import Counter

import numpy as np
import pytest

import p2lib
import parcels.gpu.device.interfaces as di
import _gpulib as G
import _g42lib as L

SEGMENTS = [36, 72]
N_STEPS = sum(SEGMENTS)
DELAY_S = 2.0


@functools.cache
def runs():
    out = {}
    sampler = L.ThreadSampler()
    out["default"] = L.run_set(None, SEGMENTS, L.fresh_tmp("g42_pf_def_"), patches=(sampler,))
    out["default"]["samples"] = list(sampler.samples)
    out["delayed"] = L.run_set(None, SEGMENTS, L.fresh_tmp("g42_pf_del_"), patches=(L.reader_hook(delay_s=DELAY_S),))
    out["depth3"] = L.run_set(None, SEGMENTS, L.fresh_tmp("g42_pf_d3_"), patches=(L.ring_depth_three(),))
    records = []

    class _Capture(logging.Handler):
        def emit(self, record):
            records.append(record)

    lg = logging.getLogger("parcels")
    h = _Capture(level=logging.WARNING)
    lg.addHandler(h)
    try:
        out["pageable"] = L.run_set(None, SEGMENTS, L.fresh_tmp("g42_pf_pg_"), patches=(L.pageable_only(),))
    finally:
        lg.removeHandler(h)
    out["pageable"]["warnings"] = [r.getMessage() for r in records]
    return out


def _same_as_default(name):
    r = runs()
    return L.differing_rows(r["default"]["host"], r[name]["host"], L.COLS)


@pytest.mark.parametrize("name", ["delayed", "depth3", "pageable"])
def test_rt7_run_equals_the_default_run_bit_for_bit_per_particle_id(name, record_property):
    r = runs()
    assert r["default"]["device_name"] == "cuda"
    rel = p2lib.release_set()
    h, _ = p2lib.separation(r["default"]["host"]["lon"], r["default"]["host"]["lat"], r["default"]["host"]["z"], rel[:, 0], rel[:, 1], rel[:, 2])
    assert float(np.median(h)) > 1.0, "the default run must have moved the particles"
    bad = _same_as_default(name)
    record_property("columns_compared", list(L.COLS))
    assert not bad, {c: ids[:5].tolist() for c, ids in bad.items()}


def test_rt6_the_delayed_run_has_late_records_so_the_comparison_can_fail():
    s = runs()["delayed"]["stats"]
    assert s.late_count > 0, "late_count == 0: the reader delay did not reach the reader or no bracket change was crossed (the test of the test, RR4)"
    assert s.late_total_s > 0.0 and s.late_max_s > 0.0 and s.late_max_s <= s.late_total_s + 1e-9


def test_rt6_no_run_misses_a_bracket_record_and_waits_are_reported_per_step():
    for name, r in runs().items():
        s = r["stats"]
        assert s.missing == 0, f"{name}: a bracket record was absent after the wait"
        assert len(s.wait_s) == N_STEPS and all(w >= 0.0 for w in s.wait_s), name
        assert s.cold >= 2, f"{name}: the first two records are cold loads"


def test_rt6_loads_begin_with_the_two_cold_loads_idx_a_then_idx_b_and_equal_the_builds(record_property):
    expected = G.window_records(0.0, G.DT, N_STEPS, "stop")
    nxt = G.next_record_after(0.0, G.DT, N_STEPS, "stop")
    for name, r in runs().items():
        loads = tuple(r["stats"].loads)
        record_property(f"loads_{name}", list(loads))
        assert loads[:2] == tuple(expected[:2]) == (0, 1), f"{name}: setup loads {loads[:2]}"
        want = Counter(expected)
        got = Counter(loads)
        extra = got - want
        assert not (want - got), f"{name}: records of the window not loaded: {want - got}"
        assert sum(extra.values()) <= 1 and (not extra or set(extra) == {nxt}), f"{name}: unexpected loads {dict(extra)} (RT3 next record {nxt})"
        assert got == Counter(r["builds"]), f"{name}: Counter(loads) != kelp_record_builds"


def test_rt4_exactly_one_reader_thread_runs_during_a_run():
    samples = runs()["default"]["samples"]
    assert len(samples) > 3
    counts = [s.count(L.READER_THREAD) for s in samples]
    assert max(counts) == 1, f"reader thread count during the run: max {max(counts)}"
    assert sum(1 for c in counts if c == 1) > 0


def test_rt4_pinned_staging_by_default_and_the_pageable_fallback_warns_and_reports_false():
    r = runs()
    assert r["default"]["stats"].pinned is True
    assert r["pageable"]["stats"].pinned is False
    assert any("pinned" in w.lower() or "page-locked" in w.lower() or "pageable" in w.lower() for w in r["pageable"]["warnings"]), r["pageable"]["warnings"]


def test_rt5_the_depth_three_run_really_had_depth_three():
    assert runs()["depth3"]["plan"].ring_depth == 3 and runs()["default"]["plan"].ring_depth == di.RING_DEPTH


def test_rt4_a_reader_exception_is_raised_on_the_main_thread_naming_a_record():
    # plain call first: a build without the run path fails here with the stub class, before the patch is entered
    assert di.resolve_device({"PARCELS_KELP_DEVICE": "cuda"}) == "cuda"
    # amended RT4 (iv), (v): failure planted at record 3, first read at the bracket change to (1, 2) at step 72, inside the second call of RR4's
    # protocol (36 + 72 steps)
    with pytest.raises(Exception) as e:
        L.run_set(None, SEGMENTS, L.fresh_tmp("g42_pf_fail_"), patches=(L.reader_hook(fail_at_record=3),))
    msg = str(e.value)
    try:
        assert "record 3" in msg, f"the error must name `record 3` (RT4 (iv)): {msg}"
    finally:
        # A14: the ExceptionInfo's traceback holds the frame of L.run_set and with it the failed set (and its reader thread, which only the
        # set's finalizer, the RL3 check or the exit handler stops, RT4 / RL2). Release the set explicitly so that no thread of this test
        # outlives it: drop the exception info (this frame is part of its traceback: a reference cycle), collect, close the readers (RL3).
        del e
        gc.collect()
        di.ensure_reader_threads_stopped()
