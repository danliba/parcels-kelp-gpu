"""P2a G1.1a north_edge_exception_v_only (tolerances.yaml P2a.G1.1a north_edge_exception_v_only; MERGE_SPEC v1.7 L3, audit I2-2).
Boolean and exact counts.

On scratch copies of W10 record 0 of the crop, one planted raw NaN per case at a face with k < face level (the test picks a face
with face level >= 1 in each class; a class without such a face fails the test as a finding): U[k, ny-1, i] (last row of U),
V[k, 0, i] (first row of V, frame faces), U[k, j, 0] (frame column) each raise ValueError naming the variable, the record and
(k, j, i), in face_velocities and face_velocities_from_sgrid; a planted NaN at V[k, ny-1, i] with k < face_levels_v[ny-1, i] at a
point that is finite in the unedited record gives v == 0.0 there and raises north_edge_nan_to_zero by exactly one (both
functions); every other value of u and v equals the unedited copy's. Precondition, exact: face_levels_u[:, nx-1] == 0 and
face_levels_v[:, nx-1] == 0 (last column, rule 4).
north_edge_nan_to_zero is a property of the raw record and the face levels (computed here, as in test_g11_land_decoding); the
unedited count is recorded.
"""
import numpy as np
import pytest

import p0lib
import p1lib
import p2lib
from p2lib import scratch_dir  # noqa: F401  (fixture)
from parcels.kelp import interfaces as ki

VARS = {"U": "vozocrtx", "V": "vomecrty"}


def _levels():
    mesh = p2lib.get_mesh()
    return mesh, mesh.face_levels_u, mesh.face_levels_v


def _pick(cands, what):
    assert len(cands) > 0, f"FINDING: no face with face level >= 1 and a finite raw value in the class {what}"
    return int(cands[len(cands) // 2])


def _planted_pair(scratch_dir, grid, k, j, i):
    """Scratch copies of both files (record 0 only), NaN planted at <grid>[k, j, i] -> (u path, v path)."""
    var = VARS[grid]
    other = "V" if grid == "U" else "U"

    def edit(a):
        a = a.copy()
        a[0, k, j, i] = np.nan
        return a

    p_edit, p_other = scratch_dir / f"{grid}_planted.nc", scratch_dir / f"{other}_plain.nc"
    p2lib.scratch_copy(p2lib.W10[grid], p_edit, 0, {var: {"data": edit}})
    p2lib.scratch_copy(p2lib.W10[other], p_other, 0)
    return (p_edit, p_other) if grid == "U" else (p_other, p_edit)


def _control_pair(scratch_dir):
    pu, pv = scratch_dir / "U_control.nc", scratch_dir / "V_control.nc"
    p2lib.scratch_copy(p2lib.W10["U"], pu, 0)
    p2lib.scratch_copy(p2lib.W10["V"], pv, 0)
    return pu, pv


def _calls(pu, pv, mesh):
    """Both functions on the same pair: [(name, callable)]."""
    ds = p2lib.sgrid_from_scratch(pu, pv, decode=False)
    return [("face_velocities", lambda: ki.face_velocities(pu, pv, 0, mesh)),
            ("face_velocities_from_sgrid", lambda: ki.face_velocities_from_sgrid(ds, 0, mesh))]


def test_last_column_has_no_wet_face():
    p2lib.need_p1()
    mesh, fu, fv = _levels()
    assert (fu[:, -1] == 0).all() and (fv[:, -1] == 0).all(), "face level of the last column must be 0 (rule 4)"


def _classes():
    mesh, fu, fv = _levels()
    ny, nx = fu.shape
    rawu, _ = p1lib.raw_record("U", "vozocrtx", 0)
    rawv, _ = p1lib.raw_record("V", "vomecrty", 0)
    return mesh, fu, fv, ny, nx, rawu, rawv


@pytest.mark.parametrize("cls", ["U_last_row", "V_first_row", "U_first_column"])
def test_nan_at_a_wet_face_outside_the_v_north_row_is_refused(cls, scratch_dir, record_property):
    p2lib.need_p1()
    mesh, fu, fv, ny, nx, rawu, rawv = _classes()
    if cls == "U_last_row":
        grid, k, j = "U", 0, ny - 1
        i = _pick([c for c in range(nx) if fu[j, c] >= 1 and np.isfinite(rawu[k, j, c])], cls)
    elif cls == "V_first_row":
        grid, k, j = "V", 0, 0
        i = _pick([c for c in range(nx) if fv[j, c] >= 1 and np.isfinite(rawv[k, j, c])], cls)
    else:
        grid, k, i = "U", 0, 0
        j = _pick([r for r in range(ny) if fu[r, i] >= 1 and np.isfinite(rawu[k, r, i])], cls)
    var = VARS[grid]
    pu, pv = _planted_pair(scratch_dir, grid, k, j, i)
    for name, call in _calls(pu, pv, mesh):
        with pytest.raises(ValueError) as ei:
            call()
        msg = str(ei.value)
        assert var in msg, f"{name}: message must name {var}: {msg!r}"
        for tok in (k, j, i):
            assert str(tok) in msg, f"{name}: message must name (k, j, i) = {(k, j, i)}: {msg!r}"
    record_property("planted_at_kji", [k, j, i])


def test_nan_at_the_open_north_edge_of_v_becomes_zero_and_changes_nothing_else(scratch_dir, record_property):
    p2lib.need_p1()
    mesh, fu, fv, ny, nx, rawu, rawv = _classes()
    j, k = ny - 1, 0
    i = _pick([c for c in range(nx) if fv[j, c] >= 1 and np.isfinite(rawv[k, j, c]) and rawv[k, j, c] != 0.0], "V_north_row")
    cu, cv = _control_pair(scratch_dir)
    (scratch_dir / "p").mkdir()
    pu, pv = _planted_pair(scratch_dir / "p", "V", k, j, i)

    def north_count(path):
        raw = p0lib.read_var(path, "vomecrty", 0)
        return int((np.isnan(raw[:, ny - 1, :]) & (np.arange(p1lib.K)[:, None] < fv[ny - 1, :][None, :])).sum())

    n0, n1 = north_count(cv), north_count(pv)
    assert n1 - n0 == 1, f"the planted NaN must raise north_edge_nan_to_zero by exactly one ({n0} -> {n1})"
    record_property("north_edge_nan_to_zero_unedited", n0)
    record_property("north_edge_nan_to_zero_planted", n1)
    for (name, call_c), (_, call_p) in zip(_calls(cu, cv, mesh), _calls(pu, pv, mesh)):
        u0, v0 = call_c()
        u1, v1 = call_p()                                     # must not raise
        assert v0[k, j, i] != 0.0
        assert v1[k, j, i] == 0.0, f"{name}: v at the planted open-edge face must be 0.0"
        keep = np.ones(v0.shape, bool)
        keep[k, j, i] = False
        assert np.array_equal(v1[keep], v0[keep]), f"{name}: another v value changed"
        assert np.array_equal(u1, u0), f"{name}: u changed"
        assert not np.isnan(v1).any()


def test_the_two_functions_agree_on_the_planted_north_edge_case(scratch_dir):
    p2lib.need_p1()
    mesh, fu, fv, ny, nx, rawu, rawv = _classes()
    j, k = ny - 1, 0
    i = _pick([c for c in range(nx) if fv[j, c] >= 1 and np.isfinite(rawv[k, j, c])], "V_north_row")
    pu, pv = _planted_pair(scratch_dir, "V", k, j, i)
    (ua, va), (ub, vb) = [c() for _, c in _calls(pu, pv, mesh)]
    assert np.array_equal(p2lib.bits(ua), p2lib.bits(ub)) and np.array_equal(p2lib.bits(va), p2lib.bits(vb))
