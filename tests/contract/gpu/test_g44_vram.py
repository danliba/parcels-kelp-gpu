"""G4.4 VRAM (tolerances.yaml P4.G4.4 vram_peak, ledger_equals_plan, device_wide; MERGE_SPEC v1.51 AS4, AS5, v1.60 GS1, GS2).

The GS1 scenario (2,000,000 particles, default plan capacity 2,500,000, depth 4, 1 simulated day) runs once per session in its own child process
(conftest `gs1_result`, _gs1_child.py); these tests read its JSON. Gated: ledger peak_bytes <= 4,500,000,000 (B6) and == the plan's total_bytes (exact);
reported: the device-wide figures (cuMemGetInfo baseline, peak used, used - baseline; nvidia-smi if the tool exists). Every test calls a contract function
first (class "stub" on a build-less tree) and then asserts the child's outcome.
"""
import os
import shutil

import _g44lib as X
import _gpulib as G

T_PEAK = G.tol("vram_peak", "G4.4")
T_EQ = G.tol("ledger_equals_plan", "G4.4")
T_DEV = G.tol("device_wide", "G4.4")


def _data(gs1_result):
    g, msg = X.gs1_data(gs1_result)
    assert g is not None, msg
    return g


def test_the_tolerance_entries_are_the_contract_values_and_the_dry_gs1_plan_is_the_default_plan():
    p = X.plan(None, env_capacity=None)
    assert (p.capacity, p.capacity_source, p.ring_depth) == (2_500_000, "default", 4)
    assert T_PEAK["abs"] == 4_500_000_000 and T_PEAK["rel"] is None
    assert T_EQ["abs"] == 0 and T_EQ["rel"] == 0 and T_EQ["metric"] == "exact"
    assert T_DEV["abs"] is None


def test_gs1_the_scenario_ran_in_its_own_child_with_the_default_plan_and_released_2_000_000_ids(gs1_result):
    g = _data(gs1_result)
    assert gs1_result["ok"], gs1_result["stderr_tail"]
    assert g["device_env_ok"] is True and g["n_particles"] == 2_000_000
    assert g["plan"]["capacity"] == 2_500_000 and g["plan"]["ring_depth"] == 4 and g["plan"]["capacity_source"] == "default"
    assert g["n_ids_written_at_step_0"] == 2_000_000


def test_gs2_the_child_is_another_process_and_reports_every_figure_the_g44_g45_tests_read(gs1_result):
    g = _data(gs1_result)
    assert g["pid"] != os.getpid(), "GS2: the ledger of the measured run is a fresh process (the parent creates no context while it runs)"
    for key in ("plan", "device_memory_usage", "device_wide_baseline", "device_wide_after_run", "launch_stats", "prefetch_stats", "host_peak_rss_mb"):
        assert g.get(key) is not None, f"the child's JSON lacks {key}"
    assert g["launch_stats"]["jit_s"], "GS2: JIT times per kernel signature"
    assert g["host_peak_rss_mb"] > 0


def test_vram_peak_the_ledger_peak_of_the_gs1_run_is_within_the_b6_budget(gs1_result, record_property):
    g = _data(gs1_result)
    peak = g["device_memory_usage"]["peak_bytes"]
    record_property("ledger_peak_bytes", peak)
    record_property("ledger_peak_fraction_of_bound", peak / T_PEAK["abs"])
    assert 0 < peak <= T_PEAK["abs"], f"ledger peak {peak} B > {T_PEAK['abs']} B (B6)"
    assert g["plan"]["budget_bytes"] == T_PEAK["abs"]


def test_ledger_equals_plan_the_peak_is_exactly_the_plans_total_and_every_tag_equals_its_part(gs1_result):
    g = _data(gs1_result)
    plan, usage = g["plan"], g["device_memory_usage"]
    parts = plan["soa_bytes"] + plan["index_bytes"] + plan["staging_bytes"] + plan["ring_bytes"] + sum(plan["static_bytes"].values())
    assert plan["total_bytes"] == parts
    assert usage["peak_bytes"] - plan["total_bytes"] == T_EQ["abs"] == 0, f"unplanned allocation: ledger peak {usage['peak_bytes']} vs plan {plan['total_bytes']}"
    tags = usage["by_tag"]
    assert tags["soa"] == plan["soa_bytes"] and tags["index"] == plan["index_bytes"] and tags["ring"] == plan["ring_bytes"]
    assert tags.get("static", 0) == sum(plan["static_bytes"].values())
    assert usage["current_bytes"] == sum(tags.values()) and usage["current_bytes"] <= usage["peak_bytes"]


def test_ledger_equals_plan_a_dry_plan_with_the_childs_statics_reproduces_the_childs_plan(gs1_result):
    g = _data(gs1_result)
    plan = g["plan"]
    dry = X.plan(None, static=plan["static_bytes"], env_capacity=None)
    assert dry.total_bytes == plan["total_bytes"] and dry.ring_bytes == plan["ring_bytes"] and dry.soa_bytes == plan["soa_bytes"]
    assert sum(plan["static_bytes"].values()) <= 500_000_000, "B5: statics <= 500 MB"


def test_device_wide_the_baseline_peak_and_difference_are_reported(gs1_result, record_property):
    g = _data(gs1_result)
    base, after = g["device_wide_baseline"], g["device_wide_after_run"]
    sampled = g["device_wide_min_free_sampled"]
    assert base["total_bytes"] > 0 and after["total_bytes"] == base["total_bytes"]
    assert sampled["n_samples"] >= 1 and sampled["min_free_bytes"] is not None, "the device-wide samples must exist (AS4 (2))"
    used_base = base["total_bytes"] - base["free_bytes"]
    peak_used = base["total_bytes"] - min(sampled["min_free_bytes"], after["free_bytes"], base["free_bytes"])
    record_property("device_baseline_used_bytes", used_base)
    record_property("device_peak_used_bytes", peak_used)
    record_property("device_peak_minus_baseline_bytes", peak_used - used_base)
    record_property("device_total_bytes", base["total_bytes"])
    record_property("nvidia_smi_used_mib_before_context", g.get("nvidia_smi_used_mib_before_context"))
    assert peak_used >= used_base
    if shutil.which("nvidia-smi"):
        assert g.get("nvidia_smi_used_mib_before_context") is not None, "nvidia-smi exists: its outside baseline must be reported"
    assert T_DEV["metric"].startswith("reported only")


def test_as5_a_plan_with_capacity_1e9_fails_before_allocation_and_the_gs1_plan_never_exceeded_the_budget(gs1_result):
    import pytest

    import parcels.gpu.cuda.interfaces as ci
    g = _data(gs1_result)
    before = ci.device_memory_usage().current_bytes
    with pytest.raises(ValueError, match="AS2"):
        X.plan(10**9)
    assert ci.device_memory_usage().current_bytes == before
    assert g["plan"]["total_bytes"] <= g["plan"]["budget_bytes"]
