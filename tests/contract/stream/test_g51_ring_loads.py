"""G5.1 ring_loads_m31 (tolerances.yaml P5.G5.1 ring_loads_m31; MERGE_SPEC v1.70 RW1, RW4, v1.69 FW3, FW5, v1.50 RT2-RT8). Exact: abs 0, rel 0; missing == 0.

`PrefetchStats.loads` (the record load order) of two GPU runs of the p0 golden 10k release set on M31, each at ring depth 4 (the default plan) and depth 3 (the plan
monkeypatched as RR4, tests/contract/gpu/_g42lib.ring_depth_three):
  (i)  cycle mode, day 28 -> 34 (t = 2,419,200 -> 2,937,600 s, 432 steps, crossing the wrap bracket (30, 0));
  (ii) stop mode, backward, day 12 -> 8 (dt = -1200 s, 288 steps).
Reference: fixture F-W's recorded CPU record-build order, READ from ~/data/golden/p5x/cpu_wrap_fixw/<run>/records_order.json (F-W2; the file is W-independent, sha256 equal to F-W's) (never a list written here), optionally
followed by exactly RT3's one next record (the lookahead, the record after the last bracket's; never part of F-W's order). missing == 0; Counter(loads) ==
kelp_record_builds (RT8); no record is loaded twice (no record is needed again within these runs, so a second load is a ring defect, RT2); the plan of each run has
the depth asked for. RW4: the backward run's final state at depth 3 equals depth 4 bit for bit (RT7; the cycle run's depth identity is in test_g51_trajectory_wrap).
The runs are the same ones test_g51_trajectory_wrap uses (one GPU run per case and depth for the session; _streamlib.m31_run).
"""
import pytest

import p2lib
import _streamlib as S

RUNS = [("cycle", 4), ("cycle", 3), ("backward", 4), ("backward", 3)]
IDS = [f"{c}-depth{d}" for c, d in RUNS]


def _steps(case: str) -> int:
    c = S.CASES[case]
    return int(round(abs(c["runtime"]) / abs(c["dt"])))


def test_the_tolerance_entry_is_exact():
    assert not S.exact_entry_problems(S.tol("P5", "G5.1", "ring_loads_m31")), S.exact_entry_problems(S.tol("P5", "G5.1", "ring_loads_m31"))


@pytest.mark.parametrize("case", ["cycle", "backward"])
def test_the_fixture_describes_the_run_it_is_compared_with(case):
    f = S.fw(case)["order"]
    c = S.CASES[case]
    assert f["case"] == c["dir"] and f["on_exhausted"] == c["on_exhausted"]
    assert (f["t_start_s"], f["dt_s"], f["runtime_s"], f["n_particles"], f["steps"]) == (c["t0"], c["dt"], c["runtime"], p2lib.N_PART, _steps(case))
    order = f["records_in_build_order"]
    assert len(order) == len(set(order)) and all(v == 1 for v in f["builds_per_record"].values()), "F-W built each record once"
    assert sorted(int(k) for k in f["kelp_record_builds_sorted"]) == sorted(order)


def test_fw3_fw5_the_cpu_order_of_the_cycle_run_crosses_the_wrap_from_record_30_to_record_0():
    order = S.fw("cycle")["order"]["records_in_build_order"]
    assert S.M31_NREC - 1 in order and 0 in order, order
    assert order.index(0) == order.index(S.M31_NREC - 1) + 1, f"the record index wraps 30 -> 0 (FW3, FW5): {order}"


@pytest.mark.parametrize("case,depth", RUNS, ids=IDS)
def test_rw1_loads_equal_f_w_order_plus_at_most_rt3_next_record(case, depth, record_property):
    run = S.m31_run(case, depth)
    c = S.CASES[case]
    ref = S.fw(case)["order"]["records_in_build_order"]
    look = S.next_record_after(c["t0"], c["dt"], _steps(case), c["on_exhausted"])
    record_property("loads", list(run["loads"]))
    record_property("fw_order", list(ref))
    record_property("rt3_next_record", look)
    assert run["device"] == "cuda"
    assert run["plan_depth"] == depth, f"the run's plan has ring depth {run['plan_depth']}, not {depth}"
    assert run["steps"] == _steps(case), f"the run took {run['steps']} steps"
    probs = S.loads_problems(run["loads"], ref, look, builds=run["builds"], missing=run["missing"])
    assert not probs, probs


@pytest.mark.parametrize("case", ["cycle", "backward"])
def test_rw1_the_two_depths_load_the_same_records_in_the_same_order_up_to_the_optional_lookahead(case):
    """RT3's lookahead record is optional (RW1: "optionally followed by exactly RT3's one next record"), so the two depths may differ in it only."""
    a, b = S.m31_run(case, 4), S.m31_run(case, 3)
    n = len(S.fw(case)["order"]["records_in_build_order"])
    assert a["loads"][:n] == b["loads"][:n] and len(a["loads"]) - n <= 1 and len(b["loads"]) - n <= 1, f"depth 4 loads {a['loads']}, depth 3 loads {b['loads']}"


def test_rw4_the_backward_run_at_depth_3_equals_depth_4_bit_for_bit_in_state_and_output_rows():
    a, b = S.m31_run("backward", 4), S.m31_run("backward", 3)
    assert not S.final_state_problems(a["final"], b["final"]), S.final_state_problems(a["final"], b["final"])
    times = S.fw("backward")["order"]["parquet_times_s"]
    ra, rb = S.rows_by_time(a["rows"], p2lib.N_PART, times), S.rows_by_time(b["rows"], p2lib.N_PART, times)
    assert ra["present"].all() and rb["present"].all()
    assert not S.identical_rows_problems(ra, rb, times), S.identical_rows_problems(ra, rb, times)


# ------------------------------------------------------------------------------------------------------------- the comparison can fail
def test_the_loads_comparison_reports_each_planted_defect():
    ref = S.fw("cycle")["order"]["records_in_build_order"]
    nxt = S.next_record_after(S.CASES["cycle"]["t0"], DT_CYCLE, 432, "cycle")
    good = list(ref) + [nxt]
    assert not S.loads_problems(good, ref, nxt, builds={r: 1 for r in good}), "the control: F-W's order plus RT3's next record passes"
    assert not S.loads_problems(ref, ref, nxt, builds={r: 1 for r in ref}), "F-W's order alone passes"
    plants = {
        "swapped order": ([ref[1], ref[0]] + ref[2:], "do not start"),
        "a record loaded twice": (ref + [ref[0]], "more than once"),
        "two extra records": (ref + [nxt, nxt + 1], "extra loads"),
        "wrong lookahead": (ref + [nxt + 5], "not RT3's next record"),
        "a record missing": (ref[:-1], "do not start"),
    }
    missed = [name for name, (loads, word) in plants.items() if not any(word in p for p in S.loads_problems(loads, ref, nxt))]
    assert not missed, f"plantings not reported: {missed}"
    assert any("missing == 3" in p for p in S.loads_problems(ref, ref, nxt, missing=3))
    assert any("RT8" in p for p in S.loads_problems(ref, ref, nxt, builds={ref[0]: 2}))


DT_CYCLE = S.CASES["cycle"]["dt"]
