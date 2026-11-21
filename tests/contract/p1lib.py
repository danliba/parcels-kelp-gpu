"""Shared helpers of the Phase 1 contract suites (conversion, wfield). Owner: test-engineer (P1-T3).

Fixtures are READ from ~/data/golden/p1 (override: ORCHESTRA_GOLDEN, the same variable as p0lib and verify_manifests);
tests never regenerate them. KELP values come from the fixtures only; this module never imports kelp.
Tests import the interfaces under test (parcels.kelp.interfaces, parcels.gpu.interfaces) themselves.
"""
from __future__ import annotations

import functools
import json

import numpy as np
import pytest

import p0lib
from p0lib import GOLDEN_ROOT, nc, require

GOLDEN_P1 = GOLDEN_ROOT / "p1"
KELP_DIR = GOLDEN_P1 / "kelp_reader"
FIXW_DIR = GOLDEN_P1 / "fixw"
FIXW_FILE = FIXW_DIR / "fixw_20131001_peru.nc"
RECORDS = (0, 10)
K = 50
NC_FILL = 9.969209968386869e36
LAYOUT_LABEL = "no fold; unjoined raster edges (open where wet): S, N, E, W"
SUBSETS = ("edges", "coast", "partial_bottom", "interior", "rule4")

PERU_MESH = p0lib.MESH_PATHS["peru"]
PIECE_MESH = p0lib.MESH_PATHS["piece"]
W10 = p0lib.forcing_paths("w10")
PIECE_FORCING = p0lib.forcing_paths("piece")


def need_fixtures(*names):
    paths = [KELP_DIR / "static.npz"] + [KELP_DIR / f"rec{r:03d}.npz" for r in RECORDS] + [FIXW_FILE, PERU_MESH,
                                                                                         *W10.values()]
    require(*paths, what="Phase 1 fixture / derived data (oracle-keeper P1-T2, data-clerk P0-T5)")


# ------------------------------------------------------------------------------------------------- fixture loaders
@functools.cache
def static() -> dict:
    """static.npz as a dict of arrays; `info` parsed."""
    require(KELP_DIR / "static.npz", what="golden p1 kelp_reader fixture")
    with np.load(KELP_DIR / "static.npz", allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["info"] = json.loads(str(d["info"]))
    return d


@functools.cache
def rec(r: int) -> dict:
    require(KELP_DIR / f"rec{r:03d}.npz", what="golden p1 kelp_reader fixture")
    with np.load(KELP_DIR / f"rec{r:03d}.npz", allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["info"] = str(d["info"])
    return d


@functools.cache
def mesh_file() -> dict:
    """Derived Peru mesh arrays used by the tests (read with netCDF4, no fork)."""
    require(PERU_MESH, what="derived mesh (data-clerk P0-T5)")
    out = {}
    with nc(PERU_MESH) as d:
        for v in ("glamf", "gphif", "glamt", "gphit", "e1t", "e2t", "e2u", "e1v", "mbathy", "mbathy_raw", "e3t_ps",
                  "e3t_1d", "gdepw_1d", "e3t_0", "e3u_0", "e3v_0"):
            out[v] = np.asarray(d[v][...])
        out["attrs"] = {k: d.getncattr(k) for k in d.ncattrs()}
    out["mbathy"] = out["mbathy"].astype(np.int32)
    out["mbathy_raw"] = out["mbathy_raw"].astype(np.int32)
    return out


@functools.cache
def crop():
    return p0lib.Crop("peru")


@functools.cache
def fixw_golden() -> dict:
    require(FIXW_FILE, what="golden p1 fixw fixture")
    out = {}
    with nc(FIXW_FILE) as d:
        for v in ("W_fixed", "W_merc", "W_eta", "deta_dt", "H_bottom", "depthw", "mbathy_raw"):
            out[v] = np.asarray(d[v][...])
    return out


def raw_w_record0():
    """Raw W (vovecrtz) record 0 of the Peru W10 crop file as stored (float32, land = the NetCDF fill), the variable's
    _FillValue attribute (or None) -> (array (50, ny, nx), fill_value)."""
    require(W10["W"], what="derived forcing (data-clerk P0-T5)")
    with nc(W10["W"]) as d:
        v = d["vovecrtz"]
        fv = float(v.getncattr("_FillValue")) if "_FillValue" in v.ncattrs() else None
        return np.asarray(v[0]), fv


def raw_record(grid: str, var: str, r: int):
    """Raw record r (as stored, no masking) of a W10 forcing variable and its _FillValue (or None)."""
    require(W10[grid], what="derived forcing (data-clerk P0-T5)")
    with nc(W10[grid]) as d:
        v = d[var]
        fv = float(v.getncattr("_FillValue")) if "_FillValue" in v.ncattrs() else None
        return np.asarray(v[r]), fv


# ------------------------------------------------------------------------------------------------- subsets (section 8)
@functools.cache
def samples() -> dict:
    """p0lib.sample_points(Peru crop) (records {0, 10} where the subset has records), subsets of MERGE_SPEC section 8."""
    return p0lib.sample_points(crop())


def subset_points(name: str):
    """(rec, k, j, i) of a subset of MERGE_SPEC section 8; every k < 50."""
    return samples()[name]


def report_subsets(record_property, what: str, a, b, pts_by_subset: dict):
    """Report count / max |a-b| / median / p95 per subset into the results 'extra'. pts: {subset: (k, j, i)} index
    arrays into a and b (same shape). Never gates."""
    for name, (kk, jj, ii) in pts_by_subset.items():
        if len(kk) == 0:
            record_property(f"{what}.{name}.n", 0)
            continue
        x, y = np.asarray(a)[kk, jj, ii].astype(np.float64), np.asarray(b)[kk, jj, ii].astype(np.float64)
        bad = ~((x == y) | (np.isnan(x) & np.isnan(y)))
        s = p0lib.stats(np.abs(x - y))
        record_property(f"{what}.{name}.n", int(len(kk)))
        record_property(f"{what}.{name}.n_fail", int(bad.sum()))
        record_property(f"{what}.{name}.max", s["max"])
        record_property(f"{what}.{name}.median", s["median"])
        record_property(f"{what}.{name}.p95", s["p95"])


def face_points(subset: str, record: int):
    """For the sampled points of `subset` at `record`: the (k, j, i) of the four faces U(j, i), V(j, i), U(j, i-1) if
    i >= 1, V(j-1, i) if j >= 1 (tolerances face_fluxes 'sample') -> {'U': (k, j, i), 'V': (k, j, i)} (duplicates kept)."""
    r, k, j, i = subset_points(subset)
    m = r == record
    k, j, i = k[m], j[m], i[m]
    mi, mj = i >= 1, j >= 1
    u = (np.concatenate([k, k[mi]]), np.concatenate([j, j[mi]]), np.concatenate([i, i[mi] - 1]))
    v = (np.concatenate([k, k[mj]]), np.concatenate([j, j[mj] - 1]), np.concatenate([i, i[mj]]))
    return {"U": u, "V": v}


def cell_points(subset: str):
    """Unique (k, j, i) of the sampled points of a subset over all records (static quantities)."""
    r, k, j, i = subset_points(subset)
    kk = np.unique(np.stack([k, j, i], 1), axis=0)
    return kk[:, 0], kk[:, 1], kk[:, 2]


def partial_bottom_columns(mesh: dict):
    """Boolean (ny, nx): MERGE_SPEC section 8 partial_bottom columns (wet columns with e3t_ps < e3t_1d[mbathy-1] *
    (1 - 1e-4)), from the derived mesh file."""
    mb = mesh["mbathy"].astype(np.int64)
    return (mb > 0) & (mesh["e3t_ps"] < mesh["e3t_1d"][np.maximum(mb - 1, 0)] * (1 - 1e-4))


def exact(a, b, what, record_property):
    """Bitwise equality of two float arrays (NaN == NaN), with n_compared / n_fail recorded (p0lib.assert_exact)."""
    p0lib.assert_exact(np.asarray(a), np.asarray(b), what, record_property)


def check_no_nonfinite(a, what):
    a = np.asarray(a)
    bad = ~np.isfinite(a)
    assert not bad.any(), f"{what}: {int(bad.sum())} NaN/inf values, first at {np.argwhere(bad)[:3].tolist()}"


# ------------------------------------------------------------------------------------------------- scratch writers
def copy_forcing_records(src, dst, records, edit=None):
    """Write a scratch copy of the NetCDF file `src` to `dst` that keeps only the given records of the unlimited / time
    dimension `time_counter` (all other variables whole, attributes copied). edit(name, array) may return a modified
    array for a variable (called with the sliced data). Used for planted-value cases; the golden is never written."""
    import netCDF4
    with netCDF4.Dataset(str(src)) as s, netCDF4.Dataset(str(dst), "w", format="NETCDF4") as d:
        s.set_auto_maskandscale(False)
        d.set_auto_maskandscale(False)
        for a in s.ncattrs():
            d.setncattr(a, s.getncattr(a))
        for name, dim in s.dimensions.items():
            d.createDimension(name, len(records) if name == "time_counter" else len(dim))
        for name, v in s.variables.items():
            fv = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else None
            o = d.createVariable(name, v.dtype, v.dimensions, fill_value=fv)
            for a in v.ncattrs():
                if a != "_FillValue":
                    o.setncattr(a, v.getncattr(a))
            if v.dimensions and v.dimensions[0] == "time_counter":
                data = np.asarray(v[list(records)])
            else:
                data = np.asarray(v[...])
                if "time_counter" in v.dimensions:
                    data = np.take(data, records, axis=v.dimensions.index("time_counter"))
            if edit is not None:
                data = edit(name, data)
            o[...] = data


def sgrid_dataset_from_arrays(mesh_path, u, v, times):
    """nemo_to_sgrid (stock Parcels) dataset from coded U / V arrays (nt, 50, ny, nx) float32 on the mesh file's grid.
    depthw = gdepw_1d (the W file's coordinate; stock convert needs it for the vertical dimension)."""
    import xarray as xr
    import parcels.convert as convert
    m = xr.open_dataset(mesh_path)
    coords = xr.Dataset({"glamf": m.glamf, "gphif": m.gphif}, coords={"depthw": ("depthw", m.gdepw_1d.values)})
    tc = {"time_counter": ("time_counter", np.asarray(times, dtype="datetime64[ns]"))}
    uda = xr.DataArray(u, dims=("time_counter", "deptht", "y", "x"), name="vozocrtx", coords=tc)
    vda = xr.DataArray(v, dims=("time_counter", "deptht", "y", "x"), name="vomecrty", coords=tc)
    return convert.nemo_to_sgrid(fields=dict(U=uda, V=vda), coords=coords)


# ------------------------------------------------------------------------------------------------- session fixtures
@pytest.fixture(scope="session")
def p1_static():
    need_fixtures()
    return static()


@pytest.fixture(scope="session")
def p1_mesh_file():
    need_fixtures()
    return mesh_file()


@functools.cache
def get_mesh():
    """parcels.kelp.interfaces.convert_mesh of the derived Peru mesh, cached (a plain function, not a fixture, so that the
    NotImplementedError of a stub is a test FAILURE, not a fixture ERROR). Tests read it as `converted_mesh`."""
    need_fixtures()
    from parcels.kelp import interfaces as ki
    return ki.convert_mesh(PERU_MESH)


# ------------------------------------------------------------------------------------------------- wfield helpers
@functools.cache
def seam_inputs(record: int):
    """Inputs of the seam functions from the fixtures only (no fork code): dict zw, nlev, e3b, w_cont (K+1, ny, nx)."""
    s, r = static(), rec(record)
    return {"zw": s["zw"], "nlev": s["nlev"], "e3b": s["e3b"], "w_cont": r["w_cont"]}


def file_w_seam_input(record: int = 0):
    """The raw W file record as the seam sees it before the sign flip: float32 positive up, land NaN (decoded here by the
    fill value directly so this helper does not depend on the fork), shape (50, ny, nx)."""
    raw, fv = raw_record("W", "vovecrtz", record)
    fill = np.float32(fv if fv is not None else NC_FILL)
    out = raw.copy()
    out[(out == fill)] = np.nan
    return out


def flip_file_w(w_up: np.ndarray, nlev: np.ndarray) -> np.ndarray:
    """MERGE_SPEC v1.5 W3 by hand (for the surface_fix input): w = -float64(w_up) on interfaces 0..49 (NaN -> 0), w[50] = 0,
    0 at k >= nlev. -> (K+1, ny, nx) float64 positive down."""
    w = np.zeros((K + 1,) + w_up.shape[1:], np.float64)
    w[:K] = -np.nan_to_num(w_up.astype(np.float64), nan=0.0)
    w[np.arange(K + 1)[:, None, None] >= nlev[None]] = 0.0
    return w


def report_wet_land_split(record_property, what, a, b, wet):
    """Record n_fail separately at wet and at land / below-floor points (the contract gates every point; KELP's land values of
    e3b, e3u, e3v are not given by a formula in the contract, so the split shows where a failure sits)."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    bad = ~((a == b) | (np.isnan(a) & np.isnan(b)))
    record_property(f"{what}.n_fail_wet", int((bad & wet).sum()))
    record_property(f"{what}.n_fail_land_or_below_floor", int((bad & ~wet).sum()))
