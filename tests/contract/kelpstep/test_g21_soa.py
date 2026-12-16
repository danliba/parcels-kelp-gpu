"""G2.1 soa_layout (tolerances.yaml P2.G2.1 soa_layout; MERGE_SPEC v1.13 ST1-ST8, v1.14 I2-I3, v1.16 T5, v1.24 K8).

(1) allocate_soa dtypes (int64, float64 x4, int8 x2, uint8, int32 x2), length, C-contiguity, FREE initial values; (2)
release_into_soa with slots 3, 7 and 9 left FREE gives ids n, n+1, n+2 in array order in slots 3, 7, 9, values copied bit
for bit, a float32 input refused, an over-capacity release raises naming the counts; (3) activate_pending: release at
3 * dt ACTIVE and ALIVE from step 3, a release at 3.5 * dt raises; (4) the arrays are the same objects (id and data pointer)
before and after 72 steps of a run (continuity + fixw, TF18; array identity only); (5) a ParticleSet built from the G2.1 release set with the default (float32) Particle
class and executed for one step on the KELP path: kelp_state particle_id == arange(10000) and lon, lat, z equal the per-step
fixture's t = 0 outputs within P2.G2.1 per_step abs (the SoA started from the float64 release values).
Exact for (1)-(4); (5) abs 1e-6 m.

Clarification (D-054): "slots 3, 7 and 9 left FREE" is built by allocating 10 slots, releasing 10 particles and setting
slot_state of slots 3, 7, 9 back to FREE (the arrays are plain writable numpy arrays), then releasing 3 more.
"""
import numpy as np
import pytest

import p2lib
import parcels.kelp.run.interfaces as ri

SLOT_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64,
               "kelp_status": np.int8, "failure_reason": np.int8, "slot_state": np.uint8, "elem": np.int32,
               "state": np.int32}


def test_allocate_soa_layout_and_free_values():
    soa = ri.allocate_soa(10)
    assert soa.capacity == 10
    for name, dt in SLOT_DTYPES.items():
        a = getattr(soa, name)
        assert isinstance(a, np.ndarray) and a.dtype == dt and a.shape == (10,), f"{name}: {a.dtype} {a.shape}"
        assert a.flags.c_contiguous and a.flags.writeable, name
    assert (soa.particle_id == -1).all()
    for name in ("lon", "lat", "z", "t_release"):
        assert (getattr(soa, name) == 0.0).all()
    assert (soa.kelp_status == 0).all() and (soa.failure_reason == 0).all() and (soa.state == 0).all()
    assert (soa.slot_state == ri.SlotState.FREE).all()
    assert (soa.elem == -1).all()
    for bad in (0, -1):
        with pytest.raises(ValueError):
            ri.allocate_soa(bad)


def test_release_into_free_slots_in_array_order_bit_for_bit():
    soa = ri.allocate_soa(10)
    rng = np.random.default_rng(7)
    first = rng.uniform(-100, -70, 10), rng.uniform(-30, 0, 10), rng.uniform(0, 400, 10), np.zeros(10)
    slots = ri.release_into_soa(soa, *first, first_id=0)
    assert slots.dtype == np.int64 and slots.tolist() == list(range(10))
    free = [3, 7, 9]
    soa.slot_state[free] = ri.SlotState.FREE
    lon = np.array([-80.123456789012345, -79.5, -90.00000000000001])
    lat = np.array([-10.25, -11.000000000000002, -3.5])
    z = np.array([300.0, 10.0, 0.1 + 0.2])               # a value with no short float32 form
    t = np.array([0.0, 1200.0, 2400.0])
    got = ri.release_into_soa(soa, lon, lat, z, t, first_id=10)
    assert got.tolist() == free, "release must use the lowest FREE slots in order"
    assert soa.particle_id[free].tolist() == [10, 11, 12], "ids n, n+1, n+2 in array order whatever the slots"
    for arr, name in ((lon, "lon"), (lat, "lat"), (z, "z"), (t, "t_release")):
        assert np.array_equal(p2lib.bits(getattr(soa, name)[free]), p2lib.bits(arr)), f"{name} not copied bit for bit"
    assert (soa.kelp_status[free] == ri.KelpStatus.NOT_RELEASED).all()
    assert (soa.failure_reason[free] == ri.FailureReason.NONE).all()
    assert (soa.slot_state[free] == ri.SlotState.PENDING).all()
    assert (soa.elem[free] == -1).all() and (soa.state[free] == 0).all()
    assert soa.particle_id[[0, 1, 2]].tolist() == [0, 1, 2], "other slots untouched"


def test_release_refuses_float32_and_over_capacity():
    soa = ri.allocate_soa(5)
    f64 = np.array([-80.0, -81.0])
    with pytest.raises(ValueError):
        ri.release_into_soa(soa, f64.astype(np.float32), f64, f64, np.zeros(2), first_id=0)
    with pytest.raises(ValueError):
        ri.release_into_soa(soa, f64, f64, f64, np.zeros(2, np.float32), first_id=0)
    six = np.linspace(-80, -75, 6)
    with pytest.raises(ValueError) as ei:
        ri.release_into_soa(soa, six, six, six, np.zeros(6), first_id=0)
    assert "6" in str(ei.value) and "5" in str(ei.value), f"message must name the counts: {ei.value}"
    soa2 = ri.allocate_soa(4)
    ri.release_into_soa(soa2, f64, f64, f64, np.zeros(2), first_id=0)
    soa2.slot_state[1] = ri.SlotState.RETIRED
    with pytest.raises(ValueError):
        ri.release_into_soa(soa2, np.array([-80.0, -81.0, -82.0]), np.array([-1.0, -2.0, -3.0]), np.zeros(3), np.zeros(3),
                            first_id=2)       # 2 FREE slots only: a RETIRED slot is never reused (v1.13)


def test_activate_pending_at_the_release_step():
    dt = 1200.0
    soa = ri.allocate_soa(4)
    ri.release_into_soa(soa, np.array([-80.0]), np.array([-10.0]), np.array([300.0]), np.array([3 * dt]), first_id=0)
    for step in (0, 1, 2):
        assert ri.activate_pending(soa, step, 0.0, dt) == 0
        assert soa.kelp_status[0] == ri.KelpStatus.NOT_RELEASED and soa.slot_state[0] == ri.SlotState.PENDING
    assert ri.activate_pending(soa, 3, 0.0, dt) == 1
    assert soa.kelp_status[0] == ri.KelpStatus.ALIVE and soa.slot_state[0] == ri.SlotState.ACTIVE
    assert ri.activate_pending(soa, 4, 0.0, dt) == 0, "an ACTIVE slot is not activated again"
    late = ri.allocate_soa(2)
    ri.release_into_soa(late, np.array([-80.0]), np.array([-10.0]), np.array([300.0]), np.array([3 * dt]), first_id=0)
    assert ri.activate_pending(late, 5, 0.0, dt) == 1, "release_step <= step_i activates (KELP semantics)"
    assert late.kelp_status[0] == ri.KelpStatus.ALIVE


def test_activate_pending_refuses_a_release_off_the_step_boundary():
    dt = 1200.0
    soa = ri.allocate_soa(2)
    ri.release_into_soa(soa, np.array([-80.0, -81.0]), np.array([-10.0, -11.0]), np.array([300.0, 300.0]),
                        np.array([0.0, 3.5 * dt]), first_id=40)
    with pytest.raises(ValueError) as ei:
        ri.activate_pending(soa, 0, 0.0, dt)
    assert "41" in str(ei.value), f"message must name the particle_id 41: {ei.value}"


def test_arrays_are_the_same_objects_after_72_steps(tmp_path, record_property):
    """(4) the SoA arrays keep their identity and data pointer over 72 steps of a KELP-path run (1000 particles)."""
    rel = p2lib.release_set()[:1000]
    cfg = p2lib.default_config(tmp_path)                                      # (4): array identity only, fixw (TF18)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with p2lib.kelp_env(config=cfg):
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        soa0 = ri.kelp_state(pset)
        before = {f: (id(getattr(soa0, f)), getattr(soa0, f).__array_interface__["data"][0]) for f in p2lib.SOA_FIELDS}
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 71)
        soa1 = ri.kelp_state(pset)
        after = {f: (id(getattr(soa1, f)), getattr(soa1, f).__array_interface__["data"][0]) for f in p2lib.SOA_FIELDS}
    assert before == after, {f: (before[f], after[f]) for f in before if before[f] != after[f]}
    record_property("n_steps", 72)


def test_release_set_starts_from_float64_values_not_float32(tmp_path, record_property):
    """(5) (PX5, parity helper: continuity + residual + parity = true) default (float32) Particle class, one step on the KELP path: kelp_state particle_id == arange(10000) and
    lon, lat, z equal the per-step fixture t = 0 outputs within 1e-6 m (a float32 start misses by up to 0.85 m)."""
    rel = p2lib.release_set()
    s = p2lib.start_state(0)
    cfg = p2lib.parity_config(tmp_path)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with p2lib.kelp_env(config=cfg):
        p2lib.execute(pset, [ri.AdvectionRK4_3D_KELP], 1)
        soa = ri.kelp_state(pset)
        lon, lat, z, pid = soa.lon.copy(), soa.lat.copy(), soa.z.copy(), soa.particle_id.copy()
    assert np.array_equal(pid, np.arange(p2lib.N_PART))
    h, v = p2lib.separation(lon, lat, z, s["out_lon"], s["out_lat"], s["out_z"])
    record_property("max_h_m", float(h.max()))
    record_property("max_v_m", float(v.max()))
    assert h.max() <= p2lib.ABS_STEP and v.max() <= p2lib.ABS_STEP, f"max h {h.max():.3g} m, max v {v.max():.3g} m"
