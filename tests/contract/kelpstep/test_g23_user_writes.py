"""G2.3 user_writes (tolerances.yaml P2.G2.3 user_writes; MERGE_SPEC v1.30 U1-U6, v1.24 K5 (5)-(8), K6). Exact (abs 0, rel 0) and
boolean for (4)-(6).

Default float32 Particle class, KELP path with continuity + residual (TOML file, both keys), 3 steps from t = 0 (one execute
call per step, the SoA read with kelp_state after each), 10 main-set particles (ids 0..9) plus the first S3 case of the
edge fixture (id 10), kernels [AdvectionRK4_3D_KELP, user kernel]:
(1) a user kernel that writes nothing: the SoA equals the run with the KELP kernel alone bit for bit;
(2) particles.x of one id set to a float32 value X at step 1: SoA lon of that id == float64(X) after step 1, every other id
    unchanged vs (1);
(3) particles.dz += 2.0 for one id at step 1: SoA z == z_kelp + 2.0 (one float64 addition) after step 1;
(4) the S3 particle shows particles.state == 60 in the user kernel in the step of its transition and Success in the next step;
(5) particles.state = Delete for one id: its slot is RETIRED, its SoA values stay unchanged from then on, it is not passed to
    later kernels, and its particle_id is not reused;
(6) a user kernel writing particles.t or particles.dt raises ValueError at the end of that step.
"Step 1" is the second step (index 1; the first step is index 0), counted by calls of the user kernel.

The S3 case is the F-E row "S3" (P2-T2d, D-058: W edge, element (127, 1), k 4); a missing fixture FAILS (need(), never a skip).
Clarification (D-054): "its particle_id is not reused by a later release" is checked as "the retired slot keeps its particle_id
and the live ids stay unique": a later release through ParticleSet.add is not possible in Phase 2 (capacity = number of
particles, RETIRED -> FREE is Phase 3, v1.13), so reuse can only be seen in the SoA.
"""
import functools

import numpy as np
import pytest

import p2lib
import parcels
import parcels.kelp.run.interfaces as ri

N_MAIN = 10
N_STEPS = 3
ARRAYS = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state")


def s3_case():
    """(lon, lat, z, transition step n (1-based)) of the first S3 case of the F-E fixture (ALIVE -> OUTSIDE, OUT_OF_BOUNDS)."""
    ec = p2lib.edge_cases()
    st, fr = ec["status"], ec["failure_reason"]
    for c in range(len(st)):
        if str(ec["row"][c]) != "S3":                      # the S4 twin has the same start; the S3 row is the original
            continue
        for n in range(1, st.shape[1]):
            if st[c, n - 1] == 1 and st[c, n] == 3 and fr[c, n] == 2:
                assert st[c, 0] == 1 and int(ec["release_step"][c]) < 0, "the S3 case must start ALIVE, released at step 0"
                return float(ec["lon"][c, 0]), float(ec["lat"][c, 0]), float(ec["z"][c, 0]), n
    pytest.fail("the F-E fixture has no S3 case (ALIVE -> OUTSIDE, OUT_OF_BOUNDS)", pytrace=False)


def start_arrays(with_s3: bool):
    rel = p2lib.release_set()[:N_MAIN]
    assert (rel[:, 2] == 300.0).all() and set(p2lib.release_sets_by_id()[:N_MAIN]) == {"main"}
    lon, lat, z = rel[:, 0].copy(), rel[:, 1].copy(), rel[:, 2].copy()
    n_t = None
    if with_s3:
        sl, sa, sz, n_t = s3_case()
        lon, lat, z = np.append(lon, sl), np.append(lat, sa), np.append(z, sz)
    return lon, lat, z, n_t


class Recorder:
    """A user kernel with a per-step action; counts its own calls (step index) and records what it saw."""

    def __init__(self, action=None):
        self.calls = 0
        self.seen_ids = []
        self.seen_state = []
        self.visible_x = []
        self.action = action

    def kernel(self):
        rec = self

        def UserKernel(particles, fieldset):                      # noqa: N802 (Parcels kernel naming)
            n = rec.calls
            rec.calls += 1
            ids = np.asarray(particles.particle_id).copy()
            rec.seen_ids.append(ids)
            rec.seen_state.append(dict(zip(ids.tolist(), np.asarray(particles.state).tolist())))
            rec.visible_x.append(dict(zip(ids.tolist(), np.asarray(particles.x).tolist())))
            if rec.action is not None:
                rec.action(n, particles)

        return UserKernel


def run(tmp_path, with_s3, user=None, steps=N_STEPS):
    """3 execute calls of one step each; returns [SoA snapshot after step 1, 2, 3] and the Recorder."""
    lon, lat, z, _ = start_arrays(with_s3)
    cfg = p2lib.parity_config(tmp_path)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), lon, lat, z)
    kernels = [ri.AdvectionRK4_3D_KELP] + ([user.kernel()] if user is not None else [])
    snaps = []
    with p2lib.kelp_env(config=cfg):
        for _ in range(steps):
            p2lib.execute(pset, kernels, 1)
            snaps.append(p2lib.snap(ri.kelp_state(pset)))
    return snaps, pset


@functools.cache
def baseline(with_s3: bool = True):
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        return run(Path(tmp), with_s3)[0]


def equal_bits(a, b, ids=None):
    sel = slice(None) if ids is None else ids
    return all(np.array_equal(p2lib.bits(a[k][sel]), p2lib.bits(b[k][sel])) for k in ("lon", "lat", "z")) and all(
        np.array_equal(a[k][sel], b[k][sel]) for k in ("particle_id", "kelp_status", "failure_reason", "slot_state"))


def test_user_kernel_that_writes_nothing_equals_the_kelp_kernel_alone(tmp_path):
    base = baseline(True)
    rec = Recorder()
    snaps, _ = run(tmp_path, True, rec)
    assert rec.calls == N_STEPS
    for n in range(N_STEPS):
        assert equal_bits(snaps[n], base[n]), f"SoA after step {n + 1} differs from the KELP-kernel-alone run"


def test_x_written_as_float32_enters_the_state_widened_and_nothing_else_moves(tmp_path):
    base = baseline(True)
    pid = 2
    x_new = {}

    def action(n, particles):
        if n == 1:
            ids = np.asarray(particles.particle_id)
            sel = ids == pid
            x_old = np.asarray(particles.x)
            new = np.float32(x_old[sel][0]) + np.float32(1.0e-3)                 # a float32 value that differs bitwise
            x_new["X"] = new
            particles.x = np.where(sel, new, particles.x)

    snaps, _ = run(tmp_path, True, Recorder(action))
    X = x_new["X"]
    assert snaps[1]["lon"][pid] == np.float64(X), "SoA lon of the written id is not float64(X)"
    others = np.arange(len(base[0]["lon"])) != pid
    for n in range(N_STEPS):
        assert equal_bits(snaps[n], base[n], others), f"another id changed after step {n + 1}"
    assert equal_bits(snaps[0], base[0]), "step 0 has no write: everything unchanged"


def test_dz_written_is_one_float64_addition_to_the_state(tmp_path):
    base = baseline(True)
    pid = 4

    def action(n, particles):
        if n == 1:
            sel = np.asarray(particles.particle_id) == pid
            particles.dz = np.where(sel, np.float32(2.0), particles.dz)

    snaps, _ = run(tmp_path, True, Recorder(action))
    want = base[1]["z"][pid] + 2.0
    assert p2lib.bits(snaps[1]["z"][[pid]])[0] == p2lib.bits(np.array([want]))[0], (snaps[1]["z"][pid], want)
    others = np.arange(len(base[0]["lon"])) != pid
    assert equal_bits(snaps[1], base[1], others)
    assert snaps[1]["lon"][pid] == base[1]["lon"][pid] and snaps[1]["lat"][pid] == base[1]["lat"][pid]


def test_s3_particle_shows_state_60_in_its_transition_step_and_success_later(tmp_path):
    _, _, _, n_t = start_arrays(True)
    rec = Recorder()
    snaps, _ = run(tmp_path, True, rec)
    pid = N_MAIN
    assert snaps[n_t - 1]["kelp_status"][pid] == ri.KelpStatus.OUTSIDE and snaps[n_t - 1]["failure_reason"][pid] == 2
    assert rec.seen_state[n_t - 1][pid] == 60, f"state seen in the user kernel at the transition step: {rec.seen_state[n_t - 1][pid]}"
    for n in range(n_t - 1):
        assert rec.seen_state[n][pid] == 0
    for n in range(n_t, N_STEPS):
        assert pid in rec.seen_state[n], "the OUTSIDE particle is still passed to the user kernel (OPEN-12 (a))"
        assert rec.seen_state[n][pid] == 0, "state must be Success after the transition step"
    assert all(rec.seen_state[n][i] == 0 for n in range(N_STEPS) for i in range(N_MAIN))


def test_delete_retires_the_slot_and_the_particle_leaves_the_kernels(tmp_path, record_property):
    base = baseline(True)
    pid = 6

    def action(n, particles):
        if n == 1:
            particles.state = np.where(np.asarray(particles.particle_id) == pid, parcels.StatusCode.Delete, particles.state)

    rec = Recorder(action)
    snaps, pset = run(tmp_path, True, rec)
    assert snaps[1]["slot_state"][pid] == ri.SlotState.RETIRED
    for n in (1, 2):
        assert snaps[n]["slot_state"][pid] == ri.SlotState.RETIRED
    for k in ("lon", "lat", "z"):
        assert p2lib.bits(snaps[2][k][[pid]])[0] == p2lib.bits(snaps[1][k][[pid]])[0], f"{k} of the retired slot changed"
    assert snaps[2]["kelp_status"][pid] == snaps[1]["kelp_status"][pid]
    assert pid not in rec.seen_state[2], "a deleted particle is passed to a later kernel call"
    assert pid in rec.seen_state[1]
    for n in (0, 1, 2):
        others = np.arange(len(base[0]["lon"])) != pid
        assert equal_bits(snaps[n], base[n], others), f"another id changed after step {n + 1}"
    ids = snaps[2]["particle_id"]
    assert ids[pid] == pid and len(set(ids.tolist())) == len(ids), "the retired slot keeps its id; ids stay unique"
    assert pid not in np.asarray(pset.particle_id).tolist(), "the deleted particle is still in the ParticleSet"
    record_property("deleted_id", pid)


@pytest.mark.parametrize("which", ["t", "dt"])
def test_writing_t_or_dt_raises_value_error_naming_the_ids(which, tmp_path):
    pid = 3

    def action(n, particles):
        if n == 0:
            sel = np.asarray(particles.particle_id) == pid
            cur = np.asarray(getattr(particles, which))
            setattr(particles, which, np.where(sel, cur + 1.0, cur))

    with pytest.raises(ValueError) as ei:
        run(tmp_path, False, Recorder(action), steps=1)
    assert str(pid) in str(ei.value), f"message must name the particle id {pid}: {ei.value}"
