"""G3.2a output_rows (tolerances.yaml P3.G3.2a output_rows; MERGE_SPEC v1.39 O3, O4, O5, O6, O13, O14 / v1.14 I4). Exact.

Default float32 Particle, KELP path, W10, default config (continuity + fixw), dt = 1200 s, outputdt = dt unless stated.

SEG (O3, O13 in process): 5 particles, one execute call of ONE step per segment (6 segments), each with its own ParticleFile:
id 0, id 3 main-set; id 1 the first F-E S2 start (fails in step 0); id 2 released at 3 dt; id 4 deleted by a user kernel in step 2
(a user kernel after the KELP kernel). After each call: the last write of that call's file vs `kelp_output_codes` and
`kelp_state` (pair, t == the clock, x, y, z == the float32 cast of the SoA values, bit for bit), the first write of the next call's
file == the last write of this one (the rows depend only on Parcels' data and the SoA at the boundary, O13).

LONG (O4, O5, I4 / O14): the O4 test-idea set, one execute of 150 steps (180000 s): id 0 deleted by a user kernel in step 5 (rows at
0..5 dt only); id 1 an F-E S2 start (row at every write, (4, 0) at T = 0 by O3 / SC1, then F-E's pairs, (3, 1) from the write after
its failing step); id 2 released at 3 dt ((4, 0) row at 3 dt first); id 3 released 2 days after the start (queued: L = 72; first
row at its release time); ids 4..7 main-set controls. At T = 0 every pair is (4, 0): before step 0 every particle is NOT_RELEASED
(v1.12 S10, v1.40 SC1); the writer runs after the K3 setup (O6 (1)).
"""
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels
import parcels.kelp.io.interfaces as io_i
import parcels.kelp.run.interfaces as ri

DT = O.DT
N_LONG = 150
TWO_DAYS = 172800.0


def _deleter(calls, step, pid):
    def DeleteAtStep(particles, fieldset):                        # noqa: N802 (Parcels kernel naming)
        n = calls[0]
        calls[0] += 1
        if n == step:
            sel = np.asarray(particles.particle_id) == pid
            particles.state = np.where(sel, parcels.StatusCode.Delete, particles.state)
    return DeleteAtStep


def _start(n_main_rows):
    """ids 0..: lon, lat, z of [main row 0, S2 case, main row 2, main row 3, main row 4 ...] (float64)."""
    lon, lat, z = O.release_xyz(8)
    s2 = O.edge_case("S2", 0)
    lon[1], lat[1], z[1] = s2[0], s2[1], s2[2]
    return lon[:n_main_rows], lat[:n_main_rows], z[:n_main_rows], s2[3]


def _rows_by_id(path):
    out = {}
    for g in O.row_groups(path):
        T = float(np.unique(g["t"])[0]) if len(g["t"]) else None
        for k, pid in enumerate(g["particle_id"].tolist()):
            st, fr = g.get("kelp_status"), g.get("failure_reason")
            out.setdefault(pid, []).append((T, -1 if st is None else int(st[k]), -1 if fr is None else int(fr[k]),
                                            tuple(g[c][k] for c in ("x", "y", "z"))))
    return out


# ------------------------------------------------------------------------------------------------- the runs
@functools.cache
def seg_run():
    lon, lat, z, _ = _start(5)
    res = {"segments": []}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cfg = O.default_cfg(tmp)
        pset = O.pset_of(lon, lat, z, t=[0, 0, 3 * DT, 0, 0])
        kernels = [ri.AdvectionRK4_3D_KELP, _deleter([0], 2, 4)]
        for i in range(1, 7):
            out = tmp / f"seg{i}.parquet"
            O.execute(pset, kernels, DT, out=out, outputdt=DT, config=cfg)
            groups = O.row_groups(out)
            soa = ri.kelp_state(pset)
            ids = [int(p) for p in (groups[-1]["particle_id"] if groups else [])]
            try:
                st, fr = io_i.kelp_output_codes(pset, np.asarray(ids, np.int64))
            except NotImplementedError as e:                       # recorded; the tests fail on it (a stub)
                res["segments"].append({"i": i, "groups": groups, "error": e})
                continue
            res["segments"].append({"i": i, "groups": groups, "ids": ids, "codes": (st.copy(), fr.copy()),
                                    "state": p2lib.snap(soa)})
    return res


@functools.cache
def long_run():
    lon, lat, z, case = _start(8)
    t = np.array([0, 0, 3 * DT, TWO_DAYS, 0, 0, 0, 0], np.float64)
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cfg = O.default_cfg(tmp)
        pset = O.pset_of(lon, lat, z, t=t)
        path = tmp / "long.parquet"
        O.execute(pset, [ri.AdvectionRK4_3D_KELP, _deleter([0], 5, 0)], N_LONG * DT, out=path, outputdt=DT, config=cfg)
        out["groups"] = O.row_groups(path)
        out["rows"] = _rows_by_id(path)
        out["state"] = p2lib.snap(ri.kelp_state(pset))
        out["case"] = case
    return out


# ------------------------------------------------------------------------------------------------- O3
def test_o3_every_segments_last_write_equals_kelp_output_codes_and_the_cast_soa_values():
    segs = seg_run()["segments"]
    assert len(segs) == 6
    for s in segs:
        assert "error" not in s, f"kelp_output_codes failed in segment {s['i']}: {s['error']}"
        groups = s["groups"]
        assert len(groups) == 2 and "kelp_status" in groups[-1], f"segment {s['i']}: {len(groups)} row groups (initial + final write)"
        g, T = groups[-1], s["i"] * DT
        ids = g["particle_id"]
        assert (g["t"] == T).all(), f"segment {s['i']}: t is not the clock {T}"
        st, fr = s["codes"]
        assert np.array_equal(g["kelp_status"], st) and np.array_equal(g["failure_reason"], fr), f"segment {s['i']}: pair != kelp_output_codes"
        soa = s["state"]
        slot = {int(p): k for k, p in enumerate(soa["particle_id"])}
        for col, f in (("x", "lon"), ("y", "lat"), ("z", "z")):
            want = np.array([soa[f][slot[int(p)]] for p in ids], np.float64)
            assert np.array_equal(O.bits32(g[col]), O.bits32(want.astype(np.float32))), f"segment {s['i']}: {col} != float32(SoA {f})"
        have = {int(p): (int(a), int(b)) for p, a, b in zip(ids, g["kelp_status"], g["failure_reason"])}
        for p, pair in have.items():
            assert pair == (int(soa["kelp_status"][slot[p]]), int(soa["failure_reason"][slot[p]])), (s["i"], p)


def test_o3_pairs_follow_the_state_machine_across_the_segments():
    segs = seg_run()["segments"]
    pair = lambda s, p: next(((int(a), int(b)) for q, a, b in zip(s["groups"][-1]["particle_id"], s["groups"][-1]["kelp_status"],
                                                                 s["groups"][-1]["failure_reason"]) if int(q) == p), None)   # noqa: E731
    g0 = segs[0]["groups"][0]
    assert "kelp_status" in g0
    assert set(zip(g0["kelp_status"].tolist(), g0["failure_reason"].tolist())) == {(4, 0)}, "initial write: every particle NOT_RELEASED"
    assert [pair(s, 0) for s in segs] == [(1, 0)] * 6
    assert [pair(s, 1) for s in segs] == [(3, 1)] * 6, "the S2 start fails in step 0 and stays (3, 1)"
    assert [pair(s, 2) for s in segs] == [None, None, (4, 0), (1, 0), (1, 0), (1, 0)], "released at 3 dt: first row at 3 dt (4, 0)"
    assert [pair(s, 4) for s in segs] == [(1, 0), (1, 0), None, None, None, None], "deleted in step 2: last row at 2 dt (the write after step 1)"


def test_o13_the_first_write_of_the_next_call_equals_the_last_write_of_this_call():
    segs = seg_run()["segments"]
    for a, b in zip(segs[:-1], segs[1:]):
        ga, gb = a["groups"][-1], b["groups"][0]
        assert set(ga) == set(gb) and "kelp_status" in ga
        for c in ga:
            assert ga[c].dtype == gb[c].dtype and ga[c].tobytes() == gb[c].tobytes(), f"segment {a['i']} -> {b['i']}: column {c}"


# ------------------------------------------------------------------------------------------------- O4
def test_o4_rows_per_particle_follow_the_state_rule():
    r = long_run()
    rows, T = r["rows"], [k * DT for k in range(N_LONG + 1)]
    assert all("kelp_status" in g for g in r["groups"][:1]), "KELP-path file expected"
    assert [x[0] for x in rows[0]] == T[:6], "id 0 (deleted in step 5): rows at 0 .. 5 dt only"
    assert [x[0] for x in rows[1]] == T, "id 1 (OUTSIDE from the write after step 0): a row at every write"
    assert [x[0] for x in rows[2]] == T[3:], "id 2 released at 3 dt: first row at 3 dt"
    assert [x[0] for x in rows[3]] == [t for t in T if t >= TWO_DAYS], "id 3 (queued 2 days): first row at its release time"
    for pid in (4, 5, 6, 7):
        assert [x[0] for x in rows[pid]] == T, f"id {pid}: a row at every write"
    assert sorted(rows) == list(range(8))


def test_o4_codes_of_the_designed_particles():
    r = long_run()
    rows = r["rows"]
    ec = p2lib.edge_cases()
    c = r["case"]
    want1 = [(4, 0)] + [(int(ec["status"][c, min(k, 3)]), int(ec["failure_reason"][c, min(k, 3)])) for k in range(1, N_LONG + 1)]
    assert [(x[1], x[2]) for x in rows[1]] == want1, "id 1: (4, 0) at 0, then the F-E S2 pairs, (3, 1) from the write after the failing step"
    p2 = [(x[1], x[2]) for x in rows[2]]
    assert p2[0] == (4, 0) and p2[1] == (1, 0), "id 2: (4, 0) at its release time, ALIVE from the next write"
    p3 = [(x[1], x[2]) for x in rows[3]]
    assert p3[0] == (4, 0) and all(s in ((1, 0), (3, 1), (3, 2)) for s in p3[1:])
    for pid in (0, 4, 5, 6, 7):
        p = [(x[1], x[2]) for x in rows[pid]]
        assert p[0] == (4, 0), f"id {pid}: NOT_RELEASED at T = 0"
        assert set(p[1:]) <= {(1, 0), (3, 1), (3, 2)}, f"id {pid}: pairs {set(p)}"
    assert set(O.PAIRS_V112) >= {(x[1], x[2]) for v in rows.values() for x in v}, "only the pairs of v1.12"


def test_o4_retired_particle_never_has_a_row_after_its_deletion_step():
    r = long_run()
    row0 = r["rows"][0]
    assert max(x[0] for x in row0) == 5 * DT, "a RETIRED particle leaves Parcels' data in its deletion step (step 5): no row at 6 dt"
    assert (row0[-1][1], row0[-1][2]) == (1, 0), "its last row is the state before the deletion step"


def test_o3_last_write_pair_equals_the_kelp_state_pair_and_x_is_float32_of_the_soa():
    r = long_run()
    soa = r["state"]
    slot = {int(p): k for k, p in enumerate(soa["particle_id"]) if int(p) >= 0}
    last = r["groups"][-1]
    assert "kelp_status" in last
    for k, pid in enumerate(last["particle_id"].tolist()):
        s = slot[int(pid)]
        assert (int(last["kelp_status"][k]), int(last["failure_reason"][k])) == (int(soa["kelp_status"][s]), int(soa["failure_reason"][s]))
        for col, f in (("x", "lon"), ("y", "lat"), ("z", "z")):
            assert O.bits32(last[col][k:k + 1])[0] == O.bits32(np.float32(soa[f][s:s + 1]))[0], (pid, col)
    assert set(last["particle_id"].tolist()) == {1, 2, 3, 4, 5, 6, 7}


# ------------------------------------------------------------------------------------------------- O5, I4 / O14
def test_o5_rows_in_ascending_particle_id_in_every_row_group_and_row_groups_in_time_order():
    r = long_run()
    assert "kelp_status" in r["groups"][0]
    for g in r["groups"]:
        assert (np.diff(g["particle_id"]) > 0).all(), "particle_id must increase within a write"
    ts = [float(np.unique(g["t"])[0]) for g in r["groups"]]
    assert ts == sorted(ts) and len(set(ts)) == len(ts)


def test_o5_ids_out_of_order_keep_parcels_data_order_not_slot_order(tmp_path):
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(4)
    pset = O.pset_of(lon, lat, z, particle_ids=[7, 2, 5, 0])
    out = tmp_path / "order.parquet"
    O.execute(pset, [ri.AdvectionRK4_3D_KELP], 2 * DT, out=out, outputdt=DT, config=cfg)
    groups = O.row_groups(out)
    assert len(groups) == 3 and "kelp_status" in groups[0]
    for g in groups:
        assert g["particle_id"].tolist() == [7, 2, 5, 0], "Parcels' data order (creation order), as stock"


def test_i4_o14_the_ids_in_the_file_are_the_ids_ever_released():
    r = long_run()
    seen = set()
    for g in r["groups"]:
        seen |= set(g["particle_id"].tolist())
    assert "kelp_status" in r["groups"][0]
    assert seen == set(range(8)), seen


# ------------------------------------------------------------------------------------------------- O6
def _fresh(tmp_path, n=5):
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(n)
    return O.pset_of(lon, lat, z), cfg


def test_o6_outputdt_not_a_multiple_of_dt_is_refused_before_the_initial_write(tmp_path):
    pset, cfg = _fresh(tmp_path)
    out = tmp_path / "a.parquet"
    with pytest.raises(ValueError) as ei:
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 3 * DT, out=out, outputdt=1800.0, config=cfg)
    assert "1800" in str(ei.value) and "1200" in str(ei.value)
    assert not out.exists()


def test_o6_r30_step_grid_refusal_leaves_no_output_file(tmp_path):
    """dt = 6400 s on daily records (v1.35 R30): ValueError at setup, no file (O6 (1)); a window that is not whole steps too."""
    pset, cfg = _fresh(tmp_path)
    out = tmp_path / "b.parquet"
    with pytest.raises(ValueError):
        O.execute(pset, [ri.AdvectionRK4_3D_KELP], 12800.0, out=out, outputdt=6400.0, dt=6400.0, config=cfg)
    assert not out.exists()
    pset2, cfg2 = _fresh(tmp_path)
    out2 = tmp_path / "c.parquet"
    with pytest.raises(ValueError):
        O.execute(pset2, [ri.AdvectionRK4_3D_KELP], 1500.0, out=out2, outputdt=DT, config=cfg2)
    assert not out2.exists(), "runtime 1500 s is not a whole number of steps of 1200 s (K3 (6))"


def test_o6_outputdt_14400_writes_at_0_14400_and_the_initial_write_has_the_setup_pairs(tmp_path):
    pset, cfg = _fresh(tmp_path)
    out = tmp_path / "d.parquet"
    O.execute(pset, [ri.AdvectionRK4_3D_KELP], O.DAY, out=out, outputdt=14400.0, config=cfg)
    groups = O.row_groups(out)
    assert [float(np.unique(g["t"])[0]) for g in groups] == [0.0, 14400.0, 28800.0, 43200.0, 57600.0, 72000.0, 86400.0]
    assert "kelp_status" in groups[0], "KELP-path file expected"
    assert set(zip(groups[0]["kelp_status"].tolist(), groups[0]["failure_reason"].tolist())) == {(4, 0)}
    assert (groups[-1]["kelp_status"] != 4).all(), "after one day every particle has been released"


# ------------------------------------------------------------------------------------------------- O13
def _eq_groups(a, b):
    if len(a) != len(b):
        return False
    return all(set(x) == set(y) and all(x[c].dtype == y[c].dtype and x[c].tobytes() == y[c].tobytes() for c in x) for x, y in zip(a, b))


def _split_case(tmp_path, outputdt, tc_steps, total_steps):
    """-> dict with U (unbroken), U' (in-process split), A, B (checkpoint + resume) file groups."""
    cfg = O.default_cfg(tmp_path)
    lon, lat, z = O.release_xyz(10)
    fs = p2lib.shared_fieldset()
    K = [ri.AdvectionRK4_3D_KELP]
    res = {}
    u = O.pset_of(lon, lat, z)
    O.execute(u, K, total_steps * DT, out=tmp_path / "U.parquet", outputdt=outputdt, config=cfg)
    res["U"] = O.row_groups(tmp_path / "U.parquet")
    up = O.pset_of(lon, lat, z)
    O.execute(up, K, tc_steps * DT, out=tmp_path / "U1.parquet", outputdt=outputdt, config=cfg)
    O.execute(up, K, (total_steps - tc_steps) * DT, out=tmp_path / "U2.parquet", outputdt=outputdt, config=cfg)
    res["U1"], res["U2"] = O.row_groups(tmp_path / "U1.parquet"), O.row_groups(tmp_path / "U2.parquet")
    a = O.pset_of(lon, lat, z)
    O.execute(a, K, tc_steps * DT, out=tmp_path / "A.parquet", outputdt=outputdt, config=cfg)
    res["A"] = O.row_groups(tmp_path / "A.parquet")
    ck = tmp_path / "ck.npz"
    io_i.write_checkpoint(a, ck)
    b = io_i.resume_from_checkpoint(fs, parcels.Particle, ck)
    O.execute(b, K, (total_steps - tc_steps) * DT, out=tmp_path / "B.parquet", outputdt=outputdt, config=cfg)
    res["B"] = O.row_groups(tmp_path / "B.parquet")
    return res


def _t(groups):
    return [float(np.unique(g["t"])[0]) for g in groups]


def test_o13_case_i_tc_on_the_output_grid_b_equals_u_from_tc_and_a_equals_u_up_to_tc(tmp_path):
    r = _split_case(tmp_path, DT, 3, 6)
    assert "kelp_status" in r["U"][0]
    assert _t(r["B"]) == [3600.0, 4800.0, 6000.0, 7200.0]
    ub = [g for g in r["U"] if float(g["t"][0]) >= 3600.0]
    ua = [g for g in r["U"] if float(g["t"][0]) <= 3600.0]
    assert _eq_groups(r["B"], ub), "B's row groups (first = the initial write at tc) != U's from tc"
    assert _eq_groups(r["A"], ua), "A != U for t <= tc"


def test_o13_case_ii_tc_off_the_output_grid_b_equals_the_in_process_split_second_file(tmp_path):
    r = _split_case(tmp_path, 2 * DT, 3, 6)
    assert "kelp_status" in r["U"][0]
    assert _t(r["B"]) == [3600.0, 6000.0], "the resumed call writes at tc + k outputdt"
    assert _t(r["U"]) == [0.0, 2400.0, 4800.0, 7200.0]
    assert _eq_groups(r["B"], r["U2"]), "B != U'2 (O13: the in-process control split)"
    assert _eq_groups(r["A"], r["U1"]), "A != U'1"
    ua = [g for g in r["U"] if float(g["t"][0]) <= 3600.0]
    assert _eq_groups(r["A"], ua), "file A vs U for the times present in both (t <= tc)"
