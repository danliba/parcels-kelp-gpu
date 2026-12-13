"""Driver tests for bench/case2.py (P5-I3): the kelp build parses, and the worker command lives under the invoking checkout."""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case2  # noqa: E402


def _args(build):
    return argparse.Namespace(build=build, layout="a", n=10, release_file="/x/r.npz", days=1, probe=False, cold_read=False,
                              bc9=True, wall_limit_s=60.0)


def test_loop_seconds_excludes_warmup_setup():
    # probe at 100k: k3 bucket 27.76 s holds the warm-up's setup (26.9 s) and the measured run's (0.86 s); execute is 5.36 s
    loop = case2.loop_seconds(5.36, 27.76, 26.9, {})
    assert abs(loop - (5.36 - 0.86)) < 1e-9 and loop > 0
    assert case2.loop_seconds(5.0, 1.0, 0.0, {"a": 0.5}) == 3.5          # no warm-up: the old formula
    assert case2.loop_seconds(5.0, None, None, {}) == 5.0


def test_kelp_build_parses():
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "kelp", "--layout", "a", "--n", "10",
                        "--release-file", "r.npz", "--out-dir", "o", "--json-dir", "j", "--help"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "kelp" in case2.BUILDS


def test_kelp_command_uses_oracle_launcher_and_no_gpu_lock():
    cmd = case2.worker_command(_args("kelp"), "/o")
    assert str(case2.REPO / "orchestra" / "bin" / "run-oracle") in cmd
    assert cmd.count("gpu") == 0
    assert "--build" in cmd and cmd[cmd.index("--build") + 1] == "kelp"


def test_worker_command_under_invoking_checkout():
    fake = Path("/somewhere/else/checkout")
    for build in ("gpu", "cpu", "kelp"):
        cmd = case2.worker_command(_args(build), "/o", repo=fake)
        paths = [c for c in cmd if c.startswith("/") and c not in ("/x/r.npz", "/o", sys.executable)]
        assert paths and all(p.startswith(str(fake)) for p in paths), paths
    default = case2.worker_command(_args("cpu"), "/o")
    assert str(case2.REPO / "bench" / "case2.py") in default
    assert str(case2.REPO / "orchestra" / "bin" / "run") in default


# ======================================================================================================================== P5X-I1: --split / --profile
import json  # noqa: E402
import types  # noqa: E402

import pytest  # noqa: E402


def _run_args(build="gpu", tmp=None, **kw):
    d = dict(build=build, layout="a", n=10, release_file="/x/r.npz", days=1, probe=False, cold_read=False, bc9=True, wall_limit_s=60.0,
             json_dir=str(tmp / "j") if tmp else "/j", out_dir=str(tmp / "o") if tmp else "/o", jit_cache="default", output_mode=None,
             tag="", gate_1m_json=None, split=False, profile=False, src_repo=None)
    d.update(kw)
    return argparse.Namespace(**d)


class _Clock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t

    def adv(self, dt):
        self.t += dt


def _fake_src(clk, with_compile=True):
    """Fake modules with the names of SPLIT_TARGETS (some missing on purpose), each function advancing the fake clock."""
    run_m = types.SimpleNamespace()
    dev_m = types.SimpleNamespace()
    par_m = types.SimpleNamespace()
    pf_m = types.SimpleNamespace()

    class PW5Tables:
        def __init__(self):
            clk.adv(0.3)
    par_m.PW5Tables = PW5Tables

    class _GpuSet:
        def prepare_step(self, h2d_s=0.0):
            clk.adv(0.1)
            if h2d_s:
                self.h2d(h2d_s)
            clk.adv(0.1 - h2d_s)

        def h2d(self, s):
            clk.adv(s)

        def _record_launch(self, name, n, e0, e1, t0, compiled, t1):
            return None
    if not with_compile:
        del _GpuSet._record_launch
    dev_m._GpuSet = _GpuSet

    class ParticleFile:
        def write(self):
            clk.adv(0.1)
    pf_m.ParticleFile = ParticleFile
    gs = _GpuSet()
    pf = ParticleFile()

    def _setup():
        clk.adv(0.2)
        par_m.PW5Tables()
        clk.adv(0.5)

    def _one_step_gpu(k):
        gs.prepare_step(0.04 if k == 0 else 0.0)
        if k == 0 and with_compile:
            t0 = clk()
            clk.adv(0.25)
            gs._record_launch("k", 1, None, None, t0, True, clk())
            clk.adv(0.05)
        else:
            clk.adv(0.3)

    def _row_slots():
        clk.adv(0.25)
    run_m._setup, run_m._one_step_gpu, run_m._row_slots = _setup, _one_step_gpu, _row_slots
    mods = {"parcels.kelp.run._run": run_m, "parcels.gpu.device._device": dev_m, "parcels.gpu.cuda._parity": par_m,
            "parcels._core.particlefile": pf_m}

    def importer(name):
        if name not in mods:
            raise ImportError(f"No module named {name!r}")
        return mods[name]
    return mods, importer, gs, pf


def _one_call(clk, mods, pf, entry_s=0.5):
    lo = clk()
    clk.adv(entry_s)
    mods["parcels.kelp.run._run"]._setup()
    for k in range(2):
        mods["parcels.kelp.run._run"]._one_step_gpu(k)
    mods["parcels.kelp.run._run"]._row_slots()
    pf.write()
    clk.adv(0.15)
    return lo, clk()


def test_split_accounting_fake_set():
    clk = _Clock()
    mods, importer, _gs, pf = _fake_src(clk)
    rec = case2.install_split(case2.SplitRecorder(clock=clk), importer=importer)
    lo, hi = _one_call(clk, mods, pf)
    rec.add_window(lo, hi, {"day": 1})
    res = rec.finalize()
    row = res["per_call"][0]
    b = {k: v["s"] for k, v in row["buckets"].items()}
    assert abs(row["execute_s"] - 3.0) < 1e-9
    assert abs(b["pw5_tables"] - 0.3) < 1e-9
    assert abs(b["row_slots_rebuild"] - 0.25) < 1e-9
    assert abs(b["field_load_transfer"] - 0.4) < 1e-9          # two prepare_step; the h2d inside the first is counted once, not twice
    assert row["buckets"]["field_load_transfer"]["calls"] == 3  # 2 prepare_step + 1 nested h2d (counted, not timed)
    assert abs(b["compile"] - 0.25) < 1e-9 and row["buckets"]["compile"]["calls"] == 1
    assert abs(b["output"] - 0.1) < 1e-9
    assert abs(b["step_loop"] - 0.35) < 1e-9                   # 1.0 s of loop minus 0.4 field_load minus 0.25 compile
    assert abs(b["call_entry_exit"] - 0.65) < 1e-9
    assert abs(row["detail"]["k3_setup_s"] - 1.0) < 1e-9
    assert abs(row["other_s"] - 0.7) < 1e-9                    # the part of _setup that no bucket names
    assert row["other_s"] >= 0
    assert abs(sum(v for v in b.values()) + row["other_s"] - row["execute_s"]) < 1e-9
    assert row["functions"]["field_load_transfer:_GpuSet.h2d"]["outermost_calls"] == 0     # nested: counted, not timed
    assert res["null_buckets"] == {} or set(res["null_buckets"]) == set()
    assert abs(res["totals"]["accounted_check_s"]) < 1e-9
    assert all(t["installed"] or t["note"] for t in res["method"]["wrapped"])


def test_split_nested_calls_once_and_between_calls():
    clk = _Clock()
    mods, importer, _gs, pf = _fake_src(clk)
    rec = case2.install_split(case2.SplitRecorder(clock=clk), importer=importer)
    mods["parcels.gpu.cuda._parity"].PW5Tables()               # before the first execute: setup
    clk.adv(1.0)
    lo, hi = _one_call(clk, mods, pf)
    rec.add_window(lo, hi, {"day": 1})
    clk.adv(2.0)
    lo2 = clk()
    clk.adv(0.5)
    mods["parcels._core.particlefile"].ParticleFile.write(pf)   # between calls: reported before the next call
    lo2 = clk()
    mods["parcels.kelp.run._run"]._row_slots()
    hi2 = clk()
    rec.add_window(lo2, hi2, {"day": 2})
    res = rec.finalize()
    assert abs(res["setup"]["buckets"]["pw5_tables"]["s"] - 0.3) < 1e-9
    second = res["per_call"][1]
    assert abs(second["outside_execute_before"]["output"]["s"] - 0.1) < 1e-9
    assert abs(second["buckets"]["row_slots_rebuild"]["s"] - 0.25) < 1e-9
    assert abs(second["buckets"]["call_entry_exit"]["s"]) < 1e-9 and second["buckets"]["step_loop"]["calls"] == 0
    for row in res["per_call"]:
        assert row["other_s"] >= 0
        assert abs(sum(v["s"] for v in row["buckets"].values()) + row["other_s"] - row["execute_s"]) < 1e-9


def test_split_missing_function_gives_null_bucket_with_note():
    clk = _Clock()
    mods, importer, _gs, pf = _fake_src(clk, with_compile=False)
    rec = case2.install_split(case2.SplitRecorder(clock=clk), importer=importer)       # installs without error
    miss = [t for t in rec.targets if not t["installed"]]
    assert miss and all(t["note"] for t in miss)
    lo, hi = _one_call(clk, mods, pf)
    rec.add_window(lo, hi)
    res = rec.finalize()
    row = res["per_call"][0]
    assert row["buckets"]["compile"]["s"] is None and "no wrapped function" in row["buckets"]["compile"]["note"]
    assert "compile" in res["null_buckets"] and res["totals"]["buckets"]["compile"]["s"] is None
    assert row["buckets"]["pw5_tables"]["s"] is not None
    assert abs(sum(v["s"] for v in row["buckets"].values() if v["s"] is not None) + row["other_s"] - row["execute_s"]) < 1e-9
    json.dumps(res)                                                          # serialisable
    bare = case2.install_split(case2.SplitRecorder(clock=clk), importer=lambda name: (_ for _ in ()).throw(ImportError(name)))
    bare.add_window(0.0, 1.0)
    out = bare.finalize()                                                     # no src function at all: every bucket null, other = execute
    assert set(out["null_buckets"]) == set(case2.SPLIT_BUCKETS)
    assert out["per_call"][0]["other_s"] == 1.0


def test_split_wrapper_restore_and_reader_thread_is_background():
    import threading
    clk = _Clock()
    mods, importer, gs, pf = _fake_src(clk)
    orig = mods["parcels.kelp.run._run"]._row_slots
    rec = case2.install_split(case2.SplitRecorder(clock=clk), importer=importer)
    assert mods["parcels.kelp.run._run"]._row_slots is not orig
    th = threading.Thread(target=mods["parcels.kelp.run._run"]._row_slots)
    th.start()
    th.join()
    assert rec.events == [] and len(rec.background) == 1                 # a call from another thread is never a bucket
    rec.restore()
    assert mods["parcels.kelp.run._run"]._row_slots is orig


def test_flags_off_no_wrapper_no_key(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("install_split called with --split off")
    monkeypatch.setattr(case2, "install_split", boom)
    assert case2.make_split_recorder(_run_args()) is None
    assert case2.make_split_recorder(argparse.Namespace()) is None           # an old Namespace without the attribute
    assert case2.make_profiler(_run_args()) is None
    cmd = case2.worker_command(_run_args(), "/o")
    assert "--split" not in cmd and "--profile" not in cmd
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    rel = tmp_path / "r.npz"
    import numpy as np
    np.savez(rel, lon=np.zeros(1))
    import bench

    class P:
        def __init__(self, cmd, **kw):
            (out_dir / "worker.json").write_text(json.dumps({"execute_s": 1.0}))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    monkeypatch.setattr(bench, "env_block", lambda c: {"fork_commit": "x"})
    monkeypatch.setattr(case2, "nvidia_smi_state", lambda: None)
    a = _run_args(tmp=tmp_path, release_file=str(rel), out_dir=str(out_dir))
    assert case2.run(a) == 0
    d = json.load(open(jdir / "case2_gpu_a_10.json"))
    for k in ("split", "profile", "fork_commit", "fork_dirty", "src_checkout", "split_requested"):
        assert k not in d, k
    assert "bench_commit" in d and "bench_dirty" in d
    a2 = argparse.Namespace(**{k: v for k, v in vars(a).items() if k not in ("split", "profile", "src_repo")})   # a pre-P5X-I1 Namespace
    assert case2.run(a2) == 0


@pytest.mark.parametrize("build", ["cpu", "kelp", "wyatt", "stock"])
@pytest.mark.parametrize("flag", ["split", "profile"])
def test_split_profile_refused_for_non_gpu_builds(tmp_path, build, flag):
    a = _run_args(build=build, tmp=tmp_path, **{flag: True})
    assert case2.run(a) == 2


def test_split_with_profile_refused(tmp_path):
    assert case2.run(_run_args(tmp=tmp_path, split=True, profile=True)) == 2


def test_cli_exit_code_2_for_cpu_split(tmp_path):
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "cpu", "--layout", "a", "--n", "10", "--release-file", "r.npz",
                        "--out-dir", str(tmp_path / "o"), "--json-dir", str(tmp_path / "j"), "--split"], capture_output=True, text=True)
    assert r.returncode == 2, r.stdout + r.stderr


def test_two_checkout_command_and_commits(tmp_path, monkeypatch):
    src = tmp_path / "src_checkout"
    (src / "orchestra" / "bin").mkdir(parents=True)
    a = _run_args(tmp=tmp_path, split=True, src_repo=str(src))
    assert case2.src_checkout(a) == src.resolve()
    cmd = case2.worker_command(a, "/o", src_repo=case2.src_checkout(a))
    assert str(src.resolve() / "orchestra" / "bin" / "run") in cmd                      # src from the other checkout
    assert str(case2.REPO / "bench" / "case2.py") in cmd                                # driver from this one
    assert cmd[cmd.index("--split")] == "--split"
    # implicit: the checkout orchestra/bin/run was invoked from, only with a flag on
    monkeypatch.setenv("ORCHESTRA_WORKTREE", str(src))
    assert case2.src_checkout(_run_args(split=True)) == src.resolve()
    assert case2.src_checkout(_run_args()) == case2.REPO
    monkeypatch.delenv("ORCHESTRA_WORKTREE")
    assert case2.src_checkout(_run_args(split=True)) == case2.REPO
    # the JSON records both commits
    import numpy as np
    import bench
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    rel = tmp_path / "r.npz"
    np.savez(rel, lon=np.zeros(1))
    seen = {}

    class P:
        def __init__(self, cmd, **kw):
            seen["cwd"], seen["env"] = kw.get("cwd"), kw.get("env")
            (out_dir / "worker.json").write_text(json.dumps({"execute_s": 1.0, "split": {"per_call": [], "marker": 1}}))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    monkeypatch.setattr(bench, "env_block", lambda c: {"fork_commit": "driver"})
    monkeypatch.setattr(case2, "nvidia_smi_state", lambda: None)
    calls = []

    def fake_sh(cmd, **kw):
        calls.append((cmd, kw.get("cwd")))
        return "SRC_SHA" if kw.get("cwd") == src.resolve() else "BENCH_SHA"
    monkeypatch.setattr(case2, "sh", fake_sh)
    a = _run_args(tmp=tmp_path, release_file=str(rel), out_dir=str(out_dir), split=True, src_repo=str(src))
    assert case2.run(a) == 0
    d = json.load(open(jdir / "case2_gpu_a_10.json"))
    assert d["fork_commit"] == "SRC_SHA" and d["bench_commit"] == "BENCH_SHA" and "bench_dirty" in d and "fork_dirty" in d
    assert d["environment"]["fork_commit"] == "SRC_SHA" and d["split"]["marker"] == 1
    assert seen["cwd"] == src.resolve()                                                 # orchestra/bin/run resolves its checkout from the cwd
    assert seen["env"]["NUMBA_CACHE_DIR"] == str(src.resolve() / ".numba_cache")


def test_launch_detail_sums():
    rows = [("step", 0, 10, 0.5, 0.6, False), ("step", 1, 10, 0.25, 0.3, False), ("step", 0, 10, 9.0, 9.0, True),
            ("_w_record_kernel", 0, 1, 0.125, 0.1, False), ("_soa_gather_kernel", 0, 1, 0.0625, 0.1, False)]
    d = case2.launch_detail(rows, {"step:sig": 1.5, "old:sig": 2.0}, {"old:sig"}, "step")
    assert d["step_kernel_event_s"] == 0.75 and d["copy_stream_event_s"] == 0.125 and d["soa_transfer_event_s"] == 0.0625
    assert d["compiled_launches"] == 1 and d["jit_s_new"] == {"step:sig": 1.5}


def test_profile_reuses_soak_categories():
    import soak
    assert case2.make_profiler(_run_args(profile=True)) is not None
    assert callable(soak.finish_profile) and callable(soak.categorize_profile)
    assert soak.PROFILE_INTERVAL_S > 0
