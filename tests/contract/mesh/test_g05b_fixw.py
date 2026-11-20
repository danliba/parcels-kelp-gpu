"""G0.5b e3t_full and column_depth_fixw (tolerances.yaml P0.G0.5b): adapter e3t_0 and column depth vs the Fix_W.ipynb cells 4-6
re-implementation (oracle/fixw_mesh.py, P0-T2) on the raw zgr, crop extended by one row north and one column east. No fork,
kelp or adapter import. Rule-4 cells R are excluded from value comparisons; the wet-set difference must be E_T exactly."""
import numpy as np

from p0lib import KRNG, assert_exact, assert_within, raw_zgr


def test_e3t_full_values_and_wet_sets(crop, fixw, record_property):
    c = crop
    e3f = fixw["e3t_full"][:, :c.ny, :c.nx]
    e3t = c.mv("e3t_0")
    mb, mraw = c.mbathy, c.mv("mbathy_raw").astype(np.int64)
    k = np.arange(KRNG)[:, None, None]
    wet_der = k < mb[None]
    fin = np.isfinite(e3f)
    # Fix_W non-NaN set == (k < mbathy_raw), whole extended field against the raw zgr
    ext_fin = np.isfinite(fixw["e3t_full"])
    assert np.array_equal(ext_fin, k < c.raw_ext[None]), "Fix_W wet set != (k < raw mbathy) on the extended crop"
    assert np.array_equal(fin, k < mraw[None]), "Fix_W wet set != (k < mbathy_raw)"
    # derived wet subset of Fix_W non-NaN; difference == E_T exactly
    assert not (wet_der & ~fin).any(), "derived wet cell where Fix_W is NaN"
    diff = fin & ~wet_der
    E = c.E_points()["T"]
    eT = np.zeros_like(diff)
    eT[E[:, 0], E[:, 1], E[:, 2]] = True
    assert np.array_equal(diff, eT), f"Fix_W-minus-derived wet set != E_T ({int(diff.sum())} vs {int(eT.sum())})"
    record_property("n_E_T_excluded_for_R", int(eT.sum()))
    record_property("n_R_columns", int(len(c.R)))
    assert_exact(e3t, e3f, "e3t_full", record_property, mask=wet_der)


def test_column_depth_vs_fixw_H_bottom(crop, fixw, record_property):
    c = crop
    H = fixw["H_bottom"]
    record_property("H_bottom_dtype", str(H.dtype))
    assert H.dtype == np.float64, f"H_bottom must be float64 (tolerance entry column_depth_fixw), got {H.dtype}"
    e3t, tm = c.mv("e3t_0"), c.mv("tmask").astype(np.float64)
    D = np.zeros((c.ny, c.nx), np.float64)
    for kk in range(KRNG):                                   # sequential in k
        D += e3t[kk] * tm[kk]
    wet = c.mbathy > 0
    assert_within(D, H[:c.ny, :c.nx], 1.0e-9, 0.0, "column_depth_fixw", record_property, mask=wet)
    onR = np.zeros((c.ny, c.nx), bool)
    onR[c.R, c.nx - 1] = True
    assert (D[onR] == 0.0).all(), "adapter column depth must be exactly 0 on R"
    if onR.any():
        assert (H[:c.ny, :c.nx][onR] > 0).all(), "Fix_W H_bottom must be > 0 on R (it uses the raw mbathy)"
    assert (D[~wet] == 0.0).all()
    record_property("n_R_excluded", int(onR.sum()))
