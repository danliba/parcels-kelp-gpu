"""P1-T2 fixtures kelp_reader/{static,rec000,rec010}.npz + PROVENANCE.json (MERGE_SPEC v1.9). Oracle env only.

  orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_reader.py [--out-dir DIR]

Loads the derived mesh with KELP's NemoReader.load_mesh (cgrid, shrunk; as tests/contract/kelp_dump.py), opens the W10
crop with open_dataset (Fdrift3D) and reproduces NemoReader._read_nemo_cgrid_3d step by step with KELP's own functions
(_read_raster, nemo_cgrid_thickness, nemo_cgrid_w_from_continuity), keeping the float64 intermediates. Asserts bit
equality of u, v, w with read_velocities(...) (velocity_float32=True: the f4 VelocityField of v1.9 w_vd; and the default
float64 reader as a second check) for records 0 and 10; any mismatch stops the script (the fixture would not be KELP's).
No fork code is imported. Self-checks run on the arrays before and after writing.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np

D = "/home/danliba/data/derived/p0"
MESH = f"{D}/mesh/PSY4V3R1_peru_mesh_mask.nc"
FT = f"{D}/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_T.nc"
RECS = (0, 10)
REPO = "/home/danliba/parcels-gpu"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/home/danliba/data/golden/p1/kelp_reader")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    import kelp
    import xarray
    from kelp.core.geometry import DEG2RAD, METERS_PER_DEG_LAT
    from kelp.readers.nemo._vertical import nemo_cgrid_thickness, nemo_cgrid_w_from_continuity
    from kelp.readers.nemo.reader import NemoReader, _read_raster

    log = io.StringIO()
    cfg = SimpleNamespace(meshpath=MESH, nemo_grid="cgrid", rotation=None, r_earth=None, nemo_partial_cells="shrunk")
    with contextlib.redirect_stdout(log):
        mesh = NemoReader.load_mesh(cfg)
    mode = SimpleNamespace(Fdrift3D=True, var_u=None, var_v=None, var_eta=None, sigma_mean=False, sigma_layer=0,
                           sample_vars=[])
    with contextlib.redirect_stdout(log):
        ds = NemoReader.open_dataset(FT, mode_cfg=mode)

    ny, nx = mesh._structured_shape
    zw = np.asarray(mesh._nemo_cgrid_zw, np.float64)
    K = zw.size - 1
    lay = mesh._nemo_cgrid_layout
    nlev = mesh._nemo_cgrid_nlev_raster
    e2u, e1v = (m.reshape(ny, nx) for m in (mesh._nemo_cgrid_e2u, mesh._nemo_cgrid_e1v))
    area = mesh._nemo_cgrid_area.reshape(ny, nx)
    e3b = np.asarray(mesh._nemo_cgrid_e3b).reshape(ny, nx)
    e3u, e3v = (nemo_cgrid_thickness(zw, getattr(mesh, f"_nemo_cgrid_kb{n}").reshape(ny, nx),
                                     getattr(mesh, f"_nemo_cgrid_e3{n}").reshape(ny, nx)) for n in ("u", "v"))
    e3t = nemo_cgrid_thickness(zw, np.where(nlev > 0, nlev - 1, -1), e3b)
    volume = area * e3t
    n_wet = int((nlev > 0).sum())
    elem_ji = np.asarray(mesh._nemo_cgrid_elem_ji)[:n_wet].astype(np.int64)
    c = mesh._nemo_cgrid_corners[:n_wet]
    st = dict(e2u=e2u, e1v=e1v, area=area, nlev=nlev.astype(np.int32),
              face_levels_U=mesh._nemo_cgrid_face_levels["U"].astype(np.int32),
              face_levels_V=mesh._nemo_cgrid_face_levels["V"].astype(np.int32),
              zw=zw, e3b=e3b,
              kbu=np.asarray(mesh._nemo_cgrid_kbu, np.int32), kbv=np.asarray(mesh._nemo_cgrid_kbv, np.int32),
              e3u_c=np.asarray(mesh._nemo_cgrid_e3u, np.float64), e3v_c=np.asarray(mesh._nemo_cgrid_e3v, np.float64),
              e3u=e3u, e3v=e3v, e3t=e3t, volume=volume, elem_ji=elem_ji, n_wet=np.int64(n_wet))
    for q in range(4):
        st[f"F{q}_lon"] = np.asarray(mesh.nodes_lon[c[:, q]], np.float64)
        st[f"F{q}_lat"] = np.asarray(mesh.nodes_lat[c[:, q]], np.float64)
    st["shape"] = np.array([ny, nx], np.int64)
    info = dict(layout_label=lay.label(), kelp_version=kelp.__version__, METERS_PER_DEG_LAT=METERS_PER_DEG_LAT,
                DEG2RAD=DEG2RAD, kelp_commit="e72e3b76f5463d13eb1ee9081c89236b6356ac91", K=K, ny=ny, nx=nx,
                partial_cells="shrunk", nemo_grid="cgrid")
    st["info"] = json.dumps(info)

    checks = {}
    # ---- static self-checks
    wet2 = nlev > 0
    kk = np.arange(K)[:, None, None]
    checks["n_wet"] = n_wet
    checks["volume_positive_at_wet"] = bool((volume[kk < nlev] > 0).all())
    dzw = np.diff(zw)
    jj, ii = np.nonzero(wet2)
    vb = volume[nlev[jj, ii] - 1, jj, ii]
    ab = area[jj, ii] * dzw[nlev[jj, ii] - 1]
    part = e3b[jj, ii] < dzw[nlev[jj, ii] - 1] * (1 - 1e-4)
    checks["n_partial_bottom_shallower"] = int(part.sum())
    checks["partial_bottom_volume_lt_area_dzw"] = bool((vb[part] < ab[part]).all())
    checks["n_deeper_than_reference_bottom"] = int((e3b[jj, ii] > dzw[nlev[jj, ii] - 1] * (1 + 1e-4)).sum())
    for k_, v_ in st.items():
        if k_ != "info" and np.asarray(v_).dtype.kind == "f":
            assert np.isfinite(v_).all(), f"static {k_} not finite"
    checks["static_all_finite"] = True
    dt_expect = dict(e2u="f8", e1v="f8", area="f8", nlev="i4", face_levels_U="i4", face_levels_V="i4", zw="f8", e3b="f8",
                     kbu="i4", kbv="i4", e3u_c="f8", e3v_c="f8", e3u="f8", e3v="f8", e3t="f8", volume="f8", elem_ji="i8",
                     n_wet="i8", shape="i8")
    for k_, d_ in dt_expect.items():
        assert np.asarray(st[k_]).dtype == np.dtype(d_), (k_, np.asarray(st[k_]).dtype)
    for q in range(4):
        assert st[f"F{q}_lon"].dtype == np.float64 and st[f"F{q}_lon"].shape == (n_wet,)
    assert st["kbu"].shape == (ny * nx,) and st["e3u_c"].shape == (ny * nx,) and elem_ji.shape == (n_wet, 2)
    np.savez(f"{a.out_dir}/static.npz", **st)

    # ---- records
    for r in RECS:
        uv = []
        for nm, k in (("u", "U"), ("v", "V")):
            arr = _read_raster(ds[nm].isel(time=r), lay, k, nm, vector=True, check=True,
                               face_levels=mesh._nemo_cgrid_face_levels[k])
            assert arr.shape == (K, ny, nx)
            uv.append(arr.astype(np.float32).astype(np.float64))
        u, v = uv
        flux_u = u * e2u * e3u
        flux_v = v * e1v * e3v
        w = nemo_cgrid_w_from_continuity(u, v, e2u, e1v, e3u, e3v, area, nlev)
        # bit-equality with KELP's own reader, f4 velocity dtype (v1.9) and the default float64 reader
        with contextlib.redirect_stdout(log):
            vel32 = NemoReader.read_velocities(ds, r, mesh, mode, velocity_float32=True)
            vel64 = NemoReader.read_velocities(ds, r, mesh, mode)
        w_vd = w.astype(np.float32)
        assert vel32.w.dtype == np.float32 and vel32.u.dtype == np.float32
        assert np.array_equal(vel32.w.reshape(K + 1, ny, nx).view(np.uint32), w_vd.view(np.uint32)), f"w f4 rec {r}"
        assert np.array_equal(vel32.u.reshape(K, ny, nx).view(np.uint32), u.astype(np.float32).view(np.uint32)), f"u f4 rec {r}"
        assert np.array_equal(vel32.v.reshape(K, ny, nx).view(np.uint32), v.astype(np.float32).view(np.uint32)), f"v f4 rec {r}"
        assert vel64.w.dtype == np.float64
        assert np.array_equal(vel64.w.reshape(K + 1, ny, nx).view(np.uint64), w.view(np.uint64)), f"w f8 rec {r}"
        assert np.array_equal(vel64.u.reshape(K, ny, nx).view(np.uint64), u.view(np.uint64)), f"u f8 rec {r}"
        assert np.array_equal(vel64.v.reshape(K, ny, nx).view(np.uint64), v.view(np.uint64)), f"v f8 rec {r}"
        checks[f"rec{r}_bit_equal_read_velocities"] = "u, v, w: f4 reader (velocity_float32=True) and f8 default reader"
        for nm, arr in (("u", u), ("v", v), ("flux_u", flux_u), ("flux_v", flux_v), ("w_cont", w)):
            assert np.isfinite(arr).all(), f"rec {r} {nm} not finite"
        assert np.isfinite(w_vd).all()
        wet3 = kk < nlev
        w_floor_ok = True
        wetj, weti = np.nonzero(wet2)
        for kz in np.unique(nlev[wet2]):
            m = nlev[wet2] == kz
            w_floor_ok &= bool((w[kz:, wetj[m], weti[m]] == 0).all())
        w_land = bool((w[:, ~wet2] == 0).all())
        w0 = np.abs(w[0][wet2])
        checks[f"rec{r}"] = dict(w_cont_floor_and_below_zero_wet=bool(w_floor_ok), w_cont_land_zero=w_land,
                                 abs_w0_wet=dict(min=float(w0.min()), median=float(np.median(w0)),
                                                 p99=float(np.percentile(w0, 99)), max=float(w0.max()),
                                                 mean=float(w0.mean())),
                                 u_nonzero=int((u != 0).sum()), v_nonzero=int((v != 0).sum()))
        assert w_floor_ok and w_land, f"w floor/land not zero rec {r}"
        np.savez(f"{a.out_dir}/rec{r:03d}.npz", record=np.int64(r), u=u, v=v, flux_u=flux_u, flux_v=flux_v,
                 w_cont=w, w_vd=w_vd, info=json.dumps(dict(record=r, kelp_version=kelp.__version__,
                                                           velocity_dtype_of_w_vd="float32 (velocity_float32=True)",
                                                           note="u, v, w_cont equal the default float64 reader bit for bit")))
        del u, v, flux_u, flux_v, w, w_vd, vel32, vel64

    # ---- reload check and sizes
    files = {}
    for f in ("static.npz", "rec000.npz", "rec010.npz"):
        p = f"{a.out_dir}/{f}"
        z = np.load(p)
        for k_ in z.files:
            if z[k_].dtype.kind == "f":
                assert np.isfinite(z[k_]).all()
        files[f] = dict(bytes=os.path.getsize(p), sha256=sha(p))
    chk = np.load(f"{a.out_dir}/rec010.npz")
    assert chk["w_cont"].shape == (K + 1, ny, nx) and chk["w_vd"].dtype == np.float32 and chk["u"].dtype == np.float64

    commit = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", REPO, "status", "--short", "oracle/fixture_kelp_reader.py"],
                           capture_output=True, text=True).stdout.strip()
    manif = {}
    for line in open(f"{D}/MANIFEST.sha256"):
        h, n = line.split()
        manif[n] = h
    inputs = [dict(path=MESH, sha256=sha(MESH), manifest_sha256=manif["mesh/PSY4V3R1_peru_mesh_mask.nc"])]
    for g in ("T", "U", "V"):
        p = FT.replace("grid_T", f"grid_{g}")
        inputs.append(dict(path=p, sha256=sha(p), manifest_sha256=manif["forcing/w10/" + os.path.basename(p)]))
    for i in inputs:
        assert i["sha256"] == i["manifest_sha256"], i
    prov = dict(
        task="P1-T2 kelp_reader", contract="MERGE_SPEC v1.9", decisions="D-042, D-043",
        created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        code="KELP (CliDyn/kelp PR #6) commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, kelp-tracker " + kelp.__version__
             + " in the oracle env (unmodified)",
        script="/home/danliba/parcels-gpu/oracle/fixture_kelp_reader.py", script_git_head=commit,
        script_git_status=dirty or "clean (committed)",
        command="/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_reader.py",
        config=dict(mesh=dict(nemo_grid="cgrid", nemo_partial_cells="shrunk", meshpath=MESH),
                    mode="Fdrift3D (open_dataset on the W10 grid_T crop; U, V siblings)", records=list(RECS),
                    records_dates="2013-10-01T12:00 (0), 2013-10-11T12:00 (10)", seed="none (deterministic)"),
        velocity_dtype_note=("fixtures are made with the reader's float32 option (velocity_float32=True) so w_vd is f4 as in v1.9; "
                             "u, v (raw float32 widened) and w_cont are identical bit for bit with the golden-run default "
                             "float64 reader (asserted); only w_vd's dtype differs from the golden KELP run's default."),
        inputs=inputs, files=files, self_checks=checks,
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, xarray=xarray.__version__,
                 kelp=kelp.__version__, oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"),
        reader_log=log.getvalue()[-2000:])
    with open(f"{a.out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print(json.dumps(dict(files=files, self_checks=checks), indent=1, default=str))


if __name__ == "__main__":
    main()
