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
import gc
import json
import math
import os
import resource
import statistics
import subprocess
import sys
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
BUILDS = ("gpu", "cpu", "kelp")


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


def worker(a):
    if a.build == "kelp":
        return worker_kelp(a)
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
        pset.execute([parcels.kernels.AdvectionRK4_3D_KELP], runtime=np.timedelta64(1, "D"), dt=np.timedelta64(int(DT), "s"),
                     output_file=pf, verbose_progress=False)
        seg_s = time.perf_counter() - t_a
        exec_total += seg_s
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
        loop = exec_total - (res["k3_setup_s"] or 0.0) - sum(res["jit_s"].values())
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


def worker_command(a, out_dir, repo=None):
    """The locked worker command line. Everything is under `repo` (default: the checkout of this case2.py), so the code that
    runs is the code whose commit is recorded (P5-I3)."""
    repo = Path(repo) if repo else REPO
    bin_dir = repo / "orchestra" / "bin"
    gpu = a.build == "gpu"
    lock = [sys.executable, str(bin_dir / "lock.py"), "machine", "--exclusive", "--"]
    if gpu:
        lock += [sys.executable, str(bin_dir / "lock.py"), "gpu", "--"]
    launcher = "run-oracle" if a.build == "kelp" else "run"
    cmd = lock + ["timeout", "-s", "KILL", str(int(a.wall_limit_s)), str(bin_dir / launcher), "python",
                  str(repo / "bench" / "case2.py"), "worker", "--build", a.build, "--layout", a.layout, "--n", str(a.n),
                  "--release-file", a.release_file, "--out-dir", str(out_dir), "--days", str(a.days)]
    for flag, on in (("--probe", a.probe), ("--cold-read", a.cold_read), ("--no-bc9", not a.bc9)):
        if on:
            cmd.append(flag)
    return cmd


def run(a):
    import bench                                      # bench/bench.py: the BR4 environment block (its main() is guarded)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(a.json_dir).mkdir(parents=True, exist_ok=True)
    gpu = a.build == "gpu"
    tag = f"_{a.tag}" if a.tag else ""
    jp = Path(a.json_dir) / f"case2_{a.build}_{a.layout}_{a.n}{'_probe' if a.probe else ''}{tag}.json"
    wj = out_dir / "worker.json"
    if wj.exists():
        wj.unlink()
    cmd = worker_command(a, out_dir)
    env = _launch_env(a, out_dir)
    smi_before = nvidia_smi_state() if gpu else None
    t0 = time.perf_counter()
    with open(out_dir / "run.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=REPO, env=env, start_new_session=True)
        rc = proc.wait()
    total = time.perf_counter() - t0
    smi_after = nvidia_smi_state() if gpu else None
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    worker_res = json.load(open(wj)) if wj.exists() else {}
    status = "ok" if rc == 0 and worker_res else ("timeout_or_killed" if rc in (124, -9, 137) else "error")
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
        "environment": bench.env_block({"gpu": "fork_gpu", "cpu": "fork_cpu", "kelp": "kelp"}[a.build]),
        "env": {k: env.get(k) for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_OUTPUT_MODE", "NUMBA_CACHE_DIR",
                                        "NUMBA_NUM_THREADS")},
        "run_dir": str(out_dir), "log": str(out_dir / "run.log"),
    }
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
        if name == "run":
            p.add_argument("--json-dir", required=True)
            p.add_argument("--jit-cache", choices=["default", "cold", "warm"], default="default")
            p.add_argument("--output-mode", choices=["async", "sync"], default=None)
            p.add_argument("--wall-limit-s", type=float, default=21600.0)
            p.add_argument("--tag", default="")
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
