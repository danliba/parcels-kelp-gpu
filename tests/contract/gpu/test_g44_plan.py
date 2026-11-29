"""G4.4 plan rules (tolerances.yaml P4.G4.4 bytes_per_slot, byte_budget, plan_rules; MERGE_SPEC v1.49 DS7, v1.51 AS1-AS3, AS5 / AS6, v1.62 BH6 / BH7,
v1.63 CS1-CS3). Exact integers and strings; <= 140 gated (B2), <= 150 checked.

Dry plans (plan_device_memory without device_free: no CUDA call) for the arithmetic, the capacity source, the depth rule, the tracers, the reservations and
season_capacity; one small GPU set (capacity 20,000, 10,000 particles) for the AS3 INFO line (once per set); the GS1 child's ledger for the ledger's bytes
per slot. Every test calls a contract function before its first assertion (class "stub" on a build-less tree).

Monkeypatches of the plan's byte table / biology reservation: the contract names no hook, so the tests patch the module-level dict of
`parcels.gpu.device._device` that holds those numbers (found by its keys) or, for the reservation, an int constant named *BIOLOGY* = 24; a build without
such a module-level number makes the test fail with a message (contract question 1 of the report).
"""
import logging
import math

import numpy as np
import pytest

import _g42lib as L
import _g44lib as X
import _gpulib as G
import p2lib

T = G.tol("plan_rules", "G4.4")
T_SLOT = G.tol("bytes_per_slot", "G4.4")
T_BUDGET = G.tol("byte_budget", "G4.4")
DEVICE_MODULE = "parcels.gpu.device._device"
PERU_RECORD = 117_539_760
LOG_PREFIX = "KELP device plan:"


def test_the_tolerance_entries_are_the_contract_values():
    assert T["abs"] == 0 and T["rel"] == 0
    assert T_SLOT["abs"] == 140 and T_BUDGET["abs"] == 140
    assert X.plan().capacity == 2_500_000, "a plan is computed first (class stub on a build-less tree)"


# ------------------------------------------------------------------------------------------------- AS1
def test_as1_the_2p5m_peru_continuity_plan_has_the_contract_numbers():
    p = X.plan(2_500_000, static={})
    assert (p.soa_bytes, p.index_bytes, p.staging_bytes) == (107_500_000, 10_000_000, 0)
    assert p.ring_depth == 4 and p.ring_bytes == 470_159_040 and p.record_bytes == PERU_RECORD
    assert p.static_bytes == {} and p.total_bytes == 107_500_000 + 10_000_000 + 470_159_040
    assert p.budget_bytes == 4_500_000_000 and p.tracers == ()
    assert (p.device_name, p.device_total_bytes, p.device_free_bytes) == (None, None, None), "a dry plan carries no device fields"


def test_as1_record_bytes_follows_the_formula_and_a_file_w_adds_its_staging_array_to_the_ring():
    p = X.plan(1_000_000)
    k, ny, nx = X.shape()
    assert p.record_bytes == 4 * 2 * k * ny * nx + 8 * (k + 1) * ny * nx == PERU_RECORD
    f = X.plan(1_000_000, source="FILE")
    assert f.ring_bytes == f.ring_depth * f.record_bytes + 4 * k * ny * nx, "RT1: the FILE staging array is 4*K*ny*nx B"
    assert f.ring_bytes - p.ring_bytes == 29_094_000


def test_as1_total_is_the_sum_of_the_parts_with_statics():
    static = {"zw": 1_000, "grid_hash": 2_000_000, "node_xyz": 345}
    p = X.plan(2_500_000, static=static)
    assert dict(p.static_bytes) == static
    assert p.total_bytes == p.soa_bytes + p.index_bytes + p.staging_bytes + p.ring_bytes + sum(static.values())


# ------------------------------------------------------------------------------------------------- AS2
def test_as2_capacity_source_unset_is_the_default_2p5m_at_depth_4_and_a_given_int_is_a_checkpoint_capacity():
    d = X.plan(None, env_capacity=None)
    assert (d.capacity, d.capacity_source, d.ring_depth) == (2_500_000, "default", 4)
    c = X.plan(123_456, env_capacity="999")
    assert (c.capacity, c.capacity_source) == (123_456, "checkpoint"), "an int request is used as given and does not read the variable (RD2)"


def test_as2_the_environment_variable_sets_the_capacity_and_the_12p5m_dry_plan_is_the_as6_plan():
    e = X.plan(None, env_capacity="12500000")
    assert (e.capacity, e.capacity_source) == (12_500_000, "environment")
    assert (e.soa_bytes, e.index_bytes) == (537_500_000, 50_000_000)
    assert e.ring_depth == 4 and e.total_bytes == 537_500_000 + 50_000_000 + 470_159_040
    assert (e.device_name, e.device_free_bytes) == (None, None)
    with pytest.raises(ValueError, match="PARCELS_KELP_CAPACITY"):
        X.plan(None, env_capacity="not_a_number")


def test_as2_the_depth_rule_four_then_three_then_a_refusal_naming_the_parts():
    p4 = X.plan(2_500_000)
    p3 = X.plan(2_500_000, budget=p4.total_bytes - 1)
    assert p3.ring_depth == 3 and p3.ring_bytes == 3 * PERU_RECORD
    assert p3.total_bytes == p3.soa_bytes + p3.index_bytes + 3 * PERU_RECORD
    assert X.plan(2_500_000, budget=p4.total_bytes).ring_depth == 4, "the budget is inclusive"
    with pytest.raises(ValueError) as e:
        X.plan(None, budget=p3.total_bytes - 1, env_capacity=None)
    msg = X.digits(e.value)
    assert "MERGE_SPEC v1.51 AS2" in str(e.value), f"the refusal does not name the rule: {e.value}"
    for part in ("2500000", "default", str(p3.soa_bytes), str(p3.index_bytes), str(3 * PERU_RECORD), str(p3.total_bytes - 1)):
        assert part in msg, f"the refusal does not name {part!r}: {e.value}"
    with pytest.raises(ValueError) as e2:
        X.plan(None, budget=p3.total_bytes - 1, env_capacity="2500000")
    assert "environment" in str(e2.value)


def test_as2_a_capacity_of_1e9_is_refused_before_any_allocation():
    import parcels.gpu.cuda.interfaces as ci
    before = ci.device_memory_usage()
    with pytest.raises(ValueError, match="AS2"):
        X.plan(10**9)
    assert ci.device_memory_usage().current_bytes == before.current_bytes, "a dry plan allocates nothing"


def test_as2_free_device_memory_below_the_total_is_refused_naming_both_numbers():
    total = X.plan(2_500_000).total_bytes
    with pytest.raises(ValueError) as e:
        X.plan(2_500_000, device_free=total - 1)
    msg = X.digits(e.value)
    assert str(total) in msg and str(total - 1) in msg, str(e.value)


# ------------------------------------------------------------------------------------------------- DS7 / BH7
def test_ds7_the_default_plan_lists_47_bytes_per_slot_by_field_and_both_bounds_hold():
    p = X.plan(2_500_000)
    assert dict(p.bytes_per_slot) == X.BYTES_DS7
    assert sum(p.bytes_per_slot.values()) == 47 <= T_SLOT["abs"] <= 150
    assert p.soa_bytes == 43 * p.capacity and p.index_bytes == 4 * p.capacity
    assert (p.soa_bytes + p.index_bytes) / p.capacity == 47


def test_ds7_a_plan_with_an_extra_100_byte_column_fails_the_140_check_naming_the_field(monkeypatch):
    X.plan(2_500_000)
    mod = X.impl_module(DEVICE_MODULE)
    found = X.find_table(mod, ("particle_id", "lon", "launch_list"))
    assert found, f"{DEVICE_MODULE} has no module-level dict holding the per-field byte table (contract question 1)"
    name, table = found
    monkeypatch.setattr(mod, name, {**table, "extra_column": 100})
    with pytest.raises(ValueError, match="extra_column"):
        X.plan(2_500_000)


def test_bh7_the_reservations_and_the_139_byte_budget():
    p = X.plan(2_500_000)
    assert dict(p.reserved_per_slot) == X.RESERVED
    total = sum(p.bytes_per_slot.values()) + sum(p.reserved_per_slot.values())
    assert total == 47 + 68 + 24 == 139
    assert total <= T_BUDGET["abs"] <= 150 and total <= 150


def test_bh7_a_plan_with_the_biology_reservation_at_26_bytes_raises_naming_biology(monkeypatch):
    X.plan(2_500_000)
    mod = X.impl_module(DEVICE_MODULE)
    found = X.find_table(mod, ("output_staging", "biology"))
    if found:
        monkeypatch.setattr(mod, found[0], {**found[1], "biology": 26})
    else:
        const = X.find_int_constant(mod, "BIOLOGY", 24)
        assert const, f"{DEVICE_MODULE} has no module-level reservation table or *BIOLOGY* = 24 constant (contract question 1)"
        monkeypatch.setattr(mod, const[0], 26)
    with pytest.raises(ValueError, match="biology"):
        X.plan(2_500_000)


# ------------------------------------------------------------------------------------------------- BH6
def test_bh6_dry_plans_with_tracers_have_the_contract_record_and_ring_bytes():
    t = X.plan(2_500_000, tracers=("temp",))
    assert t.tracers == ("temp",) and t.record_bytes == 146_633_760 and t.ring_bytes == 586_535_040 and t.ring_depth == 4
    ts = X.plan(2_500_000, tracers=("temp", "salt"))
    assert ts.tracers == ("temp", "salt") and ts.record_bytes == 175_727_760 and ts.ring_bytes == 702_911_040
    assert ts.record_bytes - t.record_bytes == t.record_bytes - PERU_RECORD == 4 * X.kny() == 29_094_000
    assert t.total_bytes == t.soa_bytes + t.index_bytes + t.ring_bytes


def test_bh6_tracers_must_be_distinct_names_from_temp_and_salt():
    X.plan(2_500_000, tracers=("salt",))
    for bad in (("temp", "temp"), ("oxygen",), ("temp", "salt", "u")):
        with pytest.raises(ValueError):
            X.plan(2_500_000, tracers=bad)


# ------------------------------------------------------------------------------------------------- AS3
def test_as3_the_info_line_appears_once_per_set_and_kelp_device_plan_equals_the_plan_used(tmp_path):
    logging.getLogger("parcels").setLevel(logging.INFO)
    with p2lib.capture_logs() as lines:
        out = L.run_set(None, [1, 1], tmp_path, capacity=20_000)
    plan = out["plan"]
    info = [ln for ln in lines if LOG_PREFIX in ln]
    assert len(info) == 1, f"the INFO line must appear once per set (two execute calls), got {len(info)}: {info}"
    line = info[0]
    for key in ("capacity=", "source=", "depth=", "total=", "budget=", "per_slot="):
        assert key in line, f"{key} missing from {line!r}"
    digits = X.digits(line)
    assert f"capacity={plan.capacity}" in digits and f"total={plan.total_bytes}" in digits and f"depth={plan.ring_depth}" in digits
    assert "environment" in line, f"the source (environment) is not in {line!r}"
    assert plan.capacity == 20_000 and plan.capacity_source == "environment" and plan.ring_depth == 4
    assert sum(plan.bytes_per_slot.values()) == 47
    again = X.plan(20_000, static=dict(plan.static_bytes))
    assert (again.soa_bytes, again.index_bytes, again.ring_bytes, again.total_bytes) == (plan.soa_bytes, plan.index_bytes, plan.ring_bytes, plan.total_bytes)


# ------------------------------------------------------------------------------------------------- CS1 - CS3
def _daily(days: int, per_day: int) -> np.ndarray:
    return np.repeat(np.arange(days, dtype=np.float64) * 86400.0, per_day)


def test_cs1_the_contract_examples_100_per_day_over_6_days_lifetime_2_and_3_days():
    import parcels.gpu.device.interfaces as di
    rt = _daily(6, 100)
    assert di.season_capacity(rt, 2 * 86400.0, 1200.0) == 375
    assert di.season_capacity(rt, 3 * 86400.0, 1200.0) == 500
    assert di.season_capacity(rt, 2 * 86400.0, 1200.0, margin=0.0) == 300
    assert di.season_capacity(rt, 3 * 86400.0, 1200.0, margin=0.0) == 400


def test_cs1_no_lifetime_counts_every_release_and_a_common_shift_changes_nothing():
    import parcels.gpu.device.interfaces as di
    rt = _daily(6, 100)
    assert di.season_capacity(rt, math.inf, 1200.0) == math.ceil(1.25 * 600) == 750
    assert di.season_capacity(rt + 7 * 86400.0, 2 * 86400.0, 1200.0) == 375, "C_min is invariant under a common shift"
    assert di.season_capacity(rt, 2 * 86400.0, 1200.0, margin=1.0) == 600


def test_cs3_a_backward_run_with_negative_dt_gives_the_same_capacity():
    import parcels.gpu.device.interfaces as di
    assert di.season_capacity(-_daily(6, 100), 2 * 86400.0, -1200.0) == 375


def test_cs3_refusals_off_grid_release_zero_dt_and_negative_margin():
    import parcels.gpu.device.interfaces as di
    rt = _daily(3, 10)
    assert di.season_capacity(rt, 86400.0, 1200.0) > 0
    with pytest.raises(ValueError):
        di.season_capacity(rt + 600.0, 86400.0, 1200.0)
    with pytest.raises(ValueError):
        di.season_capacity(rt, 86400.0, 0.0)
    with pytest.raises(ValueError):
        di.season_capacity(rt, 86400.0, 1200.0, margin=-0.1)


def test_cs2_20000_per_day_with_a_100_day_lifetime_needs_2525000_and_the_dry_plan_fits_at_depth_4():
    import parcels.gpu.device.interfaces as di
    c = di.season_capacity(_daily(120, 20_000), 100 * 86400.0, 1200.0)
    assert c == 2_525_000, "C_min 2,020,000 * 1.25"
    p = X.plan(c)
    assert p.capacity == c and p.ring_depth == 4 and p.total_bytes <= p.budget_bytes


# ------------------------------------------------------------------------------------------------- the ledger's bytes per slot (GS1)
def test_ds7_the_ledger_bytes_per_slot_of_the_gs1_run_equal_the_plan_and_47(gs1_result):
    g, msg = X.gs1_data(gs1_result)
    assert g is not None, msg
    plan, usage = g["plan"], g["device_memory_usage"]
    cap = plan["capacity"]
    assert cap == 2_500_000
    ledger_per_slot = (usage["by_tag"]["soa"] + usage["by_tag"]["index"]) / cap
    assert ledger_per_slot == sum(plan["bytes_per_slot"].values()) == 47
    assert ledger_per_slot <= T_SLOT["abs"]
    assert usage["by_tag"]["soa"] == plan["soa_bytes"] == 43 * cap and usage["by_tag"]["index"] == plan["index_bytes"] == 4 * cap
    assert 47 + sum(plan["reserved_per_slot"].values()) <= 150
