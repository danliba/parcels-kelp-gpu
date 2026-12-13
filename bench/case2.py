"""Benchmark case 2 driver (MERGE_SPEC v1.68 BC1-BC13, v1.71 DW2-DW4, v1.77 AC9-AC11; P5-I1). Run it with orchestra/bin/run python from the
checkout root; its commit is named in every JSON (AC11).

  release  draw one release file (BC2-BC5, bench/release_case2.py) and print its sha256.
  run      one run under `orchestra/bin/lock.py machine --exclusive --` (and the gpu lock for the GPU build): the worker below in a new
           process; writes <json-dir>/case2_<build>_<layout>_<N>[_<tag>].json with BC7's fields.
  worker   (internal) the run itself.

BC1: M31 forcing (records 0-30, stop mode), RK4 3-D KELP path, continuity + residual, dt = 1200 s, output every 4 h with the default
Particle, no user kernel; 30 daily segments, one `execute` per simulated day with its own output file (BC10); the release file's
particles are released at its release_t (BC5); the state dumps (kelp_state, float64) after days 1, 10 and 30. `--probe` is PW2's probe
(BC13 (1)): the first N starts, all released at t = 0, 1 day (72 steps), a discarded warm-up execute in the same process first.
`--cold-read` installs bench/cold_read.py (DW2 (3)) for the run.

BC9's counts of the state dumps and of the output rows are computed with `parcels.gpu.backend.interfaces.kelp_element_lookup` (GB8,
the one definition) on the run's own set, inside the worker, before the set is deleted. Every duration is `time.perf_counter` (TM1),
device times are CUDA events (TM2) as reported by `kelp_launch_stats`. No wall clock.
"""
import argparse
import datetime
import bisect
import gc
import importlib
import json
import math
import os
import resource
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

D0 = "/home/danliba/data/derived/p0"
M31_STEM = f"{D0}/forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_"
MESH = f"{D0}/mesh/PSY4V3R1_peru_mesh_mask.nc"
DT = 1200.0
STEPS_PER_DAY = 72
OUTPUT_DT = 14400.0
DUMP_DAYS = (1, 10, 30)
RECORD_BYTES = 58_188_000           # u + v of one record on Peru (DW3)
ROW_BYTES = 30                      # AS6: the default Particle's uncompressed row
BUILDS = ("gpu", "cpu", "kelp", "wyatt", "stock")
WYATT_ENV_PY = "/home/danliba/parcels-wyatt-env/.pixi/envs/default/bin/python"   # WF3 env as approved (D-153), as bench/bench.py
WYATT_SRC = "/home/danliba/parcels-wyatt/src"
WYATT_2M_VRAM_LIMIT_BYTES = 4.5e9   # P5-W1: 2M only if the 1M run's max_memory_reserved <= 4.5 GB (decimal; the stricter reading)
WYATT_ROW_BYTES_PRECHECK = 28       # BC12-style precheck, read from the fork's writer settings: t f64 + z,y,x f32 + particle_id i64
CONTENDER_ID = {"gpu": "fork_gpu", "cpu": "fork_cpu", "kelp": "kelp", "wyatt": "wyatt_gpu", "stock": "parcels_stock"}
STOCK_ROW_BYTES_PRECHECK = 28       # P5-W2: stock's ParticleFile default Particle row: t f64 + z,y,x f32 + particle_id i64
STOCK_ROWS_PER_PARTICLE_A = 94      # layout (a), 30 days, output every 4 h, daily releases
STOCK_STEPS_PER_PARTICLE_A = 1116   # layout (a): released particle-steps per particle (WY's definition)
STOCK_DELETE_CODE = 60              # StatusCode.ErrorOutOfBounds: the only code stock's own scheme is deleted on (R-011)
STOCK_GRID_SEARCH_CODE = 52         # StatusCode.ErrorGridSearching: R-007, never deleted, never worked around


def sh(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, **kw).stdout.strip()
    except Exception:                                                                        # noqa: BLE001
        return None


def nvidia_smi_state():
    """I9-1: GPU clocks and temperature (nvidia-smi query; no CUDA context in the driver)."""
    out = sh(["nvidia-smi", "--query-gpu=name,driver_version,clocks.sm,clocks.mem,clocks.max.sm,clocks.max.mem,temperature.gpu,"
              "power.draw,pstate,utilization.gpu,memory.used", "--format=csv,noheader,nounits"])
    keys = ["name", "driver_version", "clocks_sm_mhz", "clocks_mem_mhz", "clocks_max_sm_mhz", "clocks_max_mem_mhz",
            "temperature_c", "power_w", "pstate", "utilization_gpu_pct", "memory_used_mib"]
    if not out:
        return None
    vals = [x.strip() for x in out.splitlines()[0].split(",")]
    return dict(zip(keys, vals))


def sha256_file(path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def pct(values, q):
    import numpy as np
    return float(np.percentile(np.asarray(values, np.float64), q)) if len(values) else None


def _timed(obj, attr, bucket, split):
    """Wrap ``obj.attr`` so that the time of each call (perf_counter) is added to ``split[bucket]`` (the SU3 setup split)."""
    fn = getattr(obj, attr)

    def wrapper(*args, **kwargs):
        t = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            split[bucket] = split.get(bucket, 0.0) + (time.perf_counter() - t)

    wrapper.__wrapped__ = fn
    setattr(obj, attr, wrapper)


def loop_seconds(exec_total, k3_total, k3_warm, jit_s) -> float:
    """The time of the step loop inside the measured executes: execute time minus the measured run's own K3 setup and JIT.

    ``k3_total`` is the whole k3 bucket (the discarded warm-up execute's setup is in it in probe mode); ``k3_warm`` is the
    part the warm-up contributed, which is not inside ``exec_total`` and so must not be subtracted from it.
    """
    return exec_total - ((k3_total or 0.0) - (k3_warm or 0.0)) - sum(jit_s.values())


# ======================================================================================================================== --split (P5X-I1)
SPLIT_BUCKETS = ("pw5_tables", "row_slots_rebuild", "field_load_transfer", "compile", "step_loop", "output", "call_entry_exit")
_RUN = "parcels.kelp.run._run"
_DEV = "parcels.gpu.device._device"
_PF = "parcels._core.particlefile"
_STR = "parcels.gpu.stream._stream"
# (module, attribute path, bucket, kind). kind "interval": outermost wins (a call inside another wrapped call is counted, not timed);
# "compile": _GpuSet._record_launch, its (t0, t1) of a launch that compiled is a compile interval; "step": a marker around one step of the
# per-step loop (first start / last end delimit the loop, no time of its own, does not count as nesting); "scope": a window that is
# reported (k3_setup_s) but not a bucket: what is not named inside it is `other`, not call_entry_exit.
SPLIT_TARGETS = (
    ("parcels.gpu.cuda._parity", "PW5Tables.__init__", "pw5_tables", "interval"),
    (_RUN, "_row_slots", "row_slots_rebuild", "interval"),
    (_RUN, "_finish_plain_call", "row_slots_rebuild", "interval"),
    (_RUN, "_KelpRun.rebuild_map", "row_slots_rebuild", "interval"),
    (_RUN, "_KelpRun.lookup", "row_slots_rebuild", "interval"),
    (_DEV, "_GpuSet.prepare_step", "field_load_transfer", "interval"),
    (_DEV, "_GpuSet.h2d", "field_load_transfer", "interval"),
    (_DEV, "_GpuSet.d2h", "field_load_transfer", "interval"),
    (_DEV, "_GpuSet.upload_setup", "field_load_transfer", "interval"),
    (_DEV, "_GpuSet._timed_transfer", "field_load_transfer", "interval"),
    (_DEV, "read_record_host", "field_load_transfer", "interval"),          # the reader thread: reported as background, never subtracted
    (_DEV, "_GpuSet._record_launch", "compile", "compile"),
    (_RUN, "_one_step_gpu", "step_loop", "step"),
    (_RUN, "_setup", None, "scope"),
    (_PF, "ParticleFile.__init__", "output", "interval"),
    (_PF, "ParticleFile.write", "output", "interval"),
    (_PF, "ParticleFile.close", "output", "interval"),
    (_STR, "kelp_write", "output", "interval"),
    (_STR, "check_error", "output", "interval"),
)
SPLIT_RULES = ("Per execute call, in the driver's window [t_a, t_b] (execute_s = t_b - t_a): a wrapped call counts in its bucket only if no other wrapped "
               "call of the main thread is running (outermost wins, nested calls are counted, not timed); a launch that compiled "
               "(_GpuSet._record_launch, t0..t1) is `compile` and is taken out of whatever outer call contains it; `step_loop` = first step start to "
               "last step end of the call minus the named calls; `call_entry_exit` = window start to first step plus last step to window end, "
               "minus the named calls and minus the _setup scope; `other` = execute_s minus every bucket (so buckets + other == execute_s). "
               "Calls outside the windows go to `setup` (before the first window) or to `outside_execute_before` of the next call (e.g. the "
               "per-day ParticleFile open). The reader thread's read_record_host is `detail.reader_*`, never in a bucket.")


def _merge(ivs) -> list:
    out: list = []
    for s, e in sorted(ivs):
        if e <= s:
            continue
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def _measure(m) -> float:
    return float(sum(e - s for s, e in m))


def _overlap(a, b) -> float:
    """Measure of the intersection of two merged interval lists."""
    i = j = 0
    tot = 0.0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if hi > lo:
            tot += hi - lo
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return tot


def _clipped(ivs, lo, hi) -> list:
    return [(max(s, lo), min(e, hi)) for s, e in ivs if min(e, hi) > max(s, lo)]


class SplitRecorder:
    """Events of the wrapped functions of one worker (no parcels import; ``clock`` and ``main_ident`` are injectable for the tests)."""

    def __init__(self, clock=time.perf_counter, main_ident=None):
        self.clock = clock
        self.main = threading.get_ident() if main_ident is None else main_ident
        self.depth = 0
        self.events: list = []          # (start, end, bucket, func, outermost)  main thread
        self.compiles: list = []        # (start, end)
        self.steps: list = []           # (start, end) of _one_step_gpu
        self.scopes: list = []          # (start, end) of _setup
        self.background: list = []      # (func, start, end) other threads
        self.windows: list = []         # (t_a, t_b, detail)
        self.targets: list = []         # installation report
        self.undo: list = []

    def call(self, fn, bucket, func, kind, args, kwargs):
        if threading.get_ident() != self.main:
            t = self.clock()
            try:
                return fn(*args, **kwargs)
            finally:
                self.background.append((func, t, self.clock()))
        t = self.clock()
        if kind in ("step", "scope", "compile"):
            try:
                return fn(*args, **kwargs)
            finally:
                end = self.clock()
                if kind == "step":
                    self.steps.append((t, end))
                elif kind == "scope":
                    self.scopes.append((t, end))
                else:
                    try:                                                    # (self, name, n, e0, e1, t0, compiled, t1)
                        t0, compiled, t1 = args[5], args[6], args[7]
                    except IndexError:
                        t0, compiled, t1 = kwargs.get("t0"), kwargs.get("compiled"), kwargs.get("t1")
                    if compiled and t0 is not None and t1 is not None:
                        self.compiles.append((float(t0), float(t1)))
                        self.events.append((float(t0), float(t1), "compile", func, False))
        outer = self.depth == 0
        self.depth += 1
        try:
            return fn(*args, **kwargs)
        finally:
            self.depth -= 1
            self.events.append((t, self.clock(), bucket, func, outer))

    def add_window(self, t_a, t_b, detail=None) -> None:
        self.windows.append((float(t_a), float(t_b), dict(detail or {})))

    def restore(self) -> None:
        for obj, name, orig in reversed(self.undo):
            setattr(obj, name, orig)
        self.undo = []

    # ------------------------------------------------------------------------------------------------------------ report
    def _installed(self, bucket) -> bool:
        key = "step_loop" if bucket == "call_entry_exit" else bucket
        return any(t["bucket"] == key and t["installed"] for t in self.targets)

    def _null_buckets(self) -> dict:
        out = {}
        for b in SPLIT_BUCKETS:
            if not self._installed(b):
                miss = [t["target"] + (f" ({t['note']})" if t["note"] else "") for t in self.targets
                        if t["bucket"] == ("step_loop" if b == "call_entry_exit" else b)]
                out[b] = "null: no wrapped function of this bucket exists in this src: " + "; ".join(miss)
        return out

    @staticmethod
    def _bucket_block(events, null, lo=None, hi=None) -> dict:
        """{bucket: {"s", "calls"}} of a set of events (a call window, the setup, the time between calls): the outermost calls of the
        bucket, the compile intervals carved out of them; clipped to [lo, hi] if given. step_loop / call_entry_exit are not here."""
        def clip(ivs):
            return _clipped(ivs, lo, hi) if lo is not None else [(s, e) for s, e in ivs if e > s]
        comp_m = _merge(clip([(ev[0], ev[1]) for ev in events if ev[2] == "compile"]))
        blk = {}
        for b in SPLIT_BUCKETS:
            if b in null or b in ("step_loop", "call_entry_exit"):
                continue
            if b == "compile":
                blk[b] = {"s": _measure(comp_m), "calls": sum(1 for ev in events if ev[2] == "compile")}
                continue
            m = _merge(clip([(ev[0], ev[1]) for ev in events if ev[2] == b and ev[4]]))
            blk[b] = {"s": _measure(m) - _overlap(m, comp_m), "calls": sum(1 for ev in events if ev[2] == b)}
        return blk

    def finalize(self) -> dict:
        null = self._null_buckets()
        wins = sorted(self.windows, key=lambda w: w[0])
        starts = [w[0] for w in wins]

        def slot(t):
            """-1: before the first window; (i, True): inside window i; (i, False): after window i (belongs to the next call)."""
            i = bisect.bisect_right(starts, t) - 1
            if i < 0:
                return (-1, False)
            return (i, t <= wins[i][1])

        per = [{"in": [], "before": []} for _ in wins]
        setup_ev, after_ev = [], []
        for ev in self.events:
            sl = slot(ev[0])
            if sl[0] >= 0 and sl[1]:
                per[sl[0]]["in"].append(ev)
            elif sl[0] < 0:
                setup_ev.append(ev)
            elif sl[0] + 1 < len(wins):
                per[sl[0] + 1]["before"].append(ev)
            else:
                after_ev.append(ev)
        out_calls = []
        for i, (lo, hi, detail) in enumerate(wins):
            evs = per[i]["in"]
            named = _merge(_clipped([(ev[0], ev[1]) for ev in evs if ev[4] or ev[2] == "compile"], lo, hi))
            scope_m = _merge(_clipped(self.scopes, lo, hi))
            blocked = _merge(named + scope_m)
            execute_s = hi - lo
            blk = self._bucket_block(evs, null, lo, hi)
            buckets = {}
            for b in SPLIT_BUCKETS:
                if b in null:
                    buckets[b] = {"s": None, "calls": None, "note": null[b]}
                elif b in blk:
                    buckets[b] = blk[b]
            st = [(s, e) for s, e in self.steps if lo <= s <= hi]
            if "step_loop" not in null:
                if st:
                    s0, e0 = min(s for s, _ in st), min(max(e for _, e in st), hi)
                    loop = (e0 - s0) - _overlap(blocked, [[s0, e0]])
                    entry = (s0 - lo) - _overlap(blocked, [[lo, s0]]) + (hi - e0) - _overlap(blocked, [[e0, hi]])
                else:
                    loop, entry = 0.0, execute_s - _overlap(blocked, [[lo, hi]])
                buckets["step_loop"] = {"s": loop, "calls": len(st)}
                buckets["call_entry_exit"] = {"s": entry, "calls": 1}
            buckets = {b: buckets[b] for b in SPLIT_BUCKETS}
            named_s = sum(v["s"] for v in buckets.values() if v["s"] is not None)
            other = execute_s - named_s
            if other < 0.0 and other > -1e-9:
                other = 0.0
            funcs: dict = {}
            for s, e, bk, fn_name, o in evs:
                f = funcs.setdefault(f"{bk}:{fn_name}", {"calls": 0, "incl_s": 0.0, "outermost_calls": 0})
                f["calls"] += 1
                f["incl_s"] += e - s
                f["outermost_calls"] += int(o)
            reads = [(s, e) for fn_name, s, e in self.background if fn_name == "read_record_host" and lo <= s <= hi]
            det = dict(detail)
            det["k3_setup_s"] = _measure(scope_m)
            det["reader_reads"] = len(reads)
            det["reader_read_s"] = float(sum(e - s for s, e in reads))
            row = {"execute_s": execute_s, "buckets": buckets, "other_s": other, "functions": funcs, "detail": det}
            bef = per[i]["before"]
            if bef:
                row["outside_execute_before"] = self._bucket_block(bef, null)
            out_calls.append(row)
        setup = {"buckets": self._bucket_block(setup_ev, null),
                 "window_note": "wrapped calls that started before the first execute call (the probe's warm-up execute is in here)"}
        totals = {"execute_s": sum(r["execute_s"] for r in out_calls), "other_s": sum(r["other_s"] for r in out_calls), "buckets": {}}
        for b in SPLIT_BUCKETS:
            vals = [r["buckets"][b] for r in out_calls]
            ok = b not in null
            totals["buckets"][b] = {"s": sum(v["s"] for v in vals) if ok else None, "calls": sum(v["calls"] for v in vals) if ok else None}
        totals["accounted_check_s"] = totals["execute_s"] - totals["other_s"] - sum(v["s"] for v in totals["buckets"].values() if v["s"] is not None)
        if after_ev:
            totals["after_last_execute"] = self._bucket_block(after_ev, null)
        return {"method": {"wrapped": list(self.targets), "buckets": list(SPLIT_BUCKETS), "rules": SPLIT_RULES,
                           "clock": "time.perf_counter", "main_thread_only": True},
                "null_buckets": null, "setup": setup, "per_call": out_calls, "totals": totals}


def _split_wrapper(rec, fn, bucket, func, kind):
    def wrapper(*args, **kwargs):
        return rec.call(fn, bucket, func, kind, args, kwargs)

    wrapper.__wrapped__ = fn
    return wrapper


def install_split(rec, targets=SPLIT_TARGETS, importer=importlib.import_module):
    """Wrap the functions of ``targets`` (the `_timed` mechanism). A function or module missing in this src is recorded in
    ``rec.targets`` (installed False, a note) and the bucket reported null; never an error."""
    for mod_name, attr, bucket, kind in targets:
        entry = {"target": f"{mod_name}.{attr}", "bucket": bucket, "kind": kind, "installed": False, "note": None}
        rec.targets.append(entry)
        parts = attr.split(".")
        try:
            obj = importer(mod_name)
            for p in parts[:-1]:
                obj = getattr(obj, p)
            fn = getattr(obj, parts[-1])
        except Exception as exc:                                                             # noqa: BLE001
            entry["note"] = f"missing in this src: {type(exc).__name__}: {exc}"
            continue

        wrapper = _split_wrapper(rec, fn, bucket, attr, kind)
        rec.undo.append((obj, parts[-1], fn))
        setattr(obj, parts[-1], wrapper)
        entry["installed"] = True
    return rec


def make_split_recorder(a):
    """The wrapped recorder for --split, None (and nothing wrapped) otherwise."""
    return install_split(SplitRecorder()) if getattr(a, "split", False) else None


def make_profiler(a):
    """--profile: a pyinstrument Profiler with soak.py's interval (its categorize_profile / finish_profile are reused by import); None otherwise."""
    if not getattr(a, "profile", False):
        return None
    from pyinstrument import Profiler
    import soak
    return Profiler(interval=soak.PROFILE_INTERVAL_S, async_mode="disabled")


def launch_detail(launches, jit_s, jit_seen, step_kernel) -> dict:
    """The CUDA-event sums of one call from `kelp_launch_stats` rows (name, step_i, n, event_s, host_s, compiled); not buckets."""
    step = copy = xfer = 0.0
    n_comp = 0
    for name, step_i, _n, ev, _host, compiled in launches:
        if compiled:
            n_comp += 1
        elif name == step_kernel and step_i >= 0:
            step += ev
        elif "gather" in name.lower() or "scatter" in name.lower():
            xfer += ev
        else:
            copy += ev
    new = {k: float(v) for k, v in jit_s.items() if k not in jit_seen}
    return {"step_kernel_event_s": float(step), "copy_stream_event_s": float(copy), "soa_transfer_event_s": float(xfer),
            "compiled_launches": n_comp, "jit_s_new": new, "jit_s_new_sum": float(sum(new.values()))}


# ======================================================================================================================== the worker
def _fieldset():
    import parcels
    import xarray as xr

    def load(kind, var):
        return xr.open_dataset(M31_STEM + kind + ".nc")[var].fillna(0.0)

    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")},
                                       coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def _make_pset(fieldset, lon, lat, z, release_t):
    import numpy as np
    import parcels

    t = np.rint(np.asarray(release_t, np.float64)).astype(np.int64).astype("timedelta64[s]")
    return parcels.ParticleSet(fieldset=fieldset, pclass=parcels.Particle, x=np.array(lon, np.float64), y=np.array(lat, np.float64),
                               z=np.array(z, np.float64), t=t)


class _Bc9:
    """BC9's counts (v1.68), all through `kelp_element_lookup` (GB8) on the run's own set."""

    def __init__(self, pset, ny):
        import parcels.gpu.backend.interfaces as bi
        import parcels.kelp.run.interfaces as ri
        self.pset, self.ny, self.bi, self.ri = pset, ny, bi, ri
        self.entries = None                           # bool (N,): the particle was in a partial bottom cell at an output time (iv)

    def counts(self, lon, lat, z, status, reason) -> dict:
        import numpy as np
        E = self.bi.kelp_element_lookup(self.pset, np.ascontiguousarray(lon, np.float64), np.ascontiguousarray(lat, np.float64),
                                        np.ascontiguousarray(z, np.float64))
        alive = status == int(self.ri.KelpStatus.ALIVE)
        outside = status == int(self.ri.KelpStatus.OUTSIDE)
        south = outside & (E.j == 1)
        north = outside & (E.j == self.ny - 1) & ~south
        west = outside & (E.i == 1) & ~south & ~north
        other = outside & ~(south | north | west)
        keys, cnt = np.unique(status.astype(np.int64) * 100 + reason.astype(np.int64), return_counts=True)
        pairs = {f"{int(k) // 100}/{int(k) % 100}": int(c) for k, c in zip(keys, cnt)}
        return {"n": int(len(status)), "land": int((alive & E.dry_ring).sum()),
                "open_edge_exit": {"south": int(south.sum()), "north": int(north.sum()), "west": int(west.sum())},
                "outside_other": int(other.sum()), "outside": int(outside.sum()), "partial_bottom_at_t": int(E.partial_bottom.sum()),
                "code_pairs": pairs}

    def add_rows(self, path, n_total) -> None:
        """(iv): the output rows' x, y, z widened to float64 (O3: float32), in chunks; marks the particle ids with a partial bottom cell."""
        import numpy as np
        import pyarrow.parquet as pq
        if self.entries is None:
            self.entries = np.zeros(n_total, dtype=bool)
        f = pq.ParquetFile(str(path))
        for g in range(f.num_row_groups):
            t = f.read_row_group(g, columns=["particle_id", "x", "y", "z"])
            pid = t.column("particle_id").to_numpy()
            lon, lat, z = (np.asarray(t.column(c).to_numpy(), dtype=np.float64) for c in ("x", "y", "z"))
            for a in range(0, len(pid), 2_000_000):
                sl = slice(a, a + 2_000_000)
                E = self.bi.kelp_element_lookup(self.pset, np.ascontiguousarray(lon[sl]), np.ascontiguousarray(lat[sl]),
                                                np.ascontiguousarray(z[sl]))
                self.entries[pid[sl][E.partial_bottom]] = True


def worker_kelp(a):
    """P5-I3: KELP (oracle env, all cores) on BC1's configuration as far as KELP supports it, from the same release file.

    KELP cannot match: per-particle release times (all N start at t = 0), W from continuity + residual (KELP's own vertical
    treatment), 30 separate daily `execute` segments with their own output files (one run_tracking call, one NetCDF), the
    parcels default Particle output (KELP's rectangular NetCDF), the state dumps (BC10 excludes KELP). Setup / execute /
    output are not separable through the entry point: execute_s is the whole run_tracking call.
    """
    import numpy as np
    import yaml
    res = {"started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "build": "kelp", "layout": a.layout, "N": a.n,
           "probe": False, "cold_read": False}
    out_dir = Path(a.out_dir)
    t_imp = time.perf_counter()
    import kelp
    from kelp.core.config import load_config
    from kelp.tracking import run_tracking
    res["import_s"] = time.perf_counter() - t_imp
    with np.load(a.release_file) as z:
        lon, lat, zz = z["lon"], z["lat"], z["z"]
    n = len(lon)
    res["N_run"] = int(n)
    ini = out_dir / "kelp_release.txt"
    np.savetxt(ini, np.column_stack([lon, lat, zz]), fmt="%.9f %.9f %.4f")
    n_steps = int(a.days * 86400 / DT)
    cfg = {
        "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
        "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True,
                     "output_freq": int(OUTPUT_DT / DT)},
        "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": MESH},
        "data": {"ncinput": M31_STEM + "T.nc", "inicloud": str(ini), "output_path": str(out_dir / "kelp_traj.nc"),
                 "time_averaging": "instant"},
        "time": {"start_time_idx": 0, "n_steps": n_steps, "on_exhausted": "stop"},
    }
    cfgp = out_dir / "kelp_config.yaml"
    cfgp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    c = load_config(str(cfgp))
    t0 = time.perf_counter()
    run_tracking(c, verbose=False)
    wall = time.perf_counter() - t0
    res["execute_s"] = wall
    res["execute_s_per_day"] = None
    res["setup_split_s"] = None
    res["output_s"] = None
    res["io_share"] = None
    res["n_steps"] = n_steps
    # definition: every one of the N particles is released at t = 0 and stepped every step, alive or not (KELP steps its whole
    # array); an upper bound of the live count x steps the fork reports.
    res["particle_steps_released"] = int(n * n_steps)
    traj = out_dir / "kelp_traj.nc"
    res["output_files"] = [str(traj)]
    res["output_bytes_on_disk"] = int(os.path.getsize(traj))
    import xarray as xr
    with xr.open_dataset(traj) as d:
        dims = {k: int(v) for k, v in d.sizes.items()}
        res["output_dims"] = dims
        res["output_bytes_uncompressed_estimate"] = int(sum(v.size * v.dtype.itemsize for v in d.variables.values()))
        rows = int(d["status"].size) if "status" in d else None
        res["output_stats"] = {"mode": "kelp_netcdf", "writes": None, "rows": rows, "bytes_staged": None}
        if "status" in d:
            st = d["status"].isel(time=-1).values                   # 1 alive, 2 beached, 3 outside, 4 not_released
            res["n_alive"] = int((st == 1).sum())
            res["status_counts_final"] = {int(k): int(v) for k, v in zip(*np.unique(st, return_counts=True))}
    res["state_dumps"] = {}
    res["host_peak_rss_kb_self"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    res["worker_files"] = {"release_file": a.release_file}
    res["numba_threads"] = os.environ.get("NUMBA_NUM_THREADS")
    res["versions"] = _versions(False)
    res["versions"]["kelp_module"] = getattr(kelp, "__version__", None)
    res["not_matched_vs_bc1"] = ["release_t (all particles released at t=0)", "W source (KELP's own, not continuity+residual)",
                                 "30 daily execute segments / per-day output files", "output dtype / default Particle columns",
                                 "state dumps (BC10 excludes KELP)"]
    return res


def wyatt_2m_gate(one_m_json) -> tuple:
    """P5-W1: the 2M wyatt run is allowed only if the 1M run's `max_memory_reserved` <= 4.5 GB. `one_m_json`: the 1M run's JSON path.
    Returns (allowed, reserved_bytes, reason)."""
    try:
        d = json.load(open(one_m_json))
        v = d["worker"]["vram"]["max_memory_reserved_bytes"]
    except Exception as exc:                                                                 # noqa: BLE001
        return False, None, f"1M JSON unreadable or without max_memory_reserved: {type(exc).__name__}: {exc}"
    return (v <= WYATT_2M_VRAM_LIMIT_BYTES), int(v), f"1M max_memory_reserved {v} vs limit {WYATT_2M_VRAM_LIMIT_BYTES:.0f}"


WYATT_NOT_MATCHED = [
    "W source: the fork's AdvectionRK4_3D reads vovecrtz (the file's W), not continuity + residual",
    "RK4 3-D KELP path (the fork's stock AdvectionRK4_3D; no KELP status / failure reasons / bottom-cell treatment)",
    "no user kernel: a DeleteOnError kernel is needed (errors otherwise raise); deleted particles are logged (id, status)",
    "30 daily execute segments / per-day output files: one execute over the whole run, one output file",
    "state dumps (BC10 not required; the fork exposes no cheap positions + codes dump)",
    "BC9 counts (kelp_element_lookup is KELP-side)",
    "probe / cold-read modes",
    "output format: the fork's Parquet (zstd, default Particle: t f64, z,y,x f32, particle_id i64) vs the KELP build's rows",
    "stop mode at the end of the forcing: the fork's own end-of-data behaviour (30 d = 2,592,000 s fits inside records 0-30)",
    "release over the month: per-particle t passed to ParticleSet; the fork's own handling of not-yet-released particles",
    "setup / output split (writes happen inside execute), kernel-event times (no CUDA events), ledger, prefetch statistics",
]


def worker_wyatt(a):
    """P5-W1: Wyatt Sieminski's fork (WF3 env, torch on CUDA, NoPrefetcher) on BC1's case 2 as far as the fork supports it. Runs in
    the WF3 env's python (PYTHONPATH = the read-only clone); nothing of the fork is imported outside this process. Fields that do not
    apply are null."""
    import csv
    import numpy as np
    import torch
    res = {"started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "build": "wyatt", "contender": "wyatt_gpu",
           "layout": a.layout, "N": a.n, "probe": False, "cold_read": False}
    out_dir = Path(a.out_dir)
    t_imp = time.perf_counter()
    import parcels
    from parcels._prefetch import NoPrefetcher
    res["import_s"] = time.perf_counter() - t_imp
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    with np.load(a.release_file) as z:
        lon, lat, zz, rel_t = z["lon"], z["lat"], z["z"], z["release_t"]
    n = len(lon)
    res["N_run"] = int(n)
    fieldset = _fieldset()
    fieldset.to_windowed_arrays(torch, device="cuda", prefetcher=NoPrefetcher)
    deleted = []

    def DeleteOnError(particles, fieldset):
        """Delete-on-error recovery kernel (array API: torch tensors); the log is reduced to (id, status)."""
        err = particles.state >= parcels.StatusCode.Error
        if bool(err.any()):
            for pid, st in zip(particles.particle_id[err].tolist(), particles.state[err].tolist()):
                deleted.append((int(pid), int(st)))
        particles.state = torch.where(err, torch.as_tensor(parcels.StatusCode.Delete, dtype=particles.state.dtype,
                                                           device=particles.state.device), particles.state)

    t = np.rint(np.asarray(rel_t, np.float64)).astype(np.int64).astype("timedelta64[s]")
    pset = parcels.ParticleSet(fieldset=fieldset, t=t, x=np.array(lon, np.float64), y=np.array(lat, np.float64),
                               z=np.array(zz, np.float64))
    path = out_dir / "traj.parquet"
    pfile = parcels.ParticleFile(path, outputdt=np.timedelta64(int(OUTPUT_DT), "s"), mode="w")
    torch.cuda.synchronize()
    res["setup_s"] = time.perf_counter() - t0
    runtime_s = int(a.days) * 86400
    t1 = time.perf_counter()
    pset.execute([parcels.kernels.AdvectionRK4_3D, DeleteOnError], runtime=np.timedelta64(runtime_s, "s"),
                 dt=np.timedelta64(int(DT), "s"), output_file=pfile, verbose_progress=False)
    torch.cuda.synchronize()
    res["execute_s"] = time.perf_counter() - t1
    res["execute_s_per_day"] = None
    res["setup_split_s"] = None
    res["output_s"] = None                                  # writes happen inside execute
    res["io_share"] = None
    res["n_steps"] = int(runtime_s / DT)
    # definition: released particles x steps after release (particle k contributes floor((T - release_t_k) / dt) steps when
    # release_t_k < T), regardless of later deletion: an upper bound of the live count x steps.
    steps = np.clip(np.floor((runtime_s - np.asarray(rel_t, np.float64)) / DT), 0, None)
    res["particle_steps_released"] = int(steps.sum())
    res["n_released_by_end"] = int((np.asarray(rel_t, np.float64) < runtime_s).sum())
    res["n_deleted"] = len(deleted)
    with open(out_dir / "deletions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["particle_id", "status_code"])
        w.writerows(deleted)
    import pyarrow.parquet as pq
    pf = pq.ParquetFile(str(path))
    rows = int(pf.metadata.num_rows)
    row_bytes = sum(fld.type.bit_width // 8 for fld in pf.schema_arrow)
    res["output_files"] = [str(path)]
    res["output_bytes_on_disk"] = int(os.path.getsize(path))
    res["output_row_bytes"] = int(row_bytes)
    res["output_bytes_uncompressed_estimate"] = int(rows * row_bytes)
    res["output_stats"] = {"mode": "wyatt_parquet", "writes": None, "rows": rows, "bytes_staged": None,
                           "compression": "zstd (ParticleFile default)", "schema": [f"{fld.name}:{fld.type}" for fld in pf.schema_arrow]}
    res["vram"] = {"max_memory_allocated_bytes": int(torch.cuda.max_memory_allocated()),
                   "max_memory_reserved_bytes": int(torch.cuda.max_memory_reserved())}
    res["prefetcher"] = "NoPrefetcher"
    res["array_library"] = "torch"
    res["device"] = "cuda"
    res["state_dumps"] = {}
    res["host_peak_rss_kb_self"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    res["worker_files"] = {"release_file": a.release_file}
    from importlib import metadata
    vv = _versions(True)
    for nm in ("torch", "array-api-compat", "zarr", "dask", "parcels"):
        try:
            vv[nm] = metadata.version(nm)
        except Exception:                                                                    # noqa: BLE001
            vv[nm] = None
    vv.update({"parcels_module": parcels.__version__, "torch_module": torch.__version__, "torch_cuda": torch.version.cuda,
               "device_name": torch.cuda.get_device_name(0)})
    res["versions"] = vv
    res["fork_sha"] = sh(["git", "-C", "/home/danliba/parcels-wyatt", "rev-parse", "HEAD"])
    res["parcels_file"] = parcels.__file__
    res["kernel"] = "AdvectionRK4_3D"
    res["not_matched_vs_bc1"] = WYATT_NOT_MATCHED
    return res


STOCK_NOT_MATCHED = [
    "R-010 (scheme): stock Parcels' own velocity scheme, not KELP's (KELP moves 0.0710 % faster); no KELP status / failure reasons",
    "R-011 (deletion below the last depthw): stock deletes (code 60) particles in the lower part of the deepest cells that KELP tracks",
    "W source: stock's AdvectionRK4_3D reads vovecrtz (the file's W), not continuity + residual",
    "no user advection kernel; a delete kernel for code 60 only: other error codes are not deleted (R-007: code 52 GridSearchingError "
    "ends the run with status error_grid_edge; no nudging, no continue)",
    "30 daily execute segments / per-day output files: one execute over the whole run, one output file",
    "state dumps (BC10) and BC9 counts (kelp_element_lookup is KELP-side)",
    "probe / cold-read modes",
    "output format: stock's Parquet (default Particle: t f64, z,y,x f32, particle_id i64)",
    "release over the month: per-particle t passed to ParticleSet (stock supports it); stock's own handling of not-yet-released particles",
    "1 core (NUMBA / OMP / MKL / OPENBLAS threads = 1); setup / output split (writes happen inside execute), no kernel-event times",
]


def make_record_grid_edge(edge):
    """Stock kernel factory: appends (particle_id, t, x, y, z) of particles in state ErrorGridSearching (code 52) to the list `edge`;
    changes nothing (the error still raises). Stock's default Particle has `t` (float64 seconds), not `time`."""
    import numpy as np

    def RecordGridEdge(particles, fieldset):
        hit = np.asarray(particles.state) == STOCK_GRID_SEARCH_CODE
        if np.any(hit):
            pid, tt = np.asarray(particles.particle_id)[hit], np.asarray(particles.t)[hit]
            xx, yy, zq = (np.asarray(getattr(particles, k))[hit] for k in ("x", "y", "z"))
            for i in range(len(pid)):
                edge.append({"particle_id": int(pid[i]), "t": float(tt[i]), "x": float(xx[i]), "y": float(yy[i]), "z": float(zq[i])})

    return RecordGridEdge


def worker_stock(a):
    """P5-W2: stock Parcels (oracle env, 1 core), AdvectionRK4_3D, case 2 as far as stock supports it. Code 60 is deleted (R-011);
    code 52 (R-007) raises: the worker records status error_grid_edge with the particle's id, position and step and ends cleanly."""
    import csv
    import numpy as np
    res = {"started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "build": "stock", "contender": "parcels_stock",
           "layout": a.layout, "N": a.n, "probe": False, "cold_read": False, "status": "ok"}
    out_dir = Path(a.out_dir)
    t_imp = time.perf_counter()
    import parcels
    from parcels._core.statuscodes import GridSearchingError
    res["import_s"] = time.perf_counter() - t_imp
    t0 = time.perf_counter()
    with np.load(a.release_file) as z:
        lon, lat, zz, rel_t = z["lon"], z["lat"], z["z"], z["release_t"]
    n = len(lon)
    res["N_run"] = int(n)
    fieldset = _fieldset()
    deleted, edge = [], []

    RecordGridEdge = make_record_grid_edge(edge)

    def DeleteOutOfBounds(particles, fieldset):
        """Deletes code 60 only (stock's own end for R-011); every other error code is left to raise."""
        err = particles.state == STOCK_DELETE_CODE
        if np.any(err):
            for pid, s in zip(np.asarray(particles.particle_id)[err], np.asarray(particles.state)[err]):
                deleted.append((int(pid), int(s)))
        particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)

    pset = _make_pset(fieldset, lon, lat, zz, rel_t)
    path = out_dir / "traj.parquet"
    pfile = parcels.ParticleFile(path, outputdt=np.timedelta64(int(OUTPUT_DT), "s"), mode="w")
    res["setup_s"] = time.perf_counter() - t0
    runtime_s = int(a.days) * 86400
    t1 = time.perf_counter()
    try:
        pset.execute([parcels.kernels.AdvectionRK4_3D, RecordGridEdge, DeleteOutOfBounds], runtime=np.timedelta64(runtime_s, "s"),
                     dt=np.timedelta64(int(DT), "s"), output_file=pfile, verbose_progress=False)
    except Exception as exc:                                                                 # noqa: BLE001
        if not (isinstance(exc, GridSearchingError) or "GridSearching" in type(exc).__name__ or "Grid searching" in str(exc)):
            raise
        res["status"] = "error_grid_edge"
        res["error_type"], res["error_message"] = type(exc).__name__, str(exc)
        first = edge[0] if edge else {}
        res["grid_edge"] = {"particle_id": first.get("particle_id"), "x": first.get("x"), "y": first.get("y"), "z": first.get("z"),
                            "t_s": first.get("t"), "step": (int(round(first["t"] / DT)) if first.get("t") is not None else None),
                            "dt_s": DT, "all_recorded": edge[:50]}
    res["execute_s"] = time.perf_counter() - t1
    res["execute_s_per_day"] = None
    res["setup_split_s"] = None
    res["output_s"] = None                                  # writes happen inside execute
    res["io_share"] = None
    res["n_steps"] = int(runtime_s / DT)
    steps = np.clip(np.floor((runtime_s - np.asarray(rel_t, np.float64)) / DT), 0, None)
    res["particle_steps_released"] = int(steps.sum())       # WY's basis; an upper bound (stops at an error_grid_edge)
    res["n_released_by_end"] = int((np.asarray(rel_t, np.float64) < runtime_s).sum())
    res["n_deleted"] = len(deleted)
    with open(out_dir / "deletions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["particle_id", "status_code"])
        w.writerows(deleted)
    rows, row_bytes, schema = None, None, None
    res["output_files"] = [str(path)] if path.exists() else []
    if path.exists():
        res["output_bytes_on_disk"] = int(os.path.getsize(path))
        try:
            import pyarrow.parquet as pq
            pf = pq.ParquetFile(str(path))
            rows = int(pf.metadata.num_rows)
            row_bytes = sum(fld.type.bit_width // 8 for fld in pf.schema_arrow)
            schema = [f"{fld.name}:{fld.type}" for fld in pf.schema_arrow]
        except Exception as exc:                                                             # noqa: BLE001
            res["output_read_error"] = f"{type(exc).__name__}: {exc}"
    else:
        res["output_bytes_on_disk"] = None
    res["output_row_bytes"] = row_bytes
    res["output_bytes_uncompressed_estimate"] = int(rows * row_bytes) if rows is not None and row_bytes else None
    res["output_stats"] = {"mode": "stock_parquet", "writes": None, "rows": rows, "bytes_staged": None,
                           "compression": "zstd (ParticleFile default)", "schema": schema}
    res["state_dumps"] = {}
    res["host_peak_rss_kb_self"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    res["worker_files"] = {"release_file": a.release_file}
    vv = _versions(False)
    vv["parcels"] = None
    try:
        from importlib import metadata
        vv["parcels"] = metadata.version("parcels")
    except Exception:                                                                        # noqa: BLE001
        pass
    vv["parcels_module"] = parcels.__version__
    res["versions"] = vv
    res["numba_threads"] = os.environ.get("NUMBA_NUM_THREADS")
    res["parcels_file"] = parcels.__file__
    res["kernel"] = "AdvectionRK4_3D"
    res["not_matched_vs_bc1"] = STOCK_NOT_MATCHED
    return res


def stock_precheck(n_particles, ns_per_particle_step=None) -> dict:
    """Layout (a) precheck for N: rows, bytes (28 B/row) and, given the smoke's rate, the time."""
    rows = n_particles * STOCK_ROWS_PER_PARTICLE_A
    steps = n_particles * STOCK_STEPS_PER_PARTICLE_A
    return {"N": n_particles, "rows": rows, "output_bytes": rows * STOCK_ROW_BYTES_PRECHECK, "particle_steps": steps,
            "time_s": (steps * ns_per_particle_step * 1e-9) if ns_per_particle_step else None}


def worker(a):
    if a.build == "kelp":
        return worker_kelp(a)
    if a.build == "stock":
        return worker_stock(a)
    if a.build == "wyatt":
        return worker_wyatt(a)
    import numpy as np
    res = {"started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "build": a.build, "layout": a.layout, "N": a.n,
           "probe": bool(a.probe), "cold_read": bool(a.cold_read)}
    out_dir = Path(a.out_dir)
    t_imp = time.perf_counter()
    import parcels
    import parcels.gpu.backend.interfaces as bi
    import parcels.gpu.stream.interfaces as ssi
    import parcels.kelp.interfaces as ki
    import parcels.kelp.run._run as run_mod
    import parcels.kelp.run.interfaces as ri
    gpu = a.build == "gpu"
    if gpu:
        import parcels.gpu.cuda  # noqa: F401  (NumPy shim)
        from numba import cuda
        import parcels.gpu.cuda.interfaces as ci
        import parcels.gpu.device.interfaces as di
        import parcels.gpu.device._device as dev
        import parcels.gpu.step.interfaces as si
    res["import_s"] = time.perf_counter() - t_imp

    split, k3, out_t = {}, {}, {}
    _timed(run_mod, "_resolve_setup_config", "config", split)
    _timed(ki, "convert_mesh", "mesh_conversion", split)
    if gpu:
        import parcels.gpu.step.interfaces as si2
        _timed(si2, "build_step_mesh", "host_step_mesh", split)
        _timed(dev, "plan_device_memory", "plan", split)
        _timed(ci, "allocate_device_soa", "allocations", split)
        _timed(ci, "allocate_record_slots", "allocations", split)
        _timed(ci, "build_step_mesh", "static_upload", split)
    _timed(run_mod, "_setup", "k3", k3)
    _timed(parcels.ParticleFile, "write", "output", out_t)
    _timed(parcels.ParticleFile, "close", "output", out_t)
    rec, prof = make_split_recorder(a), make_profiler(a)       # P5X-I1: both None (nothing installed, no key added) with the flags off
    jit_prev = set()

    t0 = time.perf_counter()
    with np.load(a.release_file) as z:
        lon, lat, zz, rel_t = z["lon"], z["lat"], z["z"], z["release_t"]
    n_all = len(lon)
    if a.probe:                                        # PW2: the first N starts, all released at t = 0, 1 day
        n = min(a.n, n_all)
        lon, lat, zz, rel_t = lon[:n], lat[:n], zz[:n], np.zeros(n)
    else:
        n = n_all
    res["N_run"] = int(n)
    fieldset = _fieldset()
    res["fieldset_s"] = time.perf_counter() - t0

    days = 1 if a.probe else int(a.days)
    if a.probe:                                        # a discarded warm-up execute in the same process (BR3): JIT is warm
        wset = _make_pset(fieldset, lon[:1000], lat[:1000], zz[:1000], np.zeros(min(1000, n)))
        wset.execute([parcels.kernels.AdvectionRK4_3D_KELP], runtime=np.timedelta64(1, "D"), dt=np.timedelta64(int(DT), "s"),
                     verbose_progress=False)
        del wset
        gc.collect()
        res["warmup_executes"] = 1
    k3_warm = k3.get("k3", 0.0)                        # setup time the discarded warm-up execute put into the k3 bucket
    t1 = time.perf_counter()
    pset = _make_pset(fieldset, lon, lat, zz, rel_t)
    res["pset_s"] = time.perf_counter() - t1

    cr = None
    if a.cold_read:
        import cold_read
        paths = [str(Path(M31_STEM + k + ".nc").resolve()) for k in ("U", "V")]    # the run's own u / v files (no T / S in case 2)
        cr = cold_read.ColdReader(paths).install()
    elif gpu:                                          # reader time per record load (DW3), without dropping anything
        import cold_read

        class _Timing(cold_read.ColdReader):
            def drop(self):
                return 0.0
        cr = _Timing([str(Path(M31_STEM + "U.nc").resolve())]).install()

    if gpu:
        cuda.current_context()
        free0, total = cuda.current_context().get_memory_info()
        import threading
        stop = threading.Event()
        seen = {"min_free": int(free0), "n": 0}

        def sample():
            try:
                while not stop.is_set():
                    seen["min_free"] = min(seen["min_free"], int(cuda.current_context().get_memory_info()[0]))
                    seen["n"] += 1
                    stop.wait(0.25)
            except Exception:                                                                # noqa: BLE001
                pass
        sampler = threading.Thread(target=sample, daemon=True, name="bench-free-sampler")
        sampler.start()

    ny = int(np.asarray(run_mod._converted_and_step_mesh(MESH, need_step=False)[0].nlev).shape[0])
    bc9 = _Bc9(pset, ny) if (a.bc9 and not a.probe) else None
    per_day, dumps, bc9_dumps, files = [], {}, {}, []
    launch_seen = 0
    exec_total = 0.0
    for d in range(days):
        path = out_dir / f"traj_day{d + 1:02d}.parquet"
        pf = parcels.ParticleFile(path, outputdt=np.timedelta64(int(OUTPUT_DT), "s"), mode="w")
        t_a = time.perf_counter()
        if prof is not None:
            prof.start()
        try:
            pset.execute([parcels.kernels.AdvectionRK4_3D_KELP], runtime=np.timedelta64(1, "D"), dt=np.timedelta64(int(DT), "s"),
                         output_file=pf, verbose_progress=False)
        finally:
            if prof is not None:
                prof.stop()
        seg_s = time.perf_counter() - t_a
        exec_total += seg_s
        if rec is not None:
            rec.add_window(t_a, t_a + seg_s, {"day": d + 1})
        files.append(str(path))
        row = {"day": d + 1, "execute_s": seg_s}
        soa = ri.kelp_state(pset)                      # HD2 (v) D2H of every column; outside the timed execute
        live = soa.slot_state != int(ri.SlotState.FREE)
        active = soa.slot_state == int(ri.SlotState.ACTIVE)
        alive = active & (soa.kelp_status == int(ri.KelpStatus.ALIVE))
        row.update({"released": int(active.sum()), "alive": int(alive.sum()),
                    "ns_per_particle_step_released": seg_s * 1e9 / (max(int(active.sum()), 1) * STEPS_PER_DAY),
                    "ns_per_particle_step_alive": seg_s * 1e9 / (max(int(alive.sum()), 1) * STEPS_PER_DAY)})
        if gpu:
            ls = di.kelp_launch_stats(pset)
            step_ev = {}
            for name, step_i, nthr, ev, host, compiled in ls.launches[launch_seen:]:
                if name == dev.STEP_KERNEL and step_i >= 0 and not compiled:
                    step_ev[step_i] = step_ev.get(step_i, 0.0) + ev
            if rec is not None:                        # the call's CUDA-event sums (detail, not buckets); window i is the last one added
                rec.windows[-1][2].update(launch_detail(ls.launches[launch_seen:], ls.jit_s, jit_prev, dev.STEP_KERNEL))
                jit_prev = set(ls.jit_s)
            launch_seen = len(ls.launches)
            vals = [step_ev[k] for k in sorted(step_ev)]
            row.update({"kernel_step_median_s": pct(vals, 50), "kernel_step_p95_s": pct(vals, 95), "kernel_step_max_s": max(vals) if vals else None,
                        "kernel_total_s": float(sum(vals))})
        if (d + 1) in DUMP_DAYS and not a.probe:
            order = np.argsort(soa.particle_id[live])
            sel = np.flatnonzero(live)[order]
            dump = {"particle_id": soa.particle_id[sel].copy(), "lon": soa.lon[sel].copy(), "lat": soa.lat[sel].copy(),
                    "z": soa.z[sel].copy(), "kelp_status": soa.kelp_status[sel].copy(), "failure_reason": soa.failure_reason[sel].copy()}
            np.savez(out_dir / f"state_day{d + 1:02d}.npz", **dump)
            dumps[d + 1] = str(out_dir / f"state_day{d + 1:02d}.npz")
            if bc9 is not None:
                bc9_dumps[d + 1] = bc9.counts(dump["lon"], dump["lat"], dump["z"], dump["kelp_status"], dump["failure_reason"])
        if bc9 is not None:
            bc9.add_rows(path, n)
        per_day.append(row)
    if gpu:
        stop.set()
        sampler.join(timeout=30)
        free1 = int(cuda.current_context().get_memory_info()[0])
    res["execute_s"] = exec_total
    res["execute_s_per_day"] = [r["execute_s"] for r in per_day]
    res["per_day"] = per_day
    res["setup_split_s"] = dict(split)
    res["k3_setup_s"] = k3.get("k3")
    res["output_s"] = out_t.get("output")
    res["io_share"] = (out_t["output"] / exec_total) if out_t.get("output") and exec_total > 0 else None
    n_steps = days * STEPS_PER_DAY
    res["n_steps"] = n_steps
    res["particle_steps_released"] = int(sum(r["released"] for r in per_day) * STEPS_PER_DAY)
    res["output_files"] = files
    res["output_bytes_on_disk"] = int(sum(os.path.getsize(f) for f in files))
    st = ssi.kelp_output_stats(pset)
    res["output_stats"] = {"mode": st.mode, "writes": st.writes, "rows": st.rows, "bytes_staged": st.bytes_staged,
                           "write_s_sum": float(sum(st.write_s)), "write_s_median": statistics.median(st.write_s) if st.write_s else None,
                           "write_s_max": max(st.write_s) if st.write_s else None, "backpressure_count": st.backpressure_count,
                           "backpressure_s": st.backpressure_s, "overlap_s": st.overlap_s}
    res["output_bytes_uncompressed_estimate"] = int(st.rows * ROW_BYTES)               # AS6: rows x row bytes
    res["run_config"] = {"w_source": ri.kelp_run_config(pset).w_source.value, "w_surface": ri.kelp_run_config(pset).w_surface.value,
                         "on_exhausted": ri.kelp_run_config(pset).on_exhausted}
    if gpu:
        pf_s = di.kelp_prefetch_stats(pset)
        ls = di.kelp_launch_stats(pset)
        plan = di.kelp_device_plan(pset)
        mem = di.kelp_device_memory(pset)
        step_ev, copy_ev = {}, {}
        threads = 0
        for name, step_i, nthr, ev, host, compiled in ls.launches:
            if compiled:
                continue
            if name == dev.STEP_KERNEL and step_i >= 0:
                step_ev[step_i] = step_ev.get(step_i, 0.0) + ev
                threads += nthr
            elif "gather" not in name.lower() and "scatter" not in name.lower():
                copy_ev[step_i] = copy_ev.get(step_i, 0.0) + ev
        vals = [step_ev[k] for k in sorted(step_ev)]
        res["jit_s"] = {k: float(v) for k, v in ls.jit_s.items()}
        res["kernel_time"] = {"per_step_median_s": pct(vals, 50), "per_step_p95_s": pct(vals, 95), "per_step_max_s": max(vals) if vals else None,
                              "total_s": float(sum(vals))}
        loop = loop_seconds(exec_total, res["k3_setup_s"], k3_warm, res["jit_s"])
        res["execute_loop_s"] = loop
        res["ns_per_particle_step_loop"] = loop * 1e9 / res["particle_steps_released"] if res["particle_steps_released"] and loop > 0 else None
        res["launch_time_max_s"] = max(vals) if vals else None                           # LT1's quantity on this release (I9-1)
        res["sb1_host_outside_kernels_s_per_step"] = (loop - float(sum(vals))) / n_steps if n_steps else None
        res["copy_stream"] = {"w_kernel_time_total_s": float(sum(copy_ev.values())),
                              "per_load_median_s": pct(list(copy_ev.values()), 50), "per_load_p95_s": pct(list(copy_ev.values()), 95)}
        res["prefetch"] = {"pinned": pf_s.pinned, "cold": pf_s.cold, "late_count": pf_s.late_count, "late_total_s": pf_s.late_total_s,
                           "late_max_s": pf_s.late_max_s, "missing": pf_s.missing, "wait_total_s": float(sum(pf_s.wait_s)),
                           "wait_max_s": max(pf_s.wait_s) if pf_s.wait_s else None,
                           "wait_nonzero_steps": [[i, w] for i, w in enumerate(pf_s.wait_s) if w > 0.0][:200],
                           "loads": list(pf_s.loads), "transfers": {k: list(v) for k, v in pf_s.transfers.items()}}
        res["ledger"] = {"current_bytes": mem.current_bytes, "peak_bytes": mem.peak_bytes, "by_tag": dict(mem.by_tag),
                         "plan_total_bytes": plan.total_bytes}
        res["device_wide"] = {"total_bytes": int(total), "baseline_free_bytes": int(free0), "min_free_sampled_bytes": seen["min_free"],
                              "n_samples": seen["n"], "after_run_free_bytes": free1,
                              "peak_used_minus_baseline_bytes": int(free0) - min(seen["min_free"], free1)}
        res["plan"] = {"capacity": plan.capacity, "capacity_source": plan.capacity_source, "ring_depth": plan.ring_depth,
                       "total_bytes": plan.total_bytes, "static_bytes": sum(plan.static_bytes.values()),
                       "staging_bytes": getattr(plan, "staging_bytes", None), "bytes_per_slot": dict(plan.bytes_per_slot)}
        res["plan_dry"] = _dry_plans(a, plan)
    if rec is not None:
        res["split"] = rec.finalize()
        res["split"]["setup"]["detail"] = {"import_s": res["import_s"], "fieldset_s": res["fieldset_s"], "pset_s": res["pset_s"],
                                           "k3_setup_s_total": k3.get("k3"), "k3_setup_s_warmup": k3_warm,
                                           "setup_split_s": dict(split), "jit_s": res.get("jit_s")}
    if prof is not None:
        import soak
        res["profile"] = soak.finish_profile(prof, out_dir, n_steps, exec_total)
    soa = ri.kelp_state(pset)
    listed = (soa.slot_state == int(ri.SlotState.PENDING)) | (soa.slot_state == int(ri.SlotState.ACTIVE))
    evaluated = listed & (soa.kelp_status == int(ri.KelpStatus.ALIVE))
    res["listed_not_evaluated_fraction"] = float(1.0 - evaluated.sum() / listed.sum()) if listed.sum() else None
    res["n_alive"] = int(evaluated.sum())
    if cr is not None:
        reads = cr.summary(RECORD_BYTES)
        res["reader"] = reads if a.cold_read else {k: reads[k] for k in ("n_calls", "reader_s_without_drop", "throughput_bytes_per_s")}
        res["reader"]["records"] = [c["record"] for c in cr.calls][:400]
        cr.uninstall()
    if bc9 is not None:
        res["bc9"] = {"dumps": bc9_dumps,
                      "partial_bottom_entries": int(bc9.entries.sum()) if bc9.entries is not None else None}
    res["state_dumps"] = {str(k): v for k, v in dumps.items()}
    res["host_peak_rss_kb_self"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    res["worker_files"] = {"release_file": a.release_file}
    res["versions"] = _versions(gpu)
    res["parcels_file"] = parcels.__file__
    res["output_mode_env"] = os.environ.get(ssi.OUTPUT_MODE_ENV)
    res["backend"] = bi.resolve_grid_backend("nemo").name
    return res


def _dry_plans(a, plan):
    """BH6 / I8-3: the plan with T and with T + S (dry; the case 2 run itself reads neither)."""
    try:
        import parcels.gpu.device.interfaces as di
        import parcels.kelp.interfaces as ki
        import parcels.gpu.interfaces as gi
        import numpy as np
        mesh = ki.convert_mesh(MESH)
        shape = (int(np.asarray(mesh.e3t).shape[0]), *np.asarray(mesh.nlev).shape)
        out = {}
        for label, tracers in (("T", ("temp",)), ("T+S", ("temp", "salt"))):
            try:
                p = di.plan_device_memory(int(plan.capacity), shape, dict(plan.static_bytes), gi.WSource.CONTINUITY, tracers=tracers)
                out[label] = {"capacity": p.capacity, "record_bytes": p.record_bytes, "ring_bytes": p.ring_bytes,
                              "ring_depth": p.ring_depth, "total_bytes": p.total_bytes, "tracers": list(p.tracers)}
            except Exception as exc:                                                         # noqa: BLE001
                out[label] = f"{type(exc).__name__}: {exc}"
        return out
    except Exception as exc:                                                                 # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"


def _versions(gpu):
    from importlib import metadata
    out = {}
    for n in ("numba", "numba-cuda", "numpy", "xarray", "pyarrow", "netCDF4"):
        try:
            out[n] = metadata.version(n)
        except Exception:                                                                    # noqa: BLE001
            out[n] = None
    return out


# ======================================================================================================================== the driver
def _launch_env(a, out_dir):
    e = dict(os.environ)
    if a.build == "wyatt":                             # WF3: the fork from source via PYTHONPATH, no KELP device env
        for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_CONFIG", "PARCELS_KELP_MESH"):
            e.pop(k, None)
        e["PYTHONPATH"] = WYATT_SRC
        e["ORCHESTRA_GPU_LOCK"] = "held"
        return e
    if a.build == "stock":                             # P5-W2: oracle env, 1 core, no fork / KELP device variables
        for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_CONFIG", "PARCELS_KELP_MESH", "PARCELS_KELP_OUTPUT_MODE"):
            e.pop(k, None)
        for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
            e[k] = "1"
        return e
    if a.build == "gpu":
        e["PARCELS_KELP_DEVICE"] = "cuda"
        e["ORCHESTRA_GPU_LOCK"] = "held"
        n = a.n
        e["PARCELS_KELP_CAPACITY"] = str(-(-n * 5 // 4))                              # BC6: ceil(1.25 N)
        if a.jit_cache == "cold":
            e["NUMBA_CACHE_DIR"] = str(Path(out_dir) / "numba_cache_cold")             # SU1: a fresh, empty cache
        elif a.jit_cache == "warm":
            e["NUMBA_CACHE_DIR"] = str(Path("/home/danliba/bench-runs") / "numba_cache_case2_warm")
    elif a.build == "kelp":                            # oracle env, all cores: no fork variables, no NUMBA_NUM_THREADS cap
        for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_CONFIG", "PARCELS_KELP_MESH", "NUMBA_NUM_THREADS"):
            e.pop(k, None)
        return e
    else:
        e.pop("PARCELS_KELP_DEVICE", None)
        e.pop("PARCELS_KELP_CAPACITY", None)
    if a.output_mode:
        e["PARCELS_KELP_OUTPUT_MODE"] = a.output_mode
    cfg = Path(out_dir) / "kelp_case2.toml"
    cfg.write_text(f'mesh_path = "{MESH}"\nw_source = "continuity"\nw_surface = "residual"\non_exhausted = "stop"\n')
    e["PARCELS_KELP_CONFIG"] = str(cfg)
    e.pop("PARCELS_KELP_MESH", None)
    return e


def src_checkout(a) -> Path:
    """P5X-I1: the checkout whose src/ the worker imports (its `orchestra/bin/run` is the launcher). Default: this driver's own
    checkout, so nothing changes. `--src-repo` names another one explicitly; with --split / --profile on, the checkout `orchestra/bin/run`
    was invoked from (ORCHESTRA_WORKTREE) is used when the driver file lives in a different checkout."""
    p = getattr(a, "src_repo", None)
    if not p and (getattr(a, "split", False) or getattr(a, "profile", False)):
        p = os.environ.get("ORCHESTRA_WORKTREE")
    return Path(p).resolve() if p else REPO


def worker_command(a, out_dir, repo=None, src_repo=None):
    """The locked worker command line. Everything is under `repo` (default: the checkout of this case2.py), so the code that
    runs is the code whose commit is recorded (P5-I3). `src_repo` (P5X-I1, default `repo`): the checkout whose src/ the worker imports;
    only the launcher comes from it, the worker script is always `repo`'s bench/case2.py."""
    repo = Path(repo) if repo else REPO
    src_repo = Path(src_repo) if src_repo else repo
    bin_dir = repo / "orchestra" / "bin"
    gpu = a.build in ("gpu", "wyatt")
    lock = [sys.executable, str(bin_dir / "lock.py"), "machine", "--exclusive", "--"]
    if gpu:
        lock += [sys.executable, str(bin_dir / "lock.py"), "gpu", "--"]
    launcher = ([WYATT_ENV_PY] if a.build == "wyatt"
                else [str(src_repo / "orchestra" / "bin" / ("run-oracle" if a.build in ("kelp", "stock") else "run")), "python"])
    cmd = lock + ["timeout", "-s", "KILL", str(int(a.wall_limit_s)), *launcher,
                  str(repo / "bench" / "case2.py"), "worker", "--build", a.build, "--layout", a.layout, "--n", str(a.n),
                  "--release-file", a.release_file, "--out-dir", str(out_dir), "--days", str(a.days)]
    for flag, on in (("--probe", a.probe), ("--cold-read", a.cold_read), ("--no-bc9", not a.bc9),
                     ("--split", getattr(a, "split", False)), ("--profile", getattr(a, "profile", False))):
        if on:
            cmd.append(flag)
    return cmd


def run(a):
    import bench                                      # bench/bench.py: the BR4 environment block (its main() is guarded)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(a.json_dir).mkdir(parents=True, exist_ok=True)
    gpu = a.build in ("gpu", "wyatt")
    gate = None
    if a.build == "wyatt":
        if a.probe or a.cold_read:
            print("[case2] wyatt: --probe / --cold-read are not supported by the fork adapter")
            return 2
        if a.n >= 2_000_000:                           # P5-W1: the 2M gate on the 1M VRAM peak
            ok, v, why = wyatt_2m_gate(a.gate_1m_json) if a.gate_1m_json else (False, None, "no --gate-1m-json given")
            gate = {"allowed": ok, "one_m_max_memory_reserved_bytes": v, "reason": why}
            if not ok:
                print(f"[case2] wyatt N={a.n} refused by the 2M gate: {why}")
                return 3
    if a.build == "stock" and (a.probe or a.cold_read):
        print("[case2] stock: --probe / --cold-read are not supported by the stock adapter")
        return 2
    split, profile = bool(getattr(a, "split", False)), bool(getattr(a, "profile", False))
    if (split or profile) and a.build != "gpu":
        print(f"[case2] --split / --profile are for the fork_gpu build only (got --build {a.build})")
        return 2
    if split and profile:
        print("[case2] --split and --profile are not combined: the profile slows the run, so a split taken with it is not a timing; run them separately")
        return 2
    src = src_checkout(a)
    tag = f"_{a.tag}" if a.tag else ""
    jp = Path(a.json_dir) / f"case2_{CONTENDER_ID[a.build] if a.build in ('wyatt', 'stock') else a.build}_{a.layout}_{a.n}{'_probe' if a.probe else ''}{tag}.json"
    wj = out_dir / "worker.json"
    if wj.exists():
        wj.unlink()
    cmd = worker_command(a, out_dir, src_repo=src)
    env = _launch_env(a, out_dir)
    if src != REPO and a.build == "gpu" and a.jit_cache == "default":     # never share the driver checkout's numba cache with another src
        env["NUMBA_CACHE_DIR"] = str(src / ".numba_cache")
    smi_before = nvidia_smi_state() if gpu else None
    t0 = time.perf_counter()
    with open(out_dir / "run.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=src, env=env, start_new_session=True)   # src == REPO unless P5X-I1
        rc = proc.wait()
    total = time.perf_counter() - t0
    smi_after = nvidia_smi_state() if gpu else None
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    worker_res = json.load(open(wj)) if wj.exists() else {}
    status = "ok" if rc == 0 and worker_res else ("timeout_or_killed" if rc in (124, -9, 137) else "error")
    if status == "ok" and worker_res.get("status") == "error_grid_edge":      # P5-W2: R-007, a clean end of the run
        status = "error_grid_edge"
    out = {
        "driver": "bench/case2.py", "bench_commit": sh(["git", "rev-parse", "HEAD"], cwd=REPO),
        "bench_dirty": bool(sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO)),
        "case": "bench case 2: Peru crop, M31 records 0-30 (stop), RK4 3-D KELP, continuity + residual, dt 1200 s, output every 4 h, "
                "daily releases (BC5), 30 daily segments",
        "build": a.build, "layout": a.layout, "N": a.n, "probe": bool(a.probe), "cold_read": bool(a.cold_read), "jit_cache": a.jit_cache,
        "release_file": a.release_file, "release_file_sha256": sha256_file(a.release_file),
        "status": status, "exit_code": rc, "wall_total_s": total, "wall_limit_s": a.wall_limit_s,
        "peak_rss_tree_kb": r1.ru_maxrss, "worker": worker_res,
        "gpu_before": smi_before, "gpu_after": smi_after,
        "environment": bench.env_block(CONTENDER_ID[a.build]),
        "env": {k: env.get(k) for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_OUTPUT_MODE", "NUMBA_CACHE_DIR",
                                        "NUMBA_NUM_THREADS")},
        "run_dir": str(out_dir), "log": str(out_dir / "run.log"),
    }
    if split or profile:                               # P5X-I1: two commits when the src checkout is not the driver's (flags off: no new key)
        out["fork_commit"] = sh(["git", "rev-parse", "HEAD"], cwd=src)
        out["fork_dirty"] = bool(sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=src))
        out["src_checkout"], out["bench_checkout"] = str(src), str(REPO)
        out["environment"]["fork_commit"], out["environment"]["fork_dirty"] = out["fork_commit"], out["fork_dirty"]
        out["split_requested"], out["profile_requested"] = split, profile
        if split and "split" in worker_res:
            out["split"] = worker_res["split"]
        if profile and "profile" in worker_res:
            out["profile"] = worker_res["profile"]
    if a.build == "wyatt":
        out["contender"] = "wyatt_gpu"
        out["fork_sha"] = worker_res.get("fork_sha")
        out["gate_2m"] = gate
        out["max_memory_reserved_bytes"] = (worker_res.get("vram") or {}).get("max_memory_reserved_bytes")
        out["not_matched_vs_bc1"] = worker_res.get("not_matched_vs_bc1", WYATT_NOT_MATCHED)
        out["output_row_bytes_precheck"] = WYATT_ROW_BYTES_PRECHECK
    if a.build == "stock":
        out["contender"] = "parcels_stock"
        out["not_matched_vs_bc1"] = worker_res.get("not_matched_vs_bc1", STOCK_NOT_MATCHED)
        out["output_row_bytes_precheck"] = STOCK_ROW_BYTES_PRECHECK
        out["grid_edge"] = worker_res.get("grid_edge")
        out["n_deleted"] = worker_res.get("n_deleted")
        out["rows"] = (worker_res.get("output_stats") or {}).get("rows")
        out["particle_steps_released"] = worker_res.get("particle_steps_released")
        out["particle_steps_basis"] = "released: sum over released of floor((T - release_t)/dt) (WY's)"
        ps, ex = worker_res.get("particle_steps_released"), worker_res.get("execute_s")
        rate = ex * 1e9 / ps if ps and ex and status == "ok" else None
        out["ns_per_particle_step_released"] = rate
        out["precheck_layout_a"] = [stock_precheck(k, rate) for k in (1000, 10_000, 100_000, 1_000_000)]
    if gpu and smi_before:
        out["gpu_name"], out["driver_version"] = smi_before.get("name"), smi_before.get("driver_version")
    json.dump(out, open(jp, "w"), indent=1)
    print(f"[case2] {a.build} layout {a.layout} N={a.n}: {status} rc={rc} -> {jp}")
    return 0 if status == "ok" else 1


def release(a):
    import release_case2 as rc2
    s = rc2.draw_case2_starts(a.layout, a.n, a.seed)
    p = Path(a.out_dir) / f"release_layout_{a.layout}_{a.n}.npz"
    sha = rc2.write_release_file(s, p)
    print(json.dumps({"file": str(p), "sha256": sha, "n_eligible": s["n_eligible"]}))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("release")
    p.add_argument("--layout", required=True, choices=("a", "b", "c"))
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--seed", type=int, default=20131001)
    p.add_argument("--out-dir", required=True)
    for name in ("run", "worker"):
        p = sub.add_parser(name)
        p.add_argument("--build", required=True, choices=BUILDS)
        p.add_argument("--layout", required=True, choices=("a", "b", "c"))
        p.add_argument("--n", type=int, required=True)
        p.add_argument("--release-file", required=True)
        p.add_argument("--out-dir", required=True)
        p.add_argument("--days", type=int, default=30)
        p.add_argument("--probe", action="store_true")
        p.add_argument("--cold-read", action="store_true")
        p.add_argument("--no-bc9", dest="bc9", action="store_false")
        p.add_argument("--split", action="store_true", help="fork_gpu only: per-part timing split (JSON `split`; P5X-I1)")
        p.add_argument("--profile", action="store_true", help="fork_gpu only: pyinstrument profile of the execute calls (JSON `profile`; not with --split)")
        if name == "run":
            p.add_argument("--src-repo", default=None, help="checkout whose src/ the worker imports (default: this driver's checkout; "
                                                            "with --split / --profile the checkout orchestra/bin/run was invoked from)")
            p.add_argument("--json-dir", required=True)
            p.add_argument("--jit-cache", choices=["default", "cold", "warm"], default="default")
            p.add_argument("--output-mode", choices=["async", "sync"], default=None)
            p.add_argument("--wall-limit-s", type=float, default=21600.0)
            p.add_argument("--tag", default="")
            p.add_argument("--gate-1m-json", default=None, help="wyatt, N >= 2M: the 1M run's JSON (VRAM gate, <= 4.5 GB reserved)")
    a = ap.parse_args()
    if a.cmd == "release":
        release(a)
    elif a.cmd == "run":
        sys.exit(run(a))
    else:
        t = time.perf_counter()
        res = worker(a)
        res["worker_wall_s"] = time.perf_counter() - t
        json.dump(res, open(Path(a.out_dir) / "worker.json", "w"), indent=1, default=str)
        print("EXECUTE_S", res["execute_s"])


if __name__ == "__main__":
    main()
