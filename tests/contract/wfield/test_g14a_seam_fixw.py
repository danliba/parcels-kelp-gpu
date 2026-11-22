"""P2a G1.4a seam_fixw_equals_surface_fix (tolerances.yaml P2a.G1.4a seam_fixw_equals_surface_fix; MERGE_SPEC v1.5 W11,
audit I2-1; the FIXW branch is the production path by D-048 item 2). Exact (abs 0, rel 0), W10 records {0, 10}.

d = interface_depth(zw, nlev, e3b), H = column_depth(zw, nlev, e3b) from the fixture. For CONTINUITY w_src = fixture w_cont;
for FILE w_src = -float64(w_file_up) on interfaces 0..49 with NaN -> 0.0, w_src[50] = 0, then 0.0 at k >= nlev (built here per
W3), with w_file_up = raw vovecrtz of the same record decoded by decode_land (float32). (A) a = w_at_seam(..., source, FIXW,
d, H, nlev) vs b = surface_fix(w_src, d, H, nlev)[0]; (B) a = w_at_seam(..., source, RESIDUAL, d, H, nlev) vs b = w_src. All
four combinations, every point of the (K+1, ny, nx) float64 array (wet and dry columns, land, frame and R). w_cont and
w_file_up are unchanged after the calls (array_equal with copies taken before); b is computed from copies.
"""
import numpy as np
import pytest

import p1lib
import p2lib
from p1lib import p1_static  # noqa: F401  (fixture)
from parcels.gpu import interfaces as gi
from parcels.kelp import interfaces as ki

SOURCES = ("CONTINUITY", "FILE")


def _inputs(record):
    s = p1lib.seam_inputs(record)
    zw, nlev, e3b = s["zw"], s["nlev"], s["e3b"]
    d, H = gi.interface_depth(zw, nlev, e3b), gi.column_depth(zw, nlev, e3b)
    raw, fv = p1lib.raw_record("W", "vovecrtz", record)
    w_file_up = ki.decode_land(raw, "W", fv)
    return {"nlev": nlev, "d": d, "H": H, "w_cont": s["w_cont"], "w_file_up": w_file_up}


def _call(inp, source, surface):
    """w_at_seam on COPIES of the inputs; returns (result, w_src built here from copies, the copies)."""
    w_cont, w_file = inp["w_cont"].copy(), inp["w_file_up"].copy()
    if source == "CONTINUITY":
        w_src = inp["w_cont"].copy()
        a = gi.w_at_seam(w_cont, None, gi.WSource.CONTINUITY, getattr(gi.WSurface, surface), inp["d"], inp["H"], inp["nlev"])
    else:
        w_src = p1lib.flip_file_w(inp["w_file_up"].copy(), inp["nlev"])
        a = gi.w_at_seam(None, w_file, gi.WSource.FILE, getattr(gi.WSurface, surface), inp["d"], inp["H"], inp["nlev"])
    return a, w_src, (w_cont, w_file)


@pytest.mark.parametrize("surface", ["FIXW", "RESIDUAL"])
@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("record", p1lib.RECORDS)
def test_w_at_seam_equals_surface_fix_or_its_input_at_every_point(record, source, surface, p1_static, record_property):
    p2lib.need_p1()
    inp = _inputs(record)
    a, w_src, _ = _call(inp, source, surface)
    if surface == "FIXW":
        b = gi.surface_fix(w_src.copy(), inp["d"], inp["H"], inp["nlev"])[0]
    else:
        b = w_src
    assert a.dtype == np.float64 and a.shape == b.shape == (p1lib.K + 1, *inp["nlev"].shape)
    p1lib.check_no_nonfinite(a, "w_at_seam")
    p1lib.check_no_nonfinite(b, "reference")
    p1lib.exact(a, b, f"seam.{source}.{surface}.rec{record}", record_property)
    nonzero = int((a != 0.0).sum())
    record_property("n_nonzero", nonzero)
    assert nonzero > 0


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("record", p1lib.RECORDS)
def test_fixw_differs_from_residual_at_interior_interfaces(record, source, p1_static):
    """Non-vacuity of the composition: with FIXW the interior interfaces of a wet column carry the linear correction (not only
    w[0] = 0): the two surfaces differ at k >= 1 in some wet column."""
    p2lib.need_p1()
    inp = _inputs(record)
    fix, _, _ = _call(inp, source, "FIXW")
    res, _, _ = _call(inp, source, "RESIDUAL")
    wet = inp["nlev"] > 2
    assert (fix[1:, wet] != res[1:, wet]).any()
    assert (fix[0] == 0.0).all()


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("surface", ["FIXW", "RESIDUAL"])
def test_inputs_are_not_modified(source, surface, p1_static):
    p2lib.need_p1()
    inp = _inputs(0)
    before = {k: np.array(v, copy=True) for k, v in inp.items()}
    w_cont, w_file = inp["w_cont"], inp["w_file_up"]
    if source == "CONTINUITY":
        gi.w_at_seam(w_cont, None, gi.WSource.CONTINUITY, getattr(gi.WSurface, surface), inp["d"], inp["H"], inp["nlev"])
    else:
        gi.w_at_seam(None, w_file, gi.WSource.FILE, getattr(gi.WSurface, surface), inp["d"], inp["H"], inp["nlev"])
    for k, v in inp.items():
        assert np.array_equal(v, before[k], equal_nan=True), f"w_at_seam modified its input {k}"
