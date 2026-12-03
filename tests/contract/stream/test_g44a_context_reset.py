"""P5a G4.4a context_reset (tolerances.yaml P5a.G4.4a context_reset; MERGE_SPEC v1.77 AC3, P4-AUDIT I2-2). Metric: boolean (every case must hold).

Two CHILD processes, one per case (scripts/g44a_child.py --case a | b; the parent's context is closed first, GS2 / CX5; separate processes so that a defect in one case
cannot spoil the other) observe:
  A. a direct `current_context().reset()` of a live context: the frees queued after it are still queued (the pending-deallocation count of the memory manager's
     queue grows by the number of frees: the fork's `Context.reset` hook must not retire the live context's queues, so later frees are not dropped silently);
     the ledger's current_bytes tracks the allocations and returns to its pre-allocation value;
  B. the fork's close path (`numba.cuda.close()`, CX5's teardown): the queue of the closed context is retired (pending count 0), freeing an array that outlived the
     context raises nothing, the ledger returns to its pre-allocation value; no CUDA error is written to the child's stderr.
The pending count is read from `current_context().memory_manager.deallocations` (numba-cuda's `_PendingDeallocs`, `len` = pending frees); the contract names
"the pending deallocation count" without an accessor (reported as a question).
"""
import functools
import json
from pathlib import Path

import _streamlib as S

CHILD = Path(__file__).resolve().parent / "scripts" / "g44a_child.py"


@functools.cache
def child(case: str) -> dict:
    out = S.scratch(f"g44a_{case}_") / "child.json"
    r = S.run_child(CHILD, ["--case", case, "--out", out])
    data = json.loads(out.read_text()) if out.exists() else None
    return {**r, "data": data}


def _data(case: str):
    c = child(case)
    assert c["rc"] == 0 and c["data"] is not None, f"the child (case {case}) failed:\n{c['tail']}"
    assert "error" not in c["data"], f"the child (case {case}) raised:\n{c['data']['error']}"
    return c["data"]


def test_the_children_ran_to_the_end_and_wrote_every_observation():
    a, b = _data("a"), _data("b")
    for k in ("base", "a_pending_before_reset", "a_pending_after_reset", "a_pending_after_3_frees"):
        assert k in a, f"observation {k} missing: {a}"
    for k in ("base", "b_pending_before_close", "b_pending_after_close", "b_free_after_close", "b_current_after_close_and_free"):
        assert k in b, f"observation {k} missing: {b}"
    assert a["base"] == 0 and b["base"] == 0, "the ledger starts at 0 in a fresh process (AS4)"


def test_ac3_a_the_ledger_tracks_the_allocations_and_returns_to_its_pre_allocation_value():
    d = _data("a")
    assert d["a_after_alloc_1"] == d["base"] + d["nbytes"]
    assert d["a_current_with_3"] == d["base"] + 3 * d["nbytes"]
    assert d["a_current_after_frees"] == d["base"], "the ledger's current_bytes must return to its pre-allocation value after the frees"


def test_ac3_a_a_free_is_queued_before_the_reset_and_frees_after_a_direct_reset_are_still_queued(record_property):
    d = _data("a")
    record_property("pending_before_reset", d["a_pending_before_reset"])
    record_property("pending_after_reset", d["a_pending_after_reset"])
    record_property("pending_after_3_frees", d["a_pending_after_3_frees"])
    assert d["a_pending_before_reset"] >= 1, "a free of a device_alloc array must be pending in numba-cuda's queue (otherwise the case proves nothing)"
    assert d["a_pending_after_3_frees"] == d["a_pending_after_reset"] + 3, (
        f"after a direct current_context().reset() three further frees must be queued (pending {d['a_pending_after_reset']} -> "
        f"{d['a_pending_after_reset'] + 3}), got {d['a_pending_after_3_frees']}: the frees were dropped silently (a device memory leak)")


def test_ac3_b_the_close_path_retires_the_queue_and_a_free_after_it_raises_nothing_and_the_ledger_is_back(record_property):
    d = _data("b")
    c = child("b")
    record_property("pending_before_close", d["b_pending_before_close"])
    record_property("pending_after_close", d["b_pending_after_close"])
    assert d["b_pending_before_close"] >= 1, "a free must be pending before the close (otherwise the case proves nothing)"
    assert d["b_pending_after_close"] == 0, "the fork's close path must retire the closed context's deallocation queue"
    assert d["b_free_after_close"] == "ok", f"freeing an array that outlived the context raised: {d['b_free_after_close']}"
    assert d["b_current_after_close_and_free"] == d["base"], "the ledger's current_bytes must return to its pre-allocation value after the close path"
    assert "CUDA_ERROR" not in c["stderr"], f"a CUDA error was written to stderr:\n{c['stderr'][-1500:]}"


def test_ac3_c_a_new_context_after_the_close_works_and_the_ledger_is_back_reported(record_property):
    d = _data("b")
    record_property("c_pending_new_context", d.get("c_pending_new_context"))
    record_property("c_error", d.get("c_error"))
    assert "c_error" not in d, f"a new context after the close path failed: {d.get('c_error')}"
    assert d["c_current"] == d["base"]
