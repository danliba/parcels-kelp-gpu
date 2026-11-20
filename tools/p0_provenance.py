"""PROVENANCE.json and MANIFEST.sha256 of the derived Phase 0 dataset (MERGE_SPEC section 6). Run last.

    orchestra/bin/run python tools/p0_provenance.py --out <derived root>

PROVENANCE.json: inputs (path, sha256 from ~/data/raw/README.md; the two mesh files are re-hashed and must match),
tools and git commit, slices (Peru and piece, 0- and 1-based), raw zgr dtypes, environment versions, created_utc and
"crop_rule4_landed". MANIFEST.sha256: "<sha256>  <relative path>" for every file under <out> except itself.
Refuses to overwrite either file.
"""
from __future__ import annotations

import datetime
import json
import platform
import sys
from pathlib import Path

import netCDF4
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0_common as C  # noqa: E402

TOOLS = ["tools/make_kelp_mesh.py", "tools/crop_glorys.py", "tools/make_piece.py", "tools/p0_provenance.py",
         "tools/p0_common.py"]


def slice_info(mesh: Path) -> dict:
    with C.open_nc(mesh) as d:
        y, x = np.asarray(d["y"][:]), np.asarray(d["x"][:])
        a = {k: d.getncattr(k) for k in d.ncattrs()}
    ys, xs, ny, nx = int(y[0]) - 1, int(x[0]) - 1, len(y), len(x)
    out = {"ys": ys, "ye": ys + ny - 1, "xs": xs, "xe": xs + nx - 1,
           "ys_1based": ys + 1, "ye_1based": ys + ny, "xs_1based": xs + 1, "xe_1based": xs + nx, "ny": ny, "nx": nx}
    if "crop_j0_0based" in a:
        out["j0"], out["i0"] = int(a["crop_j0_0based"]), int(a["crop_i0_0based"])
    return out


def main(argv=None):
    ap = C.base_parser(__doc__.splitlines()[0])
    args = ap.parse_args(argv)
    out, raw = args.out, args.raw
    prov_path, man_path = out / "PROVENANCE.json", out / "MANIFEST.sha256"
    C.refuse_existing(prov_path, man_path)
    mesh, piece = out / C.MESH_REL, out / C.PIECE_MESH_REL
    for p in (mesh, piece):
        if not p.exists():
            sys.exit(f"missing {p}")
    rd = C.readme_hashes(raw)
    mesh_hashes = C.verified_mesh_hashes(raw)
    names = ["PSY4V3R1_mesh_hgr.nc", "PSY4V3R1_mesh_zgr.nc", "T_2013-10.nc", "S_2013-10.nc", "U_2013-10.nc",
             "V_2013-10.nc", "W_2013-10.nc", "Fix_W.ipynb"]
    inputs = [{"path": str(raw / n), "name": n, "sha256": rd[n]} for n in names if n in rd]
    with C.open_nc(raw / "PSY4V3R1_mesh_zgr.nc") as z:
        zgr_dtypes = {n: str(v.dtype) for n, v in z.variables.items()}
    with C.open_nc(mesh) as d:
        a = {k: d.getncattr(k) for k in d.ncattrs()}
        gl, gp = np.asarray(d["glamt"][:]), np.asarray(d["gphit"][:])
    nl = int(a["crop_rule4_n_landed"])
    jj = np.atleast_1d(a["crop_rule4_j_1based"])[:nl]
    ii = np.atleast_1d(a["crop_rule4_i_1based"])[:nl]
    mm = np.atleast_1d(a["crop_rule4_mbathy_raw"])[:nl]
    s = slice_info(mesh)
    landed = []
    for j, i, m in zip(jj, ii, mm):
        jc, ic = int(j) - 1 - s["ys"], int(i) - 1 - s["xs"]
        landed.append({"j_1based": int(j), "i_1based": int(i), "j0": int(j) - 1, "i0": int(i) - 1,
                       "mbathy_raw": int(m), "glamt": float(gl[jc, ic]), "gphit": float(gp[jc, ic])})
    obj = {
        "created_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "contract": C.CONTRACT, "crop_rule": C.CROP_RULE,
        "inputs": inputs,
        "mesh_inputs_verified_sha256": mesh_hashes,
        "tools": {"files": TOOLS, "make_kelp_mesh": "tools/make_kelp_mesh.py", "git_commit": C.git_commit(),
                  "mesh_file_tool_git_commit": a["tool_git_commit"]},
        "slices": {"peru": s, "piece": slice_info(piece),
                   "convention": "0-based inclusive global ORCA indices; *_1based are the Fortran indices of the files"},
        "windows": {"m31_records": [0, 30], "w10_records": [0, 10], "piece_records": [0, 2]},
        "raw_zgr_dtypes": zgr_dtypes,
        "env": {"python": platform.python_version(), "numpy": np.__version__, "netCDF4": netCDF4.__version__,
                "netcdf_c": netCDF4.__netcdf4libversion__, "hdf5": netCDF4.__hdf5libversion__,
                "platform": platform.platform()},
        "crop_rule4_landed": landed,
    }
    prov_path.write_text(json.dumps(obj, indent=1) + "\n")
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "MANIFEST.sha256")
    lines = [f"{C.sha256_file(p)}  {p.relative_to(out)}" for p in files]
    man_path.write_text("\n".join(lines) + "\n")
    print(f"wrote {prov_path}\nwrote {man_path} ({len(lines)} files)")


if __name__ == "__main__":
    main()
