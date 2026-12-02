"""G1.4b fixw_reproduction_month (tolerances.yaml P4b.G1.4b; MERGE_SPEC v1.7 L4, D-027, D-042, D-045).

As test_g14_fixw_day.py (P1.G1.4 fixw_reproduction_day), for every record r = 0..30 of M31: a = fixw_reproduce(raw W record r of
the M31 crop file decoded per v1.7, depthw_ps, H_bottom, mbathy_raw), depthw_ps = fixw_depthw_ps and H_bottom = fixw_h_bottom
computed by the fork from the derived mesh (static, so computed once). Compared with the month golden
~/data/golden/p1/fixw/W_2013-10fc_peru.nc (D-163), W_fixed[r], at wet points only (k < mbathy_raw, mbathy_raw > 0):
|a - b| <= 0 + 2^-23 * max(|b|, |W_merc[r]|) per point, metric max. The count of non-bit-identical points per record is
reported (0 expected). Floor values (k = mbathy_raw) are reported, not gated (D-042): count of non-zero, median and max |value|.
NaN points (k > mbathy_raw, land columns) are outside the compared set. The golden is read one record at a time (3.6 GB file).
The golden location follows ORCHESTRA_GOLDEN (as every p1lib fixture); tests never write or regenerate it.
"""
import functools

import numpy as np
import pytest

import p0lib
import p1lib

gi = pytest.importorskip("parcels.gpu.interfaces")
ki = pytest.importorskip("parcels.kelp.interfaces")
REL = 1.1920929e-07
NREC = 31
MONTH_FILE = p1lib.FIXW_DIR / "W_2013-10fc_peru.nc"
W31 = p0lib.forcing_paths("m31")


def _raw_w(r):
    """Raw W (vovecrtz) record r of the M31 crop file as stored (float32, land = fill) and its _FillValue."""
    with p1lib.nc(W31["W"]) as d:
        v = d["vovecrtz"]
        fv = float(v.getncattr("_FillValue")) if "_FillValue" in v.ncattrs() else None
        return np.asarray(v[r]), fv


@functools.cache
def _static():
    """depthw_ps, H_bottom, mbathy_raw and the wet / floor masks. A cached function, not a fixture, so that a stub's
    NotImplementedError is a test FAILURE, not a fixture ERROR."""
    p1lib.require(MONTH_FILE, p1lib.PERU_MESH, W31["W"], what="month golden (P5-O1) / derived data")
    mf = p1lib.mesh_file()
    dps = gi.fixw_depthw_ps(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    H = gi.fixw_h_bottom(mf["e3t_1d"], mf["e3t_ps"], mf["mbathy_raw"])
    mb = mf["mbathy_raw"]
    kk = np.arange(p1lib.K)[:, None, None]
    return dict(dps=dps, H=H, mb=mb, wet_pts=(kk < mb[None]) & (mb[None] > 0), floor_pts=(kk == mb[None]) & (mb[None] > 0),
                want_nan=(kk > mb[None]) | (mb[None] == 0))


def _golden_record(r):
    with p1lib.nc(MONTH_FILE) as d:
        return {v: np.asarray(d[v][r]) for v in ("W_fixed", "W_merc")}


def test_month_golden_structure(record_property):
    """The month golden has 31 records and its static mbathy_raw equals the derived mesh's; the raw W file has >= 31 records."""
    s = _static()
    with p1lib.nc(MONTH_FILE) as d:
        n = d.dimensions["time_counter"].size
        assert d["W_fixed"].shape[0] == n
        mbg = np.asarray(d["mbathy_raw"][...])
    record_property("n_records_golden", int(n))
    assert n == NREC
    assert np.array_equal(mbg.astype(np.int32), s["mb"]), "golden mbathy_raw != derived mesh mbathy_raw"
    with p1lib.nc(W31["W"]) as d:
        nraw = d["vovecrtz"].shape[0]
    record_property("n_records_raw_w", int(nraw))
    assert nraw >= NREC


def test_fixw_reproduce_month_vs_golden_at_wet_points(record_property):
    """The gated comparison, records 0..30: wet points, abs 0, rel 2^-23 of max(|b|, |W_merc|), metric max over the month; per
    record n_compared, n_fail, n_not_bit_identical, max_rel_to_scale, max_abs_diff and the floor values are reported; the decoded
    W equals W_merc bitwise (input check) and the NaN structure of a is as written, for every record."""
    s = _static()
    m, f, mb = s["wet_pts"], s["floor_pts"], s["mb"]
    n = int(m.sum())
    assert n > 0
    record_property("n_compared_per_record", n)
    fails, tot_diff, max_rel_all, max_abs_all = [], 0, 0.0, 0.0
    for r in range(NREC):
        raw, fv = _raw_w(r)
        w_dec = ki.decode_land(raw, "W", fv)
        del raw
        g = _golden_record(r)
        b, wm = g["W_fixed"], g["W_merc"]
        a = gi.fixw_reproduce(w_dec, s["dps"], s["H"], mb)
        assert a.dtype == np.float32 and a.shape == b.shape
        p = f"rec{r:02d}."
        input_ok = bool(np.array_equal(np.nan_to_num(w_dec, nan=0.0), wm))
        nan_mismatch = int((np.isnan(a) != s["want_nan"]).sum())
        record_property(p + "decoded_w_equals_w_merc", input_ok)
        record_property(p + "nan_structure.n_mismatch", nan_mismatch)
        finite = bool(np.isfinite(a[m]).all() and np.isfinite(b[m]).all())
        record_property(p + "wet_all_finite", finite)
        if not finite or nan_mismatch or not input_ok:
            fails.append(f"record {r}: finite={finite} nan_mismatch={nan_mismatch} decoded_w==W_merc={input_ok}")
            continue
        a64, b64 = a[m].astype(np.float64), b[m].astype(np.float64)
        scale = np.maximum(np.abs(b64), np.abs(wm[m].astype(np.float64)))
        d = np.abs(a64 - b64)
        n_fail = int((d > REL * scale).sum())
        n_diff = int((a[m] != b[m]).sum())
        rel = float(np.max(np.where(scale > 0, d / np.where(scale > 0, scale, 1), 0.0)))
        record_property(p + "n_fail", n_fail)
        record_property(p + "n_not_bit_identical", n_diff)
        record_property(p + "max_abs_diff", float(d.max()))
        record_property(p + "max_rel_to_scale", rel)
        fa, fb = a[f].astype(np.float64), b[f].astype(np.float64)       # reported, not gated (D-042)
        record_property(p + "floor.n", int(f.sum()))
        record_property(p + "floor.fork.n_nonzero", int((fa != 0.0).sum()))
        record_property(p + "floor.golden.n_nonzero", int((fb != 0.0).sum()))
        record_property(p + "floor.fork.median_abs", float(np.median(np.abs(fa))))
        record_property(p + "floor.fork.max_abs", float(np.max(np.abs(fa))))
        record_property(p + "floor.golden.median_abs", float(np.median(np.abs(fb))))
        record_property(p + "floor.golden.max_abs", float(np.max(np.abs(fb))))
        tot_diff += n_diff
        max_rel_all, max_abs_all = max(max_rel_all, rel), max(max_abs_all, float(d.max()))
        if n_fail:
            fails.append(f"record {r}: {n_fail} of {n} wet points exceed 2^-23 * max(|b|, |W_merc|); max |a-b| {d.max():.3g}")
    record_property("total_not_bit_identical", tot_diff)
    record_property("max_rel_to_scale_month", max_rel_all)
    record_property("max_abs_diff_month", max_abs_all)
    assert not fails, "; ".join(fails)
