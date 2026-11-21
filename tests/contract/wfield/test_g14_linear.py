"""G1.4 correction_linear (tolerances.yaml P1.G1.4 correction_linear; MERGE_SPEC v1.5 W5, W6).

The correction c returned by surface_fix at the interfaces 0..nlev of every wet column vs the line c[0] * (H - d[k]) / H, with the
same d = interface_depth and H = column_depth passed to surface_fix (true floor, partial bottom cell included). Tolerance:
|c - line| <= 8.9e-16 * |c[0]| per column (abs 0). c[nlev] == 0.0 exactly is gated by surface_and_floor_zero.
"""
import numpy as np
import pytest

import p1lib
from p1lib import p1_static  # noqa: F401  (fixture)

gi = pytest.importorskip("parcels.gpu.interfaces")
REL = 8.9e-16
KK = np.arange(p1lib.K + 1)[:, None, None]


@pytest.mark.parametrize("case", ["continuity-rec0", "continuity-rec10", "file-rec0"])
def test_correction_is_linear_in_depth(case, p1_static, record_property):
    zw, nlev, e3b = p1_static["zw"], p1_static["nlev"], p1_static["e3b"]
    H, d = gi.column_depth(zw, nlev, e3b), gi.interface_depth(zw, nlev, e3b)
    if case.startswith("continuity"):
        w = p1lib.seam_inputs(int(case.split("rec")[1]))["w_cont"]
    else:
        w = p1lib.flip_file_w(p1lib.file_w_seam_input(0), nlev)
    wf, c = gi.surface_fix(w, d, H, nlev)
    wet = nlev > 0
    inside = (KK <= nlev[None]) & wet[None]                      # interfaces 0..nlev of wet columns
    Hb = np.broadcast_to(H, d.shape)
    line = c[0][None] * (Hb - d) / np.where(Hb > 0, Hb, 1.0)
    scale = np.broadcast_to(np.abs(c[0])[None], d.shape)
    diff = np.abs(c - line)
    tol = REL * scale
    n_fail = int((diff[inside] > tol[inside]).sum())
    rel = np.where(scale > 0, diff / np.where(scale > 0, scale, 1.0), 0.0)
    record_property("n_compared", int(inside.sum()))
    record_property("n_fail", n_fail)
    record_property("max_diff_over_abs_c0", float(rel[inside].max()))
    record_property("max_abs_diff", float(diff[inside].max()))
    assert n_fail == 0, f"{n_fail} points off the line by more than {REL} * |c[0]|; max {rel[inside].max():.3g}"
    # beyond the floor and on land the correction is 0 (surface_fix docstring)
    assert (c[(KK > nlev[None]) | ~wet[None]] == 0.0).all()
    # c[0] equals w[0] (the factor (H - 0) / H is exactly 1), so w_fixed[0] == 0
    assert np.array_equal(c[0][wet], w[0][wet])
    assert np.array_equal(wf, w - c)


def test_correction_decreases_monotonically_with_depth(p1_static):
    """Independent of the formula's rounding: for every wet column the correction magnitude is non-increasing with d and reaches
    0 at the floor (a wrong d or H shows up as a bump); rounding allowed at the 1e-15 relative level."""
    zw, nlev, e3b = p1_static["zw"], p1_static["nlev"], p1_static["e3b"]
    H, d = gi.column_depth(zw, nlev, e3b), gi.interface_depth(zw, nlev, e3b)
    w = p1lib.seam_inputs(0)["w_cont"]
    _, c = gi.surface_fix(w, d, H, nlev)
    wet = nlev > 0
    a = np.abs(c)[:, wet]
    lim = (np.arange(p1lib.K + 1)[:, None] <= nlev[wet][None])
    step = a[1:] - a[:-1]
    ok = ~(lim[1:] & lim[:-1]) | (step <= 1e-15 * a[0][None])
    assert ok.all()
