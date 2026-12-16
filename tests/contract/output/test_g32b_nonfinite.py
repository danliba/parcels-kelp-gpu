"""G3.2b nonfinite_start (tolerances.yaml P3.G3.2b nonfinite_start; MERGE_SPEC v1.35 R31, v1.40 SC7, SC6 (1), v1.41 AU3). Exact.

(1) Function level, `kelp_rk4_step` on the peru step mesh with start states of ~/data/golden/p2/kelp_step start_h000 (5 ALIVE slots;
RecordVelocity records 0 and 1 from the Phase 1 functions, payload of the fixture, dt 1200 s, time_dir 1.0): R31's 5-slot case (lon
NaN, lat +inf, z NaN, two finite); each of NaN, +inf, -inf in each of lon, lat, z alone; one slot with all three NaN. Every result
as R31 states: no exception; the non-finite slots end (kelp_status 3, failure_reason 1), lon / lat / z unchanged bit for bit (the
NaN / inf bit patterns kept), elem -1, diagnostics u, v, w 0.0; every other slot bit for bit the result of the same call with the
non-finite slots' kelp_status set to NOT_RELEASED.
(2) Execute level (default Particle, default config (continuity + fixw), output file outputdt = dt, 10 main-set particles, 6 steps, kernels
[AdvectionRK4_3D_KELP, Writer, Observer]): Writer writes NaN into x of id 3 in step k = 2 (v1.30 U2). No exception. Observer (a user
kernel after the KELP kernel) sees state Success for that id in step k, ErrorInterpolation 51 in step k + 1 and Success in every
later step; the id's rows from the write after step k + 1 have (kelp_status 3, failure_reason 1), its x bit pattern equals the
float32 cast of the SoA lon (the user's NaN widened, then cast back); the write after step k has (1, 0) (the NaN entered at the end
of step k); every other id is bitwise equal (SoA and every row) to the same run without the write.
"""
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import _out as O
import p2lib
import parcels
import parcels.gpu.step.interfaces as si
import parcels.kelp.run.interfaces as ri

N_SLOTS = 5
KINDS = {"nan": np.nan, "+inf": np.inf, "-inf": -np.inf}
FIELDS = ("lon", "lat", "z")


# ------------------------------------------------------------------------------------------------- function level
@functools.cache
def base():
    s = p2lib.start_state(0)
    idx = np.nonzero(s["status"] == 1)[0][:N_SLOTS]
    return s, idx


def call(arrays, status_override=None):
    """kelp_rk4_step on copies of the 5 start slots with the planted `arrays` {field: values (5,)}; -> (lon, lat, z, st, fr, el, (u, v, w))."""
    s, idx = base()
    lon, lat, z, st, fr, el = p2lib.step_args(s["lon"][idx], s["lat"][idx], s["z"][idx], s["status"][idx],
                                              s["failure_reason"][idx], s["elem0"][idx])
    for f, vals in arrays.items():
        {"lon": lon, "lat": lat, "z": z}[f][:] = vals
    if status_override is not None:
        for slot, v in status_override.items():
            st[slot] = v
    vel = p2lib.record_velocity_fixw(int(s["idx_vel"]))
    nxt = int(s["idx_vel_next"])
    vel_next = None if nxt < 0 else p2lib.record_velocity_fixw(nxt)
    try:
        out = si.kelp_rk4_step(lon, lat, z, st, fr, el, p2lib.step_mesh(), vel, vel_next, float(s["dt_to_next"]), float(s["dt"]),
                               float(s["time_dir"]))
    except Exception as e:                                  # noqa: BLE001  R31: the call does not raise
        pytest.fail(f"kelp_rk4_step raised {type(e).__name__}: {e} (R31: a non-finite start is marked, never raised)", pytrace=False)
    return lon, lat, z, st, fr, el, out


def planted_state(planted_slots, values):
    """{field: array} for a case: `values` = {slot: {field: value}}; every other entry is the fixture's finite start."""
    s, idx = base()
    arr = {f: np.array(s[f][idx], np.float64) for f in FIELDS}
    for slot, fv in values.items():
        for f, v in fv.items():
            arr[f][slot] = v
    return arr


def check_case(values):
    planted = sorted(values)
    arrays = planted_state(planted, values)
    got = call(arrays)                                                              # must not raise
    ref = call(arrays, status_override={p: ri.KelpStatus.NOT_RELEASED for p in planted})
    lon, lat, z, st, fr, el, (u, v, w) = got
    rlon, rlat, rz, rst, rfr, rel, (ru, rv, rw) = ref
    keep = np.array([i for i in range(N_SLOTS) if i not in planted])
    for p in planted:
        assert (int(st[p]), int(fr[p])) == (3, 1), f"slot {p}: pair ({st[p]}, {fr[p]}), expected (OUTSIDE 3, INTERPOLATION_FAILED 1)"
        for name, a, b in (("lon", lon, arrays["lon"]), ("lat", lat, arrays["lat"]), ("z", z, arrays["z"])):
            assert O.bits64(a[p:p + 1])[0] == O.bits64(b[p:p + 1])[0], f"slot {p}: {name} not unchanged bit for bit"
        assert int(el[p]) == -1, f"slot {p}: elem {el[p]}"
        assert u[p] == 0.0 and v[p] == 0.0 and w[p] == 0.0, f"slot {p}: diagnostics ({u[p]}, {v[p]}, {w[p]})"
    for name, a, b in (("lon", lon, rlon), ("lat", lat, rlat), ("z", z, rz), ("u", u, ru), ("v", v, rv), ("w", w, rw)):
        assert np.array_equal(O.bits64(a[keep]), O.bits64(b[keep])), f"finite slots: {name} differs from the call with the others NOT_RELEASED"
    assert np.array_equal(st[keep], rst[keep]) and np.array_equal(fr[keep], rfr[keep]) and np.array_equal(el[keep], rel[keep])
    assert (st[keep] != 4).all()


def test_r31_five_slot_case_lon_nan_lat_inf_z_nan_and_two_finite():
    check_case({0: {"lon": np.nan}, 1: {"lat": np.inf}, 2: {"z": np.nan}})


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_r31_each_kind_in_each_field_alone(kind, field):
    check_case({2: {field: KINDS[kind]}})


def test_r31_one_slot_with_all_three_nan():
    check_case({3: {"lon": np.nan, "lat": np.nan, "z": np.nan}})


def test_r31_planted_signs_and_payloads_are_kept():
    """-inf stays -inf and +inf stays +inf (the bit patterns are the kept values)."""
    arrays = planted_state([0, 1], {0: {"lon": -np.inf}, 1: {"lat": np.inf}})
    lon, lat, *_ = call(arrays)
    assert lon[0] == -np.inf and lat[1] == np.inf


# ------------------------------------------------------------------------------------------------- execute level
K_STEP = 2
PID = 3
N_STEPS = 6


def _write_nan_into_x(particles):
    """The user's write (v1.30 U2): NaN into x of id PID. Kept out of the kernel's own source: Parcels warns about a direct
    `particles.x = ...` assignment in a kernel body (KernelWarning), as the G2.3 user_writes test also keeps its writes in a helper."""
    sel = np.asarray(particles.particle_id) == PID
    particles.x = np.where(sel, np.nan, particles.x)


def run(tmp, write):
    lon, lat, z = O.release_xyz(10)
    pset = O.pset_of(lon, lat, z)
    ctr = {"w": 0, "o": 0}
    seen = []

    def Writer(particles, fieldset):                            # noqa: N802 (Parcels kernel naming)
        n = ctr["w"]
        ctr["w"] += 1
        if write and n == K_STEP:
            _write_nan_into_x(particles)

    def Observer(particles, fieldset):                          # noqa: N802
        ctr["o"] += 1
        seen.append(dict(zip(np.asarray(particles.particle_id).tolist(), np.asarray(particles.state).tolist())))

    cfg = O.default_cfg(tmp)
    out = tmp / ("w.parquet" if write else "c.parquet")
    try:
        O.execute(pset, [ri.AdvectionRK4_3D_KELP, Writer, Observer], N_STEPS * O.DT, out=out, outputdt=O.DT, config=cfg)
    except Exception as e:                                  # noqa: BLE001  R31 / U2: no exception through execute
        pytest.fail(f"execute raised {type(e).__name__}: {e} (a user-written NaN must not raise)", pytrace=False)
    return {"groups": O.row_groups(out), "soa": p2lib.snap(ri.kelp_state(pset)), "seen": seen}


@functools.cache
def runs():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "a").mkdir()
        (tmp / "b").mkdir()
        return run(tmp / "a", True), run(tmp / "b", False)


def test_execute_level_no_exception_state_51_seen_once_then_success_and_codes_in_the_file():
    w, _ = runs()
    states = [s.get(PID) for s in w["seen"]]
    assert states == [0 if n != K_STEP + 1 else 51 for n in range(N_STEPS)], f"state of id {PID} seen by Observer per step: {states}"
    assert all(set(s) == set(range(10)) for s in w["seen"]), "every id (OUTSIDE included) is seen in every step"
    g = w["groups"]
    assert "kelp_status" in g[0], "KELP-path file expected"
    row = lambda gi: int(np.nonzero(g[gi]["particle_id"] == PID)[0][0])   # noqa: E731
    pair = lambda gi: (int(g[gi]["kelp_status"][row(gi)]), int(g[gi]["failure_reason"][row(gi)]))   # noqa: E731
    assert pair(K_STEP + 1) == (1, 0), "after step k the NaN has not been seen by the step yet"
    for gi in range(K_STEP + 2, N_STEPS + 1):
        assert pair(gi) == (3, 1), f"write {gi}: pair {pair(gi)}"


def test_execute_level_row_x_bits_equal_the_float32_cast_of_the_soa_lon():
    w, _ = runs()
    g = w["groups"]
    assert "kelp_status" in g[0]
    soa = w["soa"]
    slot = int(np.nonzero(soa["particle_id"] == PID)[0][0])
    assert not np.isfinite(soa["lon"][slot]) and (int(soa["kelp_status"][slot]), int(soa["failure_reason"][slot])) == (3, 1)
    assert int(soa["elem"][slot]) == -1
    want = O.bits32(np.float32(soa["lon"][slot:slot + 1]))[0]
    for gi in range(K_STEP + 1, N_STEPS + 1):
        r = int(np.nonzero(g[gi]["particle_id"] == PID)[0][0])
        assert O.bits32(g[gi]["x"][r:r + 1])[0] == want, f"write {gi}: x bits"
    assert O.bits64(soa["lon"][slot:slot + 1])[0] == O.bits64(np.array([np.float64(np.float32(np.nan))]))[0], "the NaN is kept bit for bit"


def test_execute_level_every_other_id_is_bitwise_equal_to_the_run_without_the_write():
    w, c = runs()
    assert "kelp_status" in w["groups"][0]
    others = [p for p in range(10) if p != PID]
    sw = {int(p): k for k, p in enumerate(w["soa"]["particle_id"])}
    sc = {int(p): k for k, p in enumerate(c["soa"]["particle_id"])}
    for p in others:
        for f in ("lon", "lat", "z"):
            assert O.bits64(w["soa"][f][sw[p]:sw[p] + 1])[0] == O.bits64(c["soa"][f][sc[p]:sc[p] + 1])[0], f"id {p} {f}"
        for f in ("kelp_status", "failure_reason", "slot_state"):
            assert w["soa"][f][sw[p]] == c["soa"][f][sc[p]], f"id {p} {f}"
    assert len(w["groups"]) == len(c["groups"]) == N_STEPS + 1
    for gw, gc in zip(w["groups"], c["groups"]):
        mw, mc = gw["particle_id"] != PID, gc["particle_id"] != PID
        assert set(gw) == set(gc)
        for col in gw:
            assert gw[col][mw].dtype == gc[col][mc].dtype and gw[col][mw].tobytes() == gc[col][mc].tobytes(), f"rows, column {col}"
