"""Bodies of the device run API of ``parcels.gpu.cuda`` (MERGE_SPEC v1.47 DM4, HD1-HD3; v1.48 FK4; v1.49 DS1-DS7;
v1.50 RT1, RT5, RT9; v1.51 AS1, AS4). P4-B2c.

``_step`` defines the contract names and delegates here. This module holds no device code (no ``cuda.jit``): the step
is the merged fused kernel of ``_kernels`` (launched through ``_parity.launch_step``), the W of a record is computed by
``_record_w`` (the one binding point of the W device function, see there). Importing it imports no numba and creates
no CUDA context (v1.53 CX2); numba.cuda is imported inside the functions.

Transfers (DS6). Every device column is copied bit for bit by the driver (no arithmetic, no kernel). A slot subset is
copied as its runs of consecutive slots (one copy per run); a subset with more than ``MAX_RUNS`` runs is copied
through one host bounce buffer spanning its lowest to highest slot (D2H of the span, the subset slots patched on the
host, H2D of the span). Neither path allocates device memory, so the ledger stays equal to the plan (AS1, AS4).
Ordering: every transfer first waits for all launched work (``cuda.synchronize``, which covers the compute stream the
caller owns) and returns only after the copy has completed.
"""
from __future__ import annotations

import numpy as np

from . import _kernels as _K
from . import _ledger
from . import _parity as _P

# DS1: the device columns, their dtypes (== the host KelpParticleSoA's) and the allocate_soa values of a FREE slot
SOA_COLUMNS = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")
COLUMN_DTYPES = {"particle_id": np.dtype(np.int64), "lon": np.dtype(np.float64), "lat": np.dtype(np.float64),
                 "z": np.dtype(np.float64), "kelp_status": np.dtype(np.int8), "failure_reason": np.dtype(np.int8),
                 "slot_state": np.dtype(np.uint8), "elem": np.dtype(np.int32), "state": np.dtype(np.int32)}
FREE_VALUES = {"particle_id": -1, "lon": 0.0, "lat": 0.0, "z": 0.0, "kelp_status": 0, "failure_reason": 0,
               "slot_state": 0, "elem": -1, "state": 0}          # slot_state 0 == SlotState.FREE (checked at use)
MAX_RUNS = 32                     # a subset with more runs of consecutive slots goes through one bounce buffer


def _cuda():
    import parcels.gpu.cuda  # noqa: F401  (NumPy compatibility shim, DM7)
    from numba import cuda

    from . import _context

    _context.ensure_live_context()          # after a numba.cuda.close() of this process (P4-B2a2)
    return cuda


def _is_int(x) -> bool:
    return isinstance(x, (int, np.integer)) and not isinstance(x, bool)


# ============================================================================================ device SoA (DS1-DS6)
def allocate_device_soa(capacity):
    from parcels.kelp.run import interfaces as ri

    from ._step import DeviceSoA

    if not _is_int(capacity) or int(capacity) < 1:
        raise ValueError(f"allocate_device_soa: capacity must be an integer >= 1, got {capacity!r}")
    if int(ri.SlotState.FREE) != FREE_VALUES["slot_state"]:
        raise RuntimeError("allocate_device_soa: SlotState.FREE is not 0 (DS1 initial values)")
    cap = int(capacity)
    _cuda()
    cols = {}
    for name in SOA_COLUMNS:
        d = _ledger.device_alloc((cap,), COLUMN_DTYPES[name], "soa")
        d.copy_to_device(np.full(cap, FREE_VALUES[name], dtype=COLUMN_DTYPES[name]))
        cols[name] = d
    launch = _ledger.device_alloc((cap,), np.int32, "index")
    dsoa = DeviceSoA(launch_list=launch, n_list=0, **cols)
    dsoa._list_members = np.empty(0, dtype=np.int32)          # membership of the last uploaded launch list (DS3)
    _cuda().synchronize()
    return dsoa


def _check_transfer(dsoa, soa, slots, columns, what):
    """(columns, sorted unique slots or None) after every refusal of DS6; nothing is copied before this returns."""
    cap = int(dsoa.capacity)
    if columns is None:
        cols = SOA_COLUMNS
    else:
        if isinstance(columns, str):
            raise ValueError(f"{what}: columns must be a sequence of column names, got the string {columns!r}")
        cols = tuple(columns)
        bad = [c for c in cols if c not in COLUMN_DTYPES]
        if bad:
            raise ValueError(f"{what}: {bad} are not device columns (device columns: {list(SOA_COLUMNS)}; t_release and "
                             "user variables stay on the host, DS1)")
        cols = tuple(dict.fromkeys(cols))
    for c in cols:
        h = getattr(soa, c, None)
        if not isinstance(h, np.ndarray):
            raise ValueError(f"{what}: the host SoA has no array column {c!r}")
        if h.ndim != 1 or h.shape[0] != cap:
            raise ValueError(f"{what}: capacity mismatch: host column {c} has shape {h.shape}, the device SoA holds "
                             f"{cap} slots")
        if h.dtype != COLUMN_DTYPES[c]:
            raise ValueError(f"{what}: host column {c} has dtype {h.dtype}, the device column is {COLUMN_DTYPES[c]} "
                             "(no cast, DS1)")
    if slots is None:
        return cols, None
    s = np.asarray(slots)
    if s.ndim != 1 or not (np.issubdtype(s.dtype, np.integer) or s.size == 0):
        raise ValueError(f"{what}: slots must be a 1-D integer array, got {s.dtype} {s.shape}")
    s = s.astype(np.int64, copy=False)
    if s.size and (int(s.min()) < 0 or int(s.max()) >= cap):
        raise ValueError(f"{what}: slot indices must be in [0, {cap}), got min {int(s.min())}, max {int(s.max())}")
    return cols, np.unique(s)


def _runs(s):
    """(starts, ends) of the runs of consecutive values of the sorted unique slots s; ends exclusive."""
    br = np.flatnonzero(np.diff(s) != 1) + 1
    starts = s[np.concatenate(([0], br))]
    ends = s[np.concatenate((br - 1, [s.size - 1]))] + 1
    return starts, ends


def _upload_launch_list(dsoa, soa):
    """DS3: the slots with slot_state PENDING or ACTIVE (ascending) from the host mirror; uploaded only if the
    membership changed (activation PENDING -> ACTIVE does not change it)."""
    from parcels.kelp.run import interfaces as ri

    ss = soa.slot_state
    members = np.flatnonzero((ss == np.uint8(ri.SlotState.PENDING)) | (ss == np.uint8(ri.SlotState.ACTIVE)))
    members = members.astype(np.int32)
    last = getattr(dsoa, "_list_members", None)
    if last is not None and last.shape == members.shape and np.array_equal(last, members):
        return False
    n = int(members.size)
    if n:
        dsoa.launch_list[:n].copy_to_device(members)
    dsoa.n_list = n
    dsoa._list_members = members
    return True


def soa_to_device(dsoa, soa, slots=None, columns=None):
    cols, s = _check_transfer(dsoa, soa, slots, columns, "soa_to_device")
    cuda = _cuda()
    cuda.synchronize()                                   # kernels already launched finish before the copy
    if s is None or s.size:
        runs = None if s is None else _runs(s)
        for c in cols:
            d, h = getattr(dsoa, c), np.ascontiguousarray(getattr(soa, c))
            if s is None:
                d.copy_to_device(h)
            elif runs[0].size <= MAX_RUNS:
                for a, b in zip(runs[0].tolist(), runs[1].tolist()):
                    d[a:b].copy_to_device(h[a:b])
            else:
                lo, hi = int(s[0]), int(s[-1]) + 1
                tmp = d[lo:hi].copy_to_host()
                tmp[s - lo] = h[s]
                d[lo:hi].copy_to_device(tmp)
    if "slot_state" in cols:
        _upload_launch_list(dsoa, soa)
    cuda.synchronize()                                   # the copy is complete on return
    return None


def soa_to_host(dsoa, soa, slots=None, columns=None):
    cols, s = _check_transfer(dsoa, soa, slots, columns, "soa_to_host")
    cuda = _cuda()
    cuda.synchronize()                                   # the compute stream's kernels have finished
    if s is not None and s.size == 0:
        return None
    runs = None if s is None else _runs(s)
    for c in cols:
        d, h = getattr(dsoa, c), getattr(soa, c)
        if s is None:
            if h.flags.c_contiguous:
                d.copy_to_host(h)
            else:
                h[...] = d.copy_to_host()
        elif runs[0].size <= MAX_RUNS and h.flags.c_contiguous:
            for a, b in zip(runs[0].tolist(), runs[1].tolist()):
                d[a:b].copy_to_host(h[a:b])
        else:
            lo, hi = int(s[0]), int(s[-1]) + 1
            tmp = d[lo:hi].copy_to_host()
            h[s] = tmp[s - lo]
    cuda.synchronize()
    return None


# ======================================================================================== record ring (RT1, RT5, RT9)
def allocate_record_slots(depth, K, ny, nx, file_w=False):
    from ._step import DeviceRecordSlot

    for name, val in (("depth", depth), ("K", K), ("ny", ny), ("nx", nx)):
        if not _is_int(val) or int(val) < 1:
            raise ValueError(f"allocate_record_slots: {name} must be an integer >= 1, got {val!r}")
    depth, K, ny, nx = int(depth), int(K), int(ny), int(nx)
    cuda = _cuda()
    slots = []
    for _ in range(depth):
        u = _ledger.device_alloc((K, ny, nx), np.float32, "ring")
        v = _ledger.device_alloc((K, ny, nx), np.float32, "ring")
        w = _ledger.device_alloc((K + 1, ny, nx), np.float64, "ring")
        slots.append(DeviceRecordSlot(record=-1, u=u, v=v, w=w, ready=cuda.event(timing=False),
                                      released=cuda.event(timing=False)))
    w_staging = _ledger.device_alloc((K, ny, nx), np.float32, "ring") if file_w else None
    return tuple(slots), w_staging


def _host_f32(name, a, shape):
    if not isinstance(a, np.ndarray) or a.dtype != np.float32 or a.shape != tuple(shape):
        got = f"{a.dtype} {a.shape}" if isinstance(a, np.ndarray) else type(a).__name__
        raise ValueError(f"load_record: {name} must be a float32 host array of shape {tuple(shape)}, got {got}")
    return np.ascontiguousarray(a)


def load_record(slot, record, u, v, mesh, source, surface, stream, w_file_up=None, w_staging=None):
    from parcels.gpu import interfaces as gi

    if not _is_int(record) or int(record) < 0:
        raise ValueError(f"load_record: record must be an integer >= 0, got {record!r}")
    if not isinstance(source, gi.WSource) or not isinstance(surface, gi.WSurface):
        raise ValueError(f"load_record: source {source!r} / surface {surface!r} must be WSource / WSurface members")
    shape = tuple(slot.u.shape)
    u = _host_f32("u", u, shape)
    v = _host_f32("v", v, shape)
    if source is gi.WSource.FILE:
        if w_file_up is None or w_staging is None:
            raise ValueError("load_record: source FILE needs w_file_up and w_staging (allocate_record_slots(..., "
                             "file_w=True))")
        w_file_up = _host_f32("w_file_up", w_file_up, shape)
        if tuple(w_staging.shape) != shape or w_staging.dtype != np.float32:
            raise ValueError(f"load_record: w_staging must be a device float32 array of shape {shape}")
    elif w_file_up is not None or w_staging is not None:
        raise ValueError("load_record: source CONTINUITY takes no w_file_up and no w_staging")
    dev = _P.device_statics(mesh)
    if shape != (dev.K, dev.ny, dev.nx) or tuple(slot.w.shape) != (dev.K + 1, dev.ny, dev.nx):
        raise ValueError(f"load_record: the slot's shape {shape} does not match the step mesh "
                         f"{(dev.K, dev.ny, dev.nx)}")
    from . import _wdev

    bad, bad_fix = _wdev.check_record_statics(mesh.converted, dev)       # host only, cached per step mesh
    if bad:
        raise ValueError(f"load_record: the uploaded step statics do not reproduce the converted mesh's W inputs "
                         f"({bad}); the device W would not equal the CPU W (RT9)")
    fixw = surface is gi.WSurface.FIXW
    if fixw and bad_fix:
        raise ValueError(f"load_record: w_surface FIXW refused: {bad_fix} (the CPU surface_fix refuses it too)")
    cuda = _cuda()
    # RT5, on the copy stream: wait until the last step reading this slot is done, then the copies, W, ready
    slot.released.wait(stream)
    slot.record = int(record)
    slot.u.copy_to_device(u, stream=stream)
    slot.v.copy_to_device(v, stream=stream)
    if w_staging is not None:
        w_staging.copy_to_device(w_file_up, stream=stream)
    copied = cuda.event(timing=False)
    copied.record(stream)                                # the host staging buffers may be reused after this event
    _record_w(slot, dev, source, fixw, stream, w_staging)
    slot.ready.record(stream)
    return copied


def _record_w(slot, dev, source, fixw, stream, w_staging):
    """The W of one loaded record into ``slot.w`` on ``stream`` (MERGE_SPEC v1.50 RT5, RT9; v1.47 DM3).

    THE BINDING POINT OF THE W DEVICE FUNCTION, bound to P4-B2b's column functions (``_wdev``): one launch of
    ``_wdev._w_record_kernel`` on the copy stream, one thread per (j, i) column, reading only the slot's float32 u, v
    (widened exactly), the FILE staging array and the uploaded step statics (no allocation, so the ledger stays equal
    to the plan, AS1 / AS4): CONTINUITY = ``w_continuity_record_column`` (the face fluxes formed where read, then the
    level arithmetic shared with ``w_continuity_column``) + ``w_mask_column``; FILE = ``w_file_column``; FIXW then
    ``surface_fix_record_column_inplace`` (the per-level arithmetic shared with ``surface_fix_column_inplace``, d and H
    of interface_depth / column_depth formed where read). The host arrays u, v, w_file_up are not read here."""
    from parcels.gpu import interfaces as gi

    from . import _wdev

    _wdev.launch_record_w(dev, slot, w_staging, source is gi.WSource.FILE, fixw, stream)


# =========================================================================================== the step (FK1-FK4)
def _is_device_array(a) -> bool:
    from numba import cuda

    return cuda.is_cuda_array(a) and not isinstance(a, np.ndarray)


def device_step(dsoa, mesh, slot_a, slot_b, scalars, stream=None, diagnostics=None, block_size=None, max_chunk=None,
                timings=None, bio_hook=None):
    if int(slot_a.record) != int(scalars.idx_a) or int(slot_b.record) != int(scalars.idx_b):
        raise ValueError(f"device_step: the slots hold records ({slot_a.record}, {slot_b.record}), the step's bracket "
                         f"is ({scalars.idx_a}, {scalars.idx_b})")
    nxt = int(scalars.next_record)
    if nxt == -1:
        slot_n = slot_a                                  # steady: every stage mode is VEL, N is never read
        if any(int(m) != 0 for m in scalars.stage_mode):
            raise ValueError("device_step: steady step (next_record -1) with a non-VEL stage mode")
    elif nxt == int(slot_b.record):
        slot_n = slot_b
    elif nxt == int(slot_a.record):
        slot_n = slot_a
    else:
        raise ValueError(f"device_step: next record {nxt} is neither bracket slot's record "
                         f"({slot_a.record}, {slot_b.record})")
    dev = _P.device_statics(mesh)
    tables = _P.device_tables(mesh)
    cap = int(dsoa.capacity)
    want = (dev.K, dev.ny, dev.nx)
    for s in (slot_a, slot_b):
        if tuple(s.u.shape) != want or tuple(s.v.shape) != want or tuple(s.w.shape) != (dev.K + 1, dev.ny, dev.nx):
            raise ValueError(f"device_step: a ring slot's shape {tuple(s.u.shape)} does not match the mesh {want}")
    n = int(dsoa.n_list)
    if n < 0 or n > cap:
        raise ValueError(f"device_step: n_list {n} outside [0, {cap}]")
    if diagnostics is not None:
        diag = tuple(diagnostics)
        if len(diag) != 3 or not all(_is_device_array(a) and a.dtype == np.float64 and tuple(a.shape) == (cap,)
                                     for a in diag):
            raise ValueError(f"device_step: diagnostics must be three device float64 arrays of length {cap} (HD3)")
    cuda = _cuda()
    from numba.cuda.cudadrv import driver

    st = stream if stream is not None else cuda.default_stream()
    # RT5: the compute stream waits on the slots' ready events (no host block)
    slot_a.ready.wait(st)
    if slot_b is not slot_a:
        slot_b.ready.wait(st)
    kz_a, kz_b = getattr(bio_hook, "kz_a", None), getattr(bio_hook, "kz_b", None)     # Kz file mode (KZ7), else none
    kz_slots = tuple(k for k in (kz_a, None if kz_b is kz_a else kz_b) if k is not None)
    for k in kz_slots:
        k.ready.wait(st)
    if diagnostics is not None:
        for a in diag:
            driver.device_memset(a, 0, a.nbytes, stream=st)      # 0.0 at every slot not evaluated
        want_diag = True
    else:
        diag = (dsoa.lon, dsoa.lon, dsoa.lon)            # never written: want_diag is False (no extra allocation)
        want_diag = False
    cols = (dsoa.particle_id, dsoa.lon, dsoa.lat, dsoa.z, dsoa.kelp_status, dsoa.failure_reason, dsoa.slot_state,
            dsoa.elem, dsoa.state)
    recs = (slot_a.u.reshape(-1), slot_b.u.reshape(-1), slot_n.u.reshape(-1),
            slot_a.v.reshape(-1), slot_b.v.reshape(-1), slot_n.v.reshape(-1),
            slot_a.w.reshape(-1), slot_b.w.reshape(-1), slot_n.w.reshape(-1))
    bio_args = None
    if bio_hook is None:
        kernel = _K.step_kernel()
    else:
        from .bio import _biodev as _BD             # imported only with a hook

        if isinstance(bio_hook, _BD.BiologyLaunch):
            # P6-B12a3, option B (BS6, IF5 (2)): the production kernel, unchanged, then the biology kernel on the same
            # stream over the same launch list; the biology arguments are checked before anything is launched
            kernel = _K.step_kernel()
            bio_args = _BD.bio_kernel_args(bio_hook, dev, tables, slot_a, slot_b, dsoa)
        else:
            kernel = _K.hooked_kernel(bio_hook)
    # eval_all 0: evaluated iff ALIVE and slot_state != RETIRED (FK2); write_state 1; step_i 0 (no step index here)
    args = _P.step_args(dev, tables, dsoa.launch_list, 0, 1, 0, cols, recs, scalars.outer_mode, scalars.alpha,
                        scalars.beta, scalars.stage_mode, scalars.stage_alpha, scalars.stage_beta, scalars.dt,
                        scalars.time_dir, diag, want_diag)
    if n > 0:
        _P.launch_step(kernel, n, args, block_size=block_size, max_chunk=max_chunk, stream=st, timings=timings)
        if bio_args is not None:                     # TS5: one biology launch per step (per chunk, as the step kernel)
            _P.launch_step(_BD.bio_kernel(), n, bio_args, block_size=block_size, max_chunk=max_chunk, stream=st)
    elif block_size is not None or max_chunk is not None:
        _P.launch_step(kernel, 0, args, block_size=block_size, max_chunk=max_chunk, stream=st, timings=timings)
    slot_a.released.record(st)
    if slot_b is not slot_a:
        slot_b.released.record(st)
    for k in kz_slots:
        k.released.record(st)
    return None


# ============================================================================================ ledger (AS4 (1), PB1)
def device_memory_usage():
    from ._step import DeviceMemoryUsage

    current, peak, by_tag, n_live = _ledger.snapshot()
    return DeviceMemoryUsage(current_bytes=int(current), peak_bytes=int(peak), by_tag=dict(by_tag), n_live=int(n_live))


def device_alloc(shape, dtype, tag):
    return _ledger.device_alloc(shape, dtype, tag)
