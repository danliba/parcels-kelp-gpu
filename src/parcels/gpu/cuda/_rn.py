"""Round-to-nearest float64 arithmetic of the parity-path device code (MERGE_SPEC v1.17 M1-M3, v1.48 FK10).

Every float64 multiply, add, subtract, divide and square root of ``parcels.gpu.cuda``'s parity-path device code goes
through these helpers: libdevice ``__nv_dmul_rn``, ``__nv_dadd_rn``, ``__nv_ddiv_rn``, ``__nv_dsqrt_rn`` (PTX
``mul.rn.f64``, ``add.rn.f64``, ``div.rn.f64``, ``sqrt.rn.f64``). An explicitly rounded operation is never contracted
into an FMA by NVVM, so the CPU's operation order and roundings are kept (FK10). Subtraction is ``dadd_rn(a, -b)``
(IEEE 754: a - b is defined as a + (-b), signed zeros included). ``floor`` is libdevice ``__nv_floor`` (exact,
PTX ``cvt.rmi.f64.f64``), the FK11 (2) symbol of NumPy's ``np.floor``.

Device functions only; importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from numba import cuda
from numba.cuda import libdevice


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def mul(a, b):
    """a * b, float64, rounded once to nearest."""
    return libdevice.dmul_rn(a, b)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def add(a, b):
    """a + b, float64, rounded once to nearest."""
    return libdevice.dadd_rn(a, b)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def sub(a, b):
    """a - b = a + (-b), float64, rounded once to nearest."""
    return libdevice.dadd_rn(a, -b)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def div(a, b):
    """a / b, float64, IEEE division rounded to nearest."""
    return libdevice.ddiv_rn(a, b)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def sqrt(a):
    """IEEE square root, float64, rounded to nearest."""
    return libdevice.dsqrt_rn(a)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def floor(a):
    """np.floor of a float64 (exact)."""
    return libdevice.floor(a)
