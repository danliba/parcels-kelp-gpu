"""Helpers of the G5.4 file (test_g54_looped_run.py) and of its child process (scripts/g54_child.py). MERGE_SPEC v1.73 SK3-SK7, v1.69 FW6, v1.68 BC2 (layout (a)),
v1.77 AC7 (2); tolerances.yaml P5.G5.4.*. Owner: test-engineer (P5-T4b). Written from the contract and the public interfaces only.

RULES (as _streamlib.py): no assert / pytest.fail here; helpers return numbers or lists of problems and the test file asserts. The functions below are PURE
(numbers in, problems out) so that the test file can exercise each check on planted data: the tests of the test.

THE SK7 SCENARIO (v1.73 SK7): GPU build, M31 in cycle mode, 32 days (t = 0 -> 2,764,800 s, 2304 steps of 1200 s), daily releases of 20,000 layout-(a) starts at
days 0 .. 31 (640,000 ids, the whole schedule in the set at creation), a user lifetime kernel deleting at age >= 10 days, PARCELS_KELP_CAPACITY = 275,000,
outputs every 24 h (async), daily execute segments with a split at t = 2,635,200 s and a checkpoint there. The first execute runs one step only, so that "day 0
after setup" can be sampled (the contract's 33 daily samples: day 0 .. day 32); the day-boundary samples are taken after each segment that ends on a day
boundary. A second child resumes the checkpoint and runs to day 32.

THE LAYOUT-(a) DRAW. bench/release_case2.py (draw_case2_starts) is a P5-I1 deliverable and does not exist yet; this module draws the starts by v1.68 BC2's rule itself
(the eligible set of bench/release.py draw_points, cell-uniform, lon / lat uniform inside the T cell, z uniform in [5, 300) m, numpy default_rng(seed)); the exact
draw order is the test's. Nothing in G5.4 depends on a particular start, only on starts being valid layout-(a) starts.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

DT = 1200.0
DAY = 86400.0
SK7 = dict(days=32, per_day=20000, lifetime_days=10, split_s=2_635_200.0, outputdt=DAY, seed=20131001, margin=0.25, capacity=275_000)
N_RELEASED = SK7["days"] * SK7["per_day"]
FREE, PENDING, ACTIVE, RETIRED = 0, 1, 2, 3


def sk7_capacity() -> int:
    """ceil(1.25 * per_day * (lifetime_days + 1)) = 275,000 (v1.63 CS1 with B1's margin), by integer arithmetic."""
    n = SK7["per_day"] * (SK7["lifetime_days"] + 1)
    return -(-5 * n // 4)


def segment_ends() -> list[float]:
    """The execute segments of the SK7 run as end times (s): one step, then days 1 .. 30, the half day to the split, then to days 31 and 32."""
    ends = [DT] + [d * DAY for d in range(1, 31)] + [SK7["split_s"], 31 * DAY, 32 * DAY]
    return [float(e) for e in ends]


def is_day_boundary(t_end: float) -> bool:
    return t_end == DT or (t_end % DAY == 0.0)


def day_of(t_end: float) -> int:
    return 0 if t_end == DT else int(round(t_end / DAY))


# ------------------------------------------------------------------------------------------------------------- the layout-(a) draw (BC2)
def draw_layout_a(n: int, seed: int = SK7["seed"]):
    """lon, lat, z (float64) of n layout-(a) starts: BC2's eligible cells, cell-uniform, lon / lat uniform inside the T cell, z uniform in [5, 300) m."""
    import xarray as xr
    import p2lib
    m = xr.open_dataset(p2lib.PERU_MESH)
    tmask = m.tmask.values.astype(int)
    e3 = m.e3t_0.values
    la, lo = m.gphit.values, m.glamt.values
    lou, lav = m.glamu.values, m.gphiv.values
    ny, nx = la.shape
    depth = (e3 * tmask).sum(axis=0)
    wet = tmask[0] > 0
    j_north = int(np.max(np.where(la.max(axis=1) <= 0.0)[0]))
    i_first = int(np.argmax(lo.min(axis=0) >= -100.0))
    elem = np.zeros((ny, nx), bool)
    elem[1:j_north + 1, i_first:nx - 1] = True
    jj, ii = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    edge = (jj >= 24) & (jj <= ny - 25) & (ii >= 24) & (ii <= nx - 25)
    elig = elem & wet & (depth > 350.0) & edge & (la <= 0.0) & (la >= -30.0) & (lo >= -100.0)
    ej, ei = np.nonzero(elig)
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(ej), n)
    u, v = rng.uniform(0.0, 1.0, n), rng.uniform(0.0, 1.0, n)
    z = rng.uniform(5.0, 300.0, n)
    j, i = ej[k], ei[k]
    lon = lou[j, i - 1] + u * (lou[j, i] - lou[j, i - 1])
    lat = lav[j - 1, i] + v * (lav[j, i] - lav[j - 1, i])
    return lon.astype(np.float64), lat.astype(np.float64), z.astype(np.float64)


# ------------------------------------------------------------------------------------------------------------- per-day facts (taken by the child)
def slot_facts(soa, deleted_ids: np.ndarray, next_id: int, deleted_prev_ids: np.ndarray | None = None) -> dict:
    """Integer facts of one kelp_state at a day boundary (SK5); `deleted_ids` = every id the lifetime kernel has deleted so far, `deleted_prev_ids` = every id it had
    deleted at the previous sample (none if None). `retired_old` = RETIRED slots holding an id deleted at or before the previous sample (SK5 (4)'s observable form)."""
    ss = np.asarray(soa.slot_state).astype(np.int64)
    pid = np.asarray(soa.particle_id).astype(np.int64)
    deleted_ids = np.asarray(deleted_ids, np.int64)
    deleted_prev = np.asarray([] if deleted_prev_ids is None else deleted_prev_ids, np.int64)
    counts = np.bincount(ss, minlength=4)[:4]
    ids = pid[ss != FREE]
    live = (ss == PENDING) | (ss == ACTIVE)
    return dict(counts=[int(c) for c in counts], capacity=int(len(ss)), n_other_state=int((ss > 3).sum()), next_id=int(next_id),
                dup_ids=int(len(ids) - len(np.unique(ids))), ids_out_of_range=int(((ids < 0) | (ids >= next_id)).sum()),
                free_with_id=int(((ss == FREE) & (pid >= 0)).sum()), live_deleted=int(np.isin(pid[live], deleted_ids).sum()),
                retired_not_deleted=int((~np.isin(pid[ss == RETIRED], deleted_ids)).sum()), deleted_cum=int(len(deleted_ids)),
                retired_old=int(np.isin(pid[ss == RETIRED], deleted_prev).sum()))


# ------------------------------------------------------------------------------------------------------------- the checks (pure)
def ledger_drift(samples: list[dict], plan_total: int) -> int:
    """SK3: max over the samples of |ledger current_bytes - plan total| (B)."""
    return max(abs(int(s["ledger_current"]) - int(plan_total)) for s in samples)


def rss_drift(samples: list[dict], d0: int = 3, base: int | None = None) -> list[int]:
    """SK4: RSS(d) - base in bytes for every sampled day d >= d0. Without `base` (the rule before v1.73's change, reported only): base = RSS(d0), and no day-d0
    sample gives []. With `base` (SK4's max part: base = B, d0 = 10): the baseline is the given integer."""
    if base is not None:
        return [int(s["rss_bytes"]) - int(base) for s in samples if s["day"] >= d0]
    ref = [s for s in samples if s["day"] == d0]
    if len(ref) != 1:
        return []
    return [int(s["rss_bytes"]) - int(ref[0]["rss_bytes"]) for s in samples if s["day"] >= d0]


def rss_missing_days(samples: list[dict], d_from: int = 10, d_to: int = 32) -> list[int]:
    """SK4: the days d_from .. d_to (inclusive) that have no sample (each must exist; a missing one fails)."""
    have = {s["day"] for s in samples}
    return [d for d in range(d_from, d_to + 1) if d not in have]


def rss_baseline(samples: list[dict], days: tuple = (10, 11, 12)) -> int | None:
    """SK4: B = the middle one of the three integers RSS(10), RSS(11), RSS(12) (no averaging); None if any of the days has no sample."""
    by = {s["day"]: int(s["rss_bytes"]) for s in samples}
    if any(d not in by for d in days):
        return None
    return sorted(by[d] for d in days)[len(days) // 2]


def rss_slope(samples: list[dict], d_from: int = 10, d_to: int = 32) -> float | None:
    """SK4: s (bytes/day) = sum (d - dbar)(RSS(d) - Rbar) / sum (d - dbar)^2 over d = d_from .. d_to (23 samples: dbar = 21, sum = 1012), float64 from the integer
    bytes; None if any day has no sample."""
    by = {s["day"]: int(s["rss_bytes"]) for s in samples}
    days = list(range(d_from, d_to + 1))
    if any(d not in by for d in days):
        return None
    x = np.array(days, np.float64)
    y = np.array([by[d] for d in days], np.float64)
    xc = x - x.mean()
    return float((xc * (y - y.mean())).sum() / (xc * xc).sum())


def written_by(s: dict, per_day: int = SK7["per_day"]) -> int:
    """The particles written into slots at sample s: those with release_step <= step_next - 1 + L (SL2: at the start of step n every queued particle with
    release_step - n <= L is written; L = lookahead_steps; release_step = d * 86400 / |dt| for the daily schedule)."""
    return per_day * sum(1 for k in range(SK7["days"]) if k * round(DAY / abs(s["dt"])) <= s["step_next"] - 1 + s["lookahead_steps"])


def room_writes(samples: list[dict], per_day: int = SK7["per_day"]) -> list[int]:
    """The days d of the samples whose release write needed room (v1.73 SK5, D-176 (3)): the particles written between sample d - 1 and sample d (by SL2, from the
    samples' step_next) exceed n_FREE at sample d - 1. Nothing changes a slot between two execute calls (SL11), so the write happens at the first step after
    sample d - 1 with the slots as sample d - 1 shows them. Before the first sample every slot is FREE."""
    out, prev_written, prev_free = [], 0, None
    for s in samples:
        w = written_by(s, per_day)
        free = s["capacity"] if prev_free is None else prev_free
        if w - prev_written > free:
            out.append(s["day"])
        prev_written, prev_free = w, s["counts"][FREE]
    return out


def leaked_slot_violations(samples: list[dict], per_day: int = SK7["per_day"]) -> list[str]:
    """SK5 (1)-(5) over the day samples (each holds the `slot_facts` plus day, t, lookahead_steps, dt, step_next). Returns one problem string per violated check and
    day. Observable forms as v1.73 SK5 states them (clarified 2026-12-03, P5-T1k, D-176 (3)); a write needed room iff `room_writes` says so.
    (1) the four state counts sum to capacity and no slot holds another state value;
    (2) every non-FREE slot holds an id in [0, next_id), no id in two slots, no FREE slot holds an id, no PENDING / ACTIVE slot holds a deleted id, every RETIRED slot
        holds a deleted id;
    (3) n_RETIRED <= the deletions since the sweep: from the last sample d' <= d whose write needed room, the deletions made after sample d' - 1 (all deletions of
        the run if there is none): a sweep frees every RETIRED slot (AO5), so nothing deleted before it can still be RETIRED;
    (4) at a sample whose write needed room, no RETIRED slot holds an id deleted at or before the previous sample (`retired_old` == 0);
    (5) n_ACTIVE + n_PENDING == (the particles written into slots) - (the particles deleted)."""
    out = []
    room = set(room_writes(samples, per_day))
    base, prev_cum = 0, 0                                    # deletions made up to the last room-needing write's previous sample
    for s in samples:
        d, c = s["day"], s["counts"]
        if d in room:
            base = prev_cum
        if sum(c) != s["capacity"] or s["n_other_state"]:
            out.append(f"day {d}: (1) state counts {c} sum to {sum(c)} of capacity {s['capacity']}, {s['n_other_state']} slots with another state value")
        for key, what in (("dup_ids", "ids in two slots"), ("ids_out_of_range", "non-FREE slots with an id outside [0, next_id)"),
                          ("free_with_id", "FREE slots holding an id"), ("live_deleted", "PENDING / ACTIVE slots holding a deleted id"),
                          ("retired_not_deleted", "RETIRED slots holding an id that was not deleted")):
            if s[key]:
                out.append(f"day {d}: (2) {s[key]} {what}")
        if c[RETIRED] > s["deleted_cum"] - base:
            out.append(f"day {d}: (3) {c[RETIRED]} RETIRED slots but only {s['deleted_cum'] - base} deletions since the last sweeping write")
        if d in room and s["retired_old"]:
            out.append(f"day {d}: (4) the write needed room but {s['retired_old']} RETIRED slots hold ids deleted before it (not swept)")
        if c[PENDING] + c[ACTIVE] != written_by(s, per_day) - s["deleted_cum"]:
            out.append(f"day {d}: (5) ACTIVE + PENDING = {c[PENDING] + c[ACTIVE]} != written {written_by(s, per_day)} - deleted {s['deleted_cum']} "
                       f"(step_next {s['step_next']}, lookahead {s['lookahead_steps']})")
        prev_cum = s["deleted_cum"]
    return out


def checkpoint_problems(path_a, path_b) -> list[str]:
    """CK13 (1)-(3) on two checkpoint files (read_checkpoint): the clock, file_times, every SoA column of every slot, the release queue, every array of Parcels'
    particle data and _pos64, bit for bit (NaN by pattern); the ids of the particle-data arrays must be the same. Empty list = equal."""
    import parcels.kelp.io.interfaces as kio
    a, b = kio.read_checkpoint(path_a), kio.read_checkpoint(path_b)
    out = []

    def same(x, y):
        x, y = np.asarray(x), np.asarray(y)
        return x.dtype == y.dtype and x.shape == y.shape and np.ascontiguousarray(x).tobytes() == np.ascontiguousarray(y).tobytes()

    if a.clock != b.clock:
        out.append(f"clock: {a.clock} != {b.clock}")
    if not same(a.file_times, b.file_times):
        out.append("file_times differ")
    for name in ("particle_id", "lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "slot_state", "elem", "state"):
        if not same(getattr(a.soa, name), getattr(b.soa, name)):
            xa, xb = np.asarray(getattr(a.soa, name)), np.asarray(getattr(b.soa, name))
            n = int((xa.view(np.uint8).reshape(len(xa), -1) != xb.view(np.uint8).reshape(len(xb), -1)).any(axis=1).sum()) if xa.shape == xb.shape else -1
            out.append(f"soa.{name}: {n} slots differ")
    for name in ("particle_id", "lon", "lat", "z", "t_release"):
        if not same(getattr(a.queue, name), getattr(b.queue, name)):
            out.append(f"queue.{name} differs")
    if set(a.particle_data) != set(b.particle_data):
        out.append(f"particle data arrays differ: {sorted(set(a.particle_data) ^ set(b.particle_data))}")
    for k in sorted(set(a.particle_data) & set(b.particle_data)):
        if not same(a.particle_data[k], b.particle_data[k]):
            out.append(f"particle_data[{k}] differs")
    for k in sorted(set(a.pos64) | set(b.pos64)):
        if k not in a.pos64 or k not in b.pos64 or not same(a.pos64[k], b.pos64[k]):
            out.append(f"pos64[{k}] differs")
    return out


def table_problems(path_a, path_b) -> list[str]:
    """CK13 (4): two Parquet files hold the same columns, Arrow types, values (bit for bit) and row order, per row group."""
    import pyarrow.parquet as pq
    fa, fb = pq.ParquetFile(str(path_a)), pq.ParquetFile(str(path_b))
    sa, sb = fa.schema_arrow, fb.schema_arrow
    if sa.names != sb.names or [str(t) for t in sa.types] != [str(t) for t in sb.types]:
        return [f"columns / types: {list(zip(sa.names, map(str, sa.types)))} != {list(zip(sb.names, map(str, sb.types)))}"]
    if fa.num_row_groups != fb.num_row_groups:
        return [f"row groups: {fa.num_row_groups} != {fb.num_row_groups}"]
    out = []
    for g in range(fa.num_row_groups):
        ta, tb = fa.read_row_group(g), fb.read_row_group(g)
        for n in sa.names:
            x, y = ta.column(n).to_numpy(), tb.column(n).to_numpy()
            if x.dtype != y.dtype or x.shape != y.shape or np.ascontiguousarray(x).tobytes() != np.ascontiguousarray(y).tobytes():
                out.append(f"row group {g}, column {n} differs")
    return out


def read_json(path) -> dict | None:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else None
