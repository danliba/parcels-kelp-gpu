"""G1.1 index_mapping (tolerances.yaml P1.G1.1 index_mapping; MERGE_SPEC v1.1 H2-H7, v1.2). Exact (abs = rel = 0).

Fork lon/lat nodes vs the derived mesh glamf/gphif; the four corners of Parcels node-cell (j-1, i-1) vs fixture F0..F3
of element (j, i); elem_ji; kelp_elem_to_sgrid_cell round trip; the synthetic coded-field test of v1.2;
face_velocities_from_sgrid == face_velocities; dtypes; the stock CGrid_Velocity pin (which U/V indices it reads).
Tests use the interfaces only (parcels.kelp.interfaces); KELP values come from the fixtures.
"""
import numpy as np
import pytest

import p0lib
import p1lib
from p1lib import p1_mesh_file, p1_static  # noqa: F401  (fixtures)

ki = pytest.importorskip("parcels.kelp.interfaces")


def test_nodes_equal_derived_mesh_glamf_gphif(p1_mesh_file, record_property):
    """H2: SGRID node (y, x) = F(j, i), identity, float64 copies of the derived mesh glamf / gphif (bit for bit)."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    for nm in ("glamf", "gphif"):
        a = getattr(m, nm)
        assert a.dtype == np.float64 and a.shape == p1_mesh_file[nm].shape
        p1lib.exact(a, p1_mesh_file[nm], f"nodes.{nm}", record_property)


def test_corners_of_node_cell_equal_fixture_F(p1_static, record_property):
    """H3: the 4 corners of Parcels node-cell (j-1, i-1) = SW, SE, NE, NW = fixture F0..F3 of element (j, i), for every
    wet element, bit for bit (lon and lat)."""
    converted_mesh = p1lib.get_mesh()
    s, m = p1_static, converted_mesh
    ej, ei = s["elem_ji"][:, 0], s["elem_ji"][:, 1]
    yi, xi = ki.kelp_elem_to_sgrid_cell(ej, ei)
    yi, xi = np.asarray(yi), np.asarray(xi)
    corners = {0: (yi, xi), 1: (yi, xi + 1), 2: (yi + 1, xi + 1), 3: (yi + 1, xi)}
    for q, (cy, cx) in corners.items():
        p1lib.exact(m.glamf[cy, cx], s[f"F{q}_lon"], f"corner.F{q}_lon", record_property)
        p1lib.exact(m.gphif[cy, cx], s[f"F{q}_lat"], f"corner.F{q}_lat", record_property)
    # 200 sampled elements: the NE corner (node (j, i)) is F2 (H2)
    rng = np.random.default_rng(p0lib.RNG_SEED)
    sel = rng.choice(len(ej), 200, replace=False)
    p1lib.exact(m.glamf[ej[sel], ei[sel]], s["F2_lon"][sel], "sampled200.F2_lon", record_property)
    p1lib.exact(m.gphif[ej[sel], ei[sel]], s["F2_lat"][sel], "sampled200.F2_lat", record_property)


def test_elem_ji_equals_fixture_and_round_trip(p1_static, record_property):
    """H3, H5, H7: elem_ji == fixture wet elem_ji (same np.nonzero order), int64, no frame element; the index mapping
    kelp_elem_to_sgrid_cell / sgrid_cell_to_kelp_elem is (j - 1, i - 1) / (yi + 1, xi + 1) and round-trips."""
    converted_mesh = p1lib.get_mesh()
    s, m = p1_static, converted_mesh
    assert m.elem_ji.dtype == np.int64 and m.elem_ji.shape == s["elem_ji"].shape
    assert np.array_equal(m.elem_ji, s["elem_ji"]), "elem_ji differs from the fixture (values or order)"
    assert int(s["n_wet"]) == len(m.elem_ji)
    ny, nx = s["shape"]
    ej, ei = m.elem_ji[:, 0], m.elem_ji[:, 1]
    assert ej.min() >= 1 and ei.min() >= 1 and ej.max() <= ny - 1 and ei.max() <= nx - 1
    yi, xi = ki.kelp_elem_to_sgrid_cell(ej, ei)
    yi, xi = np.asarray(yi), np.asarray(xi)
    assert yi.dtype == np.int64 and xi.dtype == np.int64
    assert np.array_equal(yi, ej - 1) and np.array_equal(xi, ei - 1)
    assert yi.min() >= 0 and xi.min() >= 0 and yi.max() <= ny - 2 and xi.max() <= nx - 2
    j2, i2 = ki.sgrid_cell_to_kelp_elem(yi, xi)
    assert np.array_equal(np.asarray(j2), ej) and np.array_equal(np.asarray(i2), ei)
    # every node-cell 0 <= yi <= ny-2, 0 <= xi <= nx-2 maps to an element index in 1..ny-1, 1..nx-1
    gy, gx = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
    jj, ii = ki.sgrid_cell_to_kelp_elem(gy.ravel(), gx.ravel())
    assert np.array_equal(np.asarray(jj), gy.ravel() + 1) and np.array_equal(np.asarray(ii), gx.ravel() + 1)
    # scalar input
    a, b = ki.kelp_elem_to_sgrid_cell(5, 7)
    assert (int(a), int(b)) == (4, 6)
    record_property("elem_ji.n", int(len(ej)))


def test_dtypes_and_shapes(p1_static):
    """H7: coordinates and metrics float64, level counts int32, elem_ji int64; shapes (ny, nx), (K, ny, nx), (K+1,)."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    ny, nx = (int(v) for v in p1_static["shape"])
    for nm in ("glamf", "gphif", "e1t", "e2t", "e2u", "e1v", "area", "e3b"):
        a = getattr(m, nm)
        assert a.dtype == np.float64 and a.shape == (ny, nx), nm
    for nm in ("e3t", "e3u", "e3v"):
        a = getattr(m, nm)
        assert a.dtype == np.float64 and a.shape == (p1lib.K, ny, nx), nm
    for nm in ("nlev", "face_levels_u", "face_levels_v"):
        a = getattr(m, nm)
        assert a.dtype == np.int32 and a.shape == (ny, nx), nm
    assert m.zw.dtype == np.float64 and m.zw.shape == (p1lib.K + 1,)
    assert m.elem_ji.dtype == np.int64


def test_sgrid_padding_and_T_between_F(p1_mesh_file, record_property):
    """H4: face_dimensions use LOW padding, sizes x_center == x == nx and y_center == y == ny; glamt[j, i] lies between
    glamf[j, i-1] and glamf[j, i] for 5 sampled cells with i >= 1 (the fork's nodes are used)."""
    converted_mesh = p1lib.get_mesh()
    m = converted_mesh
    ny, nx = m.glamf.shape
    u = np.zeros((1, p1lib.K, ny, nx), np.float32)
    ds = p1lib.sgrid_dataset_from_arrays(p1lib.PERU_MESH, u, u, ["2013-10-01T12"])
    assert ds.sizes["x_center"] == ds.sizes["x"] == nx and ds.sizes["y_center"] == ds.sizes["y"] == ny
    fd = ds["grid"].attrs["face_dimensions"]
    assert "x_center:x (padding:low)" in fd and "y_center:y (padding:low)" in fd
    rng = np.random.default_rng(p0lib.RNG_SEED)
    wet = np.argwhere(p1_mesh_file["mbathy"] > 0)
    wet = wet[wet[:, 1] >= 1]
    for j, i in wet[rng.choice(len(wet), 5, replace=False)]:
        lo, hi = sorted((m.glamf[j, i - 1], m.glamf[j, i]))
        assert lo <= p1_mesh_file["glamt"][j, i] <= hi, (int(j), int(i))
    record_property("sampled_cells", 5)


def _coded(ny, nx, nt=2):
    k, j, i = np.meshgrid(np.arange(p1lib.K), np.arange(ny), np.arange(nx), indexing="ij")
    code = (1e4 * k + 100 * j + i + 0.25).astype(np.float32)
    assert (code.astype(np.float64) == 1e4 * k + 100 * j + i + 0.25).all()        # exact in float32 on the piece
    return np.stack([code + np.float32(0.5 * t) for t in range(nt)]), code


def test_synthetic_coded_field_mapping(tmp_path, record_property):
    """v1.2 cell-level test: u = 1e4 k + 100 j + i + 0.25 on the piece goes through nemo_to_sgrid and
    face_velocities_from_sgrid; the result equals face_velocities from the files bit for bit, equals the code at every
    wet face, and for 50 sampled elements the west / east / south / north values are the codes of
    (j, i-1), (j, i), (j-1, i), (j, i)."""
    p1lib.require(p1lib.PIECE_MESH, *p1lib.PIECE_FORCING.values(), what="derived piece (data-clerk P0-T5)")
    mesh = ki.convert_mesh(p1lib.PIECE_MESH)
    ny, nx = mesh.glamf.shape
    cu, code = _coded(ny, nx)
    cv = cu.copy()
    times = ["2013-10-01T12", "2013-10-02T12"]
    # grid_U / grid_V files with the codes (same file layout as the piece forcing; one scratch copy per variable)
    ufile, vfile = tmp_path / "grid_U.nc", tmp_path / "grid_V.nc"
    for src, dst, var, arr in ((p1lib.PIECE_FORCING["U"], ufile, "vozocrtx", cu),
                               (p1lib.PIECE_FORCING["V"], vfile, "vomecrty", cv)):
        p1lib.copy_forcing_records(src, dst, [0, 1], edit=lambda n, d, var=var, arr=arr: arr if n == var else d)
    ds = p1lib.sgrid_dataset_from_arrays(p1lib.PIECE_MESH, cu, cv, times)
    for rec in (0, 1):
        u_f, v_f = ki.face_velocities(ufile, vfile, rec, mesh)
        u_s, v_s = ki.face_velocities_from_sgrid(ds, rec, mesh)
        for a, b, nm in ((u_f, u_s, "u"), (v_f, v_s, "v")):
            assert a.dtype == np.float64 and a.shape == (p1lib.K, ny, nx)
            p1lib.exact(a, b, f"from_sgrid_vs_files.{nm}.rec{rec}", record_property)
        want = cu[rec].astype(np.float64)
        kk = np.arange(p1lib.K)[:, None, None]
        wet_u = kk < mesh.face_levels_u[None]
        wet_v = kk < mesh.face_levels_v[None]
        assert wet_u.sum() > 0 and wet_v.sum() > 0
        assert np.array_equal(u_f[wet_u], want[wet_u]), "u at wet faces != code (wrong index mapping)"
        assert np.array_equal(v_f[wet_v], want[wet_v]), "v at wet faces != code (wrong index mapping)"
        assert (u_f[~wet_u] == 0.0).all() and (v_f[~wet_v] == 0.0).all()
    # 50 sampled elements: the four faces of element (j, i), read from the SGRID dataset and from the fork's arrays
    u_f, v_f = ki.face_velocities(ufile, vfile, 0, mesh)
    rng = np.random.default_rng(p0lib.RNG_SEED)
    ej, ei = mesh.elem_ji[:, 0], mesh.elem_ji[:, 1]
    ok = (ei >= 1) & (ej >= 1)
    cand = np.nonzero(ok)[0]
    n = 0
    for s in rng.permutation(cand):
        j, i = int(ej[s]), int(ei[s])
        lv = min(mesh.nlev[j, i], mesh.face_levels_u[j, i - 1], mesh.face_levels_u[j, i], mesh.face_levels_v[j - 1, i],
                 mesh.face_levels_v[j, i])
        if lv < 1:
            continue
        k = int(rng.integers(0, lv))
        c = lambda jj, ii: float(1e4 * k + 100 * jj + ii + 0.25)  # noqa: E731
        assert ds["U"].isel(time=0, depth_center=k, y_center=j, x=i - 1).item() == c(j, i - 1)   # stock layout
        assert ds["U"].isel(time=0, depth_center=k, y_center=j, x=i).item() == c(j, i)
        assert ds["V"].isel(time=0, depth_center=k, y=j - 1, x_center=i).item() == c(j - 1, i)
        assert ds["V"].isel(time=0, depth_center=k, y=j, x_center=i).item() == c(j, i)
        assert (u_f[k, j, i - 1], u_f[k, j, i], v_f[k, j - 1, i], v_f[k, j, i]) == (c(j, i - 1), c(j, i), c(j - 1, i),
                                                                                      c(j, i))
        n += 1
        if n == 50:
            break
    assert n == 50, "fewer than 50 wet piece elements with all four faces wet"
    record_property("sampled_elements", n)


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_from_sgrid_equals_from_files_real_data(rec, p1_static, record_property):
    """face_velocities_from_sgrid(nemo_to_sgrid(W10 U, V), rec) == face_velocities(files, rec) bit for bit on the full
    Peru raster (v1.2 table: U[y_center = j, x = i] -> u[j, i], V[y = j, x_center = i] -> v[j, i]) and == fixture u, v."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    import xarray as xr
    import parcels.convert as convert
    mesh = converted_mesh
    m = xr.open_dataset(p1lib.PERU_MESH)
    coords = xr.Dataset({"glamf": m.glamf, "gphif": m.gphif}, coords={"depthw": ("depthw", m.gdepw_1d.values)})
    U = xr.open_dataset(p1lib.W10["U"])["vozocrtx"]
    V = xr.open_dataset(p1lib.W10["V"])["vomecrty"]
    ds = convert.nemo_to_sgrid(fields=dict(U=U, V=V), coords=coords)
    u_s, v_s = ki.face_velocities_from_sgrid(ds, rec, mesh)
    u_f, v_f = ki.face_velocities(p1lib.W10["U"], p1lib.W10["V"], rec, mesh)
    p1lib.exact(u_s, u_f, f"real.from_sgrid_vs_files.u.rec{rec}", record_property)
    p1lib.exact(v_s, v_f, f"real.from_sgrid_vs_files.v.rec{rec}", record_property)
    r = p1lib.rec(rec)
    p1lib.exact(u_s, r["u"], f"real.u_vs_fixture.rec{rec}", record_property)
    p1lib.exact(v_s, r["v"], f"real.v_vs_fixture.rec{rec}", record_property)
    # sampled points of every section-8 subset, reported separately
    for sub in p1lib.SUBSETS:
        fp = p1lib.face_points(sub, rec)
        p1lib.report_subsets(record_property, f"u.{sub}.rec{rec}", u_s, r["u"], {sub: fp["U"]})
        p1lib.report_subsets(record_property, f"v.{sub}.rec{rec}", v_s, r["v"], {sub: fp["V"]})


def test_stock_cgrid_velocity_reads_expected_faces(record_property):
    """MERGE_SPEC v1.2 note (2): pin which faces stock Parcels' CGrid_Velocity reads for node-cell (yi, xi). Expected
    (SGRID LOW padding): U[yi+1, xi], U[yi+1, xi+1], V[yi, xi+1], V[yi+1, xi+1], i.e. the west / east / south / north
    faces of KELP element (yi+1, xi+1) = sgrid_cell_to_kelp_elem(yi, xi). A different result is a FINDING for the
    architect (this test then fails on purpose)."""
    p1lib.require(p1lib.PIECE_MESH, what="derived piece (data-clerk P0-T5)")
    import parcels.interpolators._xinterpolators as xin
    from parcels import FieldSet
    import xarray as xr
    with xr.open_dataset(p1lib.PIECE_MESH) as m:
        ny, nx = m.glamf.shape
        glamf, gphif = m.glamf.values, m.gphif.values
    cu, _ = _coded(ny, nx)
    ds = p1lib.sgrid_dataset_from_arrays(p1lib.PIECE_MESH, cu, cu, ["2013-10-01T12", "2013-10-02T12"])
    fs = FieldSet.from_sgrid_conventions(ds)
    seen = []
    orig = xin._gather_corners

    def spy(data, axis_dim, levels, npart):
        seen.append({k: [np.asarray(a).tolist() for a in v] for k, v in levels.items()})
        return orig(data, axis_dim, levels, npart)

    xin._gather_corners = spy
    try:
        for yi, xi in ((10, 12), (3, 4), (20, 25)):
            seen.clear()
            gp = {"X": {"index": np.array([xi]), "bcoord": np.array([0.3])},
                  "Y": {"index": np.array([yi]), "bcoord": np.array([0.6])},
                  "Z": {"index": np.array([4]), "bcoord": np.array([0.5])},
                  "T": {"index": np.array([0]), "bcoord": np.array([0.0])}}
            pp = {"x": np.array([float(glamf[yi, xi])]), "y": np.array([float(gphif[yi, xi])]),
                  "z": np.array([5.0]), "time": np.array([0.0])}
            xin.CGrid_Velocity().interp(pp, gp, fs.UV)
            assert len(seen) == 2, "CGrid_Velocity without W is expected to gather U then V"
            lu, lv = seen
            j, i = (int(np.asarray(a)) for a in ki.sgrid_cell_to_kelp_elem(yi, xi))
            assert (lu["Y"], lu["X"]) == ([[j]], [[i - 1], [i]]), f"U levels {lu} for node-cell {(yi, xi)}"
            assert (lv["Y"], lv["X"]) == ([[j - 1], [j]], [[i]]), f"V levels {lv} for node-cell {(yi, xi)}"
            assert (j, i) == (yi + 1, xi + 1)
    finally:
        xin._gather_corners = orig
    record_property("cells_pinned", 3)
