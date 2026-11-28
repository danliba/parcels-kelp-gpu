"""G3.1 user_codes (tolerances.yaml P3.G3.1 user_codes; MERGE_SPEC v1.33 SL12, v1.12 S12, OPEN-39 (a)). Exact (call counts, clock,
raised errors); 12 main-set particles (ids 0..11), 10-step runs on W10, continuity + residual, default-less `AGE` Particle class
(a user float64 age).

  Repeat 20       the user kernel that set it runs again for those particles only, until none is Repeat; then the next user
                  kernel runs (once, for everyone); the KELP step is not repeated (SoA equal to the run without Repeat).
  StopExecution 40  ValueError at the end of that step naming the ids and the row ("SL12").
  StopAllExecution 41  the execute call returns after the current step: the run clock = t_run_start + (n + 1) * dt for the step
                  index n that set it (step 3 -> 4 * dt), positions as after that step (equal to a 4-step run).
Delete 30 is asserted in test_g31_slot_states / test_g31_releases (SL4, SL7).
"""
import functools
import re
import tempfile

import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DT = _rl.DT
N = 12
SC = parcels.StatusCode


def _pset():
    lon, lat, z = _rl.positions(0, N)
    return _rl.make_set(p2lib.shared_fieldset(), lon, lat, z)


class RepeatOnce:
    """User kernel 1: at its `at_step`-th full call (a step) sets Repeat for id `pid`; in a repeat call (a subset of the particles)
    it resets the state to Success. Logs the ids of every call."""

    def __init__(self, pid, at_step):
        self.pid, self.at_step, self.steps, self.log = pid, at_step, 0, []

    def kernel(self):
        me = self

        def UserRepeat(particles, fieldset):                  # noqa: N802
            ids = np.asarray(particles.particle_id)
            me.log.append(ids.copy())
            if len(ids) == N:                                 # a full call = a new step
                if me.steps == me.at_step:
                    particles.state = np.where(ids == me.pid, SC.Repeat, particles.state)
                me.steps += 1
            else:
                particles.state = SC.Success

        return UserRepeat


def _soa_after(steps, kernels_factory=None):
    pset = _pset()
    with tempfile.TemporaryDirectory() as tmp, _rl.run_env(tmp):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP] + (kernels_factory() if kernels_factory else []), steps)
    return p2lib.snap(ri.kelp_state(pset)), pset


@functools.cache
def baseline(steps):
    return _soa_after(steps)[0]


def test_repeat_reruns_only_the_setting_kernel_for_those_particles(tmp_path):
    u1 = RepeatOnce(pid=5, at_step=4)
    u2 = _rl.Recorder()
    pset = _pset()
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP, u1.kernel(), u2.kernel()], 10)
    clock = kio.kelp_run_clock(pset)
    assert clock.step_next == 10
    assert len(u1.log) == 11, f"user kernel 1 was called {len(u1.log)} times; 10 steps + 1 repeat = 11"
    repeat_calls = [a.tolist() for a in u1.log if len(a) != N]
    assert repeat_calls == [[5]], f"the repeat call must see only id 5: {repeat_calls}"
    assert len(u2.seen) == 10 and all(sorted(a.tolist()) == list(range(N)) for a in u2.seen), \
        "the next user kernel runs once per step for everyone"
    # the KELP step is not repeated: the SoA equals the run without Repeat
    got = p2lib.snap(ri.kelp_state(pset))
    ref = baseline(10)
    assert all(_rl.same_array(got[f], ref[f]) for f in got), "a Repeat repeated the KELP step"


def test_repeat_that_is_never_set_runs_every_kernel_once_per_step(tmp_path):
    u1 = RepeatOnce(pid=5, at_step=99)
    pset = _pset()
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP, u1.kernel()], 10)
    assert len(u1.log) == 10 and kio.kelp_run_clock(pset).step_next == 10


def test_stop_execution_raises_value_error_naming_the_ids_and_the_row(tmp_path):
    pid = 7

    def action(n, particles):
        if n == 4:
            particles.state = np.where(np.asarray(particles.particle_id) == pid, SC.StopExecution, particles.state)

    pset = _pset()
    with _rl.run_env(tmp_path), pytest.raises(ValueError) as e:
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP, _rl.Recorder(action).kernel()], 10)
    msg = str(e.value)
    assert "SL12" in msg, msg
    assert re.search(rf"(?<![\d.]){pid}(?![\d.])", msg), f"the error does not name id {pid}: {msg}"


def test_stop_all_execution_returns_after_the_current_step(tmp_path):
    def action(n, particles):
        if n == 3:
            ids = np.asarray(particles.particle_id)
            particles.state = np.where(ids == 2, SC.StopAllExecution, particles.state)

    rec = _rl.Recorder(action)
    pset = _pset()
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP, rec.kernel()], 10)
    clock = kio.kelp_run_clock(pset)
    assert rec.calls == 4, f"the user kernel ran {rec.calls} times; StopAllExecution at step 3 ends the call after that step"
    assert clock.step_next == 4 and clock.t == 4 * DT and clock.t_run_start == 0.0
    got = p2lib.snap(ri.kelp_state(pset))
    ref = baseline(4)
    assert all(_rl.same_array(got[f], ref[f]) for f in ("lon", "lat", "z", "kelp_status", "failure_reason", "particle_id")), \
        "positions are not those of the end of step 3 (4 steps run)"
    assert np.asarray(pset._data["t"]).tolist() == [4 * DT] * N
