"""Mesh adapter (D-003, D-006): raw ORCA12 hgr + zgr -> KELP mesh_mask for the Peru crop (MERGE_SPEC section 4).

    orchestra/bin/run python tools/make_kelp_mesh.py --out <derived root>

writes <out>/mesh/PSY4V3R1_peru_mesh_mask.nc (refuses to overwrite). The crop slice is computed from the raw hgr by
section 3 rules 1-4; rule 4 lands the wet T cells R of the last column (mbathy := 0, mbathy_raw keeps the original);
everything derived from mbathy is computed on the slice extended by one row north and one column east.
"""
from __future__ import annotations

import sys

import netCDF4
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import p0_common as C  # noqa: E402

HGR = [f"{p}{g}" for p in ("glam", "gphi") for g in "tuvf"] + [f"{p}{g}" for p in ("e1", "e2") for g in "tuvf"]
ZGR_2D = ("e3t_ps", "e3w_ps", "hdept", "hdepw")
ZGR_1D = (("e3t_1d", "e3t_0"), ("e3w_1d", "e3w_0"), ("gdept_1d", "gdept_0"), ("gdepw_1d", "gdepw_0"))


def derive(raw, sl):
    """Return dict of derived arrays and the rule-4 set (crop-local rows)."""
    ys, ye, xs, xe, ny, nx = sl["ys"], sl["ye"], sl["xs"], sl["xe"], sl["ny"], sl["nx"]
    mraw_ext = C.zgr_window(raw, "mbathy", ys, ye + 1, xs, xe + 1).astype(np.int16)        # (ny+1, nx+1)
    e3ps_ext = C.zgr_window(raw, "e3t_ps", ys, ye + 1, xs, xe + 1).astype(np.float64)
    with C.open_nc(raw / "PSY4V3R1_mesh_zgr.nc") as d:
        e3t_1d = np.asarray(d["e3t_0"][0, :]).astype(np.float64)
    mb_ext = mraw_ext.copy()
    # rule 4: wet T cells of the crop's last column become land (not the extension column)
    R = np.nonzero(mraw_ext[:ny, nx - 1] > 0)[0]
    mb_ext[R, nx - 1] = 0
    mb = mb_ext[:ny, :nx]
    k = np.arange(C.KRNG)[:, None, None]
    e3t = np.broadcast_to(e3t_1d[:, None, None], (C.KRNG, ny + 1, nx + 1)).copy()
    jj, ii = np.nonzero(mb_ext > 0)
    e3t[mb_ext[jj, ii].astype(np.int64) - 1, jj, ii] = e3ps_ext[jj, ii]
    out = {
        "mbathy": mb.copy(), "mbathy_raw": mraw_ext[:ny, :nx].copy(),
        "tmask": (k < mb[None].astype(np.int64)).astype(np.int8),
        "bottom_level": mb.astype(np.int32), "top_level": (mb > 0).astype(np.int32),
        "e3t_0": e3t[:, :ny, :nx].copy(),
        "e3u_0": np.minimum(e3t[:, :ny, :nx], e3t[:, :ny, 1:nx + 1]),
        "e3v_0": np.minimum(e3t[:, :ny, :nx], e3t[:, 1:ny + 1, :nx]),
    }
    return out, R


def main(argv=None):
    ap = C.base_parser(__doc__.splitlines()[0])
    args = ap.parse_args(argv)
    raw = args.raw
    dst = args.out / C.MESH_REL
    C.refuse_existing(dst)
    hashes = C.verified_mesh_hashes(raw)
    sl = C.compute_slice(raw)
    ys, ye, xs, xe, ny, nx = sl["ys"], sl["ye"], sl["xs"], sl["xe"], sl["ny"], sl["nx"]
    print(f"crop 0-based ys={ys} ye={ye} xs={xs} xe={xe} (1-based {ys+1}..{ye+1}, {xs+1}..{xe+1}) "
          f"j0={sl['j0']} i0={sl['i0']} ny={ny} nx={nx}")
    der, R = derive(raw, sl)
    glamt = C.hgr_window(raw, "glamt", ys, ye, xs, xe)
    gphit = C.hgr_window(raw, "gphit", ys, ye, xs, xe)
    attrs = C.provenance_attrs(sl, hashes, "tools/make_kelp_mesh.py")
    attrs.update({"VertCoord": "zps", "ln_zps": np.int32(1), "IsfCav": np.int32(0), "Iperio": np.int32(0),
                  "Jperio": np.int32(0), "NFold": np.int32(0),
                  "crop_j0_0based": np.int32(sl["j0"]), "crop_i0_0based": np.int32(sl["i0"]),
                  "crop_rule4_n_landed": np.int32(len(R)),
                  "crop_rule4_j_1based": (ys + R + 1).astype(np.int32),
                  "crop_rule4_i_1based": np.full(len(R), xe + 1, dtype=np.int32),
                  "crop_rule4_mbathy_raw": der["mbathy_raw"][R, nx - 1].astype(np.int32)})
    with C.AtomicPath(dst) as part, netCDF4.Dataset(str(part), "w", format="NETCDF4") as o:
        o.createDimension("z", C.KRNG)
        o.createDimension("y", ny)
        o.createDimension("x", nx)
        o.createVariable("x", "i4", ("x",), fill_value=False)[:] = np.arange(xs + 1, xe + 2, dtype=np.int32)
        o.createVariable("y", "i4", ("y",), fill_value=False)[:] = np.arange(ys + 1, ye + 2, dtype=np.int32)
        for n in HGR:
            o.createVariable(n, "f8", ("y", "x"), fill_value=False)[:] = C.hgr_window(raw, n, ys, ye, xs, xe).astype(np.float64)
        o.createVariable("mbathy", "i2", ("y", "x"), fill_value=False)[:] = der["mbathy"]
        o.createVariable("mbathy_raw", "i2", ("y", "x"), fill_value=False)[:] = der["mbathy_raw"]
        for n in ZGR_2D:
            o.createVariable(n, "f8", ("y", "x"), fill_value=False)[:] = C.zgr_window(raw, n, ys, ye, xs, xe).astype(np.float64)
        with C.open_nc(raw / "PSY4V3R1_mesh_zgr.nc") as z:
            for mine, rawname in ZGR_1D:
                o.createVariable(mine, "f8", ("z",), fill_value=False)[:] = np.asarray(z[rawname][0, :]).astype(np.float64)
        o.createVariable("tmask", "i1", ("z", "y", "x"), zlib=True, complevel=1, fill_value=False)[:] = der["tmask"]
        o.createVariable("bottom_level", "i4", ("y", "x"), fill_value=False)[:] = der["bottom_level"]
        o.createVariable("top_level", "i4", ("y", "x"), fill_value=False)[:] = der["top_level"]
        for n in ("e3t_0", "e3u_0", "e3v_0"):
            o.createVariable(n, "f8", ("z", "y", "x"), zlib=True, complevel=1, shuffle=True, fill_value=False)[:] = der[n]
        C.set_attrs(o, attrs)
    print(f"landed (rule 4): {len(R)} cells, j_1based={(ys + R + 1).tolist()}")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
