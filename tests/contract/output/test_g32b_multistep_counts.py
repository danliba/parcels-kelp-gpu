"""G3.2b multistep_counts (tolerances.yaml P3.G3.2b multistep_counts; MERGE_SPEC v1.40 SC1, SC3, SC6; fixture F-M, v1.43).

The F-M release set (2000 particles; lon, lat, z float64; t_release = 86400 d s, d = 0..4; particle_id = release-set row order) in
one ParticleSet (t as timedelta64 from the fieldset origin), default Particle, parity config (continuity + residual + parity = true; class KX, OPEN-125 (b), v1.81 TF32: a KELP multi-step
parity record on uncorrected W, labelled), execute(AdvectionRK4_3D_KELP,
dt = 1200 s, runtime = 10 days, output_file with outputdt = 14400 s), default capacity (SL5): 61 write times 0, 14400, ...,
864000 s. KELP's 60 records are matched by time value in ~/data/golden/p3/kelp_multistep/codes.npz, T = 0 by SC1 ((4, 0) for every
particle: before step 0 every particle is NOT_RELEASED).
Gated: (1) per id and write time the pair equals F-M's; (2) count(T, s, r) equal for every pair (and equal to F-M's counts array);
(3) per id the rows follow O4: the first row at t_release (pair (4, 0)), a row at every later write; positions are reported, not
gated (G3.2c): separations h, v of the file's x, y, z (widened) from F-M's lon, lat, z per group, median / p95 / max over ALL
compared points and the count equal to KELP's value rounded to float32, and the ALIVE -> OUTSIDE transitions per day and group
(fork and KELP). SC6: a non-finite position at a compared point fails; nothing is dropped from the statistics; the number of
compared points equals the number of (id, T) pairs with a row and a KELP status other than 4.
"""
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels.kelp.run.interfaces as ri

T_GRID = np.arange(61) * 14400.0
GROUPS = ("edge_S", "edge_N", "edge_W", "coast", "bottom", "surface", "interior")


@functools.cache
def fm_run():
    p2lib.need(O.FM_DIR / "codes.npz", O.FM_DIR / "release_set.npz", p2lib.PERU_MESH, *p2lib.W10.values(),
               what="F-M fixture / derived data")
    rel = O.fm_release()
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cfg = p2lib.parity_config(Path(tmp))
        pset = O.pset_of(rel["lon"], rel["lat"], rel["z"], t=rel["t_release"])
        out = tmp / "fm.parquet"
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 10 * O.DAY, out=out, outputdt=14400.0, config=cfg)
        res["rows"] = O.read_pq(out)[2]
        res["n_groups"] = len(O.row_groups(out))
    return res


def file_pairs():
    r = fm_run()
    if "kelp_status" not in r["rows"]:
        return None, None
    rel = O.fm_release()
    return O.pairs_at(r["rows"], np.arange(len(rel["lon"])), rel["t_release"], T_GRID)


def test_sc3_1_pair_per_id_and_write_time_equals_kelp():
    st, fr = file_pairs()
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    assert fm_run()["n_groups"] == 61, "61 writes: T = 0, 14400, ..., 864000 s"
    c = O.fm_codes()
    assert not O.sc1_problems(st, fr), O.sc1_problems(st, fr)[:5]
    bad = np.nonzero((st != c["status"]) | (fr != c["failure_reason"]))
    assert bad[0].size == 0, f"{bad[0].size} (id, T) pairs differ from KELP, first (id, T index): {list(zip(bad[0][:5].tolist(), bad[1][:5].tolist()))}"


def test_sc3_2_counts_per_pair_and_time_equal_kelp_for_every_group(record_property):
    st, fr = file_pairs()
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    c = O.fm_codes()
    assert np.array_equal(O.counts_of(st, fr), c["counts"]), "count(T, s, r) differs from F-M's counts array"
    grp = O.fm_release()["group"]
    for g in GROUPS:
        m = grp == g
        got = O.counts_of(st[m], fr[m])
        want = O.counts_of(c["status"][m].astype(np.int16), c["failure_reason"][m].astype(np.int16))
        assert np.array_equal(got, want), f"group {g}: counts differ"
        record_property(f"{g}.n", int(m.sum()))
    assert (O.counts_of(st, fr).sum(axis=(1, 2)) == 2000).all()


def test_sc3_2b_not_released_count_is_the_number_of_particles_with_t_release_ge_T():
    st, fr = file_pairs()
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    tr = O.fm_release()["t_release"]
    n4 = O.counts_of(st, fr)[:, 4, 0]
    want = np.array([(tr >= t).sum() for t in T_GRID])
    assert np.array_equal(n4, want), "status 4 at T must count exactly the particles with t_release >= T"


def test_sc3_3_o4_row_pattern_first_row_at_the_release_time_then_every_write():
    r = fm_run()
    rows = r["rows"]
    assert "kelp_status" in rows, "the output file has no kelp_status column"
    rel = O.fm_release()
    tr = rel["t_release"]
    by_id = {}
    for t, p in zip(rows["t"].tolist(), rows["particle_id"].tolist()):
        by_id.setdefault(int(p), []).append(float(t))
    bad = []
    for p in range(len(tr)):
        want = [float(t) for t in T_GRID if t >= tr[p]]
        if by_id.get(p, []) != want:
            bad.append((p, by_id.get(p, [])[:2], want[:2]))
    assert not bad, f"{len(bad)} ids with another row pattern (id, got, want), first: {bad[:3]}"


def test_sc6_positions_finite_and_compared_points_counted_reported_separations(record_property):
    """Reported, not gated (G3.2c): h, v of the file positions from F-M's, per group, over ALL compared points."""
    r = fm_run()
    rows = r["rows"]
    assert "kelp_status" in rows, "the output file has no kelp_status column"
    c, rel = O.fm_codes(), O.fm_release()
    tix = {float(t): k for k, t in enumerate(T_GRID)}
    k = np.array([tix[float(t)] for t in rows["t"]])
    pid = rows["particle_id"].astype(np.int64)
    kst = c["status"][pid, k]
    cmp_ = kst != 4                                            # compared points: a KELP status other than 4 (NaN rows are KELP's)
    n_expected = int((c["status"] != 4).sum())
    for col in ("x", "y", "z"):
        assert np.isfinite(rows[col]).all(), f"non-finite file {col}"
    for col in ("lon", "lat", "z"):
        assert np.isfinite(c[col][c["status"] != 4]).all(), f"non-finite KELP {col} where status != 4"
    assert int(cmp_.sum()) == n_expected, f"{int(cmp_.sum())} compared points, expected {n_expected} (ids with a row and a KELP status != 4)"
    h, v = O.separation(rows["x"][cmp_], rows["y"][cmp_], rows["z"][cmp_], c["lon"][pid[cmp_], k[cmp_]], c["lat"][pid[cmp_], k[cmp_]],
                        c["z"][pid[cmp_], k[cmp_]])
    grp = rel["group"][pid[cmp_]]
    equal32 = (np.float32(c["lon"][pid[cmp_], k[cmp_]]) == rows["x"][cmp_].astype(np.float32))
    record_property("n_points", n_expected)
    for g in GROUPS:
        m = grp == g
        record_property(f"{g}.h", O.stats_all(h[m]))
        record_property(f"{g}.v", O.stats_all(v[m]))
        record_property(f"{g}.n_x_equal_float32_kelp", int(equal32[m].sum()))


def test_sc3_5_alive_to_outside_transitions_per_day_and_group_reported(record_property):
    st, fr = file_pairs()
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    c, rel = O.fm_codes(), O.fm_release()

    def trans(s):
        return (s[:, :-1] == 1) & (s[:, 1:] == 3)

    tf, tk = trans(st), trans(c["status"])
    for d in range(5):
        for g in GROUPS:
            m = (rel["day"] == d) & (rel["group"] == g)
            record_property(f"transitions.day{d}.{g}", {"fork": int(tf[m].sum()), "kelp": int(tk[m].sum())})
    assert int(tf.sum()) == int(tk.sum()), "ALIVE -> OUTSIDE transitions: fork vs KELP totals"
    assert int(tk.sum()) >= 50, "F-M self-check (1)"


def test_sc6_mechanism_a_planted_nan_is_found_not_hidden_by_the_statistics():
    """v1.40 SC6 test idea: stats_all keeps NaN (nothing is dropped) and the finiteness assert finds it."""
    a = np.array([1.0, 2.0, np.nan, 4.0])
    s = O.stats_all(a)
    assert s["n"] == 4 and np.isnan(s["max"]), "NaN must propagate into the statistics (p0lib.stats would drop it)"
    assert not np.isfinite(a).all()
