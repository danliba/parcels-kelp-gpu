"""The transcendental wrappers of the parity-path device code (MERGE_SPEC v1.48 FK8, v1.17 M4, v1.52 RG4).

One module of named float64 wrappers: device code of ``parcels.gpu.cuda`` calls ``_mathfn.cos(x)`` etc. and never
``math.<f>`` itself (the G4.3 source scan checks it). Each wrapper lowers to one libdevice function of FK11 (2)'s set:
``__nv_cos``, ``__nv_sin``, ``__nv_acos``, ``__nv_asin``, ``__nv_log``, ``__nv_fmod``. The scan twin
(``compile_scan_twin``) replaces these wrappers by external device functions, so that no libdevice body enters the
scanned PTX (OPEN-52 (a)).

``fmod`` is C ``fmod`` (exact); NumPy / Numba float ``%`` is built from it in ``_kernels._pymod``.
Device functions only; importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
import math

from numba import cuda


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def cos(x):
    """cos of a float64 (libdevice __nv_cos)."""
    return math.cos(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def sin(x):
    """sin of a float64 (libdevice __nv_sin)."""
    return math.sin(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def acos(x):
    """arccos of a float64 (libdevice __nv_acos)."""
    return math.acos(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def asin(x):
    """arcsin of a float64 (libdevice __nv_asin)."""
    return math.asin(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def log(x):
    """Natural logarithm of a float64 (libdevice __nv_log)."""
    return math.log(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def fmod(x, y):
    """C fmod of two float64 (libdevice __nv_fmod; exact)."""
    return math.fmod(x, y)
