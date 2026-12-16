"""Helpers of the G5.3 files (test_g53_async_output.py, test_g53_stock_readable.py, test_g53_writer_error.py; MERGE_SPEC v1.72 AO1-AO8, v1.25 C6 as extended
by AO2; tolerances.yaml P5.G5.3.*). Owner: test-engineer (P5-T4b). Written from the contract and the public interfaces only.

RULES (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5), as _streamlib.py: no assert / pytest.fail here; an exception raised outside a
test file is class "other" unless its innermost repository frame is under src/parcels/ (a stub's NotImplementedError is class "stub"). Helpers return data
(or lists of problems); the test files assert. Nothing here imports an implementation module: the contract names come from the interfaces modules.

THE WRITER PATCH POINT. The contract names no writer function. Every Parquet row group of the fork is written by `pyarrow.parquet.ParquetWriter.write_table`
(stock Parcels' ParticleFile.write, v1.39 O1), whichever thread calls it, so "a writer delayed 1 s per write" (AO4) and "a writer monkeypatched to raise at the
third write" (AO6) are patches of that one method (a class attribute; restored after the block). The patch records which thread made each call and when.

THE TWO CASES of async_equals_sync (tolerances.yaml P5.G5.3 async_equals_sync quantity):
  (i)  W10, 1 day (72 steps), the p0 golden 10k release set, default Particle, outputs every 4 h (7 writes);
  (ii) M31, 3 days (216 steps), 3000 particles released at each of t = 0, 1 d, 2 d (rows 0-8999 of the p0 set, ids 0-8999), a user lifetime kernel deleting at
       age >= 1 day (user float64 `age`), outputs every 1200 s (217 writes).
Each case runs with PARCELS_KELP_OUTPUT_MODE = sync, = async and = async with the writer delayed 1 s per write. One user kernel after the KELP kernel records,
at every step, the live thread names and the number of outputs handed over minus the writes finished (AO3, AO4); it reads and writes no particle value in case (i)
(a no-op for the particles), so the files of the three modes are comparable.
"""
from __future__ import annotations

import contextlib
import dataclasses
import functools
import gc
import hashlib
import logging
import math
import os
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

import _gpulib as G
import _streamlib as S
import p2lib
from p0lib import REPO

DT = 1200.0
DAY = 86400.0
DELAY_S = 1.0                               # "the writer delayed 1 s per write" (AO4, tolerances.yaml P5.G5.3 async_equals_sync quantity)
WRITER_THREAD = "parcels-kelp-writer"       # AO3
BYTES_PER_ROW_DEFAULT_PARTICLE = 30         # AO3: t float64 + x, y, z float32 + particle_id int64 + kelp_status, failure_reason int8
CASES = {
    "i": dict(kind="w10", runtime=DAY, outputdt=14400.0, steps=72, writes=7, capacity=12000),
    "ii": dict(kind="m31", runtime=3 * DAY, outputdt=1200.0, steps=216, writes=217, capacity=10000, per_day=3000, lifetime_s=DAY),
}
MODES = ("sync", "async", "async_delayed")


def mode_value(mode: str) -> str:
    """The value of PARCELS_KELP_OUTPUT_MODE of a run mode."""
    return "sync" if mode == "sync" else "async"


def env_name() -> str:
    from parcels.gpu.stream.interfaces import OUTPUT_MODE_ENV
    return OUTPUT_MODE_ENV


def staging_buffers() -> int:
    from parcels.gpu.stream.interfaces import STAGING_BUFFERS
    return STAGING_BUFFERS


@functools.cache
def age_class():
    import parcels
    return parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))


def lifetime_kernel(max_age_s: float):
    """SL7 idiom: age += dt; Delete where age >= max_age_s."""
    import parcels

    def Lifetime(particles, fieldset):                      # noqa: N802 (Parcels kernel naming)
        particles.age = particles.age + particles.dt
        particles.state = np.where(particles.age >= max_age_s, parcels.StatusCode.Delete, particles.state)

    return Lifetime


# ------------------------------------------------------------------------------------------------------------- the writer patch
class InjectedWriterError(RuntimeError):
    """The error a patched writer raises (AO6)."""


@contextlib.contextmanager
def writer_patch(delay_s: float = 0.0, raise_at: int | None = None, exc: BaseException | None = None):
    """Patch pyarrow.parquet.ParquetWriter.write_table for the block: sleep delay_s before each write; raise `exc` at the raise_at-th call (1-based).
    Yields {"calls": [{"n", "thread", "t0", "t1" (set when the original returned), "writer" (id of the ParquetWriter instance the call was made on), "writer_type",
    "rows" (the table's num_rows)}], "others": [names of calls of the lower-level or alternative write paths: pyarrow.parquet.write_table, ParquetWriter.write,
    ParquetWriter.write_batch; AO4 says none is made in their place]}."""
    import pyarrow.parquet as pq
    orig = pq.ParquetWriter.write_table
    log: dict = {"calls": [], "others": []}
    saved = {"write": pq.ParquetWriter.write, "write_batch": pq.ParquetWriter.write_batch, "module_write_table": pq.write_table}

    def other(name, fn):
        def wrapped_other(*args, **kwargs):
            log["others"].append(name)
            return fn(*args, **kwargs)
        return wrapped_other

    def wrapped(self, table, *args, **kwargs):
        rec = {"n": len(log["calls"]) + 1, "thread": threading.current_thread().name, "t0": time.perf_counter(), "writer": id(self),
               "writer_type": type(self).__name__, "rows": int(getattr(table, "num_rows", -1))}
        log["calls"].append(rec)
        if delay_s:
            time.sleep(delay_s)
        if raise_at is not None and rec["n"] == raise_at:
            raise exc
        out = orig(self, table, *args, **kwargs)
        rec["t1"] = time.perf_counter()
        return out

    pq.ParquetWriter.write_table = wrapped
    pq.ParquetWriter.write = other("ParquetWriter.write", saved["write"])
    pq.ParquetWriter.write_batch = other("ParquetWriter.write_batch", saved["write_batch"])
    pq.write_table = other("pyarrow.parquet.write_table", saved["module_write_table"])
    try:
        yield log
    finally:
        pq.ParquetWriter.write_table = orig
        pq.ParquetWriter.write = saved["write"]
        pq.ParquetWriter.write_batch = saved["write_batch"]
        pq.write_table = saved["module_write_table"]


def write_call_problems(calls: list, others: list, group_rows: list, thread: str) -> list[str]:
    """AO4 (clarified 2026-12-03, D-176 (1)): the write_table calls of ONE execute on the KELP path. Exactly one call per write (= per row group, an empty write
    included) on ONE ParquetWriter instance (the file's), n = 1 .. W in call order with the n-th call writing the n-th row group's rows, every call made by
    `thread`, and no other call of the write paths (`others`). Returns the problems (empty = holds)."""
    out = []
    if len(calls) != len(group_rows):
        out.append(f"{len(calls)} write_table calls for {len(group_rows)} row groups (one call per write expected)")
    writers = {c["writer"] for c in calls}
    if len(writers) != 1:
        out.append(f"the calls were made on {len(writers)} ParquetWriter instances (one per file, one file here)")
    types = {c["writer_type"] for c in calls}
    if types and types != {"ParquetWriter"}:
        out.append(f"the writer instance's type: {sorted(types)}")
    if [c["n"] for c in calls] != list(range(1, len(calls) + 1)):
        out.append("the calls are not numbered 1 .. W in call order")
    bad = [c["n"] for c, r in zip(calls, group_rows) if c["rows"] != r]
    if bad:
        out.append(f"calls {bad[:5]} wrote a table whose row count differs from the row group at that position (output-time order)")
    wrong = sorted({c["thread"] for c in calls} - {thread})
    if wrong:
        out.append(f"calls made by threads {wrong}, expected {thread}")
    if others:
        out.append(f"other write paths were called: {sorted(set(others))}")
    return out


@contextlib.contextmanager
def info_logs():
    """The messages of the `parcels` logger at INFO (list of str)."""
    lg = logging.getLogger("parcels")
    old = lg.level
    lg.setLevel(logging.INFO)
    try:
        with p2lib.capture_logs() as lines:
            yield lines
    finally:
        lg.setLevel(old)


def c6_lines(lines) -> list[str]:
    return [ln for ln in lines if ln.startswith("KELP path:") and "mesh_path=" in ln]


# ------------------------------------------------------------------------------------------------------------- the runs
def _w10_set():
    rel = p2lib.release_set()
    return p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])


def _m31_set(c):
    import parcels
    rel = p2lib.release_set()[: 3 * c["per_day"]]
    t = np.repeat(np.arange(3) * int(DAY), c["per_day"]).astype(np.int64).astype("timedelta64[s]")
    return parcels.ParticleSet(fieldset=S.m31_fieldset(), pclass=age_class(), x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(), t=t)


@S.cached
def run(case: str, mode: str) -> dict:
    """One run of a case in a mode. Host data only: {"path", "device", "resolved" (resolve_output_mode of the run's environment), "stats" (OutputStats as a
    dict), "plan_staging_bytes", "names" (thread names at each user-kernel call), "pending" (outputs handed over minus writes finished at each call), "daemon" (the daemon flags of the live writer threads at each call),
    "calls" (the writer patch's records), "groups_at_return" (row groups readable the moment execute returned), "c6", "n_probe_calls", "run_s"}."""
    import pyarrow.parquet as pq
    import parcels
    import parcels.gpu.device.interfaces as di
    import parcels.gpu.stream.interfaces as si
    import parcels.kelp.run.interfaces as ri
    c = CASES[case]
    tmp = S.scratch(f"g53_{case}_{mode}_")
    path = tmp / "out.parquet"
    pset = _w10_set() if case == "i" else _m31_set(c)
    probe_log = {"names": [], "pending": [], "daemon": []}
    out: dict = {"path": str(path), "case": case, "mode": mode}
    try:
        with G.gpu_run_env(tmp, capacity=c["capacity"]), G.env_vars(**{env_name(): mode_value(mode)}), \
                writer_patch(DELAY_S if mode == "async_delayed" else 0.0) as wlog, info_logs() as lines:
            out["device"] = G.device_name_of_run()
            out["resolved"] = si.resolve_output_mode(os.environ, out["device"])        # a stub fails here, before any stepping
            outputdt = c["outputdt"]

            def Probe(particles, fieldset):                    # noqa: N802
                k = len(probe_log["names"])
                probe_log["names"].append(sorted(t.name for t in threading.enumerate()))
                probe_log["daemon"].append([t.daemon for t in threading.enumerate() if t.name == WRITER_THREAD])
                done = sum(1 for x in wlog["calls"] if "t1" in x)
                probe_log["pending"].append(int(math.floor(k * DT / outputdt + 1e-9)) + 1 - done)

            kernels = [ri.AdvectionRK4_3D_KELP] + ([lifetime_kernel(c["lifetime_s"])] if case == "ii" else []) + [Probe]
            pf = parcels.ParticleFile(path, outputdt=outputdt, mode="w")
            t0 = time.perf_counter()
            pset.execute(kernels, dt=DT, runtime=c["runtime"], output_file=pf, verbose_progress=False)
            out["run_s"] = time.perf_counter() - t0
            out["groups_at_return"] = pq.ParquetFile(str(path)).num_row_groups
            out["stats"] = dataclasses.asdict(si.kelp_output_stats(pset))
            out["plan_staging_bytes"] = int(di.kelp_device_plan(pset).staging_bytes)
            out["c6"] = c6_lines(lines)
        out["names"], out["pending"], out["daemon"] = probe_log["names"], probe_log["pending"], probe_log["daemon"]
        out["n_probe_calls"] = len(probe_log["names"])
        out["calls"] = [dict(x) for x in wlog["calls"]]
        out["others"] = list(wlog["others"])
    finally:
        del pset
        gc.collect()
    return out


@S.cached
def run_writer_error(raise_at: int) -> dict:
    """AO6: the case (i) run in mode async with a writer that raises InjectedWriterError at its raise_at-th write. -> {"raised", "type", "message", "chain"
    (types and messages down the __cause__ / __context__ chain), "injected_in_chain", "cause_is_set", "calls", "file_readable", "file_groups", "device"}."""
    import pyarrow.parquet as pq
    import parcels
    import parcels.kelp.run.interfaces as ri
    c = CASES["i"]
    tmp = S.scratch(f"g53_err{raise_at}_")
    path = tmp / "err.parquet"
    pset = _w10_set()
    injected = InjectedWriterError(f"injected writer failure at write {raise_at}")
    out: dict = {"raised": False, "injected": repr(injected)}
    try:
        with G.gpu_run_env(tmp, capacity=c["capacity"]), G.env_vars(**{env_name(): "async"}), writer_patch(0.0, raise_at, injected) as wlog:
            out["device"] = G.device_name_of_run()
            pf = parcels.ParticleFile(path, outputdt=c["outputdt"], mode="w")
            try:
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=c["runtime"], output_file=pf, verbose_progress=False)
            except BaseException as e:                         # noqa: BLE001  (the run's error is the observation)
                out["raised"] = True
                out["type"] = type(e).__name__
                out["message"] = str(e)
                out["cause_is_set"] = e.__cause__ is not None
                chain, cur, seen = [], e, set()
                while cur is not None and id(cur) not in seen:
                    seen.add(id(cur))
                    chain.append((type(cur).__name__, str(cur)))
                    out.setdefault("injected_in_chain", False)
                    out["injected_in_chain"] = out["injected_in_chain"] or cur is injected
                    cur = cur.__cause__ if cur.__cause__ is not None else cur.__context__
                out["chain"] = chain
        out["calls"] = [dict(x) for x in wlog["calls"]]
        try:
            f = pq.ParquetFile(str(path))
            out["file_readable"], out["file_groups"] = True, f.num_row_groups
        except Exception as e:                                 # noqa: BLE001
            out["file_readable"], out["file_groups"], out["file_error"] = False, None, repr(e)
    finally:
        del pset
        gc.collect()
    return out


@S.cached
def run_c6(device: str, value) -> dict:
    """A tiny W10 run (100 particles, 2 steps, no output file) on `device` ("cuda" through gpu_run_env, "cpu" with PARCELS_KELP_DEVICE removed) with
    PARCELS_KELP_OUTPUT_MODE = value (None: unset). -> {"c6": [the C6 lines], "raised", "type", "message"}. Used for the C6 `output_mode=` field and for the
    K3 (1) read of a bad value (AO2)."""
    import parcels.kelp.run.interfaces as ri
    tmp = S.scratch("g53_c6_")
    rel = p2lib.release_set()[:100]
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    out: dict = {"raised": False}
    cfg = p2lib.write_config(tmp / "c6.toml", **p2lib.DEFAULT)
    envs = {env_name(): value}
    try:
        if device == "cuda":
            ctx = G.gpu_run_env(tmp, capacity=1000)
        else:
            ctx = contextlib.ExitStack()
            ctx.enter_context(p2lib.kelp_env(config=cfg))
            ctx.enter_context(G.env_vars(**{G.DEVICE_ENV: None, G.CAPACITY_ENV: None}))
        with ctx, G.env_vars(**envs), info_logs() as lines:
            try:
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=2 * DT, verbose_progress=False)
            except BaseException as e:                         # noqa: BLE001
                out.update(raised=True, type=type(e).__name__, message=str(e))
            out["c6"] = c6_lines(lines)
    finally:
        del pset
        gc.collect()
    return out


# ------------------------------------------------------------------------------------------------------------- file comparison (AO1)
def _meta(md) -> dict:
    return {bytes(k): bytes(v) for k, v in (md or {}).items()}


def _same_bytes(a: np.ndarray, b: np.ndarray) -> bool:
    return a.dtype == b.dtype and a.shape == b.shape and np.ascontiguousarray(a).tobytes() == np.ascontiguousarray(b).tobytes()


def _first_diff_row(a: np.ndarray, b: np.ndarray) -> int:
    if a.dtype != b.dtype or a.shape != b.shape:
        return -1
    ua = np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1)
    ub = np.ascontiguousarray(b).view(np.uint8).reshape(len(b), -1)
    d = np.nonzero((ua != ub).any(axis=1))[0]
    return int(d[0]) if len(d) else -1


def file_problems(path_a, path_b, label_a="async", label_b="sync") -> list[str]:
    """AO1: column names, Arrow types, schema and field metadata, row-group count, and per row group every column's values bit for bit (NaN by pattern), in
    order. Empty list = equal. Every difference found is named (first rows only for values)."""
    import pyarrow.parquet as pq
    fa, fb = pq.ParquetFile(str(path_a)), pq.ParquetFile(str(path_b))
    sa, sb = fa.schema_arrow, fb.schema_arrow
    out = []
    if sa.names != sb.names:
        out.append(f"column names: {label_a} {sa.names} != {label_b} {sb.names}")
        return out
    for n in sa.names:
        if str(sa.field(n).type) != str(sb.field(n).type):
            out.append(f"Arrow type of {n}: {label_a} {sa.field(n).type} != {label_b} {sb.field(n).type}")
        if _meta(sa.field(n).metadata) != _meta(sb.field(n).metadata):
            out.append(f"field metadata of {n} differs")
    ma, mb = _meta(sa.metadata), _meta(sb.metadata)
    if ma != mb:
        keys = sorted({k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k)})
        out.append(f"schema metadata differs at keys {[k.decode(errors='replace') for k in keys]}")
    if fa.num_row_groups != fb.num_row_groups:
        out.append(f"row-group count: {label_a} {fa.num_row_groups} != {label_b} {fb.num_row_groups}")
        return out
    for g in range(fa.num_row_groups):
        ta, tb = fa.read_row_group(g), fb.read_row_group(g)
        if ta.num_rows != tb.num_rows:
            out.append(f"row group {g}: {ta.num_rows} rows != {tb.num_rows}")
            continue
        for n in sa.names:
            ca, cb = ta.column(n).to_numpy(), tb.column(n).to_numpy()
            if not _same_bytes(ca, cb):
                out.append(f"row group {g}, column {n}: values differ (first at row {_first_diff_row(ca, cb)})")
        if len(out) >= 8:
            break
    return out


def groups(path) -> list[dict]:
    """[{column: np.ndarray}] one dict per row group in file order."""
    import pyarrow.parquet as pq
    f = pq.ParquetFile(str(path))
    return [{n: t.column(n).to_numpy() for n in t.column_names} for t in (f.read_row_group(g) for g in range(f.num_row_groups))]


def last_rows_by_id(path) -> dict:
    """{column: array} of each particle's LAST row in the file, by ascending particle_id."""
    gs = groups(path)
    cols = {n: np.concatenate([g[n] for g in gs]) for n in gs[0]}
    pid = cols["particle_id"]
    ids, first_in_reversed = np.unique(pid[::-1], return_index=True)
    last = len(pid) - 1 - first_in_reversed
    return {n: v[last] for n, v in cols.items()}


def column_hashes(path) -> dict:
    """sha256 of every column's value bytes (the oracle_read.py recipe), n_rows, column names and Arrow type strings, read in this (fork) environment."""
    import pyarrow.parquet as pq
    tab = pq.read_table(str(path))
    return {"columns": tab.column_names, "types": [str(t) for t in tab.schema.types], "n_rows": tab.num_rows,
            "sha256": {n: hashlib.sha256(np.ascontiguousarray(tab.column(n).to_numpy()).tobytes()).hexdigest() for n in tab.column_names}}


# ------------------------------------------------------------------------------------------------------------- the stock reader (AO7)
ORACLE_READ = REPO / "tests" / "contract" / "output" / "scripts" / "oracle_read.py"      # the G3.2a reader script, reused read-only


def oracle_dump(path, out_json) -> dict:
    """oracle_read.py PATH OUT.json under orchestra/bin/run-oracle (stock Parcels, as v1.39 O10) -> the dump (or {"ok": False, "error": ...})."""
    import json
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PARCELS_KELP_DEVICE", None)
    p = subprocess.run([str(REPO / "orchestra" / "bin" / "run-oracle"), "python", "-I", str(ORACLE_READ), str(path), str(out_json)],
                       cwd=str(REPO), env=env, capture_output=True, text=True, timeout=1800)
    out = Path(out_json)
    if out.exists():
        return json.loads(out.read_text())
    return {"ok": False, "error": f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}"}
