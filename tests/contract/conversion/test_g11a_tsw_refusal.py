"""P2a G1.1a tsw_wet_point_refusal (tolerances.yaml P2a.G1.1a tsw_wet_point_refusal; MERGE_SPEC v1.7 L2 / L3 / L5, v1.26 R6).
Boolean: every case must hold (the identity case is bit-identical).

parcels.kelp.run.interfaces.read_tsw on W10 record 0 of the crop's grid_T (votemper, vosaline) and grid_W (vovecrtz) and scratch
copies: (1) the unedited records are accepted; dtype as stored (float32); NaN exactly at the decoded land points (count of NaN ==
count of fill values of the raw record), finite at every derived wet point; the rule-4 points E_T return their finite raw values;
(2) one planted marker per case, fill value and NaN separately: votemper and vosaline at a wet T point (k < nlev at an element
cell: one interior, one coast, one partial-bottom k = nlev - 1), vovecrtz at a wet interface (k = 0 and k = nlev - 1) ->
ValueError naming the variable, the record and (k, j, i); the same marker at k = nlev (land / floor) is accepted; (3) planted
1e31 (non-fill) and +inf at a land point -> ValueError; (4) packing (L5): votemper CF-packed to int16, float32 with scale_factor
2.0, float32 with add_offset 1.0 -> ValueError containing "packed", the variable and the dtype or attribute; scale_factor 1.0 with
add_offset 0.0 accepted and bit-identical to the unedited result (also for vosaline, vovecrtz).
Scratch copies (record 0 only) are removed after each test; the data under ~/data are never written.
"""
import functools

import numpy as np
import pytest

import p1lib
import p2lib
from p2lib import scratch_dir  # noqa: F401  (fixture)
import parcels.kelp.run.interfaces as ri

FILL = np.float32(p1lib.NC_FILL)
VAR_GRID = {"votemper": "T", "vosaline": "T", "vovecrtz": "W"}
TS = ("votemper", "vosaline")


def _path(var):
    return p2lib.W10[VAR_GRID[var]]


@functools.cache
def _geometry():
    """(mesh, nlev, picks): the test points. T / S: (k, j, i) interior (k = 2, 8 neighbours wet, nlev >= 5), coast (k = 0, a
    4-neighbour with nlev == 0, nlev >= 3), partial bottom (k = nlev - 1); W: interface k = 0 and k = nlev - 1 at the
    interior column; floor (k = nlev) at the interior column; a pure land column point (nlev == 0)."""
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    nlev = mesh.nlev.astype(np.int64)
    ny, nx = nlev.shape
    wet = nlev > 0
    inner = np.zeros_like(wet)
    inner[1:-1, 1:-1] = (wet[1:-1, 1:-1] & wet[:-2, 1:-1] & wet[2:, 1:-1] & wet[1:-1, :-2] & wet[1:-1, 2:]
                         & wet[:-2, :-2] & wet[:-2, 2:] & wet[2:, :-2] & wet[2:, 2:])
    cand = np.argwhere(inner & (nlev >= 5))
    assert len(cand) > 0, "no interior wet column"
    ji = cand[len(cand) // 2]
    coastal = np.zeros_like(wet)
    coastal[1:-1, 1:-1] = wet[1:-1, 1:-1] & (nlev[1:-1, 1:-1] >= 3) & ~(wet[:-2, 1:-1] & wet[2:, 1:-1] & wet[1:-1, :-2] & wet[1:-1, 2:])
    coastal[:, -2:] = False
    coastal[:, :5] = coastal[:5, :] = coastal[-5:, :] = False         # a land coast, not the frame
    cc = np.argwhere(coastal)
    assert len(cc) > 0, "no coastal wet column"
    cj = cc[len(cc) // 2]
    pb = p1lib.partial_bottom_columns(p1lib.mesh_file()) & wet
    pb[0, :] = pb[:, 0] = False
    pc = np.argwhere(pb)
    assert len(pc) > 0, "no partial-bottom column"
    pj = pc[len(pc) // 2]
    land = np.argwhere(~wet)
    lj = land[len(land) // 2]
    jj, ii = int(ji[0]), int(ji[1])
    picks = {
        "interior": (2, jj, ii),
        "coast": (0, int(cj[0]), int(cj[1])),
        "partial_bottom": (int(nlev[pj[0], pj[1]]) - 1, int(pj[0]), int(pj[1])),
        "w_top": (0, jj, ii),
        "w_bottom": (int(nlev[jj, ii]) - 1, jj, ii),
        "floor": (int(nlev[jj, ii]), jj, ii),
        "land_column": (3, int(lj[0]), int(lj[1])),
    }
    return mesh, nlev, picks


def _planted(scratch_dir, var, k, j, i, value, name="planted.nc"):
    path = scratch_dir / name

    def edit(a):
        a = a.copy()
        a[0, k, j, i] = value
        return a

    p2lib.scratch_copy(_path(var), path, 0, {var: {"data": edit}})
    return path


@pytest.mark.parametrize("var", ["votemper", "vosaline", "vovecrtz"])
def test_unedited_record_is_accepted_nan_at_land_finite_at_wet(var, record_property):
    mesh, nlev, _ = _geometry()
    out = ri.read_tsw(_path(var), var, 0, mesh)
    raw, fv = p1lib.raw_record(VAR_GRID[var], var, 0)
    assert out.dtype == np.float32 and raw.dtype == np.float32 and out.shape == raw.shape == (p1lib.K, *nlev.shape)
    land_raw = raw == FILL
    assert int(np.isnan(out).sum()) == int(land_raw.sum()), "NaN count != count of fill values of the raw record"
    assert np.array_equal(np.isnan(out), land_raw), "NaN exactly at the decoded land points"
    assert np.array_equal(out[~land_raw], raw[~land_raw]), "values are returned as stored (never cast, never rescaled)"
    wet = np.arange(p1lib.K)[:, None, None] < nlev[None]
    assert np.isfinite(out[wet]).all(), "a derived wet point is not finite"
    record_property("n_land_fill", int(land_raw.sum()))


@pytest.mark.parametrize("var", ["votemper", "vosaline", "vovecrtz"])
def test_rule4_points_return_their_finite_raw_values(var):
    mesh, nlev, _ = _geometry()
    E = p1lib.crop().E_points()["T"]
    assert len(E) > 0
    k, j, i = E.T
    assert (nlev[j, i] == 0).all(), "E_T points must be derived land"
    out = ri.read_tsw(_path(var), var, 0, mesh)
    raw, _ = p1lib.raw_record(VAR_GRID[var], var, 0)
    fin = np.isfinite(raw[k, j, i]) & (raw[k, j, i] != FILL)
    assert fin.any()
    assert np.array_equal(out[k, j, i][fin], raw[k, j, i][fin]), "E_T points must keep their finite raw values"
    assert np.isfinite(out[k, j, i][fin]).all()


MARKERS = {"fill": FILL, "nan": np.float32(np.nan)}


@pytest.mark.parametrize("marker", list(MARKERS))
@pytest.mark.parametrize("where", ["interior", "coast", "partial_bottom"])
@pytest.mark.parametrize("var", ["votemper", "vosaline"])
def test_marker_at_a_wet_t_point_is_refused(var, where, marker, scratch_dir):
    mesh, nlev, picks = _geometry()
    k, j, i = picks[where]
    assert k < nlev[j, i]
    path = _planted(scratch_dir, var, k, j, i, MARKERS[marker])
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, var, 0, mesh)
    msg = str(ei.value)
    assert var in msg, msg
    for tok in (k, j, i):
        assert str(tok) in msg, f"message must name (k, j, i) = {(k, j, i)}: {msg!r}"


@pytest.mark.parametrize("marker", list(MARKERS))
@pytest.mark.parametrize("where", ["w_top", "w_bottom"])
def test_marker_at_a_wet_w_interface_is_refused(where, marker, scratch_dir):
    mesh, nlev, picks = _geometry()
    k, j, i = picks[where]
    assert k < nlev[j, i]
    path = _planted(scratch_dir, "vovecrtz", k, j, i, MARKERS[marker])
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, "vovecrtz", 0, mesh)
    msg = str(ei.value)
    assert "vovecrtz" in msg, msg
    for tok in (k, j, i):
        assert str(tok) in msg, f"message must name (k, j, i) = {(k, j, i)}: {msg!r}"


@pytest.mark.parametrize("marker", list(MARKERS))
@pytest.mark.parametrize("var", ["votemper", "vosaline", "vovecrtz"])
def test_the_same_marker_at_k_equal_nlev_is_accepted(var, marker, scratch_dir):
    mesh, nlev, picks = _geometry()
    k, j, i = picks["floor"]
    assert k == nlev[j, i]
    ref = ri.read_tsw(_path(var), var, 0, mesh)
    path = _planted(scratch_dir, var, k, j, i, MARKERS[marker])
    out = ri.read_tsw(path, var, 0, mesh)
    assert np.isnan(out[k, j, i]), "a marker at the floor level decodes to NaN (land)"
    assert np.array_equal(out, ref, equal_nan=True), "accepting a marker at k = nlev must not change any other value"


@pytest.mark.parametrize("value", [np.float32(1e31), np.float32(np.inf)], ids=["1e31", "inf"])
@pytest.mark.parametrize("where", ["floor", "land_column"])
@pytest.mark.parametrize("var", ["votemper", "vovecrtz"])
def test_non_fill_land_garbage_is_refused_by_decode_land(var, where, value, scratch_dir):
    mesh, nlev, picks = _geometry()
    k, j, i = picks[where]
    assert k >= nlev[j, i]
    path = _planted(scratch_dir, var, k, j, i, value)
    with pytest.raises(ValueError):
        ri.read_tsw(path, var, 0, mesh)


PACK = {
    "int16-packed": ({"dtype": np.int16, "attrs": {"scale_factor": np.float32(0.001), "add_offset": np.float32(0.1)}},
                     ("int16", "scale_factor", "add_offset")),
    "scale-2": ({"attrs": {"scale_factor": np.float32(2.0)}}, ("scale_factor",)),
    "offset-1": ({"attrs": {"add_offset": np.float32(1.0)}}, ("add_offset",)),
}


@pytest.mark.parametrize("case", list(PACK))
@pytest.mark.parametrize("var", ["votemper", "vosaline", "vovecrtz"])
def test_packed_files_are_refused(var, case, scratch_dir):
    mesh, _, _ = _geometry()
    edits, names = PACK[case]
    path = scratch_dir / "packed.nc"
    p2lib.scratch_copy(_path(var), path, 0, {var: edits})
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, var, 0, mesh)
    msg = str(ei.value)
    assert "packed" in msg and var in msg, msg
    assert any(n in msg for n in names), f"message must name the dtype or attribute {names}: {msg!r}"


@pytest.mark.parametrize("var", ["votemper", "vosaline", "vovecrtz"])
def test_identity_scale_and_offset_are_accepted_bit_identical(var, scratch_dir):
    mesh, _, _ = _geometry()
    ref = ri.read_tsw(_path(var), var, 0, mesh)
    path = scratch_dir / "identity.nc"
    p2lib.scratch_copy(_path(var), path, 0,
                       {var: {"attrs": {"scale_factor": np.float32(1.0), "add_offset": np.float32(0.0)}}})
    out = ri.read_tsw(path, var, 0, mesh)
    assert out.dtype == ref.dtype and np.array_equal(out, ref, equal_nan=True)
    assert np.array_equal(out.view(np.int32), ref.view(np.int32)), "not bit-identical to the unedited result"
