"""G0.5b schema (tolerances.yaml P0.G0.5b; MERGE_SPEC section 4): variable names, dims, dtypes, attributes and the exact value
relations of the adapter output (the derived mesh file). Reference values come from the raw zgr / hgr and PROVENANCE.json.
No fork, kelp or adapter import."""
import json

import numpy as np
import pytest

from p0lib import (DERIVED, KRNG, assert_exact, hex64_in, nc, raw_hgr, raw_zgr, raw_zgr_1d, readme_hashes, require)

YX = ("y", "x")
HGR = [f"{p}{g}" for p in ("glam", "gphi") for g in "tuvf"] + [f"{p}{g}" for p in ("e1", "e2") for g in "tuvf"]
VARS = {"x": ("int32", ("x",)), "y": ("int32", ("y",)),
        **{n: ("float64", YX) for n in HGR},
        "mbathy": ("int16", YX), "mbathy_raw": ("int16", YX),
        "e3t_ps": ("float64", YX), "e3w_ps": ("float64", YX), "hdept": ("float64", YX), "hdepw": ("float64", YX),
        "e3t_1d": ("float64", ("z",)), "e3w_1d": ("float64", ("z",)), "gdept_1d": ("float64", ("z",)),
        "gdepw_1d": ("float64", ("z",)),
        "tmask": ("int8", ("z",) + YX), "bottom_level": ("int32", YX), "top_level": ("int32", YX),
        "e3t_0": ("float64", ("z",) + YX), "e3u_0": ("float64", ("z",) + YX), "e3v_0": ("float64", ("z",) + YX)}


def test_variables_dims_dtypes_no_fill(crop, record_property):
    c = crop
    problems = []
    with nc(c.mesh_path) as d:
        assert d.data_model.startswith("NETCDF4"), d.data_model
        assert d.dimensions["z"].size == KRNG and d.dimensions["y"].size == c.ny and d.dimensions["x"].size == c.nx
        assert "t" not in d.dimensions and "time_counter" not in d.dimensions, "no t dim (KELP squeezes)"
        for n, (dt, dims) in VARS.items():
            if n not in d.variables:
                problems.append(f"missing {n}")
                continue
            v = d[n]
            if v.dtype != np.dtype(dt):
                problems.append(f"{n}: dtype {v.dtype} != {dt}")
            if tuple(v.dimensions) != dims:
                problems.append(f"{n}: dims {v.dimensions} != {dims}")
            bad = [a for a in ("_FillValue", "scale_factor", "add_offset", "missing_value") if a in v.ncattrs()]
            if bad:
                problems.append(f"{n}: attributes {bad} are forbidden")
        record_property("variables", sorted(d.variables))
    assert not problems, "; ".join(problems)


def test_global_attributes(crop, record_property):
    c = crop
    a = {}
    with nc(c.mesh_path) as d:
        for k in d.ncattrs():
            a[k] = d.getncattr(k)
    assert a["VertCoord"] == "zps"
    for k, v in (("ln_zps", 1), ("IsfCav", 0), ("NFold", 0)):
        assert np.asarray(a[k]).dtype == np.int32 and int(a[k]) == v, f"{k}={a[k]!r} ({np.asarray(a[k]).dtype})"
    assert int(a["Iperio"]) == 0 and int(a["Jperio"]) == 0
    assert "NFtype" not in a
    assert a["contract"] == "MERGE_SPEC contract v0 (Phase 0)", a["contract"]
    assert a["crop_rule"] == "D-005 (amended 2026-11-20, east edge option a)", a["crop_rule"]
    assert int(a["orca_j0_1based"]) == c.ys + 1 and int(a["orca_i0_1based"]) == c.xs + 1
    assert [int(q) for q in np.ravel(a["orca_global_shape"])] == [3059, 4322]
    assert a["tool"] == "tools/make_kelp_mesh.py" and str(a["tool_git_commit"]).strip()
    rd = readme_hashes()
    assert a["source_hgr_sha256"] == rd["PSY4V3R1_mesh_hgr.nc"], "source_hgr_sha256 != ~/data/raw/README.md"
    assert a["source_zgr_sha256"] == rd["PSY4V3R1_mesh_zgr.nc"], "source_zgr_sha256 != ~/data/raw/README.md"
    for k in ("crop_rule4_n_landed", "crop_rule4_j_1based", "crop_rule4_i_1based", "crop_rule4_mbathy_raw"):
        assert k in a, f"missing attribute {k}"
    record_property("tool_git_commit", str(a["tool_git_commit"]))


def test_rule4_attributes_equal_provenance(crop_peru, record_property):
    c = crop_peru
    require(DERIVED / "PROVENANCE.json")
    prov = json.loads((DERIVED / "PROVENANCE.json").read_text())["crop_rule4_landed"]
    with nc(c.mesh_path) as d:
        n = int(d.getncattr("crop_rule4_n_landed"))
        j = np.atleast_1d(d.getncattr("crop_rule4_j_1based")).astype(int)
        i = np.atleast_1d(d.getncattr("crop_rule4_i_1based")).astype(int)
        m = np.atleast_1d(d.getncattr("crop_rule4_mbathy_raw")).astype(int)
        for k in ("crop_rule4_j_1based", "crop_rule4_i_1based", "crop_rule4_mbathy_raw"):
            assert np.asarray(d.getncattr(k)).dtype == np.int32, k
        assert np.asarray(d.getncattr("crop_rule4_n_landed")).dtype == np.int32
    assert n == len(prov) == len(j) == len(i) == len(m)
    assert j.tolist() == [int(e["j_1based"]) for e in prov] and i.tolist() == [int(e["i_1based"]) for e in prov]
    assert m.tolist() == [int(e["mbathy_raw"]) for e in prov], "attribute order must equal PROVENANCE.json"
    assert sorted(zip(j.tolist(), i.tolist(), m.tolist())) == sorted(
        (c.ys + int(r) + 1, c.xe + 1, int(c.raw_ext[r, c.nx - 1])) for r in c.R), "R attributes != R from the raw zgr"
    record_property("R_n", n)


def test_level_variables(crop, record_property):
    c = crop
    mb = c.mv("mbathy").astype(np.int64)
    mraw = c.mv("mbathy_raw").astype(np.int64)
    k = np.arange(KRNG)[:, None, None]
    assert np.array_equal(c.mv("tmask").astype(np.int64), (k < mb[None]).astype(np.int64)), "tmask != (k < bottom_level)"
    assert np.array_equal(c.mv("bottom_level").astype(np.int64), mb), "bottom_level != mbathy"
    assert np.array_equal(c.mv("top_level").astype(np.int64), (mb > 0).astype(np.int64)), "top_level != (bottom_level > 0)"
    assert np.array_equal(mraw, raw_zgr("mbathy", c.ys, c.ye, c.xs, c.xe).astype(np.int64)), "mbathy_raw != raw zgr mbathy"
    onR = np.zeros(mb.shape, bool)
    onR[c.R, c.nx - 1] = True
    assert (mb[onR] == 0).all() and (mraw[onR] > 0).all()
    assert np.array_equal(mb[~onR], mraw[~onR]), "mbathy != mbathy_raw outside R"
    assert (c.mv("tmask")[:, :, -1] == 0).all(), "last column must be all land"
    record_property("n_R", int(onR.sum()))
    assert int(mb.max()) <= KRNG and int(mb.min()) >= 0


def test_e3t_0_levels_and_raw_copies(crop, record_property):
    c = crop
    mb = c.mbathy
    k = np.arange(KRNG)[:, None, None]
    e3t, e1d = c.mv("e3t_0"), c.mv("e3t_1d")
    e3ps = c.mv("e3t_ps")
    bottom = (k == (mb - 1)[None]) & (mb > 0)[None]
    assert_exact(e3t, np.broadcast_to(e1d[:, None, None], e3t.shape), "e3t_0_is_e3t_1d", record_property, mask=~bottom)
    jj, ii = np.nonzero(mb > 0)
    assert_exact(e3t[mb[jj, ii] - 1, jj, ii], e3ps[jj, ii], "e3t_0_bottom_is_e3t_ps", record_property)
    # raw copies at every crop cell including R
    for n in ("e3t_ps", "e3w_ps", "hdept", "hdepw"):
        assert_exact(c.mv(n), raw_zgr(n, c.ys, c.ye, c.xs, c.xe), f"{n}_is_raw", record_property)
    # 1-D arrays are the raw e3t_0 / e3w_0 / gdept_0 / gdepw_0 renamed
    for mine, raw in (("e3t_1d", "e3t_0"), ("e3w_1d", "e3w_0"), ("gdept_1d", "gdept_0"), ("gdepw_1d", "gdepw_0")):
        assert_exact(c.mv(mine), raw_zgr_1d(raw), f"{mine}_is_raw_{raw}", record_property)
    # hgr copies and positivity
    for n in HGR:
        ref = raw_hgr(n, c.ys, c.ye, c.xs, c.xe)
        assert_exact(c.mv(n), ref, f"{n}_is_raw", record_property)
        if n.startswith(("e1", "e2")):
            assert (c.mv(n) > 0).all(), f"{n} must be > 0"
    # x, y
    assert np.array_equal(c.mv("x"), np.arange(c.xs + 1, c.xe + 2)) and np.array_equal(c.mv("y"), np.arange(c.ys + 1, c.ye + 2))


def test_e3t_ps_finite_positive_and_bounded(crop, record_property):
    """e3t_ps finite and > 0 at derived wet columns. mbathy < 49: e3t_ps <= e3t_1d[mbathy-1] * (1 + 1e-3) (mirrors KELP's 1e-3
    check). mbathy = 49 (deepest wet level, D-016): exact identity e3t_ps == hdepw - gdepw_1d[48] in float64 (abs 0, rel 0).
    mbathy > 49 is outside every case of the contract and fails."""
    c = crop
    mb = c.mbathy
    wet = mb > 0
    mw = mb[wet]
    ps = c.mv("e3t_ps")[wet]
    n_over = int((mw > 49).sum())
    assert n_over == 0, f"{n_over} derived wet columns with mbathy > 49 (values {sorted({int(q) for q in mw[mw > 49]})}): outside the contract (D-016: global max mbathy = 49)"
    hdepw = c.mv("hdepw").astype(np.float64)[wet]
    gw48 = float(raw_zgr_1d("gdepw_0").astype(np.float64)[48])
    shallow, deepest = mw < 49, mw == 49
    ub = c.mv("e3t_1d")[np.where(shallow, mw, 1) - 1] * (1 + 1e-3)
    dev = np.abs(ps.astype(np.float64) - (hdepw - gw48))[deepest]
    record_property("n_wet_columns", int(wet.sum()))
    record_property("n_branch_mbathy_lt_49", int(shallow.sum()))
    record_property("n_branch_mbathy_eq_49", int(deepest.sum()))
    record_property("n_ps_above_bound_mbathy_lt_49", int((ps > ub)[shallow].sum()))
    record_property("max_ratio_ps_over_e3t_1d_mbathy_lt_49", float((ps / (ub / (1 + 1e-3)))[shallow].max()) if shallow.any() else 0.0)
    record_property("n_identity_violations_mbathy_eq_49", int((dev != 0).sum()))
    record_property("max_abs_deviation_identity_m", float(dev.max()) if deepest.any() else 0.0)
    assert np.isfinite(ps).all() and (ps > 0).all(), "e3t_ps must be finite and > 0 at derived wet columns"
    assert (ps[shallow] <= ub[shallow]).all(), f"{int((ps > ub)[shallow].sum())} columns with mbathy < 49 and e3t_ps > e3t_1d[mbathy-1]*(1+1e-3)"
    assert (dev == 0).all(), f"{int((dev != 0).sum())} columns with mbathy = 49 where e3t_ps != hdepw - gdepw_1d[48] exactly (max |dev| {dev.max():.3e} m)"
