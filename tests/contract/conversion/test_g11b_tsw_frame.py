"""P3a G1.1b tsw_frame_and_messages (tolerances.yaml P3a.G1.1b tsw_frame_and_messages; MERGE_SPEC v1.41 AU7, AU8; v1.7 L3, v1.26 R6).
Boolean: every case must hold (message items present).

parcels.kelp.run.interfaces.read_tsw on scratch copies (record 0 only, p2lib.scratch_copy) of the W10 grid_T (votemper, vosaline) and
grid_W (vovecrtz), with a test-built ConvertedMesh (dataclasses.replace of the derived Peru mesh) whose nlev is >= 1 at a frame cell
(0, i) / (j, 0):
AU7 (the frame, audit A2-2): a T / S land marker (the fill value and NaN, separately) at k < nlev of the frame cell is ACCEPTED and
decodes to NaN there; the same marker at k < nlev of the element cell next to it (1, i) / (j, 1) is refused with ValueError naming the
variable and (k, j, i); a W marker at an interface k < nlev of a frame cell (vovecrtz has no element-cell restriction, v1.7 L3, v1.26 R6)
is refused.
AU8 (the messages, audit A3-1): planted +inf and 1e31 (non-fill) at a land T point (k = nlev of an interior column), a wet T point
(interior, k = 2) and a wet W interface raise ValueError whose message contains the variable name, the record (0) and (k, j, i).

These tests need read_tsw as P3-B2a changes it (AU7: the merged code is stricter than the rule; AU8: the merged message does not name
variable, record and (k, j, i) on this path): they FAIL on the merged code with class assert.
"""
import dataclasses
import functools
import re

import numpy as np
import pytest

import p1lib
import p2lib
from p2lib import scratch_dir  # noqa: F401  (fixture)
import parcels.kelp.run.interfaces as ri

FILL = np.float32(p1lib.NC_FILL)
VAR_GRID = {"votemper": "T", "vosaline": "T", "vovecrtz": "W"}
MARKERS = {"fill": FILL, "nan": np.float32(np.nan)}


def _path(var):
    return p2lib.W10[VAR_GRID[var]]


@functools.cache
def _geometry():
    """(mesh, nlev, frame): interior wet column (all 8 neighbours wet, nlev >= 5); frame row cell (0, i0) and frame column cell
    (j0, 0), each next to an element cell (1, i0) / (j0, 1) with nlev >= 3, and the test-built meshes with nlev there set to nlev of
    that element cell."""
    p2lib.need_p1()
    mesh = p2lib.get_mesh()
    nlev = mesh.nlev.astype(np.int64)
    ny, nx = nlev.shape
    wet = nlev > 0
    inner = np.zeros_like(wet)
    inner[1:-1, 1:-1] = (wet[1:-1, 1:-1] & wet[:-2, 1:-1] & wet[2:, 1:-1] & wet[1:-1, :-2] & wet[1:-1, 2:]
                         & wet[:-2, :-2] & wet[:-2, 2:] & wet[2:, :-2] & wet[2:, 2:])
    cand = np.argwhere(inner & (nlev >= 5))
    jj, ii = (int(x) for x in cand[len(cand) // 2])
    row = np.nonzero(nlev[1, 1:-1] >= 3)[0] + 1
    col = np.nonzero(nlev[1:-1, 1] >= 3)[0] + 1
    i0, j0 = int(row[len(row) // 2]), int(col[len(col) // 2])
    n_row, n_col = nlev.copy(), nlev.copy()
    n_row[0, i0] = nlev[1, i0]
    n_col[j0, 0] = nlev[j0, 1]
    frame = {
        "row": (dataclasses.replace(mesh, nlev=n_row.astype(mesh.nlev.dtype)), (0, i0), (1, i0)),
        "col": (dataclasses.replace(mesh, nlev=n_col.astype(mesh.nlev.dtype)), (j0, 0), (j0, 1)),
    }
    return mesh, nlev, {"interior": (jj, ii), "frame": frame}


def _planted(scratch_dir, var, k, j, i, value, name="planted.nc"):
    path = scratch_dir / name

    def edit(a):
        a = a.copy()
        a[0, k, j, i] = value
        return a

    p2lib.scratch_copy(_path(var), path, 0, {var: {"data": edit}})
    return path


def _named(msg, var, k, j, i):
    assert var in msg, msg
    assert re.search(r"record\b[^0-9]{0,12}0\b", msg), f"the message must name the record (0): {msg!r}"
    for tok, nm in ((k, "k"), (j, "j"), (i, "i")):
        assert re.search(rf"\b{tok}\b", msg), f"the message must name {nm} = {tok} of (k, j, i) = {(k, j, i)}: {msg!r}"


# ------------------------------------------------------------------------------------------------- AU7
@pytest.mark.parametrize("marker", list(MARKERS))
@pytest.mark.parametrize("which", ["row", "col"])
@pytest.mark.parametrize("var", ["votemper", "vosaline"])
def test_au7_ts_marker_at_a_frame_cell_is_accepted_and_nan_at_the_element_cell_next_to_it_refused(var, which, marker, scratch_dir):
    _, _, g = _geometry()
    mesh2, (fj, fi), (ej, ei) = g["frame"][which]
    n = int(mesh2.nlev[fj, fi])
    assert n >= 3 and int(mesh2.nlev[ej, ei]) >= 3
    k = 1
    ok = _planted(scratch_dir, var, k, fj, fi, MARKERS[marker], "frame.nc")
    out = ri.read_tsw(ok, var, 0, mesh2)
    assert np.isnan(out[k, fj, fi]), "a marker at k < nlev of a frame cell decodes to NaN (accepted)"
    bad = _planted(scratch_dir, var, k, ej, ei, MARKERS[marker], "element.nc")
    with pytest.raises(ValueError) as ei_:
        ri.read_tsw(bad, var, 0, mesh2)
    msg = str(ei_.value)
    assert var in msg, msg
    for tok in (k, ej, ei):
        assert re.search(rf"\b{tok}\b", msg), f"message must name (k, j, i) = {(k, ej, ei)}: {msg!r}"


@pytest.mark.parametrize("marker", list(MARKERS))
@pytest.mark.parametrize("which", ["row", "col"])
def test_au7_w_marker_at_a_wet_interface_of_a_frame_cell_is_refused(which, marker, scratch_dir):
    _, _, g = _geometry()
    mesh2, (fj, fi), _ = g["frame"][which]
    k = 1
    assert k < int(mesh2.nlev[fj, fi])
    path = _planted(scratch_dir, "vovecrtz", k, fj, fi, MARKERS[marker])
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, "vovecrtz", 0, mesh2)
    msg = str(ei.value)
    assert "vovecrtz" in msg, msg
    for tok in (k, fj, fi):
        assert re.search(rf"\b{tok}\b", msg), f"message must name (k, j, i) = {(k, fj, fi)}: {msg!r}"


# ------------------------------------------------------------------------------------------------- AU8
VALUES = {"1e31": np.float32(1e31), "inf": np.float32(np.inf)}


@pytest.mark.parametrize("value", list(VALUES))
@pytest.mark.parametrize("where", ["land_t", "wet_t"])
@pytest.mark.parametrize("var", ["votemper", "vosaline"])
def test_au8_nonfill_garbage_at_a_t_point_names_variable_record_and_kji(var, where, value, scratch_dir):
    mesh, nlev, g = _geometry()
    jj, ii = g["interior"]
    k = int(nlev[jj, ii]) if where == "land_t" else 2
    assert (k >= nlev[jj, ii]) == (where == "land_t")
    path = _planted(scratch_dir, var, k, jj, ii, VALUES[value])
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, var, 0, mesh)
    _named(str(ei.value), var, k, jj, ii)


@pytest.mark.parametrize("value", list(VALUES))
def test_au8_nonfill_garbage_at_a_w_interface_names_variable_record_and_kji(value, scratch_dir):
    mesh, nlev, g = _geometry()
    jj, ii = g["interior"]
    path = _planted(scratch_dir, "vovecrtz", 0, jj, ii, VALUES[value])
    with pytest.raises(ValueError) as ei:
        ri.read_tsw(path, "vovecrtz", 0, mesh)
    _named(str(ei.value), "vovecrtz", 0, jj, ii)
