"""G1.4 fixw_reproduction_day (tolerances.yaml P1.G1.4 fixw_reproduction_day; MERGE_SPEC v1.5 W6 and floor paragraph, v1.7 L4;
amended P1-T1d / D-045).

a = fixw_reproduce(raw W record 0 decoded per v1.7, depthw_ps, H_bottom, mbathy_raw) with depthw_ps = fixw_depthw_ps and
H_bottom = fixw_h_bottom computed by the fork from the derived mesh (e3t_1d, e3t_ps, mbathy_raw); the golden's depthw is NOT an
input. Compared with the golden W_fixed (float32, positive up) at wet points only: k < mbathy_raw at columns with
mbathy_raw > 0 (rule-4 cells R included). Tolerance: |a - b| <= 0 + 2^-23 * max(|b|, |W_merc|) per point, metric max; the count of
points that are not bit-identical is reported (0 expected). Floor values (k = mbathy_raw) are reported, not gated (D-042);
the NaN points (k > mbathy_raw, land columns) are outside the compared set. First check: depthw_ps[0] == 0.
"""
import functools

import numpy as np
import pytest

import p1lib

gi = pytest.importorskip("parcels.gpu.interfaces")
ki = pytest.importorskip("parcels.kelp.interfaces")
REL = 1.1920929e-07


@functools.cache
def _prepared():
    """depthw_ps, H_bottom from the fork; decoded raw W record 0; golden arrays; wet-point masks. A cached function, not a
    fixture, so that a stub's NotImplementedError is a test FAILURE, not a fixture ERROR."""
    p1lib.need_fixtures()
    mf = p1lib.mesh_file()
    dps = gi.fixw_depthw_ps(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    H = gi.fixw_h_bottom(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    raw, fv = p1lib.raw_w_record0()
    w_dec = ki.decode_land(raw, "W", fv)
    g = p1lib.fixw_golden()
    mb = mf["mbathy_raw"]
    assert np.array_equal(g["mbathy_raw"].astype(np.int32), mb), "golden mbathy_raw != derived mesh mbathy_raw"
    kk = np.arange(p1lib.K)[:, None, None]
    wet_pts = (kk < mb[None]) & (mb[None] > 0)
    floor_pts = (kk == mb[None]) & (mb[None] > 0)
    return dict(mf=mf, dps=dps, H=H, w_dec=w_dec, g=g, mb=mb, wet_pts=wet_pts, floor_pts=floor_pts)


def test_depthw_ps_surface_zero_first(record_property):
    """First check: depthw_ps[0] == 0.0 at every column (Fix_W's z at the surface), shape (50, ny, nx), float64."""
    prepared = _prepared()
    dps = prepared["dps"]
    assert dps.dtype == np.float64 and dps.shape == (p1lib.K, *prepared["mb"].shape)
    assert (dps[0] == 0.0).all(), f"depthw_ps[0] != 0 at {int((dps[0] != 0.0).sum())} columns (finding, D-045)"
    record_property("n_columns", int(dps[0].size))


def test_depthw_ps_structure_and_floor_bitwise_h_bottom(record_property):
    """W6: depthw_ps NaN exactly at k > m (m = mbathy_raw), finite for k <= m of wet columns, 0.0 at k = 0 and NaN below on land
    columns; depthw_ps[m] == H_bottom bitwise at every wet column (P1-T2: all 121,997); H_bottom == 0.0 on land; the e3t_full
    construction (cell 4) reproduced independently: depthw_ps[k] == left-to-right cumsum of e3t_full[:k]."""
    prepared = _prepared()
    dps, H, mb, mf = prepared["dps"], prepared["H"], prepared["mb"], prepared["mf"]
    kk = np.arange(p1lib.K)[:, None, None]
    wet = mb > 0
    assert np.array_equal(np.isnan(dps), kk > mb[None])
    jj, ii = np.nonzero(wet)
    at_floor = dps[mb[wet].astype(np.int64), jj, ii] if (mb[wet] < p1lib.K).all() else None
    assert at_floor is not None, "mbathy_raw == 50 would need depthw_ps[50]; contract has none (mbathy_raw <= 49 in the crop)"
    n_bitwise = int((at_floor == H[wet]).sum())
    record_property("n_wet_columns", int(wet.sum()))
    record_property("n_floor_equals_H_bitwise", n_bitwise)
    assert n_bitwise == int(wet.sum()), "depthw_ps[mbathy_raw] != H_bottom bitwise at some wet column"
    assert (H[~wet] == 0.0).all() and H.dtype == np.float64
    # independent reconstruction of cells 4-5: sequential float64 cumsum of e3t_full, shifted by one level
    e1d, e3ps = mf["e3t_1d"], mf["e3t_ps"]
    e3full = np.where(kk + 1 <= mb[None] - 1, e1d[:, None, None], np.where(kk + 1 == mb[None], e3ps[None], np.nan))
    c = np.cumsum(np.nan_to_num(e3full, nan=0.0), axis=0)
    c = np.where(kk + 1 > mb[None], np.nan, c)
    want = np.concatenate([np.zeros((1,) + mb.shape), c[:-1]], axis=0)
    want = np.where(np.isnan(want), 0.0, want)
    want = np.where(kk > mb[None], np.nan, want)
    p1lib.exact(dps, want, "depthw_ps_vs_cells_4_5", record_property)
    # H_bottom: sequential sum over k (no pairwise); golden H_bottom compared and reported
    acc = np.zeros(mb.shape)
    for k in range(p1lib.K):
        acc = acc + np.nan_to_num(e3full[k], nan=0.0)
    p1lib.exact(H, acc, "h_bottom_sequential_sum", record_property)
    g = prepared["g"]["H_bottom"]
    record_property("h_bottom_vs_golden.n_differ_wet", int((H[wet] != g[wet]).sum()))
    record_property("h_bottom_vs_golden.max_abs_diff_wet", float(np.abs(H[wet] - g[wet]).max()))


def test_decoded_w_matches_golden_w_merc(record_property):
    """Input check (v1.7 L2 / L4, OPEN-5): decode_land of raw W record 0 with NaN -> 0 is the golden's W_merc, bit for bit
    (so the fork and the golden decode the fill the same way); land / below-floor points of the decoded W are NaN."""
    prepared = _prepared()
    w, g = prepared["w_dec"], prepared["g"]
    assert w.dtype == np.float32 and w.shape == (p1lib.K, *prepared["mb"].shape)
    mb = prepared["mb"]
    assert np.array_equal(np.isnan(w), np.arange(p1lib.K)[:, None, None] >= mb[None])
    p1lib.exact(np.nan_to_num(w, nan=0.0), g["W_merc"], "w_merc", record_property)


def test_fixw_reproduce_vs_golden_at_wet_points(record_property):
    """The gated comparison: wet points k < mbathy_raw (mbathy_raw > 0), abs 0, rel 2^-23 of max(|b|, |W_merc|); no NaN / inf at a
    compared point of a or b; a is float32; the count of non-bit-identical points is reported (0 expected). Floor values and
    NaN structure are reported / checked as stated by the contract."""
    prepared = _prepared()
    p = prepared
    a = gi.fixw_reproduce(p["w_dec"], p["dps"], p["H"], p["mb"])
    b, wm = p["g"]["W_fixed"], p["g"]["W_merc"]
    assert a.dtype == np.float32 and a.shape == b.shape
    m = p["wet_pts"]
    n = int(m.sum())
    record_property("n_compared", n)
    assert n > 0
    assert np.isfinite(a[m]).all(), "NaN / inf in the fork's W_fixed at a compared (wet) point"
    assert np.isfinite(b[m]).all()
    a64, b64 = a[m].astype(np.float64), b[m].astype(np.float64)
    scale = np.maximum(np.abs(b64), np.abs(wm[m].astype(np.float64)))
    d = np.abs(a64 - b64)
    n_fail = int((d > REL * scale).sum())
    n_diff = int((a[m] != b[m]).sum())
    record_property("n_fail", n_fail)
    record_property("n_not_bit_identical", n_diff)
    record_property("max_abs_diff", float(d.max()))
    record_property("max_rel_to_scale", float(np.max(np.where(scale > 0, d / np.where(scale > 0, scale, 1), 0.0))))
    # reported, not gated: floor values k = mbathy_raw (0 non-zero expected, D-045)
    f = p["floor_pts"]
    fa, fb = a[f].astype(np.float64), b[f].astype(np.float64)
    record_property("floor.n", int(f.sum()))
    record_property("floor.fork.n_nonzero", int((fa != 0.0).sum()))
    record_property("floor.golden.n_nonzero", int((fb != 0.0).sum()))
    record_property("floor.fork.median_abs", float(np.median(np.abs(fa))))
    record_property("floor.fork.max_abs", float(np.max(np.abs(fa))))
    record_property("floor.golden.max_abs", float(np.max(np.abs(fb))))
    # NaN structure as written: NaN at k > mbathy_raw of wet columns and at every k of land columns; finite at k <= mbathy_raw
    kk = np.arange(p1lib.K)[:, None, None]
    mb = p["mb"]
    want_nan = (kk > mb[None]) | (mb[None] == 0)
    record_property("nan_structure.n_mismatch", int((np.isnan(a) != want_nan).sum()))
    assert np.array_equal(np.isnan(a), want_nan), "NaN structure of the reproduction differs from 'as written'"
    assert n_fail == 0, f"{n_fail} of {n} wet points exceed 2^-23 * max(|b|, |W_merc|); max |a-b| {d.max():.3g}"


def test_fixw_reproduce_input_checks():
    """fixw_reproduce raises ValueError if a shape differs, if depthw_ps[0] != 0.0 anywhere, or if depthw_ps / h_bottom is not
    finite at some k <= mbathy_raw of a column with mbathy_raw > 0; the valid call passes (control)."""
    prepared = _prepared()
    p = prepared
    w, dps, H, mb = p["w_dec"], p["dps"], p["H"], p["mb"]
    gi.fixw_reproduce(w, dps, H, mb)
    with pytest.raises(ValueError):
        gi.fixw_reproduce(w[:, :-1], dps, H, mb)                        # shape mismatch
    bad = dps.copy()
    j, i = (int(v) for v in np.argwhere(mb > 5)[100])
    bad[0, j, i] = 1.0
    with pytest.raises(ValueError):
        gi.fixw_reproduce(w, bad, H, mb)                                # depthw_ps[0] != 0
    bad = dps.copy()
    bad[3, j, i] = np.nan
    with pytest.raises(ValueError):
        gi.fixw_reproduce(w, bad, H, mb)                                # non-finite at wet k <= mbathy_raw
    badH = H.copy()
    badH[j, i] = np.nan
    with pytest.raises(ValueError):
        gi.fixw_reproduce(w, dps, badH, mb)


def test_golden_internal_consistency(record_property):
    """Golden self-check used as input assumption: W_fixed == float32(W_merc - W_eta) at wet points, W_fixed[0] == 0 at every
    wet column (P1-T2); read-only."""
    prepared = _prepared()
    g, m, mb = prepared["g"], prepared["wet_pts"], prepared["mb"]
    assert (g["W_fixed"][0][mb > 0] == 0.0).all()
    lhs = g["W_fixed"][m]
    rhs = (g["W_merc"][m].astype(np.float64) - g["W_eta"][m]).astype(np.float32)
    assert np.array_equal(lhs, rhs)
    record_property("n_wet_points", int(m.sum()))
