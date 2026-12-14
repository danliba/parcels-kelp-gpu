"""G1.4d, the Wc gate on the GPU (tolerances.yaml P5c.G1.4d; MERGE_SPEC v1.81 WC1-WC7, WC8 (1), WC9-WC11; D-249, D-254).

For the M31 records r = 0..30: the stored float32 u, v of record r (the CPU record's u, v narrowed back, exact because they are
widened float32 values) go through `load_record(slot, r, u32, v32, mesh, cfg.w_source, cfg.w_surface, stream)` into a one-slot ring
(`allocate_record_slots(1, K, ny, nx)`) with cfg = resolve_run_config({"mesh_path": <derived mesh>}) (no W keys, asserted to resolve
to (CONTINUITY, FIXW)); the stream is synchronised and `slot.w` is copied back to the host (the array the device holds, v1.50 RT9).
That array is compared as in G1.4c (tolerances P5c.G1.4d, all in m/s):
  WC4 / WC5  abs(W) <= 0 at k = 0 of every wet column and at every k >= nlev of every column;
  WC6        abs(W - (-W_fixed)) <= abs + rel * abs(ref) at every point of E (columns outside X-R4E, 0 <= k < nlev);
  WC8 (1)    every X-R4E column differs from ref by more than abs on every record;
  WC10       slot.w == the CPU W (built by the CPU W functions: face_velocities, face_fluxes, w_from_continuity, interface_depth,
             column_depth, w_at_seam; an input builder, v1.58 CR7; no CPU step runs) at every point of every record, abs 0, rel 0
             (signed zeros equal by value).
ref = -float64(W_fixed) of ~/data/golden/p1/fixw/W_2013-10fc_peru.nc, read one record at a time, never written. One pass over the
records serves every test (cached function holding host data only). A missing golden, crop or mesh is a FAIL, never a skip.
"""
import functools
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p1lib
import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.interfaces as gi
import parcels.kelp.interfaces as ki
import parcels.kelp.run.interfaces as ri
import _gpulib as G

NREC = 31
K = p1lib.K
GATE = "G1.4d"
GOLDEN = p1lib.FIXW_DIR / "W_2013-10fc_peru.nc"
W31 = p0lib.forcing_paths("m31")
MESH_PATH = p1lib.PERU_MESH
X_R4E = [(j, 371) for j in range(111, 118)]
N_CWET, N_C = 121_243, 121_236


def _need(*paths, what):
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        pytest.fail(f"{what} missing: {missing[0]}", pytrace=False)


@functools.cache
def _tolerances():
    import yaml
    text = (p0lib.REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text()
    return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))["P5c"]


def _tol(entry):
    return _tolerances()[GATE][entry]


def _abs_e():
    t = _tol("wc_equals_w_fixed")
    assert t["rel"] == 0, "rel of wc_equals_w_fixed must be 0 (OPEN-120 (a))"
    return float(t["abs"])


@functools.cache
def _static():
    _need(MESH_PATH, GOLDEN, *W31.values(), what="derived mesh / M31 crop / month golden")
    mesh = p2lib.get_mesh()
    nlev = np.asarray(mesh.nlev)
    ny, nx = nlev.shape
    mf = p1lib.mesh_file()
    mb, mr = mf["mbathy"], mf["mbathy_raw"]
    rule4 = (mr > 0) & (mb == 0)
    wet = nlev > 0
    east = np.zeros_like(rule4)
    east[:, :-1] = rule4[:, 1:]
    xr4e = np.zeros_like(wet)
    xr4e[:, nx - 2] = (wet & east)[:, nx - 2]
    cmask = wet & ~xr4e
    kk = np.arange(K + 1)[:, None, None]
    xj, xi = np.nonzero(xr4e)
    return dict(mesh=mesh, nlev=nlev, wet=wet, rule4=rule4, xr4e=xr4e, xj=xj, xi=xi, cmask=cmask,
                e_pts=(kk[:K] < nlev[None]) & cmask[None], floor_pts=kk >= nlev[None],
                cfg=ri.resolve_run_config({"mesh_path": str(MESH_PATH)}), mbathy_raw=mr,
                partial=p1lib.partial_bottom_columns(mf) & wet)


def _ref(d, r):
    return -np.asarray(d["W_fixed"][r]).astype(np.float64)


@functools.cache
def _preconditions():
    """WC2 / WC3 / WC7 (as G1.4c): facts and a list of problems."""
    s = _static()
    import netCDF4
    problems, facts = [], {}
    with p0lib.nc(GOLDEN) as g:
        n = g.dimensions["time_counter"].size
        facts["n_golden_records"] = int(n)
        if n != NREC or g["W_fixed"].shape != (NREC, K, *s["nlev"].shape) or g["W_fixed"].dtype != np.float32:
            problems.append(f"golden W_fixed {g['W_fixed'].dtype} {g['W_fixed'].shape}")
        tg = g["time_counter"]
        times_g = netCDF4.num2date(np.asarray(tg[:]), tg.units, getattr(tg, "calendar", "standard"))
        mbg = np.asarray(g["mbathy_raw"][...]).astype(np.int64)
    for kind in "UV":
        with p0lib.nc(W31[kind]) as d:
            tv = d["time_counter"]
            times_f = netCDF4.num2date(np.asarray(tv[:]), tv.units, getattr(tv, "calendar", "standard"))
        if len(times_f) < NREC or list(times_g) != list(times_f[:NREC]):
            problems.append(f"golden time_counter != M31 grid_{kind} record times")
    mr = s["mbathy_raw"].astype(np.int64)
    if not np.array_equal(mbg, mr):
        problems.append("golden mbathy_raw != derived mesh mbathy_raw")
    nlev, wet = s["nlev"].astype(np.int64), s["wet"]
    n_bad = int((wet & ~s["rule4"] & (nlev != mr)).sum())
    facts["n_wet_columns_nlev_ne_mbathy_raw_outside_R"] = n_bad
    if n_bad:
        problems.append(f"nlev != mbathy_raw at {n_bad} wet columns outside R")
    facts.update(n_c_wet=int(wet.sum()), n_c=int(s["cmask"].sum()), n_x_r4e=int(s["xr4e"].sum()))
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


def _compare(W, ref, s, abs_e):
    """Statistics of one record (WC4-WC9) of W (K+1, ny, nx) against ref (K, ny, nx), float64 positive down, m/s."""
    nlev, wet, c, e = s["nlev"], s["wet"], s["cmask"], s["e_pts"]
    out = {"w_nonfinite": int((~np.isfinite(W)).sum())}
    surf = np.abs(W[0][wet])
    out["surf_max"], out["surf_n_nonzero"] = float(np.max(surf)), int((surf != 0).sum())
    fl = np.abs(W[s["floor_pts"]])
    out["floor_max"], out["floor_n_nonzero"], out["floor_n"] = float(np.max(fl)), int((fl != 0).sum()), int(fl.size)
    at_nlev = np.abs(np.take_along_axis(W, nlev[None].astype(np.intp), 0)[0])
    out["floor_nlev_max"] = float(at_nlev[wet].max())
    out["floor_nlev_partial_bottom_max"] = float(at_nlev[s["partial"]].max())
    out["ref_nonfinite_E"] = int((~np.isfinite(ref) & e).sum())
    out["w_nonfinite_E"] = int((e & ~np.isfinite(W[:K])).sum())
    ok = e & np.isfinite(ref) & np.isfinite(W[:K])
    diff = np.where(ok, np.abs(W[:K] - ref), 0.0)
    kmax = np.unravel_index(int(np.argmax(diff)), diff.shape)
    out["diff_max"], out["diff_argmax_kji"] = float(diff[kmax]), [int(x) for x in kmax]
    out["n_above_abs_over_3"] = int((diff > abs_e / 3).sum())
    out["n_above_abs"] = int((diff > abs_e).sum())
    colmax = diff.max(axis=0)[c]
    out["colmax_median"], out["colmax_p95"] = float(np.median(colmax)), float(np.percentile(colmax, 95))
    xj, xi = s["xj"], s["xi"]
    xm = np.arange(K)[:, None] < nlev[xj, xi][None]
    raw = np.abs(W[:K, xj, xi] - ref[:, xj, xi])
    out["x_nonfinite"] = int((xm & ~np.isfinite(raw)).sum())
    out["x_colmax"] = [float(v) for v in np.where(xm, np.where(np.isnan(raw), np.inf, raw), 0.0).max(axis=0)]
    mr = s["mbathy_raw"].astype(np.int64)
    gcols = (mr > 0) & (mr < K)
    gfl = np.abs(np.take_along_axis(ref, np.minimum(mr, K - 1)[None], 0)[0][gcols])
    gfl = gfl[np.isfinite(gfl)]
    out["golden_floor_n"], out["golden_floor_n_nonzero"] = int(gfl.size), int((gfl != 0).sum())
    out["golden_floor_median"], out["golden_floor_max"] = float(np.median(gfl)), float(np.max(gfl))
    return out


def _cpu_w(r, s):
    """The CPU W of record r by the CPU W functions (input builder, CR7): the u, v (float64, widened float32) and w."""
    m = s["mesh"]
    u, v = ki.face_velocities(W31["U"], W31["V"], r, m)
    fu, fv = ki.face_fluxes(u, v, m)
    wc = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    d, H = p2lib.seam_dh()
    cfg = s["cfg"]
    return u, v, gi.w_at_seam(wc, None, cfg.w_source, cfg.w_surface, d, H, m.nlev)


@functools.cache
def _month():
    """One pass over records 0..30 (host data only): the downloaded slot.w compared with the golden and with the CPU W."""
    _pre_or_fail()
    s, abs_e = _static(), _abs_e()
    cfg = s["cfg"]
    assert cfg.w_source is gi.WSource.CONTINUITY and cfg.w_surface is gi.WSurface.FIXW
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    ny, nx = s["nlev"].shape
    slots, _ = ci.allocate_record_slots(1, K, ny, nx)
    stream = cuda.stream()
    recs = []
    with p0lib.nc(GOLDEN) as g:
        for r in range(NREC):
            u, v, wcpu = _cpu_w(r, s)
            u32, v32 = u.astype(np.float32), v.astype(np.float32)
            exact_input = bool(np.array_equal(u32.astype(np.float64), u) and np.array_equal(v32.astype(np.float64), v))
            ci.load_record(slots[0], r, u32, v32, gm, cfg.w_source, cfg.w_surface, stream)
            stream.synchronize()
            assert slots[0].ready.query()
            wg = slots[0].w.copy_to_host()
            assert wg.dtype == np.float64 and wg.shape == wcpu.shape == (K + 1, ny, nx) and slots[0].record == r
            c = _compare(wg, _ref(g, r), s, abs_e)
            c["input_float32_exact"] = exact_input
            c["n_differ_cpu_gpu"] = int((wg != wcpu).sum())
            c["cpu_nonfinite"] = int((~np.isfinite(wcpu)).sum())
            c["n_values"] = int(wg.size)
            recs.append(c)
            del u, v, wcpu, u32, v32, wg
    del slots
    return recs


def _report(record_property, recs):
    for r, c in enumerate(recs):
        for k, v in c.items():
            record_property(f"rec{r:02d}.{k}", v)


def test_wc_surface_floor_and_equality_gpu(record_property):
    """WC4 / WC5 (abs 0) and WC6 (abs from tolerances.yaml, m/s) on the downloaded slot.w of each record; the default config is (CONTINUITY, FIXW)
    (WC1); preconditions WC2, WC3, WC7; WC9's numbers reported."""
    facts = _pre_or_fail()
    for k, v in facts.items():
        record_property(k, v)
    cfg = _static()["cfg"]
    assert cfg.w_source is gi.WSource.CONTINUITY and cfg.w_surface is gi.WSurface.FIXW, f"default moved: {cfg}"
    for e in ("wc_surface_zero", "wc_floor_zero"):
        assert float(_tol(e)["abs"]) == 0.0 and _tol(e)["rel"] == 0
    abs_e = _abs_e()
    recs = _month()
    _report(record_property, recs)
    record_property("month.surf_max_m_s", max(c["surf_max"] for c in recs))
    record_property("month.floor_max_m_s", max(c["floor_max"] for c in recs))
    record_property("month.diff_max_m_s", max(c["diff_max"] for c in recs))
    record_property("abs_e_m_s", abs_e)
    fails = []
    for r, c in enumerate(recs):
        if not c["input_float32_exact"]:
            fails.append(f"record {r}: test input defect, the CPU u, v are not widened float32 values")
        if c["w_nonfinite"]:
            fails.append(f"record {r}: {c['w_nonfinite']} non-finite slot.w values")
        if c["surf_max"] > 0.0:
            fails.append(f"record {r}: max abs(W_surface) {c['surf_max']:.3g} m/s ({c['surf_n_nonzero']} non-zero columns)")
        if c["floor_max"] > 0.0:
            fails.append(f"record {r}: max abs(W_floor) {c['floor_max']:.3g} m/s ({c['floor_n_nonzero']} non-zero of {c['floor_n']})")
        if c["ref_nonfinite_E"] or c["w_nonfinite_E"]:
            fails.append(f"record {r}: non-finite at E (ref {c['ref_nonfinite_E']}, W {c['w_nonfinite_E']})")
        if c["diff_max"] > abs_e:
            fails.append(f"record {r}: max abs(W - ref) {c['diff_max']:.3g} m/s at (k, j, i) {c['diff_argmax_kji']} > {abs_e:.3g} m/s")
    assert not fails, "; ".join(fails)


def test_gpu_w_equals_cpu_w_bitwise(record_property):
    """WC10: slot.w == the CPU W of the same record and config at every point of every record (abs 0, rel 0; signed zeros equal
    by value); no NaN or inf on either side."""
    t = _tol("cpu_gpu_identity")
    assert t["abs"] == 0 and t["rel"] == 0
    _pre_or_fail()
    recs = _month()
    n_differ = [c["n_differ_cpu_gpu"] for c in recs]
    for r, n in enumerate(n_differ):
        record_property(f"rec{r:02d}.n_differ", n)
    record_property("total_n_differ", int(sum(n_differ)))
    assert not any(c["cpu_nonfinite"] or c["w_nonfinite"] for c in recs), "non-finite W on the CPU or the GPU side"
    bad = {r: n for r, n in enumerate(n_differ) if n}
    assert not bad, f"slot.w differs from the CPU W (record: n_differ of {recs[0]['n_values']}): {bad}"


def test_exclusion_still_needed_gpu(record_property):
    """WC8 (1) on the downloaded slot.w: every X-R4E column differs from ref by more than abs on every record (max over k < nlev)."""
    _pre_or_fail()
    t = _tol("exclusion_still_needed")
    assert float(t["abs"]) == _abs_e() and t["rel"] == 0
    abs_e = _abs_e()
    recs = _month()
    s = _static()
    fails = []
    for n, (j, i) in enumerate(zip(s["xj"].tolist(), s["xi"].tolist())):
        per_rec = [c["x_colmax"][n] for c in recs]
        record_property(f"xr4e_{j}_{i}.min_over_records_m_s", min(per_rec))
        record_property(f"xr4e_{j}_{i}.max_over_records_m_s", max(per_rec))
        for r, v in enumerate(per_rec):
            if not v > abs_e:
                fails.append(f"X-R4E column ({j}, {i}) agrees on record {r} (max {v:.3g} m/s <= {abs_e:.3g} m/s): "
                             "the exclusion may be removable; to the human")
    assert not fails, "; ".join(fails[:10]) + (f" (+{len(fails) - 10} more)" if len(fails) > 10 else "")
    assert not any(c["x_nonfinite"] for c in recs), "non-finite difference at an X-R4E column"
