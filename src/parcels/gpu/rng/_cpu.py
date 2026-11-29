"""KELP counter-based RNG, CPU twin (MERGE_SPEC v1.15 G1-G6, v1.52 RG1, RG3, RG4; contract rows P4.G4.2 rng_cpu).

Implementation module of ``parcels.gpu.rng.interfaces`` (``_IMPLEMENTATION_MODULE``). It does not import that module,
``numba.cuda`` or ``parcels.gpu.cuda`` (v1.47 DM6, v1.53 CX1).

The hash is KELP's keyed SplitMix64 chain (E/kelp/numerics/diffusion.py: ``_splitmix64``, ``_philox_uint64``,
``_uint64_to_two_uniforms``, ``_normal_pair``; KELP 1.1.0, commit e72e3b76), operand order unchanged. Numba ``@njit``,
fastmath off, no ``parallel`` (v1.52 RG1). Every key, constant, mask and shift count is a ``np.uint64`` value before any
XOR, shift or multiply (v1.52 RG3: an int64 operand meeting a uint64 would be promoted to float64 by Numba).
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

U64 = np.ndarray
F64 = np.ndarray

# SplitMix64 constants (Vigna; v1.15 G1), uint64 before use (v1.52 RG3).
_SM_GAMMA = np.uint64(0x9E3779B97F4A7C15)
_SM_MIX1 = np.uint64(0xBF58476D1CE4E5B9)
_SM_MIX2 = np.uint64(0x94D049BB133111EB)
_SHIFT_30 = np.uint64(30)
_SHIFT_27 = np.uint64(27)
_SHIFT_31 = np.uint64(31)
_SHIFT_32 = np.uint64(32)
_MASK_32 = np.uint64(0xFFFFFFFF)

# float64 constants of v1.15 G3 / G4 (all exact).
_INV_2_32 = 1.0 / 4294967296.0          # 2**-32
_HALF_INV_2_32 = 0.5 * _INV_2_32        # 2**-33
_TWO_PI = 2.0 * math.pi                 # exact doubling of math.pi (v1.52 RG4)


@njit(cache=True)
def _splitmix64(x):
    x = x + _SM_GAMMA
    x = (x ^ (x >> _SHIFT_30)) * _SM_MIX1
    x = (x ^ (x >> _SHIFT_27)) * _SM_MIX2
    x = x ^ (x >> _SHIFT_31)
    return x


@njit(cache=True)
def _hash_one(k0, k1, k2, k3, k4):
    h = k0
    h = _splitmix64(h ^ k1)
    h = _splitmix64(h ^ k2)
    h = _splitmix64(h ^ k3)
    h = _splitmix64(h ^ k4)
    return h


@njit(cache=True)
def _hash_kernel(keys, out):
    for i in range(keys.shape[0]):
        out[i] = _hash_one(keys[i, 0], keys[i, 1], keys[i, 2], keys[i, 3], keys[i, 4])


@njit(cache=True)
def _uniforms_kernel(h, u1, u2):
    for i in range(h.shape[0]):
        hi = float((h[i] >> _SHIFT_32) & _MASK_32)
        lo = float(h[i] & _MASK_32)
        u1[i] = hi * _INV_2_32 + _HALF_INV_2_32
        u2[i] = lo * _INV_2_32 + _HALF_INV_2_32


@njit(cache=True)
def _normals_kernel(h, g1, g2):
    for i in range(h.shape[0]):
        hi = float((h[i] >> _SHIFT_32) & _MASK_32)
        lo = float(h[i] & _MASK_32)
        u1 = hi * _INV_2_32 + _HALF_INV_2_32
        u2 = lo * _INV_2_32 + _HALF_INV_2_32
        r = math.sqrt(-2.0 * math.log(u1))
        g1[i] = r * math.cos(_TWO_PI * u2)
        g2[i] = r * math.sin(_TWO_PI * u2)


def _check_h(h, name):
    if not isinstance(h, np.ndarray) or h.dtype != np.uint64 or h.ndim != 1:
        got = f"{type(h).__name__} dtype={getattr(h, 'dtype', None)} ndim={getattr(h, 'ndim', None)}"
        raise ValueError(f"{name}: h must be a 1-D uint64 numpy array (no cast), got {got}")


def rng_hash(keys: U64) -> U64:
    """KELP's keyed SplitMix64 chain for P key tuples (v1.15 G1, G2, G5; v1.52 RG1, RG3).

    keys : (P, 5) uint64, columns (seed, realization_id, particle_id, step_i, component_id); never modified.
    Returns h : (P,) uint64. Raises ValueError (no cast) if ``keys`` is not a 2-D uint64 array with 5 columns."""
    if (not isinstance(keys, np.ndarray) or keys.dtype != np.uint64 or keys.ndim != 2 or keys.shape[1] != 5):
        got = (f"{type(keys).__name__} dtype={getattr(keys, 'dtype', None)} shape={getattr(keys, 'shape', None)}")
        raise ValueError(f"rng_hash: keys must be a 2-D uint64 numpy array with 5 columns (no cast), got {got}")
    out = np.empty(keys.shape[0], dtype=np.uint64)
    _hash_kernel(keys, out)
    return out


def rng_uniforms(h: U64) -> tuple[F64, F64]:
    """The two uniforms of each hash (v1.15 G3): float64(high 32 bits) * 2^-32 + 2^-33 and the same for the low 32
    bits. h : (P,) uint64, never modified. Returns (u1, u2), (P,) float64 each, in (0, 1). Raises ValueError (no
    cast) if ``h`` is not a 1-D uint64 array."""
    _check_h(h, "rng_uniforms")
    u1 = np.empty(h.shape[0], dtype=np.float64)
    u2 = np.empty(h.shape[0], dtype=np.float64)
    _uniforms_kernel(h, u1, u2)
    return u1, u2


def rng_normals(h: U64) -> tuple[F64, F64]:
    """Box-Muller normals of each hash (v1.15 G4; v1.52 RG4): r = sqrt(-2 log(u1)), g1 = r cos(2 pi u2),
    g2 = r sin(2 pi u2), KELP's operand order, 2 pi = 2.0 * math.pi. h : (P,) uint64, never modified. Returns
    (g1, g2), (P,) float64 each (g1 zonal, g2 meridional). Raises ValueError (no cast) if ``h`` is not a 1-D uint64
    array."""
    _check_h(h, "rng_normals")
    g1 = np.empty(h.shape[0], dtype=np.float64)
    g2 = np.empty(h.shape[0], dtype=np.float64)
    _normals_kernel(h, g1, g2)
    return g1, g2
