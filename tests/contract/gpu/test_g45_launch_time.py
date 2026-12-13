"""G4.5 launch time (tolerances.yaml P4.G4.5 launch_time; MERGE_SPEC v1.60 LT1-LT2, v1.55 TM2-TM3, v1.64 PB2 / PB5). Gated: max CUDA-event time over the timed launches < 0.5 s.

The GS1 scenario (conftest `gs1_result`: 2,000,000 particles, 72 steps, own child process) provides kelp_launch_stats and kelp_prefetch_stats as JSON; a scratch
device_step with the `timings` keyword (one pair of CUDA events per chunk) checks LT1's second clause (max_chunk = 2^31: one chunk per step) in this process.
Every test calls a contract function before its first assertion (class "stub" on a build-less tree).
"""
import math

import numpy as np
import pytest

import _g44lib as X
import _g45lib as S
import _gpulib as G

T = G.tol("launch_time", "G4.5")
T_TM2 = G.tol("tm2_cross_check", "G4.5")


def _gs1(gs1_result):
    g, msg = X.gs1_data(gs1_result)
    assert g is not None, msg
    return g, S.rows(g["launch_stats"])


def test_the_tolerance_entry_is_the_contract_value():
    X.require_build()
    assert T["abs"] == 0.5 and T["rel"] is None and T["metric"].startswith("max over timed launches")


def test_lt1_the_longest_timed_launch_of_the_gs1_run_is_below_half_a_second(gs1_result, record_property):
    g, rs = _gs1(gs1_result)
    ok = S.timed(rs)
    assert ok, "no timed launch (every launch compiled?)"
    longest = max(ok, key=lambda r: r["event_s"])
    record_property("longest_launch_s", longest["event_s"])
    record_property("longest_launch", f"{longest['name']} step {longest['step']} n={longest['n']}")
    record_property("n_launches", len(rs))
    record_property("n_timed_launches", len(ok))
    assert longest["event_s"] < T["abs"], f"launch {longest} takes {longest['event_s']} s >= {T['abs']} s"
    assert all(math.isfinite(r["event_s"]) and r["event_s"] >= 0 for r in rs)


def test_lt1_the_json_has_at_least_72_timed_step_launches_one_per_step(gs1_result):
    g, rs = _gs1(gs1_result)
    steps = S.step_launches(S.timed(rs))
    assert len(steps) >= 72, f"{len(steps)} timed step launches"
    assert {r["step"] for r in S.step_launches(rs)} >= set(range(72)), "every step 0..71 launches the step kernel"


def test_lt1_every_kernel_family_is_timed_step_w_and_transfers(gs1_result, record_property):
    g, rs = _gs1(gs1_result)
    names = sorted({r["name"] for r in rs})
    record_property("kernel_names", names)
    assert S.STEP_KERNEL in names
    others = [n for n in names if n != S.STEP_KERNEL]
    assert len(others) >= 2, f"expected the step kernel, a W kernel and a gather / scatter kernel, got {names}"
    assert any("gather" in n.lower() or "scatter" in n.lower() for n in others), f"no gather / scatter launch is timed (LT1): {names}"


def test_lt2_a_step_of_2_000_000_listed_slots_is_8_chunks_of_at_most_262144_in_ascending_order(gs1_result):
    g, rs = _gs1(gs1_result)
    first = [r for r in S.step_launches(rs) if r["step"] == 0]
    assert len(first) == math.ceil(2_000_000 / S.MAX_CHUNK) == 8, f"step 0 has {len(first)} launches"
    assert sum(r["n"] for r in first) == 2_000_000
    assert all(r["n"] <= S.MAX_CHUNK for r in S.step_launches(rs))
    assert [r["n"] for r in first[:-1]] == [S.MAX_CHUNK] * 7


def test_lt2_the_scratch_scenario_with_max_chunk_2_pow_31_still_reports_its_launch_and_a_small_chunk_splits_the_list():
    secs, n_pairs, n_list = S.timed_step(max_chunk=2**31)
    assert n_pairs == 1 and n_list == 10_000
    assert 0 <= secs[0] < 0.5
    secs4, n4, _ = S.timed_step(max_chunk=3_000)
    assert n4 == 4 and all(0 <= s < 0.5 for s in secs4), "ceil(10000 / 3000) chunks, one pair of events each"
    secs_d, n_d, _ = S.timed_step()
    assert n_d == 1, "the default chunk (262,144) takes 10,000 entries in one launch"


def test_tm2_event_time_is_not_above_the_host_cross_check_for_every_timed_launch(gs1_result, record_property):
    g, rs = _gs1(gs1_result)
    ok = S.timed(rs)
    assert ok, "no timed launch (every launch compiled?)"
    assert all(r["host_s"] > 0 for r in ok), "a timed launch has a non-positive host cross-check"
    eps = T_TM2["rel"]
    ratios = [(r["event_s"] / r["host_s"], r) for r in ok]
    max_ratio = max(q for q, _ in ratios)
    record_property("tm2_max_ratio", max_ratio)
    record_property("tm2_n_ratio_ge_1", sum(1 for q, _ in ratios if q >= 1.0))
    bound = 1 + eps
    bad = [(q, r) for q, r in ratios if not q <= bound]
    assert not bad, (f"{len(bad)} timed launches with event_s / host_s above the bound {bound} (1 + {eps}), max ratio {max_ratio}, "
                     f"e.g. {[r for _, r in bad[:3]]}")


def test_tm2_the_first_launch_of_the_step_kernel_compiled_and_is_excluded_and_listed_with_its_jit_time(gs1_result):
    g, rs = _gs1(gs1_result)
    steps = [r for r in rs if r["name"] == S.STEP_KERNEL]
    assert steps and steps[0]["compiled"] is True, "the first launch of the step kernel changes the overload count"
    jit = g["launch_stats"]["jit_s"]
    for r in rs:
        if r["compiled"]:
            assert any(k.startswith(r["name"] + ":") for k in jit), f"compiled launch {r['name']} has no JIT time in {sorted(jit)}"
    assert S.finite_nonneg(jit.values())
    assert sum(1 for r in S.step_launches(rs) if r["compiled"]) < len(S.step_launches(rs)), "only the first launches may compile"


def test_tm3_the_run_reports_per_step_median_p95_max_and_particles_per_second_of_kernel_time(gs1_result, record_property):
    g, rs = _gs1(gs1_result)
    per_step = S.per_step_sums(rs)
    vals = [per_step[k] for k in sorted(per_step)]
    assert len(vals) >= 71, "per step kernel time (sum of the step's timed chunks)"
    med, p95, mx = float(np.median(vals)), S.percentile(vals, 95), max(vals)
    kernel_s = sum(r["event_s"] for r in S.timed(S.step_launches(rs)))
    threads = sum(r["n"] for r in S.timed(S.step_launches(rs)))
    pps = threads / kernel_s
    for k, v in (("step_median_s", med), ("step_p95_s", p95), ("step_max_s", mx), ("particles_per_s_kernel", pps)):
        record_property(k, v)
    assert 0 < med <= p95 <= mx and math.isfinite(pps) and pps > 0


def test_tm3_host_waits_and_soa_transfers_are_reported_per_run(gs1_result, record_property):
    g, rs = _gs1(gs1_result)
    pf = g["prefetch_stats"]
    assert len(pf["wait_s"]) == 72, "host wait per step of the set"
    assert pf["missing"] == 0
    assert pf["transfers"], "the SoA transfers (HD4) are counted by sync point"
    record_property("prefetch_late_count", pf["late_count"])
    record_property("prefetch_wait_total_s", float(sum(pf["wait_s"])))


def test_pb5_the_launch_stats_have_the_contracted_shape(gs1_result):
    g, rs = _gs1(gs1_result)
    for raw in g["launch_stats"]["launches"]:
        assert len(raw) == 6
        name, step, n, ev, host, compiled = raw
        assert isinstance(name, str) and isinstance(step, int) and isinstance(n, int) and n > 0
        assert isinstance(ev, float) and isinstance(host, float) and isinstance(compiled, bool)
        assert step >= -1
    assert all(isinstance(k, str) and ":" in k for k in g["launch_stats"]["jit_s"])


def test_pb5_kelp_launch_stats_refuses_a_set_that_has_not_run_on_the_gpu_path():
    import parcels.gpu.device.interfaces as di
    import p2lib
    rel = p2lib.release_set()[:4]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with pytest.raises(ValueError):
        di.kelp_launch_stats(pset)


def test_pb2_kernel_overload_count_refuses_an_unknown_name_and_makes_no_new_specialisation():
    import _g42lib as L
    import p2lib
    import parcels.gpu.cuda.interfaces as ci
    with pytest.raises(ValueError):
        ci.kernel_overload_count("no_such_kernel")
    names = [k.name for k in ci.device_kernels()]
    assert S.STEP_KERNEL in names
    assert all(isinstance(ci.kernel_overload_count(n), int) and ci.kernel_overload_count(n) >= 0 for n in names)
    rel = p2lib.release_set()[:4]
    L.step_once(L.host_soa_from(rel[:, 0], rel[:, 1], rel[:, 2]))
    after_first = ci.kernel_overload_count(S.STEP_KERNEL)
    assert after_first >= 1
    L.step_once(L.host_soa_from(rel[:, 0], rel[:, 1], rel[:, 2]))
    assert ci.kernel_overload_count(S.STEP_KERNEL) == after_first, "a repeat launch of a known signature compiles nothing"
    assert ci.kernel_overload_count(S.STEP_KERNEL) == after_first, "counting makes no CUDA call and compiles nothing"
