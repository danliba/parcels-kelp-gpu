"""Re-activation of the primary context after ``numba.cuda.close()`` in the same process (P4-B2a2, D-131 item 3).

numba-cuda 0.30.4 with cuda-core 1.2.2: ``numba.cuda.close()`` in the main thread releases numba's retain of the
primary context and resets it (``Device.reset``: ``cuDevicePrimaryCtxRelease`` + ``cuDevicePrimaryCtxReset``). The
next use of the device re-creates numba's context through cuda.core's ``Device.set_current()``, but the cuda.core
Device singleton still counts itself initialised and keeps its old ``Context``: the primary context is not retained
again, numba pushes the (now inactive) handle and the first driver call fails with
``CUDA_ERROR_CONTEXT_IS_DESTROYED`` (``cuMemGetInfo`` in ``Context.prepare_for_use``).

``ensure_live_context`` retains the primary context once more (``cuDevicePrimaryCtxRetain`` re-activates it; the
CUcontext value is the same) and hands it to numba as the device's primary context, which numba then pushes and
prepares as usual. numba's next ``close()`` releases that retain, so the retain count stays balanced. It acts only in
exactly that state (numba knows the device, holds no primary context, no context is current on the thread); in a
fresh process, or while a context is live, it does nothing. Importing this module imports no numba and creates no
context (v1.53 CX2).
"""
from __future__ import annotations

import sys
import threading
import weakref

_LOCK = threading.Lock()


def ensure_live_context(devnum: int = 0) -> bool:
    """Re-activate device ``devnum``'s primary context if numba closed it earlier in this process.

    Returns True if a context was re-activated, False if nothing had to be done."""
    if "numba.cuda" not in sys.modules:
        return False
    from numba.cuda.cudadrv.driver import Context, driver

    with _LOCK:
        dev = getattr(driver, "devices", {}).get(devnum)
        if dev is None or dev.primary_context is not None:
            return False                    # numba never used the device, or its context is live
        if threading.current_thread() is not threading.main_thread():
            return False                    # close() destroys contexts only in the main thread
        core = getattr(dev, "_dev", None)
        old = getattr(core, "_context", None)
        if not getattr(core, "_has_inited", False) or old is None:
            return False                    # cuda.core not initialised yet: numba's own first-use path is correct
        if int(driver.cuCtxGetCurrent()) != 0:
            return False                    # a context is current: leave the thread's stack alone
        handle = driver.cuDevicePrimaryCtxRetain(dev.id)
        if int(handle) != int(old.handle):  # not the state described above: undo, let numba handle it
            driver.cuDevicePrimaryCtxRelease(dev.id)
            return False
        dev.primary_context = Context(weakref.proxy(dev), handle)
        return True


# ================================================================================ kernel reload after a close (D-134 (2))
_BOUND: dict = {}
_RETIRED: list = []          # loaded functions / ObjectCode of closed contexts, kept alive on purpose (host memory only)


def live_kernel(disp):
    """``disp`` (a ``cuda.jit`` kernel dispatcher) ready to launch in the current context: the one helper every kernel
    launch of ``parcels.gpu.cuda`` goes through (step, hook-step, find, probe, W, record-W and RNG kernels; P4-B2c2).

    numba-cuda caches a kernel's loaded CUfunction per device id (``CUDACodeLibrary._cufunc_cache``), not per context:
    after ``numba.cuda.close()`` in this process (the test harness closes the parent's context before a child process,
    CX5) the next context gets the old, unloaded function and the launch fails with CUDA_ERROR_INVALID_HANDLE. When the
    current context is not the one this dispatcher was last launched in, its cached functions are dropped and each
    cached cuda.core ObjectCode (it keeps the library loaded into the closed context; using it segfaults) is replaced by
    a new ObjectCode of the same bytes, so the module is loaded again into the current context. Nothing is recompiled.
    (Written by P4-B2b as ``_wdev.live_kernel``; moved here so that every kernel shares it.)"""
    from numba import cuda

    ensure_live_context()
    ctx = cuda.current_context()
    ref = _BOUND.get(id(disp))
    seen = ref() if callable(ref) else ref
    if seen is not ctx:
        for ov in list(disp.overloads.values()):
            lib = getattr(ov, "_codelibrary", None)
            cache = getattr(lib, "_cufunc_cache", None)
            if cache:
                # never finalized: the closed context's reset() has already unloaded their modules, and the module
                # finalizer of a dropped function would queue a second cuLibraryUnload of that handle, which
                # segfaults when the old context's deallocation queue is flushed (gpu seq 65)
                _RETIRED.append(dict(cache))
                cache.clear()
            cubins = getattr(lib, "_cubin_cache", None)
            for cc, oc in list((cubins or {}).items()):
                kind = getattr(oc, "code_type", None)
                make = getattr(type(oc), f"from_{kind}", None) if isinstance(kind, str) else None
                if make is not None:
                    _RETIRED.append(oc)             # same reason: the old ObjectCode is never finalized
                    cubins[cc] = make(oc.code, name=oc.name, symbol_mapping=oc.symbol_mapping)
        try:
            _BOUND[id(disp)] = weakref.ref(ctx)
        except TypeError:                   # pragma: no cover - a context object without weakref support
            _BOUND[id(disp)] = ctx
    return disp
