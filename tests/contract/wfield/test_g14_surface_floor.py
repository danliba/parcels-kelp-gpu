"""G1.4 surface_and_floor_zero (tolerances.yaml P1.G1.4 surface_and_floor_zero; MERGE_SPEC v1.5 W1, W4-W6, OPEN-4 / D-042,
amended P1-T1c and P1-T1d / D-045). Exact (abs = 0), W10 record 0 (and 10 for w_cont).

(1) true floor: H = column_depth == zw[nlev-1] + e3b, d = interface_depth with d[k] == zw[k] for k < nlev and d[nlev] == H at
every wet column over all four WSource x WSurface combinations; partial_bottom columns counted separately. (2) surface_fix
output with that d, H: w_fixed[0] and w_fixed[k >= nlev] == 0.0 on w_cont and on the flipped file W; w_at_seam(...)[k >= nlev]
== 0.0 for each of the four combinations. (3) fixw_reproduce W_fixed at k = 0 only, at every column with mbathy_raw > 0.
Precondition depthw_ps[0] == 0.0 at every column (and zw[0] == 0.0). Optional: surface_fix refuses d[nlev] != H (D-044).
"""
import numpy as np
import pytest

import p0lib
import p1lib
from p1lib import p1_mesh_file, p1_static  # noqa: F401  (fixtures)

gi = pytest.importorskip("parcels.gpu.interfaces")
KK = np.arange(p1lib.K + 1)[:, None, None]
COMBOS = [(s, f) for s in ("CONTINUITY", "FILE") for f in ("RESIDUAL", "FIXW")]


def _hd(p1_static):
    zw, nlev, e3b = p1_static["zw"], p1_static["nlev"], p1_static["e3b"]
    return zw, nlev, e3b, gi.column_depth(zw, nlev, e3b), gi.interface_depth(zw, nlev, e3b)


def test_precondition_depthw_ps_surface_is_zero(p1_mesh_file, p1_static, record_property):
    """depthw_ps[0] == 0.0 at every column (land included) and zw[0] == 0.0, else the test stops as a finding (D-045)."""
    mf = p1_mesh_file
    dps = gi.fixw_depthw_ps(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    assert dps.shape == (p1lib.K, *mf["mbathy_raw"].shape) and dps.dtype == np.float64
    assert (dps[0] == 0.0).all(), f"depthw_ps[0] != 0 at {int((dps[0] != 0.0).sum())} columns"
    assert p1_static["zw"][0] == 0.0
    record_property("n_columns_checked", int(dps[0].size))


def test_true_floor_column_depth_and_interface_depth(p1_static, p1_mesh_file, record_property):
    """H == zw[nlev-1] + e3b (one float64 addition) at wet columns, 0.0 on land; d[k] == zw[k] for k < nlev, d[nlev] == H,
    d[k > nlev] == H, at every wet column; partial_bottom columns counted and checked separately; where e3b is a partial
    bottom cell, H < zw[nlev]."""
    zw, nlev, e3b, H, d = _hd(p1_static)
    assert H.dtype == np.float64 and H.shape == nlev.shape and d.dtype == np.float64
    assert d.shape == (p1lib.K + 1, *nlev.shape)
    wet = nlev > 0
    jj, ii = np.nonzero(wet)
    nl = nlev[wet].astype(np.int64)
    want = zw[nl - 1] + e3b[wet]
    assert np.array_equal(H[wet], want), "column_depth != zw[nlev-1] + e3b"
    assert (H[~wet] == 0.0).all()
    below = KK < nlev[None]
    assert np.array_equal(d[below], np.broadcast_to(zw[:, None, None], d.shape)[below]), "d[k] != zw[k] for k < nlev"
    assert (d[nlev[wet].astype(np.int64), jj, ii] == H[wet]).all(), "d[nlev] != H"
    assert (d[(KK > nlev[None]) & wet[None]] == np.broadcast_to(H, d.shape)[(KK > nlev[None]) & wet[None]]).all()
    pb = p1lib.partial_bottom_columns(p1_mesh_file) & wet
    pj, pi = np.nonzero(pb)
    assert len(pj) > 0
    npb = nlev[pb].astype(np.int64)
    assert (d[npb, pj, pi] == H[pb]).all()
    assert (H[pb] < zw[npb]).all(), "partial_bottom columns: the true floor is shallower than zw[nlev]"
    record_property("n_wet_columns", int(wet.sum()))
    record_property("partial_bottom.n_columns", int(len(pj)))
    record_property("partial_bottom.n_floor_mismatch", int((d[npb, pj, pi] != H[pb]).sum()))
    record_property("deeper_than_zw.n_columns", int((H[wet] > zw[nl]).sum()))


@pytest.mark.parametrize("src", ["continuity", "file"])
def test_surface_fix_zero_at_surface_and_true_floor(src, p1_static, p1_mesh_file, record_property):
    """surface_fix(w, d, H, nlev) with the true-floor d, H: w_fixed[0] == 0.0 and w_fixed[k >= nlev] == 0.0 at every wet
    column, correction[nlev] == 0.0, land columns 0; on w_cont and on the flipped file W (seam construction of W3)."""
    zw, nlev, e3b, H, d = _hd(p1_static)
    if src == "continuity":
        w = p1lib.seam_inputs(0)["w_cont"]
    else:
        w = p1lib.flip_file_w(p1lib.file_w_seam_input(0), nlev)
    wf, corr = gi.surface_fix(w, d, H, nlev)
    assert wf.dtype == np.float64 and corr.dtype == np.float64 and wf.shape == corr.shape == w.shape
    wet = nlev > 0
    assert (wf[0][wet] == 0.0).all(), "w_fixed[0] != 0 at wet columns"
    ge = (KK >= nlev[None]) & wet[None]
    assert (wf[ge] == 0.0).all(), "w_fixed != 0 at k >= nlev (true floor and below)"
    jj, ii = np.nonzero(wet)
    assert (corr[nlev[wet].astype(np.int64), jj, ii] == 0.0).all(), "correction[nlev] != 0"
    assert (wf[:, ~wet] == 0.0).all() and (corr[:, ~wet] == 0.0).all(), "land columns must be returned as 0"
    assert np.array_equal(wf, w - corr), "w_fixed != w - correction"
    pb = p1lib.partial_bottom_columns(p1_mesh_file) & wet
    pj, pi = np.nonzero(pb)
    record_property("n_wet_columns", int(wet.sum()))
    record_property("partial_bottom.n_columns", int(len(pj)))
    record_property("partial_bottom.n_nonzero_floor", int((wf[nlev[pb].astype(np.int64), pj, pi] != 0.0).sum()))
    record_property("n_nonzero_surface", int((wf[0][wet] != 0.0).sum()))


@pytest.mark.parametrize("source,surface", COMBOS, ids=[f"{a.lower()}-{b.lower()}" for a, b in COMBOS])
def test_w_at_seam_zero_at_floor_all_combinations(source, surface, p1_static, p1_mesh_file, record_property):
    """w_at_seam(...)[k >= nlev] == 0.0 exactly for each WSource x WSurface (also land columns, frame, rule-4 cells R), float64,
    m/s positive down; RESIDUAL leaves w[0]; FIXW has w[0] == 0.0; the file sources follow W3 (w == -float64(raw) at wet
    interfaces, rule-4 R: seam 0 while the raw value is finite)."""
    zw, nlev, e3b, H, d = _hd(p1_static)
    src, srf = gi.WSource[source], gi.WSurface[surface]
    if source == "CONTINUITY":
        w_in = p1lib.seam_inputs(0)["w_cont"]
        out = gi.w_at_seam(w_in, None, src, srf, d, H, nlev)
        base = w_in
    else:
        w_up = p1lib.file_w_seam_input(0)
        out = gi.w_at_seam(None, w_up, src, srf, d, H, nlev)
        base = p1lib.flip_file_w(w_up, nlev)
    assert out.dtype == np.float64 and out.shape == (p1lib.K + 1, *nlev.shape)
    p1lib.check_no_nonfinite(out, f"w_at_seam {source}/{surface}")
    ge = KK >= nlev[None]
    n_bad = int((out[ge] != 0.0).sum())
    wet = nlev > 0
    pb = p1lib.partial_bottom_columns(p1_mesh_file) & wet
    pj, pi = np.nonzero(pb)
    record_property("n_points_k_ge_nlev", int(ge.sum()))
    record_property("n_nonzero_k_ge_nlev", n_bad)
    record_property("partial_bottom.n_columns", int(len(pj)))
    record_property("partial_bottom.n_nonzero_floor", int((out[nlev[pb].astype(np.int64), pj, pi] != 0.0).sum()))
    assert n_bad == 0, f"{n_bad} non-zero values at k >= nlev"
    if surface == "RESIDUAL":
        p1lib.exact(out, base, f"{source}.residual_equals_input", record_property)
    else:
        assert (out[0][wet] == 0.0).all(), "FIXW: w[0] must be exactly 0.0"
    if source == "FILE":
        k, j, i = np.nonzero((KK[:p1lib.K] < nlev[None]) & np.isfinite(w_up))
        sel = np.random.default_rng(p0lib.RNG_SEED).choice(len(k), 5, replace=False)
        if surface == "RESIDUAL":
            assert np.array_equal(out[k[sel], j[sel], i[sel]], -w_up[k[sel], j[sel], i[sel]].astype(np.float64))
        # rule-4 cells R: raw finite, derived land -> 0 at the seam
        E = p0lib.Crop("peru").E_points()["T"]
        assert len(E) > 0
        ek, ej, ei = E.T
        assert np.isfinite(w_up[ek, ej, ei]).all() and (out[ek, ej, ei] == 0.0).all()
        record_property("rule4_T_points", int(len(ek)))


def test_fixw_reproduce_surface_zero(p1_mesh_file, record_property):
    """(3) fixw_reproduce at k = 0 only: W_fixed[0] == 0.0 at every column with mbathy_raw > 0 (z = -0.0, H / H == 1);
    its floor values are reported under fixw_reproduction_day, not here."""
    mf = p1_mesh_file
    w_up = gi_decode_w()
    dps = gi.fixw_depthw_ps(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    H = gi.fixw_h_bottom(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    assert (dps[0] == 0.0).all()
    a = gi.fixw_reproduce(w_up, dps, H, mf["mbathy_raw"])
    assert a.dtype == np.float32
    wet = mf["mbathy_raw"] > 0
    assert (a[0][wet] == 0.0).all(), f"W_fixed[0] != 0 at {int((a[0][wet] != 0.0).sum())} columns"
    record_property("n_columns_checked", int(wet.sum()))


def gi_decode_w():
    from parcels.kelp import interfaces as ki
    raw, fv = p1lib.raw_w_record0()
    return ki.decode_land(raw, "W", fv)


@pytest.mark.parametrize("what", ["d_floor", "d_surface"])
def test_surface_fix_refuses_when_floor_is_not_true_floor(what, p1_static):
    """D-044 (optional): surface_fix raises ValueError if, at a wet column, d[nlev] != H or d[0] != 0.0; the unmodified
    inputs pass (control)."""
    zw, nlev, e3b, H, d = _hd(p1_static)
    w = p1lib.seam_inputs(0)["w_cont"]
    gi.surface_fix(w, d, H, nlev)                       # control: valid inputs
    bad = d.copy()
    wet = np.argwhere(nlev > 3)[1000]
    j, i = int(wet[0]), int(wet[1])
    if what == "d_floor":
        bad[nlev[j, i], j, i] = zw[nlev[j, i]]          # the classic error: d[nlev] = zw[nlev] (differs at a partial cell)
        if bad[nlev[j, i], j, i] == H[j, i]:
            bad[nlev[j, i], j, i] = H[j, i] + 1.0
    else:
        bad[0, j, i] = 1.0
    with pytest.raises(ValueError):
        gi.surface_fix(w, bad, H, nlev)
