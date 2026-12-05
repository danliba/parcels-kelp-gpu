"""Grid backend registry (contract v1 Phase 5 rows; MERGE_SPEC v1.75 GB1-GB4, GB8).

Implementation module ``parcels.gpu.backend._registry`` bound into ``parcels.gpu.backend.interfaces`` (MERGE_SPEC v1.8,
v1.27, v1.47 DM6). It defines every contract name itself and never imports ``parcels.gpu.backend.interfaces``. It is the ONE module
that imports grid-specific code (GB4); the run loop, storage, RNG, output, checkpoints and the front end reach the grid only
through the ``GridBackend`` of the set (``run.backend``).

Everything grid-specific is imported lazily, inside ``resolve_grid_backend`` and the functions below: importing this module pulls
in the standard library and NumPy only, makes no CUDA call and imports neither ``numba.cuda`` nor ``parcels.gpu.cuda`` (CX1). The
device module named by ``GridBackend.device_module`` is imported only by ``device_module_of`` (GPU path).

The "nemo" backend adds no arithmetic: each callable is the existing bound function of the public interfaces modules (GB2).

HOOK FOR P5-B1 (parcels.gpu.cuda._nemo, MERGE_SPEC v1.75 GB5). ``GridBackend.device_module`` is the string
"parcels.gpu.cuda._nemo". The step-kernel factory of parcels.gpu.cuda._step takes that module as its argument; the host side
hands it over like this: ``parcels.gpu.device._device._GpuSet.backend`` is the set's ``GridBackend`` and
``parcels.gpu.backend._registry.device_module_of(gpu.backend)`` imports the named module (GPU path only, CX1). Until P5-B1's
module exists the string names a module that is not yet importable and nothing calls ``device_module_of``: the registry still
points at the existing device functions of parcels.gpu.cuda._step / _wdev, which the unchanged run path uses.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Callable

import numpy as np

NEMO_DEVICE_MODULE = "parcels.gpu.cuda._nemo"          # GB5: the module of the NEMO grid device functions (P5-B1's)


@dataclass(frozen=True)
class GridBackend:
    """The grid-specific functions of one grid family (MERGE_SPEC v1.75 GB1, GB2); the fields are documented in
    ``parcels.gpu.backend.interfaces.GridBackend``."""

    name: str
    detect: Callable
    convert_mesh: Callable
    build_step_mesh: Callable
    find_elements: Callable
    cpu_step: Callable
    record_shape: Callable
    static_bytes: Callable
    velocity_payload: Callable
    read_record_host: Callable
    derive_w: Callable
    device_module: str


@dataclass(frozen=True)
class ElementLookup:
    """Where positions lie in a set's grid (MERGE_SPEC v1.75 GB8); the fields are documented in
    ``parcels.gpu.backend.interfaces.ElementLookup``."""

    elem: np.ndarray
    dry_ring: np.ndarray
    j: np.ndarray
    i: np.ndarray
    k: np.ndarray
    partial_bottom: np.ndarray


# ----------------------------------------------------------------------------------------- the NEMO backend's own helpers
#: The search-structure arrays FK5 uploads (MERGE_SPEC v1.51 AS1); moved here from parcels.gpu.device._device (GB1 (2): the
#: search structure is grid-specific). Values are unchanged.
_STATIC_PATHS = (
    "hash_mesh._gh_offsets", "hash_mesh._gh_node_ids", "hash_mesh.nodes_lon", "hash_mesh.nodes_lat", "hash_mesh._node_xyz",
    "hash_mesh.node_to_elems", "hash_mesh.node_to_elems_count", "hash_mesh.elem_nodes", "corners", "elem_ji", "nlev_e",
    "e2u_f", "e1v_f", "area_f", "zw", "e3b_f", "kbu_f", "e3u_f", "kbv_f", "e3v_f", "nlev_raster")


def _nemo_record_shape(mesh) -> tuple[int, int, int]:
    """(K, ny, nx) of one forcing record of a converted mesh (MERGE_SPEC v1.19 B3, v1.50 RT1)."""
    K = int(np.asarray(mesh.e3t).shape[0])
    ny, nx = (int(a) for a in np.asarray(mesh.nlev).shape)
    return K, ny, nx


#: The PW5 per-cell tables built on the device at build_step_mesh (MERGE_SPEC v1.76 PW5, AS1; P5-B3a): name -> (row count
#: source, entries per row, bytes per entry). ``parcels.gpu.cuda._nemo.pw5_table_shapes`` gives the same shapes (checked when
#: the tables are allocated, ``parcels.gpu.cuda._parity.PW5Tables``).
PW5_TABLES = (("node_sc", "nodes", 2, 8), ("elem_geom", "elems", 22, 8), ("elem_n", "elems", 1, 4))


def pw5_table_bytes(n_nodes: int, n_elem: int) -> dict:
    """Plan key ("pw5.<table>") -> ``nbytes`` of the PW5 tables of a mesh of n_nodes nodes and n_elem elements."""
    rows = {"nodes": int(n_nodes), "elems": int(n_elem)}
    return {f"pw5.{name}": rows[src] * width * size for name, src, width, size in PW5_TABLES}


def _nemo_static_bytes(step_mesh) -> dict:
    """Array name -> ``nbytes`` of exactly the arrays FK5 uploads and the PW5 tables built on the device (v1.51 AS1: computed
    from the host step mesh before the upload; the ledger's "static" tag then equals the sum, AS4 (1)). Arrays of the search
    structure that FK5 does not upload (the element centres) are not counted."""
    search = getattr(step_mesh, "search", None)
    out: dict = {}
    for path in _STATIC_PATHS:
        obj = search
        for part in path.split("."):
            obj = getattr(obj, part)
        out[f"search.{path}"] = int(np.ascontiguousarray(obj).nbytes)
    hm = search.hash_mesh
    out.update(pw5_table_bytes(np.asarray(hm.nodes_lat).shape[0], np.asarray(hm.elem_nodes).shape[0]))
    return out


# ------------------------------------------------------------------------------------------------------------ the registry
_FACTORIES: dict = {}


def _build_nemo() -> GridBackend:
    from parcels.gpu import interfaces as gi
    from parcels.gpu.device import interfaces as di
    from parcels.gpu.step import interfaces as si
    from parcels.kelp import interfaces as ki
    from parcels.kelp.run import interfaces as ri

    return GridBackend(
        name="nemo",
        detect=ki.detect_layout,
        convert_mesh=ki.convert_mesh,
        build_step_mesh=si.build_step_mesh,
        find_elements=si.find_elements,
        cpu_step=si.kelp_rk4_step,
        record_shape=_nemo_record_shape,
        static_bytes=_nemo_static_bytes,
        velocity_payload=ri.velocity_payload,
        read_record_host=di.read_record_host,            # names the hook; the reader thread keeps its per-read module lookup (GB2)
        derive_w=gi.w_at_seam,
        device_module=NEMO_DEVICE_MODULE,
    )


_FACTORIES["nemo"] = _build_nemo                         # registration order = the order of grid_backend_names()


def grid_backend_names() -> tuple[str, ...]:
    """The registered backend names in registration order (MERGE_SPEC v1.75 GB2); Phase 5: ("nemo",)."""
    return tuple(_FACTORIES)


def resolve_grid_backend(layout: str) -> GridBackend:
    """The backend registered under the name ``layout`` (MERGE_SPEC v1.75 GB2, GB3): the grid family name, a string of
    ``grid_backend_names()``. Any other value -> ValueError naming it and the registered names. No CUDA call; no device module is
    imported."""
    names = grid_backend_names()
    if not isinstance(layout, str) or layout not in _FACTORIES:
        raise ValueError(f"unknown grid backend {layout!r}: the registered backends are {names!r} (MERGE_SPEC v1.75 GB2, GB3)")
    return _FACTORIES[layout]()                          # built at each call from the current module attributes (cheap, no cache)


def device_module_of(backend: GridBackend):
    """Import and return the device module named by ``backend.device_module`` (GPU path only, CX1; the hook of P5-B1's step-kernel
    factory argument, see the module docstring)."""
    return importlib.import_module(backend.device_module)


# ------------------------------------------------------------------------------------------------------ GB8 element lookup
def _check_arg(name: str, a) -> None:
    if not isinstance(a, np.ndarray) or a.dtype != np.float64 or a.ndim != 1:
        got = f"{type(a).__name__}" + (f" of dtype {a.dtype} and ndim {a.ndim}" if isinstance(a, np.ndarray) else "")
        raise ValueError(f"kelp_element_lookup: argument {name} must be a float64 numpy array of shape (P,), got {got} "
                         f"(MERGE_SPEC v1.75 GB8)")


def kelp_element_lookup(pset, lon: np.ndarray, lat: np.ndarray, z: np.ndarray) -> ElementLookup:
    """The element, dry-ring flag, T cell (k, j, i) and partial-bottom flag of each position in the grid of ``pset`` (MERGE_SPEC
    v1.75 GB8). See ``parcels.gpu.backend.interfaces.kelp_element_lookup`` for the rules. No CUDA call; nothing of the set is
    touched; deterministic."""
    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError(f"kelp_element_lookup: this ParticleSet has not run on the KELP path (no KELP run state yet; state "
                         f"{vars(pset).get('_execute_path')!r}; MERGE_SPEC v1.75 GB8)")
    for name, a in (("lon", lon), ("lat", lat), ("z", z)):
        _check_arg(name, a)
    if not (lon.shape == lat.shape == z.shape):
        raise ValueError(f"kelp_element_lookup: lon, lat and z must have equal lengths, got {lon.shape[0]}, {lat.shape[0]}, "
                         f"{z.shape[0]} (MERGE_SPEC v1.75 GB8)")
    backend = run.backend
    sm = run.host_step_mesh()                              # the run's host step mesh (cached), or an equal one built from the mesh
    mesh = run.mesh
    elem = np.asarray(backend.find_elements(sm, lon, lat), dtype=np.int64)
    found = elem >= 0
    safe = np.where(found, elem, 0)
    ji = np.asarray(sm.elem_ji, dtype=np.int64)
    dry_ring = elem >= int(sm.n_wet)
    j = np.where(found, ji[safe, 0], -1).astype(np.int64)
    i = np.where(found, ji[safe, 1], -1).astype(np.int64)

    nlev_all, zw, e3b_all = np.asarray(mesh.nlev), np.asarray(mesh.zw, dtype=np.float64), np.asarray(mesh.e3b, dtype=np.float64)
    jj, ii = np.maximum(j, 0), np.maximum(i, 0)
    nl = np.where(found & ~dry_ring, nlev_all[jj, ii], 0).astype(np.int64)
    finite = np.isfinite(z)
    valid = found & ~dry_ring & (nl >= 1) & finite
    zz = np.where(finite, z, 0.0)
    lev = np.minimum(nl - 1, np.maximum(0, np.searchsorted(zw, zz, side="right") - 1))
    k = np.where(valid, lev, -1).astype(np.int64)
    kc = np.maximum(k, 0)
    thick = zw[kc + 1] - zw[kc]
    partial = (k >= 0) & (k == nl - 1) & (e3b_all[jj, ii] < thick * (1.0 - 1e-4))
    return ElementLookup(elem=elem, dry_ring=np.asarray(dry_ring, dtype=bool), j=j, i=i, k=k, partial_bottom=np.asarray(partial, dtype=bool))
