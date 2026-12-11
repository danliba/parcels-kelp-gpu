"""G5.8 soak driver (MERGE_SPEC v1.73 SK1-SK9, D-191; P5-I3). Run it with orchestra/bin/run python from the checkout root; the commit is in the JSON.

  run     driver: SK9 precheck (prints; exit 4 if disk or host memory is short), then
          `lock.py machine --exclusive -- lock.py gpu -- timeout -- run python soak.py chain`; writes <json-dir>/soak_gpu_<days>d[_tag].json.
  chain   (internal) the worker, then, after the worker has exited (one CUDA context at a time), the SK6 resume children (2 days each), then the comparisons.
  worker  (internal) the soak run itself (SK1); rewrites <out-dir>/worker.json after every day boundary.
  resume  (internal) one SK6 child: resume a checkpoint, run 2 days, dump the state at the end.

SK1: GPU build, M31 in cycle mode, dt 1200 s, continuity + residual, async output every 24 h, daily releases of R = 66,000 layout-(a) starts (BC2) at
d = 0 ... days-1 (the whole schedule in the set at creation, ids in draw order), the built-in lifetime (BL9: `lifetime_s = 2505600.0` in kelp_soak.toml, kernels [AdvectionRK4_3D_KELP] only, no `age`; the
per-segment deletion record is the release schedule's, BL2: day k's cohort retires in step 72 k + 2087). `make_lifetime` (the SL7 kernel) is kept for reference only.
The first execute is one step (the day-0 sample), then daily segments with extra splits at days 30.5 / 32.5 and 61.5 / 63.5 (checkpoints at 30.5 and 61.5,
state dumps at 32.5 and 63.5, SK6). SK2: PARCELS_KELP_CAPACITY = season_capacity(...) (2,475,000 for the unscaled run). SK3 / SK5 are pure functions ported
from tests/contract/stream/_looplib.py; SK4 is the D-191 soak reading (SK8), flag only.

--days, --r and --lifetime-s are for smokes; the G5.8 run uses the defaults. A run with any of them changed is marked "scaled" in the JSON, SK6 is "not run" when
--days < 33 (its second pair when --days < 64), and SK4's reading needs days >= 31 (else "not evaluable").

--profile (P5-I6, opt-in, worker only; the SK6 resume children are never profiled): pyinstrument around the execute segments writes <out-dir>/profile.pyisession, .txt and
.html and adds `profile` (category table of the host time, PROFILE_RULES) to the worker JSON; without it the worker JSON has no `profile` key.

No wall clock: durations are time.perf_counter; device times are CUDA events as reported by `kelp_launch_stats`.
"""
import argparse
import datetime
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import case2  # noqa: E402  (module level imports no parcels)

DT = 1200.0
DAY = 86400.0
STEPS_PER_DAY = 72
R_DEFAULT = 66000
DAYS_DEFAULT = 100
LIFETIME_DEFAULT = 2_505_600.0
SEED = 20131001
CAPACITY_UNSCALED = 2_475_000
MB = 10 ** 6
LIMIT_BYTES = 100 * MB
FREE, PENDING, ACTIVE, RETIRED = 0, 1, 2, 3
BASELINE_DAYS = (29, 30, 31)
WINDOW_FIRST = 29
SPLITS_S = (2_635_200.0, 2_808_000.0, 5_313_600.0, 5_486_400.0)           # days 30.5, 32.5, 61.5, 63.5
SK6_PAIRS = ({"name": "30p5", "ckpt_s": 2_635_200.0, "dump_s": 2_808_000.0, "min_days": 33},
             {"name": "61p5", "ckpt_s": 5_313_600.0, "dump_s": 5_486_400.0, "min_days": 64})
RESUME_RUNTIME_S = 2 * DAY
DUMP_COLUMNS = ("lon", "lat", "z", "kelp_status", "failure_reason")
# SK9 precheck: fork_gpu, layout (a), ns per released particle-step, month runs at 425a16e1 (given by the conductor)
SK9_RATES_NS = ((100_000, 710.4), (1_000_000, 268.2), (2_000_000, 256.2))
SK9_BAND_NS = (175.0, 500.0)
SK9_FIXED_HOST_BYTES = 5.0e9
SK9_HOST_BYTES_PER_PARTICLE = 172.0
SK9_ROW_BYTES = 30
SK9_SOA_BYTES = 51                                   # 47 B, 51 B with PW4's key


# ======================================================================================================================== pure helpers
def segment_ends(days: int) -> list:
    """The execute segments as end times (s): one step, daily to `days`, with the extra splits (days 30.5 / 32.5 / 61.5 / 63.5) that lie inside the run."""
    total = days * DAY
    ends = {DT} | {d * DAY for d in range(1, days + 1)} | {s for s in SPLITS_S if s < total}
    return sorted(float(e) for e in ends)


def is_day_boundary(t_end: float) -> bool:
    return t_end == DT or (t_end % DAY == 0.0)


def day_of(t_end: float) -> int:
    return 0 if t_end == DT else int(round(t_end / DAY))


def sk6_pairs_run(days: int) -> list:
    """The SK6 pairs that fit in a run of `days` days (the dump time is inside the run)."""
    return [p for p in SK6_PAIRS if days * DAY >= p["dump_s"]]


def is_scaled(days: int, r: int, lifetime_s: float) -> bool:
    return (int(days), int(r), float(lifetime_s)) != (DAYS_DEFAULT, R_DEFAULT, LIFETIME_DEFAULT)


def live_expected(d: int, days: int, r: int, lifetime_s: float) -> int:
    """ACTIVE + PENDING at day boundary d (SK8 (B), the later-deletion reading): min(d + 1, T + 1) * R for d < days, 0 at the last boundary (no release)."""
    if d >= days:
        return 0
    t = int(math.ceil(lifetime_s / DAY))
    return min(d + 1, t + 1) * r


def rss_soak_reading(rss, limit: int = LIMIT_BYTES, baseline_days=BASELINE_DAYS, first: int = WINDOW_FIRST) -> dict:
    """SK4's soak reading (SK8 (A)-(G), D-191). `rss`: list indexed by day d = 0 ... last of integer bytes (None = missing sample). B = median of RSS(29), RSS(30),
    RSS(31) (the middle integer); max part = max over d = 29 ... last of RSS(d) - B; slope part: s = sum (d - c)(RSS(d) - mean) / sum (d - c)^2, c = (29 + last) / 2,
    float64 from the integer bytes (31,098 for last = 100), fitted rise = s * (last - 29). Both one-sided, limit 100 MB. A missing sample of the window is flagged,
    naming the day. Flag only. A list that does not reach day 31 is "not evaluable"."""
    last = len(rss) - 1
    out = {"first_day": first, "last_day": last, "baseline_days": list(baseline_days), "limit_bytes": int(limit), "missing_days": [], "evaluable": last >= max(baseline_days)}
    if not out["evaluable"]:
        out.update({"B": None, "max_part_bytes": None, "max_part_day": None, "s_bytes_per_day": None, "fitted_rise_bytes": None, "max_flag": None,
                    "slope_flag": None, "missing_flag": None, "flag": None, "note": "not evaluable: the run does not reach day 31"})
        return out
    out["missing_days"] = [d for d in range(first, last + 1) if rss[d] is None]
    out["missing_flag"] = bool(out["missing_days"])
    out["rss_baseline"] = [None if rss[d] is None else int(rss[d]) for d in baseline_days]
    have = [rss[d] for d in baseline_days if rss[d] is not None]
    out["B"] = int(sorted(int(v) for v in have)[1]) if len(have) == len(baseline_days) else None
    if out["B"] is None or out["missing_days"]:
        out.update({"max_part_bytes": None, "max_part_day": None, "s_bytes_per_day": None, "fitted_rise_bytes": None, "max_flag": None, "slope_flag": None})
        out["flag"] = True
        return out
    days = np.arange(first, last + 1)
    vals = np.array([int(rss[d]) for d in days], dtype=np.float64)
    diff = vals - float(out["B"])
    k = int(np.argmax(diff))
    out["max_part_bytes"], out["max_part_day"] = int(round(diff[k])), int(days[k])
    c = (first + last) / 2.0
    den = float(np.sum((days - c) ** 2))
    s = float(np.sum((days - c) * (vals - vals.mean())) / den)
    out["s_bytes_per_day"], out["slope_denominator"] = s, den
    out["fitted_rise_bytes"] = s * (last - first)
    out["max_flag"] = bool(out["max_part_bytes"] > limit)
    out["slope_flag"] = bool(out["fitted_rise_bytes"] > limit)
    out["flag"] = bool(out["max_flag"] or out["slope_flag"])
    return out


def written_by(s: dict, days: int, per_day: int) -> int:
    """SK5: particles written into slots at sample s (SL2: release_step <= step_next - 1 + L, L = lookahead_steps; release_step = d * 86400 / |dt|)."""
    step_day = round(DAY / abs(s["dt"]))
    return per_day * sum(1 for k in range(days) if k * step_day <= s["step_next"] - 1 + s["lookahead_steps"])


def room_writes(samples: list, days: int, per_day: int) -> list:
    """The days whose release write needed room (SK5, D-176 (3)): the particles written since the previous sample exceed n_FREE at the previous sample."""
    out, prev_written, prev_free = [], 0, None
    for s in samples:
        w = written_by(s, days, per_day)
        free = s["capacity"] if prev_free is None else prev_free
        if w - prev_written > free:
            out.append(s["day"])
        prev_written, prev_free = w, s["counts"][FREE]
    return out


def slot_facts(ss, pid, deleted_seg, m: int, next_id: int) -> dict:
    """Integer facts of one kelp_state at day boundary sample m (m = samples taken before this one). `deleted_seg[id]` = the index of the sample that closed the
    interval in which the lifetime kernel deleted the id (-1 = not deleted), so ids deleted at or before the previous sample have 0 <= seg <= m - 1."""
    ss = np.asarray(ss).astype(np.int64)
    pid = np.asarray(pid).astype(np.int64)
    ds = np.asarray(deleted_seg)
    ok = (pid >= 0) & (pid < len(ds))
    seg = np.where(ok, ds[np.clip(pid, 0, max(len(ds) - 1, 0))], -1) if len(ds) else np.full(len(pid), -1)
    isdel = seg >= 0
    counts = np.bincount(ss[ss >= 0], minlength=4)[:4]
    nonfree = ss != FREE
    ids = pid[nonfree]
    live = (ss == PENDING) | (ss == ACTIVE)
    ret = ss == RETIRED
    return dict(counts=[int(c) for c in counts], capacity=int(len(ss)), n_other_state=int(((ss > 3) | (ss < 0)).sum()), next_id=int(next_id),
                dup_ids=int(len(ids) - len(np.unique(ids))), ids_out_of_range=int(((ids < 0) | (ids >= next_id)).sum()),
                free_with_id=int(((ss == FREE) & (pid >= 0)).sum()), live_deleted=int((isdel & live).sum()),
                retired_not_deleted=int((ret & ~isdel).sum()), deleted_cum=int((ds >= 0).sum()),
                retired_old=int((ret & isdel & (seg <= m - 1)).sum()))


def ledger_drift(samples: list, plan_total: int) -> int:
    """SK3: max over the samples of |ledger current_bytes - plan total| (B)."""
    return max((abs(int(s["ledger_current"]) - int(plan_total)) for s in samples), default=0)


def leaked_slot_violations(samples: list, days: int, per_day: int) -> list:
    """SK5 (1)-(5) at every day sample (ported from _looplib.leaked_slot_violations; observable forms of v1.73 SK5). One problem string per violated check and day."""
    out = []
    room = set(room_writes(samples, days, per_day))
    base, prev_cum = 0, 0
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
        w = written_by(s, days, per_day)
        if c[PENDING] + c[ACTIVE] != w - s["deleted_cum"]:
            out.append(f"day {d}: (5) ACTIVE + PENDING = {c[PENDING] + c[ACTIVE]} != written {w} - deleted {s['deleted_cum']} "
                       f"(step_next {s['step_next']}, lookahead {s['lookahead_steps']})")
        prev_cum = s["deleted_cum"]
    return out


def dump_problems(a: dict, b: dict) -> list:
    """SK6: two state dumps (dicts of arrays sorted by particle_id: particle_id and DUMP_COLUMNS), compared per particle_id, bitwise."""
    ia, ib = np.asarray(a["particle_id"]), np.asarray(b["particle_id"])
    out = []
    only_a, only_b = np.setdiff1d(ia, ib), np.setdiff1d(ib, ia)
    if len(only_a) or len(only_b):
        out.append(f"ids only in the soak dump: {len(only_a)}, only in the resumed dump: {len(only_b)}")
    common = np.intersect1d(ia, ib)
    sa, sb = np.searchsorted(ia, common), np.searchsorted(ib, common)
    for name in DUMP_COLUMNS:
        x, y = np.asarray(a[name])[sa], np.asarray(b[name])[sb]
        if x.dtype != y.dtype:
            out.append(f"{name}: dtype {x.dtype} != {y.dtype}")
            continue
        n = int((np.ascontiguousarray(x).view(np.uint8).reshape(len(x), -1) != np.ascontiguousarray(y).view(np.uint8).reshape(len(y), -1)).any(axis=1).sum()) \
            if len(x) else 0
        if n:
            out.append(f"{name}: {n} of {len(common)} particles differ")
    return out


def table_problems(path_a, path_b) -> list:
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


def rate_ns(n: float) -> float:
    """SK9: the fork_gpu ns per released particle-step at population n (linear in log n between the measured points, clamped)."""
    pts = SK9_RATES_NS
    if n <= pts[0][0]:
        return pts[0][1]
    if n >= pts[-1][0]:
        return pts[-1][1]
    for (n0, r0), (n1, r1) in zip(pts, pts[1:]):
        if n0 <= n <= n1:
            f = (math.log(n) - math.log(n0)) / (math.log(n1) - math.log(n0))
            return r0 + f * (r1 - r0)
    return pts[-1][1]


def sk9_estimate(days: int, r: int, lifetime_s: float) -> dict:
    """SK9's numbers: disk, host memory, GPU time (from the case 2 rates, and the contract's 175-500 ns band)."""
    n_total = days * r
    live = [live_expected(d, days, r, lifetime_s) for d in range(days + 1)]
    steps = [live[d] * STEPS_PER_DAY for d in range(days)]
    particle_steps = float(sum(steps))
    t_rates = sum(steps[d] * rate_ns(max(live[d], 1)) * 1e-9 for d in range(days))
    t_lo, t_hi = particle_steps * SK9_BAND_NS[0] * 1e-9, particle_steps * SK9_BAND_NS[1] * 1e-9
    cap = -(-5 * r * (int(math.ceil(lifetime_s / DAY)) + 1) // 4)
    out_b = float(sum(live[d] * SK9_ROW_BYTES for d in range(days + 1)))
    ckpt_b = SK9_SOA_BYTES * cap + (40 + 60) * n_total + 24 * n_total
    n_pairs = len(sk6_pairs_run(days))
    dump_b = SK9_ROW_BYTES * cap * 2 * n_pairs
    disk = out_b + ckpt_b * n_pairs + dump_b
    mem = SK9_FIXED_HOST_BYTES + SK9_HOST_BYTES_PER_PARTICLE * n_total
    return {"days": days, "r": r, "n_total": n_total, "capacity_estimate": int(cap), "live_steady": int(max(live)),
            "particle_steps": particle_steps, "gpu_s_from_case2_rates": t_rates, "gpu_s_band_175_500ns": [t_lo, t_hi],
            "disk_output_uncompressed_bytes": out_b, "disk_checkpoint_each_bytes": float(ckpt_b), "disk_checkpoints": n_pairs,
            "disk_dumps_bytes": float(dump_b), "disk_total_bytes": float(disk), "host_memory_need_bytes": float(mem)}


def mem_available_bytes() -> int:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    return -1


def sk9_precheck(days, r, lifetime_s, disk_free_bytes, mem_available) -> dict:
    """SK9: the estimate against what is free. ok = False (the driver exits 4) if the disk needs more than is free or the host memory need exceeds MemAvailable."""
    est = sk9_estimate(days, r, lifetime_s)
    est["disk_free_bytes"], est["mem_available_bytes"] = int(disk_free_bytes), int(mem_available)
    est["disk_ok"] = bool(disk_free_bytes >= est["disk_total_bytes"])
    est["mem_ok"] = bool(mem_available >= est["host_memory_need_bytes"])
    est["ok"] = est["disk_ok"] and est["mem_ok"]
    return est


def sk9_text(e: dict) -> str:
    g = 1e9
    lo, hi = e["gpu_s_band_175_500ns"]
    return "\n".join([
        f"[soak] SK9 precheck: days {e['days']}, R {e['r']}, {e['n_total']} releases, capacity (estimate) {e['capacity_estimate']}, steady live {e['live_steady']}",
        f"[soak]   particle-steps {e['particle_steps']:.4g}; GPU time {e['gpu_s_from_case2_rates'] / 60:.1f} min from the case 2 rates "
        f"(100k 710.4, 1M 268.2, 2M 256.2 ns); band 175-500 ns: {lo / 60:.1f} - {hi / 60:.1f} min",
        f"[soak]   disk: output {e['disk_output_uncompressed_bytes'] / g:.2f} GB (uncompressed) + {e['disk_checkpoints']} checkpoints of {e['disk_checkpoint_each_bytes'] / g:.2f} GB"
        f" + dumps {e['disk_dumps_bytes'] / g:.2f} GB = {e['disk_total_bytes'] / g:.2f} GB; free {e['disk_free_bytes'] / g:.1f} GB -> {'ok' if e['disk_ok'] else 'SHORT'}",
        f"[soak]   host memory: need {e['host_memory_need_bytes'] / g:.2f} GB; available {e['mem_available_bytes'] / g:.2f} GB -> {'ok' if e['mem_ok'] else 'SHORT'}",
    ])


def wrap_reader_summary(samples: list, wraps=(30, 61, 92)) -> list:
    """DW3: the record reader's calls on the days of each wrap (the wrap day and the next)."""
    out = []
    for w in wraps:
        calls = [c for s in samples if s["day"] in (w, w + 1) for c in s.get("reader_calls", [])]
        if calls:
            reads = [c["read_s"] for c in calls]
            out.append({"wrap_day": w, "n_calls": len(calls), "records": [c["record"] for c in calls], "read_s_sum": float(sum(reads)), "read_s_max": max(reads)})
    return out


def analyze(res: dict) -> dict:
    """SK3, SK4 (soak reading), SK5 and the late-count flag from a worker result (the per-day samples). Flags only; nothing gates."""
    p = res["params"]
    samples = res.get("samples", [])
    days = int(p["days"])
    plan_total = (res.get("plan") or {}).get("total_bytes")
    rss = [None] * (days + 1)
    for s in samples:
        if 0 <= s["day"] <= days:
            rss[s["day"]] = int(s["rss_bytes"])
    drift = ledger_drift(samples, plan_total) if plan_total is not None else None
    sk5 = leaked_slot_violations(samples, days, int(p["r"]))
    room = room_writes(samples, days, int(p["r"]))
    late = (res.get("prefetch") or {}).get("late_count")
    if late is None and samples:
        late = samples[-1].get("late_count")
    sk4 = rss_soak_reading(rss)
    return {"sk3": {"ledger_drift_bytes": drift, "plan_total_bytes": plan_total, "flag": None if drift is None else bool(drift != 0)},
            "sk4": sk4, "sk4_rss_by_day": rss,
            "sk5": {"violations": sk5, "flag": bool(sk5), "room_write_days": room},
            "late_count": late, "late_flag": None if late is None else bool(late > 0),
            "live_expected": [live_expected(d, days, int(p["r"]), float(p["lifetime_s"])) for d in range(days + 1)],
            "reader_by_wrap": wrap_reader_summary(samples), "days_sampled": [s["day"] for s in samples],
            "samples_complete": [s["day"] for s in samples] == list(range(days + 1))}


# ======================================================================================================================== host-time profile (P5-I6)
PROFILE_INTERVAL_S = 0.001
PROFILE_CATEGORIES = (("a", "user_kernel_round_trip", "user-kernel round trip (HD2 (iv): subset D2H / H2D around Python user kernels, the user kernel calls, the loop bookkeeping around them)"),
                      ("b", "id_slot_map", "id -> slot map (SB2 (1): _row_slots cache, lookup, rebuild_map)"),
                      ("c", "queue_membership", "queue membership (SB2 (2): mark_queued, is_queued, output code assembly)"),
                      ("d", "release_write", "release queue pop and release write (SB2 (3), daily releases, their H2D and the activation bookkeeping)"),
                      ("e", "output_writes", "output writes (ParticleFile.write / close, staging, the async writer handoff and back-pressure wait)"),
                      ("f", "room_sweeps", "room writes / sweeps (free_retired, the retired backlog)"),
                      ("g", "record_loads_prefetch", "record loads / prefetch handshake (prepare_step: poll, accept, reader wait)"),
                      ("h", "gpu_launch_wait", "kernel launch and synchronisation waits outside the categories above (host waiting for the GPU)"),
                      ("i", "other", "other (self time of every frame no rule claims; the top 15 are listed)"))
OTHER = "other"


def _rule(cat, func, file=None, mode="subtree", under=None, not_under=None) -> dict:
    """One match rule. `file`: a path suffix (None = any file). mode "subtree": the frame and everything below it count in `cat`; mode "self": only the frame's own
    self time counts in `cat` and its children are matched on their own. `under` / `not_under`: a function name that must / must not be among the ancestors."""
    return {"cat": cat, "func": func, "file": file, "mode": mode, "under": under, "not_under": not_under}


PROFILE_RULES = (
    # (a) user-kernel round trip: HD2 (iv)'s subset D2H / H2D (outside _one_step_gpu) around the Python user kernels, the user kernel calls, the per-step loop's own lines
    _rule("a", "Lifetime", "soak.py"),
    _rule("a", "_timed_transfer", "gpu/device/_device.py", not_under="_one_step_gpu"),
    _rule("a", "_mask", "kelp/run/_run.py"),
    _rule("a", "__getitem__", "_core/particleset.py"),
    _rule("a", "remove_indices", "_core/particleset.py"),
    _rule("a", "advance_parcels_t", "kelp/run/_run.py", mode="self"),
    _rule("a", "_execute_kelp", "kelp/run/_run.py", mode="self"),
    # (b) id -> slot map (SB2 (1))
    _rule("b", "_row_slots", "kelp/run/_run.py", mode="self"),
    _rule("b", "lookup", "kelp/run/_run.py"),
    _rule("b", "rebuild_map", "kelp/run/_run.py"),
    # (c) queue membership (SB2 (2))
    _rule("c", "mark_queued", "kelp/run/_run.py"),
    _rule("c", "is_queued", "kelp/run/_run.py"),
    _rule("c", "kelp_output_codes", "kelp/io/_io.py", mode="self"),
    # (d) release queue pop and release write (SB2 (3)); the release / activation H2D inside _one_step_gpu
    _rule("d", "_release_write", "kelp/run/_run.py", mode="self"),
    _rule("d", "release_into_soa", "kelp/run/_run.py"),
    _rule("d", "_timed_transfer", "gpu/device/_device.py", under="_one_step_gpu"),
    _rule("d", "_one_step_gpu", "kelp/run/_run.py", mode="self"),
    # (e) output writes
    _rule("e", "write", "_core/particlefile.py", mode="self"),
    _rule("e", "_to_write_particles", "_core/particlefile.py"),
    _rule("e", "kelp_write", "gpu/stream/_stream.py"),
    _rule("e", "close", "_core/particlefile.py"),
    _rule("e", "check_error", "gpu/stream/_stream.py"),
    # (f) room writes / sweeps
    _rule("f", "free_retired", "kelp/io/_io.py"),
    # (g) record loads / prefetch handshake
    _rule("g", "prepare_step", "gpu/device/_device.py"),
    # (h) kernel launch and synchronisation waits
    _rule("h", "launch_step", "gpu/device/_device.py"),
    _rule("h", "device_step"),
    _rule("h", "synchronize"),
    _rule("h", "_resolve_launches", "gpu/device/_device.py"),
    _rule("h", "launch_stats", "gpu/device/_device.py"),
)


def _file_matches(path, suffix) -> bool:
    if suffix is None:
        return True
    p = str(path or "").replace("\\", "/")
    return p == suffix or p.endswith("/" + suffix)


def match_rule(frame, ancestors, rules=PROFILE_RULES):
    """The first rule (in list order, which is category order) that matches `frame` given the function names of its ancestors (root first), or None."""
    for rule in rules:
        if frame.function != rule["func"] or not _file_matches(frame.file_path, rule["file"]):
            continue
        if rule["under"] is not None and rule["under"] not in ancestors:
            continue
        if rule["not_under"] is not None and rule["not_under"] in ancestors:
            continue
        return rule
    return None


def _real_children(frame) -> list:
    """The children that are call frames: pyinstrument's synthetic children (self-time / await markers) are already inside `total_self_time`."""
    return [c for c in frame.children if not getattr(c, "is_synthetic", False)]


def _wait_inside(frame, ancestors, rules) -> float:
    """Time of the outermost category-h frames inside the subtree of `frame` (the GPU waits a claimed subtree contains)."""
    total, anc = 0.0, ancestors + (frame.function,)
    for ch in _real_children(frame):
        r = match_rule(ch, anc, rules)
        if r is not None and r["cat"] == "h":
            total += float(ch.time)
        else:
            total += _wait_inside(ch, anc, rules)
    return total


def categorize_profile(root, rules=PROFILE_RULES, top_n: int = 15) -> dict:
    """Split a pyinstrument frame tree (duck-typed: function, file_path, line_no, time, total_self_time, children) into the host-time categories.
    Walking down from the root, the first frame on a path that matches a rule claims its category: all of its time (mode "subtree", nothing below it is looked at
    again, so no time counts twice) or only its own self time (mode "self", the children continue). Everything else is "other" (self time of unclaimed frames).
    Shares are time / root.time and sum to 1. `gpu_wait_inside_s` of a category: the part of its time inside category-h frames (synchronize etc.) it claimed."""
    letters = {c[0]: c[1] for c in PROFILE_CATEGORIES}
    cats = {key: {"letter": letter, "time_s": 0.0, "gpu_wait_inside_s": 0.0, "by_match": {}} for letter, key, _ in PROFILE_CATEGORIES}
    other_frames: dict = {}
    total = float(root.time) if root is not None else 0.0

    def add(rule, seconds, frame, wait):
        c = cats[letters[rule["cat"]]]
        c["time_s"] += seconds
        c["gpu_wait_inside_s"] += wait
        label = f"{rule['func']}[{rule['mode']}]"
        c["by_match"][label] = c["by_match"].get(label, 0.0) + seconds

    def walk(frame, ancestors):
        rule = match_rule(frame, ancestors, rules)
        if rule is not None and rule["mode"] == "subtree":
            add(rule, float(frame.time), frame, _wait_inside(frame, ancestors, rules) if rule["cat"] != "h" else 0.0)
            return
        own = float(frame.total_self_time)
        if rule is not None:
            add(rule, own, frame, 0.0)
        else:
            cats[OTHER]["time_s"] += own
            key = (frame.function, frame.file_path, getattr(frame, "line_no", None))
            other_frames[key] = other_frames.get(key, 0.0) + own
        anc = ancestors + (frame.function,)
        for ch in _real_children(frame):
            walk(ch, anc)

    if root is not None:
        walk(root, ())
    for c in cats.values():
        c["share"] = c["time_s"] / total if total > 0 else 0.0
        c["by_match"] = dict(sorted(c["by_match"].items(), key=lambda kv: -kv[1]))
    top = sorted(((k, v) for k, v in other_frames.items() if v > 0), key=lambda kv: -kv[1])[:top_n]
    return {"total_s": total, "categories": cats, "share_sum": float(sum(c["share"] for c in cats.values())),
            "other_top": [{"function": k[0], "file": k[1], "line": k[2], "self_s": v, "share": v / total if total > 0 else 0.0} for k, v in top]}


def finish_profile(prof, out: Path, n_steps: int, execute_wall_s: float):
    """Write profile.pyisession / .txt / .html under `out` and return the `profile` block of the worker JSON. None (and no files) if `prof` is None (--profile off)."""
    if prof is None:
        return None
    session = prof.last_session
    block = {"tool": "pyinstrument", "interval_s": PROFILE_INTERVAL_S, "async_mode": "disabled",
             "scope": "the execute segments only (not setup, checkpoints, dumps or sampling); the main thread only (the async writer thread and the prefetch reader thread "
                      "are not sampled; their cost shows as waits in the main thread)",
             "execute_wall_s": float(execute_wall_s), "n_steps": int(n_steps),
             "matches": [dict(r) for r in PROFILE_RULES], "category_names": {c[1]: {"letter": c[0], "description": c[2]} for c in PROFILE_CATEGORIES}}
    if session is None:
        block.update({"empty": True, "total_s": 0.0})
        return block
    files = {"session": str(out / "profile.pyisession"), "text": str(out / "profile.txt"), "html": str(out / "profile.html")}
    session.save(files["session"])
    Path(files["text"]).write_text(prof.output_text(unicode=False, color=False, show_all=False))
    prof.write_html(files["html"])
    cat = categorize_profile(session.root_frame())
    block.update(cat)
    block.update({"files": files, "sample_count": int(session.sample_count), "session_duration_s": float(session.duration),
                  "host_s_per_step": cat["total_s"] / n_steps if n_steps else None})
    return block


# ======================================================================================================================== the worker
parcels = None                                                                        # bound by _bind (the lifetime kernel reads these as module globals)
ri = kio = si = di = None


def _bind():
    global parcels, ri, kio, si, di
    import parcels as _p
    import parcels.gpu.cuda  # noqa: F401  (DM7: the NumPy shim before any kernel compile)
    import parcels.gpu.device.interfaces as _di
    import parcels.gpu.stream.interfaces as _si
    import parcels.kelp.io.interfaces as _kio
    import parcels.kelp.run.interfaces as _ri
    parcels, ri, kio, si, di = _p, _ri, _kio, _si, _di


def make_pclass():
    """BL9: the pclass without `age` (the lifetime is the built-in one, `lifetime_s` in the run config)."""
    return parcels.Particle


def planned_deletion_segments(n_total: int, r: int, lifetime_s: float, n_steps: int) -> np.ndarray:
    """BL9: the deletion record from the schedule (BL2) instead of a lifetime kernel's: int32 (n_total,), the index of the day-boundary sample that closes the
    interval in which id i is retired (day k's cohort, ids k*r ... (k+1)*r - 1, r_step = 72 k, retires in step n_del = 72 k + K_T - 1). Sample 0 closes step 0 only
    (the first execute is one step), sample j >= 1 closes the steps up to the end of day j, so step n is in sample 0 if n == 0, else n // 72 + 1.
    -1 when step n_del is not run (>= n_steps). The unscaled run: K_T = 2088, day k's cohort -> sample k + 29 (BL2, BL9)."""
    from parcels.kelp.run._run import lifetime_steps
    k_t = lifetime_steps(lifetime_s, DT)
    r_step = (np.arange(n_total, dtype=np.int64) // int(r)) * STEPS_PER_DAY
    n_del = r_step + (k_t - 1)
    seg = np.where(n_del == 0, 0, n_del // STEPS_PER_DAY + 1)
    return np.where(n_del <= n_steps - 1, seg, -1).astype(np.int32)


def reveal_deletions(deleted_seg, planned, m: int) -> int:
    """Mark the ids whose planned deletion interval is m (the sample about to be taken) in `deleted_seg`; returns how many."""
    ids = np.flatnonzero(planned == m)
    deleted_seg[ids] = m
    return int(ids.shape[0])


def make_lifetime(lifetime_s: float, deleted_seg, cur):
    """SL7 idiom as a Parcels kernel: age += dt; Delete where age >= lifetime_s. `deleted_seg`: preallocated int32 (n_total,), -1 = not deleted, else the index
    of the day-boundary sample that closes the interval of the deletion (`cur[0]`)."""
    def Lifetime(particles, fieldset):                       # noqa: N802 (Parcels kernel naming)
        particles.age = particles.age + particles.dt
        old = particles.age >= lifetime_s
        if np.any(old):
            ids = np.asarray(particles.particle_id)[old]
            first = deleted_seg[ids] < 0
            deleted_seg[ids[first]] = cur[0]
        particles.state = np.where(old, parcels.StatusCode.Delete, particles.state)

    return Lifetime


def rss_bytes() -> int:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    return -1


def device_used() -> int:
    from numba import cuda
    free, total = cuda.current_context().get_memory_info()
    return int(total - free)


def segment_file(out: Path, t_end: float) -> Path:
    return out / f"seg_{int(t_end)}.parquet"


def execute_segment(pset, kernels, out, t_start, t_end):
    pf = parcels.ParticleFile(segment_file(out, t_end), outputdt=DAY, mode="w")
    pset.execute(kernels, dt=DT, runtime=float(t_end - t_start), output_file=pf, verbose_progress=False)


def state_dump(pset, path) -> str:
    """The state dump: every non-FREE slot, sorted by particle_id (as case2's dumps)."""
    soa = ri.kelp_state(pset)
    live = np.flatnonzero(soa.slot_state != int(ri.SlotState.FREE))
    sel = live[np.argsort(soa.particle_id[live])]
    np.savez(path, particle_id=soa.particle_id[sel].copy(), lon=soa.lon[sel].copy(), lat=soa.lat[sel].copy(), z=soa.z[sel].copy(),
             kelp_status=soa.kelp_status[sel].copy(), failure_reason=soa.failure_reason[sel].copy())
    return str(path)


def _pct(vals, q):
    return case2.pct(vals, q)


def worker(a):
    _bind()
    import cold_read
    import release_case2 as rc2
    import parcels.gpu.device._device as dev
    import parcels.kelp.run._run as run_mod
    days, r, lifetime_s = int(a.days), int(a.r), float(a.lifetime_s)
    out = Path(a.out_dir)
    seg_dir = out / "seg"
    seg_dir.mkdir(parents=True, exist_ok=True)
    n_total = r * days
    res = {"driver": "bench/soak.py worker", "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "params": {"days": days, "r": r, "lifetime_s": lifetime_s, "dt": DT, "seed": int(a.seed), "n_total": n_total, "layout": "a"},
           "scaled": is_scaled(days, r, lifetime_s), "samples": [], "done": False}
    wj = out / "worker.json"

    def save():
        wj.write_text(json.dumps(res, default=str))

    res["output_mode_resolved"] = si.resolve_output_mode(os.environ, "cuda")             # a build without the resolver stops here
    if res["output_mode_resolved"] != "async":
        raise RuntimeError(f"SK1 needs asynchronous output, resolved {res['output_mode_resolved']!r}")
    prof = None
    if getattr(a, "profile", False):                                                       # opt-in host-time profile (P5-I6); off: nothing changes
        from pyinstrument import Profiler
        prof = Profiler(interval=PROFILE_INTERVAL_S, async_mode="disabled")
    k3, split = {}, {}
    case2._timed(run_mod, "_setup", "k3", k3)
    t_setup = time.perf_counter()
    starts = rc2.draw_case2_starts("a", n_total, int(a.seed))
    lon, lat, z = (np.asarray(starts[k], np.float64) for k in ("lon", "lat", "z"))
    res["n_eligible"] = int(starts["n_eligible"])
    rel_s = np.repeat(np.arange(days), r).astype(np.float64) * DAY
    cap = int(di.season_capacity(rel_s, lifetime_s, DT))                                  # SK2
    res["sk2"] = {"capacity": cap, "expected_unscaled": CAPACITY_UNSCALED, "ok": (cap == CAPACITY_UNSCALED) if not res["scaled"] else None}
    if not res["scaled"] and cap != CAPACITY_UNSCALED:
        res["error"] = f"SK2: season_capacity = {cap}, expected {CAPACITY_UNSCALED}"
        save()
        raise RuntimeError(res["error"])
    os.environ["PARCELS_KELP_CAPACITY"] = str(cap)
    t_rel = rel_s.astype(np.int64).astype("timedelta64[s]")
    fs = case2._fieldset()
    pclass = make_pclass()
    deleted_seg = np.full(n_total, -1, dtype=np.int32)
    planned_seg = planned_deletion_segments(n_total, r, lifetime_s, int(round(days * DAY / DT)))       # BL9: from the schedule
    cur = [0]
    pset = parcels.ParticleSet(fieldset=fs, pclass=pclass, x=lon, y=lat, z=z, t=t_rel)
    del lon, lat, z, starts, rel_s, t_rel
    kernels = [ri.AdvectionRK4_3D_KELP]                                                   # the built-in lifetime: no user kernel (lifetime_s in the config)

    class _Timing(cold_read.ColdReader):                                                  # reader time per record load (DW3), nothing dropped
        def drop(self):
            return 0.0

    cr = _Timing([str(Path(case2.M31_STEM + "U.nc").resolve())]).install()
    res["setup_s"] = time.perf_counter() - t_setup
    from numba import cuda
    cuda.current_context()
    res["device_wide_baseline"] = device_used()
    save()

    ends = segment_ends(days)
    ck = {p["ckpt_s"]: p for p in sk6_pairs_run(days)}
    dp = {p["dump_s"]: p for p in sk6_pairs_run(days)}
    res["segment_ends_s"] = ends
    res["checkpoints"], res["state_dumps"] = {}, {}
    samples = res["samples"]
    t_prev, t_prev_b = 0.0, 0.0
    exec_total, interval_s = 0.0, 0.0
    launch_seen = pf_seen = reader_seen = loads_seen = 0
    ost_prev = {"writes": 0, "rows": 0, "write_s": 0, "bp": 0, "bp_s": 0.0}
    late_prev = 0
    seg_files, live_prev = [], 0
    particle_steps = 0.0
    t_run = time.perf_counter()
    for t_end in ends:
        cur[0] = len(samples)
        t_a = time.perf_counter()
        if prof is not None:
            prof.start()
        try:
            execute_segment(pset, kernels, seg_dir, t_prev, t_end)
        finally:
            if prof is not None:
                prof.stop()
        seg_s = time.perf_counter() - t_a
        exec_total += seg_s
        interval_s += seg_s
        seg_files.append(str(segment_file(seg_dir, t_end)))
        rss = rss_bytes()                                    # right after execute returned (its output write completed), the same phase every day
        if not samples:
            plan = di.kelp_device_plan(pset)
            res["plan"] = dict(total_bytes=int(plan.total_bytes), capacity=int(plan.capacity), capacity_source=plan.capacity_source,
                               staging_bytes=int(plan.staging_bytes), ring_depth=int(plan.ring_depth), bytes_per_slot=dict(plan.bytes_per_slot),
                               static_bytes=int(sum(plan.static_bytes.values())))
        if is_day_boundary(t_end):
            m = len(samples)
            reveal_deletions(deleted_seg, planned_seg, m)                       # the ids retired in this interval (BL9)
            clock = kio.kelp_run_clock(pset)
            soa = ri.kelp_state(pset)
            ss = np.asarray(soa.slot_state)
            facts = slot_facts(ss, soa.particle_id, deleted_seg, m, clock.next_id)
            alive = int(((ss == ACTIVE) & (np.asarray(soa.kelp_status) == int(ri.KelpStatus.ALIVE))).sum())
            live = facts["counts"][PENDING] + facts["counts"][ACTIVE]
            steps = int(round((t_end - t_prev_b) / DT))
            particle_steps += 0.5 * (live + live_prev) * steps
            ls = di.kelp_launch_stats(pset)
            step_ev, copy_ev = {}, {}
            for name, step_i, nthr, ev, host, compiled in ls.launches[launch_seen:]:
                if compiled:
                    continue
                if name == dev.STEP_KERNEL and step_i >= 0:
                    step_ev[step_i] = step_ev.get(step_i, 0.0) + ev
                elif "gather" not in name.lower() and "scatter" not in name.lower():
                    copy_ev[step_i] = copy_ev.get(step_i, 0.0) + ev
            launch_seen = len(ls.launches)
            vals = [step_ev[k] for k in sorted(step_ev)]
            pf = di.kelp_prefetch_stats(pset)
            waits = list(pf.wait_s)[pf_seen:]
            loads_new = [int(x) for x in list(pf.loads)[loads_seen:]]
            loads_seen = len(pf.loads)
            pf_seen = len(pf.wait_s)
            calls = cr.calls[reader_seen:]
            reader_seen = len(cr.calls)
            ost = si.kelp_output_stats(pset)
            wr = list(ost.write_s)[ost_prev["write_s"]:]
            s = dict(day=day_of(t_end), t=float(t_end), steps=steps, execute_s=interval_s, rss_bytes=int(rss), device_used=device_used(),
                     ledger_current=int(di.kelp_device_memory(pset).current_bytes), lookahead_steps=int(clock.lookahead_steps), dt=float(clock.dt),
                     step_next=int(clock.step_next), alive=alive, pending=facts["counts"][PENDING], active=facts["counts"][ACTIVE],
                     retired=facts["counts"][RETIRED], free=facts["counts"][FREE], live=int(live),
                     deletions=facts["deleted_cum"] - (samples[-1]["deleted_cum"] if samples else 0),
                     kernel_step_median_s=_pct(vals, 50), kernel_step_p95_s=_pct(vals, 95), kernel_step_max_s=max(vals) if vals else None,
                     kernel_total_s=float(sum(vals)), copy_kernel_s=float(sum(copy_ev.values())),
                     ns_per_particle_step=interval_s * 1e9 / (max(0.5 * (live + live_prev), 1.0) * steps),
                     ns_per_particle_step_alive=interval_s * 1e9 / (max(alive, 1) * steps),
                     late_count=int(pf.late_count), late_delta=int(pf.late_count) - late_prev, late_total_s=float(pf.late_total_s),
                     late_max_s=float(pf.late_max_s), missing=int(pf.missing), wait_total_s=float(sum(waits)), wait_max_s=max(waits) if waits else 0.0,
                     loads_new=loads_new, reader_calls=[dict(c) for c in calls], reader_read_s=float(sum(c["read_s"] for c in calls)),
                     output_writes=int(ost.writes) - ost_prev["writes"], output_rows=int(ost.rows) - ost_prev["rows"], write_s_new=[float(x) for x in wr],
                     backpressure_count=int(ost.backpressure_count) - ost_prev["bp"], backpressure_s=float(ost.backpressure_s) - ost_prev["bp_s"],
                     output_bytes=int(sum(os.path.getsize(f) for f in seg_files[-seg_day_count(seg_files, t_prev_b, t_end):] if os.path.exists(f))),
                     **facts)
            late_prev = int(pf.late_count)
            ost_prev = {"writes": int(ost.writes), "rows": int(ost.rows), "write_s": len(ost.write_s), "bp": int(ost.backpressure_count),
                        "bp_s": float(ost.backpressure_s)}
            samples.append(s)
            live_prev, t_prev_b, interval_s = live, t_end, 0.0
            res["elapsed_s"] = time.perf_counter() - t_run
            save()
        if t_end in ck:
            kio.write_checkpoint(pset, str(out / f"ckpt_{ck[t_end]['name']}.npz"), overwrite=True)
            res["checkpoints"][ck[t_end]["name"]] = str(out / f"ckpt_{ck[t_end]['name']}.npz")
        if t_end in dp:
            res["state_dumps"][dp[t_end]["name"]] = state_dump(pset, out / f"dump_{dp[t_end]['name']}.npz")
        if t_end in ck or t_end in dp:
            save()
        t_prev = t_end
    cr.uninstall()
    res["execute_s"] = exec_total
    res["k3_setup_s"] = k3.get("k3")
    res["n_steps"] = int(round(days * DAY / DT))
    res["particle_steps_live"] = particle_steps
    res["particle_steps_definition"] = "sum over day intervals of the mean of ACTIVE + PENDING at the interval's two ends times its steps"
    ls = di.kelp_launch_stats(pset)
    pf = di.kelp_prefetch_stats(pset)
    mem = di.kelp_device_memory(pset)
    ost = si.kelp_output_stats(pset)
    plan = di.kelp_device_plan(pset)
    step_ev, copy_ev = {}, {}
    for name, step_i, nthr, ev, host, compiled in ls.launches:
        if compiled:
            continue
        if name == dev.STEP_KERNEL and step_i >= 0:
            step_ev[step_i] = step_ev.get(step_i, 0.0) + ev
        elif "gather" not in name.lower() and "scatter" not in name.lower():
            copy_ev[step_i] = copy_ev.get(step_i, 0.0) + ev
    vals = [step_ev[k] for k in sorted(step_ev)]
    res["jit_s"] = {k: float(v) for k, v in ls.jit_s.items()}
    loop = exec_total - (res["k3_setup_s"] or 0.0) - sum(res["jit_s"].values())
    res["execute_loop_s"] = loop
    res["kernel_time"] = {"per_step_median_s": _pct(vals, 50), "per_step_p95_s": _pct(vals, 95), "per_step_max_s": max(vals) if vals else None,
                          "total_s": float(sum(vals))}
    res["launch_time_max_s"] = max(vals) if vals else None                              # LT1's quantity on a spread steady state
    res["sb1_host_outside_kernels_s_per_step"] = (loop - float(sum(vals))) / res["n_steps"] if res["n_steps"] else None
    res["gpu_idle_fraction"] = (1.0 - (float(sum(vals)) + float(sum(copy_ev.values()))) / loop) if loop > 0 else None   # D-039's proxy
    res["copy_stream"] = {"w_kernel_time_total_s": float(sum(copy_ev.values()))}
    res["prefetch"] = {"pinned": pf.pinned, "cold": pf.cold, "late_count": int(pf.late_count), "late_total_s": float(pf.late_total_s),
                       "late_max_s": float(pf.late_max_s), "missing": int(pf.missing), "wait_total_s": float(sum(pf.wait_s)),
                       "loads": [int(x) for x in pf.loads]}
    res["ledger"] = {"current_bytes": mem.current_bytes, "peak_bytes": mem.peak_bytes, "by_tag": dict(mem.by_tag), "plan_total_bytes": plan.total_bytes}
    res["output_stats"] = {"mode": ost.mode, "writes": int(ost.writes), "rows": int(ost.rows), "bytes_staged": int(ost.bytes_staged),
                           "write_s_sum": float(sum(ost.write_s)), "write_s_max": max(ost.write_s) if ost.write_s else None,
                           "backpressure_count": int(ost.backpressure_count), "backpressure_s": float(ost.backpressure_s),
                           "overlap_s": float(ost.overlap_s)}
    res["output_bytes_on_disk"] = int(sum(os.path.getsize(f) for f in seg_files if os.path.exists(f)))
    res["plan_dry"] = case2._dry_plans(None, plan)                                       # T, T + S (BH6 / I8-3); bytes_per_slot is in `plan` (BH7)
    res["deleted_total"] = int((deleted_seg >= 0).sum())
    res["host_peak_rss_kb_self"] = case2.resource.getrusage(case2.resource.RUSAGE_SELF).ru_maxrss
    res["versions"] = case2._versions(True)
    res["parcels_file"] = parcels.__file__
    if prof is not None:
        res["profile"] = finish_profile(prof, out, res["n_steps"], exec_total)
    res["done"] = True
    save()
    return res


def seg_day_count(seg_files, t_a, t_b) -> int:
    """How many of the last segment files belong to the interval (t_a, t_b]: the segments of the day (a split day has two or three)."""
    n = 0
    for f in reversed(seg_files):
        t_end = float(Path(f).stem.split("_")[1])
        if t_a < t_end <= t_b:
            n += 1
        else:
            break
    return n


def resume(a):
    _bind()
    days, r, lifetime_s = int(a.days), int(a.r), float(a.lifetime_s)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    res = {"mode": "resume", "pid": os.getpid(), "ckpt": a.ckpt, "end_s": float(a.end_s), "done": False}
    fs = case2._fieldset()
    pclass = make_pclass()
    pset = kio.resume_from_checkpoint(fs, pclass, a.ckpt)
    kernels = [ri.AdvectionRK4_3D_KELP]                                                   # lifetime_s comes from the checkpoint's saved config (CK7)
    clock = kio.kelp_run_clock(pset)
    res["clock_at_resume"] = dict(t=float(clock.t), step_next=int(clock.step_next), next_id=int(clock.next_id), capacity=int(clock.capacity))
    t_prev = float(clock.t)
    t0 = time.perf_counter()
    res["segments"] = []
    for t_end in [e for e in segment_ends(days) if t_prev < e <= float(a.end_s)]:
        execute_segment(pset, kernels, out, t_prev, t_end)
        res["segments"].append(str(segment_file(out, t_end)))
        t_prev = t_end
    res["run_s"] = time.perf_counter() - t0
    clock = kio.kelp_run_clock(pset)
    res["final_clock"] = dict(t=float(clock.t), step_next=int(clock.step_next), next_id=int(clock.next_id), capacity=int(clock.capacity))
    res["dump"] = state_dump(pset, out / "dump.npz")
    res["done"] = True
    (out / "result.json").write_text(json.dumps(res, default=str))
    print(json.dumps(res, default=str)[:2000])


# ======================================================================================================================== the chain and the driver
def _bin(repo=None) -> Path:
    return Path(repo or REPO) / "orchestra" / "bin"


def common_args(a) -> list:
    return ["--days", str(a.days), "--r", str(a.r), "--lifetime-s", repr(float(a.lifetime_s)), "--seed", str(a.seed)]


def sub_command(mode, a, out_dir, extra=(), repo=None) -> list:
    repo = Path(repo or REPO)
    return [str(_bin(repo) / "run"), "python", str(repo / "bench" / "soak.py"), mode, "--out-dir", str(out_dir), *common_args(a), *extra]


def chain_command(a, out_dir, repo=None) -> list:
    """The locked chain command line: machine lock (exclusive), then the gpu lock, then a wall limit, then the chain (all under `repo`)."""
    repo = Path(repo or REPO)
    bin_dir = _bin(repo)
    return [sys.executable, str(bin_dir / "lock.py"), "machine", "--exclusive", "--", sys.executable, str(bin_dir / "lock.py"), "gpu", "--",
            "timeout", "-s", "KILL", str(int(a.wall_limit_s)), str(bin_dir / "run"), "python", str(repo / "bench" / "soak.py"), "chain",
            "--out-dir", str(out_dir), *common_args(a), *(["--profile"] if getattr(a, "profile", False) else [])]


def launch_env(out_dir, lifetime_s: float = LIFETIME_DEFAULT) -> dict:
    """The run environment of every soak process: cuda device, cycle-mode run config (continuity + residual, `lifetime_s`: BL9), asynchronous output; the capacity is set
    by the worker."""
    e = dict(os.environ)
    e["PARCELS_KELP_DEVICE"] = "cuda"
    e["ORCHESTRA_GPU_LOCK"] = "held"
    e["PARCELS_KELP_OUTPUT_MODE"] = "async"
    e.pop("PARCELS_KELP_MESH", None)
    e.pop("PARCELS_KELP_CAPACITY", None)
    cfg = Path(out_dir) / "kelp_soak.toml"
    cfg.write_text(f'mesh_path = "{case2.MESH}"\nw_source = "continuity"\nw_surface = "residual"\non_exhausted = "cycle"\n'
                   f'lifetime_s = {float(lifetime_s)!r}\n')
    e["PARCELS_KELP_CONFIG"] = str(cfg)
    return e


def _run_logged(cmd, log, env, cwd=REPO) -> int:
    with open(log, "w") as f:
        return subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=cwd, env=env, start_new_session=True).wait()


def compare_pair(out: Path, pair: dict) -> dict:
    """SK6 for one pair: the soak's dump at the dump time against the resumed child's, per id bitwise, and the overlapping output files bitwise."""
    child = out / f"resume_{pair['name']}"
    r = {"pair": pair["name"], "ckpt_s": pair["ckpt_s"], "dump_s": pair["dump_s"]}
    rj = child / "result.json"
    if not rj.exists() or not json.loads(rj.read_text()).get("done"):
        r.update({"status": "child did not finish", "differences": None, "flag": True})
        return r
    with np.load(out / f"dump_{pair['name']}.npz") as za, np.load(child / "dump.npz") as zb:
        a_, b_ = {k: za[k] for k in za.files}, {k: zb[k] for k in zb.files}
    dp = dump_problems(a_, b_)
    files, fp = [], []
    for f in sorted(child.glob("seg_*.parquet")):
        other = out / "seg" / f.name
        pr = table_problems(other, f) if other.exists() else [f"{f.name}: no such file in the soak run"]
        files.append(f.name)
        fp += [f"{f.name}: {x}" for x in pr]
    r.update({"status": "run", "n_ids_soak": int(len(a_["particle_id"])), "n_ids_resume": int(len(b_["particle_id"])), "dump_problems": dp, "overlap_files": files,
              "overlap_problems": fp, "differences": len(dp) + len(fp), "flag": bool(dp or fp)})
    return r


def chain(a):
    out = Path(a.out_dir)
    env = dict(os.environ)
    t0 = time.perf_counter()
    res = {"driver": "bench/soak.py chain", "chain_started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    rc = _run_logged(sub_command("worker", a, out, ["--profile"] if getattr(a, "profile", False) else []), out / "worker.log", env)   # resume children are never profiled (SK6)
    res["worker_exit_code"] = rc
    wj = out / "worker.json"
    worker_res = json.loads(wj.read_text()) if wj.exists() else {}
    res["worker"] = worker_res
    res["analysis"] = analyze(worker_res) if worker_res.get("samples") else None
    days = int(a.days)
    sk6 = {"pairs": [], "status": "run" if days >= SK6_PAIRS[0]["min_days"] else f"not run (--days {days} < 33)"}
    if worker_res.get("done"):
        for p in sk6_pairs_run(days):
            ck = out / f"ckpt_{p['name']}.npz"
            cdir = out / f"resume_{p['name']}"
            cdir.mkdir(parents=True, exist_ok=True)
            rc2_ = _run_logged(sub_command("resume", a, cdir, ["--ckpt", str(ck), "--end-s", repr(p["ckpt_s"] + RESUME_RUNTIME_S)]), cdir / "run.log", env)
            r = compare_pair(out, p)
            r["child_exit_code"] = rc2_
            sk6["pairs"].append(r)
        if days < SK6_PAIRS[1]["min_days"] and days >= SK6_PAIRS[0]["min_days"]:
            sk6["note"] = f"second pair (61.5 -> 63.5 d) not run (--days {days} < 64)"
    sk6["restart_difference_flag"] = any(p.get("flag") for p in sk6["pairs"]) if sk6["pairs"] else None
    res["sk6"] = sk6
    an = res["analysis"] or {}
    res["flags"] = {"sk3": (an.get("sk3") or {}).get("flag"), "sk4": (an.get("sk4") or {}).get("flag"), "sk5": (an.get("sk5") or {}).get("flag"),
                    "late_count": an.get("late_flag"), "restart_difference": sk6["restart_difference_flag"]}
    res["chain_wall_s"] = time.perf_counter() - t0
    (out / "soak_result.json").write_text(json.dumps(res, default=str))
    print("CHAIN_DONE", rc, json.dumps(res["flags"]))
    return 0 if rc == 0 else 1


def _existing_parent(p: Path) -> Path:
    p = Path(p).resolve()
    while not p.exists():
        p = p.parent
    return p


def run(a):
    out_dir = Path(a.out_dir)
    est = sk9_precheck(a.days, a.r, a.lifetime_s, shutil.disk_usage(_existing_parent(out_dir)).free, mem_available_bytes())
    print(sk9_text(est), flush=True)
    if not est["ok"]:
        print("[soak] SK9: disk or host memory is short; stopping for the human (exit 4)")
        return 4
    if a.precheck_only:
        return 0
    import bench
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(a.json_dir).mkdir(parents=True, exist_ok=True)
    tag = f"_{a.tag}" if a.tag else ""
    jp = Path(a.json_dir) / f"soak_gpu_{a.days}d{tag}.json"
    rj = out_dir / "soak_result.json"
    if rj.exists():
        rj.unlink()
    env = launch_env(out_dir, a.lifetime_s)
    cmd = chain_command(a, out_dir)
    smi_before = case2.nvidia_smi_state()
    t0 = time.perf_counter()
    rc = _run_logged(cmd, out_dir / "run.log", env)
    total = time.perf_counter() - t0
    smi_after = case2.nvidia_smi_state()
    chain_res = json.loads(rj.read_text()) if rj.exists() else {}
    status = "ok" if rc == 0 and chain_res.get("worker", {}).get("done") else ("timeout_or_killed" if rc in (124, -9, 137) else "error")
    out = {"driver": "bench/soak.py", "bench_commit": case2.sh(["git", "rev-parse", "HEAD"], cwd=REPO),
           "bench_dirty": bool(case2.sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO)),
           "case": "G5.8 soak (SK1): Peru, M31 cycle mode, RK4 3-D KELP, continuity + residual, dt 1200 s, daily releases of layout (a), lifetime kernel, async output",
           "scaled": is_scaled(a.days, a.r, a.lifetime_s),
           "sk1_params": {"days": a.days, "r": a.r, "lifetime_s": a.lifetime_s, "seed": a.seed},
           "sk1_defaults": {"days": DAYS_DEFAULT, "r": R_DEFAULT, "lifetime_s": LIFETIME_DEFAULT},
           "sk9": est, "status": status, "exit_code": rc, "wall_total_s": total, "wall_limit_s": a.wall_limit_s,
           "peak_rss_tree_kb": case2.resource.getrusage(case2.resource.RUSAGE_CHILDREN).ru_maxrss,
           "result": chain_res, "gpu_before": smi_before, "gpu_after": smi_after, "environment": bench.env_block("fork_gpu"),
           "env": {k: env.get(k) for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_OUTPUT_MODE", "PARCELS_KELP_CONFIG")},
           "run_dir": str(out_dir), "log": str(out_dir / "run.log")}
    jp.write_text(json.dumps(out, indent=1, default=str))
    print(f"[soak] {status} rc={rc} flags={chain_res.get('flags')} -> {jp}")
    return 0 if status == "ok" else 1


def build_parser():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "chain", "worker", "resume"):
        p = sub.add_parser(name)
        p.add_argument("--out-dir", required=True)
        p.add_argument("--days", type=int, default=DAYS_DEFAULT, help="simulated days (smokes only; the G5.8 run uses 100)")
        p.add_argument("--r", type=int, default=R_DEFAULT, help="releases per day (smokes only; the G5.8 run uses 66,000)")
        p.add_argument("--lifetime-s", type=float, default=LIFETIME_DEFAULT, help="lifetime kernel age limit, s (smokes only)")
        p.add_argument("--seed", type=int, default=SEED)
        if name in ("run", "chain", "worker"):
            p.add_argument("--profile", action="store_true", help="host-time profile of the execute segments (pyinstrument; worker only, SK6 resume children never profiled)")
        if name == "run":
            p.add_argument("--json-dir", required=True)
            p.add_argument("--wall-limit-s", type=float, default=21600.0)
            p.add_argument("--tag", default="")
            p.add_argument("--precheck-only", action="store_true", help="print the SK9 precheck and exit (0, or 4 if short)")
        if name == "chain":
            p.add_argument("--wall-limit-s", type=float, default=0.0)
        if name == "resume":
            p.add_argument("--ckpt", required=True)
            p.add_argument("--end-s", type=float, required=True)
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.days < 1 or a.r < 1 or a.lifetime_s <= 0:
        print("[soak] --days, --r and --lifetime-s must be positive")
        return 2
    if a.cmd == "run":
        return run(a)
    if a.cmd == "chain":
        return chain(a)
    if a.cmd == "resume":
        resume(a)
        return 0
    t = time.perf_counter()
    try:
        res = worker(a)
        res["worker_wall_s"] = time.perf_counter() - t
        (Path(a.out_dir) / "worker.json").write_text(json.dumps(res, default=str))
        print("EXECUTE_S", res["execute_s"])
        return 0
    except BaseException:                                                                # noqa: BLE001
        import traceback
        wj = Path(a.out_dir) / "worker.json"
        r = json.loads(wj.read_text()) if wj.exists() else {}
        r["error"] = traceback.format_exc()
        wj.write_text(json.dumps(r, default=str))
        raise


if __name__ == "__main__":
    sys.exit(main())
