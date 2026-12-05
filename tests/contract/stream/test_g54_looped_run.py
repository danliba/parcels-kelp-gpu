"""P5 G5.4 (tolerances.yaml P5.G5.4 ledger_drift, host_rss_drift, leaked_slots, restart_across_wrap, device_wide; MERGE_SPEC v1.73 SK3-SK7, v1.69 FW6; v1.77 AC7 (2)
reported only).

The SK7 scenario runs in a CHILD process of its own (scripts/g54_child.py, started through orchestra/bin/run after this process closed its context, GS2): the GPU build
on M31 in cycle mode for 32 days (crossing the wrap), 20,000 layout-(a) releases per day (640,000 ids), a lifetime kernel at age >= 10 days, capacity 275,000, outputs
every 24 h in async mode, daily execute segments, a checkpoint at t = 2,635,200 s (day 30.5, bracket (30, 0)). A second child resumes that checkpoint and runs to day 32.
One run of the pair serves every test of this file (one session = one pair; the brief allows at most two).

  SK3  ledger drift      max |ledger current_bytes - plan total| over the 33 daily samples == 0 B
  SK4  host RSS drift    B = median RSS(10..12); max over d = 10..32 of RSS(d) - B <= 100 MB and 29 * s <= 100 MB (s = least-squares slope over d = 10..32), one-sided,
                         every day 10..32 sampled (v1.73 SK4, OPEN-109 (e), D-190)
  SK5  leaked slots      the slot bookkeeping at every day boundary (_looplib.leaked_slot_violations): zero violating slots
  SK6 / FW6 restart      the resumed child's day-32 checkpoint, clock and output rows equal the first child's bit for bit (CK13 (1)-(4)); its cold loads are 30, then 0;
                         the checkpoint inside the wrap bracket stores nothing new
  device_wide            the 33 per-day cuMemGetInfo samples exist (reported only); AC7 (2): used - baseline - ledger current per day, reported

The scenario is the async scenario: the child resolves PARCELS_KELP_OUTPUT_MODE first, so a build without the Phase 5 resolver stops at once.
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _looplib as LL
import _streamlib as S
import parcels.gpu.device.interfaces as di

HERE = Path(__file__).resolve().parent
CHILD = HERE / "scripts" / "g54_child.py"
DAY = LL.DAY

T_LEDGER = S.tol("P5", "G5.4", "ledger_drift")
T_RSS = S.tol("P5", "G5.4", "host_rss_drift")
T_SLOTS = S.tol("P5", "G5.4", "leaked_slots")
T_RESTART = S.tol("P5", "G5.4", "restart_across_wrap")
T_DEVICE = S.tol("P5", "G5.4", "device_wide")


@S.cached
def sk7() -> dict:
    """The child pair: {"run": {"rc", "tail", "json"}, "resume": same or None, "dir1", "dir2"}. Host data only (JSON and file paths)."""
    d1, d2 = S.scratch("g54_run_"), S.scratch("g54_resume_")
    r1 = S.run_child(CHILD, ["--mode", "run", "--out", d1])
    j1 = LL.read_json(d1 / "result.json")
    out = {"run": {"rc": r1["rc"], "tail": r1["tail"], "json": j1}, "resume": None, "dir1": d1, "dir2": d2}
    if r1["rc"] == 0 and j1 and j1.get("done") and (d1 / "split.npz").exists():
        r2 = S.run_child(CHILD, ["--mode", "resume", "--out", d2, "--ckpt", d1 / "split.npz"])
        out["resume"] = {"rc": r2["rc"], "tail": r2["tail"], "json": LL.read_json(d2 / "result.json")}
    return out


def first() -> dict:
    """The first child's JSON, after the scenario check: a failing child is reported with its traceback."""
    r = sk7()["run"]
    j = r["json"]
    assert j is not None, f"the child wrote no result.json: {r['tail'][-1500:]}"
    assert "error" not in j, f"the SK7 child failed: {j['error'][-1800:]}"
    assert r["rc"] == 0 and j.get("done"), r["tail"][-1500:]
    return j


def second() -> dict:
    r = sk7()["resume"]
    assert r is not None, "the resuming child was not started (the first child did not finish or wrote no checkpoint)"
    j = r["json"]
    assert j is not None, f"the resuming child wrote no result.json: {r['tail'][-1500:]}"
    assert "error" not in j, f"the resuming child failed: {j['error'][-1800:]}"
    assert r["rc"] == 0 and j.get("done"), r["tail"][-1500:]
    return j


# ------------------------------------------------------------------------------------------------------------- the tolerance entries and the checks themselves
def test_the_tolerance_entries_are_exact_where_the_contract_says_exact():
    for t in (T_LEDGER, T_SLOTS, T_RESTART):
        assert not S.exact_entry_problems(t), S.exact_entry_problems(t)
    assert T_RSS["abs"] == 100000000 and T_RSS["rel"] == 0
    assert T_DEVICE["metric"].startswith("reported only")


def test_sk7_the_scenario_constants_follow_from_the_contract():
    assert LL.sk7_capacity() == LL.SK7["capacity"] == 275000
    rel = np.repeat(np.arange(LL.SK7["days"]) * DAY, LL.SK7["per_day"])
    assert di.season_capacity(rel, LL.SK7["lifetime_days"] * DAY, LL.DT) == 275000
    ends = LL.segment_ends()
    assert ends[-1] == 32 * DAY == 2764800.0 and int(ends[-1] / LL.DT) == 2304 and LL.SK7["split_s"] in ends
    assert [LL.day_of(e) for e in ends if LL.is_day_boundary(e)] == list(range(33))


def _sample(day, ledger=1000, rss=10**9, retired=0, deleted=0, next_id=640000, active=40000, retired_old=0):
    cap = 275000
    return dict(day=day, t=day * DAY, ledger_current=ledger, rss_bytes=rss, lookahead_steps=72, dt=1200.0, step_next=1 if day == 0 else day * 72, capacity=cap, n_other_state=0, next_id=next_id,
                dup_ids=0, ids_out_of_range=0, free_with_id=0, live_deleted=0, retired_not_deleted=0, deleted_cum=deleted, retired_old=retired_old,
                counts=[cap - active - retired, 0, active, retired])


def test_the_checks_report_planted_violations_and_pass_clean_data():
    assert LL.ledger_drift([_sample(0), _sample(1)], 1000) == 0
    assert LL.ledger_drift([_sample(0), _sample(1, ledger=1000 + 4096)], 1000) == 4096
    assert LL.ledger_drift([_sample(0), _sample(1, ledger=1000 - 8)], 1000) == 8
    ok = [_sample(d, rss=10**9 + d * 1000) for d in range(33)]
    assert max(LL.rss_drift(ok)) == 29000 and len(LL.rss_drift(ok)) == 30
    bad = [_sample(d, rss=10**9 + (d >= 20) * 150_000_000) for d in range(33)]
    assert max(LL.rss_drift(bad)) == 150_000_000
    assert LL.rss_drift([_sample(d) for d in (0, 1, 2)]) == [], "no day-3 sample: no drift can be computed"
    # SK4 (v1.73, OPEN-109 (e)): B = median RSS(10..12); max part and slope part over d = 10..32; planted 33-day lists (MB = 10^6 B)
    lim, mb = T_RSS["abs"], 1_000_000

    def sk4(rss_of_day):
        smp = [_sample(d, rss=int(rss_of_day(d))) for d in range(33)]
        b = LL.rss_baseline(smp)
        if LL.rss_missing_days(smp) or b is None:
            return dict(missing=LL.rss_missing_days(smp), b=b, part=None, rise=None, ok=False)
        part, rise = max(LL.rss_drift(smp, d0=10, base=b)), 29 * LL.rss_slope(smp)
        return dict(missing=[], b=b, part=part, rise=rise, ok=part <= lim and rise <= lim)

    flat = sk4(lambda d: 10**9)
    assert flat["ok"] and flat["part"] == 0 and flat["rise"] == 0 and flat["b"] == 10**9
    ramp = sk4(lambda d: 10**9 + 100 * mb * min(max(d - 3, 0), 7) / 7)               # a 100 MB rise over days 3-10: B absorbs it
    assert ramp["ok"] and ramp["part"] == 0 and ramp["b"] == 10**9 + 100 * mb, ramp
    step116 = sk4(lambda d: 10**9 + (d >= 30) * 116_400_000)                          # a leaked pair of records from day 30
    assert not step116["ok"] and step116["part"] == 116_400_000 > lim, step116
    step58 = sk4(lambda d: 10**9 + (d >= 30) * 58_200_000)                            # one leaked record: passes both parts
    assert step58["ok"] and step58["part"] == 58_200_000 and step58["rise"] < lim, step58
    rate = sk4(lambda d: 10**9 + 4 * mb * max(d - 10, 0))                             # 4 MB/day from day 10: max part 84 MB passes, slope part 116 MB fails
    assert rate["b"] == 10**9 + 4 * mb and rate["part"] == 84 * mb <= lim, rate
    assert abs(rate["rise"] - 116 * mb) < 1.0 and rate["rise"] > lim and not rate["ok"], rate
    peak101 = sk4(lambda d: 10**9 + (d == 20) * 101 * mb)                             # a one-day peak of 101 MB on day 20
    assert not peak101["ok"] and peak101["part"] == 101 * mb, peak101
    peak50 = sk4(lambda d: 10**9 + (d == 11) * 50 * mb)                               # a peak on one baseline day does not move the median
    assert peak50["b"] == 10**9 and peak50["ok"], peak50
    gap = [_sample(d, rss=10**9) for d in range(33) if d != 11]                       # day 11 missing: fails, naming the day
    assert LL.rss_missing_days(gap) == [11] and LL.rss_baseline(gap) is None and LL.rss_slope(gap) is None
    assert LL.rss_missing_days(ok) == [] and LL.rss_missing_days(ok[:30]) == [30, 31, 32]
    assert LL.rss_baseline([_sample(d, rss=r) for d, r in ((10, 5), (11, 9), (12, 7))]) == 7, "the middle one of three, no averaging"
    assert LL.leaked_slot_violations([_sample(1, active=20000, deleted=20000)]) == []
    plants = {
        "(1) counts": dict(counts=[1, 0, 0, 0]),
        "(1) other state": dict(n_other_state=2),
        "(2) dup": dict(dup_ids=1),
        "(2) range": dict(ids_out_of_range=1),
        "(2) free": dict(free_with_id=3),
        "(2) live deleted": dict(live_deleted=1),
        "(2) retired not deleted": dict(retired_not_deleted=1),
        "(3) retired > deletions": dict(counts=[275000 - 40000 - 5, 0, 40000, 5], deleted_cum=0, next_id=40000),
        "(5) active + pending": dict(counts=[275000 - 39999, 0, 39999, 0], next_id=40000),
        "(5) schedule": dict(deleted_cum=5),
    }
    missed = []
    for name, kw in plants.items():
        s = _sample(1, active=40000)
        s.update(kw)
        s["deleted_cum"] = kw.get("deleted_cum", 0)
        if not LL.leaked_slot_violations([s]):
            missed.append(name)
    assert not missed, missed


def test_sk5_the_room_rule_and_the_sweep_forms_of_3_and_4_report_planted_violations():
    """D-176 (3): a write needed room iff it wrote more particles than n_FREE at the previous sample; then (4) no RETIRED slot holds an id deleted before it and (3)
    n_RETIRED <= the deletions made since."""
    tight = _sample(1, active=270000, deleted=0)                   # n_FREE = 5000 at sample 1; sample 2's write adds day 2's 20,000 particles
    s2 = _sample(2, active=265000, deleted=25000, retired=5000, next_id=640000)
    s2["counts"] = [275000 - 265000 - 5000, 0, 265000, 5000]
    roomy = [_sample(0, active=40000), _sample(1, active=40000)]
    assert LL.room_writes(roomy) == [] and LL.room_writes([_sample(0), tight, s2]) == [2], LL.room_writes([_sample(0), tight, s2])
    assert LL.room_writes([_sample(0, active=275000 - 5), _sample(1, active=275000 - 5)]) == []
    ok = LL.leaked_slot_violations([_sample(0), tight, s2])
    assert not [p for p in ok if "(3)" in p or "(4)" in p], ok
    unswept = dict(s2, retired_old=3)
    assert [p for p in LL.leaked_slot_violations([_sample(0), tight, unswept]) if "(4)" in p], "a RETIRED slot holding an id deleted before a room-needing write is a leak"
    # (3): after the sweeping write at sample 2 only the deletions after sample 1 can be RETIRED (deleted_cum 25,000 at sample 2, 0 at sample 1)
    too_many = dict(s2, deleted_cum=4000)
    too_many["counts"] = [275000 - 265000 - 5000, 0, 265000, 5000]
    assert [p for p in LL.leaked_slot_violations([_sample(0), tight, too_many]) if "(3)" in p]
    old_proxy_would_pass = [dict(tight, deleted_cum=100000), dict(s2, deleted_cum=104000)]    # 5000 RETIRED <= 104000 - 0 under the old proxy; 4000 deletions since the sweep
    assert [p for p in LL.leaked_slot_violations([_sample(0)] + old_proxy_would_pass) if "(3)" in p]


def test_the_checkpoint_and_table_comparisons_report_planted_differences(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    a, b, c = tmp_path / "a.parquet", tmp_path / "b.parquet", tmp_path / "c.parquet"
    for p, x in ((a, 1.0), (b, 1.0), (c, np.nextafter(1.0, 2.0))):
        pq.write_table(pa.table({"t": np.zeros(2), "x": np.array([x, 2.0])}), str(p))
    assert LL.table_problems(a, b) == [] and LL.table_problems(a, c)


def test_the_slot_facts_of_a_planted_soa_are_counted():
    class Soa:
        slot_state = np.array([0, 1, 2, 2, 3, 3, 2, 0], np.uint8)
        particle_id = np.array([-1, 5, 6, 6, 7, 99, 8, 3], np.int64)
    f = LL.slot_facts(Soa, np.array([7, 8, 42]), next_id=10)
    assert f["counts"] == [2, 1, 3, 2] and f["dup_ids"] == 1 and f["ids_out_of_range"] == 1 and f["free_with_id"] == 1
    assert f["live_deleted"] == 1 and f["retired_not_deleted"] == 1 and f["deleted_cum"] == 3
    assert f["retired_old"] == 0
    g = LL.slot_facts(Soa, np.array([7, 8, 42]), next_id=10, deleted_prev_ids=np.array([7, 42]))
    assert g["retired_old"] == 1, "RETIRED slot ids 7 and 8; only 7 was deleted at the previous sample"


# ------------------------------------------------------------------------------------------------------------- SK7 and the run itself
def test_sk7_the_child_ran_the_async_cycle_mode_scenario_to_day_32():
    j = first()
    assert j["device"] == "cuda" and j["output_mode_resolved"] == "async"
    assert j["plan"]["capacity"] == 275000 and j["plan"]["capacity_source"] == "environment", j["plan"]
    assert j["plan"]["staging_bytes"] == 0, "the plan holds device staging bytes (AO3: none)"
    fc = j["final_clock"]
    assert fc["t"] == 32 * DAY and fc["step_next"] == 2304 and fc["next_id"] == LL.N_RELEASED, fc
    assert [s["day"] for s in j["samples"]] == list(range(33)), [s["day"] for s in j["samples"]]
    assert j["output_stats"]["mode"] == "async" and j["output_stats"]["writes"] > 0
    assert j["prefetch"]["missing"] == 0


def test_sk7_the_run_crossed_the_wrap_and_churned_slots():
    j = first()
    loads = j["loads"]
    assert 30 in loads, loads
    assert 0 in loads[loads.index(30) + 1:], f"record 0 is not loaded after record 30 (the cycle wrap): {loads}"
    assert max(s["counts"][LL.RETIRED] for s in j["samples"]) > 0 and j["deleted_total"] > 0, "the lifetime kernel never retired a slot: nothing churned"
    assert 0 < j["deleted_total"] <= LL.N_RELEASED


# ------------------------------------------------------------------------------------------------------------- SK3
def test_sk3_the_ledger_equals_the_plan_total_at_every_day_boundary(record_property):
    j = first()
    plan_total = j["plan"]["total_bytes"]
    drift = LL.ledger_drift(j["samples"], plan_total)
    record_property("plan_total_bytes", plan_total)
    record_property("max_abs_ledger_drift_bytes", drift)
    assert len(j["samples"]) == 33
    assert drift == T_LEDGER["abs"] == 0, [(s["day"], s["ledger_current"] - plan_total) for s in j["samples"] if s["ledger_current"] != plan_total][:6]


# ------------------------------------------------------------------------------------------------------------- SK4
def test_sk4_host_rss_stays_within_the_tolerance_of_the_day_10_to_12_baseline_and_its_slope_is_bounded(record_property):
    j = first()
    smp = j["samples"]
    by_day = [(s["day"], int(s["rss_bytes"])) for s in smp]
    missing = LL.rss_missing_days(smp)
    assert missing == [], f"no RSS sample on days {missing} (SK4 needs every day 10 .. 32): all samples {by_day}"
    b = LL.rss_baseline(smp)
    part = max(LL.rss_drift(smp, d0=10, base=b))
    s = LL.rss_slope(smp)
    rise = 29 * s
    old = LL.rss_drift(smp, d0=3)
    record_property("rss_by_day_bytes", [r for _, r in by_day])
    record_property("rss_baseline_bytes", b)
    record_property("max_rss_drift_from_baseline_bytes", part)
    record_property("rss_slope_bytes_per_day", s)
    record_property("rss_fitted_rise_bytes", rise)
    record_property("max_rss_drift_bytes", max(old) if old else None)
    record_property("rss_day3_bytes", [r for d, r in by_day if d == 3][0] if any(d == 3 for d, _ in by_day) else None)
    assert part <= T_RSS["abs"], f"host RSS exceeds the baseline B = {b} B by {part} B (limit {T_RSS['abs']} B): {by_day}"
    assert rise <= T_RSS["abs"], f"host RSS fitted rise 29 * s = {rise:.0f} B (s = {s:.0f} B/day; limit {T_RSS['abs']} B): {by_day}"


# ------------------------------------------------------------------------------------------------------------- SK5
def test_sk5_no_leaked_slots_at_any_day_boundary(record_property):
    j = first()
    problems = LL.leaked_slot_violations(j["samples"])
    room = LL.room_writes(j["samples"])
    record_property("n_violations", len(problems))
    record_property("days_whose_write_needed_room", room)
    assert room, "no release write of the run needed room: SK5 (4) is not exercised (v1.73 SK5 non-vacuity; the scenario or the run is wrong)"
    record_property("max_retired", max(s["counts"][LL.RETIRED] for s in j["samples"]))
    assert len(problems) == T_SLOTS["abs"] == 0, problems[:8]


# ------------------------------------------------------------------------------------------------------------- SK6 / FW6
def test_sk6_the_resumed_child_cold_loads_the_wrap_bracket_records_30_then_0():
    j = second()
    assert j["clock_at_resume"]["t"] == LL.SK7["split_s"], j["clock_at_resume"]
    assert j["loads_after_first_segment"][:2] == [30, 0], j["loads_after_first_segment"]


def test_sk6_the_resumed_runs_day_32_state_equals_the_unbroken_runs_bit_for_bit(record_property):
    first()
    j2 = second()
    d = sk7()
    problems = LL.checkpoint_problems(d["dir1"] / "final.npz", d["dir2"] / "final.npz")
    record_property("n_problems", len(problems))
    assert j2["final_clock"]["t"] == 32 * DAY
    assert not problems, problems[:8]


def test_sk6_the_output_rows_after_the_split_equal_the_unbroken_runs(record_property):
    first()
    second()
    d = sk7()
    names = [f"seg_{int(e)}.parquet" for e in LL.segment_ends() if e > LL.SK7["split_s"]]
    assert len(names) == 2
    problems = []
    for n in names:
        assert (d["dir1"] / n).exists() and (d["dir2"] / n).exists(), n
        problems += [f"{n}: {p}" for p in LL.table_problems(d["dir1"] / n, d["dir2"] / n)]
    record_property("n_files", len(names))
    assert not problems, problems[:8]


def test_fw6_a_checkpoint_inside_the_wrap_bracket_stores_t_and_file_times_and_nothing_new():
    first()
    import parcels.kelp.io.interfaces as kio
    d = sk7()
    ck = kio.read_checkpoint(d["dir1"] / "split.npz")
    assert ck.clock.t == LL.SK7["split_s"] and ck.clock.step_next == int(LL.SK7["split_s"] / LL.DT)
    assert np.array_equal(np.asarray(ck.file_times), np.arange(31) * DAY), "file_times is the 31 daily records"
    with np.load(d["dir1"] / "split.npz", allow_pickle=False) as a, np.load(d["dir1"] / "day3.npz", allow_pickle=False) as b:
        assert sorted(a.files) == sorted(b.files), sorted(set(a.files) ^ set(b.files))
        ma, mb = json.loads(str(a["meta"])), json.loads(str(b["meta"]))
    assert sorted(ma) == sorted(mb), f"the checkpoint meta keys differ inside and outside the bracket: {sorted(set(ma) ^ set(mb))}"


# ------------------------------------------------------------------------------------------------------------- device_wide and AC7 (2)
def test_device_wide_the_33_daily_samples_exist_and_ac7_2_is_reported(record_property):
    j = first()
    base = j["device_wide_baseline"]
    assert len(j["samples"]) == 33 and all(isinstance(s["device_used"], int) and s["device_used"] > 0 for s in j["samples"])
    gaps = [s["device_used"] - base - s["ledger_current"] for s in j["samples"]]
    record_property("device_wide_baseline_bytes", base)
    record_property("ac7_2_gap_by_day_bytes", gaps)
    record_property("ac7_2_gap_max_minus_min_bytes", max(gaps) - min(gaps))
