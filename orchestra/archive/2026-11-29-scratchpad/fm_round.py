import numpy as np, netCDF4
G = "/home/danliba/data/golden/p3/kelp_multistep"
M, D2R = 111120.0, np.pi / 180
with netCDF4.Dataset(f"{G}/kelp_traj.nc") as ds:
    for n in ("lon", "lat", "z", "status", "time"):
        ds.variables[n].set_auto_mask(False)
    lon = np.asarray(ds.variables["lon"][:]); lat = np.asarray(ds.variables["lat"][:]); z = np.asarray(ds.variables["z"][:])
    st = np.asarray(ds.variables["status"][:]); tt = np.asarray(ds.variables["time"][:])
    print("dtypes lon lat z", lon.dtype, lat.dtype, z.dtype, "shape", lon.shape, "time[:3]", tt[:3], "n times", tt.size)
m = st != 4
print("points with status != 4:", int(m.sum()))
lo, la, zz = lon[m].astype(np.float64), lat[m].astype(np.float64), z[m].astype(np.float64)
lo32, la32, z32 = (a.astype(np.float32).astype(np.float64) for a in (lo, la, zz))
dx = (lo32 - lo) * M * np.cos(la * D2R)
dy = (la32 - la) * M
h = np.hypot(dx, dy)
v = np.abs(z32 - zz)
print("float32 rounding alone: h median %.4f p95 %.4f max %.5f; v median %.3g p95 %.3g max %.3g" % (
    np.median(h), np.percentile(h, 95), h.max(), np.median(v), np.percentile(v, 95), v.max()))
# theoretical bound: half a float32 ulp of lon (|lon| in [64,128): 2^-17 deg) in metres at the equator
half_ulp = 2.0 ** -17 / 2
print("half ulp lon deg", half_ulp, "-> m at equator", half_ulp * M)
print("lon range", lo.min(), lo.max(), "lat range", la.min(), la.max(), "z range", zz.min(), zz.max())
i = np.argmax(h)
print("argmax: lon %.6f lat %.6f dlon_deg %.3g (ulp units %.3f) dlat_deg %.3g" % (lo[i], la[i], lo32[i] - lo[i],
      (lo32[i] - lo[i]) / 2.0 ** -17, la32[i] - la[i]))
print("max |dlon| in ulps:", np.max(np.abs(lo32 - lo)) / 2.0 ** -17)
