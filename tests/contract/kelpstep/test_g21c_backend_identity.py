"""P5a G2.1c cpu_reference_identity (tolerances.yaml P5a.G2.1c cpu_reference_identity; MERGE_SPEC v1.75 GB2, GB6 (2); v1.81 TF27; F-C2). Exact.

The W10 10k set (p0 KELP golden release set: 9000 main, 500 edge_surface, 500 edge_bottom) runs to day 10 on the CPU build at the
Phase 5 head THROUGH THE GridBackend (the front end reaches the grid functions only through the set's backend, GB3 / GB4) in 60
segments of 14400 s (dt = 1200 s, continuity + fixw (default helper), run config TOML named by PARCELS_KELP_CONFIG; as F-C2's producer). After each segment kelp_state is read by particle_id and compared with fixture
F-C2 (~/data/golden/p5x/cpu_ref_fixw/traj/w10_10k.npz: the fork's CPU build at tag gate-P3, continuity + fixw; TF9, TF27) at the matching output time (matched BY TIME
VALUE; F-C2 row 0 is the pre-execute state and has no run counterpart): lon, lat, z bit for bit (NaN by pattern, abs = rel = 0)
and kelp_status, failure_reason equal, at every one of the 60 output times. n_bit_identical (of 10000 per time) is recorded.

Every test starts by resolving the "nemo" backend and checking that its CPU functions are the existing bound functions (GB2: no
wrapper arithmetic), so none of them passes on the stubs of parcels.gpu.backend.interfaces. The 60-segment run is made once
(about 40 s, ~5.6 GB peak: this suite is heavy, run it through check.py or under the memory cap) and shared.
"""
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.backend.interfaces as bi
import parcels.gpu.step.interfaces as si
import parcels.kelp.interfaces as ki
import parcels.kelp.run.interfaces as ri

FC_TRAJ = p0lib.GOLDEN_ROOT / "p5x" / "cpu_ref_fixw" / "traj" / "w10_10k.npz"          # F-C2 (TF9, TF27)
N_SEG = 60
FIELDS = ("lon", "lat", "z")
CODES = ("kelp_status", "failure_reason")


# ------------------------------------------------------------------------------------------------- fixture and run
@functools.cache
def fc():
    p2lib.need(FC_TRAJ, what="F-C2 p5x/cpu_ref_fixw/traj/w10_10k.npz")
    with np.load(FC_TRAJ, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def bits(a):
    a = np.ascontiguousarray(a)
    return a.view(f"u{a.dtype.itemsize}") if a.dtype.kind == "f" else a


def backend():
    """The "nemo" backend (GB2); raises NotImplementedError on the stubs."""
    return bi.resolve_grid_backend("nemo")


@functools.cache
def head_run():
    """{time_s: {lon, lat, z, kelp_status, failure_reason, particle_id}} in particle_id order, one entry per 4 h segment end."""
    rel = p2lib.release_set()
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    states = {}
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            for seg in range(1, N_SEG + 1):
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=p2lib.DT, runtime=p2lib.SEGMENT_S, verbose_progress=False)
                soa = ri.kelp_state(pset)
                order = np.argsort(soa.particle_id)
                states[seg * p2lib.SEGMENT_S] = {
                    "lon": soa.lon[order].copy(), "lat": soa.lat[order].copy(), "z": soa.z[order].copy(),
                    "kelp_status": soa.kelp_status[order].copy(), "failure_reason": soa.failure_reason[order].copy(),
                    "particle_id": soa.particle_id[order].copy()}
    return states


# ------------------------------------------------------------------------------------------------- the backend
def test_the_nemo_backend_binds_the_existing_cpu_functions():
    assert bi.grid_backend_names() == ("nemo",)
    b = backend()
    assert b.name == "nemo"
    assert b.cpu_step is si.kelp_rk4_step, "cpu_step must be the existing whole CPU step (OPEN-92 (a))"
    assert b.find_elements is si.find_elements
    assert b.build_step_mesh is si.build_step_mesh
    assert b.detect is ki.detect_layout
    assert b.convert_mesh is ki.convert_mesh
    assert b.velocity_payload is ri.velocity_payload
    assert isinstance(b.device_module, str) and b.device_module == "parcels.gpu.cuda._nemo"


# ------------------------------------------------------------------------------------------------- identity with F-C2
def test_the_output_times_are_the_fixtures_by_value():
    backend()
    f, run = fc(), head_run()
    assert np.array_equal(f["particle_id"][1], np.arange(p2lib.N_PART))
    assert sorted(run) == [float(t) for t in f["time"][1:]], "the 60 segment end times are F-C2's rows 1..60"


@pytest.mark.parametrize("name", FIELDS)
def test_positions_equal_fc_bit_for_bit_per_particle_id_at_every_output_time(name, record_property):
    backend()
    f, run = fc(), head_run()
    bad, nbit = [], {}
    for k, t in enumerate(f["time"][1:], start=1):
        got = run[float(t)]
        assert np.array_equal(got["particle_id"], f["particle_id"][k]), f"t = {t}: particle ids differ"
        same = bits(got[name]) == bits(f[name][k])
        nbit[int(t)] = int(same.sum())
        if not same.all():
            bad.append((int(t), int((~same).sum())))
    record_property(f"n_bit_identical_{name}", nbit)
    assert not bad, f"{name}: {len(bad)} of {N_SEG} output times differ from F-C2 (time, n_differing): {bad[:5]}"


@pytest.mark.parametrize("name", CODES)
def test_status_codes_equal_fc_at_every_output_time(name):
    backend()
    f, run = fc(), head_run()
    bad = []
    for k, t in enumerate(f["time"][1:], start=1):
        got = run[float(t)][name]
        assert got.dtype == f[name].dtype, (got.dtype, f[name].dtype)
        n = int((got != f[name][k]).sum())
        if n:
            bad.append((int(t), n))
    assert not bad, f"{name}: {len(bad)} of {N_SEG} output times differ from F-C2 (time, n_differing): {bad[:5]}"
