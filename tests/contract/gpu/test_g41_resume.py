"""G4.1 cpu_to_gpu_resume, gpu_to_cpu_resume (tolerances.yaml P4.G4.1 cpu_to_gpu_resume, gpu_to_cpu_resume; MERGE_SPEC v1.54 RD1, RD2, RD3, RD5).

This is the one file of the gpu suite that may set PARCELS_KELP_DEVICE to a value other than "cuda" (CR7: the GPU -> CPU resume of RD5 is reported, and a
CPU build resumes a checkpoint without running). In-process cases (a context is created in the test process):
 RD1  a GPU set's checkpoint after 1 day equals `kelp_state` member by member (every `soa__<field>` bitwise), the member list equals a CPU checkpoint's (F-C
      resume/ck_day5.npz, written by the gate-P3 CPU build), and the transfer is counted (d2h:checkpoint, 43 B per slot);
 RD2  F-C's checkpoint (capacity 10 000, no `build` key) resumes with "cuda": plan capacity = the stored capacity, capacity_source "checkpoint", the next execute
      cold-loads the bracket records of step_next in the order idx_a, idx_b (PrefetchStats.loads begins at the resume); with the budget monkeypatched below its
      plan the resume raises ValueError naming the capacity and "MERGE_SPEC v1.54 RD2" before any device allocation; with "cpu" it resumes on the CPU build;
 RD3  the checkpoint meta key `build`: "cuda" with the GPU name for a GPU checkpoint, "cpu" for a CPU build's; a file whose meta lacks `build` (F-C's) resumes.
Child-process cases (the child runs through orchestra/bin/run after the parent closed its context, CX5; scripts/gpu_resume_child.py):
 RD5  F-C ck_day5.npz resumed with "cuda" and run to day 10: the bookkeeping right after the resume (slot_state, particle_id, queue, clock, next_id) equals the file's
      exactly; the codes of every set equal F-C traj at every matched time after the resume; h, v of the main set at t = 864000 s within the thresholds of
      cpu_to_gpu_resume (all matched times reported);
 RD5r a GPU checkpoint at step 360 (a GPU run of the same set) resumed on the CPU build to day 10: reported only (median / p95 / max of h and v, code agreement); the test
      passes iff the resume runs and returns 30 matched times.
"""
import functools
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p2lib
import parcels
import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.device.interfaces as di
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri
import _gpulib as G

CHILD = Path(__file__).resolve().parent / "scripts" / "gpu_resume_child.py"
CK_DAY5 = G.cref2_path("resume/ck_day5.npz")                                   # F-C2 (TF9, TF37)
N_SEG_AFTER = 30                                                      # segments from step 360 (day 5) to day 10
N_RESUME_SET = 2000


def _members(path):
    with np.load(str(path), allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _meta(path):
    return json.loads(str(_members(path)["meta"]))


# ------------------------------------------------------------------------------------------------- RD1
@functools.cache
def gpu_checkpoint_after_one_day():
    """A 2000-particle GPU run of 1 day, its checkpoint and kelp_state at that moment -> host data (the checkpoint file lives in a kept scratch directory)."""
    rel = p2lib.release_set()[:N_RESUME_SET]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    scratch = Path(tempfile.mkdtemp(prefix="gpu_rd1_"))
    with G.gpu_run_env(scratch):
        assert G.device_name_of_run() == "cuda"
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DAY, verbose_progress=False)
        before = di.kelp_prefetch_stats(pset)
        path = kio.write_checkpoint(pset, str(scratch / "gpu_ck.npz"))
        after = di.kelp_prefetch_stats(pset)
        host = G.soa_columns(pset, names=G.SOA_NAMES + ("t_release",))
        cap = di.kelp_device_plan(pset).capacity
    return {"path": str(path), "host": host, "capacity": cap, "d2h_before": before.transfers.get("d2h:checkpoint", (0, 0)),
            "d2h_after": after.transfers.get("d2h:checkpoint", (0, 0))}


def test_rd1_gpu_checkpoint_members_equal_kelp_state_bitwise():
    r = gpu_checkpoint_after_one_day()
    m = _members(r["path"])
    bad = [n for n in G.SOA_NAMES + ("t_release",) if not G.same_bits(m[f"soa__{n}"], r["host"][n])]
    assert not bad, f"soa members differing from kelp_state: {bad}"


def test_rd1_member_list_equals_a_cpu_checkpoints():
    r = gpu_checkpoint_after_one_day()
    assert sorted(_members(r["path"])) == sorted(_members(CK_DAY5)), "a GPU checkpoint has the members of a CPU checkpoint (CK10)"


def test_rd1_the_checkpoint_download_is_counted_43_bytes_per_slot():
    r = gpu_checkpoint_after_one_day()
    n0, b0 = r["d2h_before"]
    n1, b1 = r["d2h_after"]
    assert n1 == n0 + 1 and b1 - b0 == 43 * r["capacity"], (r["d2h_before"], r["d2h_after"], r["capacity"])


# ------------------------------------------------------------------------------------------------- RD2 / RD3
def test_rd2_the_cpu_checkpoint_resumes_on_the_gpu_with_the_stored_capacity(tmp_path, record_property):
    stored = _members(CK_DAY5)
    cap = int(stored["clock_i8"][2])
    step_next = int(stored["clock_i8"][0])
    fs = p2lib.shared_fieldset()
    with G.gpu_run_env(tmp_path, capacity=12345):                          # PARCELS_KELP_CAPACITY must not be read at a resume (CK11)
        assert G.device_name_of_run() == "cuda"
        pset = kio.resume_from_checkpoint(fs, parcels.Particle, str(CK_DAY5))
        plan = di.kelp_device_plan(pset)
        assert plan.capacity == cap and plan.capacity_source == "checkpoint", (plan.capacity, plan.capacity_source)
        assert plan.ring_depth in (3, 4)
        assert tuple(di.kelp_prefetch_stats(pset).loads) == (), "a resumed set's loads begin at the resume (SR8)"
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DT, verbose_progress=False)
        stats = di.kelp_prefetch_stats(pset)
    a, b = G.bracket_records(step_next * G.DT, 1, "stop")
    want = (a,) if a == b else (a, b)
    record_property("loads", list(stats.loads))
    assert tuple(stats.loads[:len(want)]) == want, f"the two cold loads at a resume are idx_a, idx_b of step_next: {want}, got {stats.loads}"
    assert stats.cold >= len(want)


def test_rd2_a_plan_that_does_not_fit_refuses_before_any_allocation_naming_the_capacity(tmp_path, monkeypatch):
    stored = _members(CK_DAY5)
    cap = int(stored["clock_i8"][2])
    monkeypatch.setattr(di, "BUDGET_BYTES", 1_000_000)
    try:
        import parcels.gpu.device._device as dev_mod
        monkeypatch.setattr(dev_mod, "BUDGET_BYTES", 1_000_000, raising=False)
    except ImportError:
        pass
    before = ci.device_memory_usage().current_bytes
    with G.gpu_run_env(tmp_path):
        with pytest.raises(ValueError) as e:
            kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, str(CK_DAY5))
    msg = str(e.value)
    assert str(cap) in msg or f"{cap:,}" in msg, msg
    assert "MERGE_SPEC v1.54 RD2" in msg, msg
    assert ci.device_memory_usage().current_bytes == before, "nothing may be allocated on the device before the refusal"


def test_rd2_with_cpu_the_checkpoint_resumes_on_the_cpu_build_and_rd3_a_cpu_checkpoint_has_build_cpu(tmp_path):
    stored = _members(CK_DAY5)
    assert "build" not in _meta(CK_DAY5), "F-C's checkpoint (written before RD3) has no build key"
    out = tmp_path / "cpu_ck.npz"
    cfg = p2lib.default_config(tmp_path)
    with p2lib.kelp_env(config=cfg), G.env_vars(PARCELS_KELP_DEVICE="cpu", PARCELS_KELP_CAPACITY=None):
        pset = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, str(CK_DAY5))
        assert kio.kelp_run_clock(pset).step_next == int(stored["clock_i8"][0])
        with pytest.raises(ValueError):
            di.kelp_device_plan(pset)                                      # not a GPU set
        kio.write_checkpoint(pset, str(out))
    build = _meta(out)["build"]
    assert build["device"] == "cpu", build
    assert set(build) >= {"device", "numba", "numba_cuda", "gpu_name", "driver", "cuda_runtime"}
    assert build["gpu_name"] is None


def test_rd3_a_gpu_checkpoint_has_build_cuda_with_the_gpu_name_and_resumes_back_on_the_gpu(tmp_path):
    r = gpu_checkpoint_after_one_day()
    meta = _meta(r["path"])
    build = meta["build"]
    assert build["device"] == "cuda"
    assert isinstance(build["gpu_name"], str) and build["gpu_name"], build
    assert set(build) >= {"device", "numba", "numba_cuda", "gpu_name", "driver", "cuda_runtime"}
    assert isinstance(build["numba"], str) and isinstance(build["numba_cuda"], str)
    assert isinstance(build["driver"], str) and isinstance(build["cuda_runtime"], str)
    with G.gpu_run_env(tmp_path):
        pset = kio.resume_from_checkpoint(p2lib.shared_fieldset(), parcels.Particle, r["path"])      # provenance only: never compared
        assert di.kelp_device_plan(pset).capacity_source == "checkpoint"


# ------------------------------------------------------------------------------------------------- RD5 (children)
def _run_child(mode, out_dir, ckpt_in=None, device="cuda"):
    """scripts/gpu_resume_child.py through orchestra/bin/run in a fresh process; the parent's context is closed first (CX5)."""
    if device == "cuda":                                                  # P4-T4d: the device choice is made in THIS process first, so a build without the
        with G.env_vars(PARCELS_KELP_DEVICE="cuda"):                      # device module fails here with its own error (class stub), not as a child's rc != 0
            assert di.resolve_device() == "cuda"
    G.release_parent_context()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    if device is not None:
        env["PARCELS_KELP_DEVICE"] = device
    cmd = [str(G.REPO / "orchestra" / "bin" / "run"), "python", str(CHILD), "--mode", mode, "--out", str(out_dir), "--n-seg", str(N_SEG_AFTER)]
    if ckpt_in:
        cmd += ["--ckpt-in", str(ckpt_in)]
    p = subprocess.run(cmd, cwd=str(G.REPO), env=env, capture_output=True, text=True, timeout=5400)
    tail = f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"
    info = json.loads((Path(out_dir) / "info.json").read_text()) if (Path(out_dir) / "info.json").exists() else None
    return {"rc": p.returncode, "tail": tail, "info": info, "dir": Path(out_dir)}


@functools.cache
def cpu_to_gpu():
    return _run_child("cpu2gpu", Path(tempfile.mkdtemp(prefix="gpu_rd5_")), ckpt_in=CK_DAY5, device="cuda")


@functools.cache
def gpu_to_cpu():
    d = Path(tempfile.mkdtemp(prefix="gpu_rd5r_"))
    a = _run_child("gpu_ckpt", d / "a", device="cuda")
    if a["rc"] != 0 or not (d / "a" / "ckpt.npz").exists():
        return {"a": a, "b": None}
    b = _run_child("gpu2cpu", d / "b", ckpt_in=d / "a" / "ckpt.npz", device=None)
    return {"a": a, "b": b}


def _after_resume_rows():
    """Reference rows of F-C traj for the segments after the resume (31..60) and the matching child states by particle id."""
    ref = G.cref2("traj/w10_10k.npz")
    per_seg = int(round(G.SEGMENT_S / G.DT))                              # steps per 14400 s segment
    return ref, list(range(int(_members(CK_DAY5)["clock_i8"][0]) // per_seg + 1, G.N_SEG + 1))


def test_rd5_bookkeeping_right_after_the_resume_equals_the_checkpoint_exactly():
    r = cpu_to_gpu()
    assert r["rc"] == 0, r["tail"]
    assert r["info"]["capacity_source"] == "checkpoint" and r["info"]["device_env"] == "cuda"
    ck = _members(CK_DAY5)
    got = dict(np.load(r["dir"] / "at_resume.npz", allow_pickle=False))
    assert G.same_bits(got["slot_state"], ck["soa__slot_state"]) and G.same_bits(got["particle_id"], ck["soa__particle_id"])
    for f in ("particle_id", "lon", "lat", "z", "t_release"):
        assert G.same_bits(got[f"queue_{f}"], ck[f"queue__{f}"]), f"queue {f}"
    assert G.same_bits(got["clock_f8"], ck["clock_f8"]) and G.same_bits(got["clock_i8"], ck["clock_i8"]), "clock, step_next, next_id, capacity"
    assert int(got["clock_i8"][1]) == int(ck["clock_i8"][1]), "next_id"
    assert tuple(r["info"]["loads_at_resume"]) == ()


def test_rd5_the_resume_cold_loads_the_bracket_of_step_next_idx_a_then_idx_b():
    r = cpu_to_gpu()
    assert r["rc"] == 0, r["tail"]
    step_next = int(_members(CK_DAY5)["clock_i8"][0])
    a, b = G.bracket_records(step_next * G.DT, 1, "stop")
    want = [a] if a == b else [a, b]
    assert r["info"]["loads_end"][:len(want)] == want, (r["info"]["loads_end"], want)


def test_rd5_codes_of_every_set_equal_f_c_at_every_matched_time_after_the_resume(record_property):
    r = cpu_to_gpu()
    assert r["rc"] == 0, r["tail"]
    ref, segs = _after_resume_rows()
    got = dict(np.load(r["dir"] / "states.npz", allow_pickle=False))
    assert got["lon"].shape[0] == len(segs) == N_SEG_AFTER
    bad = {}
    for i, seg in enumerate(segs):
        ids = ref["particle_id"][seg]
        assert not G.match_problems(got["particle_id"][i], ids)
        g = G.by_id({k: got[k][i] for k in got}, ids)
        flips = G.code_mismatches(g["kelp_status"], g["failure_reason"], ref["kelp_status"][seg], ref["failure_reason"][seg])
        for name, m in p2lib.subset_masks().items():
            if flips[m].any():
                bad[(name, int(seg * G.SEGMENT_S))] = int(flips[m].sum())
    record_property("n_matched_times", len(segs))
    assert not bad, f"code flips after the resume (subset, time -> count): {dict(list(bad.items())[:5])}"


def test_rd5_main_set_separation_at_day_10_is_within_the_thresholds_and_all_times_are_reported(record_property):
    r = cpu_to_gpu()
    assert r["rc"] == 0, r["tail"]
    ref, segs = _after_resume_rows()
    got = dict(np.load(r["dir"] / "states.npz", allow_pickle=False))
    m = p2lib.subset_masks()["main"]
    final = None
    for i, seg in enumerate(segs):
        ids = ref["particle_id"][seg]
        g = G.by_id({k: got[k][i] for k in got}, ids)
        assert not G.nonfinite_problems(g["lon"], g["lat"], g["z"]), "CR6"
        h, v = p2lib.separation(g["lon"], g["lat"], g["z"], ref["lon"][seg], ref["lat"][seg], ref["z"][seg])
        s = G.stats_hv(h[m], v[m])
        for q in ("h", "v"):
            record_property(f"main.t{int(seg * G.SEGMENT_S)}.{q}", {k: s[q][k] for k in ("median", "p95", "max")})
        for name, mk in p2lib.subset_masks().items():
            if name != "main":
                record_property(f"{name}.t{int(seg * G.SEGMENT_S)}.max_h", float(h[mk].max()))
        if seg == G.N_SEG:
            final = s
    assert final is not None and segs[-1] * G.SEGMENT_S == 864000.0
    assert not G.threshold_problems(final, G.thresholds("cpu_to_gpu_resume")), G.threshold_problems(final, G.thresholds("cpu_to_gpu_resume"))


def test_rd5_reverse_a_gpu_checkpoint_resumed_on_the_cpu_build_runs_and_is_reported(record_property):
    r = gpu_to_cpu()
    assert r["a"]["rc"] == 0, r["a"]["tail"]
    assert r["b"] is not None and r["b"]["rc"] == 0, (r["b"] or {}).get("tail")
    assert r["b"]["info"]["device_env"] is None, "the reverse resume runs on the CPU build"
    ref = G.cref2("traj/w10_10k.npz")
    got = dict(np.load(r["b"]["dir"] / "states.npz", allow_pickle=False))
    assert got["lon"].shape[0] == N_SEG_AFTER
    segs = list(range(G.N_SEG - N_SEG_AFTER + 1, G.N_SEG + 1))
    for i, seg in enumerate(segs):
        g = G.by_id({k: got[k][i] for k in got}, ref["particle_id"][seg])
        h, v = p2lib.separation(g["lon"], g["lat"], g["z"], ref["lon"][seg], ref["lat"][seg], ref["z"][seg])
        flips = G.code_mismatches(g["kelp_status"], g["failure_reason"], ref["kelp_status"][seg], ref["failure_reason"][seg])
        for name, mk in p2lib.subset_masks().items():
            s = p0lib.stats(h[mk]), p0lib.stats(v[mk])
            record_property(f"{name}.t{int(seg * G.SEGMENT_S)}", {"h": {k: s[0][k] for k in ("median", "p95", "max")},
                                                                   "v": {k: s[1][k] for k in ("median", "p95", "max")},
                                                                   "n_code_mismatch": int(flips[mk].sum())})
