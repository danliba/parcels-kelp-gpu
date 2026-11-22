"""P0-T6 stock-Parcels golden run (oracle env, Parcels 6befcc70): nemo_to_sgrid + from_sgrid_conventions
(CGrid_Velocity auto-selected for the C-grid U/V), 3-D RK4 (AdvectionRK4_3D, W from grid_W: stock Parcels cannot compute W),
dt 1200 s, output every 4 h (14400 s, D-021), parquet. Particles in an error state are deleted by the DeleteOnError recovery kernel (stock pattern, D-022) and logged to parcels_deletions.csv. NaN land set to 0 on U, V, W (as KELP does for u/v; stock needs finite data).

    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_parcels.py --days 10 --out-dir <dir> --release <release_set.txt>
"""
import argparse, time, json
import numpy as np, xarray as xr
import parcels

D = "/home/danliba/data/derived/p0"
F = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
ap = argparse.ArgumentParser()
ap.add_argument("--days", type=int, required=True); ap.add_argument("--out-dir", required=True)
ap.add_argument("--release", required=True)
a = ap.parse_args()

def load(kind, var):
    da = xr.open_dataset(F + kind + ".nc")[var]
    return da.fillna(0.0)

coords = xr.open_dataset(f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc")[["glamf", "gphif"]]
ds = parcels.convert.nemo_to_sgrid(
    fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
fieldset = parcels.FieldSet.from_sgrid_conventions(ds)
fieldset.describe()

DELETIONS = []   # (particle_id, state_code, time, x, y, z) for every particle deleted by the recovery kernel


def DeleteOnError(particles, fieldset):
    """Recovery kernel (stock Parcels pattern, D-022): a particle that hits any error state (grid search failure, out of bounds,
    through surface, interpolation) is deleted instead of aborting the run, and logged (id, status code, time, last position)."""
    err = particles.state >= parcels.StatusCode.Error
    if np.any(err):
        for pid, st, t, x, y, z in zip(np.asarray(particles.particle_id)[err], np.asarray(particles.state)[err],
                                       np.asarray(particles.t)[err], np.asarray(particles.x)[err],
                                       np.asarray(particles.y)[err], np.asarray(particles.z)[err]):
            DELETIONS.append((int(pid), int(st), t, float(x), float(y), float(z)))
    particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)


rel = np.loadtxt(a.release, comments="#")
lon, lat, z = rel[:, 0], rel[:, 1], rel[:, 2]
pset = parcels.ParticleSet(fieldset=fieldset, x=lon, y=lat, z=z)
pfile = parcels.ParticleFile(f"{a.out_dir}/parcels_traj.parquet", outputdt=np.timedelta64(14400, "s"), mode="w")
t0 = time.time()
pset.execute([parcels.kernels.AdvectionRK4_3D_KELP, DeleteOnError], runtime=np.timedelta64(a.days, "D"), dt=np.timedelta64(1200, "s"),
             output_file=pfile)
wall = time.time() - t0
import csv
NAMES = {50: "other", 51: "other", 52: "grid_search", 60: "out_of_bounds", 61: "surface_hit_cross", 70: "other"}
T0 = np.datetime64("2013-10-01T12:00:00")
with open(f"{a.out_dir}/parcels_deletions.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["particle_id", "time_s", "status_code", "type", "last_lon", "last_lat", "last_depth_m"])
    for pid, st, t, x, y, z in DELETIONS:
        ts = (t - T0) / np.timedelta64(1, "s") if isinstance(t, np.datetime64) else float(t)
        w.writerow([pid, ts, st, NAMES.get(st, "other"), x, y, z])
json.dump({"wall_s": wall, "parcels_version": parcels.__version__, "days": a.days},
          open(f"{a.out_dir}/parcels_runtime.json", "w"))
print("WALL_S", wall)
