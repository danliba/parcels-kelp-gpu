import hashlib, numpy as np, netCDF4, pyarrow.parquet as pq
G = "/home/danliba/data/golden/p3"
# ---------- F-A: closed form recomputed from the SC5 text (independent of the oracle script)
rs = np.loadtxt(f"{G}/analytic_sphere/release_set.txt", comments="#")
lon0, lat0, z0 = rs[:, 0], rs[:, 1], rs[:, 2]
cf = np.load(f"{G}/analytic_sphere/closed_form.npz")
print("closed_form keys", list(cf.keys()), "shapes", {k: cf[k].shape for k in cf})
ra, M, D2R, u0 = 6371229.0, 111120.0, np.pi / 180, np.float64(np.float32(0.1))
t = cf["t"]
fac = (ra * D2R) / M
lon = np.empty((len(lon0), len(t)))
lon_m = np.empty_like(lon)
for i in range(len(lon0)):
    den = M * np.cos(lat0[i] * D2R)
    for j in range(len(t)):
        lon[i, j] = lon0[i] + ((t[j] * u0) * fac) / den
        lon_m[i, j] = lon0[i] + (t[j] * u0) / den
print("t == 0..864000 step 14400:", np.array_equal(t, np.arange(61) * 14400.0))
print("fac bitwise:", np.float64(fac).view(np.uint64) == cf["fac"].view(np.uint64), fac)
print("lon bitwise:", np.array_equal(lon.view(np.uint64), cf["lon"].view(np.uint64)),
      "lon_m bitwise:", np.array_equal(lon_m.view(np.uint64), cf["lon_m"].view(np.uint64)))
print("lat == lat0, z == z0:", np.array_equal(cf["lat"], np.repeat(lat0[:, None], 61, 1)),
      np.array_equal(cf["z"], np.repeat(z0[:, None], 61, 1)))

def hv(la, pa, za, lb, pb, zb):
    dx = (la - lb) * M * np.cos(pb * D2R)
    dy = (pa - pb) * M
    return np.hypot(dx, dy), np.abs(za - zb)

# KELP F-A trajectory vs closed form (self-check 1)
with netCDF4.Dataset(f"{G}/analytic_sphere/kelp_traj.nc") as ds:
    print("F-A kelp vars", list(ds.variables)[:20])
    names = list(ds.variables)
    def get(*cands):
        for c in cands:
            if c in ds.variables:
                v = ds.variables[c]; v.set_auto_mask(False); return np.asarray(v[:], np.float64)
        return None
    klon, klat, kz = get("lon", "longitude", "x"), get("lat", "latitude", "y"), get("z", "depth")
    kt = get("time")
    print("kelp lon shape", None if klon is None else klon.shape, "time", None if kt is None else kt[:3])
    if klon is not None:
        if klon.shape[0] != 60:
            klon, klat, kz = klon.T, klat.T, kz.T
        h, v = hv(klon, klat, kz, lon[:, 1:], cf["lat"][:, 1:], cf["z"][:, 1:])
        print("KELP vs SC5: finite", np.isfinite(klon).all(), "h max", h.max(), "v max", v.max(), "n", h.size)
        h2, _ = hv(klon, klat, kz, lon_m[:, 1:], cf["lat"][:, 1:], cf["z"][:, 1:])
        print("KELP vs lambda_M: h max", h2.max())

# stock F-A vs lambda_M (self-check 6)
tb = pq.read_table(f"{G}/analytic_sphere/stock_traj.parquet").to_pandas()
print("stock columns", list(tb.columns), "dtypes", dict(tb.dtypes.astype(str)), "rows", len(tb))
tcol = tb["time"] if "time" in tb else tb["t"]
tsec = (tcol.astype("int64") / 1e9) if str(tcol.dtype).startswith(("datetime", "timedelta")) else tcol.astype(float)
tsec = np.asarray(tsec, float)
t0 = tsec.min()
idx = np.rint((tsec - t0) / 14400).astype(int)
pid = tb["particle_id"].to_numpy()
sx, sy, sz = (tb[c].to_numpy(np.float64) for c in ("x", "y", "z"))
h, v = hv(sx, sy, sz, lon_m[pid, idx], cf["lat"][pid, idx], cf["z"][pid, idx])
print("stock vs lambda_M: finite", np.isfinite(sx).all(), "h max", h.max(), "v max", v.max(), "n", h.size,
      "times", idx.min(), idx.max())
h3, _ = hv(sx, sy, sz, lon[pid, idx], cf["lat"][pid, idx], cf["z"][pid, idx])
print("stock vs lambda (fac): h max", h3.max())

# ---------- F-M: self-check (4) and (3)
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
a = f"{G}/kelp_multistep/kelp_traj.nc"
b = "/home/danliba/oracle-scratch/p3_kelp_multistep/kelp_traj_run2.nc"
print("F-M run1 vs run2 file sha equal:", sha(a) == sha(b))
with netCDF4.Dataset(a) as d1, netCDF4.Dataset(b) as d2:
    print("F-M vars", list(d1.variables))
    eq = True
    for name in d1.variables:
        x, y = d1.variables[name], d2.variables[name]
        x.set_auto_mask(False); y.set_auto_mask(False)
        xa, ya = np.asarray(x[:]), np.asarray(y[:])
        if xa.dtype.kind == "f":
            same = xa.shape == ya.shape and np.array_equal(xa.view(np.uint8), ya.view(np.uint8))
        else:
            same = np.array_equal(xa, ya)
        eq &= same
        if not same:
            print("   differs:", name)
    print("F-M run1 vs run2 every variable bit-identical:", eq)
    st = None
    for c in ("status", "kelp_status", "particle_status"):
        if c in d1.variables:
            st = np.asarray(d1.variables[c][:])
    for c in ("lon", "lat", "z", "depth"):
        if c in d1.variables and st is not None:
            arr = np.asarray(d1.variables[c][:], np.float64)
            nf = ~np.isfinite(arr)
            print(f"   F-M {c}: non-finite {nf.sum()}, of which status 4: {(nf & (st == 4)).sum()}, status-4 cells {(st == 4).sum()}")
