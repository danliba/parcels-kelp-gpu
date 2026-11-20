"""G0.5 mesh_horizontal, mesh_vertical_kelp, mesh_kelp_load (tolerances.yaml P0.G0.5): the derived mesh as read by KELP's own
reader (orchestra/bin/run-oracle subprocess, tests/contract/kelp_dump.py) vs the RAW hgr / zgr at the same global cells.
Exact equality (abs = rel = 0). SKIPs while the derived data are absent."""
import numpy as np
import pytest

from p0lib import raw_hgr, raw_zgr, raw_zgr_1d


def _eq(a, b, what, record_property):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    assert a.shape == b.shape, f"{what}: shape {a.shape} != {b.shape}"
    bad = ~((a == b) | (np.isnan(a) & np.isnan(b)))
    record_property(f"{what}.n_compared", int(a.size))
    record_property(f"{what}.n_fail", int(bad.sum()))
    d = np.abs(a - b)
    record_property(f"{what}.max_abs_diff", float(np.nanmax(d)) if d.size else 0.0)
    assert not bad.any(), f"{what}: {int(bad.sum())} of {a.size} points differ (first {np.argwhere(bad)[:3].tolist()})"


@pytest.fixture(scope="module")
def info(kelp_mesh):
    assert kelp_mesh["info"]["ok"], f"KELP could not load the derived mesh:\n{kelp_mesh['info'].get('error')}"
    return kelp_mesh["info"]


def test_mesh_horizontal_raster_vs_raw_hgr(crop, kelp_mesh, info, record_property):
    c = crop
    for nm in ("glamt", "gphit", "e1t", "e2t", "e2u", "e1v"):
        ref = raw_hgr(nm, c.ys, c.ye, c.xs, c.xe)
        _eq(kelp_mesh[f"raster_{nm}"], ref, f"horizontal.{nm}", record_property)


def test_mesh_horizontal_F_points_vs_raw_hgr(crop, kelp_mesh, info, record_property):
    """Mesh.nodes_lon/lat at the four corners of every element = raw glamf/gphif at the same global cell."""
    c = crop
    ej, ei = kelp_mesh["elem_ji"][:, 0], kelp_mesh["elem_ji"][:, 1]
    assert len(ej) > 0 and ej.min() >= 1 and ei.min() >= 1 and ej.max() <= c.ny - 1 and ei.max() <= c.nx - 1, \
        "elements cover crop rows 1..ny-1 and columns 1..nx-1 only (MERGE_SPEC C4)"
    glamf = raw_hgr("glamf", c.ys, c.ye, c.xs, c.xe)
    gphif = raw_hgr("gphif", c.ys, c.ye, c.xs, c.xe)
    for q in range(4):
        fj, fi = kelp_mesh[f"F{q}_j"], kelp_mesh[f"F{q}_i"]
        assert fj.min() >= 0 and fi.min() >= 0 and fj.max() < c.ny and fi.max() < c.nx
        _eq(kelp_mesh[f"F{q}_lon"], glamf[fj, fi], f"horizontal.F{q}_lon", record_property)
        _eq(kelp_mesh[f"F{q}_lat"], gphif[fj, fi], f"horizontal.F{q}_lat", record_property)


def test_mesh_vertical_kelp(crop, kelp_mesh, info, record_property):
    c = crop
    mb = c.mbathy
    el = c.element()
    # derived mbathy at element cells (0 on the frame row/column in KELP's raster)
    nl = np.asarray(kelp_mesh["nlev_raster"]).astype(np.int64)
    assert nl.shape == mb.shape
    assert np.array_equal(nl[el], mb[el]), "KELP nlev raster != derived mbathy at element cells"
    assert (nl[~el] == 0).all(), "KELP raster is 0 on the frame row/column"
    # mesh mbathy_raw vs raw; mbathy == mbathy_raw outside R
    raw = raw_zgr("mbathy", c.ys, c.ye, c.xs, c.xe).astype(np.int64)
    mraw = c.mv("mbathy_raw").astype(np.int64)
    assert np.array_equal(mraw, raw), "mbathy_raw != raw zgr mbathy"
    onR = np.zeros(mb.shape, bool)
    onR[c.R, c.nx - 1] = True
    assert (mb[onR] == 0).all()
    assert np.array_equal(mb[~onR], mraw[~onR])
    record_property("n_R_columns", int(onR.sum()))
    # zw
    zw_ref = np.r_[0.0, np.cumsum(raw_zgr_1d("e3t_0").astype(np.float64))]
    _eq(kelp_mesh["zw"], zw_ref, "vertical.zw", record_property)
    # bottom-cell thickness at derived wet element columns (R is land and excluded by mb > 0)
    wet = (mb > 0) & el
    e3ps = raw_zgr("e3t_ps", c.ys, c.ye, c.xs, c.xe)
    _eq(np.asarray(kelp_mesh["e3b"])[wet], e3ps[wet], "vertical.e3b", record_property)
    # area
    e1t = raw_hgr("e1t", c.ys, c.ye, c.xs, c.xe)
    e2t = raw_hgr("e2t", c.ys, c.ye, c.xs, c.xe)
    _eq(np.asarray(kelp_mesh["area"])[el], (e1t * e2t)[el], "vertical.area", record_property)


def test_mesh_kelp_load(crop, kelp_mesh, info, record_property):
    c = crop
    assert "partial bottom cells (e3t_0, e3u_0, e3v_0)" in kelp_mesh["log"], kelp_mesh["log"][-1500:]
    assert info["zps_refusal"] in (None, "None"), f"KELP zps refusal: {info['zps_refusal']}"
    lab = str(info["layout_label"]).lower()
    # KELP's label for a regional crop reads "no fold; unjoined raster edges (open where wet): S, N, E, W" (no halo, no fold)
    assert "no fold" in lab and "halo" not in lab and "periodic" not in lab and "joined" in lab, f"layout label {info['layout_label']!r}"
    assert str(info["layout_fold"]).lower() in ("none", "", "false"), f"fold {info['layout_fold']!r}"
    assert not info["layout_periodic"]
    assert np.asarray(kelp_mesh["zw"]).shape[0] == 51, "50 levels (zw has 51 interfaces)"
    fl = np.asarray(kelp_mesh["face_levels_U"])
    assert (fl[:, -1] == 0).all(), "KELP U face levels of the crop's last column must all be 0 (rule 4: closed wall)"
    record_property("layout_label", str(info["layout_label"]))
