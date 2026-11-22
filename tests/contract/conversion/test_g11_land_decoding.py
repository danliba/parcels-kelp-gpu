"""G1.1 land_decoding (tolerances.yaml P1.G1.1 land_decoding; MERGE_SPEC v1.7 L1-L3, audit I1-1). Boolean cases and exact counts.

decode_land on synthetic arrays (fill, NaN, finite, 1e31, inf) per kind; on raw T / S / W record 0 of the crop the count of fill values ==
count of raw-land points (k >= mbathy_raw) and no fill in U / V; fork u, v == 0.0 at E_U / E_V; a planted land marker at a derived
wet face raises (U / V; T / W have no Phase 1 entry point that checks wet points, see the report).
"""
import numpy as np
import pytest

import p0lib
import p1lib
from p1lib import p1_mesh_file, p1_static  # noqa: F401  (fixtures)

ki = pytest.importorskip("parcels.kelp.interfaces")
FILL = np.float32(p1lib.NC_FILL)


def test_nc_fill_constant():
    assert ki.NC_FILL_FLOAT32 == 9.969209968386869e36 and np.float32(ki.NC_FILL_FLOAT32) == FILL
    ki.decode_land(np.zeros(1, np.float32), "T", None)        # the stub raises NotImplementedError


@pytest.mark.parametrize("kind", ["T", "S", "W"])
def test_decode_synthetic_tracer_kinds(kind):
    """L2: [fill, NaN, 1.0, -3.5, 0.0] -> [NaN, NaN, 1.0, -3.5, 0.0], float32 preserved; with the _FillValue attribute
    absent (None) the NetCDF default fill is used; an explicit fill_value is used instead of the default."""
    x = np.array([FILL, np.nan, 1.0, -3.5, 0.0], np.float32)
    want = np.array([np.nan, np.nan, 1.0, -3.5, 0.0], np.float32)
    for fv in (float(FILL), None):
        y = ki.decode_land(x.copy(), kind, fv)
        assert y.dtype == np.float32 and y.shape == x.shape
        assert np.array_equal(y, want, equal_nan=True), f"{kind} fill_value={fv}: {y}"
    # float64 input keeps its dtype
    y = ki.decode_land(x.astype(np.float64), kind, float(FILL))
    assert y.dtype == np.float64
    # an explicit _FillValue other than the default: that value is land; the NetCDF default is then a non-fill > 1e30
    z = np.array([-32768.0, 2.0, np.nan], np.float32)
    y = ki.decode_land(z, kind, -32768.0)
    assert np.array_equal(y, np.array([np.nan, 2.0, np.nan], np.float32), equal_nan=True)
    with pytest.raises(ValueError):
        ki.decode_land(np.array([FILL, 1.0], np.float32), kind, -32768.0)


@pytest.mark.parametrize("kind", ["U", "V"])
def test_decode_synthetic_velocity_kinds(kind):
    """L1: NaN stays NaN, finite stays, 0.0 stays; a value equal to the NetCDF fill is an error (ValueError)."""
    x = np.array([np.nan, 1.5, -0.25, 0.0], np.float32)
    for fv in (None, float(FILL)):
        y = ki.decode_land(x.copy(), kind, fv)
        assert y.dtype == np.float32
        assert np.array_equal(y, x, equal_nan=True)
    with pytest.raises(ValueError):
        ki.decode_land(np.array([1.0, FILL], np.float32), kind, None)
    with pytest.raises(ValueError):
        ki.decode_land(np.array([1.0, FILL], np.float32), kind, float(FILL))


@pytest.mark.parametrize("kind", ["T", "S", "U", "V", "W"])
@pytest.mark.parametrize("bad", [np.inf, -np.inf, 1e31, -1e31, 5e36], ids=["inf", "-inf", "1e31", "-1e31", "5e36"])
def test_decode_refuses_inf_and_huge_non_fill(kind, bad):
    """L3: any inf, any |value| > 1e30 that is not the fill raises ValueError, for every kind."""
    x = np.array([1.0, bad, 2.0], np.float64).astype(np.float32)
    with pytest.raises(ValueError):
        ki.decode_land(x, kind, float(FILL) if kind in "TSW" else None)


@pytest.mark.parametrize("var,grid,kind", [("votemper", "T", "T"), ("vosaline", "T", "S"), ("vovecrtz", "W", "W")])
def test_raw_record0_fill_count_equals_raw_land_points(var, grid, kind, record_property):
    """Raw T, S, W record 0 of the crop: decode_land marks exactly the raw-land points (k >= mbathy_raw) NaN (count and
    position), no NaN before decoding, and the fill is the variable's _FillValue (audit I1-1)."""
    p1lib.need_fixtures()
    raw, fv = p1lib.raw_record(grid, var, 0)
    mbr = p0lib.Crop("peru").mv("mbathy_raw").astype(np.int64)
    land = np.arange(p1lib.K)[:, None, None] >= mbr[None]
    n_fill = int((raw == np.float32(fv if fv is not None else p1lib.NC_FILL)).sum())
    assert n_fill == int(land.sum()) and not np.isnan(raw).any()
    dec = ki.decode_land(raw, kind, fv)
    assert dec.dtype == raw.dtype
    assert int(np.isnan(dec).sum()) == int(land.sum())
    assert np.array_equal(np.isnan(dec), land)
    assert np.array_equal(dec[~land], raw[~land])
    record_property(f"{var}.n_fill", n_fill)
    record_property(f"{var}.n_raw_land", int(land.sum()))


@pytest.mark.parametrize("var,grid,kind", [("vozocrtx", "U", "U"), ("vomecrty", "V", "V")])
def test_raw_record0_has_no_fill_in_u_v(var, grid, kind, record_property):
    """L1: U, V mark land as NaN; no 9.96921e36 anywhere in record 0; decode_land leaves them unchanged."""
    p1lib.need_fixtures()
    raw, fv = p1lib.raw_record(grid, var, 0)
    assert int((raw == FILL).sum()) == 0
    assert int(np.isnan(raw).sum()) > 0
    dec = ki.decode_land(raw, kind, fv)
    assert np.array_equal(dec, raw, equal_nan=True)
    record_property(f"{var}.n_nan", int(np.isnan(raw).sum()))


def test_fork_velocities_zero_at_raw_nan_and_rule4_faces(record_property):
    """L1: at a raw-NaN face the fork's u (v) == 0.0; at an E_U (E_V) point (wet raw face, land in the derived mask) the
    fork's u (v) == 0.0 while the raw value is finite (non-vacuity)."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    u, v = ki.face_velocities(p1lib.W10["U"], p1lib.W10["V"], 0, converted_mesh)
    crop = p0lib.Crop("peru")
    E = crop.E_points()
    for w, arr, var, grid in (("U", u, "vozocrtx", "U"), ("V", v, "vomecrty", "V")):
        raw, _ = p1lib.raw_record(grid, var, 0)
        assert (arr[np.isnan(raw)] == 0.0).all()
        k, j, i = E[w].T
        assert len(k) > 0
        finite = np.isfinite(raw[k, j, i])
        assert finite.all(), f"E_{w} points are wet in the raw mask; raw velocities must be finite"
        assert (arr[k, j, i] == 0.0).all(), f"E_{w}: fork velocity not 0.0 at faces that are land in the derived mask"
        record_property(f"E_{w}.n", int(len(k)))
        record_property(f"E_{w}.n_nonzero_raw", int((raw[k, j, i] != 0).sum()))
    assert not np.isnan(u).any() and not np.isnan(v).any()


@pytest.mark.parametrize("var,plant", [("vozocrtx", np.nan), ("vozocrtx", 1e31), ("vozocrtx", p1lib.NC_FILL),
                                       ("vozocrtx", np.inf), ("vomecrty", np.nan), ("vomecrty", 1e31)],
                         ids=["U-nan", "U-1e31", "U-fill", "U-inf", "V-nan", "V-1e31"])
def test_planted_land_marker_at_wet_face_raises(var, plant, tmp_path, record_property):
    """L3: a land marker (NaN, the fill, 1e31, inf) planted at a derived wet INTERIOR face of a scratch copy of the crop file
    raises ValueError naming the variable and (k, j, i); the unedited scratch copy passes and equals the fixture (control).
    Resolved (D-046; MERGE_SPEC v1.7 L3 amended; I1-1): the real W10 V files hold raw NaN at 42 north-edge faces V[k, ny-1, i] that
    H6 gives the cell's own face level (k < face level), and KELP / the fixture turn them into 0.0; L3 therefore has ONE exception,
    the open north edge of V (raw NaN only, count north_edge_nan_to_zero, see test_north_edge_nan_to_zero_count_recorded below).
    The planted cases here use interior faces, and the control requires that the real record does NOT raise. The other face
    classes (U last row, V first row, U frame column) keep the refusal: tests/contract/conversion/test_g11a_north_edge_v_only.py."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    grid = "U" if var == "vozocrtx" else "V"
    mesh = converted_mesh
    fl = mesh.face_levels_u if grid == "U" else mesh.face_levels_v
    raw0, _ = p1lib.raw_record(grid, var, 0)
    cand = np.argwhere((fl > 3) & np.isfinite(raw0[:4]).all(axis=0))
    ji = cand[len(cand) // 2]
    k, j, i = 2, int(ji[0]), int(ji[1])
    assert k < fl[j, i] and np.isfinite(raw0[k, j, i])
    src = p1lib.W10[grid]
    other = p1lib.W10["V" if grid == "U" else "U"]
    control = tmp_path / "control.nc"
    planted = tmp_path / "planted.nc"
    p1lib.copy_forcing_records(src, control, [0, 10])

    def edit(name, data):
        if name == var:
            data = data.copy()
            data[1, k, j, i] = plant                 # scratch record 1 = W10 record 10
        return data

    p1lib.copy_forcing_records(src, planted, [0, 10], edit=edit)
    files = (control, other) if grid == "U" else (other, control)
    ok = ki.face_velocities(*files, 1, mesh)
    r = p1lib.rec(10)
    assert np.array_equal(ok[0 if grid == "U" else 1], r["u" if grid == "U" else "v"]), "control copy differs from fixture"
    files = (planted, other) if grid == "U" else (other, planted)
    with pytest.raises(ValueError) as ei:
        ki.face_velocities(*files, 1, mesh)
    msg = str(ei.value)
    assert var in msg, f"message must name the variable: {msg!r}"
    for tok in (k, j, i):
        assert str(tok) in msg, f"message must name (k, j, i) = {(k, j, i)}: {msg!r}"
    record_property("planted_at_kji", [k, j, i])


def _north_edge_nan_points(record, fl_v):
    """(k, i) of the raw NaN at V[k, ny-1, i] with k < face_levels_v[ny-1, i] in raw record `record` (MERGE_SPEC v1.7 L3)."""
    raw, _ = p1lib.raw_record("V", "vomecrty", record)
    k = np.arange(p1lib.K)[:, None]
    return np.argwhere(np.isnan(raw[:, -1, :]) & (k < fl_v[-1, :][None, :])), raw


@pytest.mark.parametrize("record", [0, 10])
def test_north_edge_nan_to_zero_count_recorded(record, record_property):
    """L3 (amended, D-046): the count north_edge_nan_to_zero of raw NaN at V[k, ny-1, i], k < face_levels_v[ny-1, i], is computed
    here from the raw record and the face levels and recorded (informative, NOT gated: the value is not asserted). The
    unedited record does not raise, and the fork v is 0.0 there (== fixture)."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    pts, raw = _north_edge_nan_points(record, converted_mesh.face_levels_v)
    record_property("north_edge_nan_to_zero", int(len(pts)))
    record_property("north_edge_nan_columns", int(len(np.unique(pts[:, 1]))) if len(pts) else 0)
    u, v = ki.face_velocities(p1lib.W10["U"], p1lib.W10["V"], record, converted_mesh)   # must not raise
    if len(pts):
        assert (v[pts[:, 0], -1, pts[:, 1]] == 0.0).all(), "fork v at north-edge raw NaN faces must be 0.0"
        assert np.array_equal(v[pts[:, 0], -1, pts[:, 1]], p1lib.rec(record)["v"][pts[:, 0], -1, pts[:, 1]])
    assert not np.isnan(v).any()


@pytest.mark.parametrize("plant", [p1lib.NC_FILL, 1e31, np.inf, -np.inf], ids=["fill", "1e31", "inf", "-inf"])
def test_planted_marker_at_north_edge_face_still_raises(plant, tmp_path, record_property):
    """L3 (amended): at V[k, ny-1, i] with k < face level only a raw NaN is decoded to 0.0; the fill, |value| > 1e30 and
    +-inf planted there in a scratch copy (record 10 as scratch record 1) raise ValueError naming vomecrty and (k, j, i)."""
    mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    raw0, _ = p1lib.raw_record("V", "vomecrty", 0)
    fl = mesh.face_levels_v[-1, :]
    cand = np.argwhere(np.isfinite(raw0[2, -1, :]) & (fl > 3))
    assert len(cand) > 0
    i = int(cand[len(cand) // 2][0])
    k, j = 2, raw0.shape[1] - 1
    assert k < fl[i]
    planted = tmp_path / "planted_north.nc"

    def edit(name, data):
        if name == "vomecrty":
            data = data.copy()
            data[1, k, j, i] = plant
        return data

    p1lib.copy_forcing_records(p1lib.W10["V"], planted, [0, 10], edit=edit)
    with pytest.raises(ValueError) as ei:
        ki.face_velocities(p1lib.W10["U"], planted, 1, mesh)
    msg = str(ei.value)
    assert "vomecrty" in msg, msg
    for tok in (k, j, i):
        assert str(tok) in msg, f"message must name (k, j, i) = {(k, j, i)}: {msg!r}"
    record_property("planted_at_kji", [k, j, i])
