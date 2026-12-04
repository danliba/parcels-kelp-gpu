"""The scan twin builder shared by every device module of ``parcels.gpu.cuda`` (MERGE_SPEC v1.48 FK11 (1), v1.67 MM1, v1.77
AC1; Phase 5 P5-B1).

``twin_ptx`` compiles the PTX of one kernel from the same source as the production kernel, with every ``_mathfn`` wrapper
replaced by an external device function (``cuda.declare_device``, no body), so no libdevice transcendental body enters the
text. Every device function of the units given is rebuilt from its own code object over ONE twin globals dict (the
``_rn`` helpers are kept: their libdevice bodies are the rounded instructions the scan must see).

AC1 / MM1: the kernel itself is compiled with the options of its PRODUCTION dispatcher (``targetoptions["fastmath"]``),
not with a literal; a fastmath change of the production kernel therefore shows in the twin's PTX too. The rebuilt
``device=True`` helpers are not the kernel and are compiled with literal ``fastmath=False`` (MM1's source scan requires
the literal on every ``cuda.jit``; the run-time check of ``device_kernels()`` covers the kernels).

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import types

from numba import cuda

TWIN_EXTERNALS = (("cos", "float64(float64)"), ("sin", "float64(float64)"), ("acos", "float64(float64)"),
                  ("asin", "float64(float64)"), ("log", "float64(float64)"), ("fmod", "float64(float64, float64)"))


def null_cache(disp):
    """A per-process variant (hook kernel, scan twin) must never be loaded from or saved to the on-disk cache under
    the name of another variant compiled from the same source lines."""
    try:
        from numba.core.caching import NullCache
        disp._cache = NullCache()
    except Exception:  # pragma: no cover - attribute layout of numba-cuda
        pass
    return disp


def dispatcher_unit(module):
    """(module globals, [(name, python function, is_device)]) of every ``cuda.jit`` dispatcher defined in ``module``
    (its ``py_func.__module__`` is the module's own name; the helpers imported from other modules are kept as they are)."""
    from numba.cuda.dispatcher import CUDADispatcher

    out = []
    for name, obj in list(vars(module).items()):
        if isinstance(obj, CUDADispatcher) and getattr(obj.py_func, "__module__", None) == module.__name__:
            out.append((name, obj.py_func, bool(obj.targetoptions.get("device"))))
    return dict(vars(module)), out


def twin_ptx(kernel_name, argtypes, production, units):
    """PTX of the scan twin of ``kernel_name`` for ``argtypes``.

    ``production`` is the production dispatcher of the kernel (its ``targetoptions["fastmath"]`` is the twin's);
    ``units`` is a list of (globals, [(name, python function, is_device)]): the module-level dispatchers of the device
    modules and the plain source functions of the step skeleton (see ``_kernels.skeleton_unit``). Later units win a
    name clash (the skeleton's constants are the same values as the grid module's)."""
    from . import _context

    _context.ensure_live_context()          # compile_ptx reads the current device (see _context)
    twin_m = types.ModuleType("parcels_gpu_cuda_mathfn_twin")
    for name, sig in TWIN_EXTERNALS:
        setattr(twin_m, name, cuda.declare_device(f"parcels_twin_ext_{name}", sig))
    g: dict = {}
    for base, _funcs in units:
        g.update(base)
    g["M"] = twin_m
    kernel_fn = None
    for _base, funcs in units:
        for name, f, device in funcs:
            fn = types.FunctionType(f.__code__, g, f.__name__, f.__defaults__, f.__closure__)
            if device:
                g[name] = null_cache(cuda.jit(device=True, fastmath=False, lto=False, cache=True)(fn))
            elif name == kernel_name:
                kernel_fn = fn
    if kernel_fn is None:
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of the modules {[u[0].get('__name__') for u in units]}")
    ptx, _resty = cuda.compile_ptx(kernel_fn, tuple(argtypes), device=False, fastmath=production.targetoptions["fastmath"])
    return ptx
