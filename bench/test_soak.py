"""Tests of bench/soak.py (P5-I3): no GPU, no parcels import. The SK4 soak reading on planted 101-day lists (v1.73 SK8 (A)-(G), D-191), SK5 / SK6 helpers,
the segment plan, SK9, argument handling, the command line and the JSON shape of `analyze`."""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import soak  # noqa: E402

MB = 10 ** 6


def _flat(base=4_000_000_000, n=101):
    return [base] * n


def test_denominator_is_31098_and_baseline_is_the_middle_of_three():
    r = soak.rss_soak_reading(_flat())
    assert r["slope_denominator"] == 31098.0
    assert r["evaluable"] and not r["flag"] and r["missing_days"] == []
    v = _flat()
    v[29], v[30], v[31] = 5, 9, 7
    assert soak.rss_soak_reading(v)["B"] == 7


def test_ramp_to_day_29_passes():
    v = [3_000_000_000 + int(2_000_000_000 * min(d, 29) / 29) for d in range(101)]
    r = soak.rss_soak_reading(v)
    assert r["B"] == v[30] and not r["max_flag"] and not r["slope_flag"] and not r["flag"]


def test_step_of_58_2_mb_from_days_30_61_92_flags_both():
    v = _flat()
    for start in (30, 61, 92):
        for d in range(start, 101):
            v[d] += 58_200_000
    r = soak.rss_soak_reading(v)
    assert r["B"] == v[30]
    assert r["max_part_bytes"] == 116_400_000 and r["max_flag"]
    assert 126 * MB < r["fitted_rise_bytes"] < 128 * MB and r["slope_flag"]


def test_116_4_mb_step_at_day_61_fails_the_max_part():
    v = _flat()
    for d in range(61, 101):
        v[d] += 116_400_000
    r = soak.rss_soak_reading(v)
    assert r["max_part_bytes"] == 116_400_000 and r["max_part_day"] == 61 and r["max_flag"] and r["flag"]


def test_linear_rise_from_day_29():
    base = 4_000_000_000
    r = soak.rss_soak_reading([base + int(2_000_000 * max(d - 29, 0)) for d in range(101)])
    assert abs(r["s_bytes_per_day"] - 2e6) < 1e-6 and abs(r["fitted_rise_bytes"] - 142e6) < 1.0 and r["slope_flag"]
    assert r["max_part_bytes"] == 140_000_000 and r["max_flag"]
    r15 = soak.rss_soak_reading([base + int(1_500_000 * max(d - 29, 0)) for d in range(101)])     # SK8's planted 1.5 MB/day: 105 MB, 106.5 MB
    assert r15["max_part_bytes"] == 105_000_000 and abs(r15["fitted_rise_bytes"] - 106.5e6) < 1.0 and r15["max_flag"] and r15["slope_flag"]
    r13 = soak.rss_soak_reading([base + int(1_300_000 * max(d - 29, 0)) for d in range(101)])     # 1.3 MB/day: 91 MB, 92.3 MB, no flag
    assert r13["max_part_bytes"] == 91_000_000 and abs(r13["fitted_rise_bytes"] - 92.3e6) < 1.0 and not r13["flag"]


def test_one_day_peak_is_one_sided_in_the_slope_part():
    v = _flat()
    v[50] += 101 * MB
    r = soak.rss_soak_reading(v)
    assert r["max_flag"] and r["max_part_day"] == 50 and not r["slope_flag"]


def test_missing_day_is_flagged_by_name():
    v = _flat()
    v[50] = None
    r = soak.rss_soak_reading(v)
    assert r["missing_days"] == [50] and r["missing_flag"] and r["flag"] and r["max_part_bytes"] is None


def test_short_run_is_not_evaluable():
    r = soak.rss_soak_reading(_flat(n=11))
    assert not r["evaluable"] and r["flag"] is None


def test_segments():
    e = soak.segment_ends(100)
    assert e[0] == 1200.0 and e[-1] == 8_640_000.0 and len(e) == 1 + 100 + 4
    for s in soak.SPLITS_S:
        assert s in e
    assert soak.SPLITS_S == (30.5 * 86400, 32.5 * 86400, 61.5 * 86400, 63.5 * 86400)
    e34 = soak.segment_ends(34)
    assert 2_808_000.0 in e34 and 5_313_600.0 not in e34 and e34[-1] == 34 * 86400.0
    assert soak.day_of(1200.0) == 0 and soak.is_day_boundary(1200.0) and not soak.is_day_boundary(2_635_200.0)
    assert soak.segment_ends(2) == [1200.0, 86400.0, 172800.0]


def test_sk6_pairs_by_days():
    assert soak.sk6_pairs_run(32) == [] and soak.sk6_pairs_run(33) == [soak.SK6_PAIRS[0]]
    assert len(soak.sk6_pairs_run(34)) == 1 and len(soak.sk6_pairs_run(64)) == 2
    assert soak.SK6_PAIRS[0]["dump_s"] - soak.SK6_PAIRS[0]["ckpt_s"] == soak.RESUME_RUNTIME_S


def test_live_expected_matches_sk8_b():
    assert soak.live_expected(1, 100, 66000, 2_505_600.0) == 132_000
    assert soak.live_expected(29, 100, 66000, 2_505_600.0) == 1_980_000 == soak.live_expected(99, 100, 66000, 2_505_600.0)
    assert soak.live_expected(100, 100, 66000, 2_505_600.0) == 0


def _facts(deleted_seg, ss, pid, m=1, next_id=10):
    return soak.slot_facts(np.array(ss), np.array(pid), np.array(deleted_seg, dtype=np.int32), m, next_id)


def test_slot_facts_and_leak_detection():
    f = _facts([-1, 0, 1, -1], [soak.ACTIVE, soak.RETIRED, soak.RETIRED, soak.FREE], [0, 1, 2, -1], m=1)
    assert f["counts"] == [1, 0, 1, 2] and f["capacity"] == 4 and f["deleted_cum"] == 2
    assert f["retired_old"] == 1 and f["retired_not_deleted"] == 0 and f["dup_ids"] == 0 and f["live_deleted"] == 0
    g = _facts([-1, -1], [soak.ACTIVE, soak.ACTIVE], [3, 3])
    assert g["dup_ids"] == 1
    h = _facts([0, -1, -1, -1], [soak.ACTIVE, soak.FREE, soak.RETIRED, soak.FREE], [0, 5, 1, -1])
    assert h["live_deleted"] == 1 and h["free_with_id"] == 1 and h["retired_not_deleted"] == 1


def _sample(day, counts, deleted_cum, step_next, retired_old=0):
    f = dict(counts=counts, capacity=sum(counts), n_other_state=0, next_id=0, dup_ids=0, ids_out_of_range=0, free_with_id=0, live_deleted=0,
             retired_not_deleted=0, deleted_cum=deleted_cum, retired_old=retired_old)
    return dict(day=day, t=day * 86400.0, lookahead_steps=72, dt=1200.0, step_next=step_next, **f)


def test_leaked_slots_clean_and_leaky():
    # 3 per day, 2 days, no deletions: with L = 72 both days are in slots from the first step on (release_step 72 <= 1 - 1 + 72), 6 particles
    clean = [_sample(0, [4, 3, 3, 0], 0, 1), _sample(1, [4, 3, 3, 0], 0, 72)]
    assert soak.written_by(clean[0], 2, 3) == 6 and soak.leaked_slot_violations(clean, 2, 3) == []
    bad = [_sample(0, [4, 3, 3, 0], 0, 1), _sample(1, [5, 3, 2, 0], 0, 72)]
    assert any("(5)" in x for x in soak.leaked_slot_violations(bad, 2, 3))


def test_ledger_drift():
    assert soak.ledger_drift([{"ledger_current": 10}, {"ledger_current": 10}], 10) == 0
    assert soak.ledger_drift([{"ledger_current": 10}, {"ledger_current": 12}], 10) == 2


def test_dump_problems():
    a = {"particle_id": np.array([1, 3, 5]), "lon": np.array([1.0, 2.0, 3.0]), "lat": np.zeros(3), "z": np.ones(3),
         "kelp_status": np.array([1, 1, 3], np.int8), "failure_reason": np.zeros(3, np.int8)}
    b = {k: v.copy() for k, v in a.items()}
    assert soak.dump_problems(a, b) == []
    b["lon"][1] = np.nextafter(2.0, 3.0)
    assert soak.dump_problems(a, b) == ["lon: 1 of 3 particles differ"]
    b2 = {k: v[:2].copy() for k, v in a.items()}
    assert any("only in the soak dump: 1" in x for x in soak.dump_problems(a, b2))


def test_table_problems(tmp_path):
    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq
    t = pa.table({"particle_id": pa.array([1, 2], pa.int64()), "x": pa.array([0.5, 1.5], pa.float32())})
    t2 = pa.table({"particle_id": pa.array([1, 2], pa.int64()), "x": pa.array([0.5, 1.75], pa.float32())})
    pq.write_table(t, tmp_path / "a.parquet")
    pq.write_table(t, tmp_path / "b.parquet")
    pq.write_table(t2, tmp_path / "c.parquet")
    assert soak.table_problems(tmp_path / "a.parquet", tmp_path / "b.parquet") == []
    assert soak.table_problems(tmp_path / "a.parquet", tmp_path / "c.parquet") == ["row group 0, column x differs"]


def test_sk9_real_run_numbers_and_refusal():
    e = soak.sk9_precheck(100, 66000, 2_505_600.0, 900e9, 8e9)
    assert e["capacity_estimate"] == soak.CAPACITY_UNSCALED and e["ok"]
    assert e["disk_total_bytes"] < 9.5e9 and 6.0e9 < e["host_memory_need_bytes"] < 7.0e9
    lo, hi = e["gpu_s_band_175_500ns"]
    assert lo < e["gpu_s_from_case2_rates"] < hi and e["particle_steps"] > 1e10
    assert not soak.sk9_precheck(100, 66000, 2_505_600.0, 5e9, 8e9)["ok"]
    assert not soak.sk9_precheck(100, 66000, 2_505_600.0, 900e9, 3e9)["mem_ok"]
    assert "SHORT" in soak.sk9_text(soak.sk9_precheck(100, 66000, 2_505_600.0, 5e9, 3e9))
    assert soak.rate_ns(100_000) == 710.4 and soak.rate_ns(5e6) == 256.2 and 256.2 < soak.rate_ns(1.5e6) < 268.2


def test_run_refuses_with_exit_4(monkeypatch, tmp_path):
    monkeypatch.setattr(soak, "mem_available_bytes", lambda: 1_000_000)
    a = soak.build_parser().parse_args(["run", "--out-dir", str(tmp_path / "o"), "--json-dir", str(tmp_path / "j")])
    assert soak.run(a) == 4
    assert not (tmp_path / "o").exists()


def test_arguments_and_scaled_marker():
    p = soak.build_parser()
    a = p.parse_args(["run", "--out-dir", "o", "--json-dir", "j"])
    assert (a.days, a.r, a.lifetime_s, a.seed) == (100, 66000, 2_505_600.0, 20131001)
    assert not soak.is_scaled(a.days, a.r, a.lifetime_s)
    a = p.parse_args(["run", "--out-dir", "o", "--json-dir", "j", "--days", "3", "--r", "2000", "--lifetime-s", "100000", "--precheck-only"])
    assert (a.days, a.r, a.lifetime_s, a.precheck_only) == (3, 2000, 100000.0, True)
    assert soak.is_scaled(a.days, a.r, a.lifetime_s) and soak.is_scaled(100, 2000, 2_505_600.0)
    with pytest.raises(SystemExit):
        p.parse_args(["bogus"])
    assert soak.main(["worker", "--out-dir", "o", "--days", "0"]) == 2


def test_chain_command_locks_and_lives_under_the_checkout():
    a = soak.build_parser().parse_args(["run", "--out-dir", "/o", "--json-dir", "/j", "--days", "3", "--r", "10"])
    fake = Path("/somewhere/else/checkout")
    cmd = soak.chain_command(a, "/o", repo=fake)
    assert cmd.index("machine") < cmd.index("--exclusive") < cmd.index("gpu") < cmd.index("timeout") < cmd.index("chain")
    paths = [c for c in cmd if c.startswith("/") and c not in ("/o", sys.executable)]
    assert paths and all(p.startswith(str(fake)) for p in paths)
    w = soak.sub_command("worker", a, "/o", repo=fake)
    assert w[:2] == [str(fake / "orchestra" / "bin" / "run"), "python"] and w[w.index("--days") + 1] == "3" and w[w.index("--r") + 1] == "10"


def _planted_result(days=34, r=1000):
    samples = []
    for d in range(days + 1):
        live = soak.live_expected(d, days, r, 29 * 86400.0)
        samples.append(dict(day=d, t=d * 86400.0, rss_bytes=4_000_000_000, ledger_current=1234, late_count=0, reader_calls=[],
                            counts=[10, 0, live, 0], capacity=10 + live, n_other_state=0, next_id=days * r, dup_ids=0, ids_out_of_range=0,
                            free_with_id=0, live_deleted=0, retired_not_deleted=0, deleted_cum=0, retired_old=0, lookahead_steps=72, dt=1200.0,
                            step_next=max(72 * d, 1)))
    return {"params": {"days": days, "r": r, "lifetime_s": 2_505_600.0}, "plan": {"total_bytes": 1234}, "samples": samples,
            "prefetch": {"late_count": 0}}


def test_analyze_json_shape():
    an = soak.analyze(_planted_result())
    for k in ("sk3", "sk4", "sk4_rss_by_day", "sk5", "late_count", "late_flag", "live_expected", "reader_by_wrap", "days_sampled", "samples_complete"):
        assert k in an
    assert an["sk3"] == {"ledger_drift_bytes": 0, "plan_total_bytes": 1234, "flag": False}
    assert an["sk4"]["evaluable"] and an["sk4"]["flag"] is False and len(an["sk4_rss_by_day"]) == 35
    assert an["samples_complete"] and an["late_flag"] is False
    res = _planted_result()
    res["samples"][5]["ledger_current"] = 1235
    res["prefetch"]["late_count"] = 2
    an = soak.analyze(res)
    assert an["sk3"]["flag"] is True and an["late_flag"] is True
    short = soak.analyze(_planted_result(days=3))
    assert short["sk4"]["flag"] is None and short["sk4"]["evaluable"] is False


def test_wrap_reader_summary():
    s = [dict(day=30, reader_calls=[{"record": 0, "read_s": 0.5}]), dict(day=31, reader_calls=[{"record": 1, "read_s": 0.25}]), dict(day=32, reader_calls=[])]
    w = soak.wrap_reader_summary(s)
    assert len(w) == 1 and w[0]["wrap_day"] == 30 and w[0]["n_calls"] == 2 and w[0]["read_s_sum"] == 0.75


# ---------------------------------------------------------------------------------------------------------------- P5-I6: the host-time profile
class _F:
    """A synthetic pyinstrument frame: function, file path, inclusive time, children."""

    def __init__(self, function, path, time, *children, line=1):
        self.function, self.file_path, self.time, self.children, self.line_no = function, path, float(time), list(children), line

    @property
    def total_self_time(self):
        return self.time - sum(c.time for c in self.children)


_SRC = "/repo/src/parcels/"
_RUN, _IO, _DEV = _SRC + "kelp/run/_run.py", _SRC + "kelp/io/_io.py", _SRC + "gpu/device/_device.py"
_PF, _PS, _ST = _SRC + "_core/particlefile.py", _SRC + "_core/particleset.py", _SRC + "gpu/stream/_stream.py"


def _tree():
    one_step = _F("_one_step_gpu", _RUN, 30,
                  _F("_release_write", _RUN, 10, _F("rebuild_map", _RUN, 2), _F("mark_queued", _RUN, 1), _F("free_retired", _IO, 3)),
                  _F("h2d", _DEV, 8, _F("_timed_transfer", _DEV, 8, _F("synchronize", "/x/numba/driver.py", 5))),
                  _F("prepare_step", _DEV, 6, _F("synchronize", "/x/numba/driver.py", 2)),
                  _F("launch_step", _DEV, 4))
    d2h = _F("d2h", _DEV, 20, _F("_timed_transfer", _DEV, 18, _F("synchronize", "/x/numba/driver.py", 12)))
    life = _F("Lifetime", "/repo/bench/soak.py", 15, _F("lookup", _RUN, 1))              # inside a claimed subtree: counts once, in (a)
    write = _F("write", _PF, 12, _F("kelp_output_codes", _IO, 4, _F("lookup", _RUN, 1), _F("is_queued", _RUN, 1)), _F("kelp_write", _ST, 6))
    return _F("execute_segment", "/repo/bench/soak.py", 100, _F("execute", _PS, 100, _F("_execute_kelp", _RUN, 100, one_step, d2h, life, write)))


def test_profile_categories_first_match_and_no_double_counting():
    out = soak.categorize_profile(_tree())
    c = out["categories"]
    t = {k: round(v["time_s"], 9) for k, v in c.items()}
    assert t == {"user_kernel_round_trip": 56.0, "id_slot_map": 3.0, "queue_membership": 4.0, "release_write": 14.0, "output_writes": 8.0, "room_sweeps": 3.0,
                 "record_loads_prefetch": 6.0, "gpu_launch_wait": 4.0, "other": 2.0}
    assert out["total_s"] == 100.0 and sum(t.values()) == 100.0
    assert abs(out["share_sum"] - 1.0) < 1e-12 and abs(sum(v["share"] for v in c.values()) - 1.0) < 1e-12
    assert c["user_kernel_round_trip"]["gpu_wait_inside_s"] == 12.0 and c["record_loads_prefetch"]["gpu_wait_inside_s"] == 2.0
    assert c["id_slot_map"]["by_match"] == {"rebuild_map[subtree]": 2.0, "lookup[subtree]": 1.0}
    assert [(o["function"], o["self_s"]) for o in out["other_top"]] == [("d2h", 2.0)]


def test_profile_first_match_wins_and_context_rules():
    # the outer match claims the subtree: the inner free_retired / lookup do not count again
    outer = _F("root", "/r/x.py", 10, _F("prepare_step", _DEV, 10, _F("free_retired", _IO, 4), _F("lookup", _RUN, 2)))
    c = soak.categorize_profile(outer)["categories"]
    assert c["record_loads_prefetch"]["time_s"] == 10.0 and c["room_sweeps"]["time_s"] == 0.0 and c["id_slot_map"]["time_s"] == 0.0
    # _timed_transfer: round trip outside _one_step_gpu, release write inside it
    inside = _F("root", "/r/x.py", 5, _F("_one_step_gpu", _RUN, 5, _F("_timed_transfer", _DEV, 5)))
    outside = _F("root", "/r/x.py", 5, _F("_execute_kelp", _RUN, 5, _F("_timed_transfer", _DEV, 5)))
    assert soak.categorize_profile(inside)["categories"]["release_write"]["time_s"] == 5.0
    assert soak.categorize_profile(outside)["categories"]["user_kernel_round_trip"]["time_s"] == 5.0
    # a file that does not match is "other"
    odd = _F("root", "/r/x.py", 3, _F("lookup", "/elsewhere/lookup.py", 3))
    assert soak.categorize_profile(odd)["categories"]["other"]["time_s"] == 3.0
    # an empty profile: zero shares, no crash
    empty = soak.categorize_profile(None)
    assert empty["total_s"] == 0.0 and all(v["share"] == 0.0 for v in empty["categories"].values())


def test_profile_categories_and_rules_are_consistent():
    letters = [c[0] for c in soak.PROFILE_CATEGORIES]
    assert letters == list("abcdefghi") and soak.PROFILE_CATEGORIES[-1][1] == "other"
    assert {r["cat"] for r in soak.PROFILE_RULES} == set(letters[:-1])
    assert [r["cat"] for r in soak.PROFILE_RULES] == sorted(r["cat"] for r in soak.PROFILE_RULES)       # list order = category order


def test_profile_off_leaves_the_worker_json_unchanged(tmp_path):
    p = soak.build_parser()
    for mode in ("run", "chain", "worker"):
        extra = ["--json-dir", "j"] if mode == "run" else []
        assert p.parse_args([mode, "--out-dir", "o", *extra]).profile is False
        assert p.parse_args([mode, "--out-dir", "o", *extra, "--profile"]).profile is True
    with pytest.raises(SystemExit):
        p.parse_args(["resume", "--out-dir", "o", "--ckpt", "c", "--end-s", "1", "--profile"])      # SK6 children are never profiled
    assert soak.finish_profile(None, tmp_path, 7200, 1.0) is None and list(tmp_path.iterdir()) == []   # no block, no files: the worker adds no `profile` key
    off = p.parse_args(["run", "--out-dir", "/o", "--json-dir", "/j"])
    on = p.parse_args(["run", "--out-dir", "/o", "--json-dir", "/j", "--profile"])
    assert "--profile" not in soak.chain_command(off, "/o") and soak.chain_command(on, "/o")[-1] == "--profile"
    assert soak.sub_command("resume", on, "/o", ["--ckpt", "c"]).count("--profile") == 0


def test_profile_finish_writes_files_and_block(tmp_path):
    pyinstrument = pytest.importorskip("pyinstrument")
    prof = pyinstrument.Profiler(interval=0.001, async_mode="disabled")
    for _ in range(2):                                                                  # two start / stop segments combine into one session
        prof.start()
        sum(i * i for i in range(300_000))
        prof.stop()
    block = soak.finish_profile(prof, tmp_path, 10, 0.5)
    assert set(block["files"]) == {"session", "text", "html"} and all(Path(f).exists() for f in block["files"].values())
    assert abs(block["share_sum"] - 1.0) < 1e-9 and block["total_s"] > 0 and block["host_s_per_step"] == block["total_s"] / 10
    assert block["matches"] and block["category_names"]["other"]["letter"] == "i"
    import json
    json.dumps(block)                                                                    # serialisable as part of worker.json
