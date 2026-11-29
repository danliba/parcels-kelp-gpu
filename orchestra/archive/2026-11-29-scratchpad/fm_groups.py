import json, numpy as np, netCDF4
G = "/home/danliba/data/golden/p3/kelp_multistep"
M, D2R = 111120.0, np.pi / 180
rs = np.load(f"{G}/release_set.npz", allow_pickle=False)
print("release_set keys", {k: (rs[k].dtype.str, rs[k].shape) for k in rs.files})
gkey = next((k for k in rs.files if "group" in k), None)
groups = rs[gkey]
with netCDF4.Dataset(f"{G}/kelp_traj.nc") as ds:
    for n in ("lon", "lat", "z", "status"):
        ds.variables[n].set_auto_mask(False)
    lon = np.asarray(ds.variables["lon"][:]); lat = np.asarray(ds.variables["lat"][:]); z = np.asarray(ds.variables["z"][:])
    st = np.asarray(ds.variables["status"][:])
rec = json.load(open("/home/danliba/.orchestra-results/output/20261129T010018040659Z-08e5e56528-main.json"))
ex = rec["extra"]["tests/contract/output/test_g32b_multistep_counts.py::"
                  "test_sc6_positions_finite_and_compared_points_counted_reported_separations"]
names = np.unique(groups)
print("group labels", names[:10])
worst = 0.0
for g in ["edge_S", "edge_N", "edge_W", "coast", "bottom", "surface", "interior"]:
    sel = (groups.astype(str) == g)[:, None] & (st != 4)
    lo, la, zz = lon[sel], lat[sel], z[sel]
    lo32, la32, z32 = (a.astype(np.float32).astype(np.float64) for a in (lo, la, zz))
    h = np.hypot((lo32 - lo) * M * np.cos(la * D2R), (la32 - la) * M)
    v = np.abs(z32 - zz)
    mine = {"h": (np.median(h), np.percentile(h, 95), h.max(), h.size), "v": (np.median(v), np.percentile(v, 95), v.max(), v.size)}
    for q in ("h", "v"):
        r = ex[f"{g}.{q}"]
        rep = (r["median"], r["p95"], r["max"], r["n"])
        d = max(abs(a - b) for a, b in zip(mine[q][:3], rep[:3]))
        worst = max(worst, d)
        print(f"{g:8s} {q}: recomputed {tuple(float('%.6g' % x) for x in mine[q][:3])} n {mine[q][3]} | reported "
              f"{tuple(float('%.6g' % x) for x in rep[:3])} n {rep[3]} | max abs diff {d:.3g}")
print("largest difference over all groups and stats:", worst)
