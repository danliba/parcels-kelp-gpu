# Portions of this module (``_partial_level``, the face-level rule and the nlev rule of ``convert_mesh``) are
# reimplemented from KELP (CliDyn/kelp), files kelp/readers/nemo/_mesh.py and _vertical.py, as installed in the oracle
# environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence follows.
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
"""Conversion layer (contract v1 part A, Phase 1): derived NEMO/GLORYS mesh + forcing -> KELP raster layout.

Implementation of the contract names of ``parcels.kelp.interfaces`` (MERGE_SPEC v1.1, v1.2, v1.6, v1.7, v1.8). This
module must not import ``parcels.kelp.interfaces`` (the interfaces module binds to it) and never imports ``kelp``.

The logic follows the KELP NEMO C-grid reader conventions (compact partial levels, face levels, land decoding) as the
contract states them; it is a CPU NumPy reference. Only the derived mesh file is read (never the raw GLORYS zgr/hgr).
"""
from __future__ import annotations

from dataclasses import dataclass
from os import PathLike
from typing import Literal

import netCDF4
import numpy as np
import numpy.typing as npt

F64 = npt.NDArray[np.float64]
F32 = npt.NDArray[np.float32]
I32 = npt.NDArray[np.int32]
I64 = npt.NDArray[np.int64]

#: NetCDF default fill for float32 (NC_FILL_FLOAT). Land marker of the raw T, S and W files (audit I1-1).
NC_FILL_FLOAT32: float = 9.969209968386869e36

_PARTIAL_RTOL = 1e-4          # KELP _partial_level relative tolerance (MERGE_SPEC v1.6 P2/P6)


@dataclass(frozen=True)
class KelpLayout:
    """The raster layout (regional only in Phase 1, OPEN-1); see the stub in parcels.kelp.interfaces."""

    raw_shape: tuple[int, int]
    halo_cols: bool = False
    halo_row: bool = False
    periodic: bool = False
    fold: Literal["T", "F"] | None = None

    def __post_init__(self):
        if self.periodic:
            raise NotImplementedError("periodic layout (Iperio/Jperio) is not supported in Phase 1 (OPEN-1)")
        if self.fold is not None:
            raise NotImplementedError("folded layout (NFold) is not supported in Phase 1 (OPEN-1)")

    @property
    def pad_cols(self) -> bool:
        return False

    @property
    def pad_row(self) -> bool:
        return False

    @property
    def shape(self) -> tuple[int, int]:
        return (int(self.raw_shape[0]), int(self.raw_shape[1]))

    @property
    def c0(self) -> int:
        return 0

    @property
    def ni(self) -> int:
        return 0


@dataclass(frozen=True)
class ConvertedMesh:
    """Static KELP-layout mesh quantities (see the stub's docstring in parcels.kelp.interfaces)."""

    layout: KelpLayout
    glamf: F64
    gphif: F64
    e1t: F64
    e2t: F64
    e2u: F64
    e1v: F64
    area: F64
    nlev: I32
    zw: F64
    e3b: F64
    e3t: F64
    e3u: F64
    e3v: F64
    face_levels_u: I32
    face_levels_v: I32
    elem_ji: I64

    # Host-only extras, NOT dataclass fields (no annotation; IF5 (5)): the derived mesh file's T-cell coordinates,
    # float64 (ny, nx), degrees east / north, values unchanged, set by ``convert_mesh`` for ``sun_table`` (MERGE_SPEC
    # SN2). Not part of equality, repr or the constructor, so ``dataclasses.replace`` does not carry them over.
    # None if the file has no such variable or the object was not built by ``convert_mesh``.
    glamt = None
    gphit = None
    gdept_1d = None          # IF5 (6): the reference T depths, float64 (K,), m; with glamt / gphit the axes of TS2


# ----------------------------------------------------------------------------------------------------------- layout
def _attr_int(ds, name: str) -> int:
    return int(np.asarray(ds.getncattr(name)).reshape(-1)[0]) if name in ds.ncattrs() else 0


def detect_layout(mesh_path: str | PathLike) -> KelpLayout:
    """Layout of a derived mesh file. Regional only in Phase 1 (periodic / folded refused, NotImplementedError)."""
    with netCDF4.Dataset(str(mesh_path)) as d:
        for attr in ("Iperio", "Jperio", "NFold"):
            val = _attr_int(d, attr)
            if val != 0:
                raise NotImplementedError(
                    f"{attr} = {val}: periodic or folded (global ORCA) layouts are not supported in Phase 1 "
                    f"(MERGE_SPEC OPEN-1 (a), regional layout only)")
        ny, nx = (int(d.dimensions[n].size) for n in ("y", "x"))
    return KelpLayout(raw_shape=(ny, nx))


# ------------------------------------------------------------------------------------------------------------- mesh
def _partial_level(e3, dzw):
    """Per face: kb = first k with abs(e3 - dzw[k]) > 1e-4 * dzw[k] (-1 if none) and the thickness there."""
    dev = np.abs(e3 - dzw[:, None, None]) > _PARTIAL_RTOL * dzw[:, None, None]
    kb = np.where(dev.any(axis=0), dev.argmax(axis=0), -1).astype(np.int64)
    th = np.take_along_axis(e3, np.maximum(kb, 0)[None], axis=0)[0]
    return kb, th


def _thickness_with_partial(dzw, ny, nx, kb, th):
    out = np.broadcast_to(dzw[:, None, None], (dzw.size, ny, nx)).copy()
    j, i = np.nonzero(kb >= 0)
    out[kb[j, i], j, i] = th[j, i]
    return out


def convert_mesh(mesh_path: str | PathLike) -> ConvertedMesh:
    """Read the derived mesh file and return the KELP-layout static quantities (MERGE_SPEC v1.1, v1.3, v1.6)."""
    layout = detect_layout(mesh_path)
    with netCDF4.Dataset(str(mesh_path)) as d:
        d.set_auto_maskandscale(False)

        def rd(name, dtype=None):
            a = np.asarray(d[name][...])
            return a if dtype is None else a.astype(dtype, copy=False)

        glamf, gphif = rd("glamf", np.float64), rd("gphif", np.float64)
        e1t, e2t = rd("e1t", np.float64), rd("e2t", np.float64)
        e2u, e1v = rd("e2u", np.float64), rd("e1v", np.float64)
        mb = rd("mbathy").astype(np.int32)
        e3t_1d = rd("e3t_1d", np.float64)
        e3t_0, e3u_0, e3v_0 = (rd(n, np.float64) for n in ("e3t_0", "e3u_0", "e3v_0"))
        # IF5 (5): optional here; only the sun table may refuse a mesh without them
        t_lonlat = {n: rd(n, np.float64) for n in ("glamt", "gphit") if n in d.variables}
        if "gdept_1d" in d.variables:                     # IF5 (6): optional here; the temperature sampling refuses
            t_lonlat["gdept_1d"] = rd("gdept_1d", np.float64)
    ny, nx = mb.shape
    K = e3t_1d.size
    zw = np.r_[0.0, np.cumsum(e3t_1d)]
    dzw = np.diff(zw)
    area = e1t * e2t

    # levels (P5, H6)
    nlev = np.zeros((ny, nx), np.int32)
    nlev[1:, 1:] = mb[1:, 1:]
    fu = mb.copy()
    fu[:, :-1] = np.minimum(mb[:, :-1], mb[:, 1:])
    fv = mb.copy()
    fv[:-1, :] = np.minimum(mb[:-1, :], mb[1:, :])

    # e3b (P6): e3t_0[mb-1] wherever mb >= 1 (frame included), 0.0 elsewhere
    jj, ii = np.nonzero(mb >= 1)
    e3b = np.zeros((ny, nx), np.float64)
    e3b[jj, ii] = e3t_0[mb[jj, ii] - 1, jj, ii]

    # e3t: dzw[k] everywhere, bottom wet cell (nlev >= 1) carries e3b
    e3t = np.broadcast_to(dzw[:, None, None], (K, ny, nx)).copy()
    jw, iw = np.nonzero(nlev >= 1)
    e3t[nlev[jw, iw] - 1, jw, iw] = e3b[jw, iw]

    kbu, thu = _partial_level(e3u_0, dzw)
    kbv, thv = _partial_level(e3v_0, dzw)
    e3u = _thickness_with_partial(dzw, ny, nx, kbu, thu)
    e3v = _thickness_with_partial(dzw, ny, nx, kbv, thv)

    elem_ji = np.argwhere(nlev > 0).astype(np.int64)    # np.nonzero order, wet cells only (frame has nlev 0)
    mesh = ConvertedMesh(layout=layout, glamf=glamf, gphif=gphif, e1t=e1t, e2t=e2t, e2u=e2u, e1v=e1v, area=area,
                         nlev=nlev, zw=zw, e3b=e3b, e3t=e3t, e3u=e3u, e3v=e3v, face_levels_u=fu.astype(np.int32),
                         face_levels_v=fv.astype(np.int32), elem_ji=elem_ji)
    for name, value in t_lonlat.items():
        object.__setattr__(mesh, name, value)           # frozen dataclass; not a field (see the class)
    return mesh


# ------------------------------------------------------------------------------------------------------ index map
def kelp_elem_to_sgrid_cell(j: npt.ArrayLike, i: npt.ArrayLike) -> tuple[I64, I64]:
    """KELP element (j, i) -> Parcels node-cell (yi, xi) = (j - 1, i - 1)."""
    return np.asarray(j, dtype=np.int64) - 1, np.asarray(i, dtype=np.int64) - 1


def sgrid_cell_to_kelp_elem(yi: npt.ArrayLike, xi: npt.ArrayLike) -> tuple[I64, I64]:
    """Parcels node-cell (yi, xi) -> KELP element (j, i) = (yi + 1, xi + 1)."""
    return np.asarray(yi, dtype=np.int64) + 1, np.asarray(xi, dtype=np.int64) + 1


# --------------------------------------------------------------------------------------------------- land decoding
def _nonfill_bad(values: np.ndarray, is_fill: np.ndarray) -> np.ndarray:
    """inf, or |value| > 1e30 that is not the (accepted) fill."""
    with np.errstate(invalid="ignore"):
        return np.isinf(values) | ((np.abs(values) > 1e30) & ~is_fill)


def _fill_mask(values: np.ndarray, fill_value: float | None) -> np.ndarray:
    fill = np.float32(NC_FILL_FLOAT32 if fill_value is None else fill_value).astype(values.dtype)
    return values == fill


def _refuse_nonfloat(dtype, what: str) -> None:
    if np.dtype(dtype) not in (np.dtype(np.float32), np.dtype(np.float64)):
        raise ValueError(f"{what}: packed or non-float forcing (dtype {np.dtype(dtype).name}) is refused; only float32 "
                         f"and float64 are accepted (MERGE_SPEC v1.7 L5)")


def _refuse_packed_meta(var: str, kind: str, dtype, meta: dict) -> None:
    """MERGE_SPEC v1.7 L5: non-float dtype, scale_factor != 1 or add_offset != 0 (identity accepted)."""
    what = f"{var} ({kind})"
    _refuse_nonfloat(dtype, what)
    for name, ident in (("scale_factor", 1.0), ("add_offset", 0.0)):
        if name in meta and not np.all(np.asarray(meta[name], dtype=np.float64) == ident):
            raise ValueError(f"{what}: packed forcing, {name} = {np.asarray(meta[name]).tolist()!r} "
                             f"(only {name} = {ident} is accepted, MERGE_SPEC v1.7 L5)")


def decode_land(values: np.ndarray, kind: Literal["T", "S", "U", "V", "W"],
                fill_value: float | None) -> np.ndarray:
    """Land decoding of raw forcing values (MERGE_SPEC v1.7), same dtype as ``values``; always a fresh array."""
    return _decode_land(values, kind, fill_value, copy=True)


def _decode_land(values: np.ndarray, kind: str, fill_value: float | None, copy: bool) -> np.ndarray:
    """``decode_land``; with ``copy=False`` U, V return ``values`` itself (no copy). For callers that only read the
    result and own ``values`` (``_velocity_from_raw``: a record just read from the file; SB3, D-128)."""
    values = np.asarray(values)
    _refuse_nonfloat(values.dtype, f"decode_land({kind})")
    if kind in ("T", "S", "W"):
        is_fill = _fill_mask(values, fill_value)
        if _nonfill_bad(values, is_fill).any():
            raise ValueError(f"decode_land({kind}): inf or non-fill value with |value| > 1e30")
        out = values.copy()
        out[is_fill | np.isnan(values)] = np.nan
        return out
    if kind in ("U", "V"):
        nc_fill = _fill_mask(values, None)
        if nc_fill.any():
            raise ValueError(f"decode_land({kind}): value equal to the NetCDF default fill 9.96921e36 (error for U, V)")
        if _nonfill_bad(values, nc_fill).any():
            raise ValueError(f"decode_land({kind}): inf or value with |value| > 1e30")
        return values.copy() if copy else values
    raise ValueError(f"decode_land: unknown kind {kind!r}")


# ------------------------------------------------------------------------------------------------------ velocities
def _velocity_from_raw(raw: np.ndarray, var: str, kind: str, record: int, face_levels: np.ndarray) -> F64:
    raw = np.asarray(raw)
    K, ny, nx = raw.shape
    # located refusal of fill / inf / huge values (decode_land has no location)
    with np.errstate(invalid="ignore"):
        bad = _fill_mask(raw, None) | _nonfill_bad(raw, np.zeros(raw.shape, bool))
    if bad.any():
        k, j, i = (int(a) for a in np.argwhere(bad)[0])
        raise ValueError(f"{var} record {record}: invalid land marker or value {raw[k, j, i]!r} at (k, j, i) = "
                         f"{(k, j, i)} (fill, inf or |value| > 1e30)")
    dec = _decode_land(raw, kind, None, copy=False)      # read only below; raw is not returned
    wet = np.arange(K)[:, None, None] < face_levels[None]
    nan = np.isnan(dec)
    refused = nan & wet
    if kind == "V":
        refused[:, ny - 1, :] = False       # open north edge: raw NaN at wet faces becomes 0.0 (MERGE_SPEC v1.7 L3)
    if refused.any():
        k, j, i = (int(a) for a in np.argwhere(refused)[0])
        raise ValueError(f"{var} record {record}: land marker (NaN) at derived wet face (k, j, i) = {(k, j, i)}")
    out = dec.astype(np.float64)                         # a fresh copy; NaN -> 0.0 (same values as np.where(nan, 0.0, .))
    out[nan] = 0.0
    out[~wet] = 0.0
    return out


def _check_file_var(path, var: str, kind: str) -> None:
    with netCDF4.Dataset(str(path)) as d:
        v = d[var]
        _refuse_packed_meta(var, kind, v.dtype, {n: v.getncattr(n) for n in v.ncattrs()})


def _read_raw(path, var: str, record: int):
    with netCDF4.Dataset(str(path)) as d:
        v = d[var]
        v.set_auto_maskandscale(False)
        return np.asarray(v[record])


def face_velocities(grid_u_path: str | PathLike, grid_v_path: str | PathLike, record: int,
                    mesh: ConvertedMesh) -> tuple[F64, F64]:
    """u, v (K, ny, nx) float64 of one record, KELP layout (MERGE_SPEC v1.2, v1.7 L1, L3)."""
    _check_file_var(grid_u_path, "vozocrtx", "U")
    _check_file_var(grid_v_path, "vomecrty", "V")
    ru = _read_raw(grid_u_path, "vozocrtx", record)
    rv = _read_raw(grid_v_path, "vomecrty", record)
    return (_velocity_from_raw(ru, "vozocrtx", "U", record, mesh.face_levels_u),
            _velocity_from_raw(rv, "vomecrty", "V", record, mesh.face_levels_v))


def face_velocities_from_sgrid(ds, record: int, mesh: ConvertedMesh) -> tuple[F64, F64]:
    """Same as ``face_velocities`` from the SGRID dataset of ``parcels.convert.nemo_to_sgrid`` (v1.2 table)."""
    for name, var, kind in (("U", "vozocrtx", "U"), ("V", "vomecrty", "V")):
        da = ds[name]
        meta = {**da.encoding, **da.attrs}
        _refuse_packed_meta(var, kind, da.dtype, meta)
        enc_dtype = da.encoding.get("dtype")
        if enc_dtype is not None:
            _refuse_nonfloat(enc_dtype, f"{var} ({kind}) stored dtype")
    ru = np.asarray(ds["U"].isel(time=record).transpose("depth_center", "y_center", "x").values)
    rv = np.asarray(ds["V"].isel(time=record).transpose("depth_center", "y", "x_center").values)
    return (_velocity_from_raw(ru, "vozocrtx", "U", record, mesh.face_levels_u),
            _velocity_from_raw(rv, "vomecrty", "V", record, mesh.face_levels_v))


def face_fluxes(u: F64, v: F64, mesh: ConvertedMesh) -> tuple[F64, F64]:
    """flux_u = (u * e2u) * e3u, flux_v = (v * e1v) * e3v, float64, m^3/s, in this operation order."""
    return (u * mesh.e2u[None]) * mesh.e3u, (v * mesh.e1v[None]) * mesh.e3v


def cell_volumes(mesh: ConvertedMesh) -> F64:
    """volume = area * e3t, (K, ny, nx) float64, m^3, at every point."""
    return mesh.area[None] * mesh.e3t
