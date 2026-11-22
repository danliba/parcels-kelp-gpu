# Portions of this module (``w_from_continuity``: the operation order of the continuity integral) are reimplemented
# from KELP (CliDyn/kelp), file kelp/readers/nemo/_vertical.py, lines 74-151 (``nemo_cgrid_w_from_continuity``), as
# installed in the oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91.
# KELP's licence follows.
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
"""Continuity W and the surface fix: CPU NumPy reference implementation (Phase 1, MERGE_SPEC v1.3, v1.5, v1.8, v1.9).

This module implements the contract names of ``parcels.gpu.interfaces`` (the stubs there are the contract: signatures,
docstrings, shapes, dtypes, units). It must not import ``parcels.gpu.interfaces`` (the interfaces module binds to this one,
MERGE_SPEC v1.8) and never imports ``kelp``. Plain float64 NumPy, no fastmath, no reordering of the arithmetic: the order of
operations is the contract (bit-identical to the oracle fixtures).
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from os import PathLike
from pathlib import Path

import numpy as np
import numpy.typing as npt

F64 = npt.NDArray[np.float64]
F32 = npt.NDArray[np.float32]
I32 = npt.NDArray[np.int32]

_K = 50


def _need_f64(**named) -> None:
    """MERGE_SPEC v1.5 W9 (OPEN-21 (a), D-052): refuse a derived input that is not float64, before any arithmetic.
    Inputs are never cast (a float32 array means float32 arithmetic already happened upstream, v1.17 M3)."""
    for name, a in named.items():
        if a.dtype != np.float64:
            raise ValueError(f"{name} must be float64 (MERGE_SPEC v1.5 W9), got {a.dtype}")


def _need_int(**named) -> None:
    """W9: nlev must have an integer dtype (any width); a floating nlev is refused the same way."""
    for name, a in named.items():
        if not np.issubdtype(a.dtype, np.integer):
            raise ValueError(f"{name} must have an integer dtype (the other seam-W inputs are float64, MERGE_SPEC v1.5 W9), "
                             f"got {a.dtype}")


class WSource(enum.Enum):
    """``w_source`` (MERGE_SPEC v1.5). Production default: CONTINUITY (with FIXW, D-048 / D-052, applied by the run
    config, v1.5 W8); this enum has no default of its own, every call passes it explicitly."""

    CONTINUITY = "continuity"   # KELP rule, from the face fluxes
    FILE = "file"               # GLORYS vovecrtz, sign flipped to positive down at the seam


class WSurface(enum.Enum):
    """``w_surface`` (MERGE_SPEC v1.5). Production default: FIXW (with CONTINUITY, D-048 / D-052, applied by the run
    config, v1.5 W8); RESIDUAL is the KELP/oracle comparison setting, always passed explicitly."""

    RESIDUAL = "residual"       # leave w[0] as it is (KELP; s clamped at the surface)
    FIXW = "fixw"               # subtract the linear profile w[0] * (H - d) / H (Fix_W.ipynb cells 10-14)


@dataclass(frozen=True)
class KelpReaderFixture:
    """One record of the oracle KELP-reader fixture (MERGE_SPEC v1.9), as loaded from
    ``~/data/golden/p1/kelp_reader/{static.npz, rec{RRR}.npz}``.

    Attributes (shapes; dtype; units)
    ---------------------------------
    record : int                  W10 record index (0 or 10).
    u, v : (K, ny, nx) float64    KELP face velocities, m/s, land 0 (float32 as stored, widened).
    e2u, e1v : (ny, nx) float64   face widths, m.
    e3u, e3v : (K, ny, nx) float64  face thicknesses, m (nemo_cgrid_thickness).
    e3t : (K, ny, nx) float64     cell thicknesses, m (kb = nlev - 1, e3 = e3b).
    area : (ny, nx) float64       e1t * e2t, m^2.
    volume : (K, ny, nx) float64  area * e3t, m^3.
    flux_u, flux_v : (K, ny, nx) float64  (u * e2u) * e3u, (v * e1v) * e3v, m^3/s.
    nlev : (ny, nx) int32         wet levels (KELP _nemo_cgrid_nlev_raster; 0 on the frame and on land).
    zw : (K+1,) float64           reference interfaces, m positive down.
    e3b : (ny, nx) float64        bottom wet cell thickness, m.
    w_cont : (K+1, ny, nx) float64  KELP nemo_cgrid_w_from_continuity, m/s positive down.
    w_vd : (K+1, ny, nx) float32  the same as returned in KELP's VelocityField (cast to the velocity dtype, float32:
                                  KELP's velocity_float32=True reader, not its default; u, v, w_cont equal the
                                  default reader's, MERGE_SPEC v1.9 note, P1-T1d, D-045).
    """

    record: int
    u: F64
    v: F64
    e2u: F64
    e1v: F64
    e3u: F64
    e3v: F64
    e3t: F64
    area: F64
    volume: F64
    flux_u: F64
    flux_v: F64
    nlev: I32
    zw: F64
    e3b: F64
    w_cont: F64
    w_vd: F32


# --------------------------------------------------------------------------------------------------- fixture loader
# (array name, dtype, shape pattern); pattern entries: "K" = 50, "K1" = 51, "ny", "nx".
_STATIC_SCHEMA = (
    ("e2u", np.float64, ("ny", "nx")),
    ("e1v", np.float64, ("ny", "nx")),
    ("e3u", np.float64, ("K", "ny", "nx")),
    ("e3v", np.float64, ("K", "ny", "nx")),
    ("e3t", np.float64, ("K", "ny", "nx")),
    ("area", np.float64, ("ny", "nx")),
    ("volume", np.float64, ("K", "ny", "nx")),
    ("nlev", np.int32, ("ny", "nx")),
    ("zw", np.float64, ("K1",)),
    ("e3b", np.float64, ("ny", "nx")),
)
_REC_SCHEMA = (
    ("u", np.float64, ("K", "ny", "nx")),
    ("v", np.float64, ("K", "ny", "nx")),
    ("flux_u", np.float64, ("K", "ny", "nx")),
    ("flux_v", np.float64, ("K", "ny", "nx")),
    ("w_cont", np.float64, ("K1", "ny", "nx")),
    ("w_vd", np.float32, ("K1", "ny", "nx")),
)


def _load_checked(path: Path, schema, ny, nx, what: str):
    if not path.is_file():
        raise ValueError(f"{what}: file {path} does not exist")
    out = {}
    with np.load(path, allow_pickle=False) as z:
        missing = [n for n, _, _ in schema if n not in z.files]
        if missing:
            raise ValueError(f"{what} ({path}): missing keys {missing}")
        for name, dtype, pattern in schema:
            a = z[name]
            if a.dtype != np.dtype(dtype):
                raise ValueError(f"{what}: {name} has dtype {a.dtype}, the schema says {np.dtype(dtype)}")
            if ny is None and "ny" in pattern:
                ny, nx = a.shape[pattern.index("ny")], a.shape[pattern.index("nx")]
            dims = {"K": _K, "K1": _K + 1, "ny": ny, "nx": nx}
            want = tuple(dims[p] for p in pattern)
            if a.shape != want:
                raise ValueError(f"{what}: {name} has shape {a.shape}, the schema says {want}")
            out[name] = a
        stored = z["record"] if "record" in z.files else None
    return out, stored, ny, nx


def load_kelp_reader_fixture(root: str | PathLike, record: int) -> KelpReaderFixture:
    """Load ``root/static.npz`` + ``root/rec{record:03d}.npz`` and check keys, shapes and dtypes against the
    fixture schema (MERGE_SPEC v1.9). Raises ValueError on any mismatch. Never imports kelp."""
    root = Path(root)
    rname = f"rec{int(record):03d}.npz"
    static, _, ny, nx = _load_checked(root / "static.npz", _STATIC_SCHEMA, None, None, "static.npz")
    rec, stored, _, _ = _load_checked(root / rname, _REC_SCHEMA, ny, nx, rname)
    if stored is None:
        raise ValueError(f"{rname}: missing keys ['record']")
    if stored.shape != () or not np.issubdtype(stored.dtype, np.integer):
        raise ValueError(f"{rname}: record must be an integer scalar, got {stored.dtype} {stored.shape}")
    if int(stored) != int(record):
        raise ValueError(f"{rname} holds record {int(stored)}, not {int(record)}")
    return KelpReaderFixture(record=int(record), **static, **rec)


# ------------------------------------------------------------------------------------------------ continuity W
def w_from_continuity(flux_u: F64, flux_v: F64, area: F64, nlev: I32) -> F64:
    """Continuity W (K+1, ny, nx) float64, m/s positive down, in KELP's operation order (_vertical.py:143-151):
    div = (flux_u + flux_v); div[:, :, 1:] -= flux_u[:, :, :-1]; div[:, 1:, :] -= flux_v[:, :-1, :];
    div = 0 where k >= nlev (KELP: div *= (k < nlev); signed zeros compare equal);
    w[:-1] = (reverse cumsum over k of div) / area, i.e. SUM FIRST, THEN ONE DIVISION: c[K-1] = div[K-1],
    c[k] = c[k+1] + div[k] for k = K-2 .. 0, sequential float64 (= np.cumsum(div[::-1], axis=0)[::-1]), then
    w[k] = c[k] / area once per point; NOT the cumsum of div / area; w[K] = 0.
    (Operation order stated unambiguously 2026-11-21, P1-T1e, reason D-046; MERGE_SPEC v1.5 W2.)
    Bit-identical to the fixture's ``w_cont`` on the CPU (tolerances P1.G1.4 continuity_w)."""
    flux_u, flux_v = np.asarray(flux_u), np.asarray(flux_v)
    area, nlev = np.asarray(area), np.asarray(nlev)
    _need_f64(flux_u=flux_u, flux_v=flux_v, area=area)           # W9, before any arithmetic
    _need_int(nlev=nlev)
    if flux_u.ndim != 3 or flux_u.shape != flux_v.shape:
        raise ValueError(f"flux_u {flux_u.shape} and flux_v {flux_v.shape} must be equal (K, ny, nx)")
    if area.shape != flux_u.shape[1:] or nlev.shape != flux_u.shape[1:]:
        raise ValueError(f"area {area.shape} and nlev {nlev.shape} must be (ny, nx) = {flux_u.shape[1:]}")
    K = flux_u.shape[0]
    div = flux_u + flux_v
    div[:, :, 1:] -= flux_u[:, :, :-1]
    div[:, 1:, :] -= flux_v[:, :-1, :]
    div *= np.arange(K)[:, None, None] < nlev
    w = np.zeros((K + 1,) + flux_u.shape[1:])
    w[:-1] = np.cumsum(div[::-1], axis=0)[::-1] / area
    return w


# -------------------------------------------------------------------------------------------- depths and the fix
def column_depth(zw: F64, nlev: I32, e3b: F64) -> F64:
    """H (ny, nx) float64, m: the TRUE column depth zw[nlev - 1] + e3b at wet columns (KELP floor; e3b is the
    partial bottom cell thickness from the derived mesh, so partial cells are included), one float64 addition;
    0.0 on land. This is the H of ``surface_fix`` / ``w_at_seam`` (MERGE_SPEC v1.5 W6)."""
    zw, nlev, e3b = np.asarray(zw), np.asarray(nlev), np.asarray(e3b)
    _need_f64(zw=zw, e3b=e3b)                                    # W9
    _need_int(nlev=nlev)
    if zw.ndim != 1 or nlev.ndim != 2 or nlev.shape != e3b.shape:
        raise ValueError(f"zw {zw.shape}, nlev {nlev.shape}, e3b {e3b.shape}: need (K+1,), (ny, nx), (ny, nx)")
    if (nlev > zw.shape[0] - 1).any() or (nlev < 0).any():
        raise ValueError("nlev outside 0..K")
    H = zw[np.maximum(nlev.astype(np.int64) - 1, 0)] + e3b
    return np.where(nlev > 0, H, 0.0)


def interface_depth(zw: F64, nlev: I32, e3b: F64) -> F64:
    """d (K+1, ny, nx) float64, m positive down: zw[k] for k < nlev, H = ``column_depth`` at k = nlev (the true
    floor; never zw[nlev]), H below (land). So d[nlev] == H exactly at every wet column."""
    zw, nlev = np.asarray(zw), np.asarray(nlev)
    H = column_depth(zw, nlev, e3b)
    kk = np.arange(zw.shape[0])[:, None, None]
    return np.where(kk < nlev[None], zw[:, None, None], H[None])


def surface_fix(w: F64, d: F64, H: F64, nlev: I32) -> tuple[F64, F64]:
    """``w_surface = fixw`` on a positive-down seam W (continuity or flipped file W, already 0 at k >= nlev):
    returns (w_fixed, correction), both (K+1, ny, nx) float64, with correction[k] = ((H - d[k]) / H) * w[0] at
    k <= nlev (wet columns), 0 elsewhere, and w_fixed = w - correction.

    d and H must be ``interface_depth`` / ``column_depth`` of the derived mesh (true floor, partial bottom cell
    included). Then w_fixed[0] == 0.0 exactly, correction[nlev] == 0.0 and w_fixed[k] == 0.0 exactly for every
    k >= nlev (W = 0 at the true floor, OPEN-4, D-042). Raises ValueError if, at any wet column, d[nlev] != H or
    d[0] != 0.0 (the floor would not be the true floor). Land columns (nlev == 0) are returned as 0."""
    w, d, H, nlev = np.asarray(w), np.asarray(d), np.asarray(H), np.asarray(nlev)
    _need_f64(w=w, d=d, H=H)                                     # W9, before any arithmetic
    _need_int(nlev=nlev)
    if w.ndim != 3 or d.shape != w.shape or H.shape != w.shape[1:] or nlev.shape != w.shape[1:]:
        raise ValueError(f"shapes: w {w.shape}, d {d.shape}, H {H.shape}, nlev {nlev.shape}; need (K+1, ny, nx) x2 and "
                         "(ny, nx) x2")
    K1 = w.shape[0]
    if (nlev < 0).any() or (nlev > K1 - 1).any():
        raise ValueError("nlev outside 0..K")
    wet = nlev > 0
    jj, ii = np.nonzero(wet)
    nl = nlev[wet].astype(np.int64)
    bad_floor = d[nl, jj, ii] != H[wet]
    if bad_floor.any():
        raise ValueError(f"d[nlev] != H at {int(bad_floor.sum())} wet columns: the floor is not the true floor "
                         "(use interface_depth / column_depth)")
    bad_top = d[0][wet] != 0.0
    if bad_top.any():
        raise ValueError(f"d[0] != 0.0 at {int(bad_top.sum())} wet columns")
    if not (H[wet] > 0.0).all():
        raise ValueError("H must be > 0 at wet columns")
    kk = np.arange(K1)[:, None, None]
    inside = (kk <= nlev[None]) & wet[None]
    Hs = np.where(wet, H, 1.0)                                  # land: dummy divisor, result discarded
    corr = np.where(inside, ((Hs[None] - d) / Hs[None]) * w[0][None], 0.0)
    w_fixed = np.where(wet[None], w - corr, 0.0)
    return w_fixed, corr


# ------------------------------------------------------------------------------------------ Fix_W reproduction
def _fixw_inputs(e3t_1d, e3t_ps, mbathy_raw):
    e3t_1d, e3t_ps, m = np.asarray(e3t_1d), np.asarray(e3t_ps), np.asarray(mbathy_raw)
    if e3t_1d.shape != (_K,) or e3t_ps.ndim != 2 or m.shape != e3t_ps.shape:
        raise ValueError(f"e3t_1d {e3t_1d.shape}, e3t_ps {e3t_ps.shape}, mbathy_raw {m.shape}: need (50,), (ny, nx), (ny, nx)")
    return e3t_1d.astype(np.float64, copy=False), e3t_ps.astype(np.float64, copy=False), m.astype(np.int64)


def _e3t_full(e3t_1d, e3t_ps, m):
    """Cell 4: (50, ny, nx) float64, NaN for k + 1 > m."""
    kk = np.arange(_K)[:, None, None]
    return np.where(kk + 1 <= m[None] - 1, e3t_1d[:, None, None], np.where(kk + 1 == m[None], e3t_ps[None], np.nan))


def fixw_h_bottom(e3t_1d: F64, e3t_ps: F64, mbathy_raw: I32) -> F64:
    """Fix_W cells 4 and 6 on the derived mesh's raw-kept fields (MERGE_SPEC v1.5 W6).

    e3t_1d (50,) float64, e3t_ps (ny, nx) float64, mbathy_raw (ny, nx) int32 (stored int16, widened); m = mbathy_raw.
    Cell 4: e3t_full[k] = e3t_1d[k] for k + 1 <= m - 1, e3t_ps at k + 1 == m, NaN for k + 1 > m.
    Cell 6: H_bottom = sum over k of e3t_full with NaN skipped, (ny, nx) float64, m positive down; 0.0 where m == 0.
    Uses mbathy_raw, so the rule-4 cells R are wet (as in Fix_W).
    Summation order (amended 2026-11-21, P1-T1d, D-045; as found by P1-T2: xarray's nan-skipping sum over one
    50-long z chunk = numpy nansum along axis 0): sequential left to right, acc = 0.0; for k = 0..49:
    acc = acc + (e3t_full[k] if not NaN else 0.0), float64, no pairwise or reordered summation. Then H_bottom ==
    the last element of the NaN-skipping cumsum of step 2 of ``fixw_depthw_ps`` (before its masking) and ==
    fixw_depthw_ps(...)[m] bitwise at every wet column. With this order tolerances P1.G1.4 fixw_reproduction_day expects 0 differing points; its one-ulp
    allowance (unchanged) is the bound for a last-bit difference in H_bottom, not an expected difference."""
    e3t_1d, e3t_ps, m = _fixw_inputs(e3t_1d, e3t_ps, mbathy_raw)
    full = _e3t_full(e3t_1d, e3t_ps, m)
    acc = np.zeros(m.shape, np.float64)
    for k in range(_K):                                          # explicit sequential order (no pairwise summation)
        acc = acc + np.where(np.isnan(full[k]), 0.0, full[k])
    return acc


def fixw_depthw_ps(e3t_1d: F64, e3t_ps: F64, mbathy_raw: I32) -> F64:
    """Fix_W cells 4-5: the notebook's per-column, per-interface depth depthw_ps (MERGE_SPEC v1.5 W6). Added
    2026-11-21 (P1-T1d, reason D-045: cell 7 sets z = -depthw_ps, which cell 13 uses).

    Inputs as ``fixw_h_bottom`` (e3t_1d (50,) float64, e3t_ps (ny, nx) float64, mbathy_raw (ny, nx) int32; m =
    mbathy_raw). Returns depthw_ps (50, ny, nx) float64, m positive down; index k = W interface k = top of mesh
    level k (positional, aligned with the W file's depthw index; the coordinate itself is dropped, cell 5).
    Operation order (cells 4-5 as written):
    1. e3t_full as in ``fixw_h_bottom`` (cell 4).
    2. c = cumsum over k of e3t_full, sequential left to right in float64, NaN skipped (xarray cumsum); then
       c := NaN where k + 1 > m.
    3. shift by one level: s[0] = NaN, s[k] = c[k - 1] for k = 1..49; then fillna(0.0) (every NaN -> 0.0).
    4. depthw_ps = s, then NaN where k > m.
    Result: depthw_ps[0] == 0.0 at every column (land included); depthw_ps[k] == c[k - 1] for 1 <= k <= m (the
    partial bottom cell e3t_ps enters at k = m); NaN for k > m; on land columns (m == 0) 0.0 at k = 0 and NaN
    below. depthw_ps[m] == fixw_h_bottom(...) bitwise at every wet column (same values, same order; P1-T2: all
    121,997 wet columns of the crop). Rule-4 cells R are wet (raw mbathy). The fixture does not store depthw_ps."""
    e3t_1d, e3t_ps, m = _fixw_inputs(e3t_1d, e3t_ps, mbathy_raw)
    full = _e3t_full(e3t_1d, e3t_ps, m)
    kk = np.arange(_K)[:, None, None]
    c = np.cumsum(np.where(np.isnan(full), 0.0, full), axis=0)   # sequential along k; NaN skipped
    c = np.where(kk + 1 > m[None], np.nan, c)
    s = np.full_like(c, np.nan)
    s[1:] = c[:-1]
    s = np.where(np.isnan(s), 0.0, s)
    return np.where(kk > m[None], np.nan, s)


def fixw_reproduce(w_file_up: F32, depthw_ps: F64, h_bottom: F64, mbathy_raw: I32) -> F32:
    """Reproduce Fix_W.ipynb cells 7, 10, 12-14 and 18 AS WRITTEN on one record of the raw W (file convention,
    positive UP). Signature amended 2026-11-21 (P1-T1d, reason D-045): ``depthw`` (50,) replaced by ``depthw_ps``.

    An oracle reproduction for G1.4 fixw_reproduction_day / G1.4b, never the seam W (use ``w_at_seam``).

    w_file_up : (50, ny, nx) float32, vovecrtz decoded with ``parcels.kelp.interfaces.decode_land`` (land NaN).
    depthw_ps : (50, ny, nx) float64, ``fixw_depthw_ps`` (m, positive down; Fix_W's z = -depthw_ps, cell 7). NOT the
                W file's 1-D depthw coordinate.
    h_bottom : (ny, nx) float64, ``fixw_h_bottom`` (Fix_W H_bottom, cell 6; raw mbathy, e3t_ps).
    mbathy_raw : (ny, nx) int32, raw mbathy (Fix_W runs on the raw mesh; rule-4 cells are wet there). Used for input
                 checks only, not in the arithmetic (the notebook has no mask): ValueError if a shape differs, if
                 depthw_ps[0] != 0.0 anywhere, or if depthw_ps or h_bottom is not finite at some k <= mbathy_raw of
                 a column with mbathy_raw > 0.
    Returns W_fixed (50, ny, nx) float32. Operation order, per point (k, j, i), CPU NumPy, no reordering:
      cell 7:  z = -depthw_ps (exact negation); H = h_bottom (broadcast over k).
      cell 10: deta = w_file_up[0] (float32; NaN on land columns, no fillna).
      cell 12: W_merc = w_file_up with NaN -> 0.0 (float32).
      cell 13: t = z + H (float64; bitwise equal to H - depthw_ps); t = t / H; W_eta = t * float64(deta) (float64).
      cell 14: W_fixed64 = float64(W_merc) - W_eta (float64).
      cell 18: W_fixed = float32(W_fixed64) (round to nearest). Cell 19 (the file write, variable renamed vovecrtz in
               cell 16) is not part of this function.
    Values: W_fixed[0] == 0.0 exactly at columns with mbathy_raw > 0 (z = -0.0, H / H == 1). At k = mbathy_raw,
    W_eta == 0 (signed zero possible) when depthw_ps[mbathy_raw] == h_bottom bitwise, so W_fixed == W_merc there
    (the raw W); returned as computed, reported by the tests, not gated (OPEN-4, D-042). NaN, as written and not
    zeroed: W_fixed is NaN at k > mbathy_raw of every column with mbathy_raw > 0 (depthw_ps NaN) and at every k of
    land columns (mbathy_raw == 0: H == 0 gives 0/0 at k = 0, depthw_ps and deta are NaN); finite at every
    k <= mbathy_raw of a column with mbathy_raw > 0. The invalid-value floating-point condition of 0/0 on land is
    expected, not an error.
    """
    w, dps, hb, m = np.asarray(w_file_up), np.asarray(depthw_ps), np.asarray(h_bottom), np.asarray(mbathy_raw)
    if w.ndim != 3 or dps.shape != w.shape or hb.shape != w.shape[1:] or m.shape != w.shape[1:]:
        raise ValueError(f"shapes: w_file_up {w.shape}, depthw_ps {dps.shape}, h_bottom {hb.shape}, mbathy_raw {m.shape}; "
                         "need (50, ny, nx) x2 and (ny, nx) x2")
    if w.dtype != np.float32 or dps.dtype != np.float64 or hb.dtype != np.float64:
        raise ValueError(f"dtypes: w_file_up {w.dtype} (float32), depthw_ps {dps.dtype} (float64), h_bottom {hb.dtype} "
                         "(float64)")
    if (dps[0] != 0.0).any():                                    # NaN != 0.0 is True: NaN at k = 0 is refused too
        raise ValueError(f"depthw_ps[0] != 0.0 at {int((dps[0] != 0.0).sum())} columns")
    kk = np.arange(w.shape[0])[:, None, None]
    chk = (kk <= m[None]) & (m[None] > 0)
    if not np.isfinite(dps[chk]).all():
        raise ValueError("depthw_ps is not finite at some k <= mbathy_raw of a wet column")
    if not np.isfinite(np.broadcast_to(hb, w.shape)[chk]).all():
        raise ValueError("h_bottom is not finite at a wet column")
    with np.errstate(invalid="ignore", divide="ignore"):         # 0/0 on land columns is expected (as written)
        z = -dps                                                 # cell 7
        deta = w[0]                                              # cell 10 (float32, NaN on land)
        w_merc = np.where(np.isnan(w), np.float32(0.0), w)       # cell 12
        t = z + hb[None]                                         # cell 13
        t = t / hb[None]
        w_eta = t * deta.astype(np.float64)[None]
        w_fixed64 = w_merc.astype(np.float64) - w_eta            # cell 14
        return w_fixed64.astype(np.float32)                      # cell 18


# --------------------------------------------------------------------------------------------------- the seam
def w_at_seam(w_cont: F64 | None, w_file_up: F32 | None, source: WSource, surface: WSurface,
              d: F64, H: F64, nlev: I32) -> F64:
    """The W handed to the kernel: (K+1, ny, nx) float64, m/s positive down, per ``source`` and ``surface``.
    FILE: w = -float64(w_file_up) on interfaces 0..49, w[50] = 0, land 0 (sign flip as convert.py:321), then
    w = 0 at k >= nlev. FIXW: ``surface_fix(w, d, H, nlev)[0]``; RESIDUAL: w unchanged.
    d, H: ``interface_depth`` / ``column_depth`` of the derived mesh (true floor zw[nlev - 1] + e3b, partial
    bottom cell included). For every source and surface the result is exactly 0.0 at k >= nlev, i.e. at the
    true floor and below (OPEN-4, D-042; MERGE_SPEC v1.5 W1).
    Exactly one of ``w_cont`` / ``w_file_up`` is given, matching ``source``."""
    if not isinstance(source, WSource) or not isinstance(surface, WSurface):
        raise ValueError(f"source {source!r} / surface {surface!r} must be WSource / WSurface members")
    d, H, nlev = np.asarray(d), np.asarray(H), np.asarray(nlev)
    _need_f64(d=d, H=H)                                          # W9
    _need_int(nlev=nlev)
    K1 = d.shape[0]
    shape = (K1,) + nlev.shape
    if d.shape != shape or H.shape != nlev.shape:
        raise ValueError(f"d {d.shape}, H {H.shape}, nlev {nlev.shape}: need (K+1, ny, nx), (ny, nx), (ny, nx)")
    below = np.arange(K1)[:, None, None] >= nlev[None]
    if source is WSource.CONTINUITY:
        if w_cont is None or w_file_up is not None:
            raise ValueError("source CONTINUITY needs w_cont and no w_file_up")
        w_cont = np.asarray(w_cont)
        _need_f64(w_cont=w_cont)                                 # W9
        if w_cont.shape != shape:
            raise ValueError(f"w_cont {w_cont.shape}, expected {shape}")
        w = np.where(below, 0.0, w_cont.astype(np.float64, copy=False))
    else:
        if w_file_up is None or w_cont is not None:
            raise ValueError("source FILE needs w_file_up and no w_cont")
        w_file_up = np.asarray(w_file_up)
        if w_file_up.dtype not in (np.float32, np.float64):      # W9: a forcing value, float32 (file) or float64
            raise ValueError(f"w_file_up must be float32 or float64, got {w_file_up.dtype}")
        if w_file_up.shape != (K1 - 1,) + nlev.shape:
            raise ValueError(f"w_file_up must be {(K1 - 1,) + nlev.shape}, got {w_file_up.shape}")
        w = np.zeros(shape, np.float64)
        w[:-1] = -np.where(np.isnan(w_file_up), 0.0, w_file_up.astype(np.float64))   # widened once (exact)
        w = np.where(below, 0.0, w)
    if surface is WSurface.FIXW:
        w = surface_fix(w, d, H, nlev)[0]
    return w
