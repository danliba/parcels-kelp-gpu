"""P2a G1.1a packed_forcing_refusal (tolerances.yaml P2a.G1.1a packed_forcing_refusal; MERGE_SPEC v1.7 L5, audit I6-1).
Boolean: every case must hold. Refusal before any value is used.

(1) decode_land(values, kind, fill_value) with values of dtype int16, uint16, int32 and float16, for each kind T, S, U, V, W,
raises ValueError whose message contains "packed" and the dtype name; float32 and float64 values are accepted and keep their
dtype. (2) face_velocities on scratch copies of one W10 grid_U / grid_V record, edited per case: (a) vozocrtx (or vomecrty)
CF-packed to int16 with scale_factor and add_offset; (b) float32 with scale_factor = 2.0; (c) float32 with add_offset = 1.0;
(d) int16 without scale attributes: ValueError containing "packed", the variable name and the dtype or attribute name; (e) float32
with scale_factor = 1.0 and add_offset = 0.0 accepted, u, v equal the unedited copy's bitwise. (3) face_velocities_from_sgrid on
nemo_to_sgrid of the copy (a), opened once with decoding on (attributes in .encoding) and once with mask_and_scale=False
(attributes in .attrs): both raise ValueError as in (2).
Scratch copies are written under pytest's scratch_dir and removed after each test; the data under ~/data are never written.
"""
import numpy as np
import pytest

import p1lib
import p2lib
from p2lib import scratch_dir  # noqa: F401  (fixture)
from parcels.kelp import interfaces as ki

KINDS = ("T", "S", "U", "V", "W")
BAD_DTYPES = (np.int16, np.uint16, np.int32, np.float16)
VARS = {"U": "vozocrtx", "V": "vomecrty"}

PACKED_A = {"dtype": np.int16, "attrs": {"scale_factor": np.float32(0.001), "add_offset": np.float32(0.1)}}
CASES = {
    "a-int16-packed": (PACKED_A, ("int16", "scale_factor", "add_offset")),
    "b-scale-2": ({"attrs": {"scale_factor": np.float32(2.0)}}, ("scale_factor",)),
    "c-offset-1": ({"attrs": {"add_offset": np.float32(1.0)}}, ("add_offset",)),
    "d-int16-plain": ({"dtype": np.int16}, ("int16",)),
}


@pytest.mark.parametrize("kind", KINDS)
def test_decode_land_packed_policy(kind):
    """(1) float32 / float64 values are accepted and keep their dtype (the control, P1 behaviour); int16, uint16, int32 and
    float16 raise ValueError containing "packed" and the dtype name."""
    for dtype in (np.float32, np.float64):
        values = np.array([[0.5, 1.0], [-2.0, 3.25]], dtype)
        out = ki.decode_land(values, kind, None)
        assert out.dtype == np.dtype(dtype) and np.array_equal(out, values)
    for dtype in BAD_DTYPES:
        values = np.arange(12).reshape(3, 4).astype(dtype)
        with pytest.raises(ValueError) as ei:
            ki.decode_land(values, kind, None)
        msg = str(ei.value)
        assert "packed" in msg and np.dtype(dtype).name in msg, f"{np.dtype(dtype).name}: message must contain 'packed' and the dtype name: {msg!r}"


def _pair(scratch_dir, grid, edits):
    """(grid_u path, grid_v path) of scratch copies (record 0 only); the edited variable's file carries `edits`."""
    var = VARS[grid]
    other = "V" if grid == "U" else "U"
    p_edit, p_other = scratch_dir / f"{grid}_edit.nc", scratch_dir / f"{other}_plain.nc"
    p2lib.scratch_copy(p2lib.W10[grid], p_edit, 0, {var: edits})
    p2lib.scratch_copy(p2lib.W10[other], p_other, 0)
    return (p_edit, p_other) if grid == "U" else (p_other, p_edit)


@pytest.mark.parametrize("grid", ["U", "V"])
@pytest.mark.parametrize("case", list(CASES))
def test_face_velocities_refuses_packed_files(grid, case, scratch_dir):
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    edits, names = CASES[case]
    pu, pv = _pair(scratch_dir, grid, edits)
    with pytest.raises(ValueError) as ei:
        ki.face_velocities(pu, pv, 0, mesh)
    msg = str(ei.value)
    assert "packed" in msg, msg
    assert VARS[grid] in msg, f"message must name the variable {VARS[grid]}: {msg!r}"
    assert any(n in msg for n in names), f"message must name the dtype or attribute ({names}): {msg!r}"


@pytest.mark.parametrize("grid", ["U", "V"])
def test_scale_offset_policy_identity_accepted_other_refused(grid, scratch_dir):
    """(e) float32 with scale_factor = 1.0 and add_offset = 0.0 is accepted and u, v equal the unedited copy's bitwise (and the
    fixture's); the same file with scale_factor = 2.0 is refused (the control that the refusal is about the value)."""
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    ident = {"attrs": {"scale_factor": np.float32(1.0), "add_offset": np.float32(0.0)}}
    cu, cv = _pair(scratch_dir, grid, {})
    (scratch_dir / "ident").mkdir()
    eu, ev = _pair(scratch_dir / "ident", grid, ident)
    u0, v0 = ki.face_velocities(cu, cv, 0, mesh)
    u1, v1 = ki.face_velocities(eu, ev, 0, mesh)
    assert np.array_equal(p2lib.bits(u0), p2lib.bits(u1)) and np.array_equal(p2lib.bits(v0), p2lib.bits(v1))
    r0 = p1lib.rec(0)
    assert np.array_equal(u0, r0["u"]) and np.array_equal(v0, r0["v"]), "the control copy differs from the fixture"
    (scratch_dir / "scaled").mkdir()
    su, sv = _pair(scratch_dir / "scaled", grid, {"attrs": {"scale_factor": np.float32(2.0)}})
    with pytest.raises(ValueError):
        ki.face_velocities(su, sv, 0, mesh)


@pytest.mark.parametrize("decode", [True, False], ids=["decoding-on-encoding", "mask_and_scale-off-attrs"])
@pytest.mark.parametrize("grid", ["U", "V"])
def test_face_velocities_from_sgrid_refuses_the_same_packed_input(grid, decode, scratch_dir):
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    pu, pv = _pair(scratch_dir, grid, PACKED_A)
    ds = p2lib.sgrid_from_scratch(pu, pv, decode=decode)
    packed = ds["U" if grid == "U" else "V"]
    seen = set(packed.attrs) | set(packed.encoding)
    assert "scale_factor" in seen and "add_offset" in seen, "scratch dataset lost the packing attributes (test is vacuous)"
    with pytest.raises(ValueError) as ei:
        ki.face_velocities_from_sgrid(ds, 0, mesh)
    msg = str(ei.value)
    assert "packed" in msg, msg
    assert any(n in msg for n in ("int16", "scale_factor", "add_offset")), msg


def test_sgrid_scale_offset_policy_identity_accepted_other_refused(scratch_dir):
    """The SGRID path accepts identity scale_factor / add_offset and equals the file path bit for bit; the packed copy (a) is
    refused (so the function refuses exactly what face_velocities refuses)."""
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    ident = {"attrs": {"scale_factor": np.float32(1.0), "add_offset": np.float32(0.0)}}
    (scratch_dir / "x").mkdir()
    pu, pv = _pair(scratch_dir / "x", "U", ident)
    u_file, v_file = ki.face_velocities(pu, pv, 0, mesh)
    ds = p2lib.sgrid_from_scratch(pu, pv, decode=False)
    u_sg, v_sg = ki.face_velocities_from_sgrid(ds, 0, mesh)
    assert np.array_equal(p2lib.bits(u_file), p2lib.bits(u_sg)) and np.array_equal(p2lib.bits(v_file), p2lib.bits(v_sg))
    (scratch_dir / "y").mkdir()
    qu, qv = _pair(scratch_dir / "y", "U", PACKED_A)
    with pytest.raises(ValueError):
        ki.face_velocities_from_sgrid(p2lib.sgrid_from_scratch(qu, qv, decode=True), 0, mesh)
