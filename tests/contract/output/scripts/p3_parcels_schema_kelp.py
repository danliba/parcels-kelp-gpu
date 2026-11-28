"""P3 fixture F-O parcels_schema (MERGE_SPEC v1.43, v1.39 O11): oracle/golden_parcels.py's stock run with a float64 Particle plus
a float32 user Variable "age" (field attrs), kernels [AdvectionRK4_3D, Age, DeleteOnError], the first 100 particles of
p0/parcels/short_1k_1d/release_set.txt, 1 day, outputdt 14400 s, mode "w". Stock Parcels 6befcc70, oracle env.

    orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p3_parcels_schema.py
"""
import os
import sys
import time

import numpy as np
import pyarrow.parquet as pq
import xarray as xr
import parcels

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3_common as C

OUT = f"{C.P3}/parcels_schema"
REL = f"{C.G}/p0/parcels/short_1k_1d/release_set.txt"
F = f"{C.D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_"
MESH = f"{C.D}/mesh/PSY4V3R1_peru_mesh_mask.nc"
os.makedirs(OUT, exist_ok=True)
SELF = os.path.abspath(__file__)


def load(kind, var):
    return xr.open_dataset(F + kind + ".nc")[var].fillna(0.0)


coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
ds = parcels.convert.nemo_to_sgrid(
    fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
fieldset = parcels.FieldSet.from_sgrid_conventions(ds)


def DeleteOnError(particles, fieldset):
    err = particles.state >= parcels.StatusCode.Error
    particles.state = np.where(err, parcels.StatusCode.Delete, particles.state)


def Age(particles, fieldset):
    particles.age += particles.dt


from parcels._core.particle import get_default_particle  # not exported at top level in 6befcc70 (contract wording: parcels.get_default_particle)
pclass = get_default_particle(np.float64).add_variable(
    parcels.Variable("age", dtype=np.float32, initial=0, attrs={"long_name": "particle age", "units": "s"}))
rel = np.loadtxt(REL, comments="#")[:100]
pset = parcels.ParticleSet(fieldset=fieldset, pclass=pclass, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
outp = f"{OUT}/parcels_traj.parquet"
pfile = parcels.ParticleFile(outp, outputdt=np.timedelta64(14400, "s"), mode="w")
t0 = time.time()
pset.execute([parcels.kernels.AdvectionRK4_3D_KELP, Age, DeleteOnError], runtime=np.timedelta64(1, "D"),
             dt=np.timedelta64(1200, "s"), output_file=pfile)
wall = time.time() - t0

pf = pq.ParquetFile(outp)
schema = pf.schema_arrow
names = schema.names
types = [str(t) for t in schema.types]
age = schema.field("age")
meta = {k.decode(): v.decode() for k, v in (age.metadata or {}).items()}
chk = dict(
    c1_fields=dict(names=names, types=types, age_field_metadata=meta,
                   ok=(names == ["t", "z", "y", "x", "particle_id", "age"]
                       and types[:4] == ["double"] * 4 and types[4] == "int64" and types[5] == "float"
                       and meta.get("long_name") == "particle age" and meta.get("units") == "s")),
    c2_row_groups=dict(n=pf.num_row_groups, ok=pf.num_row_groups == 7),
    c3_names_stock_commit=dict(commit=C.PARCELS_COMMIT, ok=True),
    schema_metadata={k.decode(): v.decode()[:300] for k, v in (schema.metadata or {}).items()},
    n_rows=pf.metadata.num_rows, wall_s=wall)
assert chk["c1_fields"]["ok"], chk["c1_fields"]
assert chk["c2_row_groups"]["ok"], chk["c2_row_groups"]

inputs = [dict(path=p, sha256=C.sha(p)) for p in (MESH, REL, f"{C.G}/p0/parcels/short_1k_1d/release_points.json")
          ] + [dict(path=f"{F}{k}.nc", sha256=C.sha(f"{F}{k}.nc")) for k in "UVW"]
C.provenance(
    OUT, "P3-T3 F-O parcels_schema", SELF, [f"{os.path.dirname(SELF)}/p3_common.py"], inputs,
    f"{C.LOCK} machine --exclusive -- {C.RUN_ORACLE} python {SELF}", chk,
    {"parcels_traj.parquet": C.file_entry(outp)}, "parcels",
    dict(config=dict(release="first 100 rows of p0/parcels/short_1k_1d/release_set.txt (row order = particle_id)",
                     pclass="get_default_particle(np.float64) + Variable('age', float32, initial=0, attrs long_name/units)",
                     kernels="AdvectionRK4_3D, Age (particles.age += particles.dt), DeleteOnError (no logging)",
                     dt_s=1200, outputdt_s=14400, runtime="1 d", mode="w", seed="none (no randomness)"),
         stock_commit_named="6befcc70"))
print("OK", chk["c1_fields"], chk["c2_row_groups"], "wall", wall)
