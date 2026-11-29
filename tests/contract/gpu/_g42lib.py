"""Helpers of the G4.2 / G4.3 files of the gpu suite (P4-T4d; MERGE_SPEC v1.52 RG1-RG7, v1.59 RR1-RR4, v1.54 RD4, v1.48 FK1 / FK4, v1.49 DS5).

RULES (as _gpulib): no assert / pytest.fail here (an AssertionError outside a test file is class "other"); helpers return data or lists of
problems; fixtures are only READ (F-R ~/data/golden/p4/kelp_rng); no CPU build step is run (CR7).
"""
from __future__ import annotations

import contextlib
import functools
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

import p2lib
import _gpulib as G
from p0lib import GOLDEN_ROOT, REPO

SEED = 20131001
FR_DIR = GOLDEN_ROOT / "p4" / "kelp_rng"
N_PART = p2lib.N_PART
CHILD = Path(__file__).resolve().parent / "scripts" / "gpu_g42_child.py"
COLS = ("lon", "lat", "z", "kelp_status", "failure_reason", "state", "elem")
DEV_COLS = ("lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")


# ------------------------------------------------------------------------------------------------- F-R
@functools.cache
def fr(name: str) -> np.ndarray:
    """One array of fixture F-R (keys uint64 (10^6, 5); h uint64; u1, u2, g1, g2 float64); read-only."""
    p = FR_DIR / f"{name}.npy"
    p2lib.need(p, what=f"F-R kelp_rng/{name}.npy")
    a = np.load(p, allow_pickle=False)
    a.setflags(write=False)
    return a


def permutation() -> np.ndarray:
    return np.random.default_rng(SEED).permutation(N_PART)


# ------------------------------------------------------------------------------------------------- bit comparison of host columns
def col_bits(a: np.ndarray) -> np.ndarray:
    a = np.ascontiguousarray(a)
    return a.view(np.uint64) if a.dtype == np.float64 else a


def differing_rows(a: dict, b: dict, cols=None) -> dict:
    """{column: ids (rows) whose value differs} between two dicts of arrays in the SAME row order (floats by bit pattern)."""
    out = {}
    for c in (cols or [k for k in a if k in b]):
        d = col_bits(a[c]) != col_bits(b[c])
        if d.any():
            out[c] = np.nonzero(d)[0]
    return out


def align_to_reference(b: dict, perm: np.ndarray) -> dict:
    """b's rows are by ITS particle_id k (ascending); id k is the particle that run A holds as id perm[k]. Returns b's rows reordered to A's ids."""
    inv = np.argsort(perm, kind="stable")
    return {c: np.asarray(v)[inv] for c, v in b.items()}


def plant_ulp(cols: dict, row: int, col: str = "lon") -> dict:
    """A copy of `cols` with one value moved by one ulp (the test of the test)."""
    out = {c: np.array(v) for c, v in cols.items()}
    out[col][row] = np.nextafter(out[col][row], np.inf)
    return out


# ------------------------------------------------------------------------------------------------- an in-process GPU run
def sorted_live(cols: dict) -> dict:
    pid = np.asarray(cols["particle_id"])
    live = np.nonzero(pid >= 0)[0]
    order = live[np.argsort(pid[live], kind="stable")]
    return {c: np.asarray(v)[order] for c, v in cols.items()}


def device_by_id(pset, capacity: int):
    """The downloaded device columns, by ascending particle_id, of the DeviceSoA whose columns equal the host mirror's (HD1), else None."""
    host = G.soa_columns(pset)
    for d in G.live_device_soas():
        if d.capacity != capacity:
            continue
        cols = G.download_device_columns(d)
        if G.same_bits(cols["particle_id"], host["particle_id"]) and G.same_bits(cols["lon"], host["lon"]):
            return sorted_live(cols)
    return None


def run_set(order, segments, tmp, capacity=None, patches=(), release_rows=None, **cfg) -> dict:
    """A GPU run of the W10 10k release set created in the order `order` (None: file order; id k = row order[k]), executed as one call
    per entry of `segments` (steps of 1200 s each), under gpu_run_env. Returns host data: {"host": kelp_state by id, "device": device
    columns by id | None, "stats": PrefetchStats, "plan": DeviceMemoryPlan, "builds": dict, "device_name": str}.
    `patches`: context managers entered around the execute calls (monkeypatches of the prefetch tests)."""
    import parcels.gpu.device.interfaces as di
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    rel = p2lib.release_set() if release_rows is None else release_rows
    if order is not None:
        rel = rel[order]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with G.gpu_run_env(tmp, capacity=capacity, **cfg):
        name = G.device_name_of_run()
        with contextlib.ExitStack() as st:
            for p in patches:
                st.enter_context(p)
            for n in segments:
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=float(n) * G.DT, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
        plan = di.kelp_device_plan(pset)
        host = G.state_by_id(pset, cols=COLS)
        dev = device_by_id(pset, plan.capacity)
        builds = dict(kio.kelp_record_builds(pset))
    return {"host": host, "device": dev, "stats": stats, "plan": plan, "builds": builds, "device_name": name}


def release_parent_context() -> None:
    G.release_parent_context()


# ------------------------------------------------------------------------------------------------- child processes
def run_child(mode: str, out_dir, *extra, timeout=5400) -> dict:
    """scripts/gpu_g42_child.py through orchestra/bin/run in a fresh process; the parent's context is closed first (CX5, RR1)."""
    release_parent_context()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    cmd = [str(REPO / "orchestra" / "bin" / "run"), "python", str(CHILD), "--mode", mode, "--out", str(out_dir), *[str(e) for e in extra]]
    p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "tail": f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}", "dir": Path(out_dir)}


def load_npz(path) -> dict:
    with np.load(str(path), allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


# ------------------------------------------------------------------------------------------------- one device_step on the F-P / W10 state
@G.register_device_cache
@functools.cache
def records01():
    gm = G.gpu_step_mesh()
    a = G.upload_record(gm, 0, "CONTINUITY", "RESIDUAL")[0]
    b = G.upload_record(gm, 1, "CONTINUITY", "RESIDUAL")[0]
    return a, b


def host_soa_from(lon, lat, z, status=None, reason=None, particle_id=None, capacity=None):
    import parcels.kelp.run.interfaces as ri
    n = len(lon)
    cap = capacity or n
    status = np.full(n, ri.KelpStatus.ALIVE, np.int8) if status is None else np.asarray(status, np.int8)
    reason = np.zeros(n, np.int8) if reason is None else np.asarray(reason, np.int8)
    return G.make_host_soa(cap, lon, lat, z, status, reason, np.full(n, ri.SlotState.ACTIVE, np.uint8), particle_id=particle_id)


def step_once(host, scalars=None, slots=None, block_size=None, max_chunk=None, reverse=False, diagnostics=False):
    """Upload `host`, one device_step (scalars default: step 0 of the 2-record bracket), download. Returns {column: host array by SLOT}
    (+ diag_u / diag_v / diag_w if `diagnostics`). `reverse` reverses the launch list on the device (FK1 / DS3)."""
    import parcels.gpu.cuda.interfaces as ci
    import parcels.kelp.run.interfaces as ri
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    a, b = slots or records01()
    cap = len(host.lon)
    dsoa = ci.allocate_device_soa(cap)
    ci.soa_to_device(dsoa, host)
    if reverse:
        n = int(dsoa.n_list)
        rev = np.ascontiguousarray(dsoa.launch_list[:n].copy_to_host()[::-1])
        dsoa.launch_list[:n].copy_to_device(rev)
    if scalars is None:
        ft = G.file_times()
        scalars = ci.step_scalars(ri.resolve_time_bracket(0.0, ft, "stop", 1), ri.velocity_payload(0.0, ft, "stop", 1), G.DT, 1.0)
    stream = cuda.stream()
    diag = tuple(cuda.device_array(cap, np.float64) for _ in range(3)) if diagnostics else None
    ci.device_step(dsoa, gm, a, b, scalars, stream=stream, diagnostics=diag, block_size=block_size, max_chunk=max_chunk)
    stream.synchronize()
    out = G.make_host_soa(cap, np.zeros(cap), np.zeros(cap), np.zeros(cap), np.zeros(cap, np.int8), np.zeros(cap, np.int8),
                          np.zeros(cap, np.uint8))
    ci.soa_to_host(dsoa, out)
    cols = {c: np.array(getattr(out, c)) for c in ("particle_id",) + DEV_COLS}
    if diagnostics:
        cols.update({f"diag_{k}": d.copy_to_host() for k, d in zip("uvw", diag)})
    return cols


def by_particle_id(cols: dict) -> dict:
    return sorted_live(cols)


# ------------------------------------------------------------------------------------------------- reader hook (RT4 / RT6)
READER_THREAD = "parcels-kelp-prefetch"


@contextlib.contextmanager
def reader_hook(delay_s: float = 0.0, fail_at_record: int | None = None):
    """Wrap the module attribute `parcels.gpu.device._device.read_record_host` (the reader hook, D-127 (1); the run path looks it up at every
    read). The wrapper is called positionally (ds, record, mesh, config, staging) on the thread `parcels-kelp-prefetch`; per call it counts
    (state["calls"], state["records"], state["threads"]), sleeps `delay_s` (every read, the setup cold loads included) and, when `record`
    equals `fail_at_record`, raises RuntimeError("planted reader failure") instead of reading. The original attribute is restored afterwards.
    A contract function is called first so that a build-less tree fails with the stub class before the module import."""
    import parcels.gpu.device.interfaces as di
    di.resolve_device({di.DEVICE_ENV: "cuda"})
    import parcels.gpu.device._device as dev
    orig = dev.read_record_host
    state = {"calls": 0, "records": [], "threads": set()}

    def patched(*a, **k):
        record = k["record"] if "record" in k else a[1]
        state["calls"] += 1
        state["records"].append(int(record))
        state["threads"].add(threading.current_thread().name)
        if fail_at_record is not None and int(record) == fail_at_record:
            raise RuntimeError("planted reader failure")
        if delay_s:
            import time
            time.sleep(delay_s)
        return orig(*a, **k)

    dev.read_record_host = patched
    try:
        yield state
    finally:
        dev.read_record_host = orig


@contextlib.contextmanager
def ring_depth_three():
    """plan_device_memory wrapped so that the plan has depth 3 (the budget lowered to just below the depth-4 total)."""
    import parcels.gpu.device.interfaces as di
    targets = [di]
    for name in ("parcels.gpu.device._device", "parcels.kelp.run._run"):
        try:
            import importlib
            targets.append(importlib.import_module(name))
        except ImportError:
            pass
    targets = [t for t in targets if hasattr(t, "plan_device_memory")]
    orig = di.plan_device_memory

    def wrapped(*a, **k):
        p = orig(*a, **k)
        if p.ring_depth != 4:
            return p
        a2, k2 = list(a), dict(k)
        if len(a2) >= 5:
            a2[4] = p.total_bytes - 1
        else:
            k2["budget"] = p.total_bytes - 1
        return orig(*a2, **k2)

    saved = [(t, t.plan_device_memory) for t in targets]
    for t in targets:
        t.plan_device_memory = wrapped
    try:
        yield
    finally:
        for t, f in saved:
            t.plan_device_memory = f


@contextlib.contextmanager
def pageable_only():
    """numba.cuda.pinned_array raises (a WSL2 pinning limit, RT4)."""
    from numba import cuda

    def boom(*a, **k):
        raise RuntimeError("pinned allocation refused (test patch)")

    saved = []
    mods = [cuda]
    try:
        import numba.cuda.api as api
        mods.append(api)
    except ImportError:
        pass
    for m in mods:
        if hasattr(m, "pinned_array"):
            saved.append((m, m.pinned_array))
            m.pinned_array = boom
    try:
        yield
    finally:
        for m, f in saved:
            m.pinned_array = f


class ThreadSampler:
    """Samples threading.enumerate() names every 5 ms in a daemon thread while a block runs."""

    def __init__(self):
        self.samples: list[list[str]] = []
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True, name="g42-sampler")

    def _loop(self):
        while not self._stop.is_set():
            self.samples.append([t.name for t in threading.enumerate()])
            self._stop.wait(0.005)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join()
        return False


def fresh_tmp(prefix="g42_") -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))
