"""G3.1 step_grid (tolerances.yaml P3.G3.1 step_grid; MERGE_SPEC v1.35 R30, v1.24 K3 (5a), v1.39 O6 (1)); exact / boolean.

Function level: parcels.kelp.io.interfaces.check_step_grid(file_times, t_run_start, dt) on synthetic record times: daily W10
records with dt = 6400 s refused naming dt and the spacing 86400 and the row ("R30"); dt = 1200 s with t_run_start = 600 s
refused naming t_run_start; dt = 7200 s with t_run_start = 3600 s refused; dt = 1200 s from 0 and dt = -1200 s from 864000 accepted
(None returned); record times (0, 86400, 172801) refused for every dt > 1 (spacing 86401); a spacing that is not a whole number
of seconds refused; one record (n = 1): no condition.
Execute level (W10, KELP path, 10 particles): R30's dt = 6400 s case and the t_run_start = 600 s case raise ValueError naming "R30"
before any step and leave no output file (O6 (1)); dt = 1200 s from 0 and dt = -1200 s from the last record run and write the file.
Note on the message check: R30 says the error names "dt, the offending k and spacing or t_run_start, and MERGE_SPEC v1.35 R30";
the tests require the text "R30", the dt value and the spacing / t_run_start value as decimal integers (no format of the index k
is pinned).
"""
import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DAILY = np.arange(11) * 86400.0


def refused(times, t0, dt):
    with pytest.raises(ValueError) as e:
        kio.check_step_grid(np.asarray(times, np.float64), t0, dt)
    return str(e.value)


# ---------------------------------------------------------------------------------------------- function level
def test_daily_records_dt_6400_refused_naming_dt_spacing_and_row():
    msg = refused(DAILY, 0.0, 6400.0)
    assert "R30" in msg and "6400" in msg and "86400" in msg, msg


def test_t_run_start_off_the_dt_grid_refused_naming_t_run_start():
    msg = refused(DAILY, 600.0, 1200.0)
    assert "R30" in msg and "t_run_start" in msg and "600" in msg, msg
    msg = refused(DAILY, 3600.0, 7200.0)
    assert "R30" in msg and "t_run_start" in msg and "3600" in msg, msg


def test_accepted_grids_return_none():
    assert kio.check_step_grid(DAILY, 0.0, 1200.0) is None
    assert kio.check_step_grid(DAILY, 864000.0, -1200.0) is None
    assert kio.check_step_grid(DAILY, 3600.0, 3600.0) is None
    assert kio.check_step_grid(DAILY, 0.0, 86400.0) is None


@pytest.mark.parametrize("dt", [2.0, 7.0, 1200.0, -1200.0])
def test_record_times_with_spacing_86401_refused_for_dt_above_1(dt):
    times = [0.0, 86400.0, 172801.0]
    msg = refused(times, 0.0, dt)
    # D-093: R30 names every offending (k, delta_k); delta_k offends when it is not a multiple of dt (dt = 7 divides 86401).
    offending = [int(b - a) for a, b in zip(times[:-1], times[1:]) if int(b - a) % int(abs(dt)) != 0]
    assert offending, "test premise: every dt > 1 has at least one offending spacing"
    assert "R30" in msg, msg
    for delta in offending:
        assert str(delta) in msg, (delta, msg)


def test_dt_1_accepts_integer_spacings():
    assert kio.check_step_grid(np.array([0.0, 86400.0, 172801.0]), 0.0, 1.0) is None


def test_spacing_that_is_not_whole_seconds_refused():
    msg = refused([0.0, 86400.5], 0.0, 1.0)
    assert "R30" in msg, msg


def test_single_record_has_no_condition():
    assert kio.check_step_grid(np.array([0.0]), 0.0, 6400.0) is None
    assert kio.check_step_grid(np.array([0.0]), 12345.0, 1200.0) is None


# ---------------------------------------------------------------------------------------------- execute level
def _set(fieldset, t0_s=None):
    lon, lat, z = _rl.positions(0, 10)
    return _rl.make_set(fieldset, lon, lat, z, None if t0_s is None else np.full(10, t0_s))


def test_dt_6400_refused_at_setup_without_a_file(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs)
    pf = parcels.ParticleFile(tmp_path / "x.parquet", outputdt=6400.0)
    with _rl.run_env(tmp_path), pytest.raises(ValueError) as e:
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=6400.0, runtime=3 * 6400.0, output_file=pf, verbose_progress=False)
    assert "R30" in str(e.value) and "6400" in str(e.value) and "86400" in str(e.value), str(e.value)
    assert not (tmp_path / "x.parquet").exists(), "an output file was written before the R30 refusal (O6 (1))"


def test_run_start_off_the_grid_refused_at_setup_without_a_file(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs, 600.0)
    pf = parcels.ParticleFile(tmp_path / "y.parquet", outputdt=1200.0)
    with _rl.run_env(tmp_path), pytest.raises(ValueError) as e:
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=1200.0, runtime=3 * 1200.0, output_file=pf, verbose_progress=False)
    assert "R30" in str(e.value) and "t_run_start" in str(e.value) and "600" in str(e.value), str(e.value)
    assert not (tmp_path / "y.parquet").exists()


def test_accepted_forward_and_backward_grids_run(tmp_path):
    fs = p2lib.shared_fieldset()
    pset = _set(fs)
    pf = parcels.ParticleFile(tmp_path / "f.parquet", outputdt=1200.0)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 2, output_file=pf)
    clock = kio.kelp_run_clock(pset)
    assert clock.step_next == 2 and clock.t == 2400.0 and clock.dt == 1200.0
    assert (tmp_path / "f.parquet").exists()

    back = _set(fs, 864000.0)
    pb = parcels.ParticleFile(tmp_path / "b.parquet", outputdt=1200.0)
    with _rl.run_env(tmp_path):
        _rl.run_steps(back, [ri.AdvectionRK4_3D_KELP], 2, dt=-1200.0, output_file=pb)
    clock = kio.kelp_run_clock(back)
    assert clock.step_next == 2 and clock.dt == -1200.0 and clock.t == 864000.0 - 2400.0
    assert (tmp_path / "b.parquet").exists()


def test_single_record_fieldset_in_cycle_mode_is_accepted(tmp_path):
    """n = 1: no condition; cycle mode (a steady field): dt = 6400 s from t = 0 runs 3 steps."""
    fs = _rl.make_fieldset_variant(keep=[0])
    pset = _set(fs)
    cfg = p2lib.write_config(tmp_path / "cycle.toml", **p2lib.DEFAULT, on_exhausted="cycle")
    with p2lib.kelp_env(config=cfg):
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=6400.0, runtime=3 * 6400.0, verbose_progress=False)
    clock = kio.kelp_run_clock(pset)
    assert clock.step_next == 3 and clock.t == 3 * 6400.0
