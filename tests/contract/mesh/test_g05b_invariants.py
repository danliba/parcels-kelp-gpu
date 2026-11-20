"""G0.5b column_depth_vs_hdepw, ocean_volume, hdept_hdepw_brackets (tolerances.yaml P0.G0.5b): adapter-independent invariants against
the raw bathymetry (hdept, hdepw) and the raw 1-D reference depths. R excluded from adapter comparisons, included in the
raw-only brackets (mbathy_raw)."""
import numpy as np
import pytest

from p0lib import KRNG, assert_within, raw_hgr, raw_zgr, raw_zgr_1d, stats


def column_depth(c):
    e3t, tm = c.mv("e3t_0"), c.mv("tmask").astype(np.float64)
    D = np.zeros((c.ny, c.nx), np.float64)
    for k in range(KRNG):
        D += e3t[k] * tm[k]
    return D


def test_column_depth_vs_hdepw(crop, record_property):
    c = crop
    D = column_depth(c)
    hdepw = raw_zgr("hdepw", c.ys, c.ye, c.xs, c.xe)
    mb = c.mbathy
    wet = mb > 0
    e1d = c.mv("e3t_1d")
    e3ps = c.mv("e3t_ps")
    partial = wet & (e3ps < e1d[np.maximum(mb - 1, 0)] * (1 - 1e-4))
    subsets = {"all": wet, "coast": c.coast() & wet, "partial_bottom": partial}
    fails = []
    for name, m in subsets.items():
        record_property(f"{name}.n_columns", int(m.sum()))
        try:
            assert m.any(), "empty subset"
            assert_within(D, hdepw, 1.0, 1.0e-3, f"hdepw.{name}", record_property, mask=m)
        except AssertionError as e:
            fails.append(f"{name}: {e}")
    onR = np.zeros(mb.shape, bool)
    onR[c.R, c.nx - 1] = True
    record_property("n_R_excluded", int(onR.sum()))
    assert not fails, "; ".join(fails)


def test_ocean_volume(crop, record_property):
    c = crop
    el = c.element()
    mb = c.mbathy
    wet = (mb > 0) & el
    e1t = raw_hgr("e1t", c.ys, c.ye, c.xs, c.xe)
    e2t = raw_hgr("e2t", c.ys, c.ye, c.xs, c.xe)
    hdepw = raw_zgr("hdepw", c.ys, c.ye, c.xs, c.xe)
    area = e1t * e2t
    D = column_depth(c)
    v_ad = float((area * D)[el].sum())                         # tmask already zero on land and R
    v_bathy = float((area * hdepw)[wet].sum())
    rel = abs(v_ad - v_bathy) / abs(v_bathy)
    shallow = wet & (hdepw < 1060.0)
    onR = np.zeros(mb.shape, bool)
    onR[c.R, c.nx - 1] = True
    record_property("V_adapter_m3", v_ad)
    record_property("V_bathy_m3", v_bathy)
    record_property("rel_diff", rel)
    record_property("share_volume_columns_shallower_1060m", float((area * hdepw)[shallow].sum() / v_bathy))
    record_property("V_raw_over_R_m3_informative", float((area * hdepw)[onR].sum()))
    record_property("n_R_excluded", int(onR.sum()))
    assert rel <= 1.0e-3, f"ocean volume differs by {rel:.3e} relative (limit 1e-3): adapter {v_ad:.6e} vs bathymetry {v_bathy:.6e}"


def test_hdept_hdepw_brackets_raw_part(crop, record_property):
    """Raw zgr only (mbathy_raw, R included): gdepw[m-1]-s <= hdepw; hdepw <= gdepw[m]+s for m < 49 only; at m = 49 (D-016)
    the exact identity e3t_ps == hdepw - gdepw_1d[48] (abs 0, rel 0) replaces the upper bracket; gdepw[m-1]-s <= hdept <= hdepw+s.
    m > 49 is outside every case of the contract and fails."""
    c = crop
    m = c.mv("mbathy_raw").astype(np.int64)
    assert np.array_equal(m, c.lev_t_raw), "mbathy_raw != raw zgr mbathy"
    gw = raw_zgr_1d("gdepw_0").astype(np.float64)
    hdepw = raw_zgr("hdepw", c.ys, c.ye, c.xs, c.xe).astype(np.float64)
    hdept = raw_zgr("hdept", c.ys, c.ye, c.xs, c.xe).astype(np.float64)
    ps = raw_zgr("e3t_ps", c.ys, c.ye, c.xs, c.xe).astype(np.float64)
    wet = m > 0
    n_over = int((m > 49).sum())
    assert n_over == 0, f"{n_over} raw wet columns with mbathy_raw > 49 (values {sorted({int(q) for q in m[m > 49]})}): outside the contract (D-016: global max mbathy = 49)"
    mm = np.where(wet, m, 1)
    s = 1.0 + 1.0e-3 * hdepw
    top, bot = gw[mm - 1], gw[np.minimum(mm, 49)]
    shallow, deepest = wet & (m < 49), wet & (m == 49)
    ident = np.where(deepest, ps - (hdepw - gw[48]), 0.0)
    viol = {
        "hdepw_below_top": wet & (hdepw < top - s),
        "hdepw_above_bottom_m_lt_49": shallow & (hdepw > bot + s),
        "e3t_ps_identity_m_eq_49": deepest & (ident != 0),
        "hdept_below_top": wet & (hdept < top - s),
        "hdept_above_hdepw": wet & (hdept > hdepw + s),
        "nonfinite": wet & ~(np.isfinite(hdepw) & np.isfinite(hdept)),
    }
    for k, v in viol.items():
        record_property(f"raw.{k}", int(v.sum()))
    record_property("raw.n_columns_incl_R", int(wet.sum()))
    record_property("raw.n_m_lt_49", int(shallow.sum()))
    record_property("raw.n_m_eq_49", int(deepest.sum()))
    record_property("raw.max_identity_abs_dev_m", float(np.abs(ident).max()))
    record_property("raw.max_hdepw_above_bottom_m_lt_49", float(np.max((hdepw - bot)[shallow])) if shallow.any() else 0.0)
    record_property("raw.max_top_above_hdepw_m", float(np.max((top - hdepw)[wet])))
    bad = {k: int(v.sum()) for k, v in viol.items() if v.any()}
    assert not bad, f"bracket violations: {bad}"


def test_hdept_bracket_adapter_part(crop, record_property):
    """Adapter part at derived wet columns (R excluded): zw[m-1] - s <= hdept, zw = r_[0, cumsum(e3t_1d)]."""
    c = crop
    mb = c.mbathy
    wet = mb > 0
    zw = np.r_[0.0, np.cumsum(c.mv("e3t_1d").astype(np.float64))]
    hdept = c.mv("hdept").astype(np.float64)
    hdepw = raw_zgr("hdepw", c.ys, c.ye, c.xs, c.xe).astype(np.float64)
    s = 1.0 + 1.0e-3 * hdepw
    top = zw[np.maximum(mb - 1, 0)]
    gap = (top - s - hdept)[wet]
    record_property("adapter.n_columns", int(wet.sum()))
    record_property("adapter.max_violation_m", float(gap.max()))
    assert (hdept[wet] >= top[wet] - s[wet]).all(), f"{int((gap > 0).sum())} columns with hdept above the adapter's bottom-cell top"
