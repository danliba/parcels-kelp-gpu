"""G4.1 parity_api (tolerances.yaml P4.G4.1 parity_api; MERGE_SPEC v1.47 DM2, DM3, v1.48 FK2, v1.52 RG1).

(1) inspect.signature (parameter names, kinds, defaults) and dataclasses.fields (names, defaults, frozen flag) of the five step names, the
W twins and the RNG twins equal between parcels.gpu.cuda.interfaces and parcels.gpu.step.interfaces / parcels.gpu.interfaces /
parcels.gpu.rng.interfaces (annotations are not compared: a bound implementation need not annotate). This part needs no CUDA, so it also
passes on the stubs (the stubs were written to the same signatures).
(2) The GPU kelp_rk4_step's refusals (a float32 u in vel, float32 positions, a bad dt or time_dir, the `_stage_vels` refusals): ValueError,
every array bitwise unchanged (the CPU build's refusals are those of the same contract text; the CPU step is not called here, CR7).
(3) FK2's four-slot list on `device_step`: one NOT_RELEASED slot, one RETIRED-ALIVE slot, one ALIVE slot with lat = NaN, one ALIVE slot;
only the last moves (it equals the F-C per_step particle within the per_step abs), the NaN slot ends (3, 1), elem -1, lon / lat / z
bitwise unchanged, the RETIRED slot keeps status ALIVE and every state equals derive_parcels_state's.
(4) RG1: an int64 key array raises ValueError on both RNG twins (no cast).
"""
import dataclasses
import inspect

import numpy as np
import pytest

import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.interfaces as gi
import parcels.gpu.rng.interfaces as rng
import parcels.gpu.step.interfaces as si
import parcels.kelp.run.interfaces as ri
import _gpulib as G

STEP_NAMES = ("RecordVelocity", "StepMesh", "build_step_mesh", "find_elements", "kelp_rk4_step")
W_NAMES = ("w_from_continuity", "surface_fix", "w_at_seam")
RNG_NAMES = ("rng_hash", "rng_uniforms", "rng_normals")


def _params(fn):
    fn = getattr(fn, "py_func", fn)
    return [(p.name, p.kind, p.default) for p in inspect.signature(fn).parameters.values()]


def _fields(cls):
    return [(f.name, f.default) for f in dataclasses.fields(cls)], cls.__dataclass_params__.frozen


@pytest.mark.parametrize("name", STEP_NAMES)
def test_dm2_step_names_have_the_cpu_signatures(name):
    a, b = getattr(ci, name), getattr(si, name)
    if dataclasses.is_dataclass(b):
        assert dataclasses.is_dataclass(a) and _fields(a) == _fields(b)
    else:
        assert _params(a) == _params(b)


@pytest.mark.parametrize("name", W_NAMES)
def test_dm3_w_twins_have_the_cpu_signatures(name):
    assert _params(getattr(ci, name)) == _params(getattr(gi, name))


@pytest.mark.parametrize("name", RNG_NAMES)
def test_rg1_rng_twins_have_the_cpu_signatures(name):
    assert _params(getattr(ci, name)) == _params(getattr(rng, name))


# ------------------------------------------------------------------------------------------------- (2) refusals
def _args(hour=0, n=50):
    s, v0, vn, dtn = G.step_inputs(hour)
    a = p2lib.step_args(s["lon"][:n], s["lat"][:n], s["z"][:n], s["status"][:n], s["failure_reason"][:n], s["elem0"][:n])
    return s, a, v0, vn, dtn


def _snapshot(a):
    return [x.tobytes() for x in a]


def test_dm2_refusals_are_value_errors_and_leave_every_array_unchanged():
    s, a, v0, vn, dtn = _args()
    gm = G.gpu_step_mesh()
    dt, td = float(s["dt"]), float(s["time_dir"])
    ci.kelp_rk4_step(*[x.copy() for x in a], gm, v0, vn, dtn, dt, td)           # control: the valid call works
    before = _snapshot(a)
    bad_vel = dataclasses.replace(v0, u=v0.u.astype(np.float32))
    bad_vel_w = dataclasses.replace(v0, w=v0.w.astype(np.float32))
    cases = {
        "float32 positions": (a[0].astype(np.float32),) + tuple(a[1:]) + (gm, v0, vn, dtn, dt, td),
        "float32 u in vel": tuple(a) + (gm, bad_vel, vn, dtn, dt, td),
        "float32 w in vel": tuple(a) + (gm, bad_vel_w, vn, dtn, dt, td),
        "int16 status": (a[0], a[1], a[2], a[3].astype(np.int16), a[4], a[5], gm, v0, vn, dtn, dt, td),
        "shape mismatch": (a[0][:-1], a[1], a[2], a[3], a[4], a[5], gm, v0, vn, dtn, dt, td),
        "dt not an integer value": tuple(a) + (gm, v0, vn, dtn, 1200.5, td),
        "dt zero": tuple(a) + (gm, v0, vn, dtn, 0.0, td),
        "dt negative": tuple(a) + (gm, v0, vn, dtn, -1200.0, td),
        "time_dir 0": tuple(a) + (gm, v0, vn, dtn, dt, 0.0),
        "time_dir 2": tuple(a) + (gm, v0, vn, dtn, dt, 2.0),
        "time_dir NaN": tuple(a) + (gm, v0, vn, dtn, dt, float("nan")),
        "dt_to_next 0 with vel_next": tuple(a) + (gm, v0, vn, 0.0, dt, td),
        "dt > dt_to_next + 1e-9": tuple(a) + (gm, v0, vn, dt - 1.0, dt, td),
    }
    for name, args in cases.items():
        with pytest.raises(ValueError):
            ci.kelp_rk4_step(*args)
        assert _snapshot(a) == before, f"{name}: an array changed although the call was refused"


# ------------------------------------------------------------------------------------------------- (3) FK2 four-slot list
def test_fk2_four_slot_list_only_the_alive_evaluated_slot_moves():
    import numba.cuda as cuda
    gm = G.gpu_step_mesh()
    s, v0, vn, dtn = G.step_inputs(0)
    ref = G.cref("per_step/h000.npz")
    alive = np.nonzero((s["status"] == 1))[0]
    k = int(alive[100])
    lon = np.array([s["lon"][0], s["lon"][1], s["lon"][2], s["lon"][k]], np.float64)
    lat = np.array([s["lat"][0], s["lat"][1], np.nan, s["lat"][k]], np.float64)
    z = np.array([s["z"][0], s["z"][1], s["z"][2], s["z"][k]], np.float64)
    status = np.array([ri.KelpStatus.NOT_RELEASED, ri.KelpStatus.ALIVE, ri.KelpStatus.ALIVE, ri.KelpStatus.ALIVE], np.int8)
    reason = np.zeros(4, np.int8)
    slot_state = np.array([ri.SlotState.PENDING, ri.SlotState.RETIRED, ri.SlotState.ACTIVE, ri.SlotState.ACTIVE], np.uint8)
    host = G.make_host_soa(8, lon, lat, z, status, reason, slot_state)
    host.state[:4] = 77                                                         # a marker: only the step's write changes it
    dsoa = ci.allocate_device_soa(8)
    ci.soa_to_device(dsoa, host)
    listed = np.array([0, 1, 2, 3], np.int32)                                   # list all four, as the test idea says (DS3 would drop RETIRED)
    dsoa.launch_list[:4].copy_to_device(listed)
    dsoa.n_list = 4
    # both bracket records of start_h000 (idx 0 and 1), loaded through the run path's loader
    slot_a, _, _, _ = G.upload_record(gm, int(s["idx_vel"]), "CONTINUITY", "RESIDUAL")
    slot_b, _, _, _ = G.upload_record(gm, int(s["idx_vel_next"]), "CONTINUITY", "RESIDUAL")
    scalars = ci.step_scalars(ri.resolve_time_bracket(float(s["t"]), G.file_times(), "stop", 1),
                              ri.velocity_payload(float(s["t"]), G.file_times(), "stop", 1), float(s["dt"]), float(s["time_dir"]))
    stream = cuda.stream()
    diag = tuple(cuda.device_array(8, np.float64) for _ in range(3))
    ci.device_step(dsoa, gm, slot_a, slot_b, scalars, stream=stream, diagnostics=diag)
    stream.synchronize()
    out = G.make_host_soa(8, lon, lat, z, status, reason, slot_state)
    ci.soa_to_host(dsoa, out)
    # slot 0: NOT_RELEASED, untouched but listed: state written
    assert out.kelp_status[0] == ri.KelpStatus.NOT_RELEASED
    assert G.same_bits(np.array([out.lon[0], out.lat[0], out.z[0]]), np.array([lon[0], lat[0], z[0]]))
    # slot 1: RETIRED-ALIVE: not evaluated, keeps ALIVE and its state is not written (RETIRED is not PENDING / ACTIVE)
    assert out.kelp_status[1] == ri.KelpStatus.ALIVE and out.slot_state[1] == ri.SlotState.RETIRED
    assert G.same_bits(np.array([out.lon[1], out.lat[1], out.z[1]]), np.array([lon[1], lat[1], z[1]]))
    # slot 2: R31
    assert (int(out.kelp_status[2]), int(out.failure_reason[2]), int(out.elem[2])) == (3, 1, -1)
    assert G.same_bits(np.array([out.lon[2], out.lat[2], out.z[2]]), np.array([lon[2], lat[2], z[2]]))
    # slot 3: evaluated; equals the F-C per_step particle within the per_step abs
    hh, vv = p2lib.separation(out.lon[3:4], out.lat[3:4], out.z[3:4], ref["lon"][k:k + 1], ref["lat"][k:k + 1], ref["z"][k:k + 1])
    assert hh[0] <= float(G.tol("per_step")["abs"]) and vv[0] <= float(G.tol("per_step")["abs"])
    assert (int(out.kelp_status[3]), int(out.failure_reason[3])) == (int(ref["kelp_status"][k]), int(ref["failure_reason"][k]))
    # states: derive_parcels_state(before, after, reason) for the listed PENDING / ACTIVE slots; RETIRED keeps its marker
    want = ri.derive_parcels_state(status.copy(), out.kelp_status[:4].copy(), out.failure_reason[:4].copy())
    for i in (0, 2, 3):
        assert out.state[i] == want[i], f"slot {i}: state {out.state[i]} != derive_parcels_state {want[i]}"
    assert out.state[1] == 77, "a RETIRED slot's state must not be written"
    u, v, w = (d.copy_to_host() for d in diag)
    assert (u[:3] == 0.0).all() and (v[:3] == 0.0).all() and (w[:3] == 0.0).all(), "diagnostics are 0.0 at non-evaluated slots"


# ------------------------------------------------------------------------------------------------- (4) RG1
@pytest.mark.parametrize("name", RNG_NAMES)
def test_rg1_int64_keys_raise_value_error_on_both_builds(name):
    keys = np.zeros((4, 5), np.int64)
    h = np.zeros(4, np.int64)
    arg = keys if name == "rng_hash" else h
    for mod in (rng, ci):
        with pytest.raises(ValueError):
            getattr(mod, name)(arg)
    if name == "rng_hash":
        for mod in (rng, ci):
            with pytest.raises(ValueError):
                getattr(mod, name)(np.zeros((4, 4), np.uint64))
