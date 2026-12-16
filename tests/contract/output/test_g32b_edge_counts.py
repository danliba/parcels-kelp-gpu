"""G3.2b edge_counts_execute (tolerances.yaml P3.G3.2b edge_counts_execute; MERGE_SPEC v1.40 SC1, SC2, SC6, v1.41 AU3).

One ParticleSet holding every F-E case of ~/data/golden/p2/kelp_edge/cases.npz (108 cases; float64 start lon, lat, z; t = 0, or
t = 2400 s for the two S10 cases, release_step 2), default Particle, parity config (continuity + residual + parity = true; PX5, TF31),
execute([AdvectionRK4_3D_KELP, recorder], dt = 1200 s, runtime = 3600 s, output_file with outputdt = 1200 s); `recorder` is a user
kernel after the KELP kernel that records (step, particle_id, particles.state). particle_id = row order of the set.
Gated: (1) per case and T in {0, 1200, 2400, 3600} s the pair at T (SC1, from the file); at T = 0 it is (4, 0) for every particle
(v1.40 SC1: "At T = 0 KELP has no record ... its pair is (4, 0) for every particle", v1.39 O3: before step 0 every slot is
NOT_RELEASED), at T = 1200, 2400, 3600 s it equals F-E status / failure_reason at index T / 1200; (2) count(T, s, r) equal;
(3) kelp_state lon, lat, z after the call equal F-E index 3 within 1e-6 m (h and v separately); (4) the recorder saw state 51 for
every case whose F-E pair becomes (3, 1) in step n, 60 for (3, 2), in step n only, and Success in every other step it saw the
particle (a case is seen from its release step; OUTSIDE particles stay in the user kernels' view, v1.30). SC6: every compared
position finite, the number of compared points recorded and equal to the number of rows. The same set in reversed case order gives
the same per-case results (the cases are independent, v1.33 SL10).
"""
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels.kelp.run.interfaces as ri

DT = O.DT
TIMES = [0.0, 1200.0, 2400.0, 3600.0]


@functools.cache
def fe_run(reverse: bool = False):
    ec = p2lib.edge_cases()
    C = len(ec["case"])
    order = np.arange(C)[::-1] if reverse else np.arange(C)
    rs = ec["release_step"][order]
    t_rel = np.where(rs >= 0, rs * DT, 0.0)
    seen = []

    def Recorder(particles, fieldset):                            # noqa: N802 (Parcels kernel naming)
        seen.append((len(seen), np.asarray(particles.particle_id).copy(), np.asarray(particles.state).copy()))

    res = {"order": order, "t_release": t_rel, "seen": seen}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cfg = p2lib.parity_config(Path(tmp))
        pset = O.pset_of(ec["lon"][order, 0], ec["lat"][order, 0], ec["z"][order, 0], t=t_rel)
        out = tmp / "fe.parquet"
        O.execute(pset, [ri.AdvectionRK4_3D_KELP, Recorder], 3 * DT, out=out, outputdt=DT, config=cfg)
        res["rows"] = O.read_pq(out)[2]
        res["state"] = p2lib.snap(ri.kelp_state(pset))
    return res


def expected_pairs(order):
    """(status, reason) (C, 4) int16 per id: SC1 at T = 0, F-E at index 1..3."""
    ec = p2lib.edge_cases()
    st = ec["status"][order].astype(np.int16).copy()
    fr = ec["failure_reason"][order].astype(np.int16).copy()
    st[:, 0], fr[:, 0] = 4, 0
    return st, fr


def has_extras(r):
    """The run wrote the KELP-path file (O2 (2)): SC2 is a statement about execute with an output file."""
    return "kelp_status" in r["rows"] and "failure_reason" in r["rows"]


def file_pairs(r):
    rows = r["rows"]
    if "kelp_status" not in rows:
        return None, None
    C = len(r["order"])
    return O.pairs_at(rows, np.arange(C), r["t_release"], TIMES)


def test_sc2_1_pair_per_case_and_time_equals_the_fixture():
    r = fe_run()
    st, fr = file_pairs(r)
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    est, efr = expected_pairs(r["order"])
    assert not O.sc1_problems(st, fr), O.sc1_problems(st, fr)[:5]
    ec = p2lib.edge_cases()
    bad = [(str(ec["case"][r["order"][p]]), TIMES[k], (int(st[p, k]), int(fr[p, k])), (int(est[p, k]), int(efr[p, k])))
           for p, k in zip(*np.nonzero((st != est) | (fr != efr)))]
    assert not bad, f"{len(bad)} (case, T, file pair, F-E pair) differ, first: {bad[:4]}"


def test_sc2_2_counts_per_pair_and_time_equal_the_fixture(record_property):
    r = fe_run()
    st, fr = file_pairs(r)
    assert st is not None, "the output file has no kelp_status / failure_reason column"
    est, efr = expected_pairs(r["order"])
    got, want = O.counts_of(st, fr), O.counts_of(est, efr)
    assert np.array_equal(got, want), f"counts differ at T index {np.nonzero((got != want).any(axis=(1, 2)))[0].tolist()}"
    assert (got.sum(axis=(1, 2)) == len(r["order"])).all(), "every particle is counted at every T"
    record_property("counts_final", {f"{s},{q}": int(got[3, s, q]) for s in range(5) for q in range(5) if got[3, s, q]})


def test_sc2_3_final_state_equals_fe_index_3_within_1e6_m(record_property):
    r = fe_run()
    assert has_extras(r), "the output file has no kelp_status / failure_reason column"
    ec = p2lib.edge_cases()
    soa = r["state"]
    order = r["order"]
    slot = {int(p): k for k, p in enumerate(soa["particle_id"])}
    idx = np.array([slot[i] for i in range(len(order))])
    lon, lat, z = soa["lon"][idx], soa["lat"][idx], soa["z"][idx]
    for a, name in ((lon, "lon"), (lat, "lat"), (z, "z")):
        assert np.isfinite(a).all(), f"non-finite {name} in kelp_state (SC6), OUTSIDE particles included"
    h, v = O.separation(lon, lat, z, ec["lon"][order, 3], ec["lat"][order, 3], ec["z"][order, 3])
    record_property("max_h_m", float(h.max()))
    record_property("max_v_m", float(v.max()))
    record_property("n_points", int(len(order)))
    assert h.max() <= 1e-6 and v.max() <= 1e-6, f"max h {h.max():.3g} m, max v {v.max():.3g} m"
    assert np.array_equal(soa["kelp_status"][idx], ec["status"][order, 3]) and np.array_equal(soa["failure_reason"][idx], ec["failure_reason"][order, 3])


def test_sc2_4_a_user_kernel_sees_state_51_and_60_in_the_failing_step_only(record_property):
    r = fe_run()
    assert has_extras(r), "the output file has no kelp_status / failure_reason column"
    ec = p2lib.edge_cases()
    order = r["order"]
    per_id = {}
    for step, ids, states in r["seen"]:
        for p, s in zip(ids.tolist(), states.tolist()):
            per_id.setdefault(int(p), []).append((step, int(s)))
    n51 = n60 = 0
    bad = []
    for p in range(len(order)):
        c = order[p]
        rs = int(ec["release_step"][c])
        want = []
        for n in range(max(rs, 0), 3):
            s = 0
            if ec["status"][c, n] == 1 and ec["status"][c, n + 1] == 3:
                s = 51 if ec["failure_reason"][c, n + 1] == 1 else 60
            want.append((n, s))
        n51 += sum(1 for _, s in want if s == 51)
        n60 += sum(1 for _, s in want if s == 60)
        if per_id.get(p, []) != want:
            bad.append((str(ec["case"][c]), per_id.get(p, []), want))
    record_property("n_state_51", n51)
    record_property("n_state_60", n60)
    assert n51 > 0 and n60 > 0, "the fixture must contain (3, 1) and (3, 2) transitions"
    assert not bad, f"{len(bad)} cases: the recorder's view differs from the F-E transitions (case, seen, expected), first: {bad[:2]}"


def test_sc6_every_file_position_is_finite_and_the_points_are_counted(record_property):
    r = fe_run()
    rows = r["rows"]
    assert has_extras(r), "the output file has no kelp_status / failure_reason column"
    n_rows = len(rows["t"])
    record_property("n_rows", int(n_rows))
    for c in ("x", "y", "z"):
        assert np.isfinite(rows[c]).all(), f"non-finite {c} in the file (OUTSIDE particles included)"
    # rows: T = 0, 1200: every case but the 2 released at 2400; T = 2400, 3600: every case
    C = len(r["order"])
    n_s10 = int((r["t_release"] > 0).sum())
    assert n_rows == (C - n_s10) * 2 + C * 2, f"{n_rows} rows"


def test_reversed_case_order_gives_the_same_per_case_results():
    f, b = fe_run(False), fe_run(True)
    stf, frf = file_pairs(f)
    stb, frb = file_pairs(b)
    assert stf is not None and stb is not None
    C = len(f["order"])
    inv = np.empty(C, int)
    inv[b["order"]] = np.arange(C)                           # case c sits at id inv[c] in the reversed set
    assert np.array_equal(stf, stb[inv]) and np.array_equal(frf, frb[inv]), "per-case pairs differ with the case order"
    sf, sb = f["state"], b["state"]
    slot_f = {int(p): k for k, p in enumerate(sf["particle_id"])}
    slot_b = {int(p): k for k, p in enumerate(sb["particle_id"])}
    for c in range(C):
        for col in ("lon", "lat", "z"):
            x, y = sf[col][slot_f[c]], sb[col][slot_b[int(inv[c])]]
            assert O.bits64(np.array([x]))[0] == O.bits64(np.array([y]))[0], f"case {c} {col} depends on the set order"


# ---- SC1 mechanism (test idea of v1.40 SC1): needs no fork code
def _synthetic():
    ids = np.arange(3)
    t_rel = np.array([0.0, 0.0, 2400.0])
    rows = {"t": np.array([0.0, 0.0, 1200.0, 1200.0, 2400.0, 2400.0, 2400.0]),
            "particle_id": np.array([0, 1, 0, 1, 0, 1, 2]), "kelp_status": np.array([4, 4, 1, 3, 1, 3, 4], np.int8),
            "failure_reason": np.array([0, 0, 0, 1, 0, 1, 0], np.int8)}
    return ids, t_rel, rows


def test_sc1_mechanism_counts_of_a_synthetic_file_and_failures():
    ids, t_rel, rows = _synthetic()
    st, fr = O.pairs_at(rows, ids, t_rel, [0.0, 1200.0, 2400.0])
    assert not O.sc1_problems(st, fr)
    assert st[2].tolist() == [4, 4, 4], "id 2, released at 2400 s, counts NOT_RELEASED before without a row"
    cnt = O.counts_of(st, fr)
    assert cnt[2, 1, 0] == 1 and cnt[2, 3, 1] == 1 and cnt[2, 4, 0] == 1
    lacking = {k: np.delete(v, 2) for k, v in rows.items()}               # id 0's row at 1200 s removed
    st2, fr2 = O.pairs_at(lacking, ids, t_rel, [0.0, 1200.0, 2400.0])
    assert O.sc1_problems(st2, fr2) == [(0, 1, "missing")]
    bad = dict(rows)
    bad["failure_reason"] = rows["failure_reason"].copy()
    bad["failure_reason"][2] = 2                                          # (1, 2) is no pair of v1.12
    st3, fr3 = O.pairs_at(bad, ids, t_rel, [0.0, 1200.0, 2400.0])
    assert O.sc1_problems(st3, fr3) == [(0, 1, "pair (1, 2)")]
