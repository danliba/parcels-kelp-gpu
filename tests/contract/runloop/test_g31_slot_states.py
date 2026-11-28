"""G3.1 release_write (tolerances.yaml P3.G3.1 release_write; MERGE_SPEC v1.33 SL1, SL3, SL4, SL11; v1.24 K5 (0)). Exact.

SL1  every slot's (state before a step, state after it) pair over the SL8 scenario is one of the transitions or unchanged
     (observed between execute calls, one call per step: within one step the phases run in the order sweep RETIRED -> FREE,
     write FREE -> PENDING, activate PENDING -> ACTIVE, delete ACTIVE -> RETIRED, so a pair like FREE -> ACTIVE is a
     composition; the SL8 scenario writes 72 steps ahead, so the only composition it shows is FREE -> ACTIVE at step 0 and
     RETIRED -> PENDING at a sweeping write); no PENDING -> RETIRED / FREE, no ACTIVE -> PENDING / FREE; an OUTSIDE particle
     stays ACTIVE.
SL3  `release_into_soa` order through the run path: the lowest FREE slots in queue order (slots {2, 5, 9} freed by the sweep
     take the next three queued particles in that order).
SL4  `free_retired` (function level): FREE values, other slots unchanged, no array rebound, ascending slots returned; the
     lazy sweep through the run path: no sweep while a FREE slot remains (the RETIRED slot keeps its values), a sweep frees
     EVERY RETIRED slot, a release write after a sweep reuses the lowest slot.
SL11 an `add` between execute calls changes no slot (it only queues); a particle written in step n for release_step n is ACTIVE
     (ALIVE) after step n (write before `activate_pending`).
The ids of the added particles (SL6) are asserted in test_g31_add_ids.py; "RETIRED slot keeps every column" is also asserted in
the Phase 2 test test_g23_user_writes (5).
"""
import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

F, P, A, R = (int(ri.SlotState.FREE), int(ri.SlotState.PENDING), int(ri.SlotState.ACTIVE), int(ri.SlotState.RETIRED))
ALLOWED = {(F, F), (P, P), (A, A), (R, R), (F, P), (P, A), (A, R), (R, F), (R, P)}   # + (F, A) at step 0 only


def _small(fs, n, t_s=None, start=0):
    lon, lat, z = _rl.positions(start, n)
    return _rl.make_set(fs, lon, lat, z, t_s)


# ---------------------------------------------------------------------------------------------- SL1
def test_sl1_transitions_over_the_sl8_scenario():
    res = _rl.sl8_stepwise(350)
    obs = res["obs"]
    assert len(obs) == 432
    prev = None
    bad = []
    for n, o in enumerate(obs):
        cur = o["snap"]["slot_state"]
        if prev is not None:
            for p in range(len(cur)):
                pair = (int(prev[p]), int(cur[p]))
                if pair not in ALLOWED:
                    bad.append((n, p, pair))
        else:
            # step 0: slots start FREE; everything written at step 0 is PENDING or (release_step 0) ACTIVE
            assert set(cur.tolist()) <= {F, P, A}
        prev = cur
    assert not bad, f"slot-state pairs that are no transition of SL1 (step, slot, (before, after)): {bad[:5]}"
    # ACTIVE -> RETIRED only for slots whose particle was deleted: the age rule of SL7 (2 days = 144 steps after the activation)
    states_seen = set(np.unique(np.concatenate([o["snap"]["slot_state"] for o in obs])).tolist())
    assert {P, A, R, F} <= states_seen


def test_sl1_a_planted_pending_to_retired_would_be_reported():
    """The checker of the test above on a planted sequence: one PENDING -> RETIRED pair is outside ALLOWED."""
    res = _rl.sl8_stepwise(350)
    cur = res["obs"][100]["snap"]["slot_state"].copy()
    pend = np.flatnonzero(cur == P)
    assert len(pend) > 0, "no PENDING slot at step 100 of the SL8 scenario"
    planted = cur.copy()
    planted[pend[0]] = R
    assert (int(cur[pend[0]]), int(planted[pend[0]])) not in ALLOWED


def test_sl1_outside_particle_stays_active():
    s3 = _rl.s3_start()
    assert s3 is not None, "the F-E fixture has no S3 case"
    lon, lat, z, n_t = s3
    fs = p2lib.shared_fieldset()
    pset = _rl.make_set(fs, np.append(_rl.positions(0, 3)[0], lon), np.append(_rl.positions(0, 3)[1], lat),
                        np.append(_rl.positions(0, 3)[2], z))
    steps = n_t + 2
    with _rl.run_env(_rl.scratch("sl1_outside")):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], steps)
    o = _rl.observe(pset)
    assert o["clock"].step_next == steps
    soa = o["snap"]
    pid = 3
    assert soa["kelp_status"][pid] == ri.KelpStatus.OUTSIDE and soa["failure_reason"][pid] == 2
    assert soa["slot_state"][pid] == A, "an OUTSIDE particle must stay ACTIVE (OPEN-12 (a), SL1)"


# ---------------------------------------------------------------------------------------------- SL3 / SL4 through the run path
def _twelve(fs, capacity, extra_kernels=()):
    """12 particles at t = 0 (ids 0..11) in capacity slots; ids 2, 5, 9 deleted in step 0 (call index 0)."""
    pset = _small(fs, 12)
    kernels = [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({0: [2, 5, 9]}), *extra_kernels]
    return pset, kernels


def test_sl3_sl4_sweep_frees_every_retired_slot_and_new_ids_take_the_lowest_free_slots(tmp_path):
    fs = p2lib.shared_fieldset()
    pset, kernels = _twelve(fs, 12)
    with _rl.run_env(tmp_path, 12):
        _rl.run_steps(pset, kernels, 1)
        o0 = _rl.observe(pset)
        soa0 = o0["snap"]
        assert o0["capacity"] == 12
        assert [int(soa0["slot_state"][p]) for p in (2, 5, 9)] == [R, R, R]
        assert o0["clock"].next_id == 12
        # three particles released at step 1; SL6 gives them ids 12, 13, 14; the write at step 1 needs 3 slots, none FREE
        lon, lat, z = _rl.positions(100, 3)
        pset.add(_rl.make_set(fs, lon, lat, z, np.full(3, _rl.DT)))
        o1 = _rl.observe(pset)
        assert all(_rl.same_array(o1["snap"][f], soa0[f]) for f in soa0), "add changed a slot (SL11)"
        _rl.run_steps(pset, kernels, 1)
    o2 = _rl.observe(pset)
    s = o2["snap"]
    assert [int(s["particle_id"][p]) for p in (2, 5, 9)] == [12, 13, 14], "SL3: lowest FREE slots in queue order"
    assert [int(s["slot_state"][p]) for p in (2, 5, 9)] == [A, A, A], "released at step 1: ACTIVE after step 1 (SL11)"
    # untouched slots equal their value after step 0 except for the movement of the step (ids unchanged)
    others = [p for p in range(12) if p not in (2, 5, 9)]
    assert [int(s["particle_id"][p]) for p in others] == [int(soa0["particle_id"][p]) for p in others]
    assert len(o2["queue"].particle_id) == 0


def test_sl4_no_sweep_while_a_free_slot_remains(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _small(fs, 12)
    kernels = [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({0: [2]})]
    with _rl.run_env(tmp_path, 13):
        _rl.run_steps(pset, kernels, 1)
        o0 = _rl.observe(pset)
        lon, lat, z = _rl.positions(100, 1)
        pset.add(_rl.make_set(fs, lon, lat, z, np.full(1, _rl.DT)))
        _rl.run_steps(pset, kernels, 1)
    o1 = _rl.observe(pset)
    s0, s1 = o0["snap"], o1["snap"]
    assert o0["capacity"] == 13 and s0["slot_state"][12] == F and s0["slot_state"][2] == R
    assert s1["particle_id"][12] == 12 and s1["slot_state"][12] == A, "the new id goes into the FREE slot 12"
    assert s1["slot_state"][2] == R, "no sweep while a FREE slot remains (lazy, SL4)"
    for f in ("particle_id", "lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "elem", "state"):
        assert _rl.bits(s1[f][[2]]) == _rl.bits(s0[f][[2]]), f"RETIRED slot 2 changed its {f}"


def test_sl4_swept_slots_hold_the_free_values_and_the_sweep_frees_all_retired(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _small(fs, 12)
    kernels = [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({0: [2, 5, 9]})]
    with _rl.run_env(tmp_path, 12):
        _rl.run_steps(pset, kernels, 1)
        lon, lat, z = _rl.positions(100, 1)
        pset.add(_rl.make_set(fs, lon, lat, z, np.full(1, _rl.DT)))
        _rl.run_steps(pset, kernels, 1)
    s = _rl.observe(pset)["snap"]
    assert s["particle_id"][2] == 12 and s["slot_state"][2] == A
    for p in (5, 9):                                     # every RETIRED slot was freed by the same sweep
        assert s["slot_state"][p] == F and s["particle_id"][p] == -1 and s["kelp_status"][p] == 0
        assert s["failure_reason"][p] == 0 and s["elem"][p] == -1 and s["state"][p] == 0
        assert s["lon"][p] == 0.0 and s["lat"][p] == 0.0 and s["z"][p] == 0.0 and s["t_release"][p] == 0.0


# ---------------------------------------------------------------------------------------------- SL4 free_retired
def _soa_with_retired():
    soa = ri.allocate_soa(8)
    n = 6
    lon = np.arange(n, dtype=np.float64) + 0.25
    ri.release_into_soa(soa, lon, lon + 10.0, lon + 100.0, np.arange(n, dtype=np.float64) * 1200.0, 7)
    soa.slot_state[:n] = A
    soa.kelp_status[:n] = ri.KelpStatus.ALIVE
    soa.slot_state[1] = R
    soa.slot_state[4] = R
    soa.kelp_status[4] = ri.KelpStatus.OUTSIDE
    soa.failure_reason[4] = ri.FailureReason.OUT_OF_BOUNDS
    soa.elem[:n] = np.arange(n, dtype=np.int32)
    soa.state[:n] = 51
    return soa


def test_free_retired_gives_the_free_values_and_leaves_everything_else():
    soa = _soa_with_retired()
    before = p2lib.snap(soa)
    ptr = {f: getattr(soa, f).__array_interface__["data"][0] for f in p2lib.SOA_FIELDS}
    objs = {f: getattr(soa, f) for f in p2lib.SOA_FIELDS}
    freed = kio.free_retired(soa)
    assert freed.dtype == np.int64 and freed.tolist() == [1, 4]
    for f in p2lib.SOA_FIELDS:
        assert getattr(soa, f) is objs[f], f"{f} was rebound"
        assert getattr(soa, f).__array_interface__["data"][0] == ptr[f]
    for p in (1, 4):
        assert soa.particle_id[p] == -1 and soa.lon[p] == 0.0 and soa.lat[p] == 0.0 and soa.z[p] == 0.0
        assert soa.t_release[p] == 0.0 and soa.kelp_status[p] == 0 and soa.failure_reason[p] == 0
        assert soa.slot_state[p] == F and soa.elem[p] == -1 and soa.state[p] == 0
    keep = [p for p in range(8) if p not in (1, 4)]
    for f in p2lib.SOA_FIELDS:
        assert _rl.bits(getattr(soa, f)[keep]) == _rl.bits(before[f][keep]), f"slot(s) other than 1, 4 changed in {f}"
    assert kio.free_retired(soa).tolist() == [], "a second sweep frees nothing"


def test_free_retired_never_frees_pending_active_or_free_slots():
    soa = ri.allocate_soa(4)
    ri.release_into_soa(soa, np.array([1.0, 2.0]), np.array([3.0, 4.0]), np.array([5.0, 6.0]), np.array([0.0, 0.0]), 0)
    soa.slot_state[1] = A
    before = p2lib.snap(soa)
    assert kio.free_retired(soa).size == 0
    after = p2lib.snap(soa)
    assert all(_rl.bits(before[f]) == _rl.bits(after[f]) for f in before)


# ---------------------------------------------------------------------------------------------- SL11
def test_sl11_add_between_execute_calls_changes_no_slot_until_the_next_step(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _small(fs, 6)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
        before = _rl.observe(pset)
        lon, lat, z = _rl.positions(50, 4)
        pset.add(_rl.make_set(fs, lon, lat, z, np.full(4, 4 * _rl.DT)))
        after = _rl.observe(pset)
    assert all(_rl.same_array(before["snap"][f], after["snap"][f]) for f in before["snap"])
    assert before["queue"].particle_id.tolist() == []
    assert after["queue"].particle_id.tolist() == [6, 7, 8, 9], "add only queues (SL11, SL6)"
    assert after["clock"].step_next == before["clock"].step_next == 3


def test_sl11_a_particle_due_at_step_n_is_written_and_activated_in_step_n(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _small(fs, 6)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
        lon, lat, z = _rl.positions(50, 2)
        pset.add(_rl.make_set(fs, lon, lat, z, np.full(2, 3 * _rl.DT)))       # release_step 3 = the next step
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
    s = _rl.observe(pset)["snap"]
    slots = [int(np.flatnonzero(s["particle_id"] == i)[0]) for i in (6, 7)]
    assert [int(s["slot_state"][p]) for p in slots] == [A, A]
    assert [int(s["kelp_status"][p]) for p in slots] == [int(ri.KelpStatus.ALIVE)] * 2
    assert [float(s["t_release"][p]) for p in slots] == [3 * _rl.DT] * 2
