"""The device allocation ledger of ``parcels.gpu.cuda`` (MERGE_SPEC v1.51 AS4 (1), v1.64 PB1, OPEN-55 (a)).

Every device allocation of the fork goes through ``device_alloc``: it allocates with ``cuda.device_array``, books
(tag, nbytes) and removes the booking when the array object is garbage-collected (``weakref.finalize``). The counters
are plain Python integers of this process: ``snapshot`` makes no CUDA call. Importing this module creates no CUDA
context (v1.53 CX2): numba.cuda is imported inside ``device_alloc``.
"""
from __future__ import annotations

import threading
import weakref

import numpy as np

_LOCK = threading.Lock()
_STATE = {"current": 0, "peak": 0, "n_live": 0}
_BY_TAG: dict[str, int] = {}


def _release(tag: str, nbytes: int) -> None:
    with _LOCK:
        _STATE["current"] -= nbytes
        _STATE["n_live"] -= 1
        left = _BY_TAG.get(tag, 0) - nbytes
        if left:
            _BY_TAG[tag] = left
        else:
            _BY_TAG.pop(tag, None)


def device_alloc(shape, dtype, tag: str):
    """An uninitialised device array of ``shape`` (tuple of positive ints) and ``dtype``, booked under ``tag``.
    ValueError on an empty tag or a dimension < 1, before any allocation."""
    if not isinstance(tag, str) or not tag:
        raise ValueError(f"device_alloc: tag must be a non-empty string, got {tag!r}")
    if isinstance(shape, (int, np.integer)) and not isinstance(shape, bool):
        shape = (shape,)
    try:
        dims = tuple(shape)
    except TypeError:
        raise ValueError(f"device_alloc: shape must be a tuple of positive ints, got {shape!r}") from None
    if not dims or any(isinstance(d, bool) or not isinstance(d, (int, np.integer)) or int(d) < 1 for d in dims):
        raise ValueError(f"device_alloc: every dimension must be an int >= 1, got {shape!r}")
    dims = tuple(int(d) for d in dims)
    dt = np.dtype(dtype)
    nbytes = int(np.prod(dims, dtype=np.int64)) * dt.itemsize
    from numba import cuda

    from . import _context

    _context.ensure_live_context()          # after a numba.cuda.close() of this process (see _context)
    arr = cuda.device_array(dims, dtype=dt)
    with _LOCK:
        _STATE["current"] += nbytes
        _STATE["n_live"] += 1
        _BY_TAG[tag] = _BY_TAG.get(tag, 0) + nbytes
        if _STATE["current"] > _STATE["peak"]:
            _STATE["peak"] = _STATE["current"]
    weakref.finalize(arr, _release, tag, nbytes)
    return arr


def snapshot() -> tuple[int, int, dict, int]:
    """(current_bytes, peak_bytes, by_tag copy, n_live); no CUDA call."""
    with _LOCK:
        return _STATE["current"], _STATE["peak"], dict(_BY_TAG), _STATE["n_live"]
