"""G1.1 face_fluxes (tolerances.yaml P1.G1.1 face_fluxes; MERGE_SPEC v1.2, v1.4 K1-K2, v1.6 P3, v1.7 L1).

u, v (K, ny, nx) and flux_u = (u*e2u)*e3u, flux_v = (v*e1v)*e3v (float64, m^3/s) from face_velocities + face_fluxes on the
W10 crop files, vs the fixtures rec000 / rec010. Exact (abs = rel = 0), gated on every (k, j, i) of the raster; the
section-8 subsets are reported separately (count, max, median, p95) into the results 'extra'.
"""
import numpy as np
import pytest

import p1lib
from p1lib import p1_static  # noqa: F401  (fixtures)

ki = pytest.importorskip("parcels.kelp.interfaces")


def _report_flux_subsets(record_property, what, a, b, rec, kind):
    for sub in p1lib.SUBSETS:
        p1lib.report_subsets(record_property, f"{what}.{sub}", a, b, {sub: p1lib.face_points(sub, rec)[kind]})


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_face_velocities_vs_fixture(rec, p1_static, record_property):
    """u, v of the W10 crop files at record rec == fixture u, v on every point (float32 widened exactly, NaN -> 0, 0 at
    k >= face level); no NaN / inf; float64 (K2, L1)."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    u, v = ki.face_velocities(p1lib.W10["U"], p1lib.W10["V"], rec, converted_mesh)
    r = p1lib.rec(rec)
    for a, b, nm in ((u, r["u"], "u"), (v, r["v"], "v")):
        assert a.dtype == np.float64 and a.shape == b.shape == (p1lib.K, *p1_static["shape"])
        p1lib.check_no_nonfinite(a, f"fork {nm}")
        p1lib.exact(a, b, f"{nm}.rec{rec}", record_property)
    _report_flux_subsets(record_property, f"u.rec{rec}", u, r["u"], rec, "U")
    _report_flux_subsets(record_property, f"v.rec{rec}", v, r["v"], rec, "V")


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_fluxes_from_files_vs_fixture(rec, p1_static, record_property):
    """face_velocities + face_fluxes on the W10 files == fixture flux_u, flux_v on every point; land faces 0.0 (L1)."""
    converted_mesh = p1lib.get_mesh()
    p1lib.need_fixtures()
    u, v = ki.face_velocities(p1lib.W10["U"], p1lib.W10["V"], rec, converted_mesh)
    fu, fv = ki.face_fluxes(u, v, converted_mesh)
    r = p1lib.rec(rec)
    for a, b, nm in ((fu, r["flux_u"], "flux_u"), (fv, r["flux_v"], "flux_v")):
        assert a.dtype == np.float64 and a.shape == b.shape
        p1lib.check_no_nonfinite(a, f"fork {nm}")
        p1lib.exact(a, b, f"{nm}.rec{rec}", record_property)
    kk = np.arange(p1lib.K)[:, None, None]
    assert (fu[kk >= converted_mesh.face_levels_u[None]] == 0.0).all(), "flux_u not 0.0 on land faces"
    assert (fv[kk >= converted_mesh.face_levels_v[None]] == 0.0).all(), "flux_v not 0.0 on land faces"
    _report_flux_subsets(record_property, f"flux_u.rec{rec}", fu, r["flux_u"], rec, "U")
    _report_flux_subsets(record_property, f"flux_v.rec{rec}", fv, r["flux_v"], rec, "V")


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_face_fluxes_on_fixture_velocities(rec, p1_static, record_property):
    """face_fluxes alone (fixture u, v as input) == fixture flux_u, flux_v: isolates the two float64 products and their
    order (u*e2u)*e3u, (v*e1v)*e3v from the file reading."""
    converted_mesh = p1lib.get_mesh()
    r = p1lib.rec(rec)
    fu, fv = ki.face_fluxes(r["u"], r["v"], converted_mesh)
    p1lib.exact(fu, r["flux_u"], f"flux_u_from_fixture_u.rec{rec}", record_property)
    p1lib.exact(fv, r["flux_v"], f"flux_v_from_fixture_v.rec{rec}", record_property)


def test_face_fluxes_operation_order_random(p1_static, record_property):
    """flux = (u * width) * thickness, in this order, on random float64 u, v (the grouping u*(width*thickness) differs in
    the last bit for a measurable share of points), widths and thicknesses from the fixture (static.npz)."""
    converted_mesh = p1lib.get_mesh()
    s = p1_static
    rng = np.random.default_rng(20131001)
    shp = s["e3u"].shape
    kk = np.arange(p1lib.K)[:, None, None]
    wet_u, wet_v = kk < s["face_levels_U"][None], kk < s["face_levels_V"][None]     # land faces carry u = v = 0.0
    u = np.where(wet_u, rng.normal(size=shp) * 0.3, 0.0)
    v = np.where(wet_v, rng.normal(size=shp) * 0.3, 0.0)
    fu, fv = ki.face_fluxes(u, v, converted_mesh)
    ref_u = (u * s["e2u"][None]) * s["e3u"]
    ref_v = (v * s["e1v"][None]) * s["e3v"]
    alt_u = u * (s["e2u"][None] * s["e3u"])
    assert (ref_u != alt_u).any(), "test construction: the two groupings must differ somewhere"
    p1lib.exact(fu, ref_u, "random.flux_u", record_property)
    p1lib.exact(fv, ref_v, "random.flux_v", record_property)


def test_unit_east_face_flux_is_width_times_thickness(p1_static, record_property):
    """K1: a 1 m/s east face gives flux = e2u * e3u m^3/s (and a 1 m/s north face e1v * e3v); fixture widths."""
    converted_mesh = p1lib.get_mesh()
    s = p1_static
    kk = np.arange(p1lib.K)[:, None, None]
    one_u = (kk < s["face_levels_U"][None]).astype(np.float64)       # 1 m/s on wet faces, 0.0 on land faces
    one_v = (kk < s["face_levels_V"][None]).astype(np.float64)
    fu, _ = ki.face_fluxes(one_u, np.zeros_like(one_u), converted_mesh)
    _, fv = ki.face_fluxes(np.zeros_like(one_v), one_v, converted_mesh)
    p1lib.exact(fu, one_u * s["e2u"][None] * s["e3u"], "unit.flux_u", record_property)
    p1lib.exact(fv, one_v * s["e1v"][None] * s["e3v"], "unit.flux_v", record_property)
