"""Child process of tests/contract/gpu/test_g42e_reader_lifetime.py (P5a G4.2e; MERGE_SPEC v1.80 T1 and T5). It asserts nothing: it writes one JSON
(--out, flushed and closed before main returns) of observations; the test asserts.

  python g42e_child.py --mode stuck    --out FILE   T1: a reader thread made to block through the read_record_host seam (RT4 (iii)); no library code is
                                                    instrumented and no logging fixture is used (D-211: the `parcels` handler is ordinary test code)
  python g42e_child.py --mode wrappers --out FILE   T5: the fork's Device.reset / Context.reset wrappers without a reader thread (RL7 (3), (8))

Environment as the suite's other children: PARCELS_KELP_DEVICE = cuda (set by the parent); the parent's context is closed before the child starts (GS2).

The function `run_stuck` closes the context on purpose, inside lambdas, to observe the refusal (RL7): test_g42e's T3 scan exempts that one function (named
there); every other close in this file is preceded by the check, outside any try.
"""
import argparse
import gc
import json
import logging
import sys
import tempfile
import threading
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # tests/contract/gpu (_gpulib)
sys.path.insert(0, str(HERE.parents[1]))              # tests/contract (p2lib, p0lib)

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)
import _gpulib as G  # noqa: E402
import p2lib  # noqa: E402

READER = "parcels-kelp-prefetch"
SEGMENTS = (36, 72)                                   # RR4's protocol: two execute calls from t = 0
W1 = ("changes nothing except that it refuses a reset while a KELP reader thread is alive or stuck: it calls "
      "parcels.gpu.device.interfaces.ensure_reader_threads_stopped() first and, if that raises, propagates the RuntimeError "
      "without resetting; otherwise it behaves exactly as before (MERGE_SPEC v1.77 AC3, v1.80 RL7; D-216)")


class Capture(logging.Handler):
    def __init__(self):
        super().__init__(level=0)
        self.records = []

    def emit(self, record):
        self.records.append(record)

    def snapshot(self):
        return [{"level": r.levelname, "levelno": r.levelno, "message": r.getMessage()} for r in self.records]


def attempt(fn):
    try:
        fn()
        return {"raised": False}
    except BaseException as e:                        # noqa: BLE001
        return {"raised": True, "type": type(e).__name__, "message": str(e)}


def reader_threads():
    return [{"name": t.name, "ident": t.ident, "alive": t.is_alive()} for t in threading.enumerate() if t.name == READER and t.is_alive()]


def make_set(n=None):
    rel = p2lib.release_set()
    if n is not None:
        rel = rel[:n]
    return p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])


def execute(pset, steps):
    import parcels.kelp.run.interfaces as ri
    pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=float(steps) * G.DT, verbose_progress=False)


def currsize():
    try:
        from numba.cuda.dispatcher import CUDADispatcher
        return int(CUDADispatcher.configure.cache_info().currsize)
    except Exception as e:                            # noqa: BLE001
        return f"{type(e).__name__}: {e}"


# ------------------------------------------------------------------------------------------------------- T1
def run_stuck(out):
    """RR4's protocol on the RT4 test's set with record 3's read blocked; the set is dropped; the readings of RL2, RL3, RL5, RL7."""
    import parcels.gpu.cuda._context as ctxmod
    import parcels.gpu.cuda.interfaces as ci
    import parcels.gpu.device.interfaces as di
    from numba import cuda

    di.resolve_device({di.DEVICE_ENV: "cuda"})
    import parcels.gpu.device._device as dev

    entered, never = threading.Event(), threading.Event()
    orig = dev.read_record_host

    def patched(*a, **k):                             # the contracted per-read seam (RT4 (iii)), called positionally on the reader thread
        record = k["record"] if "record" in k else a[1]
        if int(record) == 3:
            entered.set()
            never.wait()                              # never set: this read never ends
        return orig(*a, **k)

    dev.read_record_host = patched
    cap = Capture()
    logging.getLogger("parcels").addHandler(cap)
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        pset = make_set()
        for n in SEGMENTS:
            execute(pset, n)
        out["entered"] = bool(entered.wait(600.0))
        del pset
        gc.collect()                                  # RL2: the 120 s join, then the ERROR
        out["records_after_gc"] = cap.snapshot()
        out["threads_after_gc"] = reader_threads()
        out["check"] = attempt(di.ensure_reader_threads_stopped)               # RL3 (1): raises at once

        ctx = cuda.current_context()
        queues = (ctx.deallocations, ctx.memory_manager.deallocations)
        before = {"resets": int(ctxmod._HOOK["resets"]), "currsize": currsize(), "retired": [hasattr(q, "_parcels_retired") for q in queues]}
        out["close"] = attempt(lambda: cuda.close())                            # RL7: refused (D-216)
        out["reset"] = attempt(lambda: cuda.current_context().reset())          # RL7: refused as well
        after = {"resets": int(ctxmod._HOOK["resets"]), "currsize": currsize(), "retired": [hasattr(q, "_parcels_retired") for q in queues]}
        out["before"], out["after"] = before, after

        def probe():
            b = int(ci.device_memory_usage().current_bytes)
            try:
                a = ci.device_alloc((1_000_000,), np.uint8, "probe")
            except BaseException as e:                # noqa: BLE001
                return {"error": f"{type(e).__name__}: {e}", "before": b}
            r = {"before": b, "after": int(ci.device_memory_usage().current_bytes)}
            del a
            return r

        out["probe"] = probe()

        b = int(ci.device_memory_usage().current_bytes)
        holder = {}

        def new_set():
            holder["pset"] = make_set(10)
            execute(holder["pset"], 1)

        out["new_set"] = attempt(new_set)             # RL5: refused at its first execute
        out["new_set"]["bytes_before"] = b
        out["new_set"]["bytes_after"] = int(ci.device_memory_usage().current_bytes)
        holder.clear()
    out["records_final"] = cap.snapshot()
    out["threads_final"] = reader_threads()


# ------------------------------------------------------------------------------------------------------- T5
def norm(s):
    return " ".join(str(s).split())


def docs(out):
    import parcels.gpu.cuda._context as ctxmod
    from numba.cuda.cudadrv import driver as drv
    d = {"w1_in_install_reset_hook": W1 in (ctxmod.install_reset_hook.__doc__ or "")}       # byte-exact (D-219), no whitespace normalising
    for name, fn in (("device_reset", drv.Device.reset), ("context_reset", drv.Context.reset)):
        wrapped = getattr(fn, "__wrapped__", None)
        orig_doc = getattr(wrapped, "__doc__", None)
        d[f"w1_in_{name}"] = W1 in (fn.__doc__ or "")
        d[f"{name}_doc_starts_with_original"] = True if orig_doc is None else norm(fn.__doc__ or "").startswith(norm(orig_doc))
        d[f"{name}_hook"] = getattr(fn, "_parcels_hook", False) is True
        d[f"{name}_wrapped_once"] = wrapped is not None and not getattr(wrapped, "_parcels_hook", False)
    out["docs"] = d


def sequence(out, tag):
    """S1-S3 of T5 (ii), with ctx taken before S1."""
    import parcels.gpu.cuda._context as ctxmod
    import parcels.gpu.cuda.interfaces as ci
    import parcels.gpu.device.interfaces as di
    from numba import cuda
    from numba.cuda.cudadrv import driver as drv

    ctx = drv.driver.devices[0].primary_context
    queues = (ctx.deallocations, ctx.memory_manager.deallocations)

    def retired():
        return [getattr(q, "_parcels_retired", False) is True for q in queues]

    r = {}
    r0 = int(ctxmod._HOOK["resets"])
    r["s1_return_none"] = cuda.current_context().reset() is None
    r["s1_resets_delta"] = int(ctxmod._HOOK["resets"]) - r0
    r["s1_currsize"] = currsize()
    r["s1_retired"] = retired()
    di.ensure_reader_threads_stopped()                # RL4: the check, outside any try, before the close
    r1 = int(ctxmod._HOOK["resets"])
    r["s2_return_none"] = cuda.close() is None
    r["s2_resets_delta"] = int(ctxmod._HOOK["resets"]) - r1
    r["s2_retired"] = retired()
    b = int(ci.device_memory_usage().current_bytes)
    p = ci.device_alloc((1_000_000,), np.uint8, "probe2")
    r["s3_delta"] = int(ci.device_memory_usage().current_bytes) - b
    del p
    gc.collect()
    out[tag] = r


def run_wrappers(out):
    import parcels.gpu.cuda.interfaces as ci
    import parcels.gpu.device.interfaces as di

    cap = Capture()
    logging.getLogger("parcels").addHandler(cap)
    probe = ci.device_alloc((1_000_000,), np.uint8, "probe")      # creates the context and installs the hook
    del probe
    gc.collect()
    docs(out)
    out["a_threads"] = reader_threads()
    out["a_check"] = attempt(di.ensure_reader_threads_stopped)
    out["a_seq_error"] = None
    try:
        sequence(out, "a")
    except BaseException:                             # noqa: BLE001
        out["a_seq_error"] = traceback.format_exc()
    out["b_error"] = None
    try:
        with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
            pset = make_set(10)
            execute(pset, 36)                         # a reader thread starts (RT4); record 3 is never read (RT4 (v))
            out["b_threads_while_alive"] = reader_threads()
            del pset
            gc.collect()
        out["b_threads_after"] = reader_threads()
        out["b_check"] = attempt(di.ensure_reader_threads_stopped)
        sequence(out, "b")
    except BaseException:                             # noqa: BLE001
        out["b_error"] = traceback.format_exc()
    out["bad_records"] = [r for r in cap.snapshot() if r["levelno"] >= logging.WARNING and READER in r["message"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["stuck", "wrappers"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = {"mode": a.mode}
    try:
        (run_stuck if a.mode == "stuck" else run_wrappers)(out)
    except BaseException:                             # noqa: BLE001
        out["error"] = traceback.format_exc()
    with open(a.out, "w") as f:
        f.write(json.dumps(out))
        f.flush()
    sys.stdout.flush()
    sys.stderr.flush()


if __name__ == "__main__":
    main()                                            # returns from main: with a stuck thread the exit handler ends the process with status 70 (RL6)
