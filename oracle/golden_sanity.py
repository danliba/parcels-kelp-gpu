"""P0-T6 run-3 sanity checks and KELP-vs-Parcels comparison (reported only). Reads the golden trajectories, writes JSON.

    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/golden_sanity.py --kelp-dir <dir> --parcels-dir <dir> --out <json>

Time alignment: both outputs are on the 4 h axis. KELP has no t = 0 record (first record = release + 4 h); Parcels has t = 0.
Everything is aligned on elapsed seconds since the release time 2013-10-01T12:00 (KELP time axis minus that instant; Parcels column t);
records at t = 0 exist only for Parcels and are used only for the count / NaN checks. Day 1 = 86400 s, day 10 = 864000 s.
"""
import argparse, json
import numpy as np, pandas as pd, xarray as xr

ap = argparse.ArgumentParser()
ap.add_argument("--kelp-dir", required=True); ap.add_argument("--parcels-dir", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
T0 = np.datetime64("2013-10-01T12:00:00")
MESH = "/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc"
rel = pd.read_csv(f"{a.kelp_dir}/release_set.csv")
N = len(rel)
assert (rel.set_axis(range(N)).id.values == np.arange(N)).all()
sets = rel.set.values
out = {"n_particles": N}

# ---- KELP
k = xr.open_dataset(f"{a.kelp_dir}/kelp_traj.nc")
kt = ((k.time.values - T0) / np.timedelta64(1, "s")).astype(float)
ks = k.status.values; kf = k.failure_reason.values
klon, klat, kz = k.lon.values, k.lat.values, k.z.values
assert (k.trajectory.values == np.arange(N)).all()
kc = {}
ok_counts = True; nan_ok = True
for q, t in enumerate(kt):
    act = ks[:, q] == 1
    cats = {"active": int(act.sum())}
    for r, name in [(1, "interpolation_failed"), (2, "out_of_bounds"), (3, "surface_hit"), (4, "bottom_hit")]:
        cats[name] = int(((~act) & (kf[:, q] == r)).sum())
    cats["inactive_other(status!=1,fr=0)"] = int(((~act) & (kf[:, q] == 0)).sum())
    cats["inactive_other(status!=1,fr>4)"] = int(((~act) & (kf[:, q] > 4)).sum())
    tot = sum(cats.values()); ok_counts &= (tot == N)
    nan_ok &= not np.isnan(np.column_stack([klon[act, q], klat[act, q], kz[act, q]])).any()
    kc[int(t)] = dict(cats, total=tot)
out["kelp"] = dict(counts_conserved_every_output=bool(ok_counts), no_nan_active=bool(nan_ok), n_outputs=len(kt),
                   first_output_s=float(kt[0]), last_output_s=float(kt[-1]),
                   status_counts_day1=kc.get(86400), status_counts_day10=kc.get(864000),
                   status_code_counts_day10={int(u): int(c) for u, c in zip(*np.unique(ks[:, list(kt).index(864000)] if 864000 in kt else ks[:, -1], return_counts=True))})

# ---- Parcels
p = pd.read_parquet(f"{a.parcels_dir}/parcels_traj.parquet")
dele = pd.read_csv(f"{a.parcels_dir}/parcels_deletions.csv")
pt = np.sort(p.t.unique())
pc = {}; pok = True; pnan = True
for t in pt:
    rows = p[p.t == t]
    nact = len(rows); nd = int((dele.time_s <= t).sum())
    # a particle deleted exactly at an output instant may still have its record: count it as active once
    both = rows.particle_id.isin(dele[dele.time_s <= t].particle_id).sum()
    pok &= (nact - both + nd == N) or (nact + nd == N)
    pnan &= not rows[["x", "y", "z"]].isna().any().any()
    pc[int(t)] = dict(active=nact, deleted=nd, total=nact + nd)
def delcounts(t):
    d = dele[dele.time_s <= t]
    r = {n: int((d.type == n).sum()) for n in ["surface_hit_cross", "out_of_bounds", "grid_search", "other"]}
    r["deleted_total"] = int(len(d)); r["status_codes"] = {int(c): int(n) for c, n in d.status_code.value_counts().items()}
    return r
dsum = {}
for lab, t in [("day1_24h", 86400), ("day10_240h", 864000)]:
    dsum[lab] = delcounts(t)
    sd = rel.set_index("id").set
    for s in ["main", "edge_surface", "edge_bottom"]:
        ids = dele[dele.time_s <= t].particle_id.values
        dsum[lab]["by_set_" + s] = int((sd.loc[ids] == s).sum())
out["parcels"] = dict(counts_conserved_every_output=bool(pok), no_nan_active=bool(pnan), n_outputs=len(pt),
                      active_plus_deleted_by_output=pc, deletions=dsum, deletion_log_rows=int(len(dele)))

# ---- crop containment
m = xr.open_dataset(MESH)
lo0, lo1, la0, la1 = float(m.glamf.min()), float(m.glamf.max()), float(m.gphif.min()), float(m.gphif.max())
def outside(lon, lat): return int(((lon < lo0) | (lon > lo1) | (lat < la0) | (lat > la1)).sum())
q10 = int(np.argmin(abs(kt - 864000)))
out["crop_bounds_F_nodes"] = dict(lon=[lo0, lo1], lat=[la0, la1])
out["kelp"]["active_outside_crop_bounds_day10"] = outside(klon[ks[:, q10] == 1, q10], klat[ks[:, q10] == 1, q10])
pp = p[p.t == 864000]
out["parcels"]["present_outside_crop_bounds_day10"] = outside(pp.x.values, pp.y.values)

# ---- KELP vs Parcels separation (present in both)
def sep(t):
    q = int(np.argmin(abs(kt - t))); assert kt[q] == t
    kact = ks[:, q] == 1
    pr = p[p.t == t].set_index("particle_id")
    ids = np.array(sorted(set(pr.index) & set(np.nonzero(kact)[0])))
    lon1, lat1, z1 = klon[ids, q], klat[ids, q], kz[ids, q]
    lon2, lat2, z2 = pr.loc[ids, "x"].values.astype(float), pr.loc[ids, "y"].values.astype(float), pr.loc[ids, "z"].values.astype(float)
    p1, p2 = np.radians(lat1), np.radians(lat2)
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    dh = 2 * 6371.0 * np.arcsin(np.sqrt(h)); dv = np.abs(z2 - z1)
    r = {}
    for name, sel in [("main", sets[ids] == "main"), ("edge_surface", sets[ids] == "edge_surface"),
                      ("edge_bottom", sets[ids] == "edge_bottom"), ("edge_all", sets[ids] != "main")]:
        if sel.sum() == 0: continue
        r[name] = dict(n_both=int(sel.sum()), horiz_km_median=float(np.median(dh[sel])), horiz_km_p95=float(np.percentile(dh[sel], 95)),
                       vert_m_median=float(np.median(dv[sel])), vert_m_p95=float(np.percentile(dv[sel], 95)))
    return r
out["separation_kelp_vs_parcels"] = {"day1_24h": sep(86400), "day10_240h": sep(864000)} if 864000 in kt else {"day1_24h": sep(86400)}
out["notes"] = ("separation: haversine R=6371 km (not Parcels' 6366.7 km); vertical = |z_parcels - z_kelp| (z positive down); "
                "particles present in both = KELP status 1 and still in the Parcels output at that time; reported only, no threshold.")
json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
