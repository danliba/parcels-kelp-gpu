"""P3 fixture F-A stock run (MERGE_SPEC v1.43, P3-T1f): oracle/golden_parcels.py with the F-A paths (nemo_to_sgrid with glamf / gphif, fillna(0.0),
from_sgrid_conventions, pclass get_default_particle(np.float64) (D-078), [AdvectionRK4_3D, DeleteOnError], dt 1200 s, 10 days, outputdt 14400 s). Stock Parcels 6befcc70.

    orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p3_analytic_stock.py \
        [--src DIR (mesh_mask.nc, forcing, release_set.txt; default the F-A golden dir)] [--out DIR (default = --src)]
"""
import argparse
import csv
import json
import os
import time

import numpy as np
import xarray as xr
import parcels
from parcels._core.particle import get_default_particle  # not exported at top level in 6befcc70 (D-076 (2))

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="/home/danliba/data/golden/p3/analytic_sphere")
ap.add_argument("--out", default=None)
ap.add_argument("--scratch-json", default="/home/danliba/oracle-scratch/p3_analytic/stock.json")
a = ap.parse_args()
OUT = a.out or a.src
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.dirname(a.scratch_json), exist_ok=True)
F = f"{a.src}/analytic_1d_20131001_20131011_grid_"


def load(kind, var):
    return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)


coords = xr.open_dataset(f"{a.src}/mesh_mask.nc")[["glamf", "gphif"]]
ds = parcels.convert.nemo_to_sgrid(
    fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
fieldset = parcels.FieldSet.from_sgrid_conventions(ds)

DELETIONS = []


def DeleteOnError(particles, fieldset):
    err = particles.state >= parcels.StatusCode.Error
    if np.any(err):
        for pid, st, t, x, y, z in zip(np.asarray(particles.particle_id)[err], np.asarray(particles.state)[err],
                                       np.asarray(particles.t)[err], np.asarray(particles.x)[err],
                                       np.asarray(particles.y)[err], np.asarray(particles.z)[err]):
            DELETIONS.append((int(pid), int(st), t, float(x), float(y), float(z)))
    particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)


rel = np.loadtxt(f"{a.src}/release_set.txt", comments="#")
pset = parcels.ParticleSet(fieldset=fieldset, pclass=get_default_particle(np.float64), x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
pfile = parcels.ParticleFile(f"{OUT}/stock_traj.parquet", outputdt=np.timedelta64(14400, "s"), mode="w")
t0 = time.time()
pset.execute([parcels.kernels.AdvectionRK4_3D, DeleteOnError], runtime=np.timedelta64(10, "D"), dt=np.timedelta64(1200, "s"),
             output_file=pfile)
wall = time.time() - t0
T0 = np.datetime64("2013-10-01T12:00:00")
with open(f"{OUT}/stock_deletions.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["particle_id", "time_s", "status_code", "last_lon", "last_lat", "last_depth_m"])
    for pid, st, t, x, y, z in DELETIONS:
        ts = (t - T0) / np.timedelta64(1, "s") if isinstance(t, np.datetime64) else float(t)
        w.writerow([pid, ts, st, x, y, z])
json.dump(dict(wall_s=wall, parcels_version=parcels.__version__, dt_s=1200, outputdt_s=14400, runtime="10 d",
               pclass="get_default_particle(np.float64)", kernels="AdvectionRK4_3D, DeleteOnError", n_deleted=len(DELETIONS)), open(a.scratch_json, "w"))
print("WALL_S", wall, "deleted", len(DELETIONS))
