"""Forcing crops (MERGE_SPEC sections 2 and 6): GLORYS12 daily means -> M31 (records 0-30) and W10 (records 0-10).

    orchestra/bin/run python tools/crop_glorys.py --out <derived root>

Reads the Peru slice from the mesh file written by tools/make_kelp_mesh.py (<out>/mesh/...), so the forcing and the mesh
share one slice by construction (positional, section 3). Writes grid_T (votemper + vosaline), grid_U, grid_V, grid_W
under <out>/forcing/{m31,w10}/. Raw names, dtypes, attributes, time_counter, depth coordinates, nav_lon/nav_lat and the
1-based x/y are kept; values are not modified (rule 4 does not touch the forcing). Refuses to overwrite.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0_common as C  # noqa: E402


def main(argv=None):
    ap = C.base_parser(__doc__.splitlines()[0])
    args = ap.parse_args(argv)
    raw = args.raw
    mesh = args.out / C.MESH_REL
    if not mesh.exists():
        sys.exit(f"run tools/make_kelp_mesh.py first: {mesh} missing")
    with C.open_nc(mesh) as d:
        y1, x1 = d["y"][:], d["x"][:]
        sl_attrs = {k: d.getncattr(k) for k in ("orca_j0_1based", "orca_i0_1based", "source_hgr_sha256",
                                                "source_zgr_sha256", "contract", "crop_rule", "orca_global_shape")}
    ys, xs = int(y1[0]) - 1, int(x1[0]) - 1
    ny, nx = len(y1), len(x1)
    y0, x0, _, _ = C.raw_forcing_origin(raw)
    jsl, isl = slice(ys - y0, ys - y0 + ny), slice(xs - x0, xs - x0 + nx)
    targets = [(k, g) for k in ("m31", "w10") for g in "TUVW"]
    C.refuse_existing(*[args.out / C.forcing_rel(k, g) for k, g in targets])
    attrs = dict(sl_attrs)
    attrs.update({"tool": "tools/crop_glorys.py", "tool_git_commit": C.git_commit()})
    for kind, grid in targets:
        dst = args.out / C.forcing_rel(kind, grid)
        srcs = [(raw / f, v) for f, v in C.RAW_FORCING[grid]]
        with C.AtomicPath(dst) as part:
            C.copy_forcing(srcs, part, slice(0, C.FORCING_NREC[kind]), jsl, isl, attrs)
        print(f"wrote {dst}", flush=True)


if __name__ == "__main__":
    main()
