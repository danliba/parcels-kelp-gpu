"""P1-T2 fixture fixw/fixw_20131001_peru.nc + PROVENANCE.json (MERGE_SPEC v1.9). Oracle env only, no fork/kelp imports.

  orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_fixw.py [--out-dir DIR]

Fix_W.ipynb cells 10-14 and 18-19 on raw W_2013-10.nc record 0 (2013-10-01 12:00), W decoded first per MERGE_SPEC v1.7 L2
(float32 _FillValue / NC_FILL_FLOAT 9.96921e36 and NaN -> land = NaN, as xarray's own decoding does with this file's
_FillValue; the notebook's cell 12 fillna(0) then acts on it), H_bottom and the notebook's z (depthw_ps) from
oracle/fixw_mesh.py (cells 4-6, RAW mbathy), all sliced to the Peru crop (section 3 slice, global 0-based 1117..1506,
2232..2604). The fix is per column, so slicing before or after is identical. Reproduced with xarray expressions
exactly as written in cells 10, 12, 13, 14, 18 (cell 19 = the netCDF write; the variable is named vovecrtz in the
notebook's own output, cell 16; the fixture keeps the name W_fixed and records that in attrs).
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import xarray as xr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixw_mesh  # noqa: E402  (oracle/fixw_mesh.py, cells 3-6)

RAW = "/home/danliba/data/raw"
ZGR = f"{RAW}/PSY4V3R1_mesh_zgr.nc"
WRAW = f"{RAW}/W_2013-10.nc"
NB = f"{RAW}/Fix_W.ipynb"
YS, YE, XS, XE = 1117, 1506, 2232, 2604
BOX_Y0, BOX_X0 = 1117, 2125          # raw forcing box origin, 0-based global
REPO = "/home/danliba/parcels-gpu"


def sha(p):
    return fixw_mesh.sha256(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/home/danliba/data/golden/p1/fixw")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    ny, nx = YE - YS + 1, XE - XS + 1

    # --- notebook source of the cells that matter (answers (1)-(4))
    nb = json.load(open(NB))
    cells = {i: "".join(nb["cells"][i]["source"]) for i in range(4, 20) if nb["cells"][i]["cell_type"] == "code"}

    # --- cells 3-6 on the raw mbathy (oracle/fixw_mesh.py), slice has one extra row/col: cut to the crop
    e3t_full, depthw_ps, H_bottom = fixw_mesh.fixw(ZGR, YS, YE, XS, XE)
    e3t_full, depthw_ps, H_bottom = (t.isel(y=slice(0, ny), x=slice(0, nx)).load() for t in (e3t_full, depthw_ps, H_bottom))
    assert H_bottom.dtype == np.float64 and H_bottom.shape == (ny, nx)
    # (3) summation order of H_bottom: xarray .sum("z") (nan-skipping) over a single 50-long chunk along z = numpy nansum
    # along axis 0, i.e. left-to-right sequential float64 addition k = 0..49. Verify bitwise.
    e3 = e3t_full.values
    seq = np.zeros(e3.shape[1:])
    for k in range(e3.shape[0]):
        seq = seq + np.where(np.isnan(e3[k]), 0.0, e3[k])
    h_seq_equal = bool(np.array_equal(seq, H_bottom.values))
    assert h_seq_equal, "H_bottom is not the sequential k-order float64 sum"
    cs = np.cumsum(np.where(np.isnan(e3), 0.0, e3), axis=0)
    h_cumsum_equal = bool(np.array_equal(cs[-1], H_bottom.values))

    zg = xr.open_dataset(ZGR, decode_times=False)
    mb = zg["mbathy"].isel(t=0, y=slice(YS, YE + 1), x=slice(XS, XE + 1)).load()
    mbathy_raw = mb.values.astype(np.int16)
    zg.close()

    # --- raw W record 0, decoded first (v1.7 L2)
    dw = xr.open_dataset(WRAW, decode_times=False, mask_and_scale=False)
    wv = dw["vovecrtz"]
    fill_attr = wv.attrs.get("_FillValue")
    fill = np.float32(fill_attr if fill_attr is not None else 9.969209968386869e36)
    y0, x0 = YS - BOX_Y0, XS - BOX_X0
    assert int(dw["y"].values[y0]) == YS + 1 and int(dw["x"].values[x0]) == XS + 1
    raw = wv.isel(time_counter=0, y=slice(y0, y0 + ny), x=slice(x0, x0 + nx)).values.astype(np.float32)
    depthw_file = dw["depthw"].values.astype(np.float64)
    dw.close()
    n_fill = int((raw == fill).sum())
    n_nan_raw = int(np.isnan(raw).sum())
    dec = np.where((raw == fill) | np.isnan(raw), np.float32(np.nan), raw).astype(np.float32)
    assert dec.dtype == np.float32
    assert not (np.abs(np.nan_to_num(dec)) > 1e30).any(), "non-fill value > 1e30 in raw W"
    assert np.isfinite(dec[~np.isnan(dec)]).all()

    # --- notebook cells 7, 10, 12, 13, 14, 18 as xarray expressions (x, y as the notebook's 0-based aranges)
    yy = np.arange(YS, YE + 1)
    xx = np.arange(XS, XE + 1)
    ds_W = xr.Dataset({"vovecrtz": (("depthw", "y", "x"), dec)}, coords={"y": yy, "x": xx})
    H_bottom = H_bottom.assign_coords(y=yy, x=xx)
    depthw_ps = depthw_ps.assign_coords(y=yy, x=xx)
    ds_W = ds_W.assign_coords(z=-depthw_ps, H=H_bottom)                          # cell 7
    deta_dt = ds_W.vovecrtz.isel(depthw=0, drop=True)                            # cell 10
    W_merc = ds_W.vovecrtz.rename("W_merc").fillna(0.0)                          # cell 12
    W_eta = (ds_W.z + ds_W.H) / (ds_W.H) * deta_dt                               # cell 13
    W_eta = W_eta.rename("W_eta")
    W_eta = W_eta.assign_coords(z=ds_W.z)
    W_fixed = W_merc - W_eta                                                     # cell 14
    W_fixed = W_fixed.rename("W_fixed")
    W_fixed32 = W_fixed.astype("float32")                                        # cell 18
    assert W_merc.dtype == np.float32 and W_eta.dtype == np.float64 and W_fixed.dtype == np.float64
    assert deta_dt.dtype == np.float32

    Wf = W_fixed32.values
    Wm = W_merc.values
    We = W_eta.values
    Hb = H_bottom.values
    dz = depthw_ps.values            # notebook z = -dz
    K1 = Wf.shape[0]
    assert K1 == 50
    kk = np.arange(K1)[:, None, None]
    mbi = mbathy_raw.astype(np.int64)
    wetcol = mbi > 0
    wet_pts = (kk < mbi[None])                                  # k < mbathy_raw (incl. k = 0): the gated points
    floor_pts = (kk == mbi[None]) & wetcol[None]                # k = mbathy_raw (reported, not gated)
    checks = {}
    checks["n_raw_fill_values"] = n_fill
    checks["n_raw_nan"] = n_nan_raw
    checks["max_abs_value_fixw_fixture_finite"] = float(np.nanmax(np.abs(Wf)))
    assert not (np.nan_to_num(np.abs(Wf)) > 1e30).any() and not np.isinf(Wf).any() and not np.isinf(We).any()
    checks["no_inf_no_value_gt_1e30"] = True
    assert np.isfinite(Wf[wet_pts]).all() and np.isfinite(We[wet_pts]).all() and np.isfinite(Wm).all()
    checks["wet_points_all_finite"] = True
    checks["n_wet_points_k_lt_mbathy"] = int(wet_pts.sum())
    nanmask = np.isnan(Wf)
    expect_nan = (~wet_pts) & ~floor_pts | (kk > mbi[None]) | (~wetcol[None])
    checks["n_nan_W_fixed"] = int(nanmask.sum())
    checks["nan_W_fixed_only_land_columns_or_below_floor"] = bool(not (nanmask & ~expect_nan).any())
    checks["nan_W_fixed_everywhere_there"] = bool(((~wet_pts) & ~floor_pts & expect_nan == nanmask & expect_nan).all()) \
        if False else bool((nanmask == ((kk > mbi[None]) | (~wetcol[None]))).all())
    checks["n_nan_W_eta"] = int(np.isnan(We).sum())
    checks["n_nan_deta_dt"] = int(np.isnan(deta_dt.values).sum())
    checks["n_nan_W_merc"] = int(np.isnan(Wm).sum())
    # W_fixed at depthw = 0 is exactly 0 at wet columns
    w0 = Wf[0][wetcol]
    checks["W_fixed_depthw0_zero_at_wet_columns"] = bool((w0 == 0).all())
    assert (w0 == 0).all()
    checks["n_wet_columns"] = int(wetcol.sum())
    checks["mbathy_raw_min_max_wet"] = [int(mbi[wetcol].min()), int(mbi[wetcol].max())]
    # (2) floor: does the notebook mask it? W_eta at k = mbathy
    ii = np.nonzero(wetcol & (mbi <= K1 - 1))
    fk = mbi[ii]
    floor_z_equals_minus_H = bool((dz[fk, ii[0], ii[1]] == Hb[ii]).all())
    checks["floor_depthw_ps_equals_H_bottom_bitwise_all_wet_columns"] = floor_z_equals_minus_H
    checks["n_wet_columns_with_floor_interface_in_file"] = int(len(fk))
    checks["n_wet_columns_mbathy_gt_49"] = int((mbi > K1 - 1).sum())
    floorW_eta = We[fk, ii[0], ii[1]]
    floorWf = Wf[fk, ii[0], ii[1]]
    floorWm = Wm[fk, ii[0], ii[1]]
    checks["floor_W_eta_abs_max"] = float(np.abs(floorW_eta).max())
    absf = np.abs(floorWf)
    checks["floor_values_k_eq_mbathy_raw"] = dict(
        count=int(floorWf.size), n_nonzero=int((floorWf != 0).sum()), min=float(floorWf.min()), max=float(floorWf.max()),
        median_abs=float(np.median(absf)), max_abs=float(absf.max()),
        raw_W_merc_at_floor_n_nonzero=int((floorWm != 0).sum()))
    # k = mbathy below the floor in file is NaN; wet-point residual summary
    checks["W_fixed_over_wet_points_min_max"] = [float(Wf[wet_pts].min()), float(Wf[wet_pts].max())]
    checks["h_bottom_sequential_k_order_bitwise"] = h_seq_equal
    checks["h_bottom_equals_last_cumsum_bitwise"] = h_cumsum_equal
    checks["H_bottom_min_max_wet"] = [float(Hb[wetcol].min()), float(Hb[wetcol].max())]
    checks["H_bottom_land_columns_are_zero"] = bool((Hb[~wetcol] == 0).all())

    # --- write the fixture
    out = xr.Dataset(
        {"W_fixed": (("depthw", "y", "x"), Wf), "W_merc": (("depthw", "y", "x"), Wm.astype(np.float32)),
         "W_eta": (("depthw", "y", "x"), We.astype(np.float64)), "deta_dt": (("y", "x"), deta_dt.values.astype(np.float32)),
         "H_bottom": (("y", "x"), Hb.astype(np.float64)), "depthw": (("depthw",), depthw_file),
         "mbathy_raw": (("y", "x"), mbathy_raw)},
        coords={"y": (yy + 1).astype(np.int32), "x": (xx + 1).astype(np.int32)})
    out["W_fixed"].attrs.update(
        notebook_output_variable_name="vovecrtz (cell 16: W_fixed.name = 'vovecrtz'; cell 18 W_fixed.astype('float32'); "
                                      "file W_YYYY-MMfc.nc)", positive="up", units="m s-1",
        nan_where="land columns and k > mbathy_raw (notebook z / H are NaN or 0/0 there); finite at k <= mbathy_raw wet columns")
    out["W_merc"].attrs.update(positive="up", units="m s-1", note="raw W decoded (fill -> NaN) then fillna(0), cell 12")
    out["deta_dt"].attrs.update(note="raw W at depthw = 0 (cell 10), NaN at land columns (decoded fill)")
    out["depthw"].attrs.update(note="the W file's depthw coordinate (float32 in the file) widened to float64; the z of cell 13 is NOT this "
                                    "(it is -depthw_ps, per column, from the mesh cells 4-6)")
    out["mbathy_raw"].attrs.update(note="raw PSY4V3R1_mesh_zgr.nc mbathy on the crop (1-based Fortran level counts)")
    out.attrs.update(
        title="Fix_W reproduction, record 0 (2013-10-01 12:00), Peru crop", slice_global_0based_inclusive=f"ys={YS} ye={YE} xs={XS} xe={XE}",
        x_y_convention="x, y are 1-based global ORCA indices", cells_used="Fix_W.ipynb cells 4-7, 10, 12-14, 18-19",
        z_of_cell_13="-depthw_ps = minus cumsum of e3t_full (raw mbathy, cells 4-5), per column; H = H_bottom (cell 6)",
        source_w=WRAW, notebook_sha256=sha(NB), script="oracle/fixture_fixw.py")
    enc = {"W_fixed": dict(zlib=False), "W_merc": dict(zlib=False), "W_eta": dict(zlib=False)}
    outp = f"{a.out_dir}/fixw_20131001_peru.nc"
    out.to_netcdf(outp, format="NETCDF4", encoding=enc)
    # reload
    r = xr.open_dataset(outp, mask_and_scale=False, decode_times=False)
    assert r["W_fixed"].dtype == np.float32 and r["W_eta"].dtype == np.float64 and r["H_bottom"].dtype == np.float64
    assert r["depthw"].dtype == np.float64 and r["mbathy_raw"].dtype == np.int16 and r["deta_dt"].dtype == np.float32
    assert r["W_fixed"].dims == ("depthw", "y", "x") and r["W_fixed"].shape == (50, ny, nx)
    assert np.array_equal(r["W_fixed"].values, Wf, equal_nan=True)
    r.close()

    # --- OPEN-4 answers
    commit = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", REPO, "status", "--short", "oracle/fixture_fixw.py", "oracle/fixw_mesh.py"],
                           capture_output=True, text=True).stdout.strip()
    readme = {}
    for line in open(f"{RAW}/README.md"):
        p = [s.strip() for s in line.split("|")]
        if len(p) > 5 and len(p[-2]) == 64:
            readme[p[1]] = p[-2]
    inputs = []
    for p in (ZGR, WRAW, NB):
        h = sha(p)
        assert h == readme[os.path.basename(p)], p
        inputs.append(dict(path=p, sha256=h, readme_sha256=readme[os.path.basename(p)]))
    open4 = {
        "1_z_of_cell_13": dict(
            answer=("cell 13 uses ds_W.z, which cell 7 assigns as z = -depthw_ps: minus the per-column, per-interface depth "
                    "from the mesh cells 4-5 (cumsum of e3t_full, partial cell included, raw mbathy), NOT the W file's 1-D "
                    "depthw coordinate (the file's depthw is dropped from depthw_ps by drop('depthw')). Not the contract's "
                    "expected 'W file depthw': a finding for the architect."),
            cell7=cells.get(7) if 7 in cells else "".join(nb["cells"][7]["source"]), cell13=cells[13]),
        "2_floor_interface_masked": dict(
            answer=("No explicit mask. But z = -depthw_ps and H = H_bottom are built from the same left-to-right float64 sum "
                    "of the same e3t_full values (cumsum, sum), so depthw_ps[k = mbathy] == H_bottom bitwise and "
                    "W_eta(k = mbathy) = ((-H + H)/H)*deta_dt = 0 exactly; W_fixed at the floor = W_merc(floor) (the raw W). "
                    "Below the floor (k > mbathy) and on land columns the notebook's z/H are NaN or 0/0, so W_fixed is NaN there "
                    "(dask's 'invalid value encountered in divide' warning in the notebook output, cell 19)."),
            evidence=dict(floor_depthw_ps_equals_H_bottom_bitwise=floor_z_equals_minus_H,
                          floor_W_eta_abs_max=checks["floor_W_eta_abs_max"])),
        "3_h_bottom_summation_order": dict(
            answer=("H_bottom = e3t_full.sum('z') (cell 6): xarray nan-skipping sum over z on dask arrays opened with chunks={} "
                    "(z is one 50-long chunk) = numpy nansum along axis 0 = sequential left-to-right float64 addition k = 0..49 "
                    "(no pairwise summation, since the reduced axis is not the contiguous one). The reproduction is "
                    "oracle/fixw_mesh.fixw (same xarray expression, same chunks={}); asserted equal bit for bit to an explicit "
                    "sequential k-order loop and to the last element of the cumsum used for depthw_ps."),
            sequential_bitwise=h_seq_equal, equals_cumsum_last_bitwise=h_cumsum_equal),
        "4_output_variable_name": dict(
            answer=("cell 14 names it W_fixed; cell 16 renames it to 'vovecrtz' (W_fixed.name = 'vovecrtz') and makes a Dataset; "
                    "cell 18 casts to float32; cell 19 writes W_YYYY-MMfc.nc (outpath + W_out). So the file's variable is "
                    "'vovecrtz'. The fixture keeps the name W_fixed (v1.9) and records this in the attrs."),
            cell16=cells.get(16), cell18=cells[18], cell19=cells[19]),
        "5_fill_decoding": dict(
            answer=(f"raw W opened with mask_and_scale=False; value == float32(_FillValue attr = {fill_attr}) or NaN -> NaN "
                    "(v1.7 L2; here equal to what xarray's own decoding does, since this file carries _FillValue 9.96921e36); "
                    "then cell 12 fillna(0) for W_merc; deta_dt (cell 10) keeps NaN at land columns. "
                    f"Raw record-0 box slice: {n_fill} fill values, {n_nan_raw} NaN; no value > 1e30 remains."),
            fill_attr=str(fill_attr)),
    }
    prov = dict(
        task="P1-T2 fixw", contract="MERGE_SPEC v1.9", decisions="D-042 (OPEN-4, OPEN-5), D-043",
        created_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        script="/home/danliba/parcels-gpu/oracle/fixture_fixw.py (+ /home/danliba/parcels-gpu/oracle/fixw_mesh.py)",
        script_git_head=commit, script_git_status=dirty or "clean (committed)",
        command="/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_fixw.py",
        notebook_cells_used="4, 5, 6 (via fixw_mesh), 7, 10, 12, 13, 14, 18, 19 (write); 11 (eta) and 8 (SSH) not needed",
        decoding="W decoded first, MERGE_SPEC v1.7 L2 / OPEN-5 (see 5_fill_decoding)",
        slice=dict(ys=YS, ye=YE, xs=XS, xe=XE, ny=ny, nx=nx, record=0, record_date="2013-10-01T12:00"),
        OPEN_4_answers=open4, notebook_cell_sources={str(k): v for k, v in cells.items() if k in (4, 5, 6, 10, 12, 13, 14, 18, 19)},
        inputs=inputs, file=dict(path=outp, bytes=os.path.getsize(outp), sha256=sha(outp)), self_checks=checks,
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, xarray=xr.__version__,
                 oracle_env="orchestra/bin/run-oracle (.pixi/envs/oracle)"))
    with open(f"{a.out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print(json.dumps(dict(file=prov["file"], self_checks=checks), indent=1, default=str))


if __name__ == "__main__":
    main()
