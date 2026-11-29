"""One benchmark run of one contender (called by bench.py under the machine lock; thread env vars are set by the caller).
Writes <out-dir>/worker.json with the split timings. Heavy imports are done per contender.

    worker.py --contender {parcels_stock,kelp,fork_cpu} --release <file> --days D --out-dir <dir>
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
    ap.add_argument("--contender", required=True, choices=["parcels_stock", "kelp", "fork_cpu"])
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
    else:
        run_kelp(a, res)
    res["worker_wall_s"] = time.perf_counter() - t_worker
    json.dump(res, open(f"{a.out_dir}/worker.json", "w"), indent=1)
    print("EXECUTE_S", res["execute_s"])


main()
