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
    install_reset_hook()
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


# ============================================================ deferred deallocations of a closed context (P4-B2c3, D-138)
# numba binds every deferred free to the queue of the context the resource was created in: a stream's or event's finalizer
# holds ``context.deallocations``, a device or pinned allocation's finalizer ``context.memory_manager.deallocations``, a
# module's finalizer ``context.deallocations``. ``Context.reset`` (numba.cuda.close()) flushes both queues, then
# ``cuDevicePrimaryCtxReset`` destroys every resource of the context, but the queues stay reachable through the finalizers
# of objects that are still alive (a ParticleSet's ``run.gpu`` streams, pinned staging and device SoA, a test's cached
# device arrays, ...). When such an object dies later, its finalizer appends a handle of the DESTROYED context to the old
# queue, and once that queue holds more than CUDA_DEALLOCS_COUNT items (or its byte threshold) it is flushed in whatever
# context is current: cuStreamDestroy / cuEventDestroy / cuLibraryUnload of a freed driver object segfaults (gpu seq 65:
# _stream_finalizer -> add_item -> clear), and cuMemFree / cuMemFreeHost of an old address frees whatever the NEW
# context has allocated at that address since (the next copy or launch then fails with CUDA_ERROR_UNKNOWN /
# ILLEGAL_ADDRESS, and the context is lost for every later test).
# ``install_reset_hook`` wraps ``numba ... driver.Device.reset`` (the close path, which destroys the primary context) once
# per process: after the original reset (which still flushes the queues while the context is alive) both queues of that
# context are retired, i.e. emptied and made to drop every later item. Nothing is leaked on the device: the driver has
# already destroyed those resources with the context. A direct ``Context.reset`` of a live context retires nothing (AC3,
# P5-B1: the queue keeps working, later frees are not dropped).
_HOOK = {"installed": False, "resets": 0}


def _drop_deallocation(*args, **kwargs) -> None:
    """``add_item`` of a retired queue: the resource died with its context (cuDevicePrimaryCtxReset); nothing to free."""
    return None


def retire_deallocations(ctx) -> int:
    """Retire the deferred-deallocation queues of the numba context ``ctx`` (after its reset): the queued items are dropped
    and every later ``add_item`` is ignored. Returns the number of items dropped. Idempotent."""
    dropped = 0
    queues = (getattr(ctx, "deallocations", None), getattr(getattr(ctx, "memory_manager", None), "deallocations", None))
    for q in queues:
        if q is None or getattr(q, "_parcels_retired", False):
            continue
        q.add_item = _drop_deallocation         # instance attribute: shadows _PendingDeallocs.add_item for this queue only
        cons = getattr(q, "_cons", None)
        if cons is not None:
            dropped += len(cons)
            cons.clear()
        q._size = 0
        q._parcels_retired = True
    return dropped


def _drop_launch_configurations() -> None:
    """Empty numba-cuda's launch-configuration cache (``CUDADispatcher.configure``, ``functools.lru_cache(maxsize=128)``
    on the class, keyed by (dispatcher, griddim, blockdim, stream, sharedmem)). Every ``kernel[grid, block, stream]``
    keeps its Stream alive in that cache until 128 newer configurations evict it: a ParticleSet's ``run.gpu`` streams
    outlive the set and the context (P4-B2c3 probe: 30 Streams of the closing context still cached at the first close of
    the suite; their eviction during a later launch, ``dispatcher.__getitem__``, ran their finalizers). Called before
    the reset, so that these streams are destroyed while their context still exists."""
    try:
        from numba.cuda.dispatcher import CUDADispatcher

        CUDADispatcher.configure.cache_clear()
    except Exception:                       # pragma: no cover - another numba-cuda layout: the retired queues still hold
        pass


#: The fixed text W1 of MERGE_SPEC v1.80 RL7 (8): in install_reset_hook's docstring and in each wrapper's ``__doc__``.
_W1 = (
    "changes nothing except that it refuses a reset while a KELP reader thread is alive or stuck: it calls "
    "parcels.gpu.device.interfaces.ensure_reader_threads_stopped() first and, if that raises, propagates the "
    "RuntimeError without resetting; otherwise it behaves exactly as before (MERGE_SPEC v1.77 AC3, v1.80 RL7; D-216)"
)


def _wrapper_doc(original: str | None) -> str:
    """A wrapper's ``__doc__``: numba's original docstring, kept first and unchanged, then one paragraph holding W1."""
    paragraph = "The KELP wrapper " + _W1
    return paragraph if original is None else original + "\n\n" + paragraph


def install_reset_hook() -> bool:
    """Wrap numba's ``Context.reset`` and ``Device.reset`` once per process (MERGE_SPEC v1.77 AC3, P4-AUDIT I2-2).

    ``Context.reset`` (what ``current_context().reset()`` calls, and the first step of ``Device.reset``) cleans the
    context's resources while the context stays usable: the wrapper empties numba-cuda's launch-configuration cache
    before it and rebinds every kernel library after it, but it does NOT retire the deferred-deallocation queues: frees
    queued after a direct reset of a live context are still queued (a device memory leak otherwise).
    ``Device.reset`` (``numba.cuda.close()`` in the main thread: ``Context.reset``, release of the primary context,
    ``cuDevicePrimaryCtxReset``) destroys the context: only the wrapper of that one retires the queues of the destroyed
    context afterwards (see above).
    Each of the two wrappers changes nothing except that it refuses a reset while a KELP reader thread is alive or stuck: it calls parcels.gpu.device.interfaces.ensure_reader_threads_stopped() first and, if that raises, propagates the RuntimeError without resetting; otherwise it behaves exactly as before (MERGE_SPEC v1.77 AC3, v1.80 RL7; D-216)
    Imports numba.cuda's driver module only if numba.cuda is already imported. Returns True if the hook is in place."""
    if _HOOK["installed"]:
        return True
    if "numba.cuda" not in sys.modules:
        return False
    from numba.cuda.cudadrv import driver as drv

    with _LOCK:
        orig = drv.Context.reset
        if getattr(orig, "_parcels_hook", False):
            _HOOK["installed"] = True
            return True

        def reset(self):
            from parcels.gpu.device.interfaces import ensure_reader_threads_stopped

            ensure_reader_threads_stopped()         # RL7: raises -> nothing below runs, the context stays live
            _drop_launch_configurations()           # their streams die now and are freed by this reset's flush
            try:
                return orig(self)
            finally:
                _HOOK["resets"] += 1
                try:
                    _rebind_all_libraries()         # kernels: no function of the reset context stays cached
                except Exception:                   # pragma: no cover - live_kernel rebinds per dispatcher instead
                    pass

        reset._parcels_hook = True
        reset.__wrapped__ = orig
        reset.__doc__ = _wrapper_doc(orig.__doc__)
        drv.Context.reset = reset

        orig_dev = drv.Device.reset

        def dev_reset(self):
            from parcels.gpu.device.interfaces import ensure_reader_threads_stopped

            ensure_reader_threads_stopped()         # RL7: raises -> nothing below runs, the context is not destroyed
            ctx = getattr(self, "primary_context", None)    # the context this reset destroys
            try:
                return orig_dev(self)
            finally:
                if ctx is not None:
                    retire_deallocations(ctx)

        dev_reset._parcels_hook = True
        dev_reset.__wrapped__ = orig_dev
        dev_reset.__doc__ = _wrapper_doc(orig_dev.__doc__)
        drv.Device.reset = dev_reset
        _HOOK["installed"] = True
    return True


# ================================================================================ kernel reload after a close (D-134 (2))
_BOUND: dict = {}
_RETIRED: list = []          # cuda.core ObjectCode of closed contexts, kept alive on purpose (host memory only)


def _rebind_library(lib) -> None:
    """Make the numba ``CUDACodeLibrary`` ``lib`` load its module again in the next context.

    Its loaded CUfunctions (``_cufunc_cache``, per device id, not per context) are dropped: they belong to the closed
    context, and each holds a ``weakref.proxy`` of a module that the reset has destroyed (kept anywhere, such a dead proxy
    makes ``isinstance(o, ...)`` raise ReferenceError for every ``gc.get_objects()`` scan of the process; P4-B2c3). A
    dropped function has no finalizer; its module's finalizer ran at the reset. Each cached cuda.core ObjectCode keeps
    the library loaded into the closed context (using it segfaults; its own unload on deletion would act on a destroyed
    context), so it is kept in ``_RETIRED`` and replaced by a new, not yet loaded ObjectCode of the same bytes. Nothing
    is recompiled."""
    cache = getattr(lib, "_cufunc_cache", None)
    if cache:
        cache.clear()
    try:
        lib._parcels_rebound = _HOOK["resets"]     # rebound for this close: live_kernel need not do it again
    except AttributeError:                  # pragma: no cover
        pass
    cubins = getattr(lib, "_cubin_cache", None)
    for cc, oc in list((cubins or {}).items()):
        kind = getattr(oc, "code_type", None)
        make = getattr(type(oc), f"from_{kind}", None) if isinstance(kind, str) else None
        if make is not None:
            _RETIRED.append(oc)
            cubins[cc] = make(oc.code, name=oc.name, symbol_mapping=oc.symbol_mapping)


def _rebind_all_libraries() -> int:
    """After a context reset: ``_rebind_library`` for every numba ``CUDACodeLibrary`` alive in the process (kernels of
    parcels.gpu.cuda and any other ``cuda.jit`` kernel, launched again or not). Returns the number of libraries."""
    import gc

    try:
        from numba.cuda.codegen import CUDACodeLibrary
    except Exception:                       # pragma: no cover - another numba-cuda layout: live_kernel still rebinds
        return 0
    n = 0
    for obj in gc.get_objects():
        if issubclass(type(obj), CUDACodeLibrary):          # type(): never isinstance() on a possibly dead proxy
            _rebind_library(obj)
            n += 1
    return n


def live_kernel(disp):
    """``disp`` (a ``cuda.jit`` kernel dispatcher) ready to launch in the current context: the one helper every kernel
    launch of ``parcels.gpu.cuda`` goes through (step, hook-step, find, probe, W, record-W and RNG kernels; P4-B2c2).

    numba-cuda caches a kernel's loaded CUfunction per device id (``CUDACodeLibrary._cufunc_cache``), not per context:
    after ``numba.cuda.close()`` in this process (the test harness closes the parent's context before a child process,
    CX5) the next context gets the old, unloaded function and the launch fails with CUDA_ERROR_INVALID_HANDLE. The reset
    hook (``install_reset_hook``) rebinds every code library at the close; this per-dispatcher check is the fallback for
    a close that happened before the hook was installed: when the current context is not the one this dispatcher was
    last launched in, ``_rebind_library`` is applied to each of its overloads.
    (Written by P4-B2b as ``_wdev.live_kernel``; moved here so that every kernel shares it.)"""
    from numba import cuda

    ensure_live_context()
    ctx = cuda.current_context()
    ref = _BOUND.get(id(disp))
    seen = ref() if callable(ref) else ref
    if seen is not ctx:
        for ov in list(disp.overloads.values()):
            lib = getattr(ov, "_codelibrary", None)
            if lib is not None and (_HOOK["resets"] == 0 or getattr(lib, "_parcels_rebound", None) != _HOOK["resets"]):
                _rebind_library(lib)
        try:
            _BOUND[id(disp)] = weakref.ref(ctx)
        except TypeError:                   # pragma: no cover - a context object without weakref support
            _BOUND[id(disp)] = ctx
    return disp
