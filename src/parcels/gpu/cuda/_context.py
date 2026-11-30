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
