"""G0.1 test piece (MERGE_SPEC section 7, D-008): 32 x 32 T cells of the Peru crop, records 0-2 of W10.

    orchestra/bin/run python tools/make_piece.py --out <derived root>

Rows jc-15..jc+16 where jc is the Peru-crop row whose median gphit is closest to -12.0; last column = the first column
whose T cells are land at all levels in the derived (rule-4) tmask for those rows, columns ie-31..ie. The piece mesh is
the Peru mesh file sliced (adapter not re-run); the piece forcing is the W10 crop sliced. Refuses to overwrite.
"""
from __future__ import annotations

import sys
from pathlib import Path

import netCDF4
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0_common as C  # noqa: E402

N = 32
VARS_OF = {"T": ("votemper", "vosaline"), "U": ("vozocrtx",), "V": ("vomecrty",), "W": ("vovecrtz",)}


def main(argv=None):
    ap = C.base_parser(__doc__.splitlines()[0])
    args = ap.parse_args(argv)
    mesh = args.out / C.MESH_REL
    if not mesh.exists():
        sys.exit(f"run tools/make_kelp_mesh.py first: {mesh} missing")
    dst_mesh = args.out / C.PIECE_MESH_REL
    fdst = {g: args.out / C.forcing_rel("piece", g) for g in "TUVW"}
    C.refuse_existing(dst_mesh, *fdst.values())
    with C.open_nc(mesh) as d:
        gphit = np.asarray(d["gphit"][:])
        tmask0 = np.asarray(d["tmask"][0])
        gattrs = {k: d.getncattr(k) for k in d.ncattrs()}
        ys, xs = int(d["y"][0]) - 1, int(d["x"][0]) - 1
        ny = d.dimensions["y"].size
    jc = int(np.argmin(np.abs(np.median(gphit, axis=1) + 12.0)))
    j_a = jc - 15
    rows = slice(j_a, j_a + N)
    allland = (tmask0[rows, :] == 0).all(axis=0)
    ie = int(np.nonzero(allland)[0][0])
    i_a = ie - (N - 1)
    if j_a < 0 or j_a + N > ny or i_a < 0:
        sys.exit(f"piece does not fit in the crop: rows {j_a}.., cols {i_a}..")
    cols = slice(i_a, i_a + N)
    print(f"piece: crop-local rows {rows.start}..{rows.stop - 1}, cols {cols.start}..{cols.stop - 1} "
          f"(jc={jc}, ie={ie}); global 0-based ys={ys + j_a} xs={xs + i_a}")
    piece_attrs = dict(gattrs)
    piece_attrs["orca_j0_1based"] = np.int32(ys + j_a + 1)
    piece_attrs["orca_i0_1based"] = np.int32(xs + i_a + 1)
    # the crop_rule4_* attributes keep describing the Peru crop (the piece contains no cell of R, asserted below)
    piece_attrs["crop_rule4_scope"] = "Peru crop; this piece contains no cell of R"
    piece_attrs["piece_tool"] = "tools/make_piece.py"
    piece_attrs["piece_tool_git_commit"] = C.git_commit()
    piece_attrs["piece_crop_local_row0"] = np.int32(j_a)
    piece_attrs["piece_crop_local_col0"] = np.int32(i_a)
    with C.AtomicPath(dst_mesh) as part:
        with C.open_nc(mesh) as s, netCDF4.Dataset(str(part), "w", format="NETCDF4") as o:
            o.createDimension("z", s.dimensions["z"].size)
            o.createDimension("y", N)
            o.createDimension("x", N)
            for name, v in s.variables.items():
                kw = dict(zlib=True, complevel=1) if len(v.dimensions) == 3 else {}
                ov = o.createVariable(name, v.dtype, v.dimensions, fill_value=False, **kw)
                if v.dimensions == ("z", "y", "x"):
                    ov[:] = np.asarray(v[:, rows, cols])
                elif v.dimensions == ("y", "x"):
                    ov[:] = np.asarray(v[rows, cols])
                elif v.dimensions == ("y",):
                    ov[:] = np.asarray(v[rows])
                elif v.dimensions == ("x",):
                    ov[:] = np.asarray(v[cols])
                else:
                    ov[:] = np.asarray(v[:])
                for a in v.ncattrs():
                    ov.setncattr(a, v.getncattr(a))
            C.set_attrs(o, piece_attrs)
            if not np.array_equal(np.asarray(o["mbathy"][:]), np.asarray(o["mbathy_raw"][:])):
                sys.exit("the piece contains a rule-4 cell (mbathy != mbathy_raw)")
    print(f"wrote {dst_mesh}")
    attrs = {k: gattrs[k] for k in ("contract", "crop_rule", "source_hgr_sha256", "source_zgr_sha256",
                                    "orca_global_shape")}
    attrs.update({"orca_j0_1based": piece_attrs["orca_j0_1based"], "orca_i0_1based": piece_attrs["orca_i0_1based"],
                  "tool": "tools/make_piece.py", "tool_git_commit": C.git_commit()})
    for g in "TUVW":
        src = args.out / C.forcing_rel("w10", g)
        if not src.exists():
            sys.exit(f"run tools/crop_glorys.py first: {src} missing")
        with C.AtomicPath(fdst[g]) as part:
            C.copy_forcing([(src, n) for n in VARS_OF[g]], part, slice(0, C.FORCING_NREC["piece"]), rows, cols, attrs)
        print(f"wrote {fdst[g]}", flush=True)


if __name__ == "__main__":
    main()
