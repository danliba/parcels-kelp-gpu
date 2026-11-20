"""Shared helpers of the Phase 0 derived-data tools (MERGE_SPEC "Derived mesh for KELP (Phase 0)", sections 3-7).

Used by make_kelp_mesh.py, crop_glorys.py, make_piece.py and p0_provenance.py. numpy + netCDF4 only.
Conventions: global ORCA indices are 0-based in code and 1-based in files (x, y coordinates, orca_*_1based).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import netCDF4
import numpy as np

CONTRACT = "MERGE_SPEC contract v0 (Phase 0)"
CROP_RULE = "D-005 (amended 2026-11-20, east edge option a)"
GLOBAL_SHAPE = (3059, 4322)
KRNG = 50
FORCING_NREC = {"m31": 31, "w10": 11, "piece": 3}
TOOLS_DIR = Path(__file__).resolve().parent

MESH_REL = "mesh/PSY4V3R1_peru_mesh_mask.nc"
PIECE_MESH_REL = "piece/PSY4V3R1_piece_mesh_mask.nc"
STEMS = {"m31": ("forcing/m31", "PSY4V3R1_peru_1d_20131001_20131031"),
         "w10": ("forcing/w10", "PSY4V3R1_peru_1d_20131001_20131011"),
         "piece": ("piece", "PSY4V3R1_piece_1d_20131001_20131003")}
# grid -> list of (raw file name, variable)
RAW_FORCING = {"T": [("T_2013-10.nc", "votemper"), ("S_2013-10.nc", "vosaline")],
               "U": [("U_2013-10.nc", "vozocrtx")],
               "V": [("V_2013-10.nc", "vomecrty")],
               "W": [("W_2013-10.nc", "vovecrtz")]}


def forcing_rel(kind: str, grid: str) -> str:
    d, stem = STEMS[kind]
    return f"{d}/{stem}_grid_{grid}.nc"


# ------------------------------------------------------------------------------------------------------------ CLI
def base_parser(desc: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=desc)
    p.add_argument("--out", required=True, type=Path,
                   help="derived root directory (e.g. ~/data/derived/p0); existing files are never overwritten")
    p.add_argument("--raw", type=Path, default=Path(os.environ.get("ORCHESTRA_RAW", Path.home() / "data" / "raw")),
                   help="raw data directory (default ~/data/raw)")
    return p


def refuse_existing(*paths: Path) -> None:
    for p in paths:
        if Path(p).exists():
            sys.exit(f"refusing to overwrite existing file: {p}")


class AtomicPath:
    """Context manager: yields '<path>.part'; renames to path on success, removes the part file on failure."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.part = self.path.with_name(self.path.name + ".part")

    def __enter__(self) -> Path:
        refuse_existing(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.part.exists():
            self.part.unlink()
        return self.part

    def __exit__(self, et, ev, tb):
        if et is None:
            os.replace(self.part, self.path)
        elif self.part.exists():
            self.part.unlink()
        return False


# --------------------------------------------------------------------------------------------------- hashes, git
def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def readme_hashes(raw: Path) -> dict:
    out = {}
    for line in (raw / "README.md").read_text().splitlines():
        m = re.match(r"\|\s*(\S+\.(?:nc|ipynb))\s*\|.*\|\s*([0-9a-f]{64})\s*\|\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def verified_mesh_hashes(raw: Path) -> dict:
    """sha256 of the raw hgr and zgr files, computed and required to equal ~/data/raw/README.md."""
    rd = readme_hashes(raw)
    out = {}
    for name in ("PSY4V3R1_mesh_hgr.nc", "PSY4V3R1_mesh_zgr.nc"):
        h = sha256_file(raw / name)
        if h != rd.get(name):
            sys.exit(f"{name}: sha256 {h} != README.md {rd.get(name)}")
        out[name] = h
    return out


def git_commit() -> str:
    try:
        top = subprocess.run(["git", "rev-parse", "HEAD"], cwd=TOOLS_DIR, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--", str(TOOLS_DIR)], cwd=TOOLS_DIR,
                               capture_output=True, text=True, check=True).stdout.strip()
        return top.stdout.strip() + ("-dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


# ------------------------------------------------------------------------------------------------ netCDF helpers
def open_nc(path: Path, mode="r"):
    d = netCDF4.Dataset(str(path), mode)
    if mode == "r":
        d.set_auto_maskandscale(False)
    return d


def raw_forcing_origin(raw: Path) -> tuple[int, int, int, int]:
    """0-based global (y0, x0) of the raw forcing files' first row/column and the box size (ny, nx)."""
    with open_nc(raw / "T_2013-10.nc") as d:
        return int(d["y"][0]) - 1, int(d["x"][0]) - 1, len(d["y"]), len(d["x"])


def hgr_window(raw: Path, var: str, ys: int, ye: int, xs: int, xe: int) -> np.ndarray:
    with open_nc(raw / "PSY4V3R1_mesh_hgr.nc") as d:
        return np.asarray(d[var][0, ys:ye + 1, xs:xe + 1])


def zgr_window(raw: Path, var: str, ys: int, ye: int, xs: int, xe: int) -> np.ndarray:
    with open_nc(raw / "PSY4V3R1_mesh_zgr.nc") as d:
        return np.asarray(d[var][0, ys:ye + 1, xs:xe + 1])


# ------------------------------------------------------------------------------------------------- crop slice
def compute_slice(raw: Path) -> dict:
    """MERGE_SPEC section 3 rules 1-4 computed from the raw hgr (nothing hard-coded except the rule constants).
    Returns 0-based inclusive ys, ye, xs, xe and j0, i0."""
    y0, x0, ny_box, nx_box = raw_forcing_origin(raw)
    ymax, xmax = y0 + ny_box - 1, x0 + nx_box - 1
    ys = y0                                           # rule 1
    xe = xmax                                         # rule 4
    gp = hgr_window(raw, "gphit", y0, ymax, x0, xe)   # rule 2: rows over the box columns (== the slice's columns)
    j0 = y0 + int(np.nonzero(gp.max(axis=1) <= 0.0)[0][-1])
    ye = j0 + 12
    if ye > ymax:
        sys.exit(f"rule 2: ye = {ye} exceeds the last forcing row {ymax}")
    gl = hgr_window(raw, "glamt", ys, ye, x0, xe)     # rule 3: columns over the slice's rows
    i0 = x0 + int(np.nonzero(gl.min(axis=0) >= -100.0)[0][0])
    xs = i0 - 13
    if xs < x0:
        sys.exit(f"rule 3: xs = {xs} is west of the forcing box ({x0})")
    # rule 2 must agree when evaluated over the slice's own columns
    gp2 = hgr_window(raw, "gphit", ys, ymax, xs, xe)
    j0b = ys + int(np.nonzero(gp2.max(axis=1) <= 0.0)[0][-1])
    if j0b != j0:
        sys.exit(f"rule 2 inconsistent: j0 = {j0} over the box columns, {j0b} over the slice columns")
    return {"ys": ys, "ye": ye, "xs": xs, "xe": xe, "j0": j0, "i0": i0, "ny": ye - ys + 1, "nx": xe - xs + 1}


def provenance_attrs(sl: dict, hashes: dict, tool: str) -> dict:
    """Global attributes shared by the mesh and forcing files (MERGE_SPEC sections 4 and 6)."""
    return {"contract": CONTRACT, "crop_rule": CROP_RULE,
            "orca_j0_1based": np.int32(sl["ys"] + 1), "orca_i0_1based": np.int32(sl["xs"] + 1),
            "orca_global_shape": np.array(GLOBAL_SHAPE, dtype=np.int32),
            "source_hgr_sha256": hashes["PSY4V3R1_mesh_hgr.nc"], "source_zgr_sha256": hashes["PSY4V3R1_mesh_zgr.nc"],
            "tool": tool, "tool_git_commit": git_commit()}


def set_attrs(ds, attrs: dict) -> None:
    for k, v in attrs.items():
        ds.setncattr(k, v)


# ------------------------------------------------------------------------------------------------ forcing copy
def copy_forcing(srcs: list, dst: Path, recs: slice, jsl: slice, isl: slice, attrs: dict) -> None:
    """Write one grid file: coordinates from the first source, every (path, varname) of srcs as a data variable.
    Names, dtypes, attributes (except the HDF5-internal _ChunkSizes) kept; records `recs`, rows `jsl`, columns `isl`
    of the source files. Reads one record at a time."""
    first = srcs[0][0]
    with open_nc(first) as s0, netCDF4.Dataset(str(dst), "w", format="NETCDF4") as o:
        nrec = len(range(*recs.indices(len(s0["time_counter"]))))
        ny = len(range(*jsl.indices(len(s0["y"]))))
        nx = len(range(*isl.indices(len(s0["x"]))))
        data_names = [v for _, v in srcs]
        # dimensions of the first data variable
        v0 = s0[data_names[0]]
        zdim = v0.dimensions[1]
        o.createDimension("time_counter", None if s0.dimensions["time_counter"].isunlimited() else nrec)
        o.createDimension(zdim, len(s0.dimensions[zdim]))
        o.createDimension("y", ny)
        o.createDimension("x", nx)
        # coordinate variables
        for name in (zdim, "x", "y", "time_counter", "nav_lon", "nav_lat"):
            sv = s0[name]
            kw = {"fill_value": sv.getncattr("_FillValue")} if "_FillValue" in sv.ncattrs() else {}
            ov = o.createVariable(name, sv.dtype, sv.dimensions, **kw)
            for a in sv.ncattrs():
                if a not in ("_FillValue", "_ChunkSizes"):
                    ov.setncattr(a, sv.getncattr(a))
            if name == "x":
                ov[:] = np.asarray(sv[isl])
            elif name == "y":
                ov[:] = np.asarray(sv[jsl])
            elif name == "time_counter":
                ov[:] = np.asarray(sv[recs])
            elif name == "nav_lon" or name == "nav_lat":
                ov[:] = np.asarray(sv[jsl, isl])
            else:
                ov[:] = np.asarray(sv[:])
        # data variables
        outv = []
        with contextlib.ExitStack() as stack:
            for path, name in srcs:
                s = stack.enter_context(open_nc(path))
                sv = s[name]
                assert sv.dimensions == v0.dimensions, (path, sv.dimensions)
                kw = {"fill_value": sv.getncattr("_FillValue")} if "_FillValue" in sv.ncattrs() else {}
                ov = o.createVariable(name, sv.dtype, sv.dimensions, **kw)
                for a in sv.ncattrs():
                    if a not in ("_FillValue", "_ChunkSizes"):
                        ov.setncattr(a, sv.getncattr(a))
                outv.append((ov, sv))
            r_idx = list(range(*recs.indices(len(s0["time_counter"]))))
            for n, r in enumerate(r_idx):
                for ov, sv in outv:
                    ov[n] = np.asarray(sv[r, :, jsl, isl])
        set_attrs(o, attrs)
