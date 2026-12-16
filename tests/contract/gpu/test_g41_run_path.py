"""G4.1 run_path (tolerances.yaml P4.G4.1 run_path; MERGE_SPEC v1.47 DM4, HD1, HD2, HD4, v1.49 DS2, DS3, v1.50 RT2, RT3, RT6, RT8 (RT3 / RT8 as amended by
OPEN-68 (b), D-118, D-120)).

Every run here is a KELP-path run on the GPU build (PARCELS_KELP_DEVICE = "cuda", default config: continuity + fixw) on W10. The first call of each run is
`resolve_device()`, so a build without the device module fails at once; each run ends with an accessor call (`kelp_prefetch_stats`), which
raises on a set that did not run on the GPU path. The CPU build is never run (CR7); the CPU side of RT3 is read from F-C records/order.json.

 (1) HD1  after execute, every column of the host SoA (`kelp_state`) equals the DeviceSoA downloaded in the test, bit for bit at every slot (the
          contract has no accessor for the DeviceSoA of a set, so the live DeviceSoA object is found among the process's objects);
 (2) HD2  a 1-day plain run with outputdt 4 h (72 steps, 6 execute_kelp calls): `PrefetchStats.transfers` d2h count == 6 (point execute_return) and no
          other D2H; with a lifetime kernel one D2H per step (user_kernel) plus one per call, and an H2D for a user write only in a step in which the kernel
          wrote (deleted);
 (3) HD4  the transfers are (count, bytes) per "<direction>:<point>" (setup: 43 B per slot; execute_return 43 B per slot per call), the waits are timed (one
          float per step), and `loads` starts with the two setup cold loads idx_a, idx_b (RT6);
 (4) DS2  after the 3-day release scenario (F-C slots/sl8_3day.npz: 300 main particles, 100 per day, 2-day lifetime kernel, capacity 350) the host slot_state and
          particle_id equal F-C's bit for bit after each day, and the downloaded device slot_state equals the host's;
 (5) DS3  the launch list is the PENDING / ACTIVE slots in ascending order, rebuilt when membership changes (release write, user Delete), not at an activation;
 (6) RT3  the cycle forward run day 9 -> 12 and the backward run day 10 -> 8 of F-C (8): `kelp_prefetch_stats(pset).loads` == records_in_build_order, or that list
          followed by exactly one record, RT3's next record after the run's last bracket (computed here with the CPU's `resolve_time_bracket`: 2 in the cycle run,
          7 in the backward run);
 (7) RT8  `kelp_record_builds` of a 3-day forward run == {r: 1} for every record of the window, plus on the GPU build at most that one next record with count 1,
          and Counter(loads) == kelp_record_builds;
 (8) DM4  the CPU `kelp_rk4_step` and `_blend_record` monkeypatched to raise: a 1-day GPU run completes;
 (9) RT2  no step without both bracket records resident: `missing` == 0 and one wait per step.
"""
import collections
import functools
import tempfile
from pathlib import Path

import numpy as np
import pytest

import p2lib
import parcels
import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.device.interfaces as di
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri
import _gpulib as G

AGE = parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))
N_PLAIN = 2000
OUTPUT_DT = 14400.0                                             # 4 h: Parcels calls execute_kelp once per output interval (HD2 (vi))
LIFETIME_S = 2 * G.DAY                                          # F-C part 7 (DS2)
LIFE_1DAY_S = 43200.0                                           # v1.60 GS1: the user kernel deletes at age >= 43200 s (SL7 idiom)


def _main_rows(n, start=0):
    rel = p2lib.release_set()[p2lib.subset_masks()["main"]][start:start + n]
    return rel[:, 0].copy(), rel[:, 1].copy(), rel[:, 2].copy()


def _release_rows(n):
    rel = p2lib.release_set()[:n]
    return rel[:, 0].copy(), rel[:, 1].copy(), rel[:, 2].copy()


def _transfer(stats, key):
    return tuple(stats.transfers.get(key, (0, 0)))


def _d2h_points(stats):
    return {k: v for k, v in stats.transfers.items() if k.startswith("d2h:")}


def _h2d_points(stats):
    return {k: v for k, v in stats.transfers.items() if k.startswith("h2d:")}


# ------------------------------------------------------------------------------------------------- scenario: plain 1-day run
@functools.cache
def plain_run():
    """1 day, 72 steps, outputdt 4 h, no user kernel. -> stats (read BEFORE any kelp_state call), plan, host and device columns."""
    lon, lat, z = _release_rows(N_PLAIN)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), lon, lat, z)
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        device = G.device_name_of_run()
        pf = parcels.ParticleFile(Path(tmp) / "plain.parquet", outputdt=OUTPUT_DT, mode="w")
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DAY, output_file=pf, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
        plan = di.kelp_device_plan(pset)
        host = G.soa_columns(pset)
        soas = G.live_device_soas()
        dev = [G.download_device_columns(d) for d in soas]
    return {"device": device, "stats": stats, "capacity": plan.capacity, "host": host, "dev": dev}



# ------------------------------------------------------------------------------------------------- scenario: lifetime kernel
@functools.cache
def lifetime_run():
    """As plain_run with a user lifetime kernel after the KELP kernel: every even particle_id is deleted at age >= 43200 s (the odd ones live on,
    so the kernel is called at all 72 steps). -> stats, the calls in which the kernel wrote a Delete, the number of calls."""
    lon, lat, z = _release_rows(N_PLAIN)
    pset = parcels.ParticleSet(p2lib.shared_fieldset(), pclass=AGE, x=lon, y=lat, z=z)
    deleted_calls = []
    calls = [0]

    def Lifetime(particles, fieldset):                         # noqa: N802
        n = calls[0]
        calls[0] += 1
        particles.age = particles.age + particles.dt
        old = (particles.age >= LIFE_1DAY_S) & (np.asarray(particles.particle_id) % 2 == 0)
        if np.any(old & (np.asarray(particles.state) == parcels.StatusCode.Success)):
            deleted_calls.append(n)
        particles.state = np.where(old, parcels.StatusCode.Delete, particles.state)

    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        device = G.device_name_of_run()
        pf = parcels.ParticleFile(Path(tmp) / "life.parquet", outputdt=OUTPUT_DT, mode="w")
        pset.execute([ri.AdvectionRK4_3D_KELP, Lifetime], dt=G.DT, runtime=G.DAY, output_file=pf, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
    return {"device": device, "stats": stats, "deleted_calls": deleted_calls, "n_calls": calls[0]}


# ------------------------------------------------------------------------------------------------- (1) HD1
def test_hd1_host_soa_equals_the_downloaded_device_soa_after_execute(record_property):
    r = plain_run()
    assert r["device"] == "cuda"
    assert len(r["dev"]) >= 1, "no DeviceSoA is alive after execute: the GPU path holds its columns on the device (HD1)"
    cap = r["capacity"]
    n_alive = int((r["host"]["slot_state"] != 0).sum())
    record_property("capacity", cap)
    record_property("n_non_free_slots", n_alive)
    assert n_alive > 0 and (r["host"]["lon"][r["host"]["particle_id"] >= 0] != 0.0).any()
    ok = []
    for dev in r["dev"]:
        if len(dev["lon"]) != cap:
            continue
        diffs = [n for n in G.SOA_NAMES if not G.same_bits(np.asarray(dev[n]), r["host"][n])]
        ok.append(diffs)
    assert ok, "no live DeviceSoA has the plan's capacity"
    assert any(not d for d in ok), f"host mirror and device SoA differ in the columns {ok}"


# ------------------------------------------------------------------------------------------------- (2) HD2 / (3) HD4
def test_hd2_a_plain_one_day_run_downloads_once_per_execute_call_and_never_per_step():
    r = plain_run()
    st = r["stats"]
    d2h = _d2h_points(st)
    assert d2h.get("d2h:execute_return", (0, 0))[0] == 6, f"D2H at the execute return: {d2h}"
    others = {k: v for k, v in d2h.items() if k != "d2h:execute_return" and v[0] != 0}
    assert not others, f"a plain run has no other D2H (no user kernel, nothing per step): {others}"


def test_hd2_with_a_lifetime_kernel_one_d2h_per_step_plus_one_per_call_and_h2d_only_in_writing_steps():
    r = lifetime_run()
    assert r["device"] == "cuda"
    st = r["stats"]
    d2h = _d2h_points(st)
    assert d2h.get("d2h:user_kernel", (0, 0))[0] == G.STEPS_PER_DAY, d2h
    assert d2h.get("d2h:execute_return", (0, 0))[0] == 6, d2h
    assert r["n_calls"] == G.STEPS_PER_DAY and len(r["deleted_calls"]) >= 1
    n_write_steps = len(set(r["deleted_calls"]))
    h2d_user = _transfer(st, "h2d:user_kernel")[0]
    assert h2d_user <= n_write_steps, f"{h2d_user} user-kernel H2D uploads in {n_write_steps} steps with a user write"


def test_hd4_transfers_are_counted_per_direction_and_sync_point_with_bytes_and_the_waits_are_timed(record_property):
    r = plain_run()
    st, cap = r["stats"], r["capacity"]
    allowed = {"setup", "release", "sweep", "activation", "user_kernel", "state", "checkpoint", "execute_return", "launch_list", "record"}
    for k, (n, nbytes) in st.transfers.items():
        d, _, point = k.partition(":")
        assert d in ("h2d", "d2h") and point in allowed, f"unknown transfer key {k}"
        assert isinstance(n, int) and isinstance(nbytes, int) and n >= 0 and nbytes >= 0 and (n == 0) == (nbytes == 0), (k, n, nbytes)
        record_property(f"transfer.{k}", [n, nbytes])
    assert _transfer(st, "h2d:setup") == (1, 43 * cap), "setup: H2D of every column of every slot, 43 B per slot (HD2 (i), DS1)"
    assert _transfer(st, "d2h:execute_return") == (6, 6 * 43 * cap), "execute return: every column of every slot, 43 B per slot per call (HD2 (vi))"
    assert _transfer(st, "h2d:record")[0] == len(st.loads) and _transfer(st, "h2d:record")[1] > 0, "one record upload per load (RT5)"
    assert len(st.wait_s) == G.STEPS_PER_DAY and all(isinstance(w, float) and w >= 0.0 for w in st.wait_s), "one timed wait per step (HD4)"
    assert isinstance(st.pinned, bool) and st.late_count >= 0 and st.late_total_s >= 0.0 and st.late_max_s >= 0.0 and st.cold >= 1
    assert tuple(st.loads[:2]) == (0, 1), f"the setup cold loads are idx_a then idx_b (RT6): loads {st.loads}"
    assert set(st.loads) <= {0, 1, 2}


# ------------------------------------------------------------------------------------------------- (4) DS2
@functools.cache
def sl8_3day():
    """F-C part 7 scenario on the GPU: 300 main particles, 100 per day at days 0..2, 2-day lifetime kernel, capacity 350, 3 daily calls."""
    lon, lat, z = _main_rows(300)
    t = np.repeat(np.arange(3) * G.DAY, 100).astype(np.int64).astype("timedelta64[s]")
    pset = parcels.ParticleSet(p2lib.shared_fieldset(), pclass=AGE, x=lon, y=lat, z=z, t=t)

    def Lifetime(particles, fieldset):                         # noqa: N802
        particles.age = particles.age + particles.dt
        particles.state = np.where(particles.age >= LIFETIME_S, parcels.StatusCode.Delete, particles.state)

    days = []
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp, capacity=350):
        device = G.device_name_of_run()
        for _ in range(3):
            pset.execute([ri.AdvectionRK4_3D_KELP, Lifetime], dt=G.DT, runtime=G.DAY, verbose_progress=False)
            host = G.soa_columns(pset)
            dev = [G.download_device_columns(d) for d in G.live_device_soas()]
            days.append({"slot_state": host["slot_state"], "particle_id": host["particle_id"], "device": dev})
        di.kelp_prefetch_stats(pset)
    return {"device": device, "days": days}


def test_ds2_slot_state_and_particle_id_equal_f_c_after_each_day(record_property):
    r, ref = sl8_3day(), G.cref2("slots/sl8_3day.npz")          # F-C2 (TF10: bitwise equal to the F-C file)
    assert r["device"] == "cuda"
    assert len(r["days"]) == 3 and ref["slot_state"].shape == (3, 350)
    for d in range(3):
        assert G.same_bits(r["days"][d]["slot_state"], ref["slot_state"][d]), f"slot_state after day {d + 1} differs from F-C"
        assert G.same_bits(r["days"][d]["particle_id"], ref["particle_id"][d]), f"particle_id after day {d + 1} differs from F-C"
        record_property(f"day{d + 1}.n_by_slot_state", {int(k): int((ref["slot_state"][d] == k).sum()) for k in np.unique(ref["slot_state"][d])})


def test_ds2_the_downloaded_device_slot_state_equals_the_host_after_each_day():
    r = sl8_3day()
    for d in range(3):
        devs = [x for x in r["days"][d]["device"] if len(x["slot_state"]) == 350]
        assert devs, "no live DeviceSoA of capacity 350"
        assert any(G.same_bits(x["slot_state"], r["days"][d]["slot_state"]) for x in devs), f"device slot_state != host after day {d + 1}"
        assert any(G.same_bits(x["particle_id"], r["days"][d]["particle_id"]) for x in devs), f"device particle_id != host after day {d + 1}"


# ------------------------------------------------------------------------------------------------- (5) DS3
def test_ds3_launch_list_membership_follows_the_slot_states():
    host = ri.allocate_soa(16)
    host.slot_state[[2, 5, 9]] = ri.SlotState.PENDING
    host.particle_id[[2, 5, 9]] = [0, 1, 2]
    host.kelp_status[[2, 5, 9]] = ri.KelpStatus.NOT_RELEASED
    dsoa = ci.allocate_device_soa(16)
    ci.soa_to_device(dsoa, host)
    lst = lambda: dsoa.launch_list.copy_to_host()[:dsoa.n_list].tolist()      # noqa: E731
    assert dsoa.n_list == 3 and lst() == [2, 5, 9], "a release write of 3 particles into FREE slots {2, 5, 9} lists exactly those slots"
    host.slot_state[2] = ri.SlotState.ACTIVE                                   # activation: membership unchanged
    host.kelp_status[2] = ri.KelpStatus.ALIVE
    ci.soa_to_device(dsoa, host, slots=np.array([2], np.int64), columns=["kelp_status", "slot_state"])
    assert lst() == [2, 5, 9]
    host.slot_state[5] = ri.SlotState.RETIRED                                  # a user Delete removes its slot at the next upload
    ci.soa_to_device(dsoa, host, slots=np.array([5], np.int64), columns=["slot_state"])
    assert dsoa.n_list == 2 and lst() == [2, 9]
    host.slot_state[0] = ri.SlotState.PENDING                                  # a later release write into slot 0 (a lower slot)
    ci.soa_to_device(dsoa, host, slots=np.array([0], np.int64), columns=["slot_state"])
    assert lst() == [0, 2, 9], "the list is in ascending slot order"
    assert dsoa.launch_list.dtype == np.int32


# ------------------------------------------------------------------------------------------------- (6) RT3 / (7) RT8 / (9) RT2
@functools.cache
def _cycle_run(name):
    """F-C (8) run `name` on the GPU: 10 particles at t_start, cycle mode. -> (loads, builds, run spec, stats)."""
    spec = G.cref_json("records/order.json")[name]
    lon, lat, z = _release_rows(spec["n_particles"])
    t0 = np.full(spec["n_particles"], spec["t_start_s"]).astype(np.int64).astype("timedelta64[s]")
    pset = parcels.ParticleSet(p2lib.shared_fieldset(), x=lon, y=lat, z=z, t=t0)
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp, on_exhausted=spec["on_exhausted"]):
        device = G.device_name_of_run()
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=spec["dt_s"], runtime=spec["runtime_s"], verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
        builds = dict(kio.kelp_record_builds(pset))
    return {"device": device, "loads": tuple(stats.loads), "builds": builds, "spec": spec, "missing": stats.missing,
            "waits": len(stats.wait_s)}


@pytest.mark.parametrize("name,expected_next", [("cycle_forward_day9_to_day12", 2), ("backward_day10_to_day8", 7)])
def test_rt3_load_order_equals_the_cpu_build_order_of_f_c_optionally_plus_the_next_record(name, expected_next, record_property):
    run = _cycle_run(name)
    spec = run["spec"]
    assert run["device"] == "cuda"
    order = [int(x) for x in spec["records_in_build_order"]]
    n_steps = int(round(spec["runtime_s"] / abs(spec["dt_s"])))
    nxt = G.next_record_after(spec["t_start_s"], spec["dt_s"], n_steps, spec["on_exhausted"])
    record_property("loads", list(run["loads"]))
    record_property("f_c_order", order)
    record_property("rt3_next_record", nxt)
    assert nxt == expected_next, f"RT3's next record by the CPU's resolve_time_bracket: {nxt}, OPEN-68 (b) states {expected_next}"
    assert list(run["loads"]) in (order, order + [nxt]), f"loads {list(run['loads'])} != F-C order {order} (+ [{nxt}])"
    assert dict(collections.Counter(run["loads"])) == run["builds"], "Counter(loads) must equal kelp_record_builds (RT8)"


@functools.cache
def forward_3day():
    """A 3-day forward stop-mode run (216 steps) of 500 particles. -> builds, loads, stats."""
    lon, lat, z = _release_rows(500)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), lon, lat, z)
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        device = G.device_name_of_run()
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=3 * G.DAY, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
        builds = dict(kio.kelp_record_builds(pset))
    return {"device": device, "builds": builds, "stats": stats}


def test_rt8_record_builds_of_a_three_day_forward_run(record_property):
    r = forward_3day()
    assert r["device"] == "cuda"
    n_steps = 3 * G.STEPS_PER_DAY
    window = G.window_records(0.0, G.DT, n_steps, "stop")
    nxt = G.next_record_after(0.0, G.DT, n_steps, "stop")
    record_property("window", window)
    record_property("rt3_next_record", nxt)
    want = {rec: 1 for rec in window}
    ok = [want] + ([{**want, nxt: 1}] if nxt is not None and nxt not in window else [])
    assert r["builds"] in ok, f"kelp_record_builds {r['builds']} not in {ok}"
    assert dict(collections.Counter(r["stats"].loads)) == r["builds"], "Counter(PrefetchStats.loads) must equal kelp_record_builds"
    assert tuple(r["stats"].loads[:2]) == (0, 1)


def test_rt2_no_step_runs_without_both_bracket_records_resident():
    r = forward_3day()
    assert r["stats"].missing == 0, "PrefetchStats.missing must be 0 after the wait of RT6"
    assert len(r["stats"].wait_s) == 3 * G.STEPS_PER_DAY
    cr = _cycle_run("cycle_forward_day9_to_day12")
    assert cr["missing"] == 0 and cr["waits"] == int(round(cr["spec"]["runtime_s"] / abs(cr["spec"]["dt_s"])))


# ------------------------------------------------------------------------------------------------- (8) DM4
def test_dm4_a_gpu_run_completes_with_the_cpu_step_and_blend_monkeypatched_to_raise(monkeypatch):
    import parcels.gpu.step._cpu as cpu_step
    import parcels.gpu.step.interfaces as step_iface
    import parcels.kelp.run._run as run_mod

    def boom(*args, **kwargs):
        raise RuntimeError("the CPU step / blend must not be called on the GPU path (DM4, D-084)")

    with pytest.raises(RuntimeError):
        boom()                                                              # the control: the replacement really raises
    monkeypatch.setattr(cpu_step, "kelp_rk4_step", boom)
    monkeypatch.setattr(step_iface, "kelp_rk4_step", boom)
    monkeypatch.setattr(run_mod, "_blend_record", boom)
    monkeypatch.setattr(run_mod, "kelp_rk4_step", boom, raising=False)
    lon, lat, z = _release_rows(300)
    pset = p2lib.make_pset(p2lib.shared_fieldset(), lon, lat, z)
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        assert G.device_name_of_run() == "cuda"
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DAY, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
        moved = G.state_by_id(pset)
    assert len(stats.wait_s) == G.STEPS_PER_DAY
    assert (moved["kelp_status"] == ri.KelpStatus.ALIVE).any() and np.isfinite(moved["lon"]).all()
    assert (G.bits64(moved["lon"]) != G.bits64(lon[np.argsort(moved["particle_id"])])).any(), "the particles must have moved"
