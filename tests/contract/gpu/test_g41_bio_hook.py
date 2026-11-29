"""G4.1 bio_hook_noop (tolerances.yaml P4.G4.1 bio_hook_noop; MERGE_SPEC v1.62 BH4, D-103).

`device_step(..., bio_hook=<no-op>)` against `device_step(..., bio_hook=None)` on the same device state in the same process: a no-op hook (a
`cuda.jit(device=True)` function returning (z, kelp_status, failure_reason) unchanged) must leave every device column and the first-stage
diagnostics bitwise identical per particle_id: (1) one step from the F-P state start_h000; (2) 72 steps (1 day, dt 1200 s) of the W10 10k
release set with the bracket records 0 and 1 resident and a StepScalars per step from the CPU's bracket / payload functions. Compared as bit
patterns (float64 as uint64; integers by value; abs 0, rel 0); every position is finite. The no-hook kernel is also run twice (determinism of the
reference), and a hook that moves z shows that the variant really calls the hook (the test of the test).
"""
import functools

import numpy as np
import pytest

import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.kelp.run.interfaces as ri
import _gpulib as G

N = p2lib.N_PART
COLS = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")


@functools.cache
def noop_hook():
    from numba import cuda

    @cuda.jit(device=True)
    def noop(slot, particle_id, step_i, lon, lat, z, kelp_status, failure_reason):
        return z, kelp_status, failure_reason

    return noop


@functools.cache
def deepen_hook():
    from numba import cuda

    @cuda.jit(device=True)
    def deepen(slot, particle_id, step_i, lon, lat, z, kelp_status, failure_reason):
        return z + 1.0, kelp_status, failure_reason

    return deepen


def _host_state(lon, lat, z):
    status = np.full(N, ri.KelpStatus.ALIVE, np.int8)
    return G.make_host_soa(N, lon, lat, z, status, np.zeros(N, np.int8), np.full(N, ri.SlotState.ACTIVE, np.uint8))


@G.register_device_cache
@functools.cache
def _records():
    gm = G.gpu_step_mesh()
    a = G.upload_record(gm, 0, "CONTINUITY", "RESIDUAL")[0]
    b = G.upload_record(gm, 1, "CONTINUITY", "RESIDUAL")[0]
    return a, b


def _run(host, steps, hook):
    """Fresh device SoA from `host`, `steps` steps of 1200 s at t = n * 1200 s on records 0 / 1, then (columns, last-step diagnostics)."""
    cuda = G.cuda_module()
    gm = G.gpu_step_mesh()
    slot_a, slot_b = _records()
    dsoa = ci.allocate_device_soa(N)
    ci.soa_to_device(dsoa, host)
    stream = cuda.stream()
    diag = tuple(cuda.device_array(N, np.float64) for _ in range(3))
    ft = G.file_times()
    for n in range(steps):
        t = n * G.DT
        sc = ci.step_scalars(ri.resolve_time_bracket(t, ft, "stop", 1), ri.velocity_payload(t, ft, "stop", 1), G.DT, 1.0)
        ci.device_step(dsoa, gm, slot_a, slot_b, sc, stream=stream, diagnostics=diag, bio_hook=hook)
    stream.synchronize()
    out = G.make_host_soa(N, np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N, np.int8), np.zeros(N, np.int8), np.zeros(N, np.uint8))
    ci.soa_to_host(dsoa, out)
    cols = {c: np.array(getattr(out, c)) for c in COLS}
    cols.update({f"diag_{k}": d.copy_to_host() for k, d in zip("uvw", diag)})
    return cols


def _differences(a, b):
    """Names of the columns that differ (floats by bit pattern, integers by value), per particle_id (both runs use the same slots)."""
    assert np.array_equal(a["particle_id"], b["particle_id"])
    bad = []
    for k in a:
        if a[k].dtype.kind == "f":
            if (G.bits64(a[k]) != G.bits64(b[k])).any():
                bad.append(k)
        elif not np.array_equal(a[k], b[k]):
            bad.append(k)
    return bad


def _start_h000():
    s = p2lib.start_state(0)
    return _host_state(s["lon"], s["lat"], s["z"])


def test_bh4_noop_hook_leaves_one_step_from_start_h000_bitwise_unchanged(record_property):
    host = _start_h000()
    ref = _run(host, 1, None)
    hooked = _run(host, 1, noop_hook())
    moved = int((G.bits64(ref["lon"]) != G.bits64(host.lon)).sum())
    record_property("n_moved", moved)
    assert moved > N // 2, "the step must move particles (a vacuous comparison otherwise)"
    assert np.isfinite(ref["lon"]).all() and np.isfinite(ref["lat"]).all() and np.isfinite(ref["z"]).all()
    assert not _differences(ref, hooked), f"columns differ with a no-op hook: {_differences(ref, hooked)}"


def test_bh4_noop_hook_leaves_72_steps_of_the_w10_10k_set_bitwise_unchanged(record_property):
    rel = p2lib.release_set()
    host = _host_state(rel[:, 0], rel[:, 1], rel[:, 2])
    ref = _run(host, G.STEPS_PER_DAY, None)
    hooked = _run(host, G.STEPS_PER_DAY, noop_hook())
    h, v = p2lib.separation(ref["lon"], ref["lat"], ref["z"], rel[:, 0], rel[:, 1], rel[:, 2])
    record_property("median_h_moved_m", float(np.median(h)))
    assert float(np.median(h)) > 1.0, "the set must have moved after one day"
    assert np.isfinite(ref["lon"]).all() and np.isfinite(ref["lat"]).all() and np.isfinite(ref["z"]).all(), "no NaN expected"
    assert not _differences(ref, hooked), f"columns differ with a no-op hook: {_differences(ref, hooked)}"


def test_the_reference_itself_is_deterministic_run_to_run():
    host = _start_h000()
    a, b = _run(host, 1, None), _run(host, 1, None)
    assert not _differences(a, b)


def test_a_hook_that_moves_z_changes_the_result_so_the_comparison_can_fail():
    """The test of the test: the hook variant really calls the hook (an ALIVE particle's z moves by the hook's +1.0 m)."""
    host = _start_h000()
    ref = _run(host, 1, None)
    deep = _run(host, 1, deepen_hook())
    alive = (ref["kelp_status"] == ri.KelpStatus.ALIVE) & (deep["kelp_status"] == ri.KelpStatus.ALIVE)
    assert alive.sum() > N // 2
    assert "z" in _differences(ref, deep), "a hook returning z + 1.0 must change z"
    assert G.same_bits(ref["lon"], deep["lon"]), "the hook may not change lon (BH3)"
    assert G.same_bits(ref["lat"], deep["lat"]), "the hook may not change lat (BH3)"
