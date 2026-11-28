"""G3.1 release_write (tolerances.yaml P3.G3.1 release_write; MERGE_SPEC v1.33 SL2, SL5, SL7). Exact; ValueError where stated.

SL2 release queue and write: 600 particles, 100 per day at days 0..5 (dt 1200 s, L = 72): after the write of step 0 exactly the
    200 particles with release_step <= 72 have slots (release_step 0 and 72), the queue holds the other 400 in (release_step,
    particle_id) order with the float64 release values; at step 1 none is added; the day-2 particles (release_step 144) get
    slots at step 72 (not before) and are PENDING until step 144; the queue order is (release_step, id) also for a set whose
    particles are created out of release order; a backward run queues by (t_release - t_run_start) / dt with dt < 0; a set
    whose particles all lie within one day of the start is written completely at step 0 (Phase 2 behaviour).
SL5 capacity: PARCELS_KELP_CAPACITY (300): the scenario "100 per day, lifetime 2 days" runs 6 days with at most 300 slots; with a
    lifetime of 3 days the write of the day-3 particles raises ValueError at step 144 naming the counts and the variable, with no
    slot changed; the variable is read once (K3); "0" / "x" / "" raise ValueError naming it; unset: capacity = number of particles
    at the first execute (queued ones included); `resolve_capacity` at function level.
SL7 lifetime: no built-in lifetime; the user idiom deletes in the step that ends at release + lifetime; the deleted particle has
    no later rows in the output file; user kernels see ACTIVE particles only (never PENDING or queued ones).
"""
import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DAY, DT, L = _rl.DAY, _rl.DT, _rl.LOOKAHEAD
P_, A_ = int(ri.SlotState.PENDING), int(ri.SlotState.ACTIVE)


def daily600(fs):
    lon, lat, z = _rl.positions(0, 600)
    t = np.repeat(np.arange(6) * DAY, 100)
    return _rl.make_set(fs, lon, lat, z, t), (lon, lat, z, t)


def slots_of(snap):
    return {int(i): p for p, i in enumerate(snap["particle_id"]) if i >= 0}


# ---------------------------------------------------------------------------------------------- SL2
def test_sl2_write_steps_of_the_600_particle_queue(tmp_path):
    fs = p2lib.shared_fieldset()
    pset, (lon, lat, z, t) = daily600(fs)
    k = [ri.AdvectionRK4_3D_KELP]
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, k, 1)
        o = _rl.observe(pset)
        s = slots_of(o["snap"])
        assert sorted(s) == list(range(200)), "after step 0 exactly the particles with release_step <= 72 have slots"
        assert o["capacity"] == 600, "unset variable: capacity = the number of particles of the set (queued included)"
        q = o["queue"]
        assert q.particle_id.tolist() == list(range(200, 600)), "queue order (release_step, id)"
        assert _rl.bits(q.t_release) == _rl.bits(t[200:])
        assert _rl.bits(q.lon) == _rl.bits(lon[200:]) and _rl.bits(q.lat) == _rl.bits(lat[200:])
        assert _rl.bits(q.z) == _rl.bits(z[200:]), "queued particles keep the float64 release values (K8)"
        st = o["snap"]
        day0 = [s[i] for i in range(100)]
        day1 = [s[i] for i in range(100, 200)]
        assert set(st["slot_state"][day0].tolist()) == {A_} and set(st["kelp_status"][day0].tolist()) == {1}
        assert set(st["slot_state"][day1].tolist()) == {P_}, "release_step 72 is written at step 0 and PENDING until step 72"
        assert set(st["kelp_status"][day1].tolist()) == {4}
        _rl.run_steps(pset, k, 1)
        o1 = _rl.observe(pset)
        assert sorted(slots_of(o1["snap"])) == list(range(200)) and len(o1["queue"].particle_id) == 400, "step 1 adds none"
        _rl.run_steps(pset, k, L - 2)                     # steps 2..71 done: clock 72, nothing written yet
        o71 = _rl.observe(pset)
        assert o71["clock"].step_next == 72 and len(o71["queue"].particle_id) == 400
        assert set(o71["snap"]["slot_state"][[slots_of(o71["snap"])[i] for i in range(100, 200)]].tolist()) == {P_}
        _rl.run_steps(pset, k, 1)                         # step 72: day-2 particles written, day-1 particles activated
        o72 = _rl.observe(pset)
    s72 = slots_of(o72["snap"])
    assert sorted(s72) == list(range(300)), "the day-2 particles (release_step 144) get slots at step 72 = 144 - L"
    assert o72["queue"].particle_id.tolist() == list(range(300, 600))
    d1 = [s72[i] for i in range(100, 200)]
    d2 = [s72[i] for i in range(200, 300)]
    assert set(o72["snap"]["slot_state"][d1].tolist()) == {A_} and set(o72["snap"]["kelp_status"][d1].tolist()) == {1}
    assert set(o72["snap"]["slot_state"][d2].tolist()) == {P_}


def test_sl2_queue_order_is_release_step_then_id(tmp_path):
    fs = p2lib.shared_fieldset()
    n = 7
    lon, lat, z = _rl.positions(0, n)
    steps = np.array([200, 100, 100, 300, 150, 100, 0])               # release steps of ids 0..6 (> L except id 6)
    pset = _rl.make_set(fs, lon, lat, z, steps * DT)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        q = kio.kelp_release_queue(pset)
    assert q.particle_id.tolist() == [1, 2, 5, 4, 0, 3]
    assert q.t_release.tolist() == [100 * DT, 100 * DT, 100 * DT, 150 * DT, 200 * DT, 300 * DT]
    assert q.lon.tolist() == lon[[1, 2, 5, 4, 0, 3]].tolist()


def test_sl2_backward_run_queues_by_negative_dt(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 3)
    t0 = 5 * DAY
    pset = _rl.make_set(fs, lon, lat, z, [t0, t0 - DAY, t0 - 3 * DAY])      # release steps 0, 72, 216 at dt = -1200
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1, dt=-DT)
        o = _rl.observe(pset)
    assert sorted(slots_of(o["snap"])) == [0, 1]
    assert o["queue"].particle_id.tolist() == [2] and o["queue"].t_release.tolist() == [t0 - 3 * DAY]
    assert o["clock"].dt == -DT and o["clock"].t_run_start == t0 and o["clock"].lookahead_steps == 72


def test_sl2_a_set_within_one_day_of_the_start_is_written_completely_at_step_0(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 8)
    pset = _rl.make_set(fs, lon, lat, z, np.array([0, 0, 2400, 1200, 3600, 7200, 43200, 86400.0]))
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        o = _rl.observe(pset)
    assert sorted(slots_of(o["snap"])) == list(range(8)) and len(o["queue"].particle_id) == 0


# ---------------------------------------------------------------------------------------------- SL5
def test_sl5_capacity_300_runs_6_days_with_lifetime_2_days(tmp_path):
    fs = p2lib.shared_fieldset()
    pset, _ = daily600(fs)
    k = [ri.AdvectionRK4_3D_KELP, _rl.lifetime_kernel(2 * DAY)]
    peak = 0
    with _rl.run_env(tmp_path, 300):
        for _ in range(6):
            _rl.run_steps(pset, k, _rl.STEPS_PER_DAY)
            o = _rl.observe(pset)
            assert o["capacity"] == 300 and set(o["length"].values()) == {300}
            peak = max(peak, int((o["snap"]["particle_id"] >= 0).sum()))
    assert peak <= 300 and o["clock"].step_next == 432 and o["clock"].capacity == 300


def test_sl5_lifetime_3_days_raises_at_step_144_with_the_counts_and_changes_no_slot(tmp_path):
    fs = p2lib.shared_fieldset()
    pset, _ = daily600(fs)
    k = [ri.AdvectionRK4_3D_KELP, _rl.lifetime_kernel(3 * DAY)]
    with _rl.run_env(tmp_path, 300):
        _rl.run_steps(pset, k, 144)                       # steps 0..143
        before = _rl.observe(pset)
        with pytest.raises(ValueError) as e:
            _rl.run_steps(pset, k, 1)                     # step 144: the write of the day-3 particles
        after = _rl.observe(pset)
    msg = str(e.value)
    assert "PARCELS_KELP_CAPACITY" in msg and "144" in msg, msg
    for word in ("due", "free", "active", "pending", "capacity"):
        assert word in msg.lower(), f"the error does not name the count '{word}': {msg}"
    for number in ("100", "300"):                         # due = 100, capacity = 300
        assert number in msg, msg
    assert all(_rl.same_array(before["snap"][f], after["snap"][f]) for f in before["snap"]), "a slot changed (SL5)"


def test_sl5_invalid_capacity_values_raise_naming_the_variable(tmp_path):
    fs = p2lib.shared_fieldset()
    for bad in ("0", "x", "", "-3", "1.5"):
        lon, lat, z = _rl.positions(0, 4)
        pset = _rl.make_set(fs, lon, lat, z)
        with _rl.run_env(tmp_path, bad), pytest.raises(ValueError) as e:
            _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        assert "PARCELS_KELP_CAPACITY" in str(e.value), (bad, str(e.value))


def test_sl5_variable_is_read_once_at_the_first_execute(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 6)
    pset = _rl.make_set(fs, lon, lat, z)
    with _rl.run_env(tmp_path, 40):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        with _rl.capacity_env(7):
            _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        o = _rl.observe(pset)
    assert o["capacity"] == 40 and o["clock"].capacity == 40 and set(o["length"].values()) == {40}


def test_resolve_capacity_function():
    assert kio.resolve_capacity(5, {}) == 5
    assert kio.resolve_capacity(5, {"PARCELS_KELP_CAPACITY": "300"}) == 300
    assert kio.resolve_capacity(1, {"PARCELS_KELP_CAPACITY": "1"}) == 1
    for bad in ("0", "x", "", "-1", "2.5", "1e3"):
        with pytest.raises(ValueError) as e:
            kio.resolve_capacity(5, {"PARCELS_KELP_CAPACITY": bad})
        assert "PARCELS_KELP_CAPACITY" in str(e.value), (bad, str(e.value))
    with pytest.raises(ValueError):
        kio.resolve_capacity(0, {})


def test_resolve_capacity_defaults_to_os_environ(monkeypatch):
    monkeypatch.setenv("PARCELS_KELP_CAPACITY", "123")
    assert kio.resolve_capacity(5) == 123
    monkeypatch.delenv("PARCELS_KELP_CAPACITY")
    assert kio.resolve_capacity(5) == 5


# ---------------------------------------------------------------------------------------------- SL7
def test_sl7_deleted_in_the_step_that_ends_at_release_plus_lifetime_and_never_seen_while_pending(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 4)
    rel = np.array([0, 0, 2, 2]) * DT                                  # ids 2, 3 released at step 2
    pset = _rl.make_set(fs, lon, lat, z, rel)
    life = 3 * DT                                                      # deleted when age >= 3600 s
    rec = _rl.Recorder()
    pf = parcels.ParticleFile(tmp_path / "sl7.parquet", outputdt=DT, mode="w")
    with _rl.run_env(tmp_path):
        pset.execute([ri.AdvectionRK4_3D_KELP, _rl.lifetime_kernel(life), rec.kernel()], dt=DT, runtime=10 * DT,
                     output_file=pf, verbose_progress=False)
    # ids 0, 1: deleted in step 2 (age after steps 0, 1, 2 = 3600); ids 2, 3: first seen in step 2, deleted in step 4
    seen = [set(a.tolist()) for a in rec.seen]
    assert seen[0] == {0, 1} and seen[1] == {0, 1} and seen[2] == {0, 1, 2, 3}, "a queued particle is not seen before its step"
    assert seen[3] == {2, 3} and seen[4] == {2, 3}
    assert len(rec.seen) == 5, "after step 4 no particle is left (the set is empty, execute returns)"
    clock = kio.kelp_run_clock(pset)
    assert clock.capacity == 4 and clock.next_id == 4
    soa = ri.kelp_state(pset)
    slot = {int(i): p for p, i in enumerate(soa.particle_id) if i >= 0}
    assert [int(soa.slot_state[slot[i]]) for i in (0, 1, 2, 3)] == [int(ri.SlotState.RETIRED)] * 4
    _, groups = _rl.read_groups(tmp_path / "sl7.parquet")
    rows = {i: [float(g["t"][g["particle_id"] == i][0]) for g in groups if (g["particle_id"] == i).any()]
            for i in (0, 1, 2, 3)}
    assert rows[0] == rows[1] == [0.0, DT, 2 * DT]
    assert rows[2] == rows[3] == [2 * DT, 3 * DT, 4 * DT]


def test_sl7_without_a_deleting_kernel_nothing_is_ever_retired(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 5)
    pset = _rl.make_set(fs, lon, lat, z)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 20)
    o = _rl.observe(pset)
    assert o["clock"].step_next == 20
    assert set(o["snap"]["slot_state"][:5].tolist()) == {A_} and int((o["snap"]["slot_state"] == int(ri.SlotState.RETIRED)).sum()) == 0
