"""G1.4c, the Wc gate on the CPU (tolerances.yaml P5c.G1.4c; MERGE_SPEC v1.81 WC1-WC9, WC12; D-248, D-249, D-254).

The run path's record W, `build_record_velocity(ds, r, mesh, cfg).w` with cfg = resolve_run_config({"mesh_path": <derived mesh>})
(no W keys, asserted to resolve to (CONTINUITY, FIXW)), for the M31 records r = 0..30 (ds: nemo_to_sgrid of the M31 grid_U / grid_V
crops, fillna(0.0), as the stock script builds it), is compared with the month golden of the human's Fix_W notebook,
ref = -float64(W_fixed) of ~/data/golden/p1/fixw/W_2013-10fc_peru.nc (positive down, m/s):
  WC4  abs(W[r, 0, j, i]) <= abs (0) at every wet column;
  WC5  abs(W[r, k, j, i]) <= abs (0) at every k >= nlev, every column (land included);
  WC6  abs(W - ref) <= abs + rel * abs(ref) at every point of E (columns of C = C_wet without X-R4E, 0 <= k < nlev);
  WC7 / WC8 (1)  X-R4E = {(111..117, 371)} derived from the rule-4 set R; every X-R4E column differs by more than abs on every record;
  WC8 (2)  the residual W of the same records fails the surface bound and the equality bound on every record.
All numbers (W, differences, tolerances) are in m/s. Tolerances are read from tolerances.yaml P5c.G1.4c; none is typed here.
Records are built and the golden is read ONE RECORD AT A TIME (3.6 GB file); one pass over the 31 records serves every test
(cached function, not a fixture, so that a failure inside it is a test FAILURE). A missing golden, crop or mesh is a FAIL, never a skip.
The golden is read, never written or regenerated. Reported (record_property): WC9's items.
"""
import functools
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p1lib
import p2lib
import parcels.gpu.interfaces as gi
import parcels.kelp.interfaces as ki
import parcels.kelp.run.interfaces as ri

NREC = 31
K = p1lib.K
GATE = "G1.4c"
GOLDEN = p1lib.FIXW_DIR / "W_2013-10fc_peru.nc"
W31 = p0lib.forcing_paths("m31")
MESH_PATH = p1lib.PERU_MESH
X_R4E = [(j, 371) for j in range(111, 118)]
N_CWET, N_C = 121_243, 121_236
ALPHA = 0.37


def _need(*paths, what):
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        pytest.fail(f"{what} missing: {missing[0]}", pytrace=False)


@functools.cache
def _tolerances():
    import yaml
    text = (p0lib.REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text()
    return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))["P5c"]


def _tol(entry, gate=GATE):
    return _tolerances()[gate][entry]


def _abs_e():
    t = _tol("wc_equals_w_fixed")
    assert t["rel"] == 0, "rel of wc_equals_w_fixed must be 0 (OPEN-120 (a))"
    return float(t["abs"])


# ------------------------------------------------------------------------------------------------- static inputs
@functools.cache
def _static():
    """Mesh, default config and the point sets of WC3 / WC7 (a cached function: a stub's NotImplementedError is a FAILURE)."""
    _need(MESH_PATH, GOLDEN, *W31.values(), what="derived mesh / M31 crop / month golden")
    mesh = ki.convert_mesh(MESH_PATH)
    nlev = np.asarray(mesh.nlev)
    ny, nx = nlev.shape
    mf = p1lib.mesh_file()
    mb, mr = mf["mbathy"], mf["mbathy_raw"]
    rule4 = (mr > 0) & (mb == 0)                      # R: the rule-4 landed cells (raw wet, derived land)
    wet = nlev > 0                                    # C_wet
    east = np.zeros_like(rule4)
    east[:, :-1] = rule4[:, 1:]
    xr4e = np.zeros_like(wet)
    xr4e[:, nx - 2] = (wet & east)[:, nx - 2]
    cmask = wet & ~xr4e                               # C
    kk = np.arange(K + 1)[:, None, None]
    e_pts = (kk[:K] < nlev[None]) & cmask[None]       # E, (K, ny, nx)
    floor_pts = kk >= nlev[None]                      # every k >= nlev, every column (K+1, ny, nx)
    cfg = ri.resolve_run_config({"mesh_path": str(MESH_PATH)})
    xj, xi = np.nonzero(xr4e)
    return dict(mesh=mesh, nlev=nlev, wet=wet, rule4=rule4, xr4e=xr4e, xj=xj, xi=xi, cmask=cmask, e_pts=e_pts,
                floor_pts=floor_pts, cfg=cfg, mbathy_raw=mr, partial=p1lib.partial_bottom_columns(mf) & wet)


@functools.cache
def _ds():
    """nemo_to_sgrid dataset of the M31 grid_U / grid_V crops, fillna(0.0) (the stock script's construction; about 2 GB)."""
    import xarray as xr
    import parcels
    m = xr.open_dataset(MESH_PATH)
    coords = xr.Dataset({"glamf": m.glamf, "gphif": m.gphif}, coords={"depthw": ("depthw", m.gdepw_1d.values)})

    def load(kind, var):
        return xr.open_dataset(W31[kind])[var].fillna(0.0)
    return parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty")}, coords=coords)


def _record_w(r, cfg):
    rv = ri.build_record_velocity(_ds(), r, _static()["mesh"], cfg)
    return rv.w


def _ref(d, r):
    """ref = -float64(W_fixed[r]), (K, ny, nx), positive down; NaN where the golden is NaN. d: an open netCDF4 dataset, no masking."""
    return -np.asarray(d["W_fixed"][r]).astype(np.float64)


# ------------------------------------------------------------------------------------------------- preconditions (WC2, WC3, WC7)
@functools.cache
def _preconditions():
    """Facts and a list of problems; every precondition is a FAIL (never a skip) if not met."""
    s = _static()
    import netCDF4
    problems, facts = [], {}
    with p0lib.nc(GOLDEN) as g:
        n = g.dimensions["time_counter"].size
        facts["n_golden_records"] = int(n)
        if n != NREC or g["W_fixed"].shape != (NREC, K, *s["nlev"].shape) or g["W_fixed"].dtype != np.float32:
            problems.append(f"golden W_fixed {g['W_fixed'].dtype} {g['W_fixed'].shape}, wanted float32 ({NREC}, {K}, {s['nlev'].shape})")
        tg = g["time_counter"]
        times_g = netCDF4.num2date(np.asarray(tg[:]), tg.units, getattr(tg, "calendar", "standard"))
        mbg = np.asarray(g["mbathy_raw"][...]).astype(np.int64)
        r0 = np.asarray(g["W_fixed"][0, 0])
        ref0 = _ref(g, 0)
    facts["ref_rec0_k0_bitwise_minus_golden"] = bool(np.array_equal(ref0[0].view(np.uint64), (-r0.astype(np.float64)).view(np.uint64)))
    if not facts["ref_rec0_k0_bitwise_minus_golden"]:
        problems.append("ref[0, 0] != -W_fixed[0, 0] bitwise")
    for kind in "UV":
        with p0lib.nc(W31[kind]) as d:
            tv = d["time_counter"]
            times_f = netCDF4.num2date(np.asarray(tv[:]), tv.units, getattr(tv, "calendar", "standard"))
        if len(times_f) < NREC or list(times_g) != list(times_f[:NREC]):
            problems.append(f"golden time_counter != M31 grid_{kind} record times")
    mr = s["mbathy_raw"].astype(np.int64)
    if not np.array_equal(mbg, mr):
        problems.append("golden mbathy_raw != derived mesh mbathy_raw")
    nlev, wet, r4 = s["nlev"].astype(np.int64), s["wet"], s["rule4"]
    n_bad = int((wet & ~r4 & (nlev != mr)).sum())
    facts["n_wet_columns_nlev_ne_mbathy_raw_outside_R"] = n_bad
    if n_bad:
        problems.append(f"nlev != mbathy_raw at {n_bad} wet columns outside R")
    facts.update(n_c_wet=int(wet.sum()), n_c=int(s["cmask"].sum()), n_x_r4e=int(s["xr4e"].sum()), n_rule4=int(r4.sum()))
    if facts["n_c_wet"] != N_CWET or facts["n_c"] != N_C:
        problems.append(f"C_wet {facts['n_c_wet']} (want {N_CWET}), C {facts['n_c']} (want {N_C})")
    derived = sorted(zip(s["xj"].tolist(), s["xi"].tolist()))
    facts["x_r4e"] = derived
    if derived != X_R4E:
        problems.append(f"X-R4E derived from R is {derived}, not {X_R4E}")
    return facts, problems


def _pre_or_fail():
    facts, problems = _preconditions()
    if problems:
        pytest.fail("WC2 / WC3 / WC7 preconditions: " + "; ".join(problems), pytrace=False)
    return facts


# ------------------------------------------------------------------------------------------------- the month pass
def _compare(W, ref, s, abs_e):
    """Statistics of one record (WC4-WC9). W (K+1, ny, nx), ref (K, ny, nx), both float64 positive down, m/s."""
    nlev, wet, c, e = s["nlev"], s["wet"], s["cmask"], s["e_pts"]
    out = {}
    out["w_nonfinite"] = int((~np.isfinite(W)).sum())
    surf = np.abs(W[0][wet])
    out["surf_max"], out["surf_n_nonzero"] = float(np.max(surf)), int((surf != 0).sum())
    fl = np.abs(W[s["floor_pts"]])
    out["floor_max"], out["floor_n_nonzero"], out["floor_n"] = float(np.max(fl)), int((fl != 0).sum()), int(fl.size)
    at_nlev = np.abs(np.take_along_axis(W, nlev[None].astype(np.intp), 0)[0])
    out["floor_nlev_max"] = float(at_nlev[wet].max())
    out["floor_nlev_partial_bottom_max"] = float(at_nlev[s["partial"]].max())
    out["ref_nonfinite_E"] = int((~np.isfinite(ref) & e).sum())
    ok = e & np.isfinite(ref) & np.isfinite(W[:K])
    out["w_nonfinite_E"] = int((e & ~np.isfinite(W[:K])).sum())
    diff = np.where(ok, np.abs(W[:K] - ref), 0.0)
    kmax = np.unravel_index(int(np.argmax(diff)), diff.shape)
    out["diff_max"], out["diff_argmax_kji"] = float(diff[kmax]), [int(x) for x in kmax]
    out["n_above_abs_over_3"] = int((diff > abs_e / 3).sum())
    out["n_above_abs"] = int((diff > abs_e).sum())
    colmax = diff.max(axis=0)[c]
    out["colmax_median"], out["colmax_p95"] = float(np.median(colmax)), float(np.percentile(colmax, 95))
    xj, xi = s["xj"], s["xi"]
    kk = np.arange(K)[:, None]
    xm = kk < nlev[xj, xi][None]
    xd = np.abs(W[:K, xj, xi] - ref[:, xj, xi])
    xd = np.where(xm, xd, 0.0)
    out["x_nonfinite"] = int((xm & ~np.isfinite(np.abs(W[:K, xj, xi] - ref[:, xj, xi]))).sum())
    out["x_colmax"] = [float(v) for v in np.where(np.isnan(xd), np.inf, xd).max(axis=0)]
    mr = s["mbathy_raw"].astype(np.int64)
    gcols = (mr > 0) & (mr < K)
    gfl = np.abs(np.take_along_axis(ref, np.minimum(mr, K - 1)[None], 0)[0][gcols])
    gfl = gfl[np.isfinite(gfl)]
    out["golden_floor_n"], out["golden_floor_n_nonzero"] = int(gfl.size), int((gfl != 0).sum())
    out["golden_floor_median"], out["golden_floor_max"] = float(np.median(gfl)), float(np.max(gfl))
    return out


@functools.cache
def _month():
    """One pass over records 0..30: the default-config W compared with the golden (WC4-WC9), one record at a time."""
    _pre_or_fail()
    s, abs_e = _static(), _abs_e()
    cfg = s["cfg"]
    assert cfg.w_source is gi.WSource.CONTINUITY and cfg.w_surface is gi.WSurface.FIXW
    recs = []
    with p0lib.nc(GOLDEN) as g:
        for r in range(NREC):
            W = _record_w(r, cfg)
            assert W.dtype == np.float64 and W.shape == (K + 1, *s["nlev"].shape)
            recs.append(_compare(W, _ref(g, r), s, abs_e))
            del W
    return recs


@functools.cache
def _residual_month():
    """The same records with w_surface = residual (field level; resolve_run_config only, nothing is refused there): WC8 (2)."""
    _pre_or_fail()
    s, abs_e = _static(), _abs_e()
    cfg = ri.resolve_run_config({"mesh_path": str(MESH_PATH), "w_surface": "residual"})
    assert cfg.w_surface is gi.WSurface.RESIDUAL
    recs = []
    with p0lib.nc(GOLDEN) as g:
        for r in range(NREC):
            W = _record_w(r, cfg)
            c = _compare(W, _ref(g, r), s, abs_e)
            recs.append({k: c[k] for k in ("surf_max", "surf_n_nonzero", "diff_max", "n_above_abs", "w_nonfinite", "ref_nonfinite_E")})
            del W
    return recs


def _report(record_property, recs, prefix=""):
    for r, c in enumerate(recs):
        for k, v in c.items():
            record_property(f"{prefix}rec{r:02d}.{k}", v)


# ------------------------------------------------------------------------------------------------- WC1
def test_default_config_is_continuity_fixw():
    """WC1: resolve_run_config({"mesh_path": p}) (no W keys) resolves to (CONTINUITY, FIXW); the gate tests the default."""
    t = _tol("wc_config_default")
    assert t["abs"] == 0 and t["rel"] == 0
    _need(MESH_PATH, what="derived mesh")
    cfg = ri.resolve_run_config({"mesh_path": str(MESH_PATH)})
    assert cfg.w_source is gi.WSource.CONTINUITY, f"default w_source moved: {cfg.w_source}"
    assert cfg.w_surface is gi.WSurface.FIXW, f"default w_surface moved: {cfg.w_surface}"
    assert cfg.w_file is None


# ------------------------------------------------------------------------------------------------- WC2, WC3, WC7
def test_reference_preconditions(record_property):
    """WC2 / WC3 / WC7: 31 golden records, times equal, mbathy_raw equal, nlev == mbathy_raw outside R, C_wet 121,243, C 121,236,
    X-R4E derived from R equals the 7 columns, ref finite at every point of E on every record, ref[0, 0] == -W_fixed[0, 0] bitwise."""
    facts, problems = _preconditions()
    for k, v in facts.items():
        record_property(k, v)
    assert not problems, "; ".join(problems)
    recs = _month()
    bad = {r: c["ref_nonfinite_E"] for r, c in enumerate(recs) if c["ref_nonfinite_E"]}
    assert not bad, f"reference not finite at points of E (record: count): {bad}"


# ------------------------------------------------------------------------------------------------- WC4, WC5, WC6, WC9
def test_wc_surface_floor_and_equality_cpu(record_property):
    """WC4 (surface zero), WC5 (floor zero), WC6 (equal to -W_fixed at E, abs from tolerances.yaml, m/s), per record; WC9's numbers reported."""
    abs_sf = max(float(_tol("wc_surface_zero")["abs"]), float(_tol("wc_floor_zero")["abs"]))
    assert abs_sf == 0.0 and _tol("wc_surface_zero")["rel"] == 0 and _tol("wc_floor_zero")["rel"] == 0
    abs_e = _abs_e()
    recs = _month()
    _report(record_property, recs)
    record_property("month.surf_max_m_s", max(c["surf_max"] for c in recs))
    record_property("month.floor_max_m_s", max(c["floor_max"] for c in recs))
    record_property("month.floor_nlev_max_m_s", max(c["floor_nlev_max"] for c in recs))
    record_property("month.floor_nlev_partial_bottom_max_m_s", max(c["floor_nlev_partial_bottom_max"] for c in recs))
    record_property("month.diff_max_m_s", max(c["diff_max"] for c in recs))
    record_property("month.n_above_abs_over_3", sum(c["n_above_abs_over_3"] for c in recs))
    record_property("abs_e_m_s", abs_e)
    fails = []
    for r, c in enumerate(recs):
        if c["w_nonfinite"]:
            fails.append(f"record {r}: {c['w_nonfinite']} non-finite W values")
        if c["surf_max"] > abs_sf:
            fails.append(f"record {r}: max abs(W_surface) {c['surf_max']:.3g} m/s ({c['surf_n_nonzero']} non-zero columns)")
        if c["floor_max"] > abs_sf:
            fails.append(f"record {r}: max abs(W_floor) {c['floor_max']:.3g} m/s ({c['floor_n_nonzero']} non-zero of {c['floor_n']})")
        if c["ref_nonfinite_E"] or c["w_nonfinite_E"]:
            fails.append(f"record {r}: non-finite at E (ref {c['ref_nonfinite_E']}, W {c['w_nonfinite_E']})")
        if c["diff_max"] > abs_e:
            fails.append(f"record {r}: max abs(W - ref) {c['diff_max']:.3g} m/s at (k, j, i) {c['diff_argmax_kji']} > {abs_e:.3g} m/s")
    assert not fails, "; ".join(fails)


# ------------------------------------------------------------------------------------------------- WC8 (1)
def test_exclusion_still_needed_cpu(record_property):
    """WC8 (1): every X-R4E column differs from ref by more than abs on every record (max over k < nlev); a column that agrees on
    a record fails, naming the column and the record, and goes to the human."""
    _pre_or_fail()
    t = _tol("exclusion_still_needed")
    assert float(t["abs"]) == _abs_e() and t["rel"] == 0
    abs_e = _abs_e()
    recs = _month()
    xcols = _static()
    cols = list(zip(xcols["xj"].tolist(), xcols["xi"].tolist()))
    fails = []
    for n, (j, i) in enumerate(cols):
        per_rec = [c["x_colmax"][n] for c in recs]
        record_property(f"xr4e_{j}_{i}.min_over_records_m_s", min(per_rec))
        record_property(f"xr4e_{j}_{i}.max_over_records_m_s", max(per_rec))
        for r, v in enumerate(per_rec):
            if not v > abs_e:
                fails.append(f"X-R4E column ({j}, {i}) agrees on record {r} (max {v:.3g} m/s <= {abs_e:.3g} m/s): "
                             "the exclusion may be removable; to the human")
    assert not fails, "; ".join(fails[:10]) + (f" (+{len(fails) - 10} more)" if len(fails) > 10 else "")
    assert not any(c["x_nonfinite"] for c in recs), "non-finite difference at an X-R4E column"


# ------------------------------------------------------------------------------------------------- WC8 (2)
def test_residual_w_is_detected(record_property):
    """WC8 (2): the residual W of the same records (w_surface = residual, field level) fails WC4 and WC6 on every record:
    max abs(W_surface) > 0 and max over E of abs(W - ref) > abs (m/s). Shows that the gate tells Wc from uncorrected W."""
    t = _tol("residual_detected")
    assert float(t["abs"]) == _abs_e() and t["rel"] == 0
    abs_e = _abs_e()
    recs = _residual_month()
    _report(record_property, recs, prefix="residual.")
    not_detected = []
    for r, c in enumerate(recs):
        if not c["surf_max"] > 0.0:
            not_detected.append(f"record {r}: residual surface max {c['surf_max']:.3g} m/s is not > 0")
        if not c["diff_max"] > abs_e:
            not_detected.append(f"record {r}: residual max abs(W - ref) {c['diff_max']:.3g} m/s is not > {abs_e:.3g} m/s")
    assert not not_detected, "; ".join(not_detected[:10])


# ------------------------------------------------------------------------------------------------- WC1 blend
def test_blend_keeps_surface_and_floor_zero(record_property):
    """WC1: the step velocity between snapshots is beta * a + alpha * b of two records (v1.16; p2lib.blend_velocity, an input
    builder): records 0 and 1 at alpha = 0.37 have abs(w) == 0 at k = 0 and at every k >= nlev in every wet column."""
    _pre_or_fail()
    s = _static()
    import parcels.gpu.step.interfaces as si
    cfg = s["cfg"]
    a = ri.build_record_velocity(_ds(), 0, s["mesh"], cfg)
    b = ri.build_record_velocity(_ds(), 1, s["mesh"], cfg)
    assert isinstance(a, si.RecordVelocity)
    blend = p2lib.blend_velocity(a, b, ALPHA)
    w = blend.w
    assert w.shape == (K + 1, *s["nlev"].shape) and np.isfinite(w).all()
    surf = float(np.max(np.abs(w[0][s["wet"]])))
    floor = float(np.max(np.abs(w[s["floor_pts"]])))
    record_property("blend.alpha", ALPHA)
    record_property("blend.surf_max_m_s", surf)
    record_property("blend.floor_max_m_s", floor)
    assert surf == 0.0, f"blend: max abs(W_surface) {surf:.3g} m/s"
    assert floor == 0.0, f"blend: max abs(W_floor) {floor:.3g} m/s"
