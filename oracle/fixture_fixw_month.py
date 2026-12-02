"""P5-O1 month golden ~/data/golden/p1/fixw/W_2013-10fc_peru.nc (D-027; MERGE_SPEC v1.7 L4, listing near l.1142).

Fix_W as written (same expressions as oracle/fixture_fixw.py, cells 4-7, 10, 12-14, 18) for all 31 records of the raw
W_2013-10.nc, Peru crop. Same variables / dtypes / attrs / NaN rules as fixw_20131001_peru.nc; the per-record variables
(W_fixed, W_merc, W_eta, deta_dt) get a leading time_counter dimension (31); H_bottom, depthw, mbathy_raw are static.
Oracle env only (run through the run-oracle wrapper). Writes PROVENANCE_month.json next to the file.
"""
import hashlib, json, os, platform, subprocess, sys, time
from datetime import datetime, timezone
import numpy as np
import xarray as xr
import netCDF4

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixw_mesh  # noqa: E402

RAW = "/home/danliba/data/raw"
ZGR = f"{RAW}/PSY4V3R1_mesh_zgr.nc"
WRAW = f"{RAW}/W_2013-10.nc"
NB = f"{RAW}/Fix_W.ipynb"
OUTDIR = "/home/danliba/data/golden/p1/fixw"
DAYF = f"{OUTDIR}/fixw_20131001_peru.nc"
YS, YE, XS, XE = 1117, 1506, 2232, 2604
BOX_Y0, BOX_X0 = 1117, 2125
REPO = "/home/danliba/parcels-gpu"
NREC = 31


def main():
    t0 = time.monotonic()
    ny, nx = YE - YS + 1, XE - XS + 1
    yy, xx = np.arange(YS, YE + 1), np.arange(XS, XE + 1)
    e3t_full, depthw_ps, H_bottom = fixw_mesh.fixw(ZGR, YS, YE, XS, XE)
    e3t_full, depthw_ps, H_bottom = (t.isel(y=slice(0, ny), x=slice(0, nx)).load() for t in (e3t_full, depthw_ps, H_bottom))
    zg = xr.open_dataset(ZGR, decode_times=False)
    mbathy_raw = zg["mbathy"].isel(t=0, y=slice(YS, YE + 1), x=slice(XS, XE + 1)).load().values.astype(np.int16)
    zg.close()
    H_bottom = H_bottom.assign_coords(y=yy, x=xx)
    depthw_ps = depthw_ps.assign_coords(y=yy, x=xx)
    Hb = H_bottom.values.astype(np.float64)

    dw = xr.open_dataset(WRAW, decode_times=False, mask_and_scale=False)
    wv = dw["vovecrtz"]
    assert wv.sizes["time_counter"] == NREC
    fill_attr = wv.attrs.get("_FillValue")
    fill = np.float32(fill_attr if fill_attr is not None else 9.969209968386869e36)
    y0, x0 = YS - BOX_Y0, XS - BOX_X0
    assert int(dw["y"].values[y0]) == YS + 1 and int(dw["x"].values[x0]) == XS + 1
    depthw_file = dw["depthw"].values.astype(np.float64)
    tc = dw["time_counter"].values
    tc_attrs = dict(dw["time_counter"].attrs)

    day = netCDF4.Dataset(DAYF)
    out_path = f"{OUTDIR}/W_2013-10fc_peru.nc"
    tmp = out_path + ".partial"
    nc = netCDF4.Dataset(tmp, "w", format="NETCDF4")
    for n, s in (("time_counter", NREC), ("depthw", 50), ("y", ny), ("x", nx)):
        nc.createDimension(n, s)
    v = {}
    for name, dt, dims in (("W_fixed", "f4", ("time_counter", "depthw", "y", "x")), ("W_merc", "f4", ("time_counter", "depthw", "y", "x")),
                           ("W_eta", "f8", ("time_counter", "depthw", "y", "x")), ("deta_dt", "f4", ("time_counter", "y", "x")),
                           ("H_bottom", "f8", ("y", "x")), ("depthw", "f8", ("depthw",)), ("mbathy_raw", "i2", ("y", "x")),
                           ("y", "i4", ("y",)), ("x", "i4", ("x",)), ("time_counter", "f8", ("time_counter",))):
        kw = {"fill_value": False} if name in ("W_fixed", "W_merc", "W_eta", "deta_dt", "H_bottom", "mbathy_raw", "depthw", "time_counter") else {}
        v[name] = nc.createVariable(name, dt, dims, **kw)
    for name in ("W_fixed", "W_merc", "W_eta", "deta_dt", "H_bottom", "depthw", "mbathy_raw"):
        for a in day[name].ncattrs():
            if a != "_FillValue":
                v[name].setncattr(a, day[name].getncattr(a))
    for a in day.ncattrs():
        nc.setncattr(a, day.getncattr(a))
    nc.setncattr("title", "Fix_W reproduction, all 31 records (2013-10-01 .. 10-31 12:00), Peru crop")
    nc.setncattr("script", "oracle/fixture_fixw_month.py (same expressions as oracle/fixture_fixw.py)")
    nc.setncattr("record_count", NREC)
    for a, val in tc_attrs.items():
        if a == "_FillValue":
            continue
        v["time_counter"].setncattr(a, val)
    v["y"][:] = (yy + 1).astype(np.int32)
    v["x"][:] = (xx + 1).astype(np.int32)
    v["depthw"][:] = depthw_file
    v["H_bottom"][:] = Hb
    v["mbathy_raw"][:] = mbathy_raw
    v["time_counter"][:] = tc

    mbi = mbathy_raw.astype(np.int64)
    wetcol = mbi > 0
    kk = np.arange(50)[:, None, None]
    wet_pts = kk < mbi[None]
    per_rec = []
    for r in range(NREC):
        raw = wv.isel(time_counter=r, y=slice(y0, y0 + ny), x=slice(x0, x0 + nx)).values.astype(np.float32)
        n_fill = int((raw == fill).sum()); n_nan_raw = int(np.isnan(raw).sum())
        dec = np.where((raw == fill) | np.isnan(raw), np.float32(np.nan), raw).astype(np.float32)
        assert not (np.abs(np.nan_to_num(dec)) > 1e30).any() and np.isfinite(dec[~np.isnan(dec)]).all()
        ds_W = xr.Dataset({"vovecrtz": (("depthw", "y", "x"), dec)}, coords={"y": yy, "x": xx})
        ds_W = ds_W.assign_coords(z=-depthw_ps, H=H_bottom)
        deta_dt = ds_W.vovecrtz.isel(depthw=0, drop=True)
        W_merc = ds_W.vovecrtz.rename("W_merc").fillna(0.0)
        W_eta = (ds_W.z + ds_W.H) / (ds_W.H) * deta_dt
        W_eta = W_eta.rename("W_eta").assign_coords(z=ds_W.z)
        W_fixed = (W_merc - W_eta).rename("W_fixed")
        W_fixed32 = W_fixed.astype("float32")
        assert W_merc.dtype == np.float32 and W_eta.dtype == np.float64 and deta_dt.dtype == np.float32
        Wf, Wm, We = W_fixed32.values, W_merc.values, W_eta.values
        assert np.isfinite(Wf[wet_pts]).all() and np.isfinite(We[wet_pts]).all() and np.isfinite(Wm).all()
        assert not np.isinf(Wf).any() and not (np.nan_to_num(np.abs(Wf)) > 1e30).any()
        assert bool((np.isnan(Wf) == ((kk > mbi[None]) | (~wetcol[None]))).all()), "NaN rule"
        assert (Wf[0][wetcol] == 0).all()
        v["W_fixed"][r] = Wf; v["W_merc"][r] = Wm.astype(np.float32); v["W_eta"][r] = We.astype(np.float64)
        v["deta_dt"][r] = deta_dt.values.astype(np.float32)
        per_rec.append(dict(record=r, n_raw_fill=n_fill, n_raw_nan=n_nan_raw, n_nan_W_fixed=int(np.isnan(Wf).sum()),
                            max_abs_finite=float(np.nanmax(np.abs(Wf))), W_fixed_wet_min=float(Wf[wet_pts].min()),
                            W_fixed_wet_max=float(Wf[wet_pts].max())))
        print("record", r, per_rec[-1], flush=True)
    nc.close(); dw.close()
    os.replace(tmp, out_path)

    m = netCDF4.Dataset(out_path)
    m.set_auto_mask(False); day.set_auto_mask(False)
    sc = {}
    for name in ("W_fixed", "W_merc", "W_eta", "deta_dt"):
        a = m[name][0]; b = day[name][:]
        assert a.dtype == b.dtype and a.shape == b.shape
        ok = np.array_equal(a.view(np.uint8), b.view(np.uint8))
        sc[f"record0_bitwise_{name}"] = bool(ok); assert ok, name
        sc[f"record0_nan_positions_equal_{name}"] = bool(np.array_equal(np.isnan(a), np.isnan(b)))
    for name in ("H_bottom", "depthw", "mbathy_raw", "y", "x"):
        a = m[name][:]; b = day[name][:]
        assert a.dtype == b.dtype
        ok = np.array_equal(a.view(np.uint8), b.view(np.uint8)); sc[f"static_bitwise_{name}"] = bool(ok); assert ok, name
    for name in ("W_fixed", "W_merc", "W_eta", "deta_dt", "H_bottom", "depthw", "mbathy_raw"):
        da = {k: day[name].getncattr(k) for k in day[name].ncattrs()}
        ma = {k: m[name].getncattr(k) for k in m[name].ncattrs()}
        da.pop("_FillValue", None); ma.pop("_FillValue", None)
        sc[f"attrs_equal_{name}"] = bool(da == ma); assert da == ma, name
    sc["dtypes"] = {n: str(m[n].dtype) for n in ("W_fixed", "W_merc", "W_eta", "deta_dt", "H_bottom", "depthw", "mbathy_raw")}
    sc["n_records"] = int(m.dimensions["time_counter"].size)
    m.close()
    h = hashlib.sha256()
    with open(out_path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    commit = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    status = subprocess.run(["git", "-C", REPO, "status", "--short", "oracle/"], capture_output=True, text=True).stdout.strip()
    prov = dict(task="P5-O1 month golden", contract="MERGE_SPEC v1.7 L4, D-027, D-042, D-045; v1.78",
                created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                script="/home/danliba/parcels-gpu/oracle/fixture_fixw_month.py (+ oracle/fixw_mesh.py, same expressions as fixture_fixw.py)",
                script_git_head=commit, script_git_status_oracle_dir=status,
                command="/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_fixw_month.py",
                inputs=[dict(path=p, sha256=fixw_mesh.sha256(p)) for p in (ZGR, WRAW, NB, DAYF)],
                file=dict(path=out_path, bytes=os.path.getsize(out_path), sha256=h.hexdigest()),
                self_checks=sc, per_record=per_rec, elapsed_s=time.monotonic() - t0,
                env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, xarray=xr.__version__,
                         netCDF4=netCDF4.__version__, oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"))
    json.dump(prov, open(f"{OUTDIR}/PROVENANCE_month.json", "w"), indent=1, default=str)
    print(json.dumps(dict(file=prov["file"], self_checks=sc), indent=1))


if __name__ == "__main__":
    main()
