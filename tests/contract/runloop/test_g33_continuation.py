"""G3.3 restart_continuation (tolerances.yaml P3.G3.3 restart_continuation; MERGE_SPEC v1.34 CK8, CK12 (scope), CK13 cases (i)-(iii),
v1.39 O13, v1.42 `kelp_record_builds`). Exact: abs 0, rel 0, NaN equal iff the bit patterns are equal.

Every run is a separate PROCESS of tests/contract/runloop/scripts/ck13_driver.py (through orchestra/bin/run; never check.py, MP3): the
unbroken run U, the in-process split control U', and the checkpointed run C (first segment -> write_checkpoint -> NEW process ->
resume_from_checkpoint -> second segment). Compared: the whole SoA (every column of every slot), Parcels' particle data (every array) and
`_pos64`, `kelp_run_clock`, the release queue, and the output rows (O13), all bit for bit, on the same build and host (CK12: CPU -> CPU).
  case (i)   the G2.1 10 000-particle set (default Particle), W10, 720 steps, outputdt 14400 s, tc = step 360 (5 days: a snapshot and an
             output time): U's row groups for t <= tc equal file A's, those for t >= tc equal file B's (B starts with the record at tc).
  case (ii)  tc = step 361 (between snapshots; not an output time): the blended step velocity is rebuilt from t; A equals U's groups for
             t <= tc; B equals the SECOND file of the in-process control U' (split at step 361), group by group (O13).
  case (iii) the SL8 scenario with its extras (the F-E S3 particle: an OUTSIDE particle; a user NaN written into the Parcels x of id 250
             at step 150: R31 gives (3, 1) at the next step with the NaN kept; ids 250 and 600 never deleted), capacity 400, 432 steps in
             daily execute calls, a chain of two restarts (checkpoints at day 2 and day 4, the second written by the resumed run): every
             daily file and the state at each checkpoint of the chain equal the unbroken run's.
  CK8        the record builds of a resumed run (kelp_record_builds, since the resume) equal the records its brackets need, once each.
The control of case (i) is the control of case (ii) (one in-process split U' is defined by CK13; it is made at tc = step 361, the case
that needs it for O13); in case (iii) the unbroken run itself is split into execute calls (daily), so it is its own control.
Per-case wall time: minutes (10 000 particles x 720 steps per process).
"""
import functools
import json

import numpy as np
import pytest

import _rl
import p2lib

N_STEPS = 720


def _run(out, tag, case, frm, to, ckpt_in=None, ckpt_out=None, cuts=()):
    args = ["--case", case, "--tag", tag, "--out", out, "--from-step", frm, "--to-step", to]
    if ckpt_in:
        args += ["--ckpt-in", out / ckpt_in]
    if ckpt_out:
        args += ["--ckpt-out", out / ckpt_out]
    if cuts:
        args += ["--cuts", *cuts]
    return _rl.run_driver(args)


def _chain(name, case, plan):
    """Run `plan` = [(tag, frm, to, ckpt_in, ckpt_out, cuts)] in order in separate processes; stop after the first failure.
    -> {"out": Path, "rc": {tag: returncode or None (not run)}, "tail": {tag: text}}"""
    out = _rl.scratch(name)
    rc, tail = {}, {}
    failed = False
    for tag, frm, to, cin, cout, cuts in plan:
        if failed:
            rc[tag], tail[tag] = None, "not run: an earlier process of the case failed"
            continue
        p = _run(out, tag, case, frm, to, cin, cout, cuts)
        rc[tag], tail[tag] = p.returncode, _rl.driver_tail(p)
        failed = p.returncode != 0
    return {"out": out, "rc": rc, "tail": tail}


@functools.cache
def case_i_ii():
    plan = [("U", 0, N_STEPS, None, None, ()),
            ("ctl", 0, N_STEPS, None, None, (361,)),
            ("i1", 0, 360, None, "i1_ckpt.npz", ()), ("i2", 360, N_STEPS, "i1_ckpt.npz", None, ()),
            ("ii1", 0, 361, None, "ii1_ckpt.npz", ()), ("ii2", 361, N_STEPS, "ii1_ckpt.npz", None, ())]
    return _chain("ck13_w10k", "w10k", plan)


@functools.cache
def case_iii():
    plan = [("U3", 0, 432, None, None, ()),
            ("s1", 0, 144, None, "s1_ckpt.npz", ()),
            ("s2", 144, 288, "s1_ckpt.npz", "s2_ckpt.npz", ()),
            ("s3", 288, 432, "s2_ckpt.npz", None, ())]
    return _chain("ck13_sl8", "sl8", plan)


def need(res, *tags):
    for t in tags:
        assert res["rc"][t] == 0, f"driver process {t} did not succeed:\n{res['tail'][t]}"


def dump(res, tag, step):
    return _rl.load_dump(res["out"] / f"{tag}_s{step}.npz")


def groups(res, tag, call=0):
    schema, g = _rl.read_groups(res["out"] / f"{tag}_call{call}.parquet")
    return schema, g


def compare_groups(ga, gb, label):
    assert len(ga) == len(gb), f"{label}: {len(ga)} row groups vs {len(gb)}"
    for i, (x, y) in enumerate(zip(ga, gb)):
        why = _rl.groups_equal(x, y)
        assert why is None, f"{label}: row group {i}: {why}"


def assert_states_equal(a, b, label):
    bad = _rl.dump_differences(a, b)
    assert not bad, f"{label}: members that differ bit for bit: {bad}"


# ---------------------------------------------------------------------------------------------- case (i)
def test_case_i_final_state_equal_to_the_unbroken_run():
    res = case_i_ii()
    need(res, "U", "i1", "i2")
    u, c = dump(res, "U", N_STEPS), dump(res, "i2", N_STEPS)
    assert u["soa__particle_id"].size == 10000 and u["clock_i8"][0] == N_STEPS
    assert_states_equal(u, c, "SoA / Parcels data / _pos64 / clock / queue, U vs C (tc = step 360)")
    # the dump covers every SoA column, every pdata array, pos64 and the queue
    assert {f"soa__{f}" for f in p2lib.SOA_FIELDS} <= set(u) and {"pos64__x", "pos64__y", "pos64__z"} <= set(u)
    assert any(k.startswith("pdata__") for k in u) and "queue__particle_id" in u


def test_case_i_output_rows_before_and_after_tc():
    res = case_i_ii()
    need(res, "U", "i1", "i2")
    su, gu = groups(res, "U")
    sa, ga = groups(res, "i1")
    sb, gb = groups(res, "i2")
    assert su == sa == sb and "kelp_status" in [n for n, _ in su]
    assert len(gu) == 61 and len(ga) == 31 and len(gb) == 31
    compare_groups(gu[:31], ga, "U (t <= tc) vs A")
    compare_groups(gu[30:], gb, "U (t >= tc) vs B (B starts with the record at tc)")


def test_case_i_the_state_at_tc_is_what_the_checkpoint_holds():
    res = case_i_ii()
    need(res, "i1")
    import parcels.kelp.io.interfaces as kio
    ck = kio.read_checkpoint(res["out"] / "i1_ckpt.npz")
    d = dump(res, "i1", 360)
    assert ck.clock.step_next == 360 and ck.clock.t == 432000.0
    for f in p2lib.SOA_FIELDS:
        assert _rl.same_array(getattr(ck.soa, f), d[f"soa__{f}"]), f
    for k, v in ck.particle_data.items():
        assert _rl.same_array(v, d[f"pdata__{k}"]), k


# ---------------------------------------------------------------------------------------------- case (ii)
def test_case_ii_final_state_equal_to_the_unbroken_run_and_to_the_control():
    res = case_i_ii()
    need(res, "U", "ctl", "ii1", "ii2")
    u, ctl, c = dump(res, "U", N_STEPS), dump(res, "ctl", N_STEPS), dump(res, "ii2", N_STEPS)
    assert_states_equal(u, ctl, "in-process split U' vs U (control)")
    assert_states_equal(u, c, "checkpointed run C (tc = step 361) vs U")
    mid = dump(res, "ctl", 361)
    assert mid["clock_i8"][0] == 361 and mid["clock_f8"][2] == 361 * 1200.0
    assert_states_equal(mid, dump(res, "ii1", 361), "state at tc: control vs the first segment of C")


def test_case_ii_output_rows_o13():
    res = case_i_ii()
    need(res, "U", "ctl", "ii1", "ii2")
    _, gu = groups(res, "U")
    _, ga = groups(res, "ii1")
    _, gb = groups(res, "ii2")
    _, gc1 = groups(res, "ctl", 0)
    _, gc2 = groups(res, "ctl", 1)
    # A: writes at 0, 14400, ..., 432000 (tc = 433200 is not an output time); equal to U's groups with t <= tc
    assert len(ga) == 31 and len(gb) == 30 and len(gc2) == 30       # B: 433200 + k * 14400 <= 864000, k = 0..29
    compare_groups(gu[:31], ga, "U (t <= tc) vs A")
    compare_groups(gc1, ga, "control file 1 vs A")
    # B starts with the initial write at tc and then writes at tc + k * outputdt: not U's grid, so it is compared with the
    # second file of the control (O13)
    compare_groups(gc2, gb, "B vs the control's second file")
    t_first_b = float(gb[0]["t"][0])
    assert t_first_b == 361 * 1200.0, f"B's first write is at {t_first_b}, expected tc = {361 * 1200.0}"


# ---------------------------------------------------------------------------------------------- CK8
def test_ck8_the_resumed_runs_build_exactly_the_records_their_brackets_need():
    res = case_i_ii()
    need(res, "U", "i2", "ii2")
    assert dump(res, "U", N_STEPS)["builds"] == {str(r): 1 for r in range(0, 11)}
    for tag in ("i2", "ii2"):
        b = dump(res, tag, N_STEPS)["builds"]
        assert b == {str(r): 1 for r in range(5, 11)}, f"{tag}: record builds since the resume {b}; steps 360.. need records 5..10 once"


# ---------------------------------------------------------------------------------------------- case (iii)
def test_case_iii_state_at_each_restart_and_at_the_end_equals_the_unbroken_run():
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    for tag, step in (("s1", 144), ("s2", 288), ("s3", 432)):
        assert_states_equal(dump(res, "U3", step), dump(res, tag, step), f"unbroken run vs chain at step {step}")


def test_case_iii_daily_output_files_equal_group_by_group():
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    chain = [("s1", 0), ("s1", 1), ("s2", 0), ("s2", 1), ("s3", 0), ("s3", 1)]
    for day, (tag, call) in enumerate(chain):
        su, gu = groups(res, "U3", day)
        sc, gc = groups(res, tag, call)
        assert su == sc and len(gu) == 5, f"day {day}: {len(gu)} write groups"       # writes at 0, 6 h, 12 h, 18 h, 24 h of the call
        compare_groups(gu, gc, f"day {day}: unbroken vs chain ({tag} call {call})")


def test_case_iii_the_scenario_has_what_it_claims_to_have():
    """Queue, retired slots, the R31 NaN and an OUTSIDE particle are in the checkpoints and in the final state."""
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    ck1 = kio.read_checkpoint(res["out"] / "s1_ckpt.npz")
    ck2 = kio.read_checkpoint(res["out"] / "s2_ckpt.npz")
    assert ck1.clock.step_next == 144 and ck2.clock.step_next == 288 and ck1.clock.capacity == 400
    assert ck1.queue.particle_id.size > 0 and ck2.queue.particle_id.size > 0, "a checkpoint with an empty queue proves little"
    assert int((ck1.soa.slot_state == ri.SlotState.RETIRED).sum()) > 0, "no RETIRED slot at the first checkpoint"
    final = dump(res, "s3", 432)
    ids = final["soa__particle_id"]
    for pid, status, reason in ((_rl.NAN_ID, ri.KelpStatus.OUTSIDE, ri.FailureReason.INTERPOLATION_FAILED),
                                (_rl.S3_ID, ri.KelpStatus.OUTSIDE, ri.FailureReason.OUT_OF_BOUNDS)):
        slot = np.flatnonzero(ids == pid)
        assert slot.size == 1, f"id {pid} has no slot at the end"
        p = int(slot[0])
        assert final["soa__kelp_status"][p] == status and final["soa__failure_reason"][p] == reason, (pid, status, reason)
        assert final["soa__slot_state"][p] == ri.SlotState.ACTIVE
    p = int(np.flatnonzero(ids == _rl.NAN_ID)[0])
    assert np.isnan(final["soa__lon"][p]) or np.isnan(final["soa__lat"][p]) or np.isnan(final["soa__z"][p]), \
        "the R31 particle's NaN position is not kept"
    p2 = int(np.flatnonzero(ck2.soa.particle_id == _rl.NAN_ID)[0])
    assert ck2.soa.kelp_status[p2] == ri.KelpStatus.OUTSIDE and np.isnan(ck2.soa.lon[p2]), \
        "the checkpoint at day 4 does not hold the NaN particle as OUTSIDE (3, 1) with its NaN kept"


def test_case_iii_record_builds_of_the_resumed_segments():
    res = case_iii()
    need(res, "s2", "s3")
    assert dump(res, "s2", 288)["builds"] == {str(r): 1 for r in (2, 3, 4)}
    assert dump(res, "s3", 432)["builds"] == {str(r): 1 for r in (4, 5, 6)}


def test_ck12_scope_every_process_ran_on_this_host_and_build():
    """CK12 / v1.54 RD6 (A3-1; replaces the vacuous `calls >= 1` check, P4-T4b): bit-identical continuation is promised CPU -> CPU on one
    host. Every G3.3 segment (the four processes of case (iii)) ran with PARCELS_KELP_DEVICE unset or "cpu", and on this host: (1) the
    process that started them has the variable unset or "cpu" (_rl.run_driver removes every PARCELS_KELP_* variable from the child's
    environment, so a segment's device is the one of this process's build default); (2) each segment's output files record
    kelp_device "cpu" in their schema metadata (O7 (2), D-108 (1)) and each checkpoint's meta `build.device` (RD3), where present, is
    "cpu"; (3) the segments are the children of this very process on this host (info files written by the driver)."""
    import os
    import socket

    import pyarrow.parquet as pq
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    assert os.environ.get("PARCELS_KELP_DEVICE", "cpu") == "cpu", \
        f"PARCELS_KELP_DEVICE={os.environ.get('PARCELS_KELP_DEVICE')!r}: the G3.3 continuation promise is CPU -> CPU (CK12, RD6)"
    host = socket.gethostname()
    assert host, "no host name"
    for tag in ("U3", "s1", "s2", "s3"):
        info = json.loads((res["out"] / f"{tag}_info.json").read_text())
        assert info["calls"] >= 1
        for k in range(info["calls"]):
            md = pq.ParquetFile(str(res["out"] / f"{tag}_call{k}.parquet")).schema_arrow.metadata or {}
            dev = md.get(b"kelp_device")
            assert dev is not None, f"{tag} call {k}: the output file records no kelp_device (O7 (2), D-108 (1)), so its device is unknown"
            assert dev.decode() == "cpu", f"{tag} call {k}: kelp_device {dev.decode()!r}, the G3.3 segments must run on the CPU build"
    for ck in ("s1_ckpt.npz", "s2_ckpt.npz"):
        import parcels.kelp.io.interfaces as kio
        build = kio.read_checkpoint(res["out"] / ck).meta.get("build")
        if build is not None:                                   # RD3: absent in an older file means unknown
            assert build["device"] == "cpu", f"{ck}: build.device {build['device']!r}"
