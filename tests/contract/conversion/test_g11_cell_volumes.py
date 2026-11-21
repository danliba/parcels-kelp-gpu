"""G1.1 cell_volumes (tolerances.yaml P1.G1.1 cell_volumes; MERGE_SPEC v1.1 H6, v1.3 V1, v1.6 P1-P5).

Static quantities of convert_mesh on the derived mesh vs fixture static.npz: volume = area * e3t, area = e1t * e2t, e3t, e3u,
e3v, zw, e3b, nlev, face_levels_u/v, e2u, e1v. Exact (abs = rel = 0), gated on every point; the section-8 subsets are
reported separately. The raw zgr file is never opened (v1.6 P1).
"""
import builtins
import os

import numpy as np
import pytest

import p0lib
import p1lib
from p1lib import p1_mesh_file, p1_static  # noqa: F401  (fixtures)

ki = pytest.importorskip("parcels.kelp.interfaces")

THREE_D = ("e3t", "e3u", "e3v")
TWO_D = ("e2u", "e1v", "area", "e3b")
LEVELS = (("nlev", "nlev"), ("face_levels_u", "face_levels_U"), ("face_levels_v", "face_levels_V"))


def _subset_points_3d():
    out = {}
    for sub in p1lib.SUBSETS:
        out[sub] = p1lib.cell_points(sub)
    return out


@pytest.mark.parametrize("name", THREE_D + ("volume",))
def test_3d_static_vs_fixture(name, p1_static, record_property):
    """e3t, e3u, e3v (nemo_cgrid_thickness of the compact partial levels, P2) and volume = area * e3t (P4), every
    (k, j, i); the subsets are reported; a volume has no NaN / inf; partial-bottom cells at k = nlev-1 and nlev included."""
    converted_mesh = p1lib.get_mesh()
    ref = p1_static[name]
    a = ki.cell_volumes(converted_mesh) if name == "volume" else getattr(converted_mesh, name)
    assert a.dtype == np.float64 and a.shape == ref.shape
    p1lib.check_no_nonfinite(a, f"fork {name}")
    kk = np.arange(p1lib.K)[:, None, None]
    lev = {"e3t": p1_static["nlev"], "volume": p1_static["nlev"], "e3u": p1_static["face_levels_U"],
           "e3v": p1_static["face_levels_V"]}[name]
    p1lib.report_wet_land_split(record_property, name, a, ref, kk < lev[None])
    p1lib.report_subsets(record_property, name, a, ref, _subset_points_3d())
    p1lib.exact(a, ref, name, record_property)


def test_volume_is_one_product_area_times_e3t(p1_static, record_property):
    """P4: volume = area * e3t (one float64 product) and area = e1t * e2t (one product); the fork's own fields."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    p1lib.exact(m.area, m.e1t * m.e2t, "area_is_e1t_times_e2t", record_property)
    p1lib.exact(ki.cell_volumes(m), m.area[None] * m.e3t, "volume_is_area_times_e3t", record_property)
    assert (ki.cell_volumes(m) > 0).all(), "volumes are positive everywhere (land cells keep the reference thickness)"


@pytest.mark.parametrize("name", TWO_D)
def test_2d_static_vs_fixture(name, p1_static, record_property):
    """e2u, e1v, area, e3b (ny, nx) vs fixture (e2u / e1v are the model's own face widths, P3)."""
    converted_mesh = p1lib.get_mesh()
    ref = p1_static[name]
    a = getattr(converted_mesh, name)
    assert a.dtype == np.float64 and a.shape == ref.shape
    p1lib.check_no_nonfinite(a, f"fork {name}")
    p1lib.report_wet_land_split(record_property, name, a, ref, p1_static["nlev"] > 0)
    p1lib.exact(a, ref, name, record_property)


def test_widths_and_areas_come_from_the_derived_mesh(p1_mesh_file, record_property):
    """e1t, e2t, e2u, e1v are float64 copies of the derived mesh file (no recomputation)."""
    converted_mesh = p1lib.get_mesh()
    for nm in ("e1t", "e2t", "e2u", "e1v"):
        p1lib.exact(getattr(converted_mesh, nm), p1_mesh_file[nm], f"mesh_copy.{nm}", record_property)


@pytest.mark.parametrize("name,key", LEVELS)
def test_levels_vs_fixture(name, key, p1_static, record_property):
    """P5, H6: nlev (0 on land, on R and on the frame), face levels (derived mbathy incl. the frame) == fixture, int32."""
    converted_mesh = p1lib.get_mesh()
    a = getattr(converted_mesh, name)
    ref = p1_static[key]
    assert a.dtype == np.int32 and a.shape == ref.shape
    p1lib.exact(a, ref, name, record_property)


def test_levels_semantics(p1_mesh_file, record_property):
    """P5 / H6 from the derived mesh file, without the fixture: nlev = derived mbathy at element cells, 0 on the frame;
    face_levels_u[:, :-1] = min(lev(i), lev(i+1)) with the frame's own level, last column 0 (wall), face_levels_v[-1, :]
    = nlev[-1, :] (open north faces)."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    mb = p1_mesh_file["mbathy"]
    assert np.array_equal(m.nlev[1:, 1:], mb[1:, 1:])
    assert (m.nlev[0, :] == 0).all() and (m.nlev[:, 0] == 0).all()
    fu = np.empty_like(mb)
    fu[:, :-1] = np.minimum(mb[:, :-1], mb[:, 1:])
    fu[:, -1] = mb[:, -1]
    fv = np.empty_like(mb)
    fv[:-1, :] = np.minimum(mb[:-1, :], mb[1:, :])
    fv[-1, :] = mb[-1, :]
    assert np.array_equal(m.face_levels_u[:, :-1], fu[:, :-1]), "face_levels_u != min of neighbouring derived levels"
    assert np.array_equal(m.face_levels_v[:-1, :], fv[:-1, :]), "face_levels_v != min of neighbouring derived levels"
    assert (m.face_levels_u[:, -1] == 0).all(), "east wall: face_levels_u[:, -1] must be 0 (H6)"
    assert np.array_equal(m.face_levels_v[-1, :], mb[-1, :]), "north faces of the last row take the cell's own level"
    # rule-4 cells R: wet in the raw mask, land in the derived one -> nlev 0 although mbathy_raw > 0
    R = p0lib.Crop("peru").R
    assert len(R) > 0
    assert (m.nlev[R, -1] == 0).all()
    record_property("n_rule4_cells", int(len(R)))


def test_zw_reference_interfaces(p1_static, p1_mesh_file, record_property):
    """V1: zw = r_[0, cumsum(e3t_1d)] (K+1,), zw[0] == 0, not gdepw_1d; equals the fixture bit for bit."""
    converted_mesh = p1lib.get_mesh()
    zw = converted_mesh.zw
    assert zw.dtype == np.float64 and zw.shape == (p1lib.K + 1,) and zw[0] == 0.0
    p1lib.exact(zw, p1_static["zw"], "zw_vs_fixture", record_property)
    p1lib.exact(zw, np.r_[0.0, np.cumsum(p1_mesh_file["e3t_1d"])], "zw_vs_cumsum_e3t_1d", record_property)
    d = np.abs(zw[:p1lib.K] - p1_mesh_file["gdepw_1d"])
    record_property("max_abs_zw_minus_gdepw_1d", float(d.max()))
    assert d.max() > 0.0, "zw must not be gdepw_1d (they differ by up to ~1 m, D-007)"


def test_partial_bottom_cells(p1_static, p1_mesh_file, record_property):
    """P2, P4: e3b = e3t_0[nlev-1] at wet columns (partial cell of the derived mesh); at the partial_bottom columns
    (section 8) volume[nlev-1] < area * (zw[nlev] - zw[nlev-1]); the counts are reported (shallower partial columns,
    deeper stretched mbathy = 49 columns, D-016)."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    mb = m.nlev.astype(np.int64)
    wet = mb > 0
    jj, ii = np.nonzero(wet)
    e3b_mesh = p1_mesh_file["e3t_0"][mb[wet] - 1, jj, ii]
    assert np.array_equal(m.e3b[wet], e3b_mesh), "e3b != e3t_0[nlev-1] of the derived mesh at wet columns"
    vol = ki.cell_volumes(m)
    dzw = np.diff(m.zw)
    pb = p1lib.partial_bottom_columns(p1_mesh_file) & wet
    pj, pi = np.nonzero(pb)
    assert len(pj) > 0
    vb = vol[mb[pb] - 1, pj, pi]
    assert (vb < m.area[pb] * dzw[mb[pb] - 1]).all(), "partial-bottom volume not smaller than the full cell"
    deeper = wet & (m.e3b > np.where(wet, dzw[np.maximum(mb - 1, 0)], 0.0))
    record_property("n_partial_bottom_columns", int(len(pj)))
    record_property("n_stretched_deeper_columns", int(deeper.sum()))


def test_raw_zgr_is_never_opened(monkeypatch, tmp_path, record_property):
    """v1.6 P1: the conversion reads only the derived mesh file. convert_mesh and cell_volumes run with every Python-level
    opener recorded (builtins.open, os.open, netCDF4.Dataset, xarray.open_dataset, h5py / h5netcdf where installed) and with
    HOME and ORCHESTRA_RAW pointing at an empty directory (no path is derived from them); no recorded path is the raw
    zgr (or hgr) file, and the result is still the fixture's (so the derived mesh was read)."""
    p1lib.need_fixtures()
    import importlib
    import sys
    opened = []

    def wrap(fn, argi=0):
        def w(*a, **k):
            if len(a) > argi:
                opened.append(str(a[argi]))
            elif k:
                opened.append(str(next(iter(k.values()))))
            return fn(*a, **k)
        return w

    empty = str(tmp_path)
    monkeypatch.setenv("HOME", empty)
    monkeypatch.setenv("ORCHESTRA_RAW", empty)
    patched = [(builtins, "open"), (os, "open")]
    for modname, attr in (("netCDF4", "Dataset"), ("xarray", "open_dataset"), ("xarray", "open_mfdataset"),
                          ("h5py", "File"), ("h5netcdf", "File"), ("scipy.io", "netcdf_file")):
        try:
            patched.append((importlib.import_module(modname), attr))
        except ImportError:
            pass
    originals = {(id(o), a): getattr(o, a) for o, a in patched}
    for o, a in patched:
        monkeypatch.setattr(o, a, wrap(originals[(id(o), a)]))
    # names bound by `from netCDF4 import Dataset` inside the implementation modules
    for modname, mod in list(sys.modules.items()):
        if modname.startswith("parcels.kelp") or modname.startswith("parcels.gpu"):
            for attr, val in list(vars(mod).items()):
                for (oid, a), orig in originals.items():
                    if val is orig and attr != "__builtins__":
                        monkeypatch.setattr(mod, attr, wrap(orig))
    mesh = ki.convert_mesh(p1lib.PERU_MESH)
    vol = ki.cell_volumes(mesh)
    raw = {str(p0lib.RAW_ZGR), str(p0lib.RAW_HGR)}
    bad = [p for p in opened if any(p == r or p.endswith("PSY4V3R1_mesh_zgr.nc") or p.endswith("PSY4V3R1_mesh_hgr.nc")
                                    for r in raw)]
    assert not bad, f"raw mesh file opened: {bad}"
    record_property("n_open_calls_recorded", len(opened))
    p1lib.exact(vol, p1lib.static()["volume"], "volume_with_raw_unreachable", record_property)
