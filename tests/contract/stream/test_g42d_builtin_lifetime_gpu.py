"""P5b G4.2d built-in lifetime, GPU build (tolerances.yaml P5b.G4.2d gpu_identity, cpu_gpu_bookkeeping, sync_points, host_work, gpu_restart; MERGE_SPEC v1.79 BL5, BL6,
BL7, BL10, BL11; v1.47 HD2 / HD4; v1.63 SB1 / SB3; v1.60 GS2; v1.34 CK13). Written from the contract and the public interfaces only (P5-T4k).

Every run is in a CHILD process (GS2: the session holds no context while a child runs): the runloop suite's scripts/bl_driver.py (whole scenarios, first segment + checkpoint,
resume) and this suite's scripts/g42d_child.py (sync points, host work), started through orchestra/bin/run after the parent's context is closed (CX5). The scenarios, the
comparison of BL10 (1)-(6) and the records are the runloop suite's tests/contract/runloop/_bl.py (reused by import, never edited).

  gpu_identity         BL10 (1)-(6) on the GPU build: X_gpu (built-in) vs Y_gpu (Variable age + LifetimeRef(T) after the KELP kernel, so Y_gpu takes the HD2 (iv) path), scenarios
                       A, B, D, E; same build and device (two child processes), every compared value of P5b.G3.1b cpu_identity, bit for bit
  cpu_gpu_bookkeeping  BL6 / DS2: A with the built-in on the CPU build (child, PARCELS_KELP_DEVICE=cpu) and the GPU build, same capacity: slot_state and particle_id of every slot at
                       every day boundary and the retirement step of every id equal (positions are not compared here)
  sync_points          BL5 / HD2 / HD4: plain GPU run, W10, 3 days, daily releases of 1,000, T = 1 day, outputdt 4 h: D2H count 18, no "user_kernel" key, h2d:lifetime count 3
                       (steps 71, 143, 215), its slot_state bytes the retired count, no D2H in any other step
  host_work            BL5 / SB1 / SB3: 10 active, 1,000,000 queued for day 9, T = 1 day, 3 days, numpy's searchsorted, isin, sort, argsort, unique, concatenate, copy, ndarray.copy,
                       nonzero, flatnonzero and where wrapped: no call from parcels/kelp/** or parcels/gpu/** with an argument of length >= 1,000,000 between two release writes
  gpu_restart          BL7, BL10 (7): A with the built-in, checkpoints at the end of steps 142 and 143, each resumed in a new process (the config file without lifetime_s) to day 6:
                       CK13 (1)-(4) against the unbroken GPU built-in run

Exact: abs 0, rel 0, NaN by bit pattern (v1.40 SC6 (3)).
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _bllib as BL
import _bl
import _streamlib as S

HERE = Path(__file__).resolve().parent
CHILD = HERE / "scripts" / "g42d_child.py"
DRIVER = _bl.DRIVER

T_ID = S.tol("P5b", "G4.2d", "gpu_identity")
T_BOOK = S.tol("P5b", "G4.2d", "cpu_gpu_bookkeeping")
T_SYNC = S.tol("P5b", "G4.2d", "sync_points")
T_HOST = S.tol("P5b", "G4.2d", "host_work")
T_REST = S.tol("P5b", "G4.2d", "gpu_restart")
ID_SCENARIOS = ["A", "B", "C", "D", "E", "F1"]   # BL10 BL-A..BL-F (BL-F is F1: T = 1 day, run 2 days; P5-T4t, D-224 (2))
DT_ABS = 1200.0


def last_line(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1][:300] if lines else ""


def child_ok(r, label):
    assert r["rc"] == 0, f"{label}: the child failed with: {last_line(r['stderr'])}\n{r['tail']}"


# ------------------------------------------------------------------------------------------------------------- the runs (children)
@S.cached
def whole(mode: str, device: str, scenarios: tuple) -> dict:
    """bl_driver.py --mode `mode` --scenarios ... on the `device` build in a child: -> {"result": {name: {"records", "error"}}, "dir"} (host data only)."""
    out = S.scratch(f"g42d_{mode}_{device}_")
    r = BL.run_python_child(DRIVER, ["--out", out, "--mode", mode, "--scenarios", *scenarios], device)
    child_ok(r, f"{mode} on {device} {scenarios}")
    res = _bl.load_result(out / "result.pkl")
    assert res is not None, f"no result.pkl: {r['tail']}"
    return {"result": res, "dir": out}


@S.cached
def restarted(b0: int) -> dict:
    """A (built-in, GPU) to boundary b0 in a child (checkpoint), then a NEW child resumes it to day 6 under a config file WITHOUT lifetime_s."""
    out = S.scratch(f"g42d_restart_{b0}_")
    ck = out / f"A_builtin_{b0}.npz"
    r = BL.run_python_child(DRIVER, ["--out", out / "first", "--mode", "builtin", "--scenarios", "A", "--to-b", b0, "--ckpt-out", ck], "cuda")
    child_ok(r, f"first segment to boundary {b0}")
    assert ck.exists(), f"no checkpoint written: {r['tail']}"
    r = BL.run_python_child(DRIVER, ["--out", out / "resumed", "--mode", "builtin", "--scenarios", "A", "--ckpt-in", ck, "--from-b", b0], "cuda")
    child_ok(r, f"resume at boundary {b0}")
    res = _bl.load_result(out / "resumed" / "result.pkl")
    assert res is not None and "A" in res, r["tail"]
    return {"result": res["A"], "ckpt": ck}


@S.cached
def single(mode: str) -> dict:
    out = S.scratch(f"g42d_{mode}_")
    r = BL.run_python_child(CHILD, ["--mode", mode, "--out", out], "cuda")
    j = json.loads((out / "result.json").read_text()) if (out / "result.json").exists() else None
    assert j is not None, f"the child wrote no result.json:\n{r['tail']}"
    assert "error" not in j, f"the {mode} child failed with: {last_line(j['error'])}\n{j['error'][-1800:]}"
    child_ok(r, mode)
    assert j.get("done"), r["tail"]
    return j


# ------------------------------------------------------------------------------------------------------------- gpu_identity
@pytest.mark.parametrize("name", ID_SCENARIOS)
def test_gpu_identity_built_in_run_equals_the_reference_run_on_the_gpu(name, record_property):
    assert not S.exact_entry_problems(T_ID), S.exact_entry_problems(T_ID)
    x = whole("builtin", "cuda", tuple(ID_SCENARIOS))["result"][name]
    y = whole("reference", "cuda", tuple(ID_SCENARIOS))["result"][name]
    assert x["error"] is None and y["error"] is None, (x["error"], y["error"])
    sc = _bl.scenario(name)
    assert len(x["records"]) == len(_bl.plan(sc))
    problems = _bl.run_problems(x, y, f"GPU scenario {name}")
    record_property("n_boundaries", len(x["records"]))
    assert not problems, "\n".join(problems[:12])
    bad = _bl.expected_retirement_problems(sc, x["records"])
    assert not bad, f"scenario {name}: {len(bad)} particles retire at the wrong step on the GPU build, e.g. {bad[:5]}"
    # the clocks after the last call are equal (BL5's GPU loop stop on an emptied set, BL-F), as the CPU cpu_identity test asserts
    cx, cy = x["records"][-1]["dump"]["clock_i8"].tolist(), y["records"][-1]["dump"]["clock_i8"].tolist()
    assert cx == cy, f"scenario {name}: clocks after the last call differ: {cx} vs {cy}"
    if name == "F1":
        last = x["records"][-1]["dump"]
        n_active = int((last["soa__slot_state"] == _bl.ri.SlotState.ACTIVE).sum())
        assert n_active == 0 and int(last["clock_i8"][0]) == 72, f"F1 must empty the set and stop at step 72: active {n_active}, clock {cx}"


# ------------------------------------------------------------------------------------------------------------- cpu_gpu_bookkeeping
def test_cpu_gpu_bookkeeping_slot_state_particle_id_and_retirement_steps_are_equal():
    assert not S.exact_entry_problems(T_BOOK), S.exact_entry_problems(T_BOOK)
    cpu = whole("builtin", "cpu", ("A",))["result"]["A"]
    gpu = whole("builtin", "cuda", tuple(ID_SCENARIOS))["result"]["A"]
    assert cpu["error"] is None and gpu["error"] is None
    sc = _bl.scenario("A")
    assert sc["capacity"] == sc["c_min"], "both builds run with the same PARCELS_KELP_CAPACITY = C_min"
    by_cpu = {r["b"]: r for r in cpu["records"]}
    by_gpu = {r["b"]: r for r in gpu["records"]}
    days = [b for b in sorted(by_cpu) if b % _bl.STEPS_PER_DAY == 0]
    assert days == [72 * k for k in range(1, 7)] and set(days) <= set(by_gpu), days
    bad = []
    for b in days:
        for col in ("soa__slot_state", "soa__particle_id"):
            if not _bl._same(by_cpu[b]["dump"][col], by_gpu[b]["dump"][col]):
                bad.append(f"day boundary {b}: {col} differs between the CPU and the GPU build")
    assert not bad, "\n".join(bad)
    rb_cpu, rb_gpu = _bl.retirement_b(cpu["records"]), _bl.retirement_b(gpu["records"])
    assert rb_cpu == rb_gpu, f"retirement boundary per id differs CPU vs GPU for {sorted(k for k in set(rb_cpu) | set(rb_gpu) if rb_cpu.get(k) != rb_gpu.get(k))[:8]}"
    assert len(rb_cpu) > 0


# ------------------------------------------------------------------------------------------------------------- sync_points
def _count(tr, prefix):
    return sum(v[0] for k, v in tr.items() if k.startswith(prefix))


def test_sync_points_plain_gpu_run_has_no_per_step_transfer_and_h2d_lifetime_only_at_retirement_steps(record_property):
    assert not S.exact_entry_problems(T_SYNC), S.exact_entry_problems(T_SYNC)
    j = single("sync_points")
    assert j["device"] == "cuda"
    tr = j["transfers"]
    for k, v in tr.items():
        record_property(f"transfer.{k}", v)
    assert j["step_next"] == 216 and j["n_wait"] == 216, f"3 days at 1200 s: {j['step_next']} steps, {j['n_wait']} waits"
    assert _count(tr, "d2h:") == 18 and tr.get("d2h:execute_return", [0, 0])[0] == 18, \
        f"D2H count must be 18 (HD2 (vi): one per execute call, none per step; kelp_state not yet called): {tr}"
    assert not any("user_kernel" in k and v[0] > 0 for k, v in tr.items()), f"no transfer key 'user_kernel' (no Python user kernel, HD2 (iv) does not occur): {tr}"
    lifetime = tr.get("h2d:lifetime")
    assert lifetime is not None, f"no h2d:lifetime entry (HD4): {sorted(tr)}"
    assert lifetime[0] == 3, f"h2d:lifetime count {lifetime[0]}, expected 3 (steps 71, 143, 215)"
    retired = 3 * 1000
    extra = lifetime[1] - retired
    record_property("h2d_lifetime_bytes", lifetime[1])
    record_property("slot_state_bytes_expected", retired)
    # HD4: bytes = slot_state 1 B per retired slot (the BL5 test idea: == the retired count) plus, where the launch list is counted under this key, its int32 entries
    assert extra >= 0 and extra % 4 == 0, f"h2d:lifetime bytes {lifetime[1]}: slot_state of {retired} retired slots is {retired} B; the rest must be launch-list int32 entries"
    assert j["active_slots_at_end"] == 0, "after day 3 every cohort has retired"
    d2h_after = _count(j["transfers_after_kelp_state"], "d2h:")
    assert d2h_after == 19, f"one kelp_state call adds exactly one D2H (HD2 (v)): {d2h_after}"


# ------------------------------------------------------------------------------------------------------------- host_work
def test_host_work_no_call_scales_with_the_queue_between_release_writes(record_property):
    assert not S.exact_entry_problems(T_HOST), S.exact_entry_problems(T_HOST)
    assert not BL.recorder_problems(), BL.recorder_problems()
    j = single("host_work")
    assert not j["recorder_problems"], j["recorder_problems"]
    assert j["step_next"] == 216 and j["queue"] == BL.BIG and j["active"] == 0, \
        f"scenario: clock {j['step_next']}, queue {j['queue']}, active {j['active']}: the 10 particles retire in step 71 and the queue stays"
    assert j["n_steps_recorded"] == 215
    secs = j["step_s"]
    ret = j["retirement_call_index"]
    others = [s for k, s in enumerate(secs) if k != ret]
    record_property("n_recorded_calls", j["n_recorded_calls"])
    record_property("largest_argument_length", max(j["largest_per_step"] + [0]))
    record_property("mean_host_s_per_non_release_step", float(np.mean(secs)))
    record_property("mean_host_s_per_step_without_the_retirement_step", float(np.mean(others)))
    record_property("host_s_of_the_retirement_step", float(secs[ret]))
    offending = [c for c in j["large_calls"] if c[2] >= BL.BIG]
    assert not offending, f"{len(offending)} calls with an argument of length >= {BL.BIG}; first: {offending[:5]}"


# ------------------------------------------------------------------------------------------------------------- gpu_restart
@pytest.mark.parametrize("b0", list(_bl.CK_BOUNDARIES), ids=["end-of-step-142", "end-of-step-143"])
def test_gpu_restart_the_built_in_run_continues_bit_identically_in_a_new_process(b0):
    assert not S.exact_entry_problems(T_REST), S.exact_entry_problems(T_REST)
    unbroken = whole("builtin", "cuda", tuple(ID_SCENARIOS))["result"]["A"]
    r = restarted(b0)
    res = r["result"]
    assert res["error"] is None and res["records"][0]["b"] == b0 and res["records"][-1]["b"] == 432
    import parcels.kelp.io.interfaces as kio
    cfg = kio.read_checkpoint(r["ckpt"]).meta["config"]
    assert cfg.get("lifetime_s") == 2 * _bl.DAY, f"the GPU run's checkpoint config: {cfg}"
    problems = _bl.run_problems(unbroken, res, f"CK13 GPU X unbroken vs X resumed at b={b0}", b_min=b0, compare_warnings=False)   # not the same calls
    assert not problems, "\n".join(problems[:12])
    assert _bl.retirement_b(res["records"])[0] == 144


# ------------------------------------------------------------------------------------------------------------- legacy_checkpoint (P5-T4l, D-209 (P3))
FG_I1 = S.FG_DIR / "restart_i" / "i1_ckpt.npz"
FG_I2_DUMP = S.FG_DIR / "restart_i" / "i2_s720.npz"
FG_I2_ROWS = S.FG_DIR / "restart_i" / "i2_call0.parquet"
CK13_DRIVER = HERE.parents[0] / "runloop" / "scripts" / "ck13_driver.py"
T_LEGACY = S.tol("P5b", "G4.2d", "legacy_checkpoint")


@S.cached
def legacy_resumed() -> dict:
    """F-G's own i1_ckpt.npz (read in place) resumed as i2 by ck13_driver.py (--case w10k --tag i2 --from-step 360 --to-step 720, PARCELS_KELP_DEVICE=cuda) in a child."""
    S.release_parent_context()
    from p2lib import need
    need(FG_I1, FG_I2_DUMP, FG_I2_ROWS, what="F-G gpu_ref/restart_i")
    out = S.scratch("g42d_legacy_")
    try:
        r = S.run_child(CK13_DRIVER, ["--case", "w10k", "--tag", "i2", "--out", out, "--from-step", 360, "--to-step", 720, "--ckpt-in", FG_I1])
    finally:
        BL.restore_parent_context()
    return {"out": out, "rc": r["rc"], "tail": r["tail"], "stderr": r["stderr"]}


@S.cached
def legacy_lifetime_probe() -> dict:
    """The child's report of the resumed set's lifetime_s (g42d_child.py --mode legacy_lifetime; no stepping)."""
    out = S.scratch("g42d_legacy_lt_")
    r = BL.run_python_child(CHILD, ["--mode", "legacy_lifetime", "--out", out, "--ckpt-in", FG_I1], "cuda")
    j = json.loads((out / "result.json").read_text()) if (out / "result.json").exists() else None
    assert j is not None, f"the child wrote no result.json:\n{r['tail']}"
    assert "error" not in j, f"the legacy_lifetime child failed with: {last_line(j['error'])}\n{j['error'][-1800:]}"
    child_ok(r, "legacy_lifetime")
    return j


def test_legacy_checkpoint_f_g_i1_resumed_as_i2_equals_f_g_i2_and_lifetime_s_is_none(record_property):
    assert not S.exact_entry_problems(T_LEGACY), S.exact_entry_problems(T_LEGACY)
    import parcels.kelp.io.interfaces as kio
    import _rl
    # precondition: the old file's meta config has no lifetime_s (written at tag gate-P4, before the built-in lifetime)
    pre = kio.read_checkpoint(FG_I1).meta["config"]
    assert "lifetime_s" not in pre, f"F-G's i1_ckpt.npz must predate lifetime_s: {pre}"
    # (a) the bitwise parts, first: CK13 (1)-(4) against F-G's i2
    res = legacy_resumed()
    assert res["rc"] == 0, f"ck13_driver i2 from F-G's i1_ckpt.npz did not succeed:\n{res['tail']}"
    got, ref = _rl.load_dump(res["out"] / "i2_s720.npz"), _rl.load_dump(FG_I2_DUMP)
    record_property("n_members", len(ref))
    assert got["clock_i8"][0] == 720
    bad = _rl.dump_differences(got, ref)
    assert not bad, f"members of the resumed state at step 720 that differ from F-G's i2_s720.npz bit for bit: {bad}"
    schema_g, rows_g = _rl.read_groups(res["out"] / "i2_call0.parquet")
    schema_r, rows_r = _rl.read_groups(FG_I2_ROWS)
    assert schema_g == schema_r, f"output schema (columns, dtypes) differs from F-G's i2_call0.parquet: {schema_g} vs {schema_r}"
    assert len(rows_g) == len(rows_r), f"{len(rows_g)} row groups, F-G has {len(rows_r)}"
    diff = [(k, d) for k, (a, b) in enumerate(zip(rows_g, rows_r)) if (d := _rl.groups_equal(a, b)) is not None]
    assert not diff, f"row groups differing from F-G's i2_call0.parquet: {diff[:5]}"
    # (b) the lifetime field, last: the resumed set's kelp_run_config(pset).lifetime_s is None (reported back by the child)
    j = legacy_lifetime_probe()
    assert j["step_next"] == 360 and "lifetime_s" not in j["meta_config"], j
    assert j["has_lifetime_s_field"] is True, "KelpRunConfig has no lifetime_s field (BL1), so the resumed set cannot report lifetime_s None"
    assert j["lifetime_s"] is None, f"the resumed set's lifetime_s is {j['lifetime_s']!r}, expected None (BL7 / CK7)"
