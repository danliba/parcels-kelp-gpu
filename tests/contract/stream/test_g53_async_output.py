"""P5 G5.3 async_equals_sync (tolerances.yaml P5.G5.3 async_equals_sync; MERGE_SPEC v1.72 AO1, AO3, AO4, AO5, AO8). Exact: abs 0, rel 0, NaN by bit pattern;
metadata and row-group count equal.

Two cases (see _asynclib.py): (i) W10, 1 day, the p0 10k set, outputs every 4 h (7 writes); (ii) M31, 3 days, 3000 particles released daily with a 1-day
lifetime kernel, outputs every 1200 s (217 writes). Each runs with PARCELS_KELP_OUTPUT_MODE = sync, = async and = async with the writer delayed 1 s per write
(pyarrow's ParquetWriter.write_table patched, _asynclib.writer_patch). A comparison of two modes is only meaningful if the modes are what they claim, so every
file test first checks that the run resolved its mode (AO2) and that the set's OutputStats (AO8) carry it.

  AO1  the async file equals the sync file (columns, types, schema and field metadata, row groups, values), also with the delayed writer and with deletions
  AO3  one daemon writer thread "parcels-kelp-writer" does every write of an async run, none in a sync run; the plan's staging_bytes is 0; bytes staged
  AO4  row groups in output-time order; at most STAGING_BUFFERS writes pending; the delayed writer causes back-pressure; the file is complete when execute returns
  AO5  with a lifetime kernel and a delayed writer the deleted particles' last rows equal the sync run's
  AO8  OutputStats: writes == row groups, rows, write_s per write, overlap_s, back-pressure counters; the accessor raises for a set that never wrote
"""
import numpy as np
import pytest

import p2lib
import _asynclib as A
import _streamlib as S
import parcels.gpu.stream.interfaces as si

T = S.tol("P5", "G5.3", "async_equals_sync")
PAIRS = [(c, m) for c in ("i", "ii") for m in ("async", "async_delayed")]
PAIR_IDS = [f"{c}-{m}" for c, m in PAIRS]


def _ok(case, mode):
    """The run of (case, mode) whose mode has been verified: resolved (AO2) and reported by OutputStats (AO8). Returns the run; the assertion messages name it."""
    r = A.run(case, mode)
    assert r["device"] == "cuda"
    assert r["resolved"] == A.mode_value(mode), f"the environment {A.env_name()}={A.mode_value(mode)!r} resolved to {r['resolved']!r}"
    assert r["stats"]["mode"] == A.mode_value(mode), f"OutputStats.mode {r['stats']['mode']!r} for a run of mode {mode}"
    return r


# ------------------------------------------------------------------------------------------------------------- the entry and the comparison itself
def test_the_tolerance_entry_is_exact():
    assert not S.exact_entry_problems(T), S.exact_entry_problems(T)
    assert T["metric"].startswith("exact") and "metadata and row-group count equal" in T["metric"]


def test_the_file_comparison_names_every_planted_difference(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    def write(path, x, meta=None, groups=2, field_meta=None, id_type=pa.int64()):
        f = pa.field("x", pa.float32(), metadata=field_meta)
        schema = pa.schema([pa.field("t", pa.float64()), f, pa.field("particle_id", id_type)], metadata=meta)
        with pq.ParquetWriter(str(path), schema) as w:
            for g in range(groups):
                w.write_table(pa.table({"t": np.full(3, float(g)), "x": x.astype(np.float32), "particle_id": np.arange(3).astype(id_type.to_pandas_dtype())},
                                       schema=schema))

    x = np.array([1.0, np.nan, 3.0], np.float32)
    base = tmp_path / "base.parquet"
    write(base, x, meta={"k": "v"})
    same = tmp_path / "same.parquet"
    write(same, x, meta={"k": "v"})
    assert A.file_problems(same, base) == []
    cases = {
        "one ulp": dict(x=np.nextafter(x, np.float32(10.0)), key="values differ"),
        "nan pattern": dict(x=np.array([1.0, np.nan, 3.0], np.float32).view(np.uint32).__ior__(np.array([0, 1, 0], np.uint32)).view(np.float32),
                            key="values differ"),
        "schema metadata": dict(x=x, meta={"k": "w"}, key="schema metadata differs"),
        "field metadata": dict(x=x, meta={"k": "v"}, field_meta={"units": "m"}, key="field metadata of x"),
        "row groups": dict(x=x, meta={"k": "v"}, groups=3, key="row-group count"),
        "arrow type": dict(x=x, meta={"k": "v"}, id_type=pa.int32(), key="Arrow type of particle_id"),
    }
    missed = []
    for name, kw in cases.items():
        p = tmp_path / f"{name.replace(' ', '_')}.parquet"
        key = kw.pop("key")
        kw.setdefault("meta", {"k": "v"})
        write(p, **kw)
        found = A.file_problems(p, base)
        if not any(key in f for f in found):
            missed.append((name, found))
    assert not missed, missed


# ------------------------------------------------------------------------------------------------------------- AO1
@pytest.mark.parametrize("case,mode", PAIRS, ids=PAIR_IDS)
def test_ao1_the_async_file_equals_the_sync_file(case, mode, record_property):
    sync, asy = _ok(case, "sync"), _ok(case, mode)
    c = A.CASES[case]
    problems = A.file_problems(asy["path"], sync["path"], mode, "sync")
    record_property("n_problems", len(problems))
    assert not problems, problems
    groups = A.groups(sync["path"])
    assert len(groups) == c["writes"], f"the sync file has {len(groups)} row groups, the contract's horizon is {c['writes']} writes"
    assert asy["stats"]["writes"] == len(groups) == asy["groups_at_return"]


def test_ao1_the_lifetime_kernel_deleted_particles_so_that_the_deletion_case_is_not_vacuous():
    sync = _ok("ii", "sync")
    gs = A.groups(sync["path"])
    ids_ever = np.unique(np.concatenate([g["particle_id"] for g in gs]))
    assert len(ids_ever) == 3 * A.CASES["ii"]["per_day"], f"{len(ids_ever)} distinct ids in the file"
    assert len(gs[-1]["particle_id"]) < len(ids_ever), "the last write holds every particle ever released: nothing was deleted"
    last_t = (len(gs) - 1) * A.CASES["ii"]["outputdt"]
    last = A.last_rows_by_id(sync["path"])
    assert (last["t"] < last_t).any(), "no particle's last row is before the final output time: nothing was deleted"


# ------------------------------------------------------------------------------------------------------------- AO3
@pytest.mark.parametrize("case", ["i", "ii"])
def test_ao3_one_daemon_writer_thread_does_every_write_of_an_async_run(case):
    r = _ok(case, "async")
    first = int(A.CASES[case]["outputdt"] // A.DT)             # the steps after the first output interval: the thread exists by then
    names, daemon = r["names"][first:], r["daemon"][first:]
    assert names, "the probe kernel was not called after the first output interval"
    counts = sorted({n.count(A.WRITER_THREAD) for n in names})
    assert counts == [1], f"threads named {A.WRITER_THREAD} at the steps after the first write: counts {counts}"
    assert all(d == [True] for d in daemon), f"the writer thread's daemon flag: {sorted({tuple(d) for d in daemon})}"
    threads = {c["thread"] for c in r["calls"]}
    assert threads == {A.WRITER_THREAD}, f"row groups were written by threads {sorted(threads)}"
    assert len(r["calls"]) == A.CASES[case]["writes"]


@pytest.mark.parametrize("case", ["i", "ii"])
def test_ao3_a_sync_run_makes_every_write_on_the_main_thread_and_stages_nothing(case):
    r = _ok(case, "sync")
    assert all(A.WRITER_THREAD not in names for names in r["names"])
    assert {c["thread"] for c in r["calls"]} == {"MainThread"}, sorted({c["thread"] for c in r["calls"]})
    assert r["stats"]["bytes_staged"] == 0 and r["stats"]["overlap_s"] == 0.0


@pytest.mark.parametrize("case,mode", PAIRS, ids=PAIR_IDS)
def test_ao3_the_plan_has_no_device_staging_bytes(case, mode):
    assert _ok(case, mode)["plan_staging_bytes"] == 0


def test_ao3_bytes_staged_are_30_bytes_per_row_with_the_default_particle():
    r = _ok("i", "async")
    st = r["stats"]
    assert st["rows"] > 0
    assert st["bytes_staged"] == A.BYTES_PER_ROW_DEFAULT_PARTICLE * st["rows"], (st["bytes_staged"], st["rows"])


# ------------------------------------------------------------------------------------------------------------- AO4
@pytest.mark.parametrize("case,mode", PAIRS, ids=PAIR_IDS)
def test_ao4_row_groups_are_in_output_time_order_one_time_each(case, mode):
    r = _ok(case, mode)
    c = A.CASES[case]
    gs = A.groups(r["path"])
    times = [np.unique(g["t"]) for g in gs]                    # a group whose particles were all deleted holds no rows (and so no time to read)
    assert all(len(t) <= 1 for t in times), "a row group holds rows of more than one output time"
    got = [(k, float(t[0])) for k, t in enumerate(times) if len(t)]
    assert got == [(k, k * c["outputdt"]) for k in range(c["writes"]) if len(times[k])], got[:8]


@pytest.mark.parametrize("case,mode", [(c, m) for c in ("i", "ii") for m in ("sync", "async")], ids=[f"{c}-{m}" for c in ("i", "ii") for m in ("sync", "async")])
def test_ao4_every_write_is_exactly_one_write_table_call_on_the_files_writer_and_no_other_write_path_is_used(case, mode):
    r = _ok(case, mode)
    rows = [len(g["t"]) for g in A.groups(r["path"])]
    thread = "MainThread" if mode == "sync" else A.WRITER_THREAD
    problems = A.write_call_problems(r["calls"], r["others"], rows, thread)
    assert not problems, problems


def test_ao4_the_write_call_check_reports_planted_violations():
    ok = [{"n": k + 1, "thread": "T", "writer": 7, "writer_type": "ParquetWriter", "rows": 5 + k} for k in range(3)]
    rows = [5, 6, 7]
    assert A.write_call_problems(ok, [], rows, "T") == []
    planted = {
        "two calls for one write": (ok + [dict(ok[-1], n=4)], [], rows, "calls for"),
        "a missing call": (ok[:2], [], rows, "calls for"),
        "two writer instances": ([ok[0], dict(ok[1], writer=8), ok[2]], [], rows, "instances"),
        "wrong order of rows": ([dict(ok[0], rows=6), dict(ok[1], rows=5), ok[2]], [], rows, "row count"),
        "wrong thread": ([ok[0], dict(ok[1], thread="U"), ok[2]], [], rows, "threads"),
        "another write path": (ok, ["ParquetWriter.write_batch"], rows, "other write paths"),
    }
    missed = [name for name, (c, o, r, key) in planted.items() if not any(key in p for p in A.write_call_problems(c, o, r, "T"))]
    assert not missed, missed


@pytest.mark.parametrize("case", ["i", "ii"])
def test_ao4_at_most_two_writes_are_pending_and_the_delayed_writer_causes_back_pressure(case):
    r = _ok(case, "async_delayed")
    st = r["stats"]
    assert max(r["pending"]) <= A.staging_buffers(), f"{max(r['pending'])} writes pending at once (buffers: {A.staging_buffers()})"
    assert st["backpressure_count"] > 0 and st["backpressure_s"] > 0.0, (st["backpressure_count"], st["backpressure_s"])
    assert r["n_probe_calls"] == A.CASES[case]["steps"], f"the probe kernel was called {r['n_probe_calls']} times"


@pytest.mark.parametrize("case,mode", PAIRS, ids=PAIR_IDS)
def test_ao4_the_file_is_complete_when_execute_returns(case, mode):
    r = _ok(case, mode)
    assert r["groups_at_return"] == A.CASES[case]["writes"], f"{r['groups_at_return']} row groups readable at the return of execute"


# ------------------------------------------------------------------------------------------------------------- AO5
def test_ao5_with_deletions_and_a_delayed_writer_the_last_rows_of_deleted_particles_equal_the_sync_runs():
    sync, dly = _ok("ii", "sync"), _ok("ii", "async_delayed")
    ls, ld = A.last_rows_by_id(sync["path"]), A.last_rows_by_id(dly["path"])
    assert ls.keys() == ld.keys()
    bad = [n for n in ls if not A._same_bytes(ls[n], ld[n])]
    assert not bad, f"last rows differ in columns {bad}"
    last_t = float(ls["t"].max())
    deleted = ls["t"] < last_t
    assert deleted.sum() > 0, "no deleted particle in the sync run"
    assert A._same_bytes(ls["t"][deleted], ld["t"][deleted])


# ------------------------------------------------------------------------------------------------------------- AO8
@pytest.mark.parametrize("case,mode", PAIRS, ids=PAIR_IDS)
def test_ao8_output_stats_count_the_row_groups_the_rows_and_the_writes(case, mode):
    r = _ok(case, mode)
    st = r["stats"]
    gs = A.groups(r["path"])
    assert st["writes"] == len(gs) == A.CASES[case]["writes"]
    assert st["rows"] == sum(len(g["t"]) for g in gs)
    assert len(st["write_s"]) == st["writes"] and all(w > 0.0 for w in st["write_s"])
    assert st["backpressure_count"] >= 0 and st["backpressure_s"] >= 0.0 and st["overlap_s"] >= 0.0


@pytest.mark.parametrize("case", ["i", "ii"])
def test_ao8_a_delayed_writer_shows_in_write_s_and_overlap(case):
    st = _ok(case, "async_delayed")["stats"]
    assert all(w >= A.DELAY_S for w in st["write_s"]), min(st["write_s"])
    assert st["overlap_s"] > 0.0
    assert st["bytes_staged"] > 0


def test_ao8_the_accessor_raises_for_a_set_that_never_wrote_on_the_kelp_path():
    rel = p2lib.release_set()[:10]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with pytest.raises(ValueError):
        si.kelp_output_stats(pset)
