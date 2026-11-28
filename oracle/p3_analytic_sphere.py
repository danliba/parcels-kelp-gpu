"""P3 fixture F-A analytic_sphere (MERGE_SPEC v1.43; v1.40 SC4, SC5). Oracle env (plain numpy / xarray / netCDF4 for the builder).

Step 1 (builds the synthetic NEMO mesh + forcing + release set + closed form, runs unmodified KELP, self-checks (1), (3)-(5) KELP side):
  orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p3_analytic_sphere.py
Step 2 (stock Parcels run): oracle/p3_analytic_stock.py (same wrapper).
Step 3 (stock self-checks (2), (5), PROVENANCE.json): same wrapper, `p3_analytic_sphere.py --finalize`.

Mesh: derived-mesh schema of tools/make_kelp_mesh.py (variables, dims, dtypes), written here with netCDF4 only; nothing of the
fork or tools/ is imported. Any failed self-check raises (AssertionError): the script stops, nothing is faked.
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
from types import SimpleNamespace

import netCDF4
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3_common as C

SELF = os.path.abspath(__file__)
STOCK = os.path.join(os.path.dirname(SELF), "p3_analytic_stock.py")
OUT = f"{C.P3}/analytic_sphere"
SCR = "/home/danliba/oracle-scratch/p3_analytic"
REAL_T = f"{C.D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_T.nc"
PFX = f"{OUT}/analytic_1d_20131001_20131011_grid_"
MESHF = f"{OUT}/mesh_mask.nc"
REL = f"{OUT}/release_set.txt"
CLOSED = f"{OUT}/closed_form.npz"
KTRAJ = f"{OUT}/kelp_traj.nc"

NY, NX, K = 30, 60, 6
KW = 5                            # wet levels 0..4 (mbathy = 5); level 5 is land everywhere (NEMO jpk layout, D-078)
DELTA = 1.0 / 12.0
RA = 6371229.0
DEG2RAD = np.pi / 180.0
M = 111120.0                      # KELP METERS_PER_DEG_LAT = 1852 * 60 (equals stock deg2m)
E3T_1D, E3T_PS = 10.0, 6.0
U0 = float(np.float32(0.1))
DT = 1200.0
NSTEP = 720
T_OUT = np.arange(61) * 14400.0
H_MAX, V_MAX = 1e-5, 1e-6


def hv(lon_a, lat_a, z_a, lon_b, lat_b, z_b):
    """tolerances P2 header: h = hypot(dx, dy), dx = (lon_a - lon_b) M cos(lat_b D2R), dy = (lat_a - lat_b) M; v = |z_a - z_b|."""
    dx = (np.asarray(lon_a, np.float64) - lon_b) * M * np.cos(np.asarray(lat_b, np.float64) * DEG2RAD)
    dy = (np.asarray(lat_a, np.float64) - lat_b) * M
    return np.hypot(dx, dy), np.abs(np.asarray(z_a, np.float64) - z_b)


def stats(a):
    a = np.asarray(a, np.float64)
    assert np.isfinite(a).all()
    return dict(median=float(np.median(a)), p95=float(np.percentile(a, 95)), max=float(a.max()), n=int(a.size))


def geometry():
    jj, ii = np.indices((NY, NX))
    glamf = -92.0 + ii * DELTA
    gphif = -14.5 + jj * DELTA
    glamt, gphit = glamf - DELTA / 2, gphif - DELTA / 2
    g = dict(glamf=glamf, gphif=gphif, glamt=glamt, gphit=gphit, glamu=glamf.copy(), gphiu=gphit.copy(),
             glamv=glamt.copy(), gphiv=gphif.copy())
    for n in "tuvf":
        phi = g[f"gphi{n}"]
        g[f"e1{n}"] = RA * np.cos(phi * DEG2RAD) * DELTA * DEG2RAD
        g[f"e2{n}"] = np.full((NY, NX), RA * DELTA * DEG2RAD)
    return g


def write_mesh(g):
    zw_top = np.arange(K) * E3T_1D                      # 0, 10, .. 50
    e3t_1d = np.full(K, E3T_1D)
    H = (KW - 1) * E3T_1D + E3T_PS                       # 46
    e3t_0 = np.broadcast_to(np.array([10, 10, 10, 10, E3T_PS, 10], np.float64)[:, None, None], (K, NY, NX)).copy()
    e3u_0 = np.minimum(e3t_0, np.concatenate([e3t_0[:, :, 1:], e3t_0[:, :, -1:]], axis=2))
    e3v_0 = np.minimum(e3t_0, np.concatenate([e3t_0[:, 1:, :], e3t_0[:, -1:, :]], axis=1))
    assert np.array_equal(e3u_0, e3t_0) and np.array_equal(e3v_0, e3t_0)
    with netCDF4.Dataset(MESHF, "w", format="NETCDF4") as o:
        o.createDimension("z", K); o.createDimension("y", NY); o.createDimension("x", NX)
        o.createVariable("x", "i4", ("x",), fill_value=False)[:] = np.arange(1, NX + 1, dtype=np.int32)
        o.createVariable("y", "i4", ("y",), fill_value=False)[:] = np.arange(1, NY + 1, dtype=np.int32)
        for n in [f"{p}{q}" for p in ("glam", "gphi") for q in "tuvf"] + [f"{p}{q}" for p in ("e1", "e2") for q in "tuvf"]:
            o.createVariable(n, "f8", ("y", "x"), fill_value=False)[:] = g[n]
        o.createVariable("mbathy", "i2", ("y", "x"), fill_value=False)[:] = np.full((NY, NX), KW, np.int16)
        o.createVariable("mbathy_raw", "i2", ("y", "x"), fill_value=False)[:] = np.full((NY, NX), KW, np.int16)
        two = dict(e3t_ps=E3T_PS,
                   e3w_ps=(E3T_PS + E3T_1D) / 2.0,             # NEMO zps: e3w(bottom) = gdept(bottom) - gdept(bottom - 1) = 8
                   hdept=zw_top[KW - 1] + E3T_PS / 2.0,            # T point of the partial bottom cell: 43
                   hdepw=H)                                    # true floor: 46
        for n, v in two.items():
            o.createVariable(n, "f8", ("y", "x"), fill_value=False)[:] = np.full((NY, NX), v)
        for n, v in (("e3t_1d", e3t_1d), ("e3w_1d", e3t_1d), ("gdept_1d", zw_top + E3T_1D / 2), ("gdepw_1d", zw_top)):
            o.createVariable(n, "f8", ("z",), fill_value=False)[:] = v
        tm = np.zeros((K, NY, NX), np.int8); tm[:KW] = 1
        o.createVariable("tmask", "i1", ("z", "y", "x"), zlib=True, complevel=1, fill_value=False)[:] = tm
        o.createVariable("bottom_level", "i4", ("y", "x"), fill_value=False)[:] = np.full((NY, NX), KW, np.int32)
        o.createVariable("top_level", "i4", ("y", "x"), fill_value=False)[:] = np.ones((NY, NX), np.int32)
        for n, v in (("e3t_0", e3t_0), ("e3u_0", e3u_0), ("e3v_0", e3v_0)):
            o.createVariable(n, "f8", ("z", "y", "x"), zlib=True, complevel=1, shuffle=True, fill_value=False)[:] = v
        o.setncatts({"contract": "MERGE_SPEC v1.43 F-A, P3-T1f / D-078 (synthetic, section 4 derived-mesh schema)", "tool": "oracle/p3_analytic_sphere.py",
                     "VertCoord": "zps", "ln_zps": np.int32(1), "IsfCav": np.int32(0), "Iperio": np.int32(0),
                     "Jperio": np.int32(0), "NFold": np.int32(0), "crop_rule4_n_landed": np.int32(0),
                     "note": "no rule-4 cells: crop_rule4_j_1based / i_1based / mbathy_raw lists omitted (empty); mbathy_raw = mbathy; "
                             "e3w_ps = (e3t_ps + e3t_1d)/2, hdept = 43, hdepw = H = 46 (zps conventions); ra = 6371229 m"})
    return H


def write_forcing(g):
    real = netCDF4.Dataset(REAL_T)
    tvals = np.asarray(real["time_counter"][:11])
    tattrs = {a: real["time_counter"].getncattr(a) for a in real["time_counter"].ncattrs() if a != "_FillValue"}
    real.close()
    zt = np.arange(K) * E3T_1D + E3T_1D / 2          # deptht = gdept_1d  5..45
    zwv = np.arange(K) * E3T_1D                       # depthw = gdepw_1d  0..40
    spec = {"T": [("votemper", 15.0, "degree_Celsius", None), ("vosaline", 35.0, "PSU", None)],       # D-081: finite at level 5
            "U": [("vozocrtx", float(np.float32(0.1)), "m s-1", np.float32(np.nan))],                  # land encoding of grid_U (v1.7 L1)
            "V": [("vomecrty", 0.0, "m s-1", None)],
            "W": [("vovecrtz", 0.0, "m s-1", np.float32(9.96921e+36))]}                                # land encoding of grid_W (v1.7 L2)
    for kind, vars_ in spec.items():
        dname = "depthw" if kind == "W" else "deptht"
        with netCDF4.Dataset(f"{PFX}{kind}.nc", "w", format="NETCDF4") as o:
            o.createDimension("time_counter", 11); o.createDimension(dname, K); o.createDimension("y", NY); o.createDimension("x", NX)
            dv = o.createVariable(dname, "f4", (dname,), fill_value=False)
            dv[:] = (zwv if kind == "W" else zt).astype(np.float32)
            dv.setncatts({"units": "m", "positive": "down", "long_name": "Vertical T levels", "standard_name": "depth", "axis": "Z"})
            xv = o.createVariable("x", "i4", ("x",), fill_value=False); xv[:] = np.arange(1, NX + 1, dtype=np.int32)
            xv.setncatts({"standard_name": "projection_x_coordinate", "units": "1", "axis": "X"})
            yv = o.createVariable("y", "i4", ("y",), fill_value=False); yv[:] = np.arange(1, NY + 1, dtype=np.int32)
            yv.setncatts({"standard_name": "projection_y_coordinate", "units": "1", "axis": "Y"})
            tv = o.createVariable("time_counter", "f4", ("time_counter",), fill_value=False)
            tv[:] = tvals.astype(np.float32)
            tv.setncatts(tattrs)
            lo = o.createVariable("nav_lon", "f4", ("y", "x"), fill_value=False); lo[:] = g["glamt"].astype(np.float32)
            lo.setncatts({"units": "degrees_east", "long_name": "Longitude", "standard_name": "longitude"})
            la = o.createVariable("nav_lat", "f4", ("y", "x"), fill_value=False); la[:] = g["gphit"].astype(np.float32)
            la.setncatts({"units": "degrees_north", "long_name": "Latitude", "standard_name": "latitude"})
            for nm, val, units, land in vars_:
                v = o.createVariable(nm, "f4", ("time_counter", dname, "y", "x"), fill_value=np.float32(9.96921e+36))
                arr = np.full((11, K, NY, NX), np.float32(val), np.float32)
                if land is not None:
                    arr[:, KW:] = land
                v[:] = arr
                v.setncatts({"units": units, "short_name": nm, "associate": f"time_counter {dname} nav_lat nav_lon",
                             "coordinates": "nav_lat nav_lon"})
            o.setncatts({"contract": "MERGE_SPEC v1.43 F-A, P3-T1f / D-078 (synthetic)", "tool": "oracle/p3_analytic_sphere.py",
                         "note": "uniform u0 = float32(0.1) m/s at every face, v = w = 0, T = 15, S = 35 at levels 0-4 and level 5 land (u NaN, w NC_FILL_FLOAT, others finite); 11 identical daily records"})
    return tvals


def release(g):
    lon, lat, z = [], [], []
    for j0 in (10, 15, 20):
        for f in (0.13, 0.41, 0.66, 0.89):
            for z0 in (5.0, 15.0, 25.0, 35.0, 43.0):
                lat.append(g["gphif"][j0 - 1, 0] + 0.37 * DELTA)
                lon.append(g["glamf"][0, 9] + f * DELTA)
                z.append(z0)
    return np.array(lon), np.array(lat), np.array(z)


def closed_form(lon0, lat0, z0):
    t = T_OUT
    fac = (RA * DEG2RAD) / M
    den = (M * np.cos(lat0 * DEG2RAD))[:, None]
    lon = lon0[:, None] + ((t[None, :] * U0) * fac) / den            # KELP's scheme (SC5)
    lon_m = lon0[:, None] + (t[None, :] * U0) / den                  # stock's scheme, lambda_M (SC5)
    lat = np.repeat(lat0[:, None], t.size, axis=1)
    z = np.repeat(z0[:, None], t.size, axis=1)
    # level index k with z0 the mid-depth of level k (5, 15, 25, 35 -> 0..3; 43 -> 4)
    mids = np.array([5.0, 15.0, 25.0, 35.0, 43.0])
    level = np.array([int(np.flatnonzero(mids == zz)[0]) for zz in z0], np.int64)
    return t, lon, lon_m, lat, z, level, fac


def kelp_setup(cfg_path):
    from kelp.core.config import load_config
    from kelp.readers.nemo.reader import NemoReader
    log = io.StringIO()
    mcfg = SimpleNamespace(meshpath=MESHF, nemo_grid="cgrid", rotation=None, r_earth=None, nemo_partial_cells="shrunk")
    with contextlib.redirect_stdout(log):
        mesh = NemoReader.load_mesh(mcfg)       # zps checks (_check_zps_rule) run here; a refusal raises
    mode = SimpleNamespace(Fdrift3D=True, var_u=None, var_v=None, var_eta=None, sigma_mean=False, sigma_layer=0, sample_vars=[])
    with contextlib.redirect_stdout(log):
        ds = NemoReader.open_dataset(f"{PFX}T.nc", mode_cfg=mode)
    return NemoReader, mesh, mode, ds


def build_and_run():
    import yaml
    import kelp
    from kelp.core.config import load_config
    from kelp.tracking import run_tracking
    os.makedirs(OUT, exist_ok=True); os.makedirs(SCR, exist_ok=True)
    t_all = time.time()
    checks = {}
    g = geometry()
    H = write_mesh(g)
    tvals = write_forcing(g)
    lon0, lat0, z0 = release(g)
    assert lon0.size == 60
    with open(REL, "w") as f:
        f.write("# F-A analytic_sphere release set (MERGE_SPEC v1.43): lon lat z(m, positive down); row order = particle_id; "
                "order j0 in (10, 15, 20), f in (0.13, 0.41, 0.66, 0.89), z0 in (5, 15, 25, 35, 43)\n")
        for a, b, c in zip(lon0, lat0, z0):
            f.write(f"{a:.17g} {b:.17g} {c:.17g}\n")
    rl = np.loadtxt(REL, comments="#")
    assert np.array_equal(rl[:, 0], lon0) and np.array_equal(rl[:, 1], lat0) and np.array_equal(rl[:, 2], z0), "release text not exact"
    t, clon, clon_m, clat, cz, level, fac = closed_form(lon0, lat0, z0)
    np.savez(CLOSED, t=t, lon=clon, lon_m=clon_m, lat=clat, z=cz, level=level, fac=np.float64(fac))

    # ---- mesh file checks (3): schema dtypes, NEMO min rule, H = 46
    md = netCDF4.Dataset(MESHF)
    e3t_0, e3u_0, e3v_0 = (np.asarray(md[n][:]) for n in ("e3t_0", "e3u_0", "e3v_0"))
    tmk = np.asarray(md["tmask"][:])
    md.close()
    assert (tmk[KW:] == 0).all() and (tmk[:KW] == 1).all(), "level 5 must be land everywhere"
    assert np.array_equal(e3u_0, np.minimum(e3t_0, np.concatenate([e3t_0[:, :, 1:], e3t_0[:, :, -1:]], axis=2)))
    assert np.array_equal(e3v_0, np.minimum(e3t_0, np.concatenate([e3t_0[:, 1:, :], e3t_0[:, -1:, :]], axis=1)))
    checks["c3_e3u_e3v_equal_nemo_min_rule"] = True
    checks["c3_tmask_level5_land_everywhere"] = True

    NemoReader, mesh, mode, ds = kelp_setup(None)
    checks["c3_kelp_loads_mesh_zps_checks_pass"] = dict(ok=True, shape=list(mesh._structured_shape))
    ny, nx = mesh._structured_shape
    assert (ny, nx) == (NY, NX)
    zw = np.asarray(mesh._nemo_cgrid_zw, np.float64)
    e3b = np.asarray(mesh._nemo_cgrid_e3b)
    nlev = np.asarray(mesh._nemo_cgrid_nlev_raster)
    assert zw.size == K + 1, zw
    assert (nlev[1:, 1:] == KW).all() and (nlev[0, :] == 0).all() and (nlev[:, 0] == 0).all() and np.allclose(e3b, E3T_PS)  # row 0 and col 0 are the frame (C4)
    checks["c3_kelp_mesh"] = dict(zw=zw.tolist(), nlev_5_except_frame=True, e3b_all_6=True, H=float(zw[KW - 1] + E3T_PS))

    # ---- (4) KELP reader record 0
    with contextlib.redirect_stdout(io.StringIO()):
        vel = NemoReader.read_velocities(ds, 0, mesh, mode)
    u = np.asarray(vel.u).reshape(K, NY, NX)
    v = np.asarray(vel.v).reshape(K, NY, NX)
    w = np.asarray(vel.w).reshape(K + 1, NY, NX)
    fl = mesh._nemo_cgrid_face_levels["U"]
    wetface = np.arange(K)[:, None, None] < np.asarray(fl)[None]
    c4 = dict(n_wet_u_faces=int(wetface.sum()), n_u_faces_total=int(u.size),
              u_eq_u0_at_wet_faces=bool((u[wetface] == U0).all()),
              u_unique_values_at_nonwet_faces=np.unique(u[~wetface]).tolist(),
              w_all_equal_zero=bool((w == 0.0).all()), w_bit_patterns_nonzero=int((w.view(np.uint64) != 0).sum()),
              w_shape=list(w.shape), v_all_zero=bool((v == 0.0).all()))
    checks["c4_reader_record0"] = c4
    assert c4["u_eq_u0_at_wet_faces"], c4
    assert c4["w_bit_patterns_nonzero"] == 0, c4
    assert c4["v_all_zero"], c4

    # ---- KELP run
    cfg = {
        "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
        "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True, "output_freq": 12},
        "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": MESHF},
        "data": {"ncinput": f"{PFX}T.nc", "inicloud": REL, "output_path": KTRAJ, "time_averaging": "instant"},
        "time": {"start_time_idx": 0, "n_steps": NSTEP, "on_exhausted": "stop"},
    }
    cfgp = f"{SCR}/kelp_config.yaml"
    open(cfgp, "w").write(yaml.safe_dump(cfg, sort_keys=False))
    if os.path.exists(KTRAJ):
        os.remove(KTRAJ)
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        run_tracking(load_config(cfgp), verbose=False)
    wall = time.time() - t0
    import xarray as xr
    d = xr.open_dataset(KTRAJ)
    tt = ((d["time"].values - np.datetime64("2013-10-01T12:00:00", "ns")) / np.timedelta64(1, "s")).astype(np.float64)
    assert tt.shape == (60,) and np.array_equal(tt, T_OUT[1:]), tt[:3]
    klon, klat, kz = d["lon"].values, d["lat"].values, d["z"].values
    st, fr = d["status"].values, d["failure_reason"].values
    d.close()
    assert klon.shape == (60, 60), klon.shape  # (trajectory, time)
    assert np.isfinite(klon).all() and np.isfinite(klat).all() and np.isfinite(kz).all()
    assert (st == 1).all() and (fr == 0).all()
    h, vv = hv(klon, klat, kz, clon[:, 1:], clat[:, 1:], cz[:, 1:])
    checks["c1_kelp_vs_closed_form"] = dict(h_max_m=float(h.max()), v_max_m=float(vv.max()),
                                            h_median_m=float(np.median(h)), h_thresholds=H_MAX, v_threshold=V_MAX,
                                            ok=bool(h.max() <= H_MAX and vv.max() <= V_MAX), n=int(h.size),
                                            all_status_alive_none=True, kelp_wall_s=wall)
    assert checks["c1_kelp_vs_closed_form"]["ok"], checks["c1_kelp_vs_closed_form"]
    # ---- (5) edge distance of the closed form (in cells, element index of the position)
    glamf, gphif = g["glamf"], g["gphif"]
    ei = (clon - glamf[0, 0]) / DELTA          # element column coordinate: element i spans F(i-1) .. F(i); so i = floor(.) + 1
    ej = (clat - gphif[0, 0]) / DELTA
    ei, ej = np.floor(ei) + 1, np.floor(ej) + 1
    dmin = np.minimum.reduce([ei - 1, (NX - 1) - ei, ej - 1, (NY - 1) - ej])
    checks["c5_min_cells_from_edge_closed_form"] = dict(min=float(dmin.min()), ok=bool(dmin.min() >= 8))
    assert checks["c5_min_cells_from_edge_closed_form"]["ok"], checks["c5_min_cells_from_edge_closed_form"]
    json.dump(dict(checks=checks, wall_s=time.time() - t_all, config=cfg, h_summary=stats(h), v_summary=stats(vv)),
              open(f"{SCR}/step1.json", "w"), indent=1)
    print(json.dumps(checks, indent=1))


def finalize():
    import pyarrow.parquet as pq
    step1 = json.load(open(f"{SCR}/step1.json"))
    stock = json.load(open(f"{SCR}/stock.json"))
    checks = step1["checks"]
    cf = np.load(CLOSED)
    tab = pq.read_table(f"{OUT}/stock_traj.parquet").to_pandas()
    import pandas as pd
    dele = pd.read_csv(f"{OUT}/stock_deletions.csv")
    counts = tab.groupby("t").size()
    c2 = dict(n_deletions=int(len(dele)), n_writes=int(counts.size), rows_per_write_min=int(counts.min()),
              rows_per_write_max=int(counts.max()), ok=bool(len(dele) == 0 and counts.size == 61 and (counts == 60).all()))
    checks["c2_stock_run"] = c2
    assert c2["ok"], c2
    tab = tab.sort_values(["particle_id", "t"])
    assert np.array_equal(np.unique(tab["t"].values), cf["t"]), "stock write times differ from closed-form t"
    P = 60
    sx = tab["x"].values.astype(np.float64).reshape(P, 61)
    sy = tab["y"].values.astype(np.float64).reshape(P, 61)
    sz = tab["z"].values.astype(np.float64).reshape(P, 61)
    assert (tab["particle_id"].values.reshape(P, 61) == np.arange(P)[:, None]).all()
    h, v = hv(sx, sy, sz, cf["lon_m"], cf["lat"], cf["z"])
    c6 = dict(h_m=stats(h), v_m=stats(v), stock_dtype=str(tab["x"].dtype), n_writes=61,
              h_thresholds=H_MAX, v_threshold=V_MAX, ok=bool(h.max() <= H_MAX and v.max() <= V_MAX),
              note="gated self-check (6): stock float64 x, y, z vs lambda_M (closed_form.npz lon_m, lat, z)")
    checks["c6_stock_vs_closed_form_lon_m"] = c6
    assert tab["x"].dtype == np.float64 and tab["y"].dtype == np.float64 and tab["z"].dtype == np.float64
    assert c6["ok"], c6
    # reported (info): stock vs lambda (with fac), KELP vs stock
    h2, v2 = hv(sx, sy, sz, cf["lon"], cf["lat"], cf["z"])
    import xarray as xr
    d = xr.open_dataset(KTRAJ)
    kl, ka, kz = d["lon"].values, d["lat"].values, d["z"].values
    kid = d["trajectory"].values if "trajectory" in d else np.arange(kl.shape[0])
    d.close()
    h3, v3 = hv(kl, ka, kz, sx[:, 1:], sy[:, 1:], sz[:, 1:])
    info = dict(stock_vs_closed_form_with_fac=dict(h_m=stats(h2), v_m=stats(v2)),
                kelp_vs_stock=dict(h_m=stats(h3), v_m=stats(v3), n_times=60,
                                   expected="about 61 m max after 10 days (RISKS R-010)"),
                kelp_vs_closed_form_lon=checks["c1_kelp_vs_closed_form"], kelp_traj_ids_first=[int(x) for x in np.asarray(kid)[:3]],
                fork_side_expectations="fork vs stock = KELP's metric factor fac (about 61 m max); fork vs closed form lon (gated) <= 1e-5 m / 1e-6 m")
    checks["info"] = info
    files = {os.path.relpath(os.path.join(r, f), OUT): C.file_entry(os.path.join(r, f))
             for r, _, fs in os.walk(OUT) for f in sorted(fs) if f != "PROVENANCE.json"}
    inputs = [dict(path=REAL_T, sha256=C.sha(REAL_T), used_for="time_counter values of the 11 daily records only")]
    prov = C.provenance(
        OUT, "P3-T3 F-A analytic_sphere", SELF, [STOCK, os.path.join(os.path.dirname(SELF), "p3_common.py")], inputs,
        [f"{C.LOCK} machine --exclusive -- {C.RUN_ORACLE} python {SELF}",
         f"{C.LOCK} machine --exclusive -- {C.RUN_ORACLE} python {STOCK}",
         f"{C.LOCK} machine --exclusive -- {C.RUN_ORACLE} python {SELF} --finalize"],
        checks, dict(sorted(files.items())), "both",
        dict(config=dict(grid=dict(ny=NY, nx=NX, delta_deg=DELTA, ra_m=RA, K=K, e3t_1d=E3T_1D, e3t_ps=E3T_PS, H_m=46.0),
                         forcing="u0 = float32(0.1) at every face and level, v = w = 0, T 15, S 35, 11 identical records (time_counter copied from the p0 T file)",
                         release="60 particles: j0 in (10, 15, 20) x f in (0.13, 0.41, 0.66, 0.89) x z0 in (5, 15, 25, 35, 43)",
                         closed_form=f"lon(t) = lon0 + t u0 / (M cos(lat0 D2R)), M = {M}, u0 = {U0!r}",
                         kelp_config=step1["config"], stock=stock),
             info=info, seed="none (deterministic construction)", wall_s=step1["wall_s"]))
    print(json.dumps({k: checks[k] for k in ("c2_stock_run", "c6_stock_vs_closed_form_lon_m", "info")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--finalize", action="store_true")
    a = ap.parse_args()
    finalize() if a.finalize else build_and_run()
