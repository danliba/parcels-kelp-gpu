"""Child process of tests/contract/stream/test_g44a_context_reset.py (P5a G4.4a; MERGE_SPEC v1.77 AC3, P4-AUDIT I2-2). Started by the test through
orchestra/bin/run under the GPU lock the suite's check.py run holds; it owns the only context of that time (GS2 / CX5). It asserts nothing: it writes one JSON
(--out) of observations and the test asserts.

One case per process (--case a | b), so that a defect of one case cannot spoil the other.
Case A, a direct reset of a live context that the fork did not initiate:
  1. allocate through `device_alloc` ("probe"), free (del + gc): numba-cuda queues the free in the memory manager's pending-deallocation queue
     (`current_context().memory_manager.deallocations`, a `_PendingDeallocs`; len = the pending count);
  2. `numba.cuda.current_context().reset()` directly (public numba API; the context stays alive);
  3. allocate three more arrays through `device_alloc` and free them: their frees must be queued again (the pending count grows by three: the fork's hook must
     not have retired the live context's queue, so that later frees are not dropped silently), and the ledger's current_bytes returns to its pre-allocation value.
Case B, the fork's close path (`numba.cuda.close()`, the CX5 teardown, which releases the primary context):
  4. one array alive, one freed (pending); close; the queue of the closed context is retired (its pending count is 0); freeing the array that outlived the context
     raises nothing; the ledger returns to its pre-allocation value.
  5. (reported, not gated) a new context after the close queues a free again.
"""
import argparse
import gc
import json
import sys
import traceback
from pathlib import Path

import numpy as np

import parcels.gpu.cuda  # noqa: F401  (the NumPy 2.5 shim of numba-cuda; no context)
import parcels.gpu.cuda.interfaces as ci

NB = 131072 * 8                                   # bytes of one probe array


def pending(ctx) -> int:
    return len(ctx.memory_manager.deallocations)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--case", required=True, choices=["a", "b"])
    a = ap.parse_args()
    out = {"nbytes": NB}
    try:
        from numba import cuda
        out["base"] = int(ci.device_memory_usage().current_bytes)

        if a.case == "a":
            case_a(out, cuda)
        else:
            case_b(out, cuda)
    except BaseException:                         # noqa: BLE001
        out["error"] = traceback.format_exc()
    Path(a.out).write_text(json.dumps(out))
    print(json.dumps(out))
    return 0


def case_a(out, cuda):
    if True:
        x = ci.device_alloc((131072,), np.float64, "probe")
        out["a_after_alloc_1"] = int(ci.device_memory_usage().current_bytes)
        ctx = cuda.current_context()
        del x
        gc.collect()
        out["a_pending_before_reset"] = pending(ctx)
        cuda.current_context().reset()
        ctx = cuda.current_context()
        out["a_pending_after_reset"] = pending(ctx)
        ys = [ci.device_alloc((131072,), np.float64, "probe") for _ in range(3)]
        out["a_current_with_3"] = int(ci.device_memory_usage().current_bytes)
        del ys
        gc.collect()
        out["a_pending_after_3_frees"] = pending(ctx)
        out["a_current_after_frees"] = int(ci.device_memory_usage().current_bytes)



def case_b(out, cuda):
    if True:
        z = ci.device_alloc((131072,), np.float64, "probe")
        w = ci.device_alloc((131072,), np.float64, "probe")
        ctx_b = cuda.current_context()
        q = ctx_b.memory_manager.deallocations
        del w
        gc.collect()
        out["b_pending_before_close"] = len(q)
        import parcels.gpu.device.interfaces as di  # RL4 (v1.80, D-213): the check, outside any try; if it raises, no close
        getattr(di, "ensure_reader_threads_stopped", lambda: None)()
        cuda.close()
        out["b_pending_after_close"] = len(q)
        try:
            del z
            gc.collect()
            out["b_free_after_close"] = "ok"
        except BaseException as e:                # noqa: BLE001
            out["b_free_after_close"] = f"{type(e).__name__}: {e}"
        out["b_current_after_close_and_free"] = int(ci.device_memory_usage().current_bytes)
        try:
            v = ci.device_alloc((131072,), np.float64, "probe")
            ctx_c = cuda.current_context()
            del v
            gc.collect()
            out["c_pending_new_context"] = pending(ctx_c)
            out["c_current"] = int(ci.device_memory_usage().current_bytes)
        except BaseException as e:                # noqa: BLE001
            out["c_error"] = f"{type(e).__name__}: {e}"


if __name__ == "__main__":
    sys.exit(main())
