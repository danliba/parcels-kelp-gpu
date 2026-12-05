"""The math-mode probe kernel (MERGE_SPEC v1.48 FK10, FK7; v1.17 M2, M3).

Not a parity-path kernel and not listed by ``device_kernels()``: it holds the plain ``a * b + c`` on purpose (reported
as "report_m2_plain", not gated). Every other probe uses the parity path's own device functions (``_rn`` helpers and
the grid device module's NumPy-semantics functions), with inputs read from a device array so that nothing is constant-folded.
``pw5_table_mismatches`` is the bitwise check of the PW5 per-cell tables (MERGE_SPEC v1.76 PW5; P5-B3a).
Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import struct

import numpy as np
from numba import cuda

from . import _kernels as _KS
from . import _rn

# The grid device module (``_nemo`` by default, GB5) whose NumPy-semantics functions the probe kernel calls; bound by
# ``run_probes`` before the first launch (the kernel reads this global when it compiles).
K = None

add, div, mul, sqrt = _rn.add, _rn.div, _rn.mul, _rn.sqrt

WRAP_IN = (180.0, -180.0, 540.0, -540.0, -0.0, 179.99999999999997, 1e-300, float("nan"))
CLAMP_IN = (90.0, -90.0, 90.000000000001, -90.000000000001, float("nan"))
MAX_IN = ((-0.0, 0.0), (0.0, -0.0), (float("nan"), 0.0), (-1e-300, 0.0))
ZW = (0.0, 1.0, 2.5, 5.0, 10.0)
SS_IN = (0.0, 2.5, 10.0, 1.7, 7.0, -0.5, 11.0)      # == zw[k] exactly, between levels, above zw[0], below the floor
FLOOR_IN = (2.0, 2.999999999999999, 0.0, -0.0, 0.5, 3.75)

_N_X = 7 + len(WRAP_IN) + len(CLAMP_IN) + 2 * len(MAX_IN) + len(SS_IN) + len(FLOOR_IN)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _math_probe_kernel(x, x32, zw, out):
    if cuda.grid(1) != 0:
        return
    out[0] = add(mul(x[0], x[1]), x[2])          # M2 with the FK10 helpers
    out[1] = x[0] * x[1] + x[2]                   # M2 written plainly (reported only)
    out[2] = div(x[3], x[4])                      # 1.0 / 3.0
    out[3] = sqrt(x[5])                           # sqrt(2.0)
    out[4] = float(x32[0])                        # exact widening of the float32 denormal 1e-40
    out[5] = add(x[6], x[7])                      # RK4 sum start: +0.0 + -0.0
    o = 6
    i = 8
    for t in range(8):
        out[o + t] = K._wrap_lon(x[i + t])
    o += 8
    i += 8
    for t in range(5):
        out[o + t] = K._clamp_lat(x[i + t])
    o += 5
    i += 5
    for t in range(4):
        out[o + t] = K._np_maximum(x[i + 2 * t], x[i + 2 * t + 1])
    o += 4
    i += 8
    for t in range(7):
        out[o + t] = float(K._searchsorted_right(zw, x[i + t]) - 1)
    o += 7
    i += 7
    for t in range(6):
        out[o + t] = float(int(K.floor(x[i + t])))
    o += 6


def _bits(v) -> int:
    return struct.unpack("<Q", struct.pack("<d", float(v)))[0]


def _inputs():
    a, b, c = 1.0 + 2.0 ** -30, 1.0 - 2.0 ** -30, -1.0
    x = [a, b, c, 1.0, 3.0, 2.0, 0.0, -0.0]
    x += list(WRAP_IN) + list(CLAMP_IN)
    for p in MAX_IN:
        x += list(p)
    x += list(SS_IN) + list(FLOOR_IN)
    return np.array(x, dtype=np.float64)


def _cpu_values(x):
    """The same expressions on the CPU: NumPy / Python float64, the CPU step's own helpers (parcels.gpu.step._cpu)."""
    from parcels.gpu.step import _cpu
    with np.errstate(all="ignore"):
        a, b, c = x[0], x[1], x[2]
        out = [(a * b) + c, a * b + c, x[3] / x[4], np.sqrt(x[5]), np.float64(np.float32(1e-40)), 0 + x[6] + x[7]]
        out += [float(_cpu._wrap_lon(v)) for v in WRAP_IN]
        out += [float(_cpu._clamp_lat(v)) for v in CLAMP_IN]
        out += [float(np.maximum(np.float64(p), np.float64(q))) for p, q in MAX_IN]
        zw = np.array(ZW)
        out += [float(np.searchsorted(zw, np.float64(v), side="right") - 1) for v in SS_IN]
        out += [float(np.floor(np.float64(v)).astype(int)) for v in FLOOR_IN]
    return out


def _keys():
    k = ["m2_helpers", "report_m2_plain", "m3_div_1_over_3", "m3_sqrt_of_2", "m3_widen_f32_denormal_1e-40",
         "fk10_sum_start_plus0_plus_minus0"]
    k += [f"fk7_wrap({v!r})" for v in WRAP_IN]
    k += [f"fk7_clamp({v!r})" for v in CLAMP_IN]
    k += [f"fk7_maximum({p!r}, {q!r})" for p, q in MAX_IN]
    k += [f"fk7_searchsorted_right_minus_1({v!r})" for v in SS_IN]
    k += [f"fk7_floor_to_int({v!r})" for v in FLOOR_IN]
    return k


def run_probes() -> dict:
    global K
    from . import _ledger

    K = _KS.device_module()
    x = _inputs()
    x32 = np.array([1e-40], dtype=np.float32)
    zw = np.array(ZW, dtype=np.float64)
    keys = _keys()
    dx = _ledger.device_alloc(x.shape, x.dtype, "probe")
    dx.copy_to_device(x)
    d32 = _ledger.device_alloc(x32.shape, x32.dtype, "probe")
    d32.copy_to_device(x32)
    dzw = _ledger.device_alloc(zw.shape, zw.dtype, "probe")
    dzw.copy_to_device(zw)
    dout = _ledger.device_alloc((len(keys),), np.float64, "probe")
    from . import _context

    _context.live_kernel(_math_probe_kernel)[1, 1](dx, d32, dzw, dout)     # reload after a close (D-134 (2))
    gpu = dout.copy_to_host()
    cpu = _cpu_values(x)
    assert len(cpu) == len(keys) == gpu.shape[0]
    return {k: (_bits(cv), _bits(gv)) for k, cv, gv in zip(keys, cpu, gpu)}


# ============================================================================ PW5 table check (MERGE_SPEC v1.76 PW5)
def pw5_table_mismatches(mesh) -> dict:
    """{table name: number of table entries that differ bitwise from the inline expression} of the PW5 per-cell tables
    (``node_sc``, ``elem_geom``, ``elem_n``; P5-B3a) of ``mesh``: a GPU StepMesh of
    ``parcels.gpu.cuda.interfaces.build_step_mesh`` (its tables are checked), or a ``ConvertedMesh`` (a GPU StepMesh is
    built from it first). The device module's ``_pw5_check_kernel`` evaluates the cell-only expressions inline at every
    node and element (``_node_sc``, ``_elem_geom``) from the uploaded statics into "probe" arrays of the tables' shapes;
    each table and its recomputation are downloaded and compared entry by entry as raw bits (float64 as uint64, int32 as
    uint32), so NaN payloads and signed zeros count. 0 for every table is the PW5 claim (table value == in-kernel E)."""
    from numba import cuda

    from . import _context
    from . import _ledger
    from . import _parity as _P

    if getattr(mesh, "search", None) is None:
        mesh = _P.build_step_mesh(mesh)
    dev = _P.device_statics(mesh)
    tab = _P.device_tables(mesh)
    nemo = _KS.device_module()
    out = {name: _ledger.device_alloc(tuple(arr.shape), arr.dtype, "probe") for name, arr in tab.arrays.items()}
    a = dev.arrays
    n = max(int(a["nodes_lat"].shape[0]), int(a["elem_nodes"].shape[0]))
    bs = _KS.BLOCK_SIZE
    st = cuda.default_stream()
    _context.live_kernel(nemo._pw5_check_kernel)[(n + bs - 1) // bs, bs, st](
        a["nodes_lat"], a["elem_nodes"], a["nodes_lon"], out["node_sc"], out["elem_geom"], out["elem_n"])
    st.synchronize()
    result = {}
    for name in tab.NAMES:
        table = tab.arrays[name].copy_to_host()
        inline = out[name].copy_to_host()
        u = np.dtype(f"u{table.dtype.itemsize}")
        if table.shape != inline.shape or table.dtype != inline.dtype:
            raise ValueError(f"pw5_table_mismatches: {name} {table.dtype}{table.shape} vs {inline.dtype}{inline.shape}")
        result[name] = int(np.count_nonzero(table.view(u) != inline.view(u)))
    return result
