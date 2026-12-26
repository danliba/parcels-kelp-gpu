"""G6.1 temperature_rule, temperature_time, temperature_land (tolerances.yaml P6.G6.1: exact, abs 0, rel 0; MERGE_SPEC v1.85
TS2-TS6, KD1-KD5, v1.93 VG1a; D-273 M4, water cells only). DRAFT (P6-T2d), not frozen.

Test subject: the CPU twin `parcels.gpu.bio.interfaces.sample_temperature` on the F-T rebuilt per VG1a
(~/data/staging/p6/temperature_r2/temperature_f_t.npz, 13000 points: 10^4 designed water positions, dry 60, outside 20,
below_floor 40, coastal_bottom 2880), W10 records 0 and 10 (F-T column order `record` = [0, 10]).
  part (i)   class-W points (KELP reads a water cell): twin == KELP's t_kelp, bitwise (uint64);
  part (ii)  KD1-KD5 and O: twin == t_contract, bitwise, the NaN constant 0x7FF8000000000000 by bits (KD4, KD5, O);
  TS3        time blend on SYNTHETIC records vs a Python float reference, alpha_end in {0, 1e-13, 0.37, 1 - 1e-13, 1}; in mode
             A / B the other record is all-NaN, so a read of it into arithmetic (0 * NaN) fails;
  TS4        failure-state count at twin level; run level: a dry-ring larva and a rule-4 larva, beaching off, 3 steps
             (temperature_land).
TEST INPUTS (recorded): tracers are built from the raw file by `_biolib.t_as_read` (land markers NaN, finite raw values at
rule-4 cells kept: they are land values the rule must not use); a single-record bracket has idx_a == idx_b == record,
alpha_end 0 (mode A). The F-T arrays are read; nothing is regenerated. Counts per class are carried in every failure message
and in `test_counts_per_class_reported`.
"""
from __future__ import annotations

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


# ------------------------------------------------------------------------------------------------- the fixture itself
def test_counts_per_class_reported(ft):
    """VG1a / PROVENANCE: F-T holds 13000 points with the class counts of build 3 (W, KD1-KD5, O); the twin is run on all of
    them for both records and returns one float64 per point. The counts are reported in the assertion text."""
    out = [_twin(ft, r) for r in (0, 1)]
    counts = B.class_counts(ft["names"])
    assert len(ft["lon"]) == B.FT_N_POINTS and counts == B.FT_CLASS_COUNTS, counts
    for o in out:
        assert o.shape == (B.FT_N_POINTS,) and o.dtype == np.float64
    assert counts["KD1"] + counts["KD2"] + counts["KD3"] + counts["KD4"] + counts["KD5"] + counts["O"] > 0


# ------------------------------------------------------------------------------------------------- temperature_rule (i)
@pytest.mark.parametrize("subset", ["all", "coast", "partial_bottom"])
def test_ts2_part_i_class_w_bitwise_equals_kelp(ft, subset):
    """temperature_rule part (i): at every class-W point (KELP reads a water cell) the twin equals F-T t_kelp bitwise for
    records 0 and 10, for subsets all / coast / partial_bottom (abs 0, rel 0, compared as uint64)."""
    mask = _subsets(ft)[subset] & (ft["names"] == "W")
    assert mask.any(), f"no class-W point in {subset}"
    for ri, rec in enumerate(RECORDS):
        got = _twin(ft, ri, mask)
        assert _mismatch(got, ft["t_kelp"][ri][mask]) == 0, \
            f"{subset} record {rec}: {_mismatch(got, ft['t_kelp'][ri][mask])} of {int(mask.sum())} W points differ from KELP; " \
            + _msg(ft, mask)


# ------------------------------------------------------------------------------------------------- temperature_rule (ii)
@pytest.mark.parametrize("cls", ["KD1", "KD2", "KD3", "KD4", "KD5", "O"])
def test_ts2_part_ii_recorded_differences_equal_the_contract_value(ft, cls):
    """temperature_rule part (ii): at every point of class `cls` (KD1-KD5, O) the twin equals F-T t_contract bitwise for
    records 0 and 10: KD1-KD3 the deepest water level's value (finite, where KELP gives NaN), KD4 / KD5 / O the NaN
    constant by bits. The class has at least one point (counts reported)."""
    mask = ft["names"] == cls
    assert int(mask.sum()) == B.FT_CLASS_COUNTS[cls], B.class_counts(ft["names"])
    for ri, rec in enumerate(RECORDS):
        got = _twin(ft, ri, mask)
        want = ft["t_contract"][ri][mask]
        assert _mismatch(got, want) == 0, f"{cls} record {rec}: {_mismatch(got, want)} of {int(mask.sum())} differ"
        if cls in FAIL:
            assert (B.f64_bits(got) == NAN_BITS).all(), f"{cls}: not the NaN constant by bits"
        else:
            assert np.isfinite(got).all(), f"{cls}: a non-finite T at a water element"


@pytest.mark.parametrize("subset", ["all", "coast", "partial_bottom"])
def test_ts2_every_point_equals_the_contract_value(ft, subset):
    """temperature_rule parts (i) and (ii) together: twin == t_contract at every point of the subset (W included),
    records 0 and 10, bitwise; for W points t_contract == t_kelp (VG1a self-check 3)."""
    mask = _subsets(ft)[subset]
    for ri, rec in enumerate(RECORDS):
        got = _twin(ft, ri, mask)
        n = _mismatch(got, ft["t_contract"][ri][mask])
        assert n == 0, f"{subset} record {rec}: {n} of {int(mask.sum())} differ from t_contract; " + _msg(ft, mask)


def test_ts2_nan_rule_water_finite_and_failure_constant(ft):
    """nan_rule: a NaN at a point whose element has a water cell (nlev_e >= 1) fails; at a point without a water cell
    (nlev_e = 0 or no element) the value is the NaN constant 0x7FF8000000000000 (uint64). Every point of F-T is one or the
    other."""
    water = (ft["nlev_e"] >= 1) & ft["kelp_ok"]
    for ri, rec in enumerate(RECORDS):
        got = _twin(ft, ri)
        assert np.isfinite(got[water]).all(), f"record {rec}: non-finite T at {int((~np.isfinite(got[water])).sum())} water points"
        assert (B.f64_bits(got[~water]) == NAN_BITS).all(), f"record {rec}: failure points not the NaN constant by bits"
        assert int((~water).sum()) == sum(B.FT_CLASS_COUNTS[c] for c in FAIL), B.class_counts(ft["names"])


def test_ts2_k_below_the_floor_is_the_deepest_water_level(ft):
    """TS2: at z >= zw[nlev_e] (KD1-KD3 and the points below the floor) the clip gives k_e = nlev_e - 1: the twin equals the
    raw float32 value of the cell (nlev_e - 1, j_e, i_e) widened (an independent index expression on the raw file)."""
    mask = np.isin(ft["names"], ["KD1", "KD2", "KD3"])
    for ri, rec in enumerate(RECORDS):
        got = _twin(ft, ri, mask)
        raw = B.raw_t(rec)
        k = ft["nlev_e"][mask] - 1
        want = raw[k, ft["elem_j"][mask], ft["elem_i"][mask]].astype(np.float64)
        assert _mismatch(got, want) == 0, f"record {rec}: {_mismatch(got, want)} of {int(mask.sum())} differ"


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
    """Two synthetic float32 records: distinct water values (uniform [5, 30)) at water cells, NaN at land cells."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(2):
        a = np.full(shape, np.nan, np.float32)
        wet = ~B.land_mask()
        a[wet] = rng.uniform(5.0, 30.0, int(wet.sum())).astype(np.float32)
        out.append(a)
    return out


def _water_index(ft, ra, rb):
    """Reference values of the two records at every F-T point: the cell (min(k_KELP, nlev_e - 1), j_e, i_e) widened, NaN
    constant where there is no water cell."""
    water = (ft["nlev_e"] >= 1) & ft["kelp_ok"]
    k = np.maximum(np.minimum(ft["k_kelp"], ft["nlev_e"] - 1), 0)
    j, i = np.where(water, ft["elem_j"], 0), np.where(water, ft["elem_i"], 0)
    nan = np.uint64(B.NAN64_BITS).view(np.float64)
    xa = np.where(water, ra[k, j, i].astype(np.float64), nan)
    xb = np.where(water, rb[k, j, i].astype(np.float64), nan)
    return xa, xb, water


@pytest.mark.parametrize("alpha", ALPHAS)
def test_ts3_blend_on_synthetic_records_equals_the_python_float_reference(ft, alpha):
    """temperature_time: T = x_A (mode A: alpha_end < 1e-12), x_B (mode B: |alpha_end - 1| < 1e-12) or
    rn(rn(beta * x_A) + rn(alpha * x_B)) (BLEND) at 10^4+ F-T positions, bitwise vs the Python float expression; the failure
    points stay the NaN constant at every alpha. In mode A / B the other record is all-NaN (never read into arithmetic)."""
    ra, rb = _synthetic_records(B.raw_t(0).shape, None, 20131001)
    mode = B.fk4_mode(3, 4, alpha)
    ta_arr, tb_arr = ra, rb
    if mode == 0:
        tb_arr = np.full_like(rb, np.nan)
    elif mode == 1:
        ta_arr = np.full_like(ra, np.nan)
    ta, tb = B.tracer(3, ta_arr), B.tracer(4, tb_arr)
    got = B.twin_temperature(ta, tb, B.temp_scalars(3, 4, alpha), ft["lon"], ft["lat"], ft["z"])
    xa, xb, water = _water_index(ft, ra, rb)
    want = B.ts3_reference(xa, xb, alpha, mode)
    want = np.where(water, want, np.uint64(B.NAN64_BITS).view(np.float64))
    assert _mismatch(got, want) == 0, f"alpha {alpha!r} mode {mode}: {_mismatch(got, want)} of {len(want)} differ"
    assert np.isfinite(got[water]).all() and (B.f64_bits(got[~water]) == NAN_BITS).all()


def test_ts3_snap_cases_select_a_record_exactly(ft):
    """FK4's snap: alpha_end = 1e-13 selects record A and 1 - 1e-13 selects record B bit for bit (no blend rounding), on the
    real W10 records 0 and 1 at the class-W points."""
    mask = ft["names"] == "W"
    ra, rb = B.t_as_read(0), B.t_as_read(1)
    ta, tb = B.tracer(0, ra), B.tracer(1, rb)
    lon, lat, z = ft["lon"][mask], ft["lat"][mask], ft["z"][mask]
    at_a = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0e-13), lon, lat, z)
    at_0 = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 0.0), lon, lat, z)
    at_b = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0 - 1.0e-13), lon, lat, z)
    at_1 = B.twin_temperature(ta, tb, B.temp_scalars(0, 1, 1.0), lon, lat, z)
    only_a = B.twin_temperature(ta, ta, B.temp_scalars(0, 0, 0.0), lon, lat, z)
    only_b = B.twin_temperature(tb, tb, B.temp_scalars(1, 1, 0.0), lon, lat, z)
    assert _mismatch(at_a, only_a) == 0 and _mismatch(at_0, only_a) == 0
    assert _mismatch(at_b, only_b) == 0 and _mismatch(at_1, only_b) == 0
    assert _mismatch(at_0, ft["t_kelp"][0][mask]) == 0, "record 0 at W points is KELP's value"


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
    the column's upper levels), beaching false, released at z = 0, 3 steps of 1200 s: length and bio_out_steps unchanged,
    z == 0.0, bio_temperature bits 0x7FC00000 at every step, `kelp_biology_counts(pset).n_nan_t_steps` == 3 per larva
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
        assert np.ptp(cols["bio_length_mm"][rows]) == 0.0, f"length of larva {pid} changed"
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
