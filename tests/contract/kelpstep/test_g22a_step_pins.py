"""P3a G2.2a step_pins (tolerances.yaml P3a.G2.2a step_pins; MERGE_SPEC v1.41 AU5, v1.24 K5 (3), K4; D-064 (2), (4)). Exact.

kelp_rk4_step from the F-P start state start_h000 (first 50 slots; the peru step mesh; RecordVelocity records 0 and 1; the fixture's
payload): time_dir 0.0, NaN, 2.0, -0.5 raise ValueError and every array (lon, lat, z, kelp_status, failure_reason, elem) is bitwise
equal to its copy taken before the call; 1, -1 (ints) and 1.0, -1.0 are accepted. find_elements returns -1 without raising for lon or
lat NaN, +inf, -inf, and the finite points of the same call keep their elements (equal to the call without the planted points).

Expected to PASS on the merged Phase 2 code (AU5: "follows; test only"): D-064 was written to it. These tests are therefore not
stub failures (listed with the reason in the P3-T4b report).
"""
import numpy as np
import pytest

import p2lib
import parcels.gpu.step.interfaces as si

N = 50


def _args():
    s = p2lib.start_state(0)
    a = list(p2lib.step_args(s["lon"][:N], s["lat"][:N], s["z"][:N], s["status"][:N], s["failure_reason"][:N], s["elem0"][:N]))
    vel = p2lib.record_velocity_fixw(int(s["idx_vel"]))
    nxt = int(s["idx_vel_next"])
    vel_next = None if nxt < 0 else p2lib.record_velocity_fixw(nxt)
    return a, vel, vel_next, float(s["dt_to_next"]), float(s["dt"])


def _call(a, vel, vel_next, dtn, dt, time_dir):
    return si.kelp_rk4_step(*a, p2lib.step_mesh(), vel, vel_next, dtn, dt, time_dir)


@pytest.mark.parametrize("time_dir", [0.0, float("nan"), 2.0, -0.5], ids=["0.0", "nan", "2.0", "-0.5"])
def test_time_dir_other_than_plus_minus_one_raises_and_leaves_every_array_untouched(time_dir):
    a, vel, vel_next, dtn, dt = _args()
    before = [x.copy() for x in a]
    with pytest.raises(ValueError):
        _call(a, vel, vel_next, dtn, dt, time_dir)
    for x, y, name in zip(a, before, ("lon", "lat", "z", "kelp_status", "failure_reason", "elem")):
        assert x.dtype == y.dtype and x.tobytes() == y.tobytes(), f"{name} changed by a refused call"


@pytest.mark.parametrize("time_dir", [1, -1, 1.0, -1.0], ids=["int+1", "int-1", "+1.0", "-1.0"])
def test_time_dir_plus_minus_one_ints_and_floats_are_accepted(time_dir):
    a, vel, vel_next, dtn, dt = _args()
    out = _call(a, vel, vel_next, dtn, dt, time_dir)
    assert len(out) == 3 and all(o.shape == (N,) for o in out)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf], ids=["nan", "+inf", "-inf"])
@pytest.mark.parametrize("which", ["lon", "lat"])
def test_find_elements_returns_minus_one_for_a_nonfinite_point_and_leaves_the_others_unchanged(which, bad):
    s = p2lib.start_state(0)
    lon, lat = np.array(s["lon"][:N], np.float64), np.array(s["lat"][:N], np.float64)
    mesh = p2lib.step_mesh()
    ref = si.find_elements(mesh, lon, lat)
    assert (ref >= 0).all(), "the control points must lie in elements"
    lon2, lat2 = lon.copy(), lat.copy()
    (lon2 if which == "lon" else lat2)[[3, 17]] = bad
    before = (lon2.copy(), lat2.copy())
    got = si.find_elements(mesh, lon2, lat2)
    assert got[3] == -1 and got[17] == -1
    keep = np.ones(N, bool)
    keep[[3, 17]] = False
    assert np.array_equal(got[keep], ref[keep]), "the finite points of the same call changed"
    assert lon2.tobytes() == before[0].tobytes() and lat2.tobytes() == before[1].tobytes(), "find_elements modified its input"
