"""G6.3 sun times: host function and sun table (tolerances.yaml P6.G6.3 sun_times; MERGE_SPEC v1.88 SN1, SN2, SN4).
DRAFT (P6-T2a2), not frozen.

Reference: fixture F-SUN (oracle-keeper, Meeus-based NOAA Solar Calculator, independent of the fork), read from
P6_FIXTURE_ROOT/sun/sun_reference.npz (arrays (point, date, solar day k in {d-1, d, d+1}), s since the clock origin
2013-10-01T12:00 UTC; points = the derived-mesh T points (0,0), (0,372), (389,0), (389,372), (195,186); dates = the
first of each month of 2013; zenith 90.833 deg main, 90.0 deg extra). The tolerance (abs 120 s) is read from
tolerances.yaml (approved, D-270 F4, set before data).

CONTRACT GAPS noticed (reported, not chased): SN1 says "12 dates of a year" and the fixture holds the first of each
month of 2013 (the tolerance text says so); `sun_table` takes a `ConvertedMesh`, which holds glamf / gphif but no
glamt / gphit, yet SN2 evaluates at (glamt, gphit) of the T cells: the tests read glamt / gphit from the derived mesh
file with netCDF4 for the comparison and leave to the implementation where it gets them.
"""
from __future__ import annotations

import datetime

import netCDF4
import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as B

ZENITH = 90.833


def _ref():
    p2lib.need(B.SUN_DIR / "sun_reference.npz", what="F-SUN fixture")
    with np.load(B.SUN_DIR / "sun_reference.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _date(ymd) -> datetime.date:
    return datetime.date(int(ymd[0]), int(ymd[1]), int(ymd[2]))


def test_sn1_host_times_vs_the_independent_reference(record_property):
    """P6.G6.3 sun_times (abs 120 s, set before data): `solar_event_times` at the 5 box points on the 12 first-of-month
    dates of 2013, the three solar days d - 1, d, d + 1 (the function of date d + (k - 1) shifted by the date's UTC midnight
    and by (k - 1) * 86400 s, as SN2 does), sunrise and sunset, zenith 90.833 and 90.0: max abs(host - reference)."""
    tol = B.tolerance("sun_times")
    assert float(tol["abs"]) == 120.0 and float(tol["rel"]) == 0.0
    r = _ref()
    lat, lon = r["point_lat"].astype(np.float64), r["point_lon"].astype(np.float64)
    worst = {}
    for zname, zen, srk, ssk in (("z90.833", ZENITH, "sunrise_s", "sunset_s"),
                                 ("z90.0", 90.0, "sunrise_zenith90_s", "sunset_zenith90_s")):
        dmax = 0.0
        for d, ymd in enumerate(r["date_ymd"]):
            date0 = _date(ymd)
            for k in (0, 1, 2):
                date_k = date0 + datetime.timedelta(days=k - 1)
                sr, ss = bi.solar_event_times(lat, lon, date_k, zen)
                assert sr.shape == lat.shape and ss.shape == lat.shape and sr.dtype == np.float64
                shift = float(r["date_s0"][d]) + (k - 1) * 86400.0
                dmax = max(dmax, float(np.max(np.abs(sr + shift - r[srk][:, d, k]))),
                           float(np.max(np.abs(ss + shift - r[ssk][:, d, k]))))
        worst[zname] = dmax
        record_property(f"max_abs_s_{zname}", dmax)
        assert dmax <= float(tol["abs"]), f"{zname}: max abs difference {dmax:.1f} s > {tol['abs']} s"


def test_sn1_fsun_points_and_dates_are_the_contract_ones():
    """SN1 (precision 2026-12-17, P6-T1g, D-276 Q5): the reference points are the derived-mesh T points (0, 0), (0, nx - 1),
    (ny - 1, 0), (ny - 1, nx - 1), (ny // 2, nx // 2), their coordinates are glamt / gphit of the derived mesh file, and the 12
    dates are the first day of each month of 2013 (so the comparison above covers what the contract names)."""
    r = _ref()
    glamt, gphit = _t_cell_lonlat()
    ny, nx = glamt.shape
    want = [(0, 0), (0, nx - 1), (ny - 1, 0), (ny - 1, nx - 1), (ny // 2, nx // 2)]
    got = [(int(j), int(i)) for j, i in zip(r["point_j"], r["point_i"])]
    assert got == want, f"F-SUN points {got} are not the corners and centre {want}"
    assert np.array_equal(r["point_lat"], gphit[r["point_j"], r["point_i"]]), "F-SUN latitudes are not gphit of the derived mesh"
    assert np.array_equal(r["point_lon"], glamt[r["point_j"], r["point_i"]]), "F-SUN longitudes are not glamt of the derived mesh"
    dates = [tuple(int(x) for x in ymd) for ymd in r["date_ymd"]]
    assert dates == [(2013, m, 1) for m in range(1, 13)], f"F-SUN dates {dates} are not the first of each month of 2013"
    # the host function is defined at exactly these points and dates: finite sunrise < sunset at each of the 12 dates
    for ymd in dates:
        sr, ss = bi.solar_event_times(r["point_lat"], r["point_lon"], datetime.date(*ymd), ZENITH)
        assert sr.shape == ss.shape == (5,) and np.isfinite(sr).all() and np.isfinite(ss).all() and (ss > sr).all(), ymd


def test_sn1_east_positive_longitude_and_nan_and_polar_refusal():
    """SN1: longitude degrees EAST positive on the UTC date (a point 90 deg further east has its sun events about 6 h
    earlier); NaN input -> NaN output at that point only; a finite point without sunrise or sunset (|arccos argument| > 1:
    lat 89 N at the June solstice) -> ValueError naming the point and the date."""
    date = datetime.date(2013, 3, 21)
    lat = np.array([0.0, 0.0, np.nan, 10.0])
    lon = np.array([0.0, 90.0, 0.0, np.nan])
    sr, ss = bi.solar_event_times(lat, lon, date, ZENITH)
    assert 5.5 * 3600 < sr[0] - sr[1] < 6.5 * 3600, "90 deg east must sunrise about 6 h earlier in UTC"
    assert np.isfinite(sr[:2]).all() and np.isnan(sr[2:]).all() and np.isnan(ss[2:]).all()
    with pytest.raises(ValueError) as ei:
        bi.solar_event_times(np.array([5.0, 89.0]), np.array([0.0, 0.0]), datetime.date(2013, 6, 21), ZENITH)
    assert "2013-06-21" in str(ei.value)


def _t_cell_lonlat():
    with netCDF4.Dataset(str(p2lib.PERU_MESH)) as ds:
        glamt = np.array(ds["glamt"][:], np.float64)
        gphit = np.array(ds["gphit"][:], np.float64)
    return glamt, gphit


def test_sn2_sun_table_shape_dry_nan_and_reference_cells(record_property):
    """SN2 / sun_times: `sun_table(mesh, date, zenith, t_date_start)`: float64 (3, ny, nx) sunrise and sunset for the
    solar days d - 1, d, d + 1 (s since the clock origin), NaN at dry cells (nlev == 0) and finite at wet cells; at the
    wet F-SUN points the values equal the reference within sun_times abs; consecutive solar days differ by one day within
    the same tolerance; wet cells follow their own (glamt, gphit): a random sample equals `solar_event_times` there."""
    tol = float(B.tolerance("sun_times")["abs"])
    r = _ref()
    m = B.mesh()
    d = 9                                                     # 2013-10-01
    date = _date(r["date_ymd"][d])
    assert date == datetime.date(2013, 10, 1)
    t0 = float(r["date_s0"][d])
    tab = bi.sun_table(m, date, ZENITH, t0)
    assert tab.date_utc == date
    ny, nx = m.nlev.shape
    for arr in (tab.sunrise, tab.sunset):
        assert arr.shape == (3, ny, nx) and arr.dtype == np.float64
        assert np.array_equal(np.isnan(arr), np.broadcast_to(m.nlev == 0, arr.shape)), "NaN exactly at dry cells"
    wet = m.nlev > 0
    assert (tab.sunset[:, wet] > tab.sunrise[:, wet]).all()
    pts = [(int(j), int(i), p) for p, (j, i) in enumerate(zip(r["point_j"], r["point_i"]))]
    n_checked, dmax = 0, 0.0
    for j, i, p in pts:
        if m.nlev[j, i] == 0:
            continue
        n_checked += 1
        for k in (0, 1, 2):
            dmax = max(dmax, abs(float(tab.sunrise[k, j, i]) - float(r["sunrise_s"][p, d, k])),
                       abs(float(tab.sunset[k, j, i]) - float(r["sunset_s"][p, d, k])))
    assert n_checked >= 1, "no F-SUN point is wet (the centre (195, 186) must be)"
    record_property("max_abs_s", dmax)
    assert dmax <= tol
    day_step = np.abs((tab.sunrise[1:, wet] - tab.sunrise[:-1, wet]) - 86400.0)
    assert float(day_step.max()) <= tol, "solar days k and k + 1 must be one day apart"
    glamt, gphit = _t_cell_lonlat()
    rng = np.random.default_rng(6204)
    jj, ii = np.nonzero(wet)
    pick = rng.choice(len(jj), size=300, replace=False)
    lat, lon = gphit[jj[pick], ii[pick]], glamt[jj[pick], ii[pick]]
    for k in (0, 1, 2):
        sr, ss = bi.solar_event_times(lat, lon, date + datetime.timedelta(days=k - 1), ZENITH)
        shift = t0 + (k - 1) * 86400.0
        assert float(np.max(np.abs(tab.sunrise[k, jj[pick], ii[pick]] - (sr + shift)))) <= tol
        assert float(np.max(np.abs(tab.sunset[k, jj[pick], ii[pick]] - (ss + shift)))) <= tol
    assert float(np.ptp(tab.sunrise[1, jj[pick], ii[pick]])) > 3600.0, "per-cell coordinates: sunrise varies across the box"
