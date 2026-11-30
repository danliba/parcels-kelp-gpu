# The device functions below are a port (operand for operand, MERGE_SPEC v1.15 G1-G5, v1.52 RG1-RG4) of the fork's
# CPU RNG twin (src/parcels/gpu/rng/_cpu.py), itself a copy of KELP (CliDyn/kelp), file kelp/numerics/diffusion.py
# (``_splitmix64``, ``_philox_uint64``, ``_uint64_to_two_uniforms``, ``_normal_pair``, lines 153-257), as installed in
# the oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence
# follows.
#
# BSD 3-Clause License
#
# Copyright (c) 2026, Ivan Kuznetsov
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice, this
#    list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
#    this list of conditions and the following disclaimer in the documentation
#    and/or other materials provided with the distribution.
#
# 3. Neither the name of the copyright holder nor the names of its
#    contributors may be used to endorse or promote products derived from
#    this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""KELP's counter-based RNG on the device (MERGE_SPEC v1.47 DM3; v1.52 RG1-RG7; v1.15 G1-G5; v1.48 FK8-FK11).

Device functions (RG1), called per particle by a later diffusion kernel:
- ``_rng_hash_dev(k0, k1, k2, k3, k4)``: h = k0; h = sm(h ^ k1); ...; h = sm(h ^ k4), SplitMix64 ``sm``;
- ``_rng_uniforms_dev(h)``: u1 = float64((h >> 32) & 0xFFFFFFFF) * 2^-32 + 2^-33, u2 the same of h & 0xFFFFFFFF;
- ``_rng_normals_dev(h)``: r = sqrt(-2 log(u1)), g1 = r cos(2 pi u2), g2 = r sin(2 pi u2).

uint64 discipline (RG3): every key arrives as a uint64 array element or a uint64 argument; every constant, mask and
shift count is a ``np.uint64`` module constant (taken from the CPU twin, never re-typed), so no int64 operand meets a
uint64 (Numba would promote the pair to float64); shifts are logical (``shr.u64``), products wrap modulo 2^64
(``mul.lo.u64``). The only integer -> float conversions are the two of the uniforms (``cvt.rn.f64.u64``). Box-Muller
(RG4): log, cos, sin through the ``_mathfn`` wrappers (``M.<f>``, swapped by the scan twin), sqrt as ``dsqrt_rn``,
products and sums with the ``_rn`` helpers, 2 pi the CPU twin's float64 constant ``2.0 * math.pi``.

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import importlib

import numpy as np
from numba import cuda
from numba import float64 as M_F64
from numba import uint64 as M_U64

from . import _mathfn as M
from . import _rn

add, mul, sqrt = _rn.add, _rn.mul, _rn.sqrt

BLOCK_SIZE = 128

# The CPU twin is loaded by name: it is the source of the constants (same values and types, RG3 / RG4), not a helper
# of this module's device code, so it stays outside the G4.3 source scan's import closure (as _kernels' CPU modules).
_CPU = importlib.import_module("parcels.gpu.rng._cpu")

_SM_GAMMA = _CPU._SM_GAMMA          # np.uint64(0x9E3779B97F4A7C15)
_SM_MIX1 = _CPU._SM_MIX1            # np.uint64(0xBF58476D1CE4E5B9)
_SM_MIX2 = _CPU._SM_MIX2            # np.uint64(0x94D049BB133111EB)
_SHIFT_30 = _CPU._SHIFT_30
_SHIFT_27 = _CPU._SHIFT_27
_SHIFT_31 = _CPU._SHIFT_31
_SHIFT_32 = _CPU._SHIFT_32
_MASK_32 = _CPU._MASK_32
_INV_2_32 = _CPU._INV_2_32          # 2**-32
_HALF_INV_2_32 = _CPU._HALF_INV_2_32  # 2**-33
_TWO_PI = _CPU._TWO_PI              # 2.0 * math.pi (exact doubling)
_MINUS_TWO = -2.0

for _c in (_SM_GAMMA, _SM_MIX1, _SM_MIX2, _SHIFT_30, _SHIFT_27, _SHIFT_31, _SHIFT_32, _MASK_32):
    if not isinstance(_c, np.uint64):                       # RG3: uint64 before any XOR, shift or multiply
        raise TypeError(f"RNG constant {_c!r} is not np.uint64")


# ================================================================================ device functions (RG1)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _splitmix64_dev(x):
    x = x + _SM_GAMMA
    x = (x ^ (x >> _SHIFT_30)) * _SM_MIX1
    x = (x ^ (x >> _SHIFT_27)) * _SM_MIX2
    x = x ^ (x >> _SHIFT_31)
    return x


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _rng_hash_dev(k0, k1, k2, k3, k4):
    """The keyed SplitMix64 chain of one key tuple (v1.15 G1); every argument uint64."""
    h = k0
    h = _splitmix64_dev(h ^ k1)
    h = _splitmix64_dev(h ^ k2)
    h = _splitmix64_dev(h ^ k3)
    h = _splitmix64_dev(h ^ k4)
    return h


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _rng_uniforms_dev(h):
    """(u1, u2) of one uint64 hash (v1.15 G3), exact."""
    hi = M_F64((h >> _SHIFT_32) & _MASK_32)                 # float((h >> 32) & mask)
    lo = M_F64(h & _MASK_32)                                # float(h & mask)
    u1 = add(mul(hi, _INV_2_32), _HALF_INV_2_32)            # hi * 2^-32 + 2^-33
    u2 = add(mul(lo, _INV_2_32), _HALF_INV_2_32)
    return u1, u2


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _rng_normals_dev(h):
    """(g1, g2) Box-Muller of one uint64 hash (v1.15 G4, RG4): g1 zonal, g2 meridional."""
    u1, u2 = _rng_uniforms_dev(h)
    r = sqrt(mul(_MINUS_TWO, M.log(u1)))                    # math.sqrt(-2.0 * math.log(u1))
    a = mul(_TWO_PI, u2)                                    # _TWO_PI * u2
    g1 = mul(r, M.cos(a))                                   # r * math.cos(_TWO_PI * u2)
    g2 = mul(r, M.sin(a))                                   # r * math.sin(_TWO_PI * u2)
    return g1, g2


# ================================================================================ kernels (one thread per tuple)
@cuda.jit(fastmath=False, lto=False, cache=True)
def _rng_hash_kernel(keys, out):
    t = cuda.grid(1)
    if t < 0 or t >= out.shape[0]:
        return
    p = M_U64(t)                                            # unsigned index: no wraparound code (shr.s64), RG3
    # key columns (v1.15 G2): seed, realization_id, particle_id (never a slot, I5), step_i, component_id
    seed = keys[p, 0]
    realization_id = keys[p, 1]
    particle_id = keys[p, 2]
    step_i = keys[p, 3]
    component_id = keys[p, 4]
    out[p] = _rng_hash_dev(seed, realization_id, particle_id, step_i, component_id)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _rng_uniforms_kernel(h, u1, u2):
    t = cuda.grid(1)
    if t < 0 or t >= h.shape[0]:
        return
    p = M_U64(t)
    a, b = _rng_uniforms_dev(h[p])
    u1[p] = a
    u2[p] = b


@cuda.jit(fastmath=False, lto=False, cache=True)
def _rng_normals_kernel(h, g1, g2):
    t = cuda.grid(1)
    if t < 0 or t >= h.shape[0]:
        return
    p = M_U64(t)
    a, b = _rng_normals_dev(h[p])
    g1[p] = a
    g2[p] = b


# ================================================================================ signatures and the scan twin
def kernel_signatures():
    """{kernel name: (argument types,)} of the RNG kernels as the host functions below launch them."""
    from numba import types as nt
    u8, f8 = nt.uint64, nt.float64
    return {
        "_rng_hash_kernel": ((nt.Array(u8, 2, "C"), nt.Array(u8, 1, "C")),),
        "_rng_uniforms_kernel": ((nt.Array(u8, 1, "C"), nt.Array(f8, 1, "C"), nt.Array(f8, 1, "C")),),
        "_rng_normals_kernel": ((nt.Array(u8, 1, "C"), nt.Array(f8, 1, "C"), nt.Array(f8, 1, "C")),),
    }


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1) for this module's kernels (``_mathfn`` swapped for external declarations, see ``_wdev._twin_ptx``)."""
    return _wdev()._twin_ptx(globals(), __name__, kernel_name, argtypes)


# ================================================================================ host side (RG1)
def _wdev():
    from . import _wdev as wd
    return wd


def _grid(n):
    return ((n + BLOCK_SIZE - 1) // BLOCK_SIZE, BLOCK_SIZE)


def _upload(a):
    from . import _ledger
    a = np.ascontiguousarray(a)
    d = _ledger.device_alloc(a.shape, a.dtype, "parity")          # booked H2D copy, bit for bit (as _parity.upload)
    d.copy_to_device(a)
    return d


def _alloc(n, dtype):
    from . import _ledger
    return _ledger.device_alloc((n,), dtype, "parity")


def _check_h(h, name):
    if not isinstance(h, np.ndarray) or h.dtype != np.uint64 or h.ndim != 1:
        got = f"{type(h).__name__} dtype={getattr(h, 'dtype', None)} ndim={getattr(h, 'ndim', None)}"
        raise ValueError(f"{name}: h must be a 1-D uint64 numpy array (no cast), got {got}")


def rng_hash(keys):
    if (not isinstance(keys, np.ndarray) or keys.dtype != np.uint64 or keys.ndim != 2 or keys.shape[1] != 5):
        got = (f"{type(keys).__name__} dtype={getattr(keys, 'dtype', None)} shape={getattr(keys, 'shape', None)}")
        raise ValueError(f"rng_hash: keys must be a 2-D uint64 numpy array with 5 columns (no cast), got {got}")
    P = keys.shape[0]
    if P == 0:
        return np.empty(0, dtype=np.uint64)
    d_out = _alloc(P, np.uint64)
    _wdev().live_kernel(_rng_hash_kernel)[_grid(P)](_upload(keys), d_out)
    return d_out.copy_to_host()


def rng_uniforms(h):
    _check_h(h, "rng_uniforms")
    P = h.shape[0]
    if P == 0:
        return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
    d1, d2 = _alloc(P, np.float64), _alloc(P, np.float64)
    _wdev().live_kernel(_rng_uniforms_kernel)[_grid(P)](_upload(h), d1, d2)
    return d1.copy_to_host(), d2.copy_to_host()


def rng_normals(h):
    _check_h(h, "rng_normals")
    P = h.shape[0]
    if P == 0:
        return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
    d1, d2 = _alloc(P, np.float64), _alloc(P, np.float64)
    _wdev().live_kernel(_rng_normals_kernel)[_grid(P)](_upload(h), d1, d2)
    return d1.copy_to_host(), d2.copy_to_host()
