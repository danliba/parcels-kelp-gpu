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


# ======================================================================================================================== P5X-I2: --setup-split / --load-log
import collections  # noqa: E402
import os  # noqa: E402


def _sa(**kw):
    kw.setdefault("setup_split", True)
    kw.setdefault("load_log", False)
    return _run_args(**kw)


class _FakeDisp:
    """A dispatcher with numba's `stats` shape; its compile() takes the fake clock's time and bumps the hit / miss Counter."""
    def __init__(self, name, clk, outcome="miss", dur=0.0, nested=None):
        self.py_func = types.SimpleNamespace(__module__="fake", __qualname__=name)
        self._h, self._m = collections.Counter(), collections.Counter()
        self.clk, self.outcome, self.dur, self.nested = clk, outcome, dur, nested

    @property
    def stats(self):
        return types.SimpleNamespace(cache_hits=self._h, cache_misses=self._m)

    def compile(self, sig):
        (self._m if self.outcome == "miss" else self._h)[sig] += 1
        if self.nested is not None:
            self.clk.adv(self.dur / 3)
            self.nested.compile(sig)
            self.clk.adv(self.dur - self.dur / 3 - self.nested.dur)
        else:
            self.clk.adv(self.dur)


def _fake_setup(clk, gpu=True, field_missing=False):
    """Fake modules + a SetupRecorder installed on them. Returns (rec, mods, disps)."""
    cls = type("Dispatcher", (_FakeDisp,), {})          # the class whose compile() is wrapped (a subclass: the patch never leaks)
    made = []
    rt = type("_Runtime", (), {"_get_or_create_context_uncached": lambda self: None if made else (made.append(1), clk.adv(2.0))})   # only the first creates
    run_m = types.SimpleNamespace(_field_a=lambda: clk.adv(0.25), _step=lambda: None)
    mods = {"fake.disp": types.SimpleNamespace(Dispatcher=cls), "fake.dev": types.SimpleNamespace(_Runtime=rt), "fake.run": run_m}
    rec = case2.SetupRecorder(clock=clk)
    case2.install_numba(rec, gpu, importer=mods.__getitem__, compile_targets=(("fake.disp", "Dispatcher", "compile", "cpu"),),
                        context_targets=(("fake.dev", "_Runtime", "_get_or_create_context_uncached"),) if gpu else None, event_modules=())
    tg = (("fake.run", "_field_a", "field_setup", "interval"), ("fake.run", "_step", "first_step", "step"))
    if field_missing:
        tg = (("fake.run", "_gone", "field_setup", "interval"),) + tg[1:]
    case2.install_setup_targets(rec, tg, importer=mods.__getitem__)
    return rec, mods, cls


def _timeline(clk, rec, mods, cls):
    a_in = cls("B_inner", clk, "hit", 0.5)
    a = cls("A_outer", clk, "miss", 1.5, nested=a_in)
    c = cls("C_top", clk, "hit", 0.25)
    run_m = mods["fake.run"]
    ctx_inst = mods["fake.dev"]._Runtime()
    clk.adv(1.0)                                        # other
    f1_start = clk()

    def f1():
        clk.adv(0.25)
        run_m._field_a()                                # nested field call: counted once, not timed again (outermost wins)
        a.compile("sigA")                               # a compile with a nested compile inside a field call
        ctx_inst._get_or_create_context_uncached()      # the context creation inside a field call
        ctx_inst._get_or_create_context_uncached()      # a second call: counted only
        clk.adv(0.25)
    rec.call(f1, "field_setup", "f1", "interval", (), {})
    assert clk() - f1_start == pytest.approx(0.25 + 0.25 + 1.5 + 2.0 + 0.25)         # 4.25
    clk.adv(0.5)
    c.compile("sigC")
    clk.adv(0.75)
    run_m._step()                                       # the first step ends the window
    clk.adv(10.0)
    c.compile("after")                                  # after the window: not in the buckets
    return a, a_in, c


def test_setup_accounting_nested_once_and_sum_is_total():
    clk = _Clock(100.0)
    rec, mods, cls = _fake_setup(clk)
    _timeline(clk, rec, mods, cls)
    r = rec.finalize()
    b = r["buckets"]
    assert r["total_s"] == pytest.approx(6.75) and r["window"]["end_found"]
    assert b["numba_compile"]["s"] == pytest.approx(1.5 + 0.25)             # A (B nested inside, counted once) + C
    assert b["cuda_context"]["s"] == pytest.approx(2.0) and b["cuda_context"]["context_calls_seen"] == 2
    assert b["field_setup"]["s"] == pytest.approx(4.25 - 1.5 - 2.0)         # f1 outermost 4.25 s minus the compile and the context in it
    assert b["field_setup"]["field_setup_outermost_incl_s"] == pytest.approx(4.25)
    assert b["other"]["s"] == pytest.approx(2.25) and b["other"]["s"] >= 0.0
    assert sum(v["s"] for v in b.values()) == pytest.approx(r["total_s"], abs=1e-9)
    assert abs(r["accounted_check_s"]) < 1e-9


def test_setup_dispatcher_table_hits_misses_and_cross_check():
    clk = _Clock(0.0)
    rec, mods, cls = _fake_setup(clk)
    _timeline(clk, rec, mods, cls)
    r = rec.finalize()
    tb = {d["name"]: d for d in r["dispatchers"]}
    assert set(tb) == {"fake.A_outer", "fake.B_inner", "fake.C_top"}        # the call after the window is not in the window table
    assert (tb["fake.A_outer"]["cache_misses"], tb["fake.A_outer"]["cache_hits"]) == (1, 0)
    assert (tb["fake.B_inner"]["cache_misses"], tb["fake.B_inner"]["cache_hits"]) == (0, 1)
    assert tb["fake.A_outer"]["incl_s"] == pytest.approx(1.5) and tb["fake.A_outer"]["self_s"] == pytest.approx(1.0)   # B's 0.5 s is B's own
    assert tb["fake.A_outer"]["miss_compile_self_s"] == pytest.approx(1.0) and tb["fake.B_inner"]["hit_load_self_s"] == pytest.approx(0.5)
    assert r["buckets"]["numba_compile"]["cache_hits"] == 2 and r["buckets"]["numba_compile"]["cache_misses"] == 1
    assert r["whole_run"]["by_kind"]["cpu"]["cache_hits"] == 3                          # C again after the window
    assert all(c["agree"] for c in r["stats_cross_check"]) and len(r["stats_cross_check"]) == 3


def test_setup_window_without_step_ends_at_finalize():
    clk = _Clock(5.0)
    rec, mods, cls = _fake_setup(clk)
    clk.adv(3.0)
    r = rec.finalize()
    assert not r["window"]["end_found"] and r["total_s"] == pytest.approx(3.0) and r["buckets"]["other"]["s"] == pytest.approx(3.0)


def test_setup_missing_function_null_bucket_with_note():
    clk = _Clock(0.0)
    rec, mods, cls = _fake_setup(clk, field_missing=True)
    clk.adv(2.0)
    rec.mark("m")
    r = rec.finalize()
    fs = r["buckets"]["field_setup"]
    assert fs["s"] is None and "missing in this src" in fs["note"] and "fake.run._gone" in fs["note"]
    assert r["buckets"]["other"]["s"] == pytest.approx(2.0)
    assert sum(v["s"] for v in r["buckets"].values() if v["s"] is not None) == pytest.approx(r["total_s"], abs=1e-9)
    assert [t for t in r["method"]["wrapped"] if t["target"] == "fake.run._gone"][0]["installed"] is False
    rec.restore()


def test_setup_missing_numba_class_and_cpu_build_context_null():
    clk = _Clock(0.0)
    rec = case2.SetupRecorder(clock=clk)
    case2.install_numba(rec, False, importer=lambda n: types.SimpleNamespace(), compile_targets=(("x.y", "Nope", "compile", "cpu"),), event_modules=())
    clk.adv(1.0)
    b = rec.finalize()["buckets"]
    assert b["numba_compile"]["s"] is None and "missing" in b["numba_compile"]["note"]
    assert b["cuda_context"]["s"] is None and "cpu build" in b["cuda_context"]["note"]
    assert b["other"]["s"] == pytest.approx(1.0)


def test_setup_restore_and_reader_thread_is_background():
    import threading
    clk = _Clock(0.0)
    rec, mods, cls = _fake_setup(clk)
    orig = cls.compile
    assert getattr(orig, "__wrapped__", None) is not None
    t = threading.Thread(target=lambda: mods["fake.run"]._field_a())
    t.start()
    t.join()
    assert rec.events == [] and rec.background and rec.background[0][0] == "_field_a"
    rec.restore()
    assert not hasattr(cls.compile, "__wrapped__") and not hasattr(mods["fake.run"]._field_a, "__wrapped__")


def test_setup_span_counts_driver_code_outermost_only():
    clk = _Clock(0.0)
    rec = case2.SetupRecorder(clock=clk)
    rec.targets.append({"target": "driver", "bucket": "field_setup", "kind": "span", "installed": True, "note": None})
    with rec.span("field_setup", "outer"):
        clk.adv(1.0)
        with rec.span("field_setup", "inner"):
            clk.adv(1.0)
    clk.adv(1.0)
    r = rec.finalize()
    assert r["buckets"]["field_setup"]["s"] == pytest.approx(2.0) and r["buckets"]["field_setup"]["calls"] == 2
    assert r["buckets"]["other"]["s"] == pytest.approx(1.0)


def test_numba_event_listener_record():
    clk = _Clock(0.0)
    rec = case2.SetupRecorder(clock=clk)
    rec.ev_start("cpu", "outer")
    clk.adv(1.0)
    rec.ev_start("cpu", "inner")
    clk.adv(1.0)
    rec.ev_end("cpu")
    rec.ev_end("cpu")
    clk.adv(1.0)
    ev = rec.finalize()["numba_events"]["cpu"]
    assert ev["n_events"] == 2 and ev["outermost_wall_s"] == pytest.approx(2.0)


def test_real_numba_cpu_dispatcher_hits_and_misses(tmp_path, monkeypatch):
    numba = pytest.importorskip("numba")
    import numba.core.config
    import numba.core.dispatcher
    orig_compile = numba.core.dispatcher.Dispatcher.compile
    monkeypatch.setattr(numba.core.config, "CACHE_DIR", str(tmp_path / "nc"))
    src = tmp_path / "njmod.py"
    src.write_text("import numba\n\n@numba.njit(cache=True)\ndef f(x):\n    return x * 2 + 1\n")

    def load(name):
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, src)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    rec = case2.SetupRecorder()
    case2.install_numba(rec, False)
    try:
        assert load("njmod_a").f(3) == 7                      # first process-like load: a miss, compiled, cache written
        assert load("njmod_b").f(3) == 7                      # a second dispatcher of the same source: a cache hit
    finally:
        rec.restore()
    r = rec.finalize()
    cpu = r["buckets"]["numba_compile"]["by_kind"]["cpu"]
    assert cpu["cache_misses"] == 1 and cpu["cache_hits"] == 1
    assert r["numba_events"]["cpu"]["n_events"] >= 1                                    # numba:compile fired for the miss
    assert all(c["agree"] for c in r["stats_cross_check"])
    assert numba.core.dispatcher.Dispatcher.compile is orig_compile                     # restored


def test_cache_snapshot_diff(tmp_path):
    d = tmp_path / "cache"
    (d / "sub").mkdir(parents=True)
    for n in ("a.nbi", "a.nbc", "b.nbi", "c.nbc", "sub/d.nbi", "ignored.txt"):
        (d / n).write_bytes(b"x" * 10)
    before = case2.snapshot_cache([str(d)])
    assert len(before) == 5 and not any(p.endswith(".txt") for p in before)
    st = os.stat(d / "a.nbi")
    (d / "a.nbi").write_bytes(b"y" * 20)                                    # rewritten (size differs)
    (d / "b.nbi").write_bytes(b"x" * 10)
    os.utime(d / "b.nbi", ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))   # rewritten (same size, mtime differs)
    (d / "new.nbc").write_bytes(b"z")                                       # created
    (d / "sub" / "e.nbi").write_bytes(b"z")                                 # created
    os.remove(d / "c.nbc")                                                  # deleted
    diff = case2.diff_snapshots(before, case2.snapshot_cache([str(d)]))
    assert (diff["created"], diff["rewritten"], diff["unchanged"], diff["deleted"]) == (2, 2, 2, 1)
    assert diff["by_suffix"]["created"] == {".nbc": 1, ".nbi": 1} and diff["by_suffix"]["rewritten"] == {".nbi": 2}
    assert diff["rewritten_paths"] == sorted(str(d / n) for n in ("a.nbi", "b.nbi")) and diff["n_before"] == 5 and diff["n_after"] == 6
    assert case2.snapshot_cache([str(tmp_path / "nope")]) == {}


def test_cache_dir_info(tmp_path):
    d = tmp_path / "nc"
    assert case2.cache_dir_info({"NUMBA_CACHE_DIR": str(d)})["exists"] is False
    d.mkdir()
    i = case2.cache_dir_info({"NUMBA_CACHE_DIR": str(d)})
    assert i["exists"] is True and i["writable"] is True and i["snapshot_roots"] == [str(d)]
    j = case2.cache_dir_info({}, str(tmp_path))
    assert j["NUMBA_CACHE_DIR"] is None and j["default_locator"] and j["snapshot_roots"] == [str(tmp_path)]


class _FakeReader:
    """A scripted /proc: `frames` is a list of (busy, total, {pid: (ppid, name, ticks)}, loadavg, mem_kb)."""
    def __init__(self, frames):
        self.frames, self.i = frames, -1

    def _f(self):
        return self.frames[self.i]

    def cpu(self):
        self.i += 1
        return self._f()[0], self._f()[1]

    def procs(self):
        return self._f()[2]

    def loadavg(self):
        return self._f()[3]

    def mem_available_kb(self):
        return self._f()[4]


def test_load_sampler_excludes_own_tree_and_summary():
    P = lambda s, w, c, st, ot: {10: (1, "driver", s), 11: (10, "worker", w), 12: (11, "child", c), 20: (1, "stress", st), 21: (1, "other2", ot)}   # noqa: E731
    frames = [
        (0, 0, P(0, 0, 0, 0, 0), [0.1, 0.1, 0.1], 9000),
        # 1 s later, 4 cores (total +400 ticks): tree 10+90+50 = 150, stress 120, other2 30, kernel 5 not in any process -> other = 155
        (305, 400, P(10, 90, 50, 120, 30), [1.0, 0.5, 0.2], 8000),
        (365, 800, P(10, 90, 50, 180, 30), [1.5, 0.6, 0.2], 7000),                       # stress +60: other 60, tree 0
        (375, 1200, P(10, 90, 50, 180, 40), [2.0, 0.7, 0.2], 7500),                       # other2 +10: other 10
    ]
    t = _Clock(1000.0)
    s = case2.LoadSampler(reader=_FakeReader(frames), root_pid=10, clk_tck=100, clock=t)
    assert s.sample() is None                                                           # the baseline
    out = []
    for _ in range(3):
        t.adv(1.0)
        out.append(s.sample())
    assert out[0]["tree_cores_pct"] == pytest.approx(150.0) and out[0]["other_cores_pct"] == pytest.approx(155.0)
    assert out[0]["total_busy_pct"] == pytest.approx(305 / 400 * 100)
    assert [x["name"] for x in out[0]["top"]] == ["stress", "other2"] and out[0]["top"][0]["cores_pct"] == pytest.approx(120.0)
    assert all(x["pid"] not in (10, 11, 12) for o in out for x in o["top"])             # the driver, worker and child are never offenders
    assert out[1]["other_cores_pct"] == pytest.approx(60.0) and out[2]["other_cores_pct"] == pytest.approx(10.0)
    s.t_begin, s.t_end, s.cpu_s = 1000.0, 1003.0, 0.012
    sm = s.summary()
    assert sm["n_samples"] == 3 and sm["other_cores_pct_mean"] == pytest.approx((155 + 60 + 10) / 3) and sm["other_cores_pct_max"] == pytest.approx(155.0)
    assert sm["time_above_50pct_of_one_core_s"] == pytest.approx(2.0)
    assert sm["top_offenders_by_cpu_s"][0] == {"pid": 20, "name": "stress", "cpu_s": pytest.approx(1.8)}
    assert sm["loadavg_1m_max"] == 2.0 and sm["mem_available_kb_min"] == 7000
    assert sm["sampler_cost_pct_of_one_core"] == pytest.approx(0.4)


def test_load_sampler_tree_is_sticky_and_new_children_join():
    f0 = {10: (1, "driver", 0), 20: (1, "x", 0)}
    f1 = {10: (1, "driver", 10), 30: (10, "late_child", 100), 20: (1, "x", 0)}          # a child born between the samples, 100 ticks
    f2 = {10: (1, "driver", 10), 20: (1, "x", 0), 31: (30, "gc", 50)}                    # 30 exited; its child 31 is orphaned to ppid 30 (still in the set)
    frames = [(0, 0, f0, [0, 0, 0], 1), (110, 400, f1, [0, 0, 0], 1), (160, 800, f2, [0, 0, 0], 1)]
    t = _Clock(0.0)
    s = case2.LoadSampler(reader=_FakeReader(frames), root_pid=10, clk_tck=100, clock=t)
    s.sample()
    t.adv(1.0)
    a = s.sample()
    t.adv(1.0)
    b = s.sample()
    assert a["tree_cores_pct"] == pytest.approx(110.0) and a["other_cores_pct"] == pytest.approx(0.0)
    assert b["other_cores_pct"] == pytest.approx(0.0) and 31 in s.tree


def test_proc_reader_on_a_fake_proc_root(tmp_path):
    (tmp_path / "stat").write_text("cpu  100 0 50 800 20 5 5 0 0 0\ncpu0 1 2 3\n")
    (tmp_path / "loadavg").write_text("0.50 0.25 0.10 1/200 999\n")
    (tmp_path / "meminfo").write_text("MemTotal:  1000 kB\nMemAvailable:    4242 kB\n")
    (tmp_path / "10").mkdir()
    (tmp_path / "10" / "stat").write_text("10 (my (odd) proc) S 1 10 10 0 -1 4194304 1 0 0 0 5 7 0 0 20 0 1 0 1\n")
    (tmp_path / "self").mkdir()
    r = case2.ProcReader(str(tmp_path))
    assert r.cpu() == (100 + 50 + 5 + 5, 100 + 50 + 800 + 20 + 5 + 5)               # busy = total - idle - iowait
    assert r.procs() == {10: (1, "my (odd) proc", 12)}
    assert r.loadavg() == [0.5, 0.25, 0.1] and r.mem_available_kb() == 4242


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="needs /proc")
def test_real_load_sampler_runs_and_writes_jsonl(tmp_path):
    p = tmp_path / "load.jsonl"
    s = case2.LoadSampler(root_pid=os.getpid(), interval=0.05, path=str(p)).start()
    import time as _t
    _t.sleep(0.5)
    sm = s.stop()
    assert sm["n_samples"] >= 3 and os.getpid() in s.tree
    rows = [json.loads(x) for x in p.read_text().splitlines()]
    assert len(rows) == sm["n_samples"] and {"other_cores_pct", "top", "loadavg", "mem_available_kb", "total_busy_pct"} <= set(rows[0])
    assert sm["sampler_cost_pct_of_one_core"] is not None and sm["sampler_cost_pct_of_one_core"] < 80.0   # a 20 Hz test run; 1 Hz is reported by the run


def test_setup_load_flags_off_nothing_installed(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("installed with the flags off")
    for name in ("install_numba", "install_setup_targets", "snapshot_cache"):
        monkeypatch.setattr(case2, name, boom)
    monkeypatch.setattr(case2, "LoadSampler", boom)
    assert case2.make_setup_recorder(_run_args()) is None and case2.make_setup_recorder(argparse.Namespace()) is None
    assert case2.make_load_sampler(_run_args(), tmp_path) is None and case2.make_load_sampler(argparse.Namespace(), tmp_path) is None
    cmd = case2.worker_command(_run_args(), "/o")
    assert "--setup-split" not in cmd and "--load-log" not in cmd
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    rel = tmp_path / "r.npz"
    import numpy as np
    import bench
    np.savez(rel, lon=np.zeros(1))

    class P:
        def __init__(self, cmd, **kw):
            (out_dir / "worker.json").write_text(json.dumps({"execute_s": 1.0}))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    monkeypatch.setattr(bench, "env_block", lambda c: {"fork_commit": "x"})
    monkeypatch.setattr(case2, "nvidia_smi_state", lambda: None)
    a = _run_args(tmp=tmp_path, release_file=str(rel), out_dir=str(out_dir), setup_split=False, load_log=False)
    assert case2.run(a) == 0
    d = json.load(open(jdir / "case2_gpu_a_10.json"))
    for k in ("setup_split", "load", "setup_split_requested", "load_log_requested", "fork_commit", "src_checkout"):
        assert k not in d, k
    assert not (out_dir / "load.jsonl").exists()
    a2 = argparse.Namespace(**{k: v for k, v in vars(a).items() if k not in ("setup_split", "load_log")})    # a pre-P5X-I2 Namespace
    assert case2.run(a2) == 0


@pytest.mark.parametrize("build", ["kelp", "wyatt", "stock"])
def test_setup_split_refused_for_other_builds(tmp_path, build):
    assert case2.run(_sa(build=build, tmp=tmp_path)) == 2


def test_setup_split_with_profile_refused(tmp_path):
    assert case2.run(_sa(tmp=tmp_path, profile=True)) == 2


def test_cli_exit_code_2_for_kelp_setup_split(tmp_path):
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "kelp", "--layout", "a", "--n", "10", "--release-file", "r.npz",
                        "--out-dir", str(tmp_path / "o"), "--json-dir", str(tmp_path / "j"), "--setup-split"], capture_output=True, text=True)
    assert r.returncode == 2, r.stdout + r.stderr


@pytest.mark.parametrize("build", ["gpu", "cpu"])
def test_setup_split_and_load_log_two_checkout_run(tmp_path, monkeypatch, build):
    src = tmp_path / "src_checkout"
    (src / "orchestra" / "bin").mkdir(parents=True)
    a = _sa(build=build, tmp=tmp_path, src_repo=str(src), load_log=True)
    cmd = case2.worker_command(a, "/o", src_repo=case2.src_checkout(a))
    assert "--setup-split" in cmd and "--load-log" not in cmd                            # the sampler is the driver's
    assert str(src.resolve() / "orchestra" / "bin" / "run") in cmd
    monkeypatch.setenv("ORCHESTRA_WORKTREE", str(src))
    assert case2.src_checkout(_sa(build=build)) == src.resolve()
    monkeypatch.delenv("ORCHESTRA_WORKTREE")
    import numpy as np
    import bench
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    rel = tmp_path / "r.npz"
    np.savez(rel, lon=np.zeros(1))

    class P:
        def __init__(self, cmd, **kw):
            (out_dir / "worker.json").write_text(json.dumps({"execute_s": 1.0, "setup_split": {"total_s": 4.0, "marker": 1}}))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    monkeypatch.setattr(bench, "env_block", lambda c: {"fork_commit": "driver"})
    monkeypatch.setattr(case2, "nvidia_smi_state", lambda: None)
    monkeypatch.setattr(case2, "sh", lambda cmd, **kw: "SRC_SHA" if kw.get("cwd") == src.resolve() else "BENCH_SHA")
    a = _sa(build=build, tmp=tmp_path, release_file=str(rel), out_dir=str(out_dir), src_repo=str(src), load_log=True)
    assert case2.run(a) == 0
    d = json.load(open(jdir / f"case2_{build}_a_10.json"))
    assert d["setup_split"]["marker"] == 1 and d["setup_split_requested"] and d["load_log_requested"]
    assert d["fork_commit"] == "SRC_SHA" and d["bench_commit"] == "BENCH_SHA" and d["src_checkout"] == str(src.resolve())
    assert "n_samples" in d["load"] and d["load"]["samples_file"] == str(out_dir / "load.jsonl") and (out_dir / "load.jsonl").exists()
    assert "split" not in d


def test_load_log_works_for_any_build(tmp_path, monkeypatch):
    import numpy as np
    import bench
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    rel = tmp_path / "r.npz"
    np.savez(rel, lon=np.zeros(1))

    class P:
        def __init__(self, cmd, **kw):
            assert "--load-log" not in cmd and "--setup-split" not in cmd
            (out_dir / "worker.json").write_text(json.dumps({"execute_s": 1.0}))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    monkeypatch.setattr(bench, "env_block", lambda c: {"fork_commit": "x"})
    a = _run_args(build="kelp", tmp=tmp_path, release_file=str(rel), out_dir=str(out_dir), load_log=True)
    assert case2.run(a) == 0
    d = json.load(open(jdir / "case2_kelp_a_10.json"))
    assert "load" in d and "setup_split" not in d
