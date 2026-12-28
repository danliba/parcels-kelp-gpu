"""G6.1 temperature_rule, temperature_linear, temperature_time, temperature_land (tolerances.yaml P6.G6.1; MERGE_SPEC v2.02
TS2-TS4, TS6). Changed 2026-12-28 (P6-T2t, reason D-308): trilinear interpolation replaces the T-cell rule of D-273 M4, so the
comparisons with KELP's F-T values (parts (i) and (ii), KD1-KD5) are gone; F-T is used for positions and classes only.

Test subject: the CPU twin `sample_temperature`. Reference: `_biolib.tri_reference`, scalar Python floats written from TS2's
text (same operations in the same order), bitwise.
  TS2  W10 records 0 and 10 at 10^4 positions whose eight T points are water and z >= Z[0]; at the F-T positions that meet the
       same condition; the stored value at T points (weights 0); the linear field (difference from exact fractions recorded
       and held to temperature_linear's `abs`, approved by the human, D-313);
  TS3  time blend of two synthetic records, alpha_end in {0, 1e-13, 0.37, 1 - 1e-13, 1};
  TS4  failure state in a dry element.
No test of boundary behaviour (coast, surface, floor): the human's decision (D-308).
"""
from __future__ import annotations

from fractions import Fraction

import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as B

RECORDS = (0, 10)
ALPHAS = (0.0, 1.0e-13, 0.37, 1.0 - 1.0e-13, 1.0)
NAN_BITS = np.uint64(B.NAN64_BITS)
CLASSES = ("W", "KD1", "KD2", "KD3", "KD4", "KD5", "O")
FAIL = ("KD4", "KD5", "O")                         # nlev_e = 0 or no element: the failure state
N_INTERIOR = 10_000
SEED = 20131001


def _need():
    p2lib.need(p2lib.PERU_MESH, p2lib.W10["T"], B.FT_FILE, what="derived mesh / W10 T / F-T")


@pytest.fixture(scope="module")
def ft():
    _need()
    d = B.load_ft()
    return d


def _twin(ft, rec_index: int, mask=None, elem=None):
    """The twin on the F-T points (all, or `mask`) at record RECORDS[rec_index] (single-record bracket, mode A)."""
    rec = RECORDS[rec_index]
    tr = B.tracer(rec, B.t_as_read(rec))
    sel = np.ones(len(ft["lon"]), bool) if mask is None else mask
    out = B.twin_temperature(tr, tr, B.temp_scalars(rec, rec, 0.0), ft["lon"][sel], ft["lat"][sel], ft["z"][sel],
                             None if elem is None else elem[sel])
    return np.asarray(out)


def _mismatch(a, b) -> int:
    return int((B.f64_bits(a) != B.f64_bits(b)).sum())


def _subsets(ft):
    g = ft["group_name"]
    return {"all": np.ones(len(g), bool), "coast": g == "coast", "partial_bottom": g == "partial_bottom"}


def _msg(ft, mask):
    return f"counts per class {B.class_counts(ft['names'][mask])}"


# ------------------------------------------------------------------------------------------------- temperature_rule (TS2)
@pytest.fixture(scope="module")
def pts():
    """10^4 interior positions (eight water T points, z >= Z[0])."""
    _need()
    lon, lat, z = B.interior_points(N_INTERIOR, SEED)
    assert len(lon) == N_INTERIOR
    return lon, lat, z


def _single(rec, lon, lat, z, arr=None):
    tr = B.tracer(rec, B.t_as_read(rec) if arr is None else arr)
    return np.asarray(B.twin_temperature(tr, tr, B.temp_scalars(rec, rec, 0.0), lon, lat, z))


@pytest.mark.parametrize("rec", RECORDS)
def test_ts2_trilinear_equals_the_python_reference(pts, rec):
    """temperature_rule: T == the scalar Python reference of TS2, bitwise, at 10^4 positions of W10 records 0 and 10."""
    raw = B.t_as_read(rec)
    want = B.tri_reference(raw, raw, 0.0, 0, *pts)
    got = _single(rec, *pts)
    assert got.shape == (N_INTERIOR,) and got.dtype == np.float64
    assert _mismatch(got, want) == 0, f"record {rec}: {_mismatch(got, want)} of {N_INTERIOR} differ from TS2's reference"


@pytest.mark.parametrize("subset", ["all", "coast", "partial_bottom"])
def test_ts2_at_ft_positions_equals_the_python_reference(ft, subset):
    """temperature_rule at the F-T positions of the subset that have eight water T points and z >= Z[0] (near the coast and
    near partial bottom cells), records 0 and 10, bitwise."""
    mask = _subsets(ft)[subset] & (ft["z"] >= B.t_axes()[2][0])
    lon, lat, z = ft["lon"][mask], ft["lat"][mask], ft["z"][mask]
    for rec in RECORDS:
        raw = B.t_as_read(rec)
        want = B.tri_reference(raw, raw, 0.0, 0, lon, lat, z)
        keep = np.isfinite(want)
        assert keep.sum() > 0, subset
        got = _single(rec, lon[keep], lat[keep], z[keep])
        assert _mismatch(got, want[keep]) == 0, f"{subset} record {rec}: {_mismatch(got, want[keep])} of {int(keep.sum())}"


def test_ts2_at_t_points_the_stored_value_exactly(pts):
    """TS2: on a T point the weights are 0, and T is the stored float32 value of that cell widened, bit for bit."""
    X, Y, Z = B.t_axes()
    sm, nlev = B.smesh(), B.mesh().nlev
    rng = np.random.default_rng(SEED + 1)
    lon, lat, z, cell = [], [], [], []
    for e in rng.permutation(int(sm.n_wet)):
        j, i = int(sm.elem_ji[e, 0]), int(sm.elem_ji[e, 1])
        if not (1 <= j < len(Y) - 2 and 1 <= i < len(X) - 2):
            continue
        kmax = int(min(nlev[j, i], nlev[j + 1, i], nlev[j, i + 1], nlev[j + 1, i + 1])) - 2
        if kmax < 0:
            continue
        k = int(rng.integers(0, kmax + 1))
        lon.append(X[i]), lat.append(Y[j]), z.append(Z[k]), cell.append((k, j, i))
        if len(cell) == 500:
            break
    assert len(cell) == 500
    for rec in RECORDS:
        raw = B.t_as_read(rec)
        want = np.array([float(raw[c]) for c in cell])
        assert np.isfinite(want).all()
        got = _single(rec, np.array(lon), np.array(lat), np.array(z))
        assert _mismatch(got, want) == 0, f"record {rec}: {_mismatch(got, want)} of 500 T points differ from the stored value"
        # halfway down to the next T level (kmax left room for it): no longer a stored value but TS2's blend
        half = np.array([0.5 * (Z[k] + Z[k + 1]) for k, _, _ in cell])
        mid = B.tri_reference(raw, raw, 0.0, 0, np.array(lon), np.array(lat), half)
        got = _single(rec, np.array(lon), np.array(lat), half)
        assert np.isfinite(mid).all() and _mismatch(got, mid) == 0, f"record {rec}: {_mismatch(got, mid)} of 500 half levels differ"


def test_ts2_linear_field(pts, record_property):
    """temperature_linear: the field 10 + i/64 + j/64 + k/8 (every cell filled) at 10^4 positions. Asserted: bitwise equality
    with TS2's reference (temperature_rule) and no NaN. Recorded, then asserted: the largest difference of the float64 result
    from the exact value, with the weights as exact fractions of the float64 coordinates, is at most temperature_linear's
    `abs` (tolerances.yaml; approved by the human before any result, D-313)."""
    field = B.linear_field()
    lon, lat, z = pts
    got = _single(0, lon, lat, z, arr=field)
    want = B.tri_reference(field, field, 0.0, 0, lon, lat, z)
    assert np.isfinite(got).all()
    assert _mismatch(got, want) == 0, f"{_mismatch(got, want)} of {len(lon)} differ from TS2's reference"
    X, Y, Z = B.t_axes()
    sm = B.smesh()
    elem = np.asarray(B.sm_find(lon, lat))
    worst = Fraction(0)
    for p in range(len(lon)):
        j_e, i_e = (int(v) for v in sm.elem_ji[elem[p]])
        k0, j0, i0 = B.tri_stencil(float(lon[p]), float(lat[p]), float(z[p]), j_e, i_e)[:3]
        wx = (Fraction(float(lon[p])) - Fraction(X[i0])) / (Fraction(X[i0 + 1]) - Fraction(X[i0]))
        wy = (Fraction(float(lat[p])) - Fraction(Y[j0])) / (Fraction(Y[j0 + 1]) - Fraction(Y[j0]))
        wz = (Fraction(float(z[p])) - Fraction(Z[k0])) / (Fraction(Z[k0 + 1]) - Fraction(Z[k0]))
        exact = 10 + (i0 + wx) / 64 + (j0 + wy) / 64 + (k0 + wz) / 8
        worst = max(worst, abs(Fraction(float(got[p])) - exact))
    print(f"[G6.1 temperature_linear] largest difference {float(worst):.3e} degC")
    record_property("temperature_linear_max_abs_degC", float(worst))
    limit = float(B.tolerance("temperature_linear")["abs"])
    assert worst <= Fraction(limit), f"largest difference {float(worst):.3e} degC above the limit {limit:.3e}"


def test_ts6_given_end_element_is_used_as_is_and_agrees_with_the_recomputed_one(ft):
    """TS6 / MB5: `elem_end` None recomputes the end element with find_elements; given (F-T kelp_elem, -1 where KELP found
    none) it is used as is. At F-T the two agree bitwise at every point (the element KELP found is the one the CPU search
    finds). An element -1 gives the NaN constant."""
    elem = np.where(ft["kelp_ok"], ft["kelp_elem"], -1).astype(np.int64)
    for ri in (0, 1):
        a = _twin(ft, ri)
        b = _twin(ft, ri, elem=elem)
        assert _mismatch(a, b) == 0, f"record {RECORDS[ri]}: {_mismatch(a, b)} differ between recomputed and given elements"
        assert (B.f64_bits(b[~ft["kelp_ok"]]) == NAN_BITS).all()


def test_ts2_inputs_are_not_modified_and_tracers_must_match_the_bracket(ft):
    """The inputs (positions, tracer arrays) are never modified; tracers whose `record` differs from the scalars' idx_a /
    idx_b give ValueError (interface docstring)."""
    rec = RECORDS[0]
    temp = B.t_as_read(rec)
    before = temp.copy()
    lon, lat, z = ft["lon"][:500].copy(), ft["lat"][:500].copy(), ft["z"][:500].copy()
    tr = B.tracer(rec, temp)
    out = B.twin_temperature(tr, tr, B.temp_scalars(rec, rec, 0.0), lon, lat, z)
    assert out.shape == (500,)
    assert temp.tobytes() == before.tobytes() and (lon == ft["lon"][:500]).all() and (z == ft["z"][:500]).all()
    with pytest.raises(ValueError):
        B.twin_temperature(tr, tr, B.temp_scalars(rec + 3, rec + 3, 0.0), lon, lat, z)


# ------------------------------------------------------------------------------------------------- temperature_time (TS3)
def _synthetic_records(shape, nlev, seed):
    """Two synthetic float32 records: distinct values (uniform [5, 30)) where the file holds a value, NaN at its land
    cells (TS2: T points that hold a file value are used as they are)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(2):
        a = np.full(shape, np.nan, np.float32)
        wet = np.isfinite(B.t_as_read(0))
        a[wet] = rng.uniform(5.0, 30.0, int(wet.sum())).astype(np.float32)
        out.append(a)
    return out


@pytest.mark.parametrize("alpha", ALPHAS)
def test_ts3_blend_on_synthetic_records_equals_the_python_float_reference(pts, alpha):
    """temperature_time: T = x_A (mode A), x_B (mode B) or rn(rn(beta x_A) + rn(alpha x_B)) (BLEND) of the two trilinear
    values, bitwise at 10^4 positions. In mode A / B the other record is all-NaN (never read into arithmetic)."""
    ra, rb = _synthetic_records(B.raw_t(0).shape, None, SEED)
    mode = B.fk4_mode(3, 4, alpha)
    ta_arr = np.full_like(ra, np.nan) if mode == 1 else ra
    tb_arr = np.full_like(rb, np.nan) if mode == 0 else rb
    got = B.twin_temperature(B.tracer(3, ta_arr), B.tracer(4, tb_arr), B.temp_scalars(3, 4, alpha), *pts)
    want = B.tri_reference(ra, rb, float(alpha), mode, *pts)
    assert np.isfinite(want).all()
    assert _mismatch(got, want) == 0, f"alpha {alpha!r} mode {mode}: {_mismatch(got, want)} of {len(want)} differ"


def test_ts3_snap_cases_select_a_record_exactly(pts):
    """FK4's snap: alpha_end = 1e-13 selects record A and 1 - 1e-13 selects record B bit for bit (no blend rounding), on the
    real W10 records 0 and 1 at 10^4 interior positions."""
    ra, rb = B.t_as_read(0), B.t_as_read(1)
    ta, tb = B.tracer(0, ra), B.tracer(1, rb)
    lon, lat, z = pts
    at_a = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0e-13), lon, lat, z)
    at_0 = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 0.0), lon, lat, z)
    at_b = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0 - 1.0e-13), lon, lat, z)
    at_1 = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0), lon, lat, z)
    only_a = B.twin_temperature(ta, ta, B.temp_scalars(0, 0, 0.0), lon, lat, z)
    only_b = B.twin_temperature(tb, tb, B.temp_scalars(1, 1, 0.0), lon, lat, z)
    assert _mismatch(at_a, only_a) == 0 and _mismatch(at_0, only_a) == 0
    assert _mismatch(at_b, only_b) == 0 and _mismatch(at_1, only_b) == 0
    assert _mismatch(at_0, B.tri_reference(ra, ra, 0.0, 0, lon, lat, z)) == 0, "record 0 is not TS2's value"


# ------------------------------------------------------------------------------------------------- temperature_land (TS4)
def test_ts4_failure_state_count_equals_the_class_counts_and_ignores_the_records(ft):
    """TS4: exactly the KD4 + KD5 + O points (265 + 238 + 20) are in the failure state, the NaN constant by bits, and the
    result does not depend on what the records hold there: records of NaN, of 999.0 and as read give the same bits (no land
    value, no read into arithmetic)."""
    fail = np.isin(ft["names"], FAIL)
    rec = RECORDS[0]
    results = []
    for temp in (B.t_as_read(rec), np.full(B.raw_t(rec).shape, np.nan, np.float32),
                 np.full(B.raw_t(rec).shape, B.LAND_999, np.float32)):
        tr = B.tracer(rec, temp)
        results.append(B.twin_temperature(tr, tr, B.temp_scalars(rec, rec, 0.0), ft["lon"][fail], ft["lat"][fail], ft["z"][fail]))
    n_fail = int(fail.sum())
    assert n_fail == B.FT_CLASS_COUNTS["KD4"] + B.FT_CLASS_COUNTS["KD5"] + B.FT_CLASS_COUNTS["O"], B.class_counts(ft["names"])
    for r in results:
        assert int((B.f64_bits(r) == NAN_BITS).sum()) == n_fail, f"{n_fail} failure-state points expected"
    assert _mismatch(results[0], results[1]) == 0 and _mismatch(results[0], results[2]) == 0


def _run_two_larvae(tmp_path, lon, lat):
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    cfg = B.write_run_config(tmp_path / "run.toml", biology=B.bio_table())
    pset = B.release_pset(lon, lat, np.zeros(len(lon)))
    out = tmp_path / "traj.parquet"
    B.run_kelp(pset, cfg, steps=3, out=out)
    return pset, B.read_pq(out)[1]


def test_ts4_dry_ring_and_rule_4_larvae_over_3_steps(ft, tmp_path):
    """temperature_land / TS4: one larva in a dry-ring element (KD4) and one in a rule-4 element (KD5, the raw file finite in
    the column's upper levels), beaching false, released at z = 0, 3 steps of 1200 s: length (0.0, an egg) and bio_out_steps unchanged,
    bio_cause 2 with a positive stage after release (BS9, D-308), z == 0.0, bio_temperature bits 0x7FC00000 at every step, `kelp_biology_counts(pset).n_nan_t_steps` == 3 per larva
    (6). The row at release is (kelp_status 4, failure_reason 0) (O3 / O4); every row after release is ALIVE 1, NONE
    (TS4 readings (i), (ii)). TEST INPUTS: the KD4 point is the first F-T dry-group point of class KD4 with its z set to 0, the KD5 point the
    first cb_rule4 point of class KD5."""
    i4 = int(np.nonzero((ft["names"] == "KD4") & (ft["group_name"] == "dry"))[0][0])
    i5 = int(np.nonzero((ft["names"] == "KD5") & (ft["subgroup_name"] == "cb_rule4"))[0][0])
    lon = np.array([ft["lon"][i4], ft["lon"][i5]])
    lat = np.array([ft["lat"][i4], ft["lat"][i5]])
    pset, cols = _run_two_larvae(tmp_path, lon, lat)
    assert cols, "no output rows"
    t = cols["t"]
    later = t > t.min()
    assert (B.bits32(cols["bio_temperature"][later]) == B.NAN32_BITS).all(), "bio_temperature not the float32 NaN constant"
    assert (cols["z"] == 0.0).all(), "z changed"
    for pid in np.unique(cols["particle_id"]):
        rows = cols["particle_id"] == pid
        assert (cols["bio_length_mm"][rows] == 0.0).all(), f"length of egg {pid} is not 0.0"
        assert (cols["bio_stage"][rows] == 1).all(), f"egg {pid} changed stage"
        assert (cols["bio_cause"][rows & (t > 0.0)] == 2).all() and (cols["bio_cause"][rows & (t == 0.0)] == 0).all(), \
            f"egg {pid}: beached-and-alive mark (BS9)"
        # reading (ii) (TS4, confirmed 2026-12-17, P6-T1g, D-276 Q5): released at z = 0 in a dry-ring / rule-4 element with beaching
        # false, the larva stays ALIVE 1 with failure_reason NONE, zero velocity (position unchanged) and z = 0 at every row
        # D-296 M2; MERGE_SPEC v1.39 O3 / O4: the row at release (t = 0) is (NOT_RELEASED 4, NONE 0); TS4 readings (i) / (ii):
        # every row after release stays ALIVE 1 with reason NONE
        release = rows & (t == 0.0)
        after = rows & (t > 0.0)
        assert release.sum() == 1 and after.sum() == 3, (pid, int(release.sum()), int(after.sum()))
        assert (cols["kelp_status"][release] == B.NOT_RELEASED).all() and (cols["failure_reason"][release] == B.NONE_REASON).all(), \
            "the release row must be (NOT_RELEASED 4, NONE 0) (O3 / O4)"
        assert (cols["kelp_status"][after] == B.ALIVE).all(), "a dry / rule-4 larva must stay ALIVE (TS4 reading ii), not leave or die"
        assert (cols["failure_reason"][after] == B.NONE_REASON).all(), "failure_reason must stay NONE"
        for name in ("lon", "lat"):
            if name in cols:
                assert np.ptp(cols[name][rows]) == 0.0, f"{name} of larva {pid} moved (the kinematic step gives zero velocity, S7)"
    # reading (i): failure-state steps = rows with t > the larva's release time, ALIVE, bits 0x7FC00000; one row per step here
    # (outputdt = dt), so their number equals n_nan_t_steps
    first_t = {int(p): cols["t"][cols["particle_id"] == p].min() for p in np.unique(cols["particle_id"])}
    t_rel = np.array([first_t[int(p)] for p in cols["particle_id"]])
    nan_rows = (cols["t"] > t_rel) & (cols["kelp_status"] == B.ALIVE) & (B.bits32(cols["bio_temperature"]) == B.NAN32_BITS)
    assert int(nan_rows.sum()) == bi.kelp_biology_counts(pset).n_nan_t_steps == 6
    counts = bi.kelp_biology_counts(pset)
    assert counts.n_nan_t_steps == 6, f"n_nan_t_steps = {counts.n_nan_t_steps}, expected 3 per larva"
