"""Run under orchestra/bin/run-oracle (KELP's environment). Not a test (name does not match test_*.py).

  kelp_dump.py mesh   --mesh MESH.nc --out OUT.npz
  kelp_dump.py forcing --mesh MESH.nc --forcing-t GRID_T.nc --idx IDX.npz --out OUT.npz

mesh:    loads the mesh with KELP's NemoReader.load_mesh (nemo_grid cgrid) and dumps what the G0.5 tests compare
         (KELP's own _read_raster output for glamt/gphit/e1t/e2t/e2u/e1v, F points from Mesh.nodes_lon/lat, the
         vertical rasters, the load log). Any exception is dumped as text, not raised.
forcing: NemoReader.open_dataset + read_velocities (Fdrift3D) for u, v and read_scalar_fields (Fdrift3D) for
         votemper / vosaline at the sampled (rec, k, j, i) given in IDX.npz (keys <v>_rec/_k/_j/_i, v in u, v, t, s).
"""
import argparse
import contextlib
import io
import json
import traceback
from types import SimpleNamespace

import numpy as np


def load(mesh_path, log):
    from kelp.readers.nemo.reader import NemoReader
    cfg = SimpleNamespace(meshpath=mesh_path, nemo_grid="cgrid", rotation=None, r_earth=None,
                          nemo_partial_cells="shrunk")
    with contextlib.redirect_stdout(log):
        return NemoReader.load_mesh(cfg)


def dump_mesh(a):
    log = io.StringIO()
    out = {}
    try:
        import xarray as xr
        from kelp.readers.nemo._layout import nemo_cgrid_to_canonical  # noqa: F401
        from kelp.readers.nemo.reader import _read_raster
        mesh = load(a.mesh, log)
        lay = mesh._nemo_cgrid_layout
        ds = xr.open_dataset(a.mesh, decode_times=False)
        for nm, kind in (("glamt", "T"), ("gphit", "T"), ("e1t", "T"), ("e2t", "T"), ("e2u", "U"), ("e1v", "V")):
            out[f"raster_{nm}"] = _read_raster(ds[nm].squeeze(), lay, kind, nm, check=True)
        ds.close()
        ny, nx = mesh._structured_shape
        ej, ei = mesh._nemo_cgrid_elem_ji[:, 0], mesh._nemo_cgrid_elem_ji[:, 1]
        c = mesh._nemo_cgrid_corners
        for q, (dj, di) in enumerate(((-1, -1), (-1, 0), (0, 0), (0, -1))):
            out[f"F{q}_j"], out[f"F{q}_i"] = ej + dj, ei + di
            out[f"F{q}_lon"], out[f"F{q}_lat"] = mesh.nodes_lon[c[:, q]], mesh.nodes_lat[c[:, q]]
        out["elem_ji"] = mesh._nemo_cgrid_elem_ji
        out["nlev_raster"] = mesh._nemo_cgrid_nlev_raster
        out["zw"] = mesh._nemo_cgrid_zw
        out["e3b"] = np.asarray(mesh._nemo_cgrid_e3b).reshape(ny, nx)
        out["area"] = np.asarray(mesh._nemo_cgrid_area).reshape(ny, nx)
        out["face_levels_U"] = mesh._nemo_cgrid_face_levels["U"]
        out["face_levels_V"] = mesh._nemo_cgrid_face_levels["V"]
        out["shape"] = np.array([ny, nx])
        out["info"] = json.dumps({"layout_label": lay.label(), "layout_fold": str(lay.fold),
                                  "layout_periodic": bool(lay.periodic),
                                  "zps_refusal": mesh._nemo_cgrid_zps_refusal, "ok": True})
    except Exception:
        out["info"] = json.dumps({"ok": False, "error": traceback.format_exc()})
    out["log"] = log.getvalue()
    np.savez(a.out, **out)


def dump_forcing(a):
    from kelp.readers.nemo.reader import NemoReader
    log = io.StringIO()
    idx = np.load(a.idx)
    out = {}
    try:
        mesh = load(a.mesh, log)
        mode = SimpleNamespace(Fdrift3D=True, var_u=None, var_v=None, var_eta=None, sigma_mean=False, sigma_layer=0,
                               sample_vars=["votemper", "vosaline"])
        with contextlib.redirect_stdout(log):
            ds = NemoReader.open_dataset(a.forcing_t, mode_cfg=mode)
        recs = sorted({int(r) for v in "uvts" for r in idx[f"{v}_rec"]})
        for v in "uvts":
            out[f"{v}_val"] = np.full(len(idx[f"{v}_rec"]), np.nan)
        for r in recs:
            with contextlib.redirect_stdout(log):
                vel = NemoReader.read_velocities(ds, r, mesh, mode, sample_vars=["votemper", "vosaline"])
            ny, nx = mesh._structured_shape
            fields = {"u": vel.u, "v": vel.v, "t": vel.scalars["votemper"], "s": vel.scalars["vosaline"]}
            for v, arr in fields.items():
                m = idx[f"{v}_rec"] == r
                k, j, i = idx[f"{v}_k"][m], idx[f"{v}_j"][m], idx[f"{v}_i"][m]
                out[f"{v}_val"][m] = np.asarray(arr)[k, j * nx + i]
        out["info"] = json.dumps({"ok": True, "records": recs})
    except Exception:
        out["info"] = json.dumps({"ok": False, "error": traceback.format_exc()})
    out["log"] = log.getvalue()
    np.savez(a.out, **out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["mesh", "forcing"])
    ap.add_argument("--mesh", required=True)
    ap.add_argument("--forcing-t")
    ap.add_argument("--idx")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    (dump_mesh if a.cmd == "mesh" else dump_forcing)(a)


if __name__ == "__main__":
    main()
