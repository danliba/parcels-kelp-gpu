"""One benchmark run of one contender (called by bench.py under the machine lock; thread env vars are set by the caller).
Writes <out-dir>/worker.json with the split timings. Heavy imports are done per contender.

    worker.py --contender {parcels_stock,kelp,fork_cpu,fork_gpu,wyatt_gpu} --release <file> --days D --out-dir <dir>
"""
import argparse, csv, datetime, json, os, time
from importlib import metadata

D = "/home/danliba/data/derived/p0"
F = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
MESH = f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc"
DT = 1200.0


def versions(names):
    out = {}
    for n in names:
        try:
            out[n] = metadata.version(n)
        except Exception:
            out[n] = None
    return out


def run_parcels(a, kernel_name, res):
    import numpy as np, xarray as xr
    t_imp = time.perf_counter()
    import parcels
    res["import_s"] = time.perf_counter() - t_imp
    t0 = time.perf_counter()

    def load(kind, var):
        return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)
    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    fieldset = parcels.FieldSet.from_sgrid_conventions(ds)
    deleted = []

    def DeleteOnError(particles, fieldset):
        """Delete-on-error recovery kernel (as oracle/golden_parcels.py, D-022); the log is reduced to (id, status)."""
        err = particles.state >= parcels.StatusCode.Error
        if np.any(err):
            for pid, st in zip(np.asarray(particles.particle_id)[err], np.asarray(particles.state)[err]):
                deleted.append((int(pid), int(st)))
        particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)

    rel = np.loadtxt(a.release, comments="#")
    pset = parcels.ParticleSet(fieldset=fieldset, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
    pfile = parcels.ParticleFile(f"{a.out_dir}/traj.parquet", outputdt=np.timedelta64(14400, "s"), mode="w")
    kern = getattr(parcels.kernels, kernel_name)
    res["setup_s"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    pset.execute([kern, DeleteOnError], runtime=np.timedelta64(a.days, "D"), dt=np.timedelta64(1200, "s"),
                 output_file=pfile)
    res["execute_s"] = time.perf_counter() - t1
    res["output_s"] = None   # parquet writes happen inside execute (every outputdt); not separable without patching
    res["n_deleted"] = len(deleted)
    res["n_alive"] = int(len(rel) - len(deleted))
    with open(f"{a.out_dir}/deletions.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["particle_id", "status_code"]); w.writerows(deleted)
    res["versions"] = versions(["parcels", "numba", "numpy", "xarray"]); res["versions"]["parcels_module"] = parcels.__version__
    res["parcels_file"] = parcels.__file__
    res["kernel"] = kernel_name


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


def _percentile(values, q):
    import numpy as np
    return float(np.percentile(np.asarray(values, np.float64), q)) if len(values) else None


def run_fork_gpu(a, res):
    """fork_gpu (G4.6, MERGE_SPEC v1.61 BR3): the fork's GPU build (PARCELS_KELP_DEVICE=cuda, set by bench.py) on the same
    fieldset / release as fork_cpu. Besides the common fields it records the K3 setup split (config, mesh conversion, host step
    mesh, plan, allocations, static upload; SU3), the first record's cold load, JIT time, the launch and prefetch statistics, the
    ledger and the device-wide figures (AS4), and the listed-but-not-evaluated thread fraction (DS3). Every duration is perf_counter."""
    import threading
    import numpy as np, xarray as xr
    t_imp = time.perf_counter()
    import parcels
    import parcels.gpu.cuda  # noqa: F401  (NumPy shim)
    from numba import cuda
    import parcels.gpu.cuda.interfaces as ci
    import parcels.gpu.device.interfaces as di
    import parcels.gpu.device._device as dev
    import parcels.gpu.step.interfaces as si
    import parcels.kelp.interfaces as ki
    import parcels.kelp.run._run as run_mod
    import parcels.kelp.run.interfaces as ri
    res["import_s"] = time.perf_counter() - t_imp
    split = {}
    _timed(run_mod, "_resolve_setup_config", "config", split)
    _timed(ki, "convert_mesh", "mesh_conversion", split)
    _timed(si, "build_step_mesh", "host_step_mesh", split)
    _timed(dev, "plan_device_memory", "plan", split)
    _timed(ci, "allocate_device_soa", "allocations", split)
    _timed(ci, "allocate_record_slots", "allocations", split)
    _timed(ci, "build_step_mesh", "static_upload", split)
    k3 = {}
    _timed(run_mod, "_setup", "k3", k3)
    out_t = {}
    _timed(parcels.ParticleFile, "write", "output", out_t)
    nv = sh_smi_used_mib()
    t0 = time.perf_counter()

    def load(kind, var):
        return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)
    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    fieldset = parcels.FieldSet.from_sgrid_conventions(ds)
    rel = np.loadtxt(a.release, comments="#")
    pset = parcels.ParticleSet(fieldset=fieldset, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
    pfile = parcels.ParticleFile(f"{a.out_dir}/traj.parquet", outputdt=np.timedelta64(14400, "s"), mode="w")
    res["setup_s"] = time.perf_counter() - t0
    cuda.current_context()                                   # AS4 (2): the baseline right after context creation
    free0, total = cuda.current_context().get_memory_info()
    stop = threading.Event()
    seen = {"min_free": int(free0), "n": 0}

    def sample():                                            # a paced sampler thread of the measuring process (OPEN-74 (a))
        try:
            while not stop.is_set():
                seen["min_free"] = min(seen["min_free"], int(cuda.current_context().get_memory_info()[0]))
                seen["n"] += 1
                stop.wait(0.25)
        except Exception:                                    # noqa: BLE001
            pass
    sampler = threading.Thread(target=sample, daemon=True, name="bench-free-sampler")
    sampler.start()
    t1 = time.perf_counter()
    pset.execute([parcels.kernels.AdvectionRK4_3D_KELP], runtime=np.timedelta64(a.days, "D"), dt=np.timedelta64(1200, "s"),
                 output_file=pfile)
    res["execute_s"] = time.perf_counter() - t1
    stop.set(); sampler.join(timeout=30)
    free1 = int(cuda.current_context().get_memory_info()[0])
    res["output_s"] = out_t.get("output")
    res["k3_setup_s"] = k3.get("k3")
    res["setup_split_s"] = dict(split)
    pf = di.kelp_prefetch_stats(pset)
    ls = di.kelp_launch_stats(pset)
    plan = di.kelp_device_plan(pset)
    res["first_record_s"] = float(pf.wait_s[0]) if pf.wait_s else None            # cold load of idx_a, idx_b incl. the W kernel
    res["jit_s"] = {k: float(v) for k, v in ls.jit_s.items()}
    loop = res["execute_s"] - (res["k3_setup_s"] or 0.0) - (res["first_record_s"] or 0.0) - sum(res["jit_s"].values())
    res["execute_loop_s"] = loop
    n_steps = int(a.days * 86400 / DT)
    res["ns_per_particle_step_loop"] = loop * 1e9 / (len(rel) * n_steps) if loop > 0 else None
    step_name = dev.STEP_KERNEL
    per_step, copy_step, names = {}, {}, set()
    for name, step_i, n, ev, host, compiled in ls.launches:
        names.add(name)
        if compiled:
            continue
        if name == step_name and step_i >= 0:
            per_step[step_i] = per_step.get(step_i, 0.0) + ev
        elif "gather" not in name.lower() and "scatter" not in name.lower():
            copy_step[step_i] = copy_step.get(step_i, 0.0) + ev
    vals = [per_step[k] for k in sorted(per_step)]
    threads = sum(n for name, step_i, n, ev, host, compiled in ls.launches if name == step_name and not compiled)
    res["kernel_time"] = {"per_step_median_s": _percentile(vals, 50), "per_step_p95_s": _percentile(vals, 95),
                          "per_step_max_s": max(vals) if vals else None, "total_s": float(sum(vals)),
                          "particles_per_s": (threads / sum(vals)) if vals and sum(vals) > 0 else None}
    cv = [copy_step[k] for k in sorted(copy_step)]
    res["copy_stream"] = {"w_kernel_time_total_s": float(sum(cv)), "per_load_median_s": _percentile(cv, 50),
                          "per_load_p95_s": _percentile(cv, 95)}
    res["launch_names"] = sorted(names)
    res["prefetch"] = {"pinned": pf.pinned, "cold": pf.cold, "late_count": pf.late_count, "late_total_s": pf.late_total_s,
                       "late_max_s": pf.late_max_s, "missing": pf.missing, "wait_total_s": float(sum(pf.wait_s)),
                       "wait_max_s": max(pf.wait_s) if pf.wait_s else None, "loads": list(pf.loads),
                       "transfers": {k: list(v) for k, v in pf.transfers.items()}}
    mem = di.kelp_device_memory(pset)
    res["ledger"] = {"current_bytes": mem.current_bytes, "peak_bytes": mem.peak_bytes, "by_tag": dict(mem.by_tag),
                     "plan_total_bytes": plan.total_bytes}
    res["device_wide"] = {"total_bytes": int(total), "baseline_free_bytes": int(free0), "min_free_sampled_bytes": seen["min_free"],
                          "n_samples": seen["n"], "after_run_free_bytes": free1,
                          "peak_used_minus_baseline_bytes": int(free0) - min(seen["min_free"], free1),
                          "nvidia_smi_used_mib_before_context": nv}
    res["plan"] = {"capacity": plan.capacity, "capacity_source": plan.capacity_source, "ring_depth": plan.ring_depth,
                   "total_bytes": plan.total_bytes, "static_bytes": sum(plan.static_bytes.values())}
    soa = ri.kelp_state(pset)
    listed = (soa.slot_state == ri.SlotState.PENDING) | (soa.slot_state == ri.SlotState.ACTIVE)
    evaluated = listed & (soa.kelp_status == ri.KelpStatus.ALIVE)
    res["listed_not_evaluated_fraction"] = float(1.0 - evaluated.sum() / listed.sum()) if listed.sum() else None
    n_alive = int((soa.kelp_status[soa.slot_state != ri.SlotState.FREE] == ri.KelpStatus.ALIVE).sum())
    res["n_alive"] = n_alive
    res["n_deleted"] = int(len(rel) - n_alive)
    res["versions"] = versions(["parcels", "numba", "numba-cuda", "numpy", "xarray"])
    res["versions"]["parcels_module"] = parcels.__version__
    res["parcels_file"] = parcels.__file__
    res["kernel"] = "AdvectionRK4_3D_KELP"
    res["device"] = "cuda"


def sh_smi_used_mib():
    """AS4 (2): the outside baseline from nvidia-smi before the context, if the tool exists."""
    import shutil, subprocess
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return None
    try:
        p = subprocess.run([exe, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True,
                           timeout=60)
        return float(p.stdout.strip().splitlines()[0]) if p.returncode == 0 and p.stdout.strip() else None
    except Exception:                                        # noqa: BLE001
        return None


def run_wyatt_gpu(a, res):
    """wyatt_gpu (P4-W2, D-147/D-153): Wyatt Sieminski's fork (read-only clone on PYTHONPATH, WF3 env) on torch / CUDA. Thin
    adapter, no fork code copied: the stock case-1 path of run_parcels, then fieldset.to_windowed_arrays(torch, device='cuda')
    with the NoPrefetcher, an array-API DeleteOnError, torch.cuda.synchronize() before every timed boundary; perf_counter only."""
    import numpy as np, xarray as xr, torch
    t_imp = time.perf_counter()
    import parcels
    from parcels._prefetch import NoPrefetcher
    res["import_s"] = time.perf_counter() - t_imp
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()

    def load(kind, var):
        return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)
    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    fieldset = parcels.FieldSet.from_sgrid_conventions(ds)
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

    rel = np.loadtxt(a.release, comments="#")
    pset = parcels.ParticleSet(fieldset=fieldset, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
    pfile = parcels.ParticleFile(f"{a.out_dir}/traj.parquet", outputdt=np.timedelta64(14400, "s"), mode="w")
    kern = parcels.kernels.AdvectionRK4_3D
    torch.cuda.synchronize()
    res["setup_s"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    pset.execute([kern, DeleteOnError], runtime=np.timedelta64(a.days, "D"), dt=np.timedelta64(1200, "s"),
                 output_file=pfile)
    torch.cuda.synchronize()
    res["execute_s"] = time.perf_counter() - t1
    res["output_s"] = None   # parquet writes happen inside execute
    res["n_deleted"] = len(deleted)
    res["n_alive"] = int(len(rel) - len(deleted))
    with open(f"{a.out_dir}/deletions.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["particle_id", "status_code"]); w.writerows(deleted)
    res["vram"] = {"max_memory_allocated_bytes": int(torch.cuda.max_memory_allocated()),
                   "max_memory_reserved_bytes": int(torch.cuda.max_memory_reserved())}
    res["prefetcher"] = "NoPrefetcher"
    res["array_library"] = "torch"; res["device"] = "cuda"
    res["versions"] = versions(["parcels", "numpy", "xarray", "torch", "array-api-compat", "zarr", "dask"])
    res["versions"].update({"parcels_module": parcels.__version__, "torch_module": torch.__version__,
                            "torch_cuda": torch.version.cuda, "device_name": torch.cuda.get_device_name(0),
                            "fork_sha": _git_sha("/home/danliba/parcels-wyatt")})
    res["parcels_file"] = parcels.__file__
    res["kernel"] = "AdvectionRK4_3D"


def _git_sha(path):
    import subprocess
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:
        return None


def run_kelp(a, res):
    import numpy as np, yaml
    from pathlib import Path
    t_imp = time.perf_counter()
    import kelp
    from kelp.core.config import load_config
    from kelp.tracking import run_tracking
    res["import_s"] = time.perf_counter() - t_imp
    n_steps = int(a.days * 86400 / DT)
    cfg = {
        "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
        "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True, "output_freq": 12},
        "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": MESH},
        "data": {"ncinput": F + "T.nc", "inicloud": a.release, "output_path": f"{a.out_dir}/kelp_traj.nc",
                 "time_averaging": "instant"},
        "time": {"start_time_idx": 0, "n_steps": n_steps, "on_exhausted": "stop"},
    }
    cfgp = Path(a.out_dir) / "kelp_config.yaml"
    cfgp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    c = load_config(str(cfgp))
    t0 = time.perf_counter()
    recs = run_tracking(c, verbose=False)
    wall = time.perf_counter() - t0
    # run_tracking reads mesh + forcing, steps and streams output in one call: setup/output are not separable through
    # the entry point, so execute_s is the whole call (includes mesh/forcing load and the NetCDF stream).
    res["setup_s"] = None; res["execute_s"] = wall; res["output_s"] = None
    n_rel = int(np.loadtxt(a.release, comments="#").shape[0])
    import xarray as xr
    with xr.open_dataset(f"{a.out_dir}/kelp_traj.nc") as d:   # status flags: 1 alive, 2 beached, 3 outside, 4 not_released
        alive = int((d["status"].isel(time=-1).values == 1).sum())
    res["n_alive"] = alive
    res["n_deleted"] = None if alive is None else n_rel - alive
    res["numba_threads"] = os.environ.get("NUMBA_NUM_THREADS")
    res["versions"] = versions(["kelp-tracker", "numba", "numpy", "xarray"]); res["versions"]["kelp_module"] = getattr(kelp, "__version__", None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contender", required=True, choices=["parcels_stock", "kelp", "fork_cpu", "fork_gpu", "wyatt_gpu"])
    ap.add_argument("--release", required=True); ap.add_argument("--days", type=float, required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    a.days = int(a.days)
    res = {"worker_start": time.monotonic(), "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    t_worker = time.perf_counter()
    if a.contender == "parcels_stock":
        run_parcels(a, "AdvectionRK4_3D", res)
    elif a.contender == "fork_cpu":
        run_parcels(a, "AdvectionRK4_3D_KELP", res)
    elif a.contender == "fork_gpu":
        run_fork_gpu(a, res)
    elif a.contender == "wyatt_gpu":
        run_wyatt_gpu(a, res)
    else:
        run_kelp(a, res)
    res["worker_wall_s"] = time.perf_counter() - t_worker
    json.dump(res, open(f"{a.out_dir}/worker.json", "w"), indent=1)
    print("EXECUTE_S", res["execute_s"])


main()
