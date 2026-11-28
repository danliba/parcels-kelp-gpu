"""G3.1 add_ids (tolerances.yaml P3.G3.1 add_ids; MERGE_SPEC v1.33 SL6, v1.14 I1, I2). Exact.

Before the first KELP-path execute `add` is stock (I2: ids offset by the current maximum + 1); after it, `add` (and `+=`) offsets
the added ids by the high-water mark next_id = 1 + the largest id ever assigned, so an id is never reused even when the highest-id
particle was deleted or the set is empty (ids 0-2, id 2 deleted, add 3: ids 3, 4, 5 and not 2, 3, 4); every added release time must
lie on the run's step grid (T5) and at / after the run clock (forward; at / before backward), else ValueError naming the ids; the
added particles enter the release queue with their float64 release values and are written by SL2.
"""
import re

import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DT, DAY = _rl.DT, _rl.DAY


def _set(fs, n, start=0, t_s=None):
    lon, lat, z = _rl.positions(start, n)
    return _rl.make_set(fs, lon, lat, z, t_s)


def test_before_the_first_kelp_execute_add_is_stock_and_all_ids_get_slots(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    pset.add(_set(fs, 3, 10))
    pset += _set(fs, 3, 20)
    assert np.asarray(pset.particle_id).tolist() == list(range(9)), "stock add before the first KELP-path execute (I2)"
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
    o = _rl.observe(pset)
    assert o["clock"].next_id == 9 and o["capacity"] == 9
    assert sorted(o["snap"]["particle_id"].tolist()) == list(range(9))


def test_ids_after_a_deletion_of_the_highest_id_are_not_reused(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    kernels = [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({1: [2]})]
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, kernels, 3)
        assert sorted(np.asarray(pset.particle_id).tolist()) == [0, 1]
        added = _set(fs, 3, 10, np.full(3, 3 * DT))
        pset.add(added)
        o = _rl.observe(pset)
        assert o["clock"].next_id == 6
        _rl.run_steps(pset, kernels, 2)
    assert np.asarray(pset.particle_id).tolist() == [0, 1, 3, 4, 5], "stock would give 2, 3, 4"
    assert o["queue"].particle_id.tolist() == [3, 4, 5]
    s = _rl.observe(pset)["snap"]
    assert sorted(i for i in s["particle_id"].tolist() if i >= 0) == [0, 1, 2, 3, 4, 5]    # id 2: RETIRED, kept


def test_plus_equals_is_the_same_operation(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 2)
        pset += _set(fs, 2, 10, np.full(2, 2 * DT))
        pset += _set(fs, 2, 20, np.full(2, 5 * DT))
    assert np.asarray(pset.particle_id).tolist() == [0, 1, 2, 3, 4, 5, 6]
    assert kio.kelp_run_clock(pset).next_id == 7


def test_add_to_an_empty_set_still_offsets_by_the_high_water_mark(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    kernels = [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({1: [0, 1, 2]})]
    with _rl.run_env(tmp_path, 3):
        _rl.run_steps(pset, kernels, 2)
        assert len(pset) == 0
        pset.add(_set(fs, 3, 10, np.full(3, 2 * DT)))
        assert np.asarray(pset.particle_id).tolist() == [3, 4, 5], "stock add of an empty set would keep 0, 1, 2"
        assert kio.kelp_run_clock(pset).next_id == 6
        _rl.run_steps(pset, kernels, 2)
    s = _rl.observe(pset)["snap"]
    assert sorted(i for i in s["particle_id"].tolist() if i >= 0) == [3, 4, 5], "the sweep freed the three retired slots"


def _names(msg, i):
    return re.search(rf"(?<![\d.]){i}(?![\d.])", msg) is not None


def test_added_release_times_before_the_clock_or_off_the_grid_raise_naming_the_ids(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)                 # clock 3 * dt
        with pytest.raises(ValueError) as e:
            pset.add(_set(fs, 1, 10, [1 * DT]))                            # before the clock; the particle would get id 3
        assert _names(str(e.value), 3), str(e.value)
        with pytest.raises(ValueError) as e:
            pset.add(_set(fs, 1, 10, [4.5 * DT]))                          # 5400 s = 4.5 * dt: off the step grid (T5)
        assert _names(str(e.value), 3), str(e.value)


def test_added_release_time_off_the_grid_names_the_offending_id(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
        with pytest.raises(ValueError) as e:
            pset.add(_set(fs, 3, 10, [3 * DT, 5400.0, 7 * DT]))            # ids 3, 4, 5: id 4 is off the grid
    assert _names(str(e.value), 4), str(e.value)


def test_a_refused_add_leaves_the_set_unchanged(tmp_path):
    """Assumption (listed as a question in the task report): a refused `add` neither assigns ids nor queues anything."""
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
        before = _rl.observe(pset)
        with pytest.raises(ValueError):
            pset.add(_set(fs, 2, 10, [1 * DT, 5 * DT]))
        after = _rl.observe(pset)
    assert np.asarray(pset.particle_id).tolist() == [0, 1, 2] and len(pset) == 3
    assert after["clock"] == before["clock"] and after["clock"].next_id == 3
    assert after["queue"].particle_id.tolist() == [] and all(_rl.same_array(before["snap"][f], after["snap"][f])
                                                            for f in before["snap"])


def test_added_release_time_equal_to_the_clock_is_accepted(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
        pset.add(_set(fs, 1, 10, [3 * DT]))
        assert kio.kelp_run_clock(pset).next_id == 4
        assert kio.kelp_release_queue(pset).particle_id.tolist() == [3]


def test_backward_run_refuses_added_times_after_the_clock(tmp_path):
    fs = p2lib.shared_fieldset()
    t0 = 5 * DAY
    lon, lat, z = _rl.positions(0, 3)
    pset = _rl.make_set(fs, lon, lat, z, np.full(3, t0))
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3, dt=-DT)          # clock t0 - 3 * dt
        lo, la, zz = _rl.positions(10, 1)
        with pytest.raises(ValueError) as e:
            pset.add(_rl.make_set(fs, lo, la, zz, [t0]))                   # after the clock (earlier in the run)
        assert _names(str(e.value), 3), str(e.value)
    other = _rl.make_set(fs, lon, lat, z, np.full(3, t0))
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(other, [ri.AdvectionRK4_3D_KELP], 3, dt=-DT)
        other.add(_rl.make_set(fs, lo, la, zz, [t0 - 4 * DT]))             # at / before the clock: allowed
    assert kio.kelp_run_clock(other).next_id == 4
    assert kio.kelp_release_queue(other).particle_id.tolist() == [3]


def test_added_particles_enter_the_queue_with_their_float64_values(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    lon, lat, z = _rl.positions(30, 4)
    lon = lon + 1.0e-9                                                      # a value float32 cannot hold
    with _rl.run_env(tmp_path, 20):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 2)
        pset.add(_rl.make_set(fs, lon, lat, z, np.array([5, 5, 200, 300]) * DT))
        q = kio.kelp_release_queue(pset)
    assert q.particle_id.tolist() == [3, 4, 5, 6]
    assert _rl.bits(q.lon) == _rl.bits(lon) and _rl.bits(q.lat) == _rl.bits(lat) and _rl.bits(q.z) == _rl.bits(z)
    assert q.t_release.tolist() == [5 * DT, 5 * DT, 200 * DT, 300 * DT]
