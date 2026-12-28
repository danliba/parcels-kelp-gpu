"""G6.5 cpu_gpu_bitwise, temperature sampling (tolerances.yaml P6.G6.5 cpu_gpu_bitwise: abs 0, rel 0; MERGE_SPEC v1.85 TS2-TS4,
TS6, v1.82 MB3 / MB5, v1.93 VG1a; D-273 M4). Test map G6.5 row "TS GPU vs CPU twin". DRAFT (P6-T2e), not frozen.

Subject: the GPU twin `parcels.gpu.cuda.bio.interfaces.sample_temperature` against the CPU twin
`parcels.gpu.bio.interfaces.sample_temperature` on IDENTICAL inputs (MB5: same mesh, same tracers, same scalars, same positions and
the same end element), on F-T r2 (~/data/staging/p6/temperature_r2): float64 compared as uint64 bits, a pair of NaNs equal whatever
the payload (MB3), a NaN against a number a mismatch. The count of mismatching points must be 0 (abs 0, rel 0).

Changed 2026-12-28 (P6-T2t, reason D-308; MERGE_SPEC v2.02 TS2, trilinear): the poisoned-record tests of the retired
water-only rule are gone; positions between T points are added.
Cases (W10 records 0 and 10 as the bracket, test inputs):
  * F-T positions, records as read, alpha_end in {0, 0.37, 1} (mode A, BLEND, mode B), end element given (F-T kelp_elem, -1
    where there is none) and recomputed (elem_end None, TS6);
  * the group coastal_bottom on the records as read;
  * 10^4 positions between T points, and the field linear in the indices (non-vacuity of the interpolation);
  * the failure state (TS4) in a dry element: the GPU result has the bits 0x7FF8000000000000 EXACTLY;
  * the GPU twin gives ValueError for tracers that do not hold idx_a / idx_b, and never modifies its inputs.
The metric counts are in the failure messages (per class and sub-group).
"""
from __future__ import annotations

import numpy as np
import pytest

import p2lib
import _biolib as B
import _bglib as G

BRACKET = (0, 10)
ALPHAS = (0.0, 0.37, 1.0)
NAN_BITS = np.uint64(B.NAN64_BITS)


def _gbi():
    import parcels.gpu.cuda.bio.interfaces as gbi
    return gbi


@pytest.fixture(scope="module")
def ft():
    p2lib.need(p2lib.PERU_MESH, p2lib.W10["T"], B.FT_FILE, what="derived mesh / W10 T / F-T")
    assert not G.nan_rule_problems(), G.nan_rule_problems()
    assert G.tol("cpu_gpu_bitwise")["abs"] == 0 and G.tol("cpu_gpu_bitwise")["rel"] == 0
    d = B.load_ft()
    d = dict(d)
    d["elem"] = np.where(d["kelp_ok"], d["kelp_elem"], -1).astype(np.int64)
    d["water"] = (d["nlev_e"] >= 1) & d["kelp_ok"]
    return d


def _subset(ft, mask) -> dict:
    return {k: (v[mask] if isinstance(v, np.ndarray) and v.shape[:1] == mask.shape else v) for k, v in ft.items()}


def _pair(ft, ta_arr, tb_arr, alpha, elem=True):
    """(CPU result, GPU result) on identical inputs."""
    ta, tb = B.tracer(BRACKET[0], ta_arr), B.tracer(BRACKET[1], tb_arr)
    sc = B.temp_scalars(BRACKET[0], BRACKET[1], alpha)
    out = []
    for twin in (B.bi, _gbi()):
        out.append(np.asarray(twin.sample_temperature(B.smesh(), ta, tb, sc, np.asarray(ft["lon"], np.float64),
                                                      np.asarray(ft["lat"], np.float64), np.asarray(ft["z"], np.float64),
                                                      ft["elem"] if elem else None)))
    return out


def _report(ft, cpu, gpu) -> str:
    bad = G.mismatch_mask(cpu, gpu)
    per_class = {c: int(bad[ft["names"] == c].sum()) for c in ("W", "KD1", "KD2", "KD3", "KD4", "KD5", "O")}
    sub = {s: int(bad[ft["subgroup_name"] == s].sum()) for s in np.unique(ft["subgroup_name"]) if bad[ft["subgroup_name"] == s].any()}
    first = int(np.nonzero(bad)[0][0]) if bad.any() else -1
    return (f"{int(bad.sum())} of {len(cpu)} points differ; per class {per_class}; per sub-group {sub}; first row {first} "
            f"cpu {cpu[first] if first >= 0 else None} gpu {gpu[first] if first >= 0 else None}")


@pytest.mark.parametrize("alpha", ALPHAS)
@pytest.mark.parametrize("given_elem", [True, False], ids=["elem_given", "elem_recomputed"])
def test_ts_gpu_equals_cpu_on_ft(ft, alpha, given_elem):
    """TS2-TS4, TS6: GPU sample_temperature == CPU twin bitwise at all 13000 F-T points (W, KD1-KD5, O), records 0 / 10 as read,
    mode A (alpha 0), BLEND (0.37), mode B (alpha 1), the end element given or recomputed (TS6)."""
    assert len(ft["lon"]) == B.FT_N_POINTS and B.class_counts(ft["names"]) == B.FT_CLASS_COUNTS
    cpu, gpu = _pair(ft, B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1]), alpha, elem=given_elem)
    assert G.n_mismatch(cpu, gpu) == 0, _report(ft, cpu, gpu)


def test_ts4_failure_state_bits_exact_on_gpu(ft):
    """TS4: every point without a water cell (nlev_e = 0 or no end element: KD4, KD5, O) has the GPU result 0x7FF8000000000000
    exactly (a constant, not an arithmetic NaN)."""
    cpu, gpu = _pair(ft, B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1]), 0.37)
    water = ft["water"]
    assert int((~water).sum()) > 0
    wrong = int((B.f64_bits(gpu[~water]) != NAN_BITS).sum())
    assert wrong == 0, f"{wrong} failure-state points not exactly 0x7FF8000000000000"
    assert (B.f64_bits(cpu[~water]) == NAN_BITS).all()


@pytest.fixture(scope="module")
def cb(ft):
    m = ft["group_name"] == "coastal_bottom"
    assert int(m.sum()) == B.CB_N_POINTS, int(m.sum())
    return _subset(ft, m)


def test_coastal_bottom_as_read_gpu_equals_cpu(cb):
    """Group coastal_bottom (2880 points) on the records as read, the three alphas: GPU == CPU bitwise."""
    for alpha in ALPHAS:
        cpu, gpu = _pair(cb, B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1]), alpha)
        assert G.n_mismatch(cpu, gpu) == 0, f"alpha {alpha}: " + _report(cb, cpu, gpu)


@pytest.mark.parametrize("alpha", ALPHAS)
def test_trilinear_gpu_equals_cpu_between_t_points(alpha):
    """TS2 / TS3: at 10^4 positions between T points (eight water neighbours) GPU == CPU twin bitwise on W10 records 0 / 10, on
    the recomputed and the given end element. Non-vacuous: on the field linear in the indices almost every result differs from
    the stored value of any single cell (a single-cell rule gives only cell values)."""
    p2lib.need(p2lib.PERU_MESH, p2lib.W10["T"], what="derived mesh / W10 T")
    lon, lat, z = B.interior_points(10_000, 20131001)
    pts = {"lon": lon, "lat": lat, "z": z, "elem": np.asarray(B.sm_find(lon, lat), np.int64),
           "names": np.full(len(lon), "W"), "subgroup_name": np.full(len(lon), "interior")}
    for given in (True, False):
        cpu, gpu = _pair(pts, B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1]), alpha, elem=given)
        assert np.isfinite(cpu).all()
        assert G.n_mismatch(cpu, gpu) == 0, _report(pts, cpu, gpu)
    field = B.linear_field()
    cpu, gpu = _pair(pts, field, field, alpha)
    assert G.n_mismatch(cpu, gpu) == 0, _report(pts, cpu, gpu)
    between = int((gpu * 64.0 != np.round(gpu * 64.0)).sum())
    assert between > 0.9 * len(lon), f"only {between} values lie between cell values: T is not interpolated"


def test_single_record_bracket_gpu_equals_cpu(ft):
    """idx_a == idx_b (one tracer object, mode A), records 0 and 10 each: GPU == CPU bitwise on all points."""
    for rec in BRACKET:
        tr = B.tracer(rec, B.t_as_read(rec))
        sc = B.temp_scalars(rec, rec, 0.0)
        res = [np.asarray(t.sample_temperature(B.smesh(), tr, tr, sc, ft["lon"], ft["lat"], ft["z"], ft["elem"]))
               for t in (B.bi, _gbi())]
        assert G.n_mismatch(*res) == 0, f"record {rec}: " + _report(ft, *res)


def test_gpu_twin_inputs_unmodified_and_tracer_mismatch_refused(ft):
    """The GPU twin modifies none of its inputs (positions, both tracer arrays, elem_end) and raises ValueError when a tracer's
    `record` is not the scalars' idx_a / idx_b."""
    n = 700
    lon, lat, z, el = (ft[k][:n].copy() for k in ("lon", "lat", "z", "elem"))
    a, b = B.t_as_read(BRACKET[0]), B.t_as_read(BRACKET[1])
    a0, b0, lon0, lat0, z0, el0 = a.copy(), b.copy(), lon.copy(), lat.copy(), z.copy(), el.copy()
    sc = B.temp_scalars(BRACKET[0], BRACKET[1], 0.37)
    _gbi().sample_temperature(B.smesh(), B.tracer(BRACKET[0], a), B.tracer(BRACKET[1], b), sc, lon, lat, z, el)
    assert a.tobytes() == a0.tobytes() and b.tobytes() == b0.tobytes()
    assert all(x.tobytes() == y.tobytes() for x, y in ((lon, lon0), (lat, lat0), (z, z0), (el, el0)))
    with pytest.raises(ValueError):
        _gbi().sample_temperature(B.smesh(), B.tracer(3, a), B.tracer(BRACKET[1], b), sc, lon, lat, z, el)
