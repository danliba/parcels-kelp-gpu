"""KELP asynchronous output and forcing-file identity (contract v1 Phase 5 rows; MERGE_SPEC v1.72 AO1-AO8, v1.77 AC12).

Implementation module ``parcels.gpu.stream._stream`` bound into ``parcels.gpu.stream.interfaces`` (MERGE_SPEC v1.8, v1.27, v1.47
DM6). It defines every contract name itself and never imports ``parcels.gpu.stream.interfaces`` (the two constants are repeated
here with the stub's values). It imports no grid-specific module (GB4), neither ``numba.cuda`` nor ``parcels.gpu.cuda`` (CX1), and
the writer thread makes no CUDA call (CX3): it reads only its staging buffer and calls ``pyarrow``.

Writes of the KELP path (MERGE_SPEC v1.39 O1, AO1). ``parcels._core.particlefile.ParticleFile.write`` hands every write of a set on
the KELP path to ``kelp_write`` (created lazily per ParticleFile, kept as ``ParticleFile._kelp_stream``); ``ParticleFile.close``
calls ``finish``. In both modes every write is exactly one call ``writer.write_table(table, ...)`` on the file's own
``pyarrow.parquet.ParquetWriter`` instance, the method looked up through the instance at each call, in output-time order (AO4).

* "sync": the main thread builds the Arrow table and writes (Phase 4's behaviour).
* "async": the main thread copies the written fields of the written rows into one of ``STAGING_BUFFERS`` host staging buffers
  (AO3) and hands it to the daemon thread ``parcels-kelp-writer``; with both buffers busy it waits for the older write
  (back-pressure, AO4). A failure in the writer thread is kept with the output time of the write; the main thread re-raises it,
  chained and naming ``t=<seconds>``, at the next step boundary (``check_error``, called by the run loop), at the next output, or
  at the close of the file, which first waits for every pending write (AO4, AO6).
"""
from __future__ import annotations

import hashlib
import os
import queue
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

#: The constants of ``parcels.gpu.stream.interfaces`` (not bound there; repeated so that this module never imports it).
OUTPUT_MODE_ENV: str = "PARCELS_KELP_OUTPUT_MODE"
STAGING_BUFFERS: int = 2
WRITER_THREAD = "parcels-kelp-writer"


# ============================================================================================================ output mode (AO2)
def resolve_output_mode(environ: Mapping[str, str] | None = None, device: str = "cpu") -> str:
    """The output mode of a KELP-path run (MERGE_SPEC v1.72 AO2): unset -> "async" on "cuda", "sync" on "cpu"; "async" / "sync"
    (exact) -> that value; anything else, "" included -> ValueError naming OUTPUT_MODE_ENV and the value. No CUDA call."""
    env = os.environ if environ is None else environ
    if OUTPUT_MODE_ENV not in env:
        return "async" if device == "cuda" else "sync"
    value = env[OUTPUT_MODE_ENV]
    if value in ("async", "sync"):
        return value
    raise ValueError(f"{OUTPUT_MODE_ENV}={value!r} is not a valid output mode: use 'async' or 'sync' (exact, lower case), or "
                     f"leave it unset (MERGE_SPEC v1.72 AO2)")


# ================================================================================================================ statistics (AO8)
@dataclass(frozen=True)
class OutputStats:
    """Counters and times of a set's output writes on the KELP path (MERGE_SPEC v1.72 AO8); see the stub's docstring."""

    mode: str
    writes: int
    rows: int
    bytes_staged: int
    write_s: tuple
    backpressure_count: int
    backpressure_s: float
    overlap_s: float


def _covered(a: float, b: float, waits: list) -> float:
    """Length of [a, b] covered by the (possibly overlapping) intervals ``waits``."""
    cov, hi = 0.0, a
    for w0, w1 in sorted(x for x in waits if x[1] > a and x[0] < b):
        lo = max(w0, hi, a)
        top = min(w1, b)
        if top > lo:
            cov += top - lo
            hi = top
    return cov


class OutputState:
    """The output counters of one set (``run.out``); shared by the files the set writes, so the figures accumulate over execute
    calls. Updated by the thread that writes (under the lock) and by the main thread."""

    def __init__(self, mode: str):
        self.mode = mode
        self.lock = threading.Lock()
        self.writes = 0
        self.rows = 0
        self.bytes_staged = 0
        self.write_s: list = []
        self.backpressure_count = 0
        self.backpressure_s = 0.0
        self.writer_iv: list = []          # (start, end) of each write on the writer thread, perf_counter
        self.wait_iv: list = []            # (start, end) of each wait of the main thread for the writer
        self.current = None                # the FileStream of the file being written (check_error)

    def snapshot(self) -> OutputStats:
        with self.lock:
            overlap = 0.0
            if self.mode == "async":
                waits = list(self.wait_iv)
                overlap = float(sum((b - a) - _covered(a, b, waits) for a, b in self.writer_iv))
            return OutputStats(mode=self.mode, writes=int(self.writes), rows=int(self.rows), bytes_staged=int(self.bytes_staged),
                               write_s=tuple(float(x) for x in self.write_s), backpressure_count=int(self.backpressure_count),
                               backpressure_s=float(self.backpressure_s), overlap_s=max(0.0, overlap))


def kelp_output_stats(pset) -> OutputStats:
    """The ``OutputStats`` of a ParticleSet on the KELP path (MERGE_SPEC v1.72 AO8). A set that never wrote output on the KELP
    path -> ValueError naming the set's state."""
    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("kelp_output_stats: this ParticleSet has not run on the KELP path (no KELP run state yet; MERGE_SPEC v1.72 AO8)")
    out = getattr(run, "out", None)
    if out is None:
        raise ValueError("kelp_output_stats: this ParticleSet is on the KELP path but has not written output yet (no output "
                         "file was passed to execute; MERGE_SPEC v1.72 AO8)")
    return out.snapshot()


# ============================================================================================================ the writer (AO1-AO6)
def _fmt_t(t) -> str:
    t = float(t)
    return str(int(t)) if t == int(t) else repr(t)


def _table(names, arrays):
    import pyarrow as pa
    return pa.table({name: pa.array(arrays[name]) for name in names})


class FileStream:
    """The write path of one ParticleFile on the KELP path (created at its first write)."""

    def __init__(self, writer, out: OutputState):
        self.writer = writer                     # the file's pyarrow.parquet.ParquetWriter instance (AO4)
        self.out = out
        self.mode = out.mode
        self.error = None                        # (t, exception) of the first failed write of the writer thread
        self.error_raised = False
        self.bufs: list = [None] * STAGING_BUFFERS       # per staging buffer {column: ndarray(capacity, ...)}, allocated on first use
        self.free: queue.Queue = queue.Queue()
        self.jobs: queue.Queue = queue.Queue()
        self.thread = None
        out.current = self

    # ------------------------------------------------------------------------------------------------------ main thread API
    def write(self, columns: Mapping[str, tuple], t, n_cap_hint: int) -> None:
        """One output write. ``columns`` = {name: (source array, row index or None)} in file column order: the rows to write are
        ``source[index]`` (all of ``source`` if the index is None). "sync": the table is built and written here. "async": the rows
        are copied into a staging buffer (AO3) and handed to the writer thread."""
        names = list(columns)
        n = 0
        if names:
            src0, idx0 = columns[names[0]]
            n = len(src0) if idx0 is None else len(idx0)
        if self.mode == "sync":
            t0 = time.perf_counter()
            self._write_table(_table(names, {nm: (a if i is None else a[i]) for nm, (a, i) in columns.items()}), n)
            t1 = time.perf_counter()
            with self.out.lock:
                self.out.writes += 1
                self.out.rows += n
                self.out.write_s.append(t1 - t0)
            return
        self._raise_if_failed()
        slot = self._acquire()
        buf = self._fit(slot, names, columns, max(n, int(n_cap_hint)))
        nbytes = 0
        for name in names:
            src, idx = columns[name]
            view = buf[name][:n]
            if idx is None:
                view[...] = src
            else:
                np.take(src, idx, axis=0, out=view, mode="clip")
            nbytes += int(view.nbytes)
        with self.out.lock:
            self.out.bytes_staged += nbytes
        self.jobs.put((slot, n, float(t)))

    def _write_table(self, table, n: int) -> None:
        # one row group per write (MERGE_SPEC O1): pyarrow splits above its 1 Mi-row default; an empty write is unchanged. The
        # method is looked up through the writer instance at every call (AO4).
        if n > 0:
            self.writer.write_table(table, row_group_size=n)
        else:
            self.writer.write_table(table)

    def _acquire(self) -> int:
        """A free staging buffer (index); waits for the older pending write if both are busy (back-pressure, AO4)."""
        if self.thread is None:
            for i in range(STAGING_BUFFERS):
                self.free.put(i)
            self.thread = threading.Thread(target=self._loop, name=WRITER_THREAD, daemon=True)
            self.thread.start()
        try:
            return self.free.get_nowait()
        except queue.Empty:
            pass
        t0 = time.perf_counter()
        slot = self.free.get()
        t1 = time.perf_counter()
        with self.out.lock:
            self.out.backpressure_count += 1
            self.out.backpressure_s += t1 - t0
            self.out.wait_iv.append((t0, t1))
        return slot

    def _fit(self, slot: int, names, columns, cap: int):
        """The staging buffer ``slot`` (exclusively the main thread's until it is handed over), allocated or grown to hold ``cap``
        rows of ``names``; ``cap`` is at least the rows of this write and the hint (the set's length, an upper bound of any write)."""
        buf = self.bufs[slot]
        if buf is not None and list(buf) == list(names) and all(
                len(buf[nm]) >= cap and buf[nm].dtype == columns[nm][0].dtype for nm in names):
            return buf
        buf = {nm: np.empty((cap,) + columns[nm][0].shape[1:], dtype=columns[nm][0].dtype) for nm in names}
        self.bufs[slot] = buf
        return buf

    # ------------------------------------------------------------------------------------------------------- writer thread
    def _loop(self) -> None:
        while True:
            job = self.jobs.get()
            if job is None:
                return
            slot, n, t = job
            if self.error is None:
                t0 = time.perf_counter()
                try:
                    buf = self.bufs[slot]
                    table = _table(list(buf), {k: v[:n] for k, v in buf.items()})
                    self._write_table(table, n)
                except BaseException as exc:                                   # noqa: BLE001  (re-raised on the main thread, AO6)
                    self.error = (t, exc)
                else:
                    t1 = time.perf_counter()
                    with self.out.lock:
                        self.out.writes += 1
                        self.out.rows += n
                        self.out.write_s.append(t1 - t0)
                        self.out.writer_iv.append((t0, t1))
            self.free.put(slot)

    # --------------------------------------------------------------------------------------------------------------- errors
    def _built_error(self):
        t, exc = self.error
        err = RuntimeError(f"the asynchronous output write at t={_fmt_t(t)} failed: {type(exc).__name__}: {exc} "
                           f"(MERGE_SPEC v1.72 AO6); the run stops and the output file is closed")
        err.__cause__ = exc
        return err

    def _raise_if_failed(self) -> None:
        if self.error is not None and not self.error_raised:
            self.error_raised = True
            raise self._built_error() from self.error[1]

    def check_error(self) -> None:
        """Step-boundary check (AO6): re-raise a failed write of the writer thread, once."""
        self._raise_if_failed()

    def finish(self):
        """Wait for every pending write and stop the writer thread (AO4: the file is complete when execute returns). Returns the
        exception of a failed write that has not been raised yet (AO6), else None. Idempotent."""
        th = self.thread
        if th is not None:
            t0 = time.perf_counter()
            self.jobs.put(None)
            th.join()
            t1 = time.perf_counter()
            with self.out.lock:
                self.out.wait_iv.append((t0, t1))
            self.thread = None
        if self.out.current is self:
            self.out.current = None
        if self.error is not None and not self.error_raised:
            self.error_raised = True
            return self._built_error()
        return None


def kelp_write(pfile, pset, columns: Mapping[str, np.ndarray], t, n_cap_hint: int) -> None:
    """One write of a ParticleFile for a set on the KELP path (called by ``ParticleFile.write`` after it has created the file's
    ``ParquetWriter``); ``columns`` = {name: (source array, row index or None)}, see ``FileStream.write``."""
    run = pset._kelp
    out = getattr(run, "out", None)
    if out is None:
        out = run.out = OutputState(run.output_mode)
    fs = getattr(pfile, "_kelp_stream", None)
    if fs is None or fs.writer is not pfile._writer:
        fs = pfile._kelp_stream = FileStream(pfile._writer, out)
    out.current = fs
    fs.write(columns, t, n_cap_hint)


def check_error(run) -> None:
    """The step-boundary hook of the run loop (AO6): cheap when there is nothing to raise."""
    out = getattr(run, "out", None)
    if out is not None:
        fs = out.current
        if fs is not None and fs.error is not None:
            fs.check_error()


# ================================================================================================ forcing identity (AC12)
@dataclass(frozen=True)
class ForcingFileId:
    """Identity of one forcing file (MERGE_SPEC v1.77 AC12); see the stub's docstring."""

    path: str
    size: int
    sha256: str


_IDENTITY_CACHE: dict = {}
_IDENTITY_LOCK = threading.Lock()


def forcing_file_identity(paths: Sequence[str]) -> tuple[ForcingFileId, ...]:
    """The identities of ``paths`` in the given order (MERGE_SPEC v1.77 AC12): realpath, size and the sha256 of the whole file,
    computed at most once per process per file (cache key: realpath, size, st_mtime_ns, st_ino). A missing or unreadable file ->
    OSError naming it. No CUDA call."""
    out = []
    for p in paths:
        real = os.path.realpath(os.fspath(p))
        try:
            st = os.stat(real)
        except OSError as exc:
            raise OSError(exc.errno, f"forcing file {os.fspath(p)!r} cannot be read: {exc.strerror}", real) from exc
        key = (real, int(st.st_size), int(st.st_mtime_ns), int(st.st_ino))
        with _IDENTITY_LOCK:
            digest = _IDENTITY_CACHE.get(key)
        if digest is None:
            h = hashlib.sha256()
            try:
                with open(real, "rb") as fh:
                    for block in iter(lambda: fh.read(1 << 22), b""):
                        h.update(block)
            except OSError as exc:
                raise OSError(exc.errno, f"forcing file {os.fspath(p)!r} cannot be read: {exc.strerror}", real) from exc
            digest = h.hexdigest()
            with _IDENTITY_LOCK:
                _IDENTITY_CACHE[key] = digest
        out.append(ForcingFileId(path=real, size=int(st.st_size), sha256=digest))
    return tuple(out)
