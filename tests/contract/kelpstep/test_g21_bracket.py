"""G2.1 time_bracket (tolerances.yaml P2.G2.1 time_bracket; MERGE_SPEC v1.16 T2 and "Payload indices and the step velocity",
v1.28 F-B). Exact: integers equal, floats bit-identical, None exactly where KELP returns None.

resolve_time_bracket(t, file_times, mode, direction) and velocity_payload(...) vs ~/data/golden/p2/kelp_bracket/bracket.npz
(Q >= 1000 queries: every snapshot of w10 both directions and both modes, random times, the last record, cycle wraps, the
single-record set, times at +-1e-7 / +-1e-5 s of a snapshot). Payload: idx_vel = idx_a in every case; idx_vel_next = idx_b
forward, idx_a backward, -1 on a collapsed bracket; dt_to_next = t_b - t_wrapped forward, t_wrapped - t_a backward, 0.0 when
steady.
"""
import numpy as np
import pytest

import p2lib
import parcels.kelp.run.interfaces as ri


def _file_times(fx, name):
    return fx["file_times_w10"] if name == "w10" else fx["file_times_one"]


def _queries(fx):
    for q in range(len(fx["t"])):
        yield q, str(fx["times"][q]), str(fx["mode"][q]), int(fx["direction"][q])


def _check_fixture_design(fx, record_property):
    """Called at the start of test_resolve_time_bracket_equals_kelp_fixture. Non-vacuity of the fixture itself: Q >= 1000, every w10 snapshot in both directions and both modes, the last record in
    stop mode both directions, a wrap in cycle mode, the single-record set, and None cases in stop mode."""
    n = len(fx["t"])
    assert n >= 1000
    assert np.array_equal(fx["file_times_w10"], p2lib.W10_TIMES) and np.array_equal(fx["file_times_one"], [0.0])
    w10 = fx["times"] == "w10"
    for mode in ("stop", "cycle"):
        for d in (1, -1):
            sel = w10 & (fx["mode"] == mode) & (fx["direction"] == d)
            for tk in p2lib.W10_TIMES:
                assert np.any(sel & (fx["t"] == tk)), f"no query at snapshot {tk} s, {mode}, direction {d}"
    assert np.any((fx["times"] == "one") & (fx["mode"] == "cycle"))
    assert np.any(fx["none"] & (fx["mode"] == "stop")), "no stop-mode query outside the records"
    assert np.any((fx["mode"] == "cycle") & (fx["t"] > p2lib.W10_TIMES[-1]) & w10), "no cycle wrap query"
    record_property("n_queries", int(n))


def test_resolve_time_bracket_equals_kelp_fixture(record_property):
    """resolve_time_bracket returns None exactly where KELP does and otherwise idx_a, idx_b (integers) and t_a, t_b,
    t_wrapped (float64) equal to the fixture for every query."""
    fx = p2lib.bracket_fixture()
    _check_fixture_design(fx, record_property)
    bad = []
    for q, times, mode, d in _queries(fx):
        got = ri.resolve_time_bracket(float(fx["t"][q]), _file_times(fx, times), mode, d)
        if bool(fx["none"][q]):
            if got is not None:
                bad.append((q, "expected None", got))
            continue
        if got is None:
            bad.append((q, "got None", None))
            continue
        ok = (int(got.idx_a) == int(fx["idx_a"][q]) and int(got.idx_b) == int(fx["idx_b"][q])
              and float(got.t_a) == float(fx["t_a"][q]) and float(got.t_b) == float(fx["t_b"][q])
              and float(got.t_wrapped) == float(fx["t_wrapped"][q]))
        if not ok:
            bad.append((q, (times, mode, d, float(fx["t"][q])), got))
    record_property("n_queries", len(fx["t"]))
    record_property("n_fail", len(bad))
    assert not bad, f"{len(bad)} of {len(fx['t'])} bracket queries differ from KELP, first: {bad[:3]}"


def test_velocity_payload_equals_kelp_fixture(record_property):
    """velocity_payload: idx_vel, idx_vel_next (integers) and dt_to_next (float64) equal the fixture for every query with a
    bracket; the semantics above hold in the fixture itself (forward -> (idx_a, idx_b), backward -> (idx_a, idx_a),
    collapsed -> (idx_a, -1) with dt_to_next 0.0)."""
    fx = p2lib.bracket_fixture()
    bad, n = [], 0
    for q, times, mode, d in _queries(fx):
        if bool(fx["none"][q]):
            continue
        n += 1
        ia, ib = int(fx["idx_a"][q]), int(fx["idx_b"][q])
        want = (int(fx["idx_vel"][q]), int(fx["idx_vel_next"][q]), float(fx["dt_to_next"][q]))
        # the contract semantics, checked on the fixture so a wrong fixture cannot hide a wrong implementation
        assert want[0] == ia
        if ia == ib:
            assert want[1] == -1 and want[2] == 0.0
        elif d == 1:
            assert want[1] == ib
        else:
            assert want[1] == ia and want[2] > 0.0, "backward interpolated: idx_vel_next == idx_a, dt_to_next = t_wrapped - t_a > 0"
        got = ri.velocity_payload(float(fx["t"][q]), _file_times(fx, times), mode, d)
        if (int(got.idx_vel), int(got.idx_vel_next), float(got.dt_to_next)) != want:
            bad.append((q, (times, mode, d, float(fx["t"][q])), (got.idx_vel, got.idx_vel_next, got.dt_to_next), want))
    record_property("n_queries", n)
    record_property("n_fail", len(bad))
    assert not bad, f"{len(bad)} of {n} payloads differ from KELP, first: {bad[:3]}"


def test_backward_start_on_a_snapshot_names_idx_a_twice_but_keeps_idx_b(record_property):
    """v1.16 (P2-T1e, D-054): a backward query exactly on a snapshot t_k has the bracket [t_k-1, t_k]: idx_a = k - 1, idx_b = k,
    t_wrapped = t_b; the payload is (idx_a, idx_a, t_wrapped - t_a > 0). The fork's bracket (not the index pair) carries idx_b."""
    fx = p2lib.bracket_fixture()
    n = 0
    for q, times, mode, d in _queries(fx):
        if d != -1 or bool(fx["none"][q]) or int(fx["idx_a"][q]) == int(fx["idx_b"][q]):
            continue
        if float(fx["t"][q]) != float(fx["t_b"][q]):
            continue
        n += 1
        ia, ib = int(fx["idx_a"][q]), int(fx["idx_b"][q])
        assert ib == ia + 1 and float(fx["t_wrapped"][q]) == float(fx["t_b"][q])
        assert (int(fx["idx_vel"][q]), int(fx["idx_vel_next"][q])) == (ia, ia) and float(fx["dt_to_next"][q]) > 0.0
        got = ri.resolve_time_bracket(float(fx["t"][q]), _file_times(fx, times), mode, d)
        assert got is not None and (int(got.idx_a), int(got.idx_b)) == (ia, ib) and float(got.t_wrapped) == float(got.t_b)
        pl = ri.velocity_payload(float(fx["t"][q]), _file_times(fx, times), mode, d)
        assert (int(pl.idx_vel), int(pl.idx_vel_next)) == (ia, ia) and float(pl.dt_to_next) == float(fx["dt_to_next"][q])
    record_property("n_queries", n)
    assert n >= 10, f"only {n} backward on-snapshot queries in the fixture (22 expected by P2-T2b)"


def test_velocity_payload_refuses_a_missing_bracket():
    """ValueError where the bracket is None (stop mode outside the records)."""
    fx = p2lib.bracket_fixture()
    qs = [q for q, times, mode, d in _queries(fx) if bool(fx["none"][q])]
    assert qs, "fixture has no None query"
    for q in qs[:5]:
        with pytest.raises(ValueError):
            ri.velocity_payload(float(fx["t"][q]), _file_times(fx, str(fx["times"][q])), str(fx["mode"][q]),
                                int(fx["direction"][q]))


@pytest.mark.parametrize("hour", p2lib.HOURS, ids=[f"h{h:03d}" for h in p2lib.HOURS])
def test_payload_equals_the_per_step_fixture_payload(hour):
    """The payload of the F-P start state at t = 24 * n h (forward, stop mode, W10 records) is the one the F-P fixture stored
    (the run loop's payload: idx_vel, idx_vel_next, dt_to_next; the 240 h state is the collapsed last record)."""
    s = p2lib.start_state(hour)
    got = ri.velocity_payload(float(s["t"]), p2lib.W10_TIMES, "stop", 1)
    assert (int(got.idx_vel), int(got.idx_vel_next), float(got.dt_to_next)) == (
        int(s["idx_vel"]), int(s["idx_vel_next"]), float(s["dt_to_next"]))


def test_one_record_cycle_bracket_is_steady():
    """A single record in cycle mode: period 1.0 as KELP, collapsed bracket, steady payload, as the fixture says."""
    fx = p2lib.bracket_fixture()
    qs = [q for q, times, mode, d in _queries(fx) if times == "one" and mode == "cycle"]
    assert qs
    for q in qs:
        got = ri.resolve_time_bracket(float(fx["t"][q]), fx["file_times_one"], "cycle", int(fx["direction"][q]))
        assert got is not None and got.idx_a == got.idx_b == 0
        assert float(got.t_wrapped) == float(fx["t_wrapped"][q])
