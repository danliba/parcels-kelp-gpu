"""Fix_W.ipynb cells 3-6 re-implemented verbatim (xarray) on the RAW zgr mbathy, for a slice.

No fork, kelp or tools imports. Run only via orchestra/bin/run-oracle (cwd is $HOME: use absolute paths).
  fixw_mesh.py --slice ys ye xs xe --out OUT.nc [--zgr PATH]
ys..ye, xs..xe are global 0-based INCLUSIVE indices (MERGE_SPEC section 3); the output covers rows ys..ye+1 and
columns xs..xe+1 (one row north, one column east, tolerances.yaml P0.G0.5b). Writes no golden file (D-013).
"""
import argparse
import hashlib
import os

import numpy as np
import xarray as xr


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fixw(mesh_path, ys, ye, xs, xe):
    # cell 3 (mesh load; notebook opens with chunks={}); the slice is taken right after, cell-wise ops are local
    ds_mesh = xr.open_dataset(mesh_path, chunks={})
    ds_mesh = ds_mesh.assign_coords(x=np.arange(ds_mesh.sizes["x"]))
    ds_mesh = ds_mesh.assign_coords(y=np.arange(ds_mesh.sizes["y"]))
    ds_mesh = ds_mesh.assign_coords(z=np.arange(ds_mesh.sizes["z"]))
    ds_mesh = ds_mesh.squeeze()
    ds_mesh = ds_mesh.isel(y=slice(ys, ye + 2), x=slice(xs, xe + 2))

    # cell 4
    e3t_full = xr.where(
        (ds_mesh.z + 1) <= (ds_mesh.mbathy - 1),
        ds_mesh.e3t_0,
        ds_mesh.e3t_ps,
    ).where((ds_mesh.z + 1) <= ds_mesh.mbathy)

    # cell 5
    depthw_ps = e3t_full.cumsum("z").where((ds_mesh.z + 1) <= ds_mesh.mbathy)
    depthw_ps = depthw_ps.shift(z=1).fillna(0.0)
    depthw_ps = depthw_ps.where(ds_mesh.z <= ds_mesh.mbathy)
    depthw_ps = depthw_ps.rename({"z": "depthw"}).drop_vars("depthw")

    # cell 6
    H_bottom = e3t_full.sum("z")
    return e3t_full, depthw_ps, H_bottom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slice", nargs=4, type=int, required=True, metavar=("YS", "YE", "XS", "XE"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--zgr", default=os.path.expanduser("~/data/raw/PSY4V3R1_mesh_zgr.nc"))
    a = ap.parse_args()
    ys, ye, xs, xe = a.slice
    e3t_full, depthw_ps, H_bottom = fixw(a.zgr, ys, ye, xs, xe)
    ds = xr.Dataset({"e3t_full": e3t_full, "depthw_ps": depthw_ps, "H_bottom": H_bottom})
    ds.attrs.update(
        slice_ys=ys, slice_ye=ye, slice_xs=xs, slice_xe=xe,
        slice_convention="global 0-based inclusive; output covers ys..ye+1, xs..xe+1 (one row north, one col east)",
        input_zgr=a.zgr, input_zgr_sha256=sha256(a.zgr),
        notebook_sha256="c5e58acd39e73986f9494414a56dde71c538b0dfebcad5d6a45318587a537c4a",
    )
    ds.load().to_netcdf(a.out)


if __name__ == "__main__":
    main()
