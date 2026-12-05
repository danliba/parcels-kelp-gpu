"""Host side of the GPU parity API and the step statics (MERGE_SPEC v1.47 DM2, v1.48 FK1-FK6).

``build_step_mesh`` = the CPU build + one bit-for-bit upload of every static the kernels read (FK5);
``find_elements`` and ``kelp_rk4_step`` upload, launch and download inside the call, with the CPU's refusals. No
module-level CUDA call (v1.53 CX2).
"""
from __future__ import annotations

import numpy as np

from . import _context
from . import _kernels as _K
from . import _ledger


def upload(a, tag):
    """One ledger allocation (v1.51 AS4) and a bit-for-bit H2D copy of the host array ``a``."""
    a = np.ascontiguousarray(a)
    d = _ledger.device_alloc(a.shape if a.ndim else (1,), a.dtype, tag)
    d.copy_to_device(a.reshape(d.shape))
    return d


class DeviceStatics:
    """Device copies of the step statics (FK5), uploaded once, bit for bit, through the ledger (tag "static")."""

    ARRAYS = (
        # (name, attribute path on the CPU _Statics, dtype of the kernel signature)
        ("gh_offsets", "hash_mesh._gh_offsets", np.int32), ("gh_node_ids", "hash_mesh._gh_node_ids", np.int32),
        ("nodes_lon", "hash_mesh.nodes_lon", np.float64), ("nodes_lat", "hash_mesh.nodes_lat", np.float64),
        ("node_xyz", "hash_mesh._node_xyz", np.float64), ("node_to_elems", "hash_mesh.node_to_elems", np.int32),
        ("node_to_elems_count", "hash_mesh.node_to_elems_count", np.int32),
        ("elem_nodes", "hash_mesh.elem_nodes", np.int32), ("corners", "corners", np.int32),
        ("elem_ji", "elem_ji", np.int64), ("nlev_e", "nlev_e", np.int32), ("e2u_f", "e2u_f", np.float64),
        ("e1v_f", "e1v_f", np.float64), ("area_f", "area_f", np.float64), ("zw", "zw", np.float64),
        ("e3b_f", "e3b_f", np.float64), ("kbu_f", "kbu_f", np.int32), ("e3u_f", "e3u_f", np.float64),
        ("kbv_f", "kbv_f", np.int32), ("e3v_f", "e3v_f", np.float64), ("nlev_raster", "nlev_raster", np.int32),
    )

    def __init__(self, st):
        hm = st.hash_mesh
        if hm._gh_offsets is None or hm._node_xyz is None or not (hm.metadata or {}).get("exact_nearest", False):
            raise ValueError("build_step_mesh: the CPU search structure has no exact grid hash (exact_nearest)")
        if st.e2u_f.size == 0 or st.zw.size == 0:
            raise ValueError("build_step_mesh: the GPU step needs e2u / e1v widths and zw (3-D C-grid path)")
        self.arrays, self.host, self.nbytes = {}, {}, {}
        for name, path, dtype in self.ARRAYS:
            obj = st
            for part in path.split("."):
                obj = getattr(obj, part)
            a = np.ascontiguousarray(obj)
            if a.dtype != np.dtype(dtype):
                raise ValueError(f"build_step_mesh: static {name} has dtype {a.dtype}, the kernel expects "
                                 f"{np.dtype(dtype).name}")
            self.host[name] = a
            self.arrays[name] = upload(a, "static")
            self.nbytes[name] = int(a.nbytes)
        self.cell_size = float(hm._gh_cell_size)
        self.lon_min = float(hm._gh_lon_min)
        self.lat_min = float(hm._gh_lat_min)
        self.gnx = int(hm._gh_nx)
        self.gny = int(hm._gh_ny)
        self.wrap_lon = bool(hm._gh_wrap_lon)
        self.far_rows = int(hm._gh_far_rows)
        self.nx = int(st.nx)
        self.ny = int(st.ny)
        self.K = int(st.zw.shape[0]) - 1

    def search_args(self):
        a = self.arrays
        return (a["gh_offsets"], a["gh_node_ids"], self.cell_size, self.lon_min, self.lat_min, self.gnx, self.gny,
                self.wrap_lon, self.far_rows, a["nodes_lon"], a["nodes_lat"], a["node_xyz"], a["node_to_elems"],
                a["node_to_elems_count"], a["elem_nodes"])

    def cgrid_args(self):
        a = self.arrays
        return (a["corners"], a["elem_ji"], a["nlev_e"], self.nx, a["e2u_f"], a["e1v_f"], a["area_f"], a["zw"],
                a["e3b_f"], a["kbu_f"], a["e3u_f"], a["kbv_f"], a["e3v_f"], a["nlev_raster"])


class PW5Tables:
    """The PW5 per-cell tables (MERGE_SPEC v1.76 PW5; P5-B3a) of one GPU StepMesh: ``node_sc``, ``elem_geom`` and
    ``elem_n`` (see ``_nemo``), built once on the device from the uploaded statics by the device module's table kernels
    (``_pw5_node_kernel``, ``_pw5_elem_kernel``), which call the very device functions that held these expressions in
    the step. One ledger allocation per table, tag "static" (AS1, AS4 (1)); their bytes are in the plan's statics
    (``parcels.gpu.backend._registry.pw5_table_bytes``, checked here). Held by the StepMesh (attribute ``pw5``),
    outside ``StepMesh.search``: FK5's uploaded statics are the CPU arrays bit for bit, these are derived."""

    NAMES = ("node_sc", "elem_geom", "elem_n")

    def __init__(self, dev):
        from numba import cuda

        from parcels.gpu.backend import _registry

        nemo = _K.device_module()
        a = dev.arrays
        n_nodes = int(dev.host["nodes_lat"].shape[0])
        n_elem = int(dev.host["elem_nodes"].shape[0])
        shapes = nemo.pw5_table_shapes(n_nodes, n_elem)
        if tuple(shapes) != self.NAMES:
            raise ValueError(f"PW5Tables: the device module's tables are {tuple(shapes)}, expected {self.NAMES}")
        self.arrays = {name: _ledger.device_alloc(shape, dtype, "static") for name, (shape, dtype) in shapes.items()}
        self.nbytes = {name: int(arr.nbytes) for name, arr in self.arrays.items()}
        planned = _registry.pw5_table_bytes(n_nodes, n_elem)
        if {f"pw5.{k}": v for k, v in self.nbytes.items()} != planned:
            raise ValueError(f"PW5Tables: table bytes {self.nbytes} differ from the plan's {planned} (AS1)")
        st = cuda.default_stream()
        bs = _K.BLOCK_SIZE
        _context.live_kernel(nemo._pw5_node_kernel)[(n_nodes + bs - 1) // bs, bs, st](
            a["nodes_lat"], self.arrays["node_sc"])
        _context.live_kernel(nemo._pw5_elem_kernel)[(n_elem + bs - 1) // bs, bs, st](
            a["elem_nodes"], a["nodes_lon"], a["nodes_lat"], self.arrays["elem_geom"], self.arrays["elem_n"])
        st.synchronize()            # once, at build_step_mesh: every later stream sees complete tables

    def args(self):
        """(node_sc, elem_geom, elem_n): the tables in the order of the device module's ``table_types()``."""
        return tuple(self.arrays[n] for n in self.NAMES)


def device_statics(mesh):
    dev = getattr(getattr(mesh, "search", None), "device", None)
    if not isinstance(dev, DeviceStatics):
        raise ValueError("the GPU step needs a StepMesh from parcels.gpu.cuda's build_step_mesh (device statics, FK5)")
    return dev


def device_tables(mesh):
    """The PW5 tables of a GPU StepMesh (``build_step_mesh``)."""
    tab = getattr(mesh, "pw5", None)
    if not isinstance(tab, PW5Tables):
        raise ValueError("the GPU step needs a StepMesh from parcels.gpu.cuda's build_step_mesh (PW5 tables)")
    return tab


def launch_step(kernel, n, args, block_size=None, max_chunk=None, stream=None, timings=None):
    """Launch the step kernel over the first n launch-list entries in chunks of at most max_chunk, ascending (FK1).
    ``args`` is the full argument tuple; its second and third entries (offset, count) are set per chunk."""
    from numba import cuda

    bs = int(_K.BLOCK_SIZE if block_size is None else block_size)
    mc = int(_K.MAX_CHUNK if max_chunk is None else max_chunk)
    if bs < 1 or mc < 1:
        raise ValueError(f"block_size and max_chunk must be >= 1, got {bs}, {mc}")
    st = stream if stream is not None else cuda.default_stream()
    if n > 0:
        kernel = _context.live_kernel(kernel)           # reload after a numba.cuda.close() (D-134 (2))
    off = 0
    while off < n:
        cnt = min(mc, n - off)
        if timings is not None:
            ev0, ev1 = cuda.event(), cuda.event()
            ev0.record(st)
        kernel[(cnt + bs - 1) // bs, bs, st](args[0], off, cnt, *args[3:])
        if timings is not None:
            ev1.record(st)
            timings.append((ev0, ev1))
        off += cnt


def stage_scalars(vel_next_present, dt_to_next, dt):
    """_stage_vels's refusals, then per stage (mode, alpha_c, beta_c) with its Python float expressions (FK4)."""
    if not vel_next_present:
        return (0, 0, 0, 0), (0.0, 0.0, 0.0, 0.0), (1.0, 1.0, 1.0, 1.0)
    if dt_to_next is None:
        raise ValueError("vel_next and dt_to_next must be provided together")
    if dt_to_next <= 0.0:
        raise ValueError(f"dt_to_next must be > 0, got {dt_to_next}")
    if dt > dt_to_next + 1e-9:
        raise ValueError(f"step endpoint past next snapshot: dt={dt:.6f}s > dt_to_next={dt_to_next:.6f}s")
    modes, al, be = [], [], []
    for c in _K.device_module()._CPU._A:
        alpha = c * dt / dt_to_next
        al.append(alpha)
        be.append(1.0 - alpha)
        modes.append(0 if alpha < 1e-12 else (1 if alpha > 1.0 - 1e-12 else 2))
    return tuple(modes), tuple(al), tuple(be)


def step_args(dev, tables, launch, eval_all, write_state, step_i, cols, recs, outer, alpha, beta, modes, salpha, sbeta,
              dt, time_dir, diag, want_diag=True):
    """The argument tuple of ``_kelp_step_kernel`` (order of ``_kernels.step_kernel_signature``); dev, tables = the
    StepMesh's DeviceStatics and PW5Tables; cols = (particle_id, lon, lat, z, kelp_status, failure_reason, slot_state,
    elem, state) device arrays."""
    return ((launch, 0, 0, int(eval_all), int(write_state), int(step_i)) + tuple(cols)
            + dev.search_args() + tables.args() + dev.cgrid_args() + tuple(recs)
            + (int(outer), float(alpha), float(beta)) + tuple(int(m) for m in modes)
            + tuple(float(a) for a in salpha) + tuple(float(b) for b in sbeta) + (float(dt), float(time_dir))
            + (bool(want_diag),) + tuple(diag))


def build_step_mesh(mesh):
    from parcels.gpu.step import _cpu

    sm = _cpu.build_step_mesh(mesh)
    sm.search.device = DeviceStatics(sm.search)
    # PW5: the tables are derived on the device, not uploaded, so they are held outside StepMesh.search (FK5); the
    # StepMesh dataclass is frozen, hence object.__setattr__ (its fields are unchanged)
    object.__setattr__(sm, "pw5", PW5Tables(sm.search.device))
    return sm


def find_elements(mesh, lon, lat):
    lon_a, lat_a = np.asarray(lon), np.asarray(lat)
    if lon_a.dtype != np.float64 or lat_a.dtype != np.float64 or lon_a.ndim != 1 or lon_a.shape != lat_a.shape:
        raise ValueError("find_elements: lon and lat must be 1-D float64 arrays of equal shape")
    dev = device_statics(mesh)
    tables = device_tables(mesh)
    out = np.full(lon_a.shape, -1, dtype=np.int64)
    idx = np.flatnonzero(np.isfinite(lon_a) & np.isfinite(lat_a))
    if idx.size == 0:
        return out
    dlon = upload(lon_a[idx], "parity")
    dlat = upload(lat_a[idx], "parity")
    dout = _ledger.device_alloc((idx.size,), np.int64, "parity")
    bs = _K.BLOCK_SIZE
    _context.live_kernel(_K.device_module()._find_elements_kernel)[(idx.size + bs - 1) // bs, bs](
        dlon, dlat, dout, *dev.search_args(), *tables.args())
    out[idx] = dout.copy_to_host()
    return out


def kelp_rk4_step(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next, dt, time_dir):
    from parcels.gpu.step import _cpu

    _st, dt_f, td = _cpu._check_inputs(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next,
                                       dt_to_next, dt, time_dir)
    modes, salpha, sbeta = stage_scalars(vel_next is not None, dt_to_next, dt_f)
    dev = device_statics(mesh)
    tables = device_tables(mesh)
    P = lon.shape[0]
    u_out, v_out, w_out = np.zeros(P), np.zeros(P), np.zeros(P)
    if P == 0 or not (kelp_status == _K.ALIVE).any():
        return u_out, v_out, w_out
    cols = (upload(np.full(P, -1, np.int64), "parity"), upload(lon, "parity"), upload(lat, "parity"),
            upload(z, "parity"), upload(kelp_status, "parity"), upload(failure_reason, "parity"),
            upload(np.full(P, _K.ACTIVE, np.uint8), "parity"), upload(elem, "parity"),
            upload(np.zeros(P, np.int32), "parity"))
    a = tuple(upload(np.ascontiguousarray(getattr(vel, c)).reshape(-1), "parity") for c in ("u", "v", "w"))
    n = a if vel_next is None else tuple(upload(np.ascontiguousarray(getattr(vel_next, c)).reshape(-1), "parity")
                                         for c in ("u", "v", "w"))
    recs = (a[0], a[0], n[0], a[1], a[1], n[1], a[2], a[2], n[2])
    diag = tuple(_ledger.device_alloc((P,), np.float64, "parity") for _ in range(3))
    launch = upload(np.arange(P, dtype=np.int32), "parity")
    # eval_all = 1: every ALIVE slot is evaluated (the CPU rule, no slot_state); write_state = 0 (no state column)
    args = step_args(dev, tables, launch, 1, 0, 0, cols, recs, 0, 0.0, 0.0, modes, salpha, sbeta, dt_f, td, diag)
    launch_step(_K.step_kernel(), P, args)
    lon[:] = cols[1].copy_to_host()
    lat[:] = cols[2].copy_to_host()
    z[:] = cols[3].copy_to_host()
    kelp_status[:] = cols[4].copy_to_host()
    failure_reason[:] = cols[5].copy_to_host()
    elem[:] = cols[7].copy_to_host()
    u_out[:] = diag[0].copy_to_host()
    v_out[:] = diag[1].copy_to_host()
    w_out[:] = diag[2].copy_to_host()
    return u_out, v_out, w_out
