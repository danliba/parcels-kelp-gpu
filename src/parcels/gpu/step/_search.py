# Portions of this module are copied from KELP (CliDyn/kelp), file kelp/core/mesh.py (the grid-hash nearest-node
# search, the cell-size occupancy rule, the element containment test and the node-to-element table), as installed in
# the oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, and from
# kelp/core/geometry.py (constants). KELP's licence follows.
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
"""Element search of the KELP C-grid step (contract v1, MERGE_SPEC v1.24 K4, v1.12 S9): nearest node and containing
element, bit for bit KELP's (exact-nearest anchor guard on, occupancy grid-hash cell rule), Numba ``@njit`` CPU.

The numerics below are copied verbatim from KELP's ``kelp/core/mesh.py`` (see the licence header); only ``Mesh`` is a
trimmed container of the attributes they read, and the KD-tree / elem-walk / hash-density parts are left out. Math
mode (MERGE_SPEC v1.17 M1-M5, K10): no ``fastmath`` anywhere, no FMA contraction (Numba CPU without fastmath does not
contract), IEEE float64 division and sqrt, each ``cos`` / ``sin`` evaluated by the same implementation as in KELP (the
Numba kernels call libm through LLVM intrinsics, as KELP's do). This module never imports ``kelp``.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree

HAS_NUMBA = True

# ------------------------------------------------------------------------------------------------ constants
# kelp/core/geometry.py (METERS_PER_DEG_LAT is in _cgrid.py)
R_EARTH_STANDARD = 6_371_000.0   # standard mean Earth radius
DEG2RAD = np.pi / 180.0
RAD2DEG = 180.0 / np.pi


def delta_lon(lon: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """Dateline-safe longitude difference lon - ref in [-180, 180) (kelp/core/geometry.py)."""
    d = np.asarray(lon, dtype=np.float64) - np.asarray(ref, dtype=np.float64)
    return ((d + 180.0) % 360.0) - 180.0


@dataclass
class Mesh:
    """Trimmed copy of KELP's ``Mesh`` container: the attributes the copied search functions read or write.

    nodes_lon, nodes_lat (N,) float64 degrees; elem_nodes (E, 4) int32 (corner node ids SW, SE, NE, NW); elem_center_lon,
    elem_center_lat (E,); node_to_elems (N, max_conn) int32, node_to_elems_count (N,) int32; metadata dict
    (``exact_nearest`` flag, ``grid_hash_cell`` pin, ``grid_hash_cell_rule``); the ``_gh_*`` fields are filled by
    ``build_grid_hash``.
    """
    nodes_lon: np.ndarray
    nodes_lat: np.ndarray
    elem_nodes: np.ndarray
    elem_center_lon: np.ndarray
    elem_center_lat: np.ndarray
    node_to_elems: np.ndarray
    node_to_elems_count: np.ndarray
    metadata: Dict[str, Any] = field(default_factory=dict)
    _node_tree: Optional[cKDTree] = field(default=None, repr=False)
    _tree_cartesian: bool = field(default=False, repr=False)
    _kdtree_leaf_size: int = field(default=64, repr=False)
    _gh_offsets: Optional[np.ndarray] = field(default=None, repr=False)
    _gh_node_ids: Optional[np.ndarray] = field(default=None, repr=False)
    _gh_cell_size: float = field(default=0.0, repr=False)
    _gh_lon_min: float = field(default=0.0, repr=False)
    _gh_lat_min: float = field(default=0.0, repr=False)
    _gh_nx: int = field(default=0, repr=False)
    _gh_ny: int = field(default=0, repr=False)
    _gh_wrap_lon: bool = field(default=False, repr=False)
    _gh_far_rows: int = field(default=16, repr=False)
    _gh_max_edge_deg: Optional[float] = field(default=None, repr=False)
    _node_xyz: Optional[np.ndarray] = field(default=None, repr=False)
    _gh_report: Optional[dict] = field(default=None, repr=False)
    _gh_dense_elems: Optional[bool] = field(default=None, repr=False)

    @property
    def n_nodes(self) -> int:
        return self.nodes_lon.shape[0]

    @property
    def n_elements(self) -> int:
        return self.elem_nodes.shape[0]


# ------------------------------------------------------------------------------------------------ copied from KELP
# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_AREA_TOL = 1e-10       # tolerance for degenerate triangles


_BARY_EPS = -1e-6       # negative tolerance for barycentric containment


# Hard-coded switch: False = legacy 2D (lon,lat), True = 3D Cartesian.
# 3D Cartesian eliminates dateline discontinuity.  Set to False for
# comparison with Fortran reference output (validated at < 0.6 mm).
_USE_CARTESIAN_TREE = True


def _lonlat_to_xyz(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Convert lon/lat (degrees) to unit-sphere Cartesian (x, y, z).

    Returns array of shape (N, 3).
    """
    lon_r = np.asarray(lon, dtype=np.float64) * DEG2RAD
    lat_r = np.asarray(lat, dtype=np.float64) * DEG2RAD
    cos_lat = np.cos(lat_r)
    return np.column_stack((
        cos_lat * np.cos(lon_r),
        cos_lat * np.sin(lon_r),
        np.sin(lat_r),
    ))


def build_search(mesh: Mesh, leaf_size: int = 64) -> None:
    """Build spatial search structures for nearest-node queries.

    Builds the grid hash (Numba-compatible, preferred).  The KD-tree
    (scipy) is built lazily on first fallback access only — this saves
    2-3 seconds on large meshes (11M+ nodes).

    Parameters
    ----------
    mesh : Mesh
        The mesh to build search structures for.
    leaf_size : int
        KD-tree leaf size (stored for lazy construction).
    """
    mesh._kdtree_leaf_size = leaf_size

    # Build grid hash (fast, Numba-compatible)
    build_grid_hash(mesh)


def _ensure_kdtree(mesh: Mesh) -> None:
    """Build KD-tree lazily on first access (fallback for non-Numba path)."""
    if mesh._node_tree is not None:
        return
    leaf_size = getattr(mesh, "_kdtree_leaf_size", 64)
    if _USE_CARTESIAN_TREE:
        pts = _lonlat_to_xyz(mesh.nodes_lon, mesh.nodes_lat)
        mesh._tree_cartesian = True
    else:
        pts = np.column_stack((mesh.nodes_lon, mesh.nodes_lat))
        mesh._tree_cartesian = False
    mesh._node_tree = cKDTree(pts, leafsize=leaf_size)


def set_grid_hash_cell(mesh: Mesh, cell_size: float) -> None:
    """Pin an explicit grid-hash cell size on ``mesh`` and rebuild the hash.

    The size is stored in ``mesh.metadata["grid_hash_cell"]``, which
    :func:`build_grid_hash` honours whenever it is called without an
    explicit ``cell_size`` — so a later :func:`build_search` by any other
    code (e.g. ``particles_gen._filter_to_mesh``) keeps the pinned cell
    instead of silently reverting to the auto size.

    Parameters
    ----------
    mesh : Mesh
        Mesh to pin the cell size on (rebuilt in place).
    cell_size : float
        Grid cell size in degrees; must lie in (0, 45).
    """
    if isinstance(cell_size, (bool, np.bool_)):
        raise ValueError(f"grid-hash cell_size must be a number, got {cell_size!r}")
    cs = float(cell_size)
    # build_grid_hash refuses a pinned cell outside (0, 45) on every later
    # rebuild; refuse it here, before the pin is stored.
    if not np.isfinite(cs) or not 0.0 < cs < 45.0:
        raise ValueError(
            "grid-hash cell_size must be a finite value in (0, 45) degrees, "
            f"got {cell_size!r}"
        )
    mesh.metadata["grid_hash_cell"] = cs
    mesh.metadata["grid_hash_cell_rule"] = "explicit"   # apply_grid_hash_cell_rule re-labels its own pin
    mesh.metadata.pop("grid_hash_cell_mode", None)
    build_grid_hash(mesh, cell_size=cs)


def set_exact_nearest(mesh: Mesh, flag: bool) -> None:
    """Switch the exact nearest-node anchor guard on/off for ``mesh``.

    Stored in ``mesh.metadata["exact_nearest"]`` (survives hash rebuilds).
    When on, every nearest-node query — the batch path and every fused
    kernel's evaluation site — accepts its 3x3 hash-window hit only when
    the certificate PROVES it is the true nearest (:func:`_anchor_provable`)
    and otherwise runs the in-kernel exact search
    (:func:`_grid_hash_nearest_exact`) — in the batch path and inside every
    fused kernel alike, so no stage anchor is left for a heal round.
    Off keeps the historical behaviour byte for byte.
    """
    mesh.metadata["exact_nearest"] = bool(flag)


#: Nodes in the fullest single hash cell above which the auto cell size is
#: reported as pathological (the in-kernel nearest search scans a 3×3
#: window, so the per-query cost is ~9× the occupancy).  Quasi-uniform
#: meshes sit at a handful of nodes per cell; only meshes whose
#: resolution spans orders of magnitude reach thousands.
GRID_HASH_WARN_OCCUPANCY = 2000


#: Target occupancy used when suggesting a cell size in that warning.
_GRID_HASH_TARGET_OCCUPANCY = 200


#: mesh.grid_hash_cell_rule values
GRID_HASH_CELL_RULES = ("occupancy", "legacy")


#: scan-cost proxy weights (node distance evaluations = 1): a cell visit of
#: the widening (offsets read + loop), and one certificate evaluation
#: (`_anchor_provable_rect` + `_cap_extents`: arcsin/arccos/sin/cos) per
#: growth iteration.  Calibrated 2026-09-22 against the measured exact batch
#: search on CORE2 (200k seeds: the proxy's argmin must land on the measured
#: optimum 0.49-0.69 deg, not one ladder step below it) and on the 80-88 N
#: structured mesh of benchmarks/exact_nearest_cost.py (every anchor widens
#: there and the cost grows with 1/cell: the iteration term is what makes
#: the smaller cell lose, as it does in the measurement).
_GH_COST_CELL = 1.0


_GH_COST_CERT = 20.0


@njit(cache=True)
def _gh_rect_sum(cum, nx, ny, wrap_lon, ci, cj, rx, ry):
    """Nodes in the cell rectangle ``ci-rx..ci+rx`` x ``cj-ry..cj+ry`` from
    the 2-D prefix sum ``cum`` ((ny+1, nx+1), ``cum[j, i]`` = nodes in rows
    < j, columns < i); rows clipped to the grid, columns wrapped on a cyclic
    grid (one or two slices) and clipped otherwise."""
    j0 = cj - ry
    if j0 < 0:
        j0 = 0
    j1 = cj + ry + 1
    if j1 > ny:
        j1 = ny
    if wrap_lon and 2 * rx + 1 >= nx:
        return cum[j1, nx] - cum[j0, nx]
    i0 = ci - rx
    i1 = ci + rx + 1
    if wrap_lon:
        if i0 < 0:
            return ((cum[j1, i1] - cum[j0, i1]) + (cum[j1, nx] - cum[j0, nx])
                    - (cum[j1, i0 + nx] - cum[j0, i0 + nx]))
        if i1 > nx:
            return ((cum[j1, nx] - cum[j0, nx]) - (cum[j1, i0] - cum[j0, i0])
                    + (cum[j1, i1 - nx] - cum[j0, i1 - nx]))
    else:
        if i0 < 0:
            i0 = 0
        if i1 > nx:
            i1 = nx
    return (cum[j1, i1] - cum[j0, i1]) - (cum[j1, i0] - cum[j0, i0])


@njit(parallel=True, cache=True)
def _gh_sample_stats(lons, lats, nn, nodes_lon, nodes_lat, cum, cell_size,
                     lon_min, lat_min, nx, ny, wrap_lon, occ_out, cost_out, unprov_out,
                     approx_out):
    """Per sampled query at a candidate cell: the 3x3 window occupancy, the
    exact search's scan-cost proxy and the widening flag.

    ``unprov_out`` is the exact search's OWN verdict on the 3x3 window
    (:func:`_anchor_provable_rect` with ``rx = ry = 1``, the certificate the
    search runs on its first hit; a window that is empty or does not hold
    the true nearest node widens as well) — not the uniform-coverage bound
    ``theta <= cell``, which over-counts the seam cell of a wrap grid and
    the clipped edge rows (review 2026-09-22: 7.4 % vs 3.8 % real on CORE2).

    The proxy counts what the exact search touches: node distance
    evaluations plus cell visits.  A provable 3x3 hit costs its occupancy
    plus the 9 window cells.  Otherwise the search grows to the rectangle
    the certificate needs (half-widths ``rx = ceil(ext / cell)``, ``ry =
    ceil(theta / cell)``, every column when the cap reaches the pole; the
    growth from an empty window ends inside the same rectangle): its node
    count, plus the cells the growth visits — each new column pair is
    scanned cell by cell over the current rows (``rx * (2 ry + 1)``), each
    new row as a slice (``2 ry``); a full-width row costs its slice only.
    Counting the cells is what keeps a cell far below the node spacing from
    looking free (its rectangle holds few nodes but hundreds of cells).

    ``approx_out``: the TRUE nearest node lies outside the 3x3 window — the
    plain 3x3 scan (guard off) would anchor on another node.  Provability is
    only a sufficient condition for a correct 3x3 hit; this is the actual
    condition, the one the guard-off mode must bound."""
    for i in prange(lons.shape[0]):
        ci, cj = _gh_cell_of(lons[i], lats[i], cell_size, lon_min, lat_min, nx, ny, wrap_lon)
        occ = _gh_rect_sum(cum, nx, ny, wrap_lon, ci, cj, 1, 1)
        occ_out[i] = occ
        cin, cjn = _gh_cell_of(nodes_lon[nn[i]], nodes_lat[nn[i]], cell_size, lon_min, lat_min,
                               nx, ny, wrap_lon)
        di = cin - ci
        if di < 0:
            di = -di
        if wrap_lon and nx - di < di:
            di = nx - di
        dj = cjn - cj
        if dj < 0:
            dj = -dj
        approx_out[i] = 1 if (di > 1 or dj > 1) else 0
        theta, ext = _cap_extents(lons[i], lats[i], nodes_lon[nn[i]], nodes_lat[nn[i]])
        provable = occ > 0 and approx_out[i] == 0
        if provable:
            provable = _anchor_provable_rect(
                lons[i], lats[i], nn[i], 1, 1, cell_size, lon_min, lat_min, nx, ny,
                wrap_lon, nodes_lon, nodes_lat) == 0
        if provable:
            # one certificate evaluation, the 3x3 window
            cost_out[i] = occ + 9.0 * _GH_COST_CELL + _GH_COST_CERT
            unprov_out[i] = 0
        else:
            ry = int(np.ceil(theta / cell_size))
            if ry < 1:
                ry = 1
            if ry > ny:
                ry = ny
            if ext >= 1.0e29:
                rx = nx
            else:
                rx = int(np.ceil(ext / cell_size))
                if rx < 1:
                    rx = 1
            if rx * 2 + 1 >= nx:
                rx = nx
                cells = 9 + 2 * ry
                iters = ry
            else:
                cells = 9 + rx * (2 * ry + 1) + 2 * ry
                iters = rx if rx > ry else ry
            # the growth re-certifies once per iteration (rows and columns
            # grow together, so ~max(rx, ry) iterations), plus the first check
            cost_out[i] = (_gh_rect_sum(cum, nx, ny, wrap_lon, ci, cj, rx, ry)
                           + cells * _GH_COST_CELL + (iters + 1) * _GH_COST_CERT)
            unprov_out[i] = 1


def choose_grid_hash_cell(mesh: Mesh, *, exact: Optional[bool] = None,
                          sample: int = 200_000, seed: int = 0, min_median: int = 8,
                          approx_tol: float = 0.005, max_far_rows: int = 64,
                          steps: int = 12, min_gain: float = 2.75,
                          max_unprovable: float = 0.20, max_hash_mb: float = 128.0):
    """Measure a ladder of candidate cells on sampled element centres and pick
    one (docs/localization.md §3).

    ``exact`` (default: the mesh's ``exact_nearest`` flag) selects the mode:
    True -> the candidate with the smallest mean scan cost (an empty window
    only costs the widening, the anchor stays exact); False -> the smallest
    candidate with no empty window, median occupancy >= ``min_median`` and
    an approximate-anchor share (the true nearest node outside the 3x3
    window) <= the legacy cell's + ``approx_tol`` (in that mode the fused
    kernels take the 3x3 best: an empty or a too-small window makes the
    anchor approximate).  Candidates: the current cell divided by sqrt(2)^k, k = 0..steps,
    while ``_gh_far_rows_for`` <= ``max_far_rows`` and the grid fits
    ``_GRID_HASH_MAX_CELLS``.  In exact mode the choice leaves the legacy
    cell only when the proxy predicts at least ``min_gain`` (2.75×, the
    mid-gap between the two calibrated classes of 2026-09-22): on
    quasi-uniform meshes the proxy predicts 2.0–2.2× (HEALPix CORE2 twins
    2.03–2.06, CORE2 2.16), which buys ~1.6× on the search in isolation and
    nothing measurable on the step of a global release, while at high
    latitude the added widening measurably costs (HEALPix 80–88 °N +24 %,
    land-cap seeds ×3.5); structure-resolving meshes predict ≥ 3.6× (the
    North Sea mesh 3.6, the 11.5 M-node global mesh 4.9, the estuary ≫)
    and measure 1.6–3× on the search.  The proxy's own error is up to ~2×
    across meshes and hardware, so only a large predicted gain is trusted;
    a release confined to a refined region (CORE2 Arctic: −28 % per step at
    0.5°) still wants the explicit cell.  Exact mode also stays inside
    the regime the proxy was validated in: a candidate is eligible only
    while at most ``max_unprovable`` of the sampled anchors need a widened
    search (the proxy's certificate/rectangle terms dominate beyond that
    and their weights are hardware-dependent — on the 11.5 M-node global
    mesh the proxy predicted 5.9× where 1.4–3.1× was measured and the
    argmin was the cap-limited last candidate, review 2026-09-22) and while
    the hash offsets stay within ``max_hash_mb`` per process (4 bytes per
    cell: 128 MB = 32 M cells; that mesh's argmin needed 185 MB).  The
    legacy cell is always eligible.  Returns ``(cell, report)``; the
    hash cell is not changed (the hash is built if missing and the longest
    element edge cached).  Deterministic (fixed sample seed and ladder).
    Without Numba the chooser keeps the reader's cell: the exact batch
    search and the per-candidate statistics are compiled kernels, and
    their Python fallbacks would take minutes before the first step.
    """
    if mesh._gh_offsets is None:
        build_grid_hash(mesh)
    if exact is None:
        exact = bool((mesh.metadata or {}).get("exact_nearest", False))
    legacy = float(mesh._gh_cell_size)
    mode = "exact" if exact else "approx"

    def _keep(reason, sample_n=0):
        return legacy, {"rule": "occupancy", "mode": mode, "legacy": legacy,
                        "chosen": legacy, "candidates": [], "sample": int(sample_n),
                        "reason": reason}

    if not HAS_NUMBA:
        return _keep("numba unavailable: the reader's automatic cell")
    E = mesh.n_elements
    if E == 0:                                    # nothing to sample: keep the reader's cell
        return _keep("no elements to sample: the reader's automatic cell")
    if E > sample:
        pick = np.sort(np.random.default_rng(seed).choice(E, sample, replace=False))
    else:
        pick = np.arange(E)
    qlon = np.ascontiguousarray(mesh.elem_center_lon[pick], dtype=np.float64)
    qlat = np.ascontiguousarray(mesh.elem_center_lat[pick], dtype=np.float64)
    finite = np.isfinite(qlon) & np.isfinite(qlat)      # a fill-valued centre is no sample
    if not finite.all():
        qlon, qlat = qlon[finite], qlat[finite]
    if qlon.size == 0:
        return _keep("no finite element centre to sample: the reader's automatic cell")
    # the exact nearest node of every sample, whatever the guard flag says
    nn = np.empty(qlon.size, dtype=np.int32)
    _grid_hash_nearest_batch(
        qlon.size, qlon, qlat, mesh._gh_offsets, mesh._gh_node_ids,
        mesh._gh_cell_size, mesh._gh_lon_min, mesh._gh_lat_min, mesh._gh_nx,
        mesh._gh_ny, mesh._gh_wrap_lon, mesh.nodes_lon, mesh.nodes_lat,
        _require_node_xyz(mesh), nn, True, int(mesh._gh_far_rows))
    found = nn >= 0                                       # -1 only on an empty grid
    if not found.all():
        qlon, qlat, nn = qlon[found], qlat[found], nn[found]
    if qlon.size == 0:
        return _keep("no sample has a nearest node: the reader's automatic cell")
    lon_b, wrap = _gh_lon_branch(mesh.nodes_lon)
    lat = mesh.nodes_lat
    nodes_lon = np.ascontiguousarray(mesh.nodes_lon, dtype=np.float64)
    nodes_lat = np.ascontiguousarray(mesh.nodes_lat, dtype=np.float64)
    rows = []
    occ = np.empty(qlon.size, dtype=np.int64)
    cost = np.empty(qlon.size, dtype=np.float64)
    unprov = np.empty(qlon.size, dtype=np.int8)
    approx = np.empty(qlon.size, dtype=np.int8)
    for k in range(steps + 1):
        cell = legacy / (np.sqrt(2.0) ** k)
        far_rows = _gh_far_rows_for(mesh, cell)
        if far_rows > max_far_rows and k > 0:      # the legacy cell is always evaluated
            break
        lon_min, lat_min, nx, ny = _gh_grid_geometry(lon_b, lat, cell, wrap)
        if nx * ny > _GRID_HASH_MAX_CELLS and k > 0:   # the legacy grid always fits
            break
        idx = _gh_cell_index(lon_b, lat, cell, lon_min, lat_min, nx, ny, wrap)
        counts = np.bincount(idx, minlength=nx * ny).reshape(ny, nx)
        del idx
        # the prefix sum in place (no axis-0 temporary), int32 when the node
        # count allows: the transient per candidate is then counts (int64)
        # + cum (int32) instead of three full-grid int64 arrays (~1.2 GB at
        # the 50 M-cell cap — review 2026-09-22, 11.5 M-node global mesh)
        cdt = np.int32 if lat.size < 2 ** 31 - 1 else np.int64
        cum = np.zeros((ny + 1, nx + 1), dtype=cdt)
        np.cumsum(counts, axis=0, dtype=cdt, out=cum[1:, 1:])
        del counts
        np.cumsum(cum[1:, 1:], axis=1, dtype=cdt, out=cum[1:, 1:])
        _gh_sample_stats(qlon, qlat, nn, nodes_lon, nodes_lat, cum, float(cell),
                         float(lon_min), float(lat_min), int(nx), int(ny), bool(wrap),
                         occ, cost, unprov, approx)
        del cum
        unprov_share = float(np.mean(unprov))
        rows.append({"cell": float(cell), "far_rows": int(far_rows), "n_cells": int(nx * ny),
                     "hash_mb": float(4.0 * (nx * ny + 1) / 1e6),
                     "median": float(np.median(occ)), "p95": float(np.percentile(occ, 95)),
                     "empty": float(np.mean(occ == 0)), "unprovable": unprov_share,
                     "approx": float(np.mean(approx)), "mean_cost": float(np.mean(cost)),
                     "eligible": bool(k == 0 or (unprov_share <= max_unprovable
                                                 and 4.0 * (nx * ny + 1) / 1e6 <= max_hash_mb))})
    base = rows[0]
    if exact:
        eligible = [r for r in rows if r["eligible"]]
        best = min(eligible, key=lambda r: (r["mean_cost"], -r["cell"]))
        gain = base["mean_cost"] / best["mean_cost"] if best["mean_cost"] > 0 else 1.0
        if best is not base and gain < min_gain:
            reason = (f"keep the legacy cell: the cheapest eligible candidate {best['cell']:.4g} "
                      f"deg predicts only {gain:.2f}x (< {min_gain:g}x) on the scan cost "
                      f"({best['mean_cost']:.1f} vs {base['mean_cost']:.1f} nodes/query)")
            best = base
        else:
            reason = (f"smallest mean scan cost {best['mean_cost']:.1f} nodes/query "
                      f"(legacy {base['mean_cost']:.1f}, {gain:.2f}x) among the candidates "
                      f"with widening <= {100 * max_unprovable:.0f} % and hash <= "
                      f"{max_hash_mb:g} MB")
    else:
        ok = [r for r in rows if r["empty"] == 0.0 and r["median"] >= min_median
              and r["approx"] <= base["approx"] + approx_tol
              and (r is base or r["hash_mb"] <= max_hash_mb)]
        best = min(ok, key=lambda r: r["cell"]) if ok else base
        reason = (f"smallest cell with no empty window, median >= {min_median} and no added "
                  f"approximate anchor" if ok else
                  "no smaller cell keeps every window non-empty without approximate anchors")
    report = {"rule": "occupancy", "mode": mode, "legacy": legacy,
              "chosen": float(best["cell"]), "reason": reason, "candidates": rows,
              "sample": int(qlon.size)}
    return float(best["cell"]), report


def apply_grid_hash_cell_rule(mesh: Mesh, rule: str = "occupancy", **chooser_kwargs) -> dict:
    """Apply ``mesh.grid_hash_cell_rule`` and return the report (also kept
    as ``mesh._gh_report``).

    ``legacy`` keeps the reader's automatic cell (stamped, no pin);
    ``occupancy`` runs :func:`choose_grid_hash_cell` in the mode of the
    mesh's ``exact_nearest`` flag (or ``exact=``) and pins a different
    choice through :func:`set_grid_hash_cell`, so every later rebuild
    keeps it.  Stamps ``metadata["grid_hash_cell_rule"]`` (``occupancy`` /
    ``legacy`` / ``explicit``) and, for ``occupancy``, ``grid_hash_cell_mode``
    (``exact`` / ``approx``).  On a reused mesh object:

    - an EXPLICIT pin (:func:`set_grid_hash_cell`, ``grid_hash_cell_size``)
      is never overridden — reported as ``explicit``;
    - the same rule in the same mode returns the earlier report without
      re-running the chooser (a driver looping ``track_particles`` pays
      the ladder once);
    - a different rule or mode after an earlier ``occupancy`` apply drops
      that pin, rebuilds the reader's cell and decides afresh — the strict
      (guard-off) rule's guarantees do not carry over from a cell chosen in
      exact mode, and ``legacy`` after ``occupancy`` really restores the
      reader's cell (review 2026-09-22).
    """
    rule = str(rule).lower()
    if rule not in GRID_HASH_CELL_RULES:
        raise ValueError(
            f"grid_hash_cell_rule must be one of {GRID_HASH_CELL_RULES}, got {rule!r}")
    md = mesh.metadata
    if mesh._gh_offsets is None:
        build_grid_hash(mesh)
    exact = chooser_kwargs.get("exact")
    if exact is None:
        exact = bool(md.get("exact_nearest", False))
    mode = "exact" if exact else "approx"
    earlier = md.get("grid_hash_cell_rule")
    if "grid_hash_cell" in md and earlier in (None, "explicit"):
        md["grid_hash_cell_rule"] = "explicit"
        report = {"rule": "explicit", "chosen": float(mesh._gh_cell_size), "legacy": None,
                  "mode": None, "reason": "explicit cell (grid_hash_cell_size)",
                  "candidates": [], "sample": 0}
        mesh._gh_report = report
        return report
    same_mode = rule == "legacy" or md.get("grid_hash_cell_mode") == mode
    if (earlier == rule and same_mode and mesh._gh_report is not None
            and mesh._gh_report.get("chosen") == float(mesh._gh_cell_size)):
        return mesh._gh_report                       # the same decision, already taken
    if earlier is not None:                          # an earlier rule's decision: start over
        md.pop("grid_hash_cell", None)
        md.pop("grid_hash_cell_rule", None)
        md.pop("grid_hash_cell_mode", None)
        build_grid_hash(mesh)                        # the reader's automatic cell
    if rule == "legacy":
        report = {"rule": "legacy", "chosen": float(mesh._gh_cell_size),
                  "legacy": float(mesh._gh_cell_size), "mode": None,
                  "reason": "legacy rule: the reader's automatic cell", "candidates": [],
                  "sample": 0}
    else:
        cell, report = choose_grid_hash_cell(mesh, **chooser_kwargs)
        if cell != mesh._gh_cell_size:
            set_grid_hash_cell(mesh, cell)           # stamps explicit; re-labelled below
        md["grid_hash_cell_mode"] = mode
    md["grid_hash_cell_rule"] = rule
    mesh._gh_report = report
    return report


#: Hard cap on the number of hash cells: the cell index is int32 and
#: the CSR offsets array is n_cells+1 int32 (50M cells = 200 MB), so a
#: mistakenly tiny cell size must fail loudly, not allocate silently.
_GRID_HASH_MAX_CELLS = 50_000_000


@njit(parallel=True, cache=True)
def _node_xyz_fill(nodes_lon: np.ndarray, nodes_lat: np.ndarray,
                   out: np.ndarray) -> None:
    """Unit-sphere Cartesian coordinates of every node into ``out`` (N, 3).

    The VERBATIM scalar expressions the nearest scans evaluated per
    candidate before 2026-09-22, evaluated by Numba — never by numpy or
    ``math``: their cos/sin round differently in ~0.1-0.25 % of values
    (LLVM lowers a sin/cos pair of one argument that sits in one basic
    block to a single ``sincos`` call, and other libraries round the pair
    differently), and one ulp flips a near-tie anchor.  The precondition
    for bit-identity with the scans is therefore that BOTH code shapes are
    lowered to the same math: keep each cos/sin pair here in one basic
    block (no branch between them) and run without a vector math library
    (``numba.config.USING_SVML`` False — Intel SVML would vectorise this
    contiguous loop but not the gather/argmin scans).  ``build_grid_hash``
    verifies it on a node sample (``_node_xyz_selfcheck``) and warns.
    Each node is independent, so ``prange`` keeps the result deterministic.
    """
    for n in prange(nodes_lon.shape[0]):
        lat_n_r = nodes_lat[n] * DEG2RAD
        lon_n_r = nodes_lon[n] * DEG2RAD
        cos_lat_n = np.cos(lat_n_r)
        out[n, 0] = cos_lat_n * np.cos(lon_n_r)
        out[n, 1] = cos_lat_n * np.sin(lon_n_r)
        out[n, 2] = np.sin(lat_n_r)


@njit(cache=True)
def _node_xyz_selfcheck(sample_ids: np.ndarray, nodes_lon: np.ndarray,
                        nodes_lat: np.ndarray, node_xyz: np.ndarray,
                        lon_p: float, lat_p: float):
    """``(mismatches, best)``: how many sampled nodes get DIFFERENT
    coordinates from the old per-candidate evaluation than the table holds.

    The loop is deliberately shaped like the pre-table scans — a gather
    through ``sample_ids`` (the CSR node order) with the same six
    expressions inside an argmin against a query point — so it is lowered
    the way the scans were, not the way the contiguous fill loop is.  A
    nonzero count means the two shapes were compiled to different math
    (a vector math library on the fill loop): the search stays exact and
    self-consistent, but anchors at exact ties may differ from
    pre-2026-09-22 runs; ``build_grid_hash`` warns.  ``best`` is returned
    only so the argmin is not dead code.
    """
    lat_r = lat_p * DEG2RAD
    lon_r = lon_p * DEG2RAD
    cos_lat_p = np.cos(lat_r)
    xp = cos_lat_p * np.cos(lon_r)
    yp = cos_lat_p * np.sin(lon_r)
    zp = np.sin(lat_r)
    best = -1
    best_d2 = 1e30
    mismatches = 0
    for k in range(sample_ids.shape[0]):
        n = sample_ids[k]
        lat_n_r = nodes_lat[n] * DEG2RAD
        lon_n_r = nodes_lon[n] * DEG2RAD
        cos_lat_n = np.cos(lat_n_r)
        xn = cos_lat_n * np.cos(lon_n_r)
        yn = cos_lat_n * np.sin(lon_n_r)
        zn = np.sin(lat_n_r)
        if xn != node_xyz[n, 0] or yn != node_xyz[n, 1] or zn != node_xyz[n, 2]:
            mismatches += 1
        d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best = n
    return mismatches, best


#: nodes sampled (in CSR order) by the build-time table self-check
_NODE_XYZ_SELFCHECK_SAMPLE = 4096


def _require_node_xyz(mesh: Mesh) -> np.ndarray:
    """The node coordinate table, or a clear error when the hash exists
    without it — reachable only by clearing the private field or through a
    ``Mesh`` object created before the table existed (2026-09-22)."""
    xyz = mesh._node_xyz
    if xyz is None:
        raise RuntimeError(
            "grid hash without its node coordinate table — call "
            "build_search(mesh) (or build_grid_hash) first")
    return xyz


def _gh_lon_branch(nodes_lon: np.ndarray):
    """``(lon, wrap)``: the node longitudes in whichever branch — [0, 360) or
    [-180, 180) — keeps the mesh contiguous, and the cyclic-grid flag (a
    near-global mesh, span > 350 deg in both branches).  The build's
    arithmetic, verbatim; the cell chooser reuses it."""
    lon_0360 = (nodes_lon + 360.0) % 360.0
    lon_signed = (nodes_lon + 180.0) % 360.0 - 180.0
    span_0360 = lon_0360.max() - lon_0360.min()
    span_signed = lon_signed.max() - lon_signed.min()
    wrap = bool(min(span_0360, span_signed) > 350.0)
    if wrap or span_0360 <= span_signed:
        return lon_0360, wrap
    return lon_signed, wrap


def _gh_grid_geometry(lon: np.ndarray, lat: np.ndarray, cell_size: float, wrap: bool):
    """``(lon_min, lat_min, nx, ny)`` of the hash grid for ``cell_size`` —
    one-cell padding in latitude (and in longitude on a non-cyclic grid);
    a cyclic grid covers exactly [0, 360) so the query-side index wrap
    ``ci2 +- nx`` is an exact +-360 deg shift."""
    lat_min = lat.min() - cell_size
    lat_max = lat.max() + cell_size
    ny = int(np.ceil((lat_max - lat_min) / cell_size))
    if wrap:
        lon_min = 0.0
        nx = int(np.ceil(360.0 / cell_size))
    else:
        lon_min = lon.min() - cell_size
        lon_max = lon.max() + cell_size
        nx = int(np.ceil((lon_max - lon_min) / cell_size))
    return lon_min, lat_min, nx, ny


def _gh_cell_index(lon: np.ndarray, lat: np.ndarray, cell_size: float,
                   lon_min: float, lat_min: float, nx: int, ny: int,
                   wrap: bool) -> np.ndarray:
    """Flat cell index ``cj * nx + ci`` of every node (int32)."""
    if wrap:
        ci = np.minimum((lon / cell_size).astype(np.int32), nx - 1)
    else:
        ci = np.clip(((lon - lon_min) / cell_size).astype(np.int32), 0, nx - 1)
    cj = np.clip(((lat - lat_min) / cell_size).astype(np.int32), 0, ny - 1)
    return cj * nx + ci


def build_grid_hash(mesh: Mesh, cell_size: float = 0.0) -> None:
    """Build a uniform grid hash for Numba-compatible nearest-node queries.

    The grid hash provides O(1) nearest-node lookups that can be called
    from inside ``@njit`` kernels (unlike scipy's KD-tree).

    Longitudes are indexed in whichever branch — [0, 360) or [-180, 180) —
    keeps the mesh contiguous, so regional meshes crossing the prime
    meridian or the dateline both work.  Near-global meshes use a cyclic
    grid spanning exactly 360° with exact index wrap at the seam.

    Parameters
    ----------
    mesh : Mesh
        The mesh to build grid hash for.
    cell_size : float
        Grid cell size in degrees.  If 0 (default), the pinned
        ``mesh.metadata["grid_hash_cell"]`` is used when present (see
        :func:`set_grid_hash_cell`), else it is auto-determined from mesh
        density: ``sqrt(domain_area / n_nodes) * 2``, floored at 0.05°.
        The auto size assumes a quasi-uniform mesh; on a mesh whose
        resolution spans orders of magnitude the floor can leave
        thousands of nodes in one cell, which degrades the in-kernel 3×3
        nearest scan to a linear search — that case is reported as a
        ``RuntimeWarning`` naming ``mesh.grid_hash_cell_size``.
    """
    # Pick the longitude branch in which the mesh is contiguous.  A fixed
    # branch cut fragments any mesh that crosses it ([0, 360) breaks
    # prime-meridian meshes, [-180, 180) breaks dateline meshes) — the
    # branch with the smaller span is the unfragmented one.  Near-global
    # meshes (span > 350° in both branches) get a cyclic grid instead.
    lon, wrap = _gh_lon_branch(mesh.nodes_lon)
    lon_span = lon.max() - lon.min()
    lat = mesh.nodes_lat
    N = len(lon)

    explicit = cell_size > 0
    if not explicit:
        # A mesh can pin its own cell (set_grid_hash_cell / config
        # mesh.grid_hash_cell_size) so ANY later rebuild keeps it.
        md = mesh.metadata or {}
        if "grid_hash_cell" in md:
            # A PRESENT key must be valid: silently falling back to the
            # auto size would hide the very pathology it was set to
            # avoid.  Bounded because a stray tiny value allocates a
            # gigantic grid and overflows the int32 cell index.
            raw_pin = md["grid_hash_cell"]
            try:
                pinned = float(raw_pin)
            except (TypeError, ValueError):
                pinned = float("nan")
            if not np.isfinite(pinned) or not (0.0 < pinned < 45.0):
                raise ValueError(
                    "mesh.metadata['grid_hash_cell'] must be a finite cell "
                    f"size in (0, 45) degrees, got {raw_pin!r}")
            cell_size = pinned
            explicit = True
        else:
            lat_span = lat.max() - lat.min()
            area = max(lon_span * lat_span, 1.0)
            cell_size = max(0.05, np.sqrt(area / N) * 2)

    # Grid geometry: one-cell padding in latitude; a cyclic grid covers
    # exactly [0, 360) (with padding the grid would span 360 deg + 2 cells
    # and the wrapped window would miss the cells near the seam).
    lon_min, lat_min, nx, ny = _gh_grid_geometry(lon, lat, cell_size, wrap)
    n_cells = nx * ny
    if n_cells > _GRID_HASH_MAX_CELLS:
        raise ValueError(
            f"grid hash: cell size {cell_size:.6g} deg over this mesh's "
            f"extent needs {n_cells} cells (> {_GRID_HASH_MAX_CELLS}); the "
            "index would not fit int32 and the offsets array would be "
            "GB-sized. Use a larger cell.")

    # Assign each node to a cell
    cell_idx = _gh_cell_index(lon, lat, cell_size, lon_min, lat_min, nx, ny, wrap)

    # Count nodes per cell
    counts = np.zeros(n_cells, dtype=np.int32)
    for c in cell_idx:
        counts[c] += 1

    # Build CSR offsets
    offsets = np.zeros(n_cells + 1, dtype=np.int32)
    np.cumsum(counts, out=offsets[1:])

    # Sort nodes into cells
    node_ids = np.empty(N, dtype=np.int32)
    fill = offsets[:-1].copy()
    for i in range(N):
        c = cell_idx[i]
        node_ids[fill[c]] = i
        fill[c] += 1

    # Pathological-occupancy check (free: `counts` is already computed).
    # The nearest-node kernels scan a 3×3 window, so a cell holding
    # thousands of nodes turns an O(1) lookup into a linear search —
    # ~ms per particle per evaluation on structure-resolving meshes.
    if not explicit:
        max_occ = int(counts.max()) if n_cells else 0
        if max_occ > GRID_HASH_WARN_OCCUPANCY:
            suggested = cell_size * np.sqrt(
                _GRID_HASH_TARGET_OCCUPANCY / max_occ)
            warnings.warn(
                f"grid hash: auto cell size {cell_size:.4g} deg leaves up to "
                f"{max_occ} nodes in one cell on this highly non-uniform mesh "
                f"— the in-kernel 3x3 nearest scan degrades to a linear "
                f"search (measurably ~ms per particle per step). Set "
                f"mesh.grid_hash_cell_size (try ~{suggested:.3g}) and validate "
                f"the anchor trade-off on a short run.",
                RuntimeWarning, stacklevel=2)

    # Node coordinate table for the scans (raw lon/lat — the kernels read
    # mesh.nodes_lon, never the branch-folded `lon` used for cell indexing:
    # cos(lon + 360) != cos(lon) in floating point).  The old table is
    # released first so a rebuild never holds two (N, 3) tables at once.
    mesh._node_xyz = None
    lon_raw = np.ascontiguousarray(mesh.nodes_lon, dtype=np.float64)
    lat_raw = np.ascontiguousarray(mesh.nodes_lat, dtype=np.float64)
    xyz = np.empty((N, 3), dtype=np.float64)
    if HAS_NUMBA:
        _node_xyz_fill(lon_raw, lat_raw, xyz)
        if N > 0:
            # Bit-identity precondition check (see _node_xyz_fill): the
            # table must equal what the scans' own code shape evaluates.
            stride = max(1, N // _NODE_XYZ_SELFCHECK_SAMPLE)
            sample = np.ascontiguousarray(node_ids[::stride])
            mismatches, _ = _node_xyz_selfcheck(
                sample, lon_raw, lat_raw, xyz, float(lon_raw[0]), float(lat_raw[0]))
            if mismatches:
                warnings.warn(
                    f"grid hash: the node coordinate table differs from the "
                    f"scans' own evaluation at {mismatches} of {sample.size} "
                    f"sampled nodes — the fill loop and the scans were compiled "
                    f"to different math (a vector math library such as Intel "
                    f"SVML? numba.config.USING_SVML). The search stays exact, "
                    f"but anchors at exact ties may differ from pre-2026-09-22 "
                    f"runs; set NUMBA_DISABLE_INTEL_SVML=1 for bit-identity.",
                    RuntimeWarning, stacklevel=2)
    else:
        # No Numba: the KD-tree serves the queries (its own numpy
        # conversion); the table follows that convention.  Bit-identity
        # with the Numba kernels is not a contract of this mode.
        xyz[:] = _lonlat_to_xyz(lon_raw, lat_raw)
    mesh._node_xyz = xyz

    mesh._gh_offsets = offsets
    mesh._gh_node_ids = node_ids
    mesh._gh_cell_size = cell_size
    mesh._gh_lon_min = lon_min
    mesh._gh_lat_min = lat_min
    mesh._gh_nx = nx
    mesh._gh_ny = ny
    mesh._gh_wrap_lon = wrap
    mesh._gh_far_rows = _gh_far_rows_for(mesh, cell_size)
    mesh._gh_dense_elems = None      # certificate invalidated with the hash
    if mesh._gh_report is not None and mesh._gh_report.get("chosen") != cell_size:
        mesh._gh_report = None       # the chooser's report described another cell


#: floor / cap of the exact-search row budget (cells)
_GH_FAR_ROWS_MIN = 4


_GH_FAR_ROWS_MAX = 4096


def _gh_max_edge_for(mesh: Mesh) -> float:
    """Longest element edge in degrees of great circle (seam-safe via
    ``delta_lon``): every consecutive slot pair plus the closing edge
    (last valid slot -> slot 0, the third edge of a -1-padded triangle).
    Chunked over elements (1 M per pass) to bound the transient memory on
    the 23 M-element global mesh; cell-independent, so ``build_grid_hash``
    caches it on ``mesh._gh_max_edge_deg`` (review round 4)."""
    en = mesh.elem_nodes
    if en is None or en.size == 0:
        return 0.0
    lon = np.asarray(mesh.nodes_lon, dtype=np.float64)
    lat = np.asarray(mesh.nodes_lat, dtype=np.float64)
    nv = en.shape[1]
    max_edge = 0.0
    step = 1_000_000
    for e0 in range(0, en.shape[0], step):
        blk = en[e0:e0 + step]
        last_valid = np.clip((blk >= 0).sum(axis=1) - 1, 0, nv - 1)
        pairs = [(blk[:, k], blk[:, (k + 1) % nv]) for k in range(nv)]
        pairs.append((blk[np.arange(blk.shape[0]), last_valid], blk[:, 0]))
        for a, b in pairs:
            ok = (a >= 0) & (b >= 0)
            if not ok.any():
                continue
            a = a[ok]; b = b[ok]
            dl = delta_lon(lon[b], lon[a]) * DEG2RAD
            la1 = lat[a] * DEG2RAD; la2 = lat[b] * DEG2RAD
            cosd = np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(dl)
            d = np.arccos(np.clip(cosd, -1.0, 1.0)) * RAD2DEG
            max_edge = max(max_edge, float(d.max()))
    return max_edge


def _gh_far_rows_for(mesh: Mesh, cell_size: float) -> int:
    """Row budget of :func:`_grid_hash_nearest_exact` for this mesh and cell:
    the longest element edge (cached, :func:`_gh_max_edge_for`) in cells,
    plus two.  A point inside an element is never farther from its
    nearest vertex than that, so a query whose nearest node lies beyond
    the budget is outside every element (review round 3: a fixed
    budget broke the guard on a multi-resolution mesh whose coarse
    elements span 50 cells of the fine patch's pinned cell).  Floored at
    ``_GH_FAR_ROWS_MIN``; capped at ``_GH_FAR_ROWS_MAX`` with a warning,
    because a cell that small for the mesh voids the guarantee."""
    if mesh._gh_max_edge_deg is None:
        mesh._gh_max_edge_deg = _gh_max_edge_for(mesh)
    # -1e-9: an edge that is an exact multiple of the cell (a 3-deg edge on a
    # 0.5-deg cell) must not round up through arccos noise; the +2 covers it
    rows = int(np.ceil(mesh._gh_max_edge_deg / cell_size - 1.0e-9)) + 2
    if rows > _GH_FAR_ROWS_MAX:
        warnings.warn(
            f"grid hash: the longest element edge ({mesh._gh_max_edge_deg:.3g} deg) spans "
            f"{rows - 2} cells of {cell_size:.3g} deg — the exact-search budget (far_rows) is "
            f"capped at {_GH_FAR_ROWS_MAX}, so mesh.exact_nearest cannot guarantee the anchor of "
            "a point deep inside such an element; use a larger cell.", RuntimeWarning)
        rows = _GH_FAR_ROWS_MAX
    if rows < _GH_FAR_ROWS_MIN:
        rows = _GH_FAR_ROWS_MIN
    return int(rows)


@njit(cache=True)
def _gh_fold_dlon(lon_p: float, cell_size: float, lon_min: float, nx: int,
                  wrap_lon: bool) -> float:
    """Query longitude relative to ``lon_min`` in the grid's own branch — the
    ONE fold rule shared by :func:`_gh_cell_of` and the exactness certificate
    :func:`_anchor_provable` (review 2026-09-12: the certificate must reason
    about the cell the window actually searched)."""
    dlon = (lon_p - lon_min) % 360.0
    if not wrap_lon:
        # Out-of-domain queries: fold to negative when the query is
        # angularly closer to the WEST edge than to the EAST edge, so the
        # clamp picks the nearer side (mirrors the plain east clamp).
        grid_span = nx * cell_size
        if dlon > grid_span and (dlon - grid_span) > (360.0 - dlon):
            dlon -= 360.0
    return dlon


@njit(cache=True)
def _gh_cell_of(lon_p: float, lat_p: float, cell_size: float,
                lon_min: float, lat_min: float, nx: int, ny: int,
                wrap_lon: bool):
    """Map a query point to its (ci, cj) hash cell — ONE implementation.

    The lon-branch fold below was itself a past bugfix
    (TestGridHashLonBranch); the 3x3 core and the ring-widened miss path
    must share it so a future fix cannot desync their start cells
    (review 2026-08-16).
    """
    dlon = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)
    ci = int(dlon / cell_size)
    cj = int((lat_p - lat_min) / cell_size)
    if ci < 0:
        ci = 0
    if ci >= nx:
        ci = nx - 1
    if cj < 0:
        cj = 0
    if cj >= ny:
        cj = ny - 1
    return ci, cj


@njit(cache=True)
def _grid_hash_nearest_3x3(
    lon_p: float, lat_p: float,
    gh_offsets: np.ndarray, gh_node_ids: np.ndarray,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray, node_xyz: np.ndarray,
) -> int:
    """3x3-window nearest-node lookup (returns -1 on an empty window).

    The EXACT-contract building block: the vectorized batch path calls
    THIS and leaves misses as -1 so ``find_nearest_nodes`` can heal them
    with its exact KD-tree fallback (review 2026-08-16 — the widened
    single kernel below must never shadow that fallback).

    Uses Cartesian 3D distance on the unit sphere — the same metric as the
    scipy KD-tree — giving identical results for in-domain queries.  The
    candidates' coordinates are read from ``node_xyz`` (``Mesh._node_xyz``,
    built with the hash by ``_node_xyz_fill`` with these very expressions),
    the query's are computed here once.  Far
    out-of-domain (off-mesh) queries clamp to a sensible boundary node via
    the 3×3 cell window, which may differ from the global KD-tree nearest
    (e.g. antipodal points never see lat-extreme cells).
    """
    # Normalize the query longitude into the grid's own branch
    # [lon_min, lon_min + 360) — matches both the [0, 360)-based and the
    # signed build, and for cyclic grids (lon_min = 0, nx·cell ≈ 360°)
    # makes the window wrap ci2 ± nx an exact ±360° shift.
    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min,
                         nx, ny, wrap_lon)

    # Query point in Cartesian 3D (unit sphere)
    lat_r = lat_p * DEG2RAD
    lon_r = lon_p * DEG2RAD
    cos_lat_p = np.cos(lat_r)
    xp = cos_lat_p * np.cos(lon_r)
    yp = cos_lat_p * np.sin(lon_r)
    zp = np.sin(lat_r)

    best = -1
    best_d2 = 1e30

    for dj in range(-1, 2):
        cj2 = cj + dj
        if cj2 < 0 or cj2 >= ny:
            continue
        for di in range(-1, 2):
            ci2 = ci + di
            if ci2 < 0:
                ci2 = ci2 + nx if wrap_lon else -1
            elif ci2 >= nx:
                ci2 = ci2 - nx if wrap_lon else -1
            if ci2 < 0:
                continue

            cell = cj2 * nx + ci2
            start = gh_offsets[cell]
            end = gh_offsets[cell + 1]
            for k in range(start, end):
                n = gh_node_ids[k]
                xn = node_xyz[n, 0]
                yn = node_xyz[n, 1]
                zn = node_xyz[n, 2]
                d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
                if d2 < best_d2:
                    best_d2 = d2
                    best = n

    return best


@njit(cache=True)
def _cap_extents(lon_p: float, lat_p: float, lon_n: float, lat_n: float):
    """(theta_deg, ext_lon_deg): the spherical cap of angular radius theta
    (query to found node) spans theta in latitude and ext_lon in longitude;
    ext_lon = 1e30 when the cap reaches a pole (unbounded)."""
    lat_pr = lat_p * DEG2RAD
    lat_nr = lat_n * DEG2RAD
    cosd = (np.sin(lat_pr) * np.sin(lat_nr)
            + np.cos(lat_pr) * np.cos(lat_nr) * np.cos((lon_p - lon_n) * DEG2RAD))
    if cosd > 1.0:
        cosd = 1.0
    if cosd < -1.0:
        cosd = -1.0
    theta = np.arccos(cosd)
    if theta <= 0.0:
        return 0.0, 0.0
    theta_deg = theta * RAD2DEG
    if abs(lat_p) + theta_deg >= 90.0:
        return theta_deg, 1.0e30
    r = np.sin(theta) / np.cos(lat_pr)
    if r >= 1.0:
        return theta_deg, 1.0e30
    return theta_deg, np.arcsin(r) * RAD2DEG


@njit(cache=True)
def _nearest_provably_exact(lon_p: float, lat_p: float, lon_n: float,
                            lat_n: float, cell_size: float) -> bool:
    """Uniform-coverage core of the certificate: the cap around the query
    fits in one cell of coverage on every side (theta <= cell and the
    longitude extent <= cell).  :func:`_anchor_provable` is the same test
    against the intervals a hash window actually searched."""
    theta_deg, ext_lon = _cap_extents(lon_p, lat_p, lon_n, lat_n)
    return theta_deg <= cell_size and ext_lon <= cell_size


@njit(cache=True)
def _anchor_provable(
    lon_p: float, lat_p: float, node: int,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray,
) -> bool:
    """Geometry-aware exactness certificate for a 3x3-window hit — the
    ``rx = ry = 1`` case of :func:`_anchor_provable_rect` (one
    implementation; review round 1 + 2, 2026-09-12): the cap of angular
    radius theta around the query must fit inside the longitude/latitude
    intervals the window ACTUALLY searched (a wrap grid's seam cell is
    narrower than ``cell_size``; clipped rows/columns reach the grid
    edge, beyond which no node exists), and on a non-wrap grid its
    +-360 deg images must miss the node range (a near-global mesh stored
    on one branch).
    """
    return _anchor_provable_rect(
        lon_p, lat_p, node, 1, 1, cell_size, lon_min, lat_min,
        nx, ny, wrap_lon, nodes_lon, nodes_lat) == 0


@njit(cache=True)
def _grid_hash_nearest_widened(
    lon_p: float, lat_p: float,
    gh_offsets: np.ndarray, gh_node_ids: np.ndarray,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray, node_xyz: np.ndarray,
) -> int:
    """Nearest node for the SINGLE-particle numba callers (fused kernels,
    RK/RK45 stages) — no KD-tree is reachable from inside numba, so an
    empty 3x3 window ring-widens outward instead of returning -1 (the
    old -1 made stages probing an empty seam gap fail for no physical
    reason).  The healed answer is an APPROXIMATE anchor: the scan stops
    one ring after the first hit, which is exact for quasi-uniform
    gaps but approximate in general (a later ring can hold a closer node
    in skewed geometries and near the poles) — for the consuming interpolations an approximate
    anchor is strictly better than a dead stage.  Populated windows are
    bit-identical to :func:`_grid_hash_nearest_3x3` (the widening fires
    only where it returned -1).  The vectorized batch path deliberately
    does NOT use this function (it keeps -1 → exact KD fallback).
    """
    best = _grid_hash_nearest_3x3(
        lon_p, lat_p, gh_offsets, gh_node_ids, cell_size,
        lon_min, lat_min, nx, ny, wrap_lon, nodes_lon, nodes_lat, node_xyz)
    if best >= 0:
        return best

    # Recompute the cell/query geometry (miss path only — cheap).
    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min,
                         nx, ny, wrap_lon)
    lat_r = lat_p * DEG2RAD
    lon_r = lon_p * DEG2RAD
    cos_lat_p = np.cos(lat_r)
    xp = cos_lat_p * np.cos(lon_r)
    yp = cos_lat_p * np.sin(lon_r)
    zp = np.sin(lat_r)
    best_d2 = 1e30

    # Ring-widening on an EMPTY 3x3 window (seam-gap heal,
    # 2026-08-16): a query inside an empty longitude gap wider than
    # a cell on a near-global wrap grid returned -1 and made the
    # fused / RK-stage callers fail for no physical reason (the
    # vectorized ``find_nearest_nodes`` heals via its KD-tree
    # fallback; this single-particle kernel has none).  Scan outward
    # ring by ring; after the first ring that yields a node, scan
    # ONE more ring so a closer diagonal-cell node cannot lose, then
    # stop.  Fires ONLY where the old code returned -1, so populated
    # windows stay bit-identical.
    max_ring = nx if nx > ny else ny
    found_ring = -1
    r = 2
    while r <= max_ring:
        for dj in range(-r, r + 1):
            cj2 = cj + dj
            if cj2 < 0 or cj2 >= ny:
                continue
            if dj == -r or dj == r:
                di_step = 1          # full top/bottom edges
            else:
                di_step = 2 * r      # only the two side cells
            di = -r
            while di <= r:
                ci2 = ci + di
                if wrap_lon:
                    ci2 = ci2 % nx
                elif ci2 < 0 or ci2 >= nx:
                    di += di_step
                    continue
                cell = cj2 * nx + ci2
                start = gh_offsets[cell]
                end = gh_offsets[cell + 1]
                for k in range(start, end):
                    n = gh_node_ids[k]
                    xn = node_xyz[n, 0]
                    yn = node_xyz[n, 1]
                    zn = node_xyz[n, 2]
                    d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                        best = n
                di += di_step
        if best >= 0:
            if found_ring < 0:
                found_ring = r
            elif r > found_ring:
                break
        r += 1
    return best


@njit(cache=True)
def _gh_scan_cell(cell, gh_offsets, gh_node_ids, node_xyz,
                  xp, yp, zp, best, best_d2):
    """Scan one hash cell for the node nearest (unit-sphere chord) to the
    query ``(xp, yp, zp)``; returns the updated ``(best, best_d2)``.
    Node coordinates come from the per-node table ``node_xyz`` (built with
    the hash), not from per-candidate trig."""
    start = gh_offsets[cell]
    end = gh_offsets[cell + 1]
    for k in range(start, end):
        n = gh_node_ids[k]
        xn = node_xyz[n, 0]
        yn = node_xyz[n, 1]
        zn = node_xyz[n, 2]
        d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best = n
    return best, best_d2


@njit(cache=True)
def _anchor_provable_rect(
    lon_p: float, lat_p: float, node: int, rx: int, ry: int,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray,
) -> int:
    """Certificate for the ``(2rx+1) x (2ry+1)`` window of cells centred on
    the query's cell (:func:`_anchor_provable` is the 3x3 case): ``node``
    is the best node of that window.  Returns 0 when it is provably the
    true nearest, else a bitmask of what the window lacks — 1: rows (the
    cap's latitude extent is not covered), 2: columns (its longitude
    extent is not), 4: EVERY column (the cap reaches a pole, or its
    +-360 deg image reaches the far end of a non-wrap grid).  Same
    geometry as the 3x3 certificate: a wrap grid's seam cell is narrower
    than ``cell_size``, clipped rows/columns reach the grid edge, a
    window that spans all columns needs no longitude coverage at all.
    """
    theta_deg, ext_lon = _cap_extents(lon_p, lat_p, nodes_lon[node],
                                      nodes_lat[node])
    if theta_deg <= 0.0:
        return 0
    dlon = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)
    lon_q = lon_min + dlon
    ci_raw = int(np.floor(dlon / cell_size))
    cj_raw = int(np.floor((lat_p - lat_min) / cell_size))
    INF = 1.0e30
    cj = cj_raw
    if cj < 0:
        cj = 0
    if cj > ny - 1:
        cj = ny - 1
    cov_dn = lat_p - (lat_min + (cj - ry) * cell_size) if cj - ry >= 0 else INF
    cov_up = (lat_min + (cj + ry + 1) * cell_size) - lat_p if cj + ry <= ny - 1 else INF
    code = 0
    if theta_deg > cov_dn or theta_deg > cov_up:
        code |= 1
    if wrap_lon:
        if 2 * rx + 1 >= nx:
            return code                        # every column searched
        if ext_lon >= INF:
            return code | 4
        w_last = 360.0 - (nx - 1) * cell_size  # the seam cell (index nx-1) is narrower
        ci = ci_raw % nx
        left = lon_min + (ci - rx) * cell_size
        if ci - rx < 0:                        # the seam cell is among the rx columns to the left
            left += cell_size - w_last
        right = lon_min + (ci + rx + 1) * cell_size
        if ci + rx >= nx - 1:                  # ... or among the rx columns to the right
            right -= cell_size - w_last
        if ext_lon > lon_q - left or ext_lon > right - lon_q:
            code |= 2
        return code
    ci = ci_raw
    if ci < 0:
        ci = 0
    if ci > nx - 1:
        ci = nx - 1
    cov_l = lon_q - (lon_min + (ci - rx) * cell_size) if ci - rx >= 0 else INF
    cov_r = (lon_min + (ci + rx + 1) * cell_size) - lon_q if ci + rx <= nx - 1 else INF
    if cov_l >= INF and cov_r >= INF:
        return code                            # every column searched
    if ext_lon >= INF:
        return code | 4
    if ext_lon > cov_l or ext_lon > cov_r:
        code |= 2
    # a +-360 image of the cap must not reach the node range of the grid
    n_lo = lon_min + cell_size
    n_hi = lon_min + (nx - 1) * cell_size
    for shift in (-360.0, 360.0):
        a = lon_q - ext_lon + shift
        b = lon_q + ext_lon + shift
        if b >= n_lo and a <= n_hi:
            return code | 4
    return code


@njit(cache=True)
def _gh_scan_row_range(cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids,
                       node_xyz, xp, yp, zp, best, best_d2):
    """Scan cells ``c_lo..c_hi`` (inclusive, no seam crossing) of row
    ``cj2`` as ONE contiguous node slice: the hash is CSR over
    ``cell = cj * nx + ci``, so a row segment's nodes are adjacent in
    ``gh_node_ids`` and the cost is the nodes it holds, not the cells it
    spans (polar rows on a fine cell are thousands of empty cells)."""
    start = gh_offsets[cj2 * nx + c_lo]
    end = gh_offsets[cj2 * nx + c_hi + 1]
    for k in range(start, end):
        n = gh_node_ids[k]
        xn = node_xyz[n, 0]
        yn = node_xyz[n, 1]
        zn = node_xyz[n, 2]
        d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best = n
    return best, best_d2


@njit(cache=True)
def _gh_scan_row_window(cj2, ci, rx, nx, wrap_lon, gh_offsets, gh_node_ids,
                        node_xyz, xp, yp, zp, best, best_d2):
    """Scan columns ``ci-rx..ci+rx`` of row ``cj2``: every column once a
    wrap grid's window spans the circle, else one or two contiguous
    slices (a seam crossing splits the range)."""
    if wrap_lon and 2 * rx + 1 >= nx:
        return _gh_scan_row_range(cj2, 0, nx - 1, nx, gh_offsets, gh_node_ids,
                                  node_xyz, xp, yp, zp, best, best_d2)
    c_lo = ci - rx
    c_hi = ci + rx
    if wrap_lon:
        if c_lo < 0:
            best, best_d2 = _gh_scan_row_range(
                cj2, c_lo + nx, nx - 1, nx, gh_offsets, gh_node_ids,
                node_xyz, xp, yp, zp, best, best_d2)
            c_lo = 0
        elif c_hi > nx - 1:
            best, best_d2 = _gh_scan_row_range(
                cj2, 0, c_hi - nx, nx, gh_offsets, gh_node_ids,
                node_xyz, xp, yp, zp, best, best_d2)
            c_hi = nx - 1
    else:
        if c_lo < 0:
            c_lo = 0
        if c_hi > nx - 1:
            c_hi = nx - 1
    return _gh_scan_row_range(cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids,
                              node_xyz, xp, yp, zp, best, best_d2)


#: an EMPTY window jumps straight to full rows where a row is angularly this
#: short (cells; the polar case — a row there holds few nodes), else it grows
#: ring by ring until the first hit
_GH_EXACT_SHORT_ROW_CELLS = 32


@njit(cache=True)
def _grid_hash_nearest_exact(
    lon_p: float, lat_p: float,
    gh_offsets: np.ndarray, gh_node_ids: np.ndarray,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray, node_xyz: np.ndarray,
    far_rows: int,
) -> int:
    """EXACT nearest node for the single-particle numba callers (the fused
    kernels under ``mesh.exact_nearest``) AND the batch path in exact mode
    (2026-09-12).

    The 3x3 window first (accepted iff :func:`_anchor_provable`), then the
    searched window is widened as a RECTANGLE driven by the certificate's
    deficits (:func:`_anchor_provable_rect`): more rows when the cap's
    latitude extent is uncovered, more columns when its longitude extent
    is, all columns at once when the cap reaches a pole or its +-360 image
    reaches a non-wrap grid's far end — until the best node found is
    provably the nearest or every cell has been scanned.  Row segments are
    scanned as contiguous CSR slices, so the cost is the NODES the
    rectangle holds plus one lookup per column cell, never the empty cells
    it spans (a polar row on a fine cell).  An empty 3x3 window grows ring
    by ring until the first hit, except where a row is angularly short
    (``_GH_EXACT_SHORT_ROW_CELLS``, the polar case: few nodes per row), where
    it jumps to full rows.  Unit-sphere chord metric, first-found wins on
    a tie — the batch path calls this same function, so fused and unfused
    anchors agree bit for bit.

    Budget ``far_rows`` (``mesh._gh_far_rows``, derived by ``build_grid_hash``
    from the longest element edge in cells + 2): a query whose nearest node
    is farther than that (in latitude terms) is outside every element —
    far outside the grid, or deep inside a land hole — and its particle
    dies this step; the search returns the best node seen (or the plain
    widened-window anchor) instead of scanning the grid.  The guarantee
    (exact for every query whose nearest node is within the budget) holds
    for queries inside the grid's node range; a query outside it in
    longitude may keep the clamped edge window's node or the clearance
    exit's best-so-far, which is not always the nearest (over-the-pole
    paths; the column clearance is a grid-frame offset) but is outside
    every element too.
    """
    far = far_rows * cell_size
    # far outside the grid in latitude (a latitude offset is a lower bound of
    # the angular distance; a longitude offset is not, that case is caught by
    # the theta check on the clamped edge window below): the widened window
    # anchor, no scan at all
    if lat_p < lat_min - far or lat_p > lat_min + ny * cell_size + far:
        return _grid_hash_nearest_widened(
            lon_p, lat_p, gh_offsets, gh_node_ids, cell_size,
            lon_min, lat_min, nx, ny, wrap_lon, nodes_lon, nodes_lat, node_xyz)
    best = _grid_hash_nearest_3x3(
        lon_p, lat_p, gh_offsets, gh_node_ids, cell_size,
        lon_min, lat_min, nx, ny, wrap_lon, nodes_lon, nodes_lat, node_xyz)
    code = 0
    if best >= 0:
        code = _anchor_provable_rect(
            lon_p, lat_p, best, 1, 1, cell_size, lon_min, lat_min,
            nx, ny, wrap_lon, nodes_lon, nodes_lat)
        if code == 0:
            return best
        theta_deg, _ext = _cap_extents(lon_p, lat_p, nodes_lon[best],
                                       nodes_lat[best])
        if theta_deg > far:
            return best                        # far: the widened anchor (non-empty window)

    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min,
                         nx, ny, wrap_lon)
    lat_r = lat_p * DEG2RAD
    lon_r = lon_p * DEG2RAD
    cos_lat_p = np.cos(lat_r)
    xp = cos_lat_p * np.cos(lon_r)
    yp = cos_lat_p * np.sin(lon_r)
    zp = np.sin(lat_r)
    best_d2 = 1.0e30
    if best >= 0:
        xn = node_xyz[best, 0]
        yn = node_xyz[best, 1]
        zn = node_xyz[best, 2]
        best_d2 = (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2

    rx = 1
    ry = 1
    # a row's angular length: short rows (the polar cap) are scanned whole on
    # an empty window, long rows are approached as a growing square
    short_row = 360.0 * cos_lat_p <= _GH_EXACT_SHORT_ROW_CELLS * cell_size
    # widest useful half-widths: every column (wrap: 2*rx+1 >= nx; else
    # both sides clipped) / every row
    if wrap_lon:
        rx_max = nx // 2
        if rx_max < 1:
            rx_max = 1
    else:
        rx_max = ci if ci > nx - 1 - ci else nx - 1 - ci
    ry_max = cj if cj > ny - 1 - cj else ny - 1 - cj
    abs_lat = lat_p if lat_p >= 0.0 else -lat_p
    dlon_q = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)   # query offset in the grid
    INF = 1.0e30
    while True:
        if best >= 0 and code == 0:            # (re)certify the current rectangle
            code = _anchor_provable_rect(
                lon_p, lat_p, best, rx, ry, cell_size, lon_min, lat_min,
                nx, ny, wrap_lon, nodes_lon, nodes_lat)
            if code == 0:
                return best
        # The far exit can only matter while nothing within the budget has
        # been seen (a best within it is proven by the certificate as soon
        # as the rectangle covers its cap); then the clearance — no node
        # outside the scanned rectangle can be closer than this: rows, the
        # band's latitude offset; columns, the longitude offset at the
        # band's poleward edge (none once every column is in) — decides.
        # Beyond the budget the query is far from every node (review round
        # 3: waiting for every column made a land-hole seed scan the
        # whole latitude band).
        if best < 0 or 2.0 * np.arcsin(0.5 * np.sqrt(best_d2)) * RAD2DEG > far:
            if wrap_lon:
                cols_full = 2 * rx + 1 >= nx
            else:
                cols_full = ci - rx <= 0 and ci + rx >= nx - 1
            clear = INF if ry >= ry_max else ry * cell_size
            if not cols_full:
                lat_edge = abs_lat + (ry + 1) * cell_size
                if lat_edge >= 90.0:
                    clear_lon = 0.0
                else:
                    # longitude offset to the first unscanned column: rx cells
                    # (a wrap grid's narrower seam cell shortens it by at most
                    # cell - w_last, absorbed because the exit needs rx*cell
                    # strictly beyond the budget); on a non-wrap grid the far
                    # end of the grid is also reachable across the branch cut,
                    # at least gap + the offset to the nearer grid edge away
                    dl = rx * cell_size
                    if not wrap_lon:
                        x = dlon_q if dlon_q > 0.0 else 0.0
                        w = nx * cell_size
                        if x > w:
                            x = w
                        near_edge = x if x < w - x else w - x
                        dl_cut = 360.0 - w + near_edge
                        if dl_cut < dl:
                            dl = dl_cut
                    if dl > 180.0:
                        dl = 180.0
                    clear_lon = np.arcsin(np.sin(dl * DEG2RAD)
                                          * np.cos(lat_edge * DEG2RAD)) * RAD2DEG
                if clear_lon < clear:
                    clear = clear_lon
            if clear >= far:
                if best >= 0:
                    return best                # far from every node: see the budget above
                return _grid_hash_nearest_widened(
                    lon_p, lat_p, gh_offsets, gh_node_ids, cell_size,
                    lon_min, lat_min, nx, ny, wrap_lon, nodes_lon, nodes_lat,
                    node_xyz)
        if best >= 0:
            grow_x = (code & 2) != 0
            grow_y = (code & 1) != 0
            all_x = (code & 4) != 0
            code = 0                           # consumed: certify again after the scan
        elif short_row:                        # nothing found yet, polar cap: full rows
            grow_x = False
            grow_y = True
            all_x = True
        else:                                  # nothing found yet: a growing square
            grow_x = True
            grow_y = True
            all_x = False
        if rx >= rx_max:
            grow_x = False
            all_x = False
        if ry >= ry_max:
            grow_y = False
        if not (grow_x or grow_y or all_x):
            if best >= 0:
                return best                    # every cell scanned
            return _grid_hash_nearest_widened(
                lon_p, lat_p, gh_offsets, gh_node_ids, cell_size,
                lon_min, lat_min, nx, ny, wrap_lon, nodes_lon, nodes_lat,
                node_xyz)
        rx_new = rx_max if all_x else (rx + 1 if grow_x else rx)
        ry_new = ry + 1 if grow_y else ry
        # 1. new column pairs rx+1..rx_new over the OLD rows cj-ry..cj+ry
        j_lo = cj - ry if cj - ry > 0 else 0
        j_hi = cj + ry if cj + ry < ny - 1 else ny - 1
        if rx_new > rx:
            if wrap_lon and 2 * rx_new + 1 >= nx and rx_new - rx > 1:
                # a jump to full width: the old rows' remaining columns as
                # (at most two) contiguous slices instead of cell by cell
                # (columns ci+rx+1 .. ci-rx-1 mod nx; 2*rx+1 < nx here)
                for cj2 in range(j_lo, j_hi + 1):
                    c_lo = (ci + rx + 1) % nx
                    c_hi = (ci - rx - 1) % nx
                    if c_lo <= c_hi:
                        best, best_d2 = _gh_scan_row_range(
                            cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids,
                            node_xyz, xp, yp, zp, best, best_d2)
                    else:
                        best, best_d2 = _gh_scan_row_range(
                            cj2, c_lo, nx - 1, nx, gh_offsets, gh_node_ids,
                            node_xyz, xp, yp, zp, best, best_d2)
                        best, best_d2 = _gh_scan_row_range(
                            cj2, 0, c_hi, nx, gh_offsets, gh_node_ids,
                            node_xyz, xp, yp, zp, best, best_d2)
            elif not wrap_lon and rx_new - rx > 1:
                # non-wrap jump to the grid edges: the unscanned column
                # ranges on each side as contiguous slices
                for cj2 in range(j_lo, j_hi + 1):
                    if ci - rx - 1 >= 0:
                        c_lo = ci - rx_new if ci - rx_new > 0 else 0
                        best, best_d2 = _gh_scan_row_range(
                            cj2, c_lo, ci - rx - 1, nx, gh_offsets, gh_node_ids,
                            node_xyz, xp, yp, zp, best, best_d2)
                    if ci + rx + 1 <= nx - 1:
                        c_hi = ci + rx_new if ci + rx_new < nx - 1 else nx - 1
                        best, best_d2 = _gh_scan_row_range(
                            cj2, ci + rx + 1, c_hi, nx, gh_offsets, gh_node_ids,
                            node_xyz, xp, yp, zp, best, best_d2)
            else:
                for r in range(rx + 1, rx_new + 1):
                    if wrap_lon:
                        c_left = (ci - r) % nx
                        two = (2 * r + 1 <= nx)   # else ci+r duplicates ci-r
                        c_right = (ci + r) % nx
                        for cj2 in range(j_lo, j_hi + 1):
                            best, best_d2 = _gh_scan_cell(
                                cj2 * nx + c_left, gh_offsets, gh_node_ids,
                                node_xyz, xp, yp, zp, best, best_d2)
                            if two:
                                best, best_d2 = _gh_scan_cell(
                                    cj2 * nx + c_right, gh_offsets, gh_node_ids,
                                    node_xyz, xp, yp, zp, best, best_d2)
                    else:
                        for c2 in (ci - r, ci + r):
                            if c2 < 0 or c2 > nx - 1:
                                continue
                            for cj2 in range(j_lo, j_hi + 1):
                                best, best_d2 = _gh_scan_cell(
                                    cj2 * nx + c2, gh_offsets, gh_node_ids,
                                    node_xyz, xp, yp, zp, best, best_d2)
        # 2. new row pairs ry+1..ry_new over the NEW column range (slices)
        for r in range(ry + 1, ry_new + 1):
            for cj2 in (cj - r, cj + r):
                if cj2 < 0 or cj2 > ny - 1:
                    continue
                best, best_d2 = _gh_scan_row_window(
                    cj2, ci, rx_new, nx, wrap_lon, gh_offsets, gh_node_ids,
                    node_xyz, xp, yp, zp, best, best_d2)
        rx = rx_new
        ry = ry_new


@njit(parallel=True, cache=True)
def _grid_hash_nearest_batch(
    P: int, lons: np.ndarray, lats: np.ndarray,
    gh_offsets: np.ndarray, gh_node_ids: np.ndarray,
    cell_size: float, lon_min: float, lat_min: float,
    nx: int, ny: int, wrap_lon: bool,
    nodes_lon: np.ndarray, nodes_lat: np.ndarray, node_xyz: np.ndarray,
    out: np.ndarray, exact: bool, far_rows: int,
):
    """Batch nearest-node query via grid hash.  Parallel over particles.
    ``exact`` runs the in-kernel exact search instead of the plain 3x3
    lookup — the SAME function the fused kernels anchor with under
    ``mesh.exact_nearest``, so the batch (unfused) and fused paths agree
    bit for bit, exact ties included (review round 2, 2026-09-12; a
    KD-tree heal broke ties in a different order)."""
    for i in prange(P):
        if exact:
            out[i] = _grid_hash_nearest_exact(
                lons[i], lats[i],
                gh_offsets, gh_node_ids,
                cell_size, lon_min, lat_min,
                nx, ny, wrap_lon,
                nodes_lon, nodes_lat, node_xyz, far_rows,
            )
        else:
            out[i] = _grid_hash_nearest_3x3(
                lons[i], lats[i],
                gh_offsets, gh_node_ids,
                cell_size, lon_min, lat_min,
                nx, ny, wrap_lon,
                nodes_lon, nodes_lat, node_xyz,
            )


def find_nearest_nodes(mesh: Mesh,
                       lons: np.ndarray,
                       lats: np.ndarray) -> np.ndarray:
    """Find nearest mesh node for each query point.

    Uses grid hash (Numba prange) when available, falls back to KD-tree.

    Parameters
    ----------
    mesh : Mesh
        Mesh with search structures built (call ``build_search`` first).
    lons, lats : np.ndarray
        Query point coordinates in degrees, shape (P,).

    Returns
    -------
    np.ndarray
        Nearest node indices, shape (P,), dtype int32.

    Raises
    ------
    RuntimeError
        If ``build_search`` has not been called.
    """
    # Prefer grid hash (Numba-compatible, parallel)
    if mesh._gh_offsets is not None and HAS_NUMBA:
        node_xyz = _require_node_xyz(mesh)
        lons = np.asarray(lons, dtype=np.float64)
        lats = np.asarray(lats, dtype=np.float64)
        P = lons.shape[0]
        out = np.empty(P, dtype=np.int32)
        _grid_hash_nearest_batch(
            P, lons, lats,
            mesh._gh_offsets, mesh._gh_node_ids,
            mesh._gh_cell_size, mesh._gh_lon_min, mesh._gh_lat_min,
            mesh._gh_nx, mesh._gh_ny, mesh._gh_wrap_lon,
            mesh.nodes_lon, mesh.nodes_lat, node_xyz,
            out, bool((mesh.metadata or {}).get("exact_nearest", False)),
            int(mesh._gh_far_rows),
        )
        # Grid-hash miss: every cell of the 3x3 window empty -> -1 (under the
        # exact_nearest guard the in-kernel search never misses on a non-empty
        # mesh: it widens to the whole grid if it must).  Never
        # happens on quasi-uniform-in-lon/lat meshes (FESOM in-domain), but
        # DOES on strongly anisotropic node layouts — e.g. HEALPix polar
        # rings, whose longitude gaps (90deg/ring) dwarf the auto cell size
        # at high nside — and can for far off-domain queries.  A -1 anchor
        # is not a valid contract downstream (node_to_elems[-1] wraps
        # Python-style into the LAST node's row — silently wrong scan), so
        # fall back to the exact KD-tree for the missed queries only;
        # results are byte-identical whenever the grid hash succeeds.
        if (out < 0).any():
            miss = np.flatnonzero(out < 0)
            _ensure_kdtree(mesh)
            if mesh._tree_cartesian:
                pts = _lonlat_to_xyz(lons[miss], lats[miss])
            else:
                pts = np.column_stack((lons[miss], lats[miss]))
            _, idx = mesh._node_tree.query(pts, k=1)
            out[miss] = np.asarray(idx, dtype=np.int32)
        return out

    # Fallback: KD-tree (lazy build on first access)
    _ensure_kdtree(mesh)
    if mesh._tree_cartesian:
        pts = _lonlat_to_xyz(lons, lats)
    else:
        pts = np.column_stack((np.asarray(lons, dtype=np.float64),
                               np.asarray(lats, dtype=np.float64)))
    _, idx = mesh._node_tree.query(pts, k=1)
    return np.asarray(idx, dtype=np.int32)


@njit(cache=True)
def _project_to_local_xy(lon_nodes: np.ndarray, lat_nodes: np.ndarray,
                          lon_p: float, lat_p: float):
    """Project polygon nodes and a point to local Cartesian (meters).

    Uses dateline-safe longitude differences and projects relative to
    the polygon centroid.
    """
    # Seam gate: a cell whose raw lon span exceeds 180 deg straddles the
    # antimeridian; the raw-mean lon0 then lands ~180 deg away and the
    # wrapped vertex deltas split around +/-180, projecting the polygon to
    # garbage that rejects its own interior.  Anchor the centroid to the
    # first vertex (wrapped-delta mean) ONLY in that case — every
    # downstream delta is already wrapped vs lon0, so non-seam cells keep
    # the original raw-mean arithmetic byte-for-byte (branch contract).
    n = lon_nodes.shape[0]
    lon_min = lon_nodes[0]
    lon_max = lon_nodes[0]
    for k in range(n):
        if lon_nodes[k] < lon_min:
            lon_min = lon_nodes[k]
        if lon_nodes[k] > lon_max:
            lon_max = lon_nodes[k]
    if lon_max - lon_min > 180.0:
        ref = lon_nodes[0]
        dsum = 0.0
        for k in range(n):
            dsum += ((lon_nodes[k] - ref + 180.0) % 360.0) - 180.0
        lon0 = ref + dsum / n
    else:
        lon0 = np.mean(lon_nodes)
    lat0 = np.mean(lat_nodes)
    cos_lat0 = np.cos(lat0 * DEG2RAD)

    dlon_n = ((lon_nodes - lon0 + 180.0) % 360.0) - 180.0
    dlat_n = lat_nodes - lat0
    dlon_p = ((lon_p - lon0 + 180.0) % 360.0) - 180.0
    dlat_p = lat_p - lat0

    # Convert to meters
    x_n = dlon_n * DEG2RAD * R_EARTH_STANDARD * cos_lat0
    y_n = dlat_n * DEG2RAD * R_EARTH_STANDARD
    x_p = dlon_p * DEG2RAD * R_EARTH_STANDARD * cos_lat0
    y_p = dlat_p * DEG2RAD * R_EARTH_STANDARD

    return x_n, y_n, x_p, y_p


@njit(cache=True)
def _barycentric_weights_tri(px: float, py: float,
                              tri_x: np.ndarray, tri_y: np.ndarray) -> np.ndarray:
    """Compute barycentric weights for a point in a triangle.

    Returns array of 3 weights.  If the triangle is degenerate,
    returns [-1, -1, -1].
    """
    ax, ay = tri_x[0], tri_y[0]
    bx, by = tri_x[1], tri_y[1]
    cx, cy = tri_x[2], tri_y[2]

    denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(denom) < _AREA_TOL:
        return np.array([-1.0, -1.0, -1.0])

    w1 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / denom
    w2 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / denom
    w3 = 1.0 - w1 - w2
    return np.array([w1, w2, w3])


@njit(cache=True)
def _polygon_contains_bool(lon_nodes, lat_nodes, lon_p, lat_p):
    """Containment TEST only — no weights computed.

    Identical accept/reject semantics to ``_polygon_contains`` (same
    projection, same fan triangulation, same ``_BARY_EPS``), used by the
    hot containment path (``_element_contains``) where the weights are
    discarded.  ``_polygon_contains`` (with Wachspress weights) remains
    the API for callers that consume weights.
    """
    n = lon_nodes.shape[0]
    if n < 3:
        return False

    x_n, y_n, px, py = _project_to_local_xy(lon_nodes, lat_nodes, lon_p, lat_p)

    if n == 3:
        w = _barycentric_weights_tri(px, py, x_n, y_n)
        return bool(np.all(w >= _BARY_EPS))

    # Quad: fan from vertex 0 — containment TEST only (exact for convex
    # polygons), mirroring _polygon_contains's accept loop without the
    # Wachspress weight solve that the caller would discard.
    for i in range(1, n - 1):
        idx = np.array([0, i, i + 1], dtype=np.int32)
        w = _barycentric_weights_tri(px, py, x_n[idx], y_n[idx])
        if np.all(w >= _BARY_EPS):
            return True

    return False


@njit(cache=True)
def _element_contains(
    c: int,
    lon_p: float,
    lat_p: float,
    elem_nodes: np.ndarray,
    nodes_lon: np.ndarray,
    nodes_lat: np.ndarray,
) -> bool:
    """Test whether element ``c`` contains the point (bbox prefilter +
    fan-triangle sign test; no weights are computed)."""
    nodes = elem_nodes[c]
    mask = nodes >= 0
    if nodes.shape[0] == 4 and nodes[3] == nodes[0] and nodes[0] >= 0:
        mask[3] = False

    n_valid = 0
    for v in mask:
        if v:
            n_valid += 1
    if n_valid < 3:
        return False

    valid = np.zeros(n_valid, dtype=np.int32)
    idx = 0
    for j in range(nodes.shape[0]):
        if mask[j]:
            valid[idx] = nodes[j]
            idx += 1

    lon_n = nodes_lon[valid]
    lat_n = nodes_lat[valid]

    # Quick bounding-box check (dateline-safe for longitude).  Anchor on
    # the first vertex and run the whole bbox in WRAPPED-delta space: a
    # raw mean of [179.8, -179.8, ...] collapses to ~0 (centroid 180 deg
    # away) AND the raw min/max span the seam, so a seam-straddling cell
    # would reject every interior point.
    # SOUNDNESS INVARIANT: `_gh_elements_covered` (the grid-hash density
    # certificate) rasters exactly THIS first-valid-vertex wrapped-delta
    # bbox — any point this prefilter accepts lies inside the certified
    # cell range.  Re-anchoring this bbox (e.g. on the centroid) without
    # updating the raster breaks the certificate's "contained => covered
    # cell" theorem (review 2026-08-16; pinned by
    # test_fused_bary_tinterp.py).
    lon_ref = lon_n[0]
    dlon_n = ((lon_n - lon_ref + 180.0) % 360.0) - 180.0
    dlon_p = ((lon_p - lon_ref + 180.0) % 360.0) - 180.0
    if dlon_p > np.max(dlon_n) or dlon_p < np.min(dlon_n):
        return False
    if lat_p > np.max(lat_n) or lat_p < np.min(lat_n):
        return False

    return _polygon_contains_bool(lon_n, lat_n, lon_p, lat_p)


@njit(parallel=True, cache=True)
def _loop_find_containing_elements(
    P: int, lons: np.ndarray, lats: np.ndarray, nn_nodes: np.ndarray,
    node_to_elems_count: np.ndarray, node_to_elems: np.ndarray,
    elem_nodes: np.ndarray, nodes_lon: np.ndarray, nodes_lat: np.ndarray,
    elem_ids: np.ndarray, in_domain: np.ndarray
):
    # Delegates to ``_find_containing_element_local`` so the batch and
    # single-particle paths share one implementation (incl. the 2-ring
    # fallback for irregular meshes).
    for i in prange(P):
        eid, ok = _find_containing_element_local(
            lons[i], lats[i], int(nn_nodes[i]),
            node_to_elems, node_to_elems_count,
            elem_nodes, nodes_lon, nodes_lat,
        )
        if ok:
            elem_ids[i] = eid
            in_domain[i] = True


def find_containing_elements(mesh: Mesh,
                              lons: np.ndarray,
                              lats: np.ndarray,
                              nn_nodes: np.ndarray
                              ) -> Tuple[np.ndarray, np.ndarray]:
    """Find the containing element for each particle.

    Searches elements adjacent to the nearest node.  Falls back to
    marking the particle as outside if no containing element is found.

    Parameters
    ----------
    mesh : Mesh
    lons, lats : np.ndarray
        Particle positions, shape (P,).
    nn_nodes : np.ndarray
        Nearest-node indices from ``find_nearest_nodes``, shape (P,).

    Returns
    -------
    elem_ids : np.ndarray
        Containing element index for each particle, shape (P,).
        Set to -1 if outside domain.
    in_domain : np.ndarray
        Boolean mask, True if a containing element was found.
    """
    P = lons.shape[0]
    elem_ids = np.full(P, -1, dtype=np.int32)
    in_domain = np.zeros(P, dtype=np.bool_)
    
    if HAS_NUMBA:
        _loop_find_containing_elements(
            P, lons, lats, nn_nodes,
            mesh.node_to_elems_count, mesh.node_to_elems,
            mesh.elem_nodes, mesh.nodes_lon, mesh.nodes_lat,
            elem_ids, in_domain
        )
    else:
        # Fallback to python loops (omitted here for brevity, typically would match the numba implementation)
        _loop_find_containing_elements(
            P, lons, lats, nn_nodes,
            mesh.node_to_elems_count, mesh.node_to_elems,
            mesh.elem_nodes, mesh.nodes_lon, mesh.nodes_lat,
            elem_ids, in_domain
        )

    return elem_ids, in_domain


@njit(cache=True)
def _find_containing_element_local(
    lon_p: float,
    lat_p: float,
    nn_node: int,
    node_to_elems: np.ndarray,
    node_to_elems_count: np.ndarray,
    elem_nodes: np.ndarray,
    nodes_lon: np.ndarray,
    nodes_lat: np.ndarray,
) -> tuple[int, bool]:
    """Single-particle domain check: find the containing element around a node.

    Scans the elements adjacent to ``nn_node`` (1-ring) first.  On a miss
    it falls back to the 2-ring — the elements adjacent to every vertex
    of the 1-ring elements.  On irregular (e.g. jittered) triangulations
    the nearest node to a point is not always a vertex of the containing
    element, so the 1-ring scan alone produces false OUTSIDE verdicts
    (see tests/test_jitter_regression.py).  The fallback only runs on the
    rare 1-ring miss, so the common path stays as cheap as before.

    Known limitation: on extremely distorted meshes (node perturbation
    approaching half the grid spacing) the containing element can lie
    beyond the 2-ring; an element-adjacency walk would be needed for
    full generality.

    Returns ``(elem_id, in_domain)``.
    """
    count = int(node_to_elems_count[nn_node])
    if count == 0:
        return -1, False

    # --- Pass 1: elements adjacent to the nearest node (1-ring) ---------
    for k in range(count):
        c = int(node_to_elems[nn_node, k])
        if c < 0:
            continue
        if _element_contains(c, lon_p, lat_p, elem_nodes,
                             nodes_lon, nodes_lat):
            return c, True

    # --- Pass 2: 2-ring fallback ----------------------------------------
    # Scan the elements adjacent to every vertex of every 1-ring element.
    # Duplicate element checks are accepted (this path only runs on the
    # rare 1-ring miss) — no fixed-size scratch buffer that could
    # silently truncate on high-valence nodes.
    for k in range(count):
        e = int(node_to_elems[nn_node, k])
        if e < 0:
            continue
        for j in range(elem_nodes.shape[1]):
            v = int(elem_nodes[e, j])
            if v < 0 or v == nn_node:
                continue
            count_v = int(node_to_elems_count[v])
            for kk in range(count_v):
                c = int(node_to_elems[v, kk])
                if c < 0:
                    continue
                # Skip elements already tested in pass 1: those are
                # exactly the elements that have nn_node as a vertex.
                touches_nn = False
                for jj in range(elem_nodes.shape[1]):
                    if int(elem_nodes[c, jj]) == nn_node:
                        touches_nn = True
                        break
                if touches_nn:
                    continue
                if _element_contains(c, lon_p, lat_p, elem_nodes,
                                     nodes_lon, nodes_lat):
                    return c, True

    return -1, False


@njit(cache=True)
def build_node_to_elems(n_nodes: int, elem_nodes: np.ndarray):
    """Build node-to-element adjacency from element connectivity.

    Parameters
    ----------
    n_nodes : int
        Total number of nodes.
    elem_nodes : np.ndarray
        Element connectivity, shape (E, max_verts), -1 padded.

    Returns
    -------
    node_to_elems : np.ndarray
        Shape (N, max_conn), -1 padded.
    node_to_elems_count : np.ndarray
        Shape (N,).
    """
    n_elems = elem_nodes.shape[0]
    max_verts = elem_nodes.shape[1]

    # First pass: count
    counts = np.zeros(n_nodes, dtype=np.int32)
    for e in range(n_elems):
        seen = set()
        for v in range(max_verts):
            n = elem_nodes[e, v]
            if n < 0 or n in seen:
                continue
            seen.add(n)
            counts[n] += 1

    max_conn = int(counts.max()) if n_nodes > 0 else 0
    node_to_elems = np.full((n_nodes, max_conn), -1, dtype=np.int32)
    fill = np.zeros(n_nodes, dtype=np.int32)

    # Second pass: fill
    for e in range(n_elems):
        seen = set()
        for v in range(max_verts):
            n = elem_nodes[e, v]
            if n < 0 or n in seen:
                continue
            seen.add(n)
            node_to_elems[n, fill[n]] = e
            fill[n] += 1

    return node_to_elems, counts


#: relative corner-quality floor for the load-time convexity check: a corner
#: cross-product below this fraction of the element scale is "flat" —
#: indistinguishable from degenerate for the product-form Wachspress weights
#: (docs/interpolation.md §7: the safety margin over the containment
#: tolerance is proportional to the worst normalized corner quality).
_QUAD_CONVEXITY_TOL = 1e-9


def find_nonconvex_quads(elem_nodes: np.ndarray,
                         nodes_lon: np.ndarray,
                         nodes_lat: np.ndarray) -> np.ndarray:
    """Ids of quad elements violating the convexity mesh contract.

    The product-form Wachspress weights (guard-free since 2026-07) assume
    every quad is strictly convex and non-degenerate — a violating quad
    silently produces NaN or garbage vertex weights.  This one-time O(E)
    vectorized check lets readers fail LOUD at load instead.

    A row is a *quad* only when it has 4 valid, distinct vertices (the
    FESOM-C tri encodings — ``-1`` pad or repeated first vertex — are
    skipped, matching the kernels' ring compaction).  A quad is flagged
    when its four corner cross-products (in a seam-safe local metric,
    longitudes anchored to the first vertex by wrapped deltas) are not all
    of one sign, or any corner is flat below a relative tolerance
    (collinear/degenerate).  Winding-agnostic: CW quads pass.

    Parameters
    ----------
    elem_nodes : np.ndarray, shape (E, max_verts)
        0-based connectivity, -1 padded.
    nodes_lon, nodes_lat : np.ndarray, shape (N,)
        Node coordinates in degrees.

    Returns
    -------
    np.ndarray
        Sorted int64 ids of the offending quad elements (empty = contract
        holds).
    """
    en = np.asarray(elem_nodes)
    if en.shape[0] == 0 or en.shape[1] < 4:
        return np.empty(0, dtype=np.int64)
    q = en[:, :4]
    is_quad = ((q >= 0).all(axis=1)
               & (q[:, 3] != q[:, 0]) & (q[:, 1] != q[:, 0])
               & (q[:, 2] != q[:, 0]) & (q[:, 2] != q[:, 1])
               & (q[:, 3] != q[:, 1]) & (q[:, 3] != q[:, 2]))
    if not is_quad.any():
        return np.empty(0, dtype=np.int64)
    ids = np.flatnonzero(is_quad)
    v = q[ids]                                  # (Q, 4)
    lon = np.deg2rad(np.asarray(nodes_lon, dtype=np.float64)[v])
    lat = np.deg2rad(np.asarray(nodes_lat, dtype=np.float64)[v])
    # Tangent-plane projection via 3D unit vectors (review 2026-07-05: a
    # lon/lat chart anchored on vertex 0 is not topology-preserving for
    # cells spanning >180 deg from the anchor — legitimate near the pole,
    # where cos(lat) also collapses the x-scale).  3D is seam- AND
    # pole-proof: centroid direction C, east/north basis in the tangent
    # plane at C (x-axis fallback when C is polar), vertices projected.
    cl = np.cos(lat)
    V3 = np.stack((cl * np.cos(lon), cl * np.sin(lon), np.sin(lat)),
                  axis=-1)                       # (Q, 4, 3)
    C = V3.mean(axis=1)
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    # e_east = normalize(z_hat x C); degenerate (polar centroid) -> use
    # x_hat x C instead.
    zxC = np.stack((-C[:, 1], C[:, 0], np.zeros(len(C))), axis=-1)
    nrm = np.linalg.norm(zxC, axis=1, keepdims=True)
    polar = (nrm[:, 0] < 1e-9)
    if polar.any():
        xxC = np.stack((np.zeros(len(C)), -C[:, 2], C[:, 1]), axis=-1)
        zxC[polar] = xxC[polar]
        nrm = np.linalg.norm(zxC, axis=1, keepdims=True)
    e1 = zxC / nrm
    e2 = np.cross(C, e1)
    x = np.einsum("qvk,qk->qv", V3, e1)
    y = np.einsum("qvk,qk->qv", V3, e2)
    # Corner cross products z_k = (v_{k+1}-v_k) x (v_{k+2}-v_{k+1}).
    ex = np.roll(x, -1, axis=1) - x
    ey = np.roll(y, -1, axis=1) - y
    cross = ex * np.roll(ey, -1, axis=1) - ey * np.roll(ex, -1, axis=1)
    scale = (ex * ex + ey * ey).max(axis=1)     # ~ (element edge)^2
    flat = np.abs(cross) <= _QUAD_CONVEXITY_TOL * scale[:, None]
    sign_ok = (cross > 0).all(axis=1) | (cross < 0).all(axis=1)
    bad = ~sign_ok | flat.any(axis=1)
    return np.sort(ids[bad]).astype(np.int64)
