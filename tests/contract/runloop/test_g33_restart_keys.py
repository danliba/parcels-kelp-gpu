"""G3.3 restart_keys (tolerances.yaml P3.G3.3 restart_keys; MERGE_SPEC v1.34 CK4, CK5, CK13 case (iv); v1.14 I2, v1.15 G2, v1.16 T4).
Exact (integers). Synthetic sets of 3-6 particles on W10, default Particle class, continuity + residual.

  * two releases of 3 give ids 0-5; checkpoint after 3 steps; resume; add 3: ids 6, 7, 8 (v1.14 I2);
  * the high-water mark survives a restart: ids 0-2, id 2 deleted, checkpoint, resume, add: id 3 (not 2);
  * step_next, t, t_run_start, dt, lookahead and next_id continue across a resume (`kelp_run_clock`): a restart at step 3 continues
    with step 3 (clock 3 * dt), the next execute of 4 steps ends at step 7 (v1.15 G2 key test: nothing is reset);
  * a backward run resumes with its negative dt and a decreasing clock; the lookahead stored for dt = 600 s (L = 144) is kept.
"""
import numpy as np

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DT, DAY = _rl.DT, _rl.DAY
PLAIN = parcels.Particle


def _set(fs, n, start=0, t_s=None):
    lon, lat, z = _rl.positions(start, n)
    return _rl.make_set(fs, lon, lat, z, t_s, PLAIN)


def _resume(path):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(p2lib.shared_fieldset(), PLAIN, path)


def test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    pset.add(_set(fs, 3, 10))
    assert np.asarray(pset.particle_id).tolist() == [0, 1, 2, 3, 4, 5]
    with _rl.run_env(tmp_path, 10):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
    path = kio.write_checkpoint(pset, tmp_path / "keys.npz")
    r = _resume(path)
    assert kio.kelp_run_clock(r).next_id == 6
    r.add(_set(fs, 3, 20, np.full(3, 3 * DT)))
    assert np.asarray(r.particle_id).tolist() == [0, 1, 2, 3, 4, 5, 6, 7, 8]
    assert kio.kelp_run_clock(r).next_id == 9
    assert kio.kelp_release_queue(r).particle_id.tolist() == [6, 7, 8]
    with p2lib.kelp_env():
        _rl.run_steps(r, [ri.AdvectionRK4_3D_KELP], 1)
    s = _rl.observe(r)["snap"]
    assert sorted(s["particle_id"][s["particle_id"] >= 0].tolist()) == list(range(9))


def test_the_high_water_mark_survives_a_restart(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path, 10):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP, _rl.delete_ids({1: [2]})], 3)
    assert np.asarray(pset.particle_id).tolist() == [0, 1]
    path = kio.write_checkpoint(pset, tmp_path / "hw.npz")
    assert kio.read_checkpoint(path).clock.next_id == 3
    r = _resume(path)
    r.add(_set(fs, 2, 10, np.full(2, 3 * DT)))
    assert np.asarray(r.particle_id).tolist() == [0, 1, 3, 4], "stock would give 2, 3"
    assert kio.kelp_run_clock(r).next_id == 5


def test_clock_and_step_index_continue_across_a_resume(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 4)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3)
    saved = kio.kelp_run_clock(pset)
    assert (saved.step_next, saved.t, saved.t_run_start, saved.dt, saved.next_id) == (3, 3 * DT, 0.0, DT, 4)
    path = kio.write_checkpoint(pset, tmp_path / "clock.npz")
    r = _resume(path)
    assert kio.kelp_run_clock(r) == saved
    with p2lib.kelp_env():
        _rl.run_steps(r, [ri.AdvectionRK4_3D_KELP], 4)
    c = kio.kelp_run_clock(r)
    assert (c.step_next, c.t, c.t_run_start, c.dt, c.next_id, c.capacity) == (7, 7 * DT, 0.0, DT, 4, saved.capacity)
    assert np.asarray(r._data["t"]).tolist() == [7 * DT] * 4


def test_backward_run_resumes_with_its_negative_dt(tmp_path):
    fs = p2lib.shared_fieldset()
    t0 = 5 * DAY
    pset = _set(fs, 3, 0, np.full(3, t0))
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3, dt=-DT)
    saved = kio.kelp_run_clock(pset)
    assert (saved.step_next, saved.dt, saved.t_run_start, saved.t) == (3, -DT, t0, t0 - 3 * DT)
    path = kio.write_checkpoint(pset, tmp_path / "back.npz")
    r = _resume(path)
    assert kio.kelp_run_clock(r) == saved
    with p2lib.kelp_env():
        _rl.run_steps(r, [ri.AdvectionRK4_3D_KELP], 2, dt=-DT)
    c = kio.kelp_run_clock(r)
    assert (c.step_next, c.dt, c.t_run_start, c.t) == (5, -DT, t0, t0 - 5 * DT)


def test_the_lookahead_of_a_600_s_run_is_stored_and_kept(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 3)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 3, dt=600.0)
    c = kio.kelp_run_clock(pset)
    assert (c.dt, c.lookahead_steps, c.step_next, c.t) == (600.0, 144, 3, 1800.0)
    path = kio.write_checkpoint(pset, tmp_path / "l144.npz")
    ck = kio.read_checkpoint(path)
    assert ck.clock.lookahead_steps == 144 and np.load(path, allow_pickle=False)["clock_i8"][3] == 144
    r = _resume(path)
    assert kio.kelp_run_clock(r).lookahead_steps == 144
    with p2lib.kelp_env():
        _rl.run_steps(r, [ri.AdvectionRK4_3D_KELP], 2, dt=600.0)
    assert kio.kelp_run_clock(r).step_next == 5 and kio.kelp_run_clock(r).t == 3000.0
