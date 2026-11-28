# The step below is a reimplementation (Numba @njit kernels copied, NumPy driver ported) of KELP's ``nemo_cgrid3d_step``
# RK4 path and its element search, KELP (CliDyn/kelp) files kelp/numerics/nemo_cgrid.py, kelp/numerics/integrators.py,
# kelp/core/mesh.py, kelp/readers/nemo/_mesh.py and kelp/core/geometry.py, as installed in the oracle environment:
# kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence follows.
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
"""KELP 3-D C-grid RK4 step on the CPU (contract v1 Phase 2 rows, MERGE_SPEC v1.24 K4, K5, K10).

Implementation of the contract names of ``parcels.gpu.step.interfaces`` (``RecordVelocity``, ``StepMesh``,
``build_step_mesh``, ``find_elements``, ``kelp_rk4_step``; MERGE_SPEC v1.8 "Implementation modules and binding", v1.27).
This module must not import ``parcels.gpu.step.interfaces`` (that module binds to this one) and never imports ``kelp``
(v1.18 PK3: KELP's code is copied with its constants, v1.4 K3).

Structure (as KELP: a NumPy driver around Numba cores)
    ``_search``  nearest node (exact anchor guard, occupancy grid-hash cell) and containing element, Numba, copied from
                 KELP's ``kelp/core/mesh.py``; ``find_elements`` and the end-cell search of the step use them.
    ``_cgrid``   KELP's ``_interp_nemo_cgrid_core`` (exact Delandmeter-van Sebille C-grid interpolation, partial
                 cells, ``ds/dt`` in levels per second), Numba, copied.
    this file    the statics (``build_step_mesh``: KELP's element set and corner table), the helpers ``z`` -> ``s`` and
                 ``s`` -> ``z`` (``_level_coord``), the stage velocities (``_stage_vels``) and the step driver, ported
                 from ``nemo_cgrid3d_step`` operation for operation (v1.17 M5).

Math mode (v1.17 M1-M5, v1.24 K10): float64 only, no ``fastmath`` and no FMA contraction in any ``@njit`` (Numba CPU
without fastmath does not contract; NumPy never does), IEEE division and sqrt, KELP's operation order. Transcendentals
(v1.17 M4; the list asked for by K10): ``np.cos`` on the stage-latitude ARRAY in ``_z0`` (NumPy, as KELP's
``I._z0``, nemo_cgrid.py:466); ``np.cos`` inside the Numba interpolation kernel (libm via LLVM, as KELP,
``_interp_nemo_cgrid_core``: ``cosl``, edge-length cosines); ``np.cos`` / ``np.sin`` / ``np.arccos`` / ``np.arcsin``
inside the Numba nearest-node kernels (``_node_xyz_fill``, ``_grid_hash_nearest_*``, ``_cap_extents``,
``_anchor_provable_rect``, ``_project_to_local_xy``); ``np.deg2rad`` / ``np.cos`` / ``np.sin`` / ``np.linalg.norm`` in
the mesh-build-time ``find_nonconvex_quads`` (NumPy, as KELP). ``wrap_lon`` is NumPy ``%``; ``clamp_lat`` is
``np.clip``.

The particle SoA is updated in place (v1.13); ``elem`` is a hint that this step neither reads nor writes (KELP
searches afresh every step, ST7), so results cannot depend on it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import numpy.typing as npt

from . import _search as S
from ._cgrid import METERS_PER_DEG_LAT, _loop_interp_nemo_cgrid

if TYPE_CHECKING:
    from parcels.kelp.interfaces import ConvertedMesh

F64 = npt.NDArray[np.float64]
I8 = npt.NDArray[np.int8]
I32 = npt.NDArray[np.int32]
I64 = npt.NDArray[np.int64]

# KELP enums (parcels.kelp.run.interfaces; MERGE_SPEC v1.12): ParticleStatus ALIVE 1, OUTSIDE 3; FailureReason
# INTERPOLATION_FAILED 1, OUT_OF_BOUNDS 2. Literals, so that this module needs no other contract module.
_ALIVE = 1
_OUTSIDE = 3
_INTERPOLATION_FAILED = 1
_OUT_OF_BOUNDS = 2

# nemo_cgrid.py:_BUTCHER["rk4"]: stage fractions a_n and weights b_n
_A = (0.0, 0.5, 0.5, 1.0)
_B = (1 / 6, 1 / 3, 1 / 3, 1 / 6)


@dataclass(frozen=True)
class RecordVelocity:
    """The velocities of ONE forcing record as handed to the step (MERGE_SPEC v1.26 F1-F5), KELP's VelocityField of
    the 3-D C-grid path (u, v face rasters, w on the interfaces) in raster shape. The step velocity ``vel`` of an
    interpolated bracket (KELP's ``LazyLerpField``) is passed as a RecordVelocity too, with record = idx_a.

    Attributes (shapes; dtype; units, sign)
    ---------------------------------------
    record : int                   forcing record index (0-based, time_counter order).
    u : (K, ny, nx) float64        east-face velocity, m/s, positive towards +i; 0.0 on land faces.
    v : (K, ny, nx) float64        north-face velocity, m/s, positive towards +j; 0.0 as u.
    w : (K+1, ny, nx) float64      seam W, m/s, positive DOWN, on the top interface of level k; 0.0 at k >= nlev.
    """

    record: int
    u: F64
    v: F64
    w: F64


@dataclass(frozen=True)
class StepMesh:
    """Static data of the step, built once per run from the Phase 1 ``ConvertedMesh`` (MERGE_SPEC v1.24 K4, v1.27).

    Attributes (shapes; dtype; units)
    ---------------------------------
    converted : ConvertedMesh      the Phase 1 statics, unchanged.
    elem_ji : (E, 2) int64         (j, i) of every element of KELP's mesh, in KELP's element order: the wet elements
                                   (== ``converted.elem_ji``) followed by the ONE ring of dry zero-velocity elements.
    n_wet : int                    number of wet elements (the first n_wet rows of elem_ji).
    corner_lon, corner_lat : (E, 4) float64  F-point corners SW, SE, NE, NW of each element, degrees.
    search : object                implementation-defined search structure (here a ``_Statics``: the grid-hash mesh of
                                   ``_search`` and the flat static arrays of the interpolation kernel).

    Tracer room (v1.31 TR1): elem_ji and ``converted`` (nlev, zw, e3t) are all a Phase 6 sampler needs; the containment
    and local-coordinate code stays callable outside ``kelp_rk4_step`` (``find_elements``, ``_level_coord``,
    ``_cell_thickness`` below).
    """

    converted: ConvertedMesh
    elem_ji: I64
    n_wet: int
    corner_lon: F64
    corner_lat: F64
    search: object


class _Statics:
    """The flat static arrays of KELP's exact-C-grid mesh (``mesh._nemo_cgrid_*``) and its search mesh."""

    def __init__(self, hash_mesh, ny, nx, nlev_e, nlev_raster, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f,
                 e3v_f, corners, elem_ji):
        self.hash_mesh = hash_mesh            # _search.Mesh: nodes, node_to_elems, grid hash, exact_nearest flag
        self.ny = ny
        self.nx = nx
        self.nlev_e = nlev_e                  # (E,) int32, ring elements 0 (KELP _nemo_cgrid_nlev)
        self.nlev_raster = nlev_raster        # (ny*nx,) int32, wet-element cells only (KELP _nemo_cgrid_nlev_raster)
        self.e2u_f = e2u_f
        self.e1v_f = e1v_f
        self.area_f = area_f
        self.zw = zw
        self.e3b_f = e3b_f
        self.kbu_f = kbu_f
        self.e3u_f = e3u_f
        self.kbv_f = kbv_f
        self.e3v_f = e3v_f
        self.corners = corners                # (E, 4) int32 node ids SW, SE, NE, NW
        self.elem_ji = elem_ji                # (E, 2) int64

    def kernel_args(self):
        """The static arguments of ``_loop_interp_nemo_cgrid`` after ``time_dir`` (KELP ``_nemo_cgrid_args``)."""
        h = self.hash_mesh
        return (h.node_to_elems, h.node_to_elems_count, h.elem_nodes, h.nodes_lon, h.nodes_lat, self.corners,
                self.elem_ji, self.nlev_e, self.nx, self.e2u_f, self.e1v_f, self.area_f, self.zw, self.e3b_f,
                self.kbu_f, self.e3u_f, self.kbv_f, self.e3v_f)


# ------------------------------------------------------------------------------------------------ the statics
def _partial_level(zw: F64, e3: F64) -> tuple[I32, F64]:
    """Per column the first level whose face thickness differs from the reference layer, and that thickness, flat; -1 /
    0.0 where none. ``ConvertedMesh.e3u`` / ``e3v`` equal the reference layer except at that level (MERGE_SPEC v1.6
    P6), so ``!=`` finds exactly KELP's ``_partial_level`` level (kelp/readers/nemo/_vertical.py, 1e-4 rel. test)."""
    ref = np.diff(zw)[:, None, None]
    diff = e3 != ref
    kb = np.where(diff.any(0), diff.argmax(0), -1)
    th = np.take_along_axis(e3, np.maximum(kb, 0)[None], 0)[0]
    return kb.astype(np.int32).reshape(-1), np.where(kb >= 0, th, 0.0).reshape(-1)


def build_step_mesh(mesh: ConvertedMesh) -> StepMesh:
    """Build the step statics from the Phase 1 converted mesh: KELP's element set (wet + one dry ring, KELP order),
    the element corners and a search structure. No file I/O, no import of kelp. Deterministic: two calls give
    equal arrays. Raises ValueError if ``mesh.layout`` is not the regional layout (OPEN-1 (a)).

    Follows kelp/readers/nemo/_mesh.py:``build_nemo_cgrid_mesh`` for the regional layout, then the run setup of
    kelp/tracking.py:3056-3077 (``set_exact_nearest(mesh, True)``, ``apply_grid_hash_cell_rule(mesh, 'occupancy')``)."""
    lay = mesh.layout
    if lay.periodic or lay.fold is not None or getattr(lay, "halo_cols", False) or getattr(lay, "halo_row", False):
        raise ValueError(f"build_step_mesh supports the regional layout only (OPEN-1 (a)), got {lay!r}")
    lon2d = np.asarray(mesh.glamf, dtype=np.float64)
    lat2d = np.asarray(mesh.gphif, dtype=np.float64)
    ny, nx = lon2d.shape
    flat_lon = lon2d.reshape(-1)
    flat_lat = lat2d.reshape(-1)
    ej0, ei0 = mesh.elem_ji[:, 0], mesh.elem_ji[:, 1]
    wet = np.zeros((ny, nx), dtype=bool)
    wet[ej0, ei0] = True

    def quads(j, i):
        """Flat F indices of the corners SW, SE, NE, NW of the cells (j, i)."""
        return np.stack([(j + dj) * nx + (i + di) for dj, di in ((-1, -1), (-1, 0), (0, 0), (0, -1))], axis=1)

    # wet elements: np.nonzero order (ConvertedMesh.elem_ji, the Phase 1 contract)
    ej, ei = ej0.astype(np.int64), ei0.astype(np.int64)
    quad_raster = quads(ej, ei)
    n_wet = int(ej.size)
    # the ring: the 8-neighbourhood of the wet region, 1 <= j, 1 <= i, in np.unique (lexicographic (j, i)) order;
    # non-convex ring quads dropped
    pd_ = np.pad(wet, 1)
    dil = np.zeros_like(wet)
    for dj in range(3):
        for di in range(3):
            dil |= pd_[dj:dj + ny, di:di + nx]
    rj, ri = np.nonzero(dil & ~wet)
    keep = (rj >= 1) & (ri >= 1)
    rj, ri = np.unique(np.stack([rj[keep], ri[keep]], 1), axis=0).T
    rq = quads(rj, ri)
    bad = S.find_nonconvex_quads(rq, flat_lon, flat_lat)
    keep = np.ones(rq.shape[0], dtype=bool)
    keep[bad] = False
    rj, ri, rq = rj[keep], ri[keep], rq[keep]
    n_ring = int(rj.size)
    ej = np.concatenate([ej, rj])
    ei = np.concatenate([ei, ri])
    quad_raster = np.concatenate([quad_raster, rq], axis=0)
    referenced = np.unique(quad_raster)
    n_nodes = int(referenced.size)
    remap = np.full(ny * nx, -1, dtype=np.int64)
    remap[referenced] = np.arange(n_nodes, dtype=np.int64)
    corners = remap[quad_raster].astype(np.int32)

    nodes_lon = np.ascontiguousarray(flat_lon[referenced])
    nodes_lat = np.ascontiguousarray(flat_lat[referenced])
    elon = nodes_lon[corners]
    elat = nodes_lat[corners]
    ref = elon[:, [0]]
    elon_unw = ref + ((elon - ref + 180.0) % 360.0 - 180.0)
    elem_center_lon = ((elon_unw.mean(axis=1) + 180.0) % 360.0) - 180.0
    elem_center_lat = elat.mean(axis=1)
    bad = S.find_nonconvex_quads(corners, nodes_lon, nodes_lat)
    if bad.size:
        raise ValueError(f"build_step_mesh: {bad.size} non-convex or degenerate quad elements (first ids "
                         f"{bad[:10].tolist()}); convex quads are a mesh contract")
    n2e, n2e_count = S.build_node_to_elems(n_nodes, corners)
    hm = S.Mesh(nodes_lon=nodes_lon, nodes_lat=nodes_lat, elem_nodes=corners.copy(),
                elem_center_lon=np.ascontiguousarray(elem_center_lon),
                elem_center_lat=np.ascontiguousarray(elem_center_lat),
                node_to_elems=n2e, node_to_elems_count=n2e_count)
    S.build_search(hm)
    S.set_exact_nearest(hm, True)
    S.apply_grid_hash_cell_rule(hm, "occupancy")

    elem_ji = np.stack([ej, ei], axis=1).astype(np.int64)
    nl = np.asarray(mesh.nlev)[ej[:n_wet], ei[:n_wet]]
    nlev_e = np.r_[nl, np.zeros(n_ring)].astype(np.int32)
    nlev_raster = np.zeros((ny, nx), dtype=np.int32)
    nlev_raster[ej[:n_wet], ei[:n_wet]] = nl
    zw = np.ascontiguousarray(mesh.zw, dtype=np.float64)
    e3b = np.where(np.asarray(mesh.nlev) > 0, np.asarray(mesh.e3b, dtype=np.float64), 0.0)
    kbu, e3u = _partial_level(zw, np.asarray(mesh.e3u, dtype=np.float64))
    kbv, e3v = _partial_level(zw, np.asarray(mesh.e3v, dtype=np.float64))
    st = _Statics(
        hm, ny, nx, nlev_e, np.ascontiguousarray(nlev_raster.reshape(-1)),
        np.ascontiguousarray(mesh.e2u, dtype=np.float64).reshape(-1),
        np.ascontiguousarray(mesh.e1v, dtype=np.float64).reshape(-1),
        np.ascontiguousarray(mesh.area, dtype=np.float64).reshape(-1), zw,
        np.ascontiguousarray(e3b).reshape(-1), kbu, np.ascontiguousarray(e3u), kbv, np.ascontiguousarray(e3v),
        corners, np.ascontiguousarray(elem_ji))
    return StepMesh(converted=mesh, elem_ji=elem_ji, n_wet=n_wet, corner_lon=elon, corner_lat=elat, search=st)


# ------------------------------------------------------------------------------------------------ search helpers
def _search_elements(st: _Statics, lon: F64, lat: F64) -> tuple[I32, np.ndarray, I32]:
    """KELP ``find_nearest_nodes`` then ``find_containing_elements`` on contiguous float64 arrays: (elem, in_domain,
    nearest node), elem = -1 where not found."""
    nn = S.find_nearest_nodes(st.hash_mesh, lon, lat)
    e, ok = S.find_containing_elements(st.hash_mesh, lon, lat, nn)
    return e, ok, nn


def find_elements(mesh: StepMesh, lon: F64, lat: F64) -> I64:
    """Containing element of each point, (P,) int64 index into ``mesh.elem_ji``, -1 where the point lies in no
    element (KELP ``find_nearest_nodes`` then ``find_containing_elements``). Must return KELP's element for every
    point, including points exactly on an element edge or node (KELP's tie-break, v1.12 S9 / R-007, pinned by the
    edge-case fixture's ``elem0``) and points in dry-ring elements (found, index >= n_wet). lon, lat float64 (P,)
    degrees; never modified. A non-finite point is in no element (-1)."""
    lon_a, lat_a = np.asarray(lon), np.asarray(lat)
    if lon_a.dtype != np.float64 or lat_a.dtype != np.float64 or lon_a.ndim != 1 or lon_a.shape != lat_a.shape:
        raise ValueError("find_elements: lon and lat must be 1-D float64 arrays of equal shape")
    out = np.full(lon_a.shape, -1, dtype=np.int64)
    fin = np.isfinite(lon_a) & np.isfinite(lat_a)
    idx = np.flatnonzero(fin)
    if idx.size:
        e, ok, _ = _search_elements(mesh.search, np.ascontiguousarray(lon_a[idx]), np.ascontiguousarray(lat_a[idx]))
        out[idx] = np.where(ok, e, -1)
    return out


# ------------------------------------------------------------------------------------------------ KELP helpers
def _wrap_lon(lon):
    """kelp/core/geometry.py:wrap_lon."""
    return ((np.asarray(lon, dtype=np.float64) + 180.0) % 360.0) - 180.0


def _clamp_lat(lat):
    """kelp/core/geometry.py:clamp_lat."""
    return np.clip(np.asarray(lat, dtype=np.float64), -90.0, 90.0)


def _z0(lat):
    """integrators.py:_z0: metres per degree longitude, NumPy ``cos`` on the array (v1.24 K10)."""
    return np.maximum(np.cos(np.asarray(lat, dtype=np.float64) * S.DEG2RAD) * METERS_PER_DEG_LAT, 1.0)


def _cell_thickness(st: _Statics, e, ok, k):
    """nemo_cgrid.py:_cell_thickness (partial cells 'shrunk'): thickness (m) of level ``k`` (clipped to the valid
    range) in the element ``e`` (``ok``: found); returns ``(k, e3)``. The cell's own thickness is ``e3b`` at its bottom
    level, else the reference layer."""
    zw = st.zw
    c = np.where(ok, st.elem_ji[e, 0] * st.nx + st.elem_ji[e, 1], 0)
    nl, e3b = st.nlev_raster[c], st.e3b_f[c]
    k = np.clip(k, 0, len(zw) - 2)
    e3 = np.where((k == nl - 1), e3b, zw[k + 1] - zw[k])
    return k, e3


def _level_coord(st: _Statics, e, ok, z=None, s=None):
    """nemo_cgrid.py:_level_coord: metres <-> fractional level in the element ``e`` (``ok``: found): ``z -> s`` (given
    ``z``) or ``s -> z`` (given ``s``), measured with the thickness of ``_cell_thickness``."""
    zw = st.zw
    k = (np.searchsorted(zw, z, side="right") - 1 if s is None
         else np.floor(s).astype(int))
    k, e3 = _cell_thickness(st, e, ok, k)
    return k + (z - zw[k]) / e3 if s is None else zw[k] + (s - k) * e3


def _flat(a: F64) -> F64:
    return np.ascontiguousarray(a, dtype=np.float64).reshape(-1)


def _stage_vels(vel: RecordVelocity, vel_next: RecordVelocity | None, dt_to_next: float | None, dt: float,
                c_coeffs: tuple) -> list:
    """integrators.py:_make_stage_vels with ``LazyLerpField`` / ``_blend`` semantics: one ``(u, v, w)`` flat float64
    triple per stage. Steady (vel_next None): all stages ``vel``. Else stage alpha = c * dt / dt_to_next: ``vel`` if
    alpha < 1e-12, ``vel_next`` if alpha > 1 - 1e-12, else (1.0 - alpha) * a + alpha * b per element of u, v, w."""
    base = (_flat(vel.u), _flat(vel.v), _flat(vel.w))
    if vel_next is None:
        return [base] * len(c_coeffs)
    if dt_to_next is None:
        raise ValueError("vel_next and dt_to_next must be provided together")
    if dt_to_next <= 0.0:
        raise ValueError(f"dt_to_next must be > 0, got {dt_to_next}")
    if dt > dt_to_next + 1e-9:
        raise ValueError(f"step endpoint past next snapshot: dt={dt:.6f}s > dt_to_next={dt_to_next:.6f}s")
    nxt = (_flat(vel_next.u), _flat(vel_next.v), _flat(vel_next.w))
    out = []
    cache: dict = {}
    for c in c_coeffs:
        alpha = c * dt / dt_to_next
        if alpha < 1e-12:
            out.append(base)
        elif alpha > 1.0 - 1e-12:
            out.append(nxt)
        else:
            if alpha not in cache:        # equal alpha -> equal blend, element for element
                cache[alpha] = tuple((1.0 - alpha) * a + alpha * b for a, b in zip(base, nxt))
            out.append(cache[alpha])
    return out


def _interp(st: _Statics, lon, lat, s, mask, sv, nn, time_dir, elems):
    """interpolate.py:interp_nemo_cgrid3d: U, V, ds/dt, ok for the ``mask`` points."""
    P = lon.shape[0]
    U = np.zeros(P)
    V = np.zeros(P)
    W = np.zeros(P)
    ok = np.zeros(P, dtype=bool)
    el = np.full(P, -1, dtype=np.int32) if elems is None else np.asarray(elems, dtype=np.int32)
    _loop_interp_nemo_cgrid(P, mask, lon, lat, np.asarray(s, dtype=np.float64), nn, el, time_dir, *st.kernel_args(),
                            sv[0], sv[1], sv[2], U, V, W, ok)
    return U, V, W, ok


# ------------------------------------------------------------------------------------------------ the step
def _check_inputs(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next, dt, time_dir):
    for name, a, dtype in (("lon", lon, np.float64), ("lat", lat, np.float64), ("z", z, np.float64),
                           ("kelp_status", kelp_status, np.int8), ("failure_reason", failure_reason, np.int8),
                           ("elem", elem, np.int32)):
        if not isinstance(a, np.ndarray) or a.dtype != dtype or a.ndim != 1 or a.shape != lon.shape:
            raise ValueError(f"kelp_rk4_step: {name} must be a 1-D {np.dtype(dtype).name} array of shape "
                             f"{getattr(lon, 'shape', None)}, got "
                             f"{getattr(a, 'dtype', type(a))} {getattr(a, 'shape', None)}")
    if not isinstance(mesh, StepMesh):
        raise ValueError("kelp_rk4_step: mesh must be a StepMesh (build_step_mesh)")
    st = mesh.search
    K = len(st.zw) - 1
    shapes = {"u": (K, st.ny, st.nx), "v": (K, st.ny, st.nx), "w": (K + 1, st.ny, st.nx)}
    for label, rv in (("vel", vel), ("vel_next", vel_next)):
        if rv is None:
            if label == "vel":
                raise ValueError("kelp_rk4_step: vel must be a RecordVelocity")
            continue
        for comp, shape in shapes.items():
            a = getattr(rv, comp, None)
            if not isinstance(a, np.ndarray) or a.dtype != np.float64 or a.shape != shape:
                raise ValueError(f"kelp_rk4_step: {label}.{comp} must be a float64 array of shape {shape}, got "
                                 f"{getattr(a, 'dtype', type(a))} {getattr(a, 'shape', None)}")
    try:
        dt_f = float(dt)
    except (TypeError, ValueError):
        raise ValueError(f"kelp_rk4_step: dt must be a number, got {dt!r}") from None
    if not (np.isfinite(dt_f) and dt_f > 0.0 and dt_f == np.floor(dt_f)):
        raise ValueError(f"kelp_rk4_step: dt must be a positive integer number of seconds (v1.16 T3), got {dt!r}")
    if float(time_dir) not in (1.0, -1.0):
        raise ValueError(f"kelp_rk4_step: time_dir must be +1.0 or -1.0, got {time_dir!r}")
    return st, dt_f, float(time_dir)


def kelp_rk4_step(lon: F64, lat: F64, z: F64, kelp_status: I8, failure_reason: I8, elem: I32,
                  mesh: StepMesh, vel: RecordVelocity, vel_next: RecordVelocity | None, dt_to_next: float,
                  dt: float, time_dir: float) -> tuple[F64, F64, F64]:
    """One RK4 step of KELP's exact 3-D C-grid path (``nemo_cgrid3d_step`` with scheme "rk4", nemo_cgrid.py:401-491),
    IN PLACE on the SoA arrays (MERGE_SPEC v1.24 K5; v1.13: data never moves between slots).

    Arrays (P,) for P slots: lon, lat, z float64 (degrees, degrees, m positive down); kelp_status, failure_reason
    int8; elem int32 (containing-element hint, -1 unknown; a HINT only: not read, not written, v1.13 ST7; only R31 slots get -1).
    Particles evaluated: exactly those with kelp_status == ALIVE (KELP ``alive_mask``); every other slot is left bit
    for bit unchanged, including its codes (v1.12 S4, S10).
    vel / vel_next / dt_to_next: KELP's ``vel``, ``kwargs['vel_next']``, ``kwargs['dt_to_next']`` for this step
    (vel_next None = steady, as KELP; dt_to_next is then ignored); stage velocities with KELP's
    ``_make_stage_vels`` weights, same float64 expression order (v1.16 T2). The step does not blend ``vel`` itself; it
    only applies the stage blends.
    dt: step length, s, positive, an integer value (v1.16 T3); time_dir: +1.0 forward, -1.0 backward.

    Operation order (KELP, v1.17 M5): z -> s0 in the start cell; stage n = 0..3 at (wrap_lon(lon + a_n k_lon),
    clamp_lat(lat + a_n k_lat), s0 + a_n k_s) with a = (0, 0.5, 0.5, 1); k = (dt U / (METERS_PER_DEG_LAT
    cos(lat_n DEG2RAD)), dt V / METERS_PER_DEG_LAT, dt ds/dt); d = b1 k1 + b2 k2 + b3 k3 + b4 k4 left to right,
    b = (1/6, 1/3, 1/3, 1/6); s = max(s0 + d_s, 0) (surface clamp only, v1.3 V5); end-cell search; s -> z in the end
    cell; z unchanged bit for bit when s == s0.
    Non-finite start (v1.35 R31): an ALIVE slot whose lon, lat or z is not finite is taken out before any search and
    ends OUTSIDE 3 / INTERPOLATION_FAILED 1, lon, lat, z unchanged bit for bit, elem -1, diagnostics 0.0; no exception.
    Outcomes (v1.12): a stage point in no element -> OUTSIDE 3 / INTERPOLATION_FAILED 1, position reverted bit for
    bit; all stages inside but end point in no element -> OUTSIDE 3 / OUT_OF_BOUNDS 2, reverted. Never writes
    BEACHED 2, SURFACE_HIT 3, BOTTOM_HIT 4. As KELP (``_update_failure_reason``) the reason of a particle that fails
    in this step is written unconditionally.

    Returns (u, v, w) (P,) float64: KELP's diagnostics (first-stage u, v in m/s; w = dz/dt in m/s in the start cell),
    0.0 at slots not evaluated. Raises ValueError on a dtype or shape mismatch (float64 positions, int8 codes, int32
    elem, float64 velocities; no cast) and if dt is not a positive integer value.

    Tracer room (v1.31 TR1, TR4): the end element and the local coordinates are recomputable from (lon, lat, z) with
    ``find_elements`` and ``_level_coord``; this signature is not extended."""
    st, dt, time_dir = _check_inputs(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next,
                                     dt, time_dir)
    P = lon.shape[0]
    u_out = np.zeros(P)
    v_out = np.zeros(P)
    w_out = np.zeros(P)
    alive = np.flatnonzero(kelp_status == _ALIVE)
    # R31 (v1.35, OPEN-31): an ALIVE slot with a non-finite lon, lat or z is taken out of the evaluation before any
    # search (no nearest-node query, no grid-hash cell, no stage); it ends OUTSIDE / INTERPOLATION_FAILED (its start
    # point is in no element, S2) with lon, lat, z unchanged bit for bit, elem -1, diagnostics 0.0, and the call does
    # not raise. Marked first: the finite slots below never see it, so their results equal those of the call with the
    # non-finite slots NOT_RELEASED.
    finite = np.isfinite(lon[alive]) & np.isfinite(lat[alive]) & np.isfinite(z[alive])
    if not finite.all():
        bad = alive[~finite]
        kelp_status[bad] = _OUTSIDE
        failure_reason[bad] = _INTERPOLATION_FAILED
        elem[bad] = -1
        idx = alive[finite]
    else:
        idx = alive
    if idx.size == 0:
        return u_out, v_out, w_out
    # the alive particles, compact and contiguous; every operation below is elementwise (or per-particle in the Numba
    # kernels), so a particle's result does not depend on the others
    lon0 = np.ascontiguousarray(lon[idx])
    lat0 = np.ascontiguousarray(lat[idx])
    z0 = np.ascontiguousarray(z[idx])
    n = idx.size
    a, b = _A, _B
    stages = _stage_vels(vel, vel_next, dt_to_next, dt, a)
    ok = np.ones(n, dtype=bool)
    nn0 = S.find_nearest_nodes(st.hash_mesh, lon0, lat0)         # fresh, as KELP
    e0, ok0 = S.find_containing_elements(st.hash_mesh, lon0, lat0, nn0)   # start cell: s0 and stage 1
    s0 = _level_coord(st, e0, ok0, z=z0)
    ks, first = [], None
    for m, sv in enumerate(stages):
        if m:
            lon_s = _wrap_lon(lon0 + a[m] * ks[-1][0])
            lat_s = _clamp_lat(lat0 + a[m] * ks[-1][1])
            s = s0 + a[m] * ks[-1][2]
        else:
            lon_s, lat_s, s = lon0, lat0, s0
        U, V, W, ok_n = _interp(
            st, lon_s, lat_s, s, ok, sv, nn0 if m == 0 else S.find_nearest_nodes(st.hash_mesh, lon_s, lat_s),
            time_dir, np.where(ok0, e0, -1) if m == 0 else None)
        if m == 0:
            first = (U, V, W)
        ok = ok & ok_n
        ks.append((dt * U / _z0(lat_s), dt * V / METERS_PER_DEG_LAT, dt * W))
    d = [sum(bn * k[c] for bn, k in zip(b, ks)) for c in range(3)]
    lon_n = np.where(ok, _wrap_lon(lon0 + d[0]), lon0)
    lat_n = np.where(ok, _clamp_lat(lat0 + d[1]), lat0)
    s = np.where(ok, np.maximum(s0 + d[2], 0.0), s0)
    nn = S.find_nearest_nodes(st.hash_mesh, lon_n, lat_n)
    e1, in_dom = S.find_containing_elements(st.hash_mesh, lon_n, lat_n, nn)      # end cell: domain check and s -> z
    interp_failed = ~ok
    domain_failed = ok & ~in_dom
    failed = interp_failed | domain_failed
    lon_n, lat_n, s = (np.where(failed, o, n_) for o, n_ in ((lon0, lon_n), (lat0, lat_n), (s0, s)))
    # unchanged s keeps z (a particle at rest, or on land, is not re-measured)
    z_n = np.where(s == s0, z0, _level_coord(st, np.where(failed, e0, e1), np.where(failed, ok0, in_dom), s=s))
    # vel_w in m/s: the first stage's ds/dt times the start cell's thickness
    _, e3 = _cell_thickness(st, e0, ok0, np.floor(s0).astype(int))
    w_ms = first[2] * e3
    reason = failure_reason[idx].copy()
    reason[interp_failed] = _INTERPOLATION_FAILED
    reason[domain_failed] = _OUT_OF_BOUNDS
    status = kelp_status[idx].copy()
    status[failed] = _OUTSIDE
    lon[idx] = lon_n
    lat[idx] = lat_n
    z[idx] = z_n
    kelp_status[idx] = status
    failure_reason[idx] = reason
    u_out[idx] = first[0]
    v_out[idx] = first[1]
    w_out[idx] = w_ms
    return u_out, v_out, w_out
