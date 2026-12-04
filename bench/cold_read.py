"""The cold-read wrapper of G5.2 (MERGE_SPEC v1.71 DW2 (3), DW3, DW4; P5-I1). A bench file: never in src/, not an interfaces file.

For the run's process it replaces the module attribute ``parcels.gpu.device._device.read_record_host``, RT4 (iii)'s patch point (the
reader thread looks it up at every read, so the wrapper sees every read, the setup cold loads included). The replacement calls
``os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)`` on every forcing file of the run (open read-only, call, close, per file), then
calls the original with the same five positional arguments (ds, record, mesh, config, staging). The files are the u and v files, plus
the W file for FILE; no T / S in case 2. The runner passes them as absolute paths taken from the run's own file arguments, never
derived from ``ds``. No root is needed: any readable descriptor of the file will do; the call drops the file's clean pages that no
process has mapped from the page cache. The wrapper keeps RT4 (i)'s hook rules (no CUDA call, no CUDA import, errors propagate) and
times its own drop per call with ``time.perf_counter`` (TM1).

Usage in a worker process (before the first ``execute`` of the set):

    import cold_read
    with cold_read.installed([u_path, v_path]) as cr:
        pset.execute(...)
    summary = cr.summary(bytes_per_record=58_188_000)      # goes into the run JSON

``summary`` holds the per-call drop and read times, the reader time with and without the drop time, and DW2 (4)'s evidence: the median
and the minimum read throughput per record (bytes read / reader time without the drop time). ``cold_flag(cold_summary, warm_median_s)``
applies DW2 (4)'s flag: "cold read not achieved" unless the cold run's median reader time is above the warm 2M run's median.
"""
import contextlib
import os
import statistics
import time

_DEVICE_MODULE = "parcels.gpu.device._device"


class ColdReader:
    """The state of one installation: the file list and the per-call records."""

    def __init__(self, paths):
        paths = [os.fspath(p) for p in paths]
        bad = [p for p in paths if not os.path.isabs(p)]
        if bad:
            raise ValueError(f"cold_read: forcing file paths must be absolute (the run's own file arguments), got {bad}")
        if not paths:
            raise ValueError("cold_read: no forcing file given")
        self.paths = paths
        self.calls: list = []                   # {"record", "drop_s", "read_s"} per call, in call order
        self._original = None
        self._module = None

    def drop(self) -> float:
        """posix_fadvise(DONTNEED) on every file; returns the time it took (perf_counter)."""
        t0 = time.perf_counter()
        for p in self.paths:
            fd = os.open(p, os.O_RDONLY)
            try:
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            finally:
                os.close(fd)
        return time.perf_counter() - t0

    def wrapper(self, ds, record, mesh, config, staging):
        drop_s = self.drop()
        t0 = time.perf_counter()
        out = self._original(ds, record, mesh, config, staging)          # errors propagate (RT4 (i))
        self.calls.append({"record": int(record), "drop_s": float(drop_s), "read_s": float(time.perf_counter() - t0)})
        return out

    def install(self) -> "ColdReader":
        import importlib

        self._module = importlib.import_module(_DEVICE_MODULE)
        if self._original is not None:
            raise RuntimeError("cold_read: already installed")
        self._original = self._module.read_record_host
        self._module.read_record_host = self.wrapper
        return self

    def uninstall(self) -> None:
        if self._original is not None:
            self._module.read_record_host = self._original
            self._original = None

    def summary(self, bytes_per_record: int) -> dict:
        reads = [c["read_s"] for c in self.calls]
        drops = [c["drop_s"] for c in self.calls]
        thr = [bytes_per_record / r for r in reads if r > 0]
        return {
            "paths": list(self.paths), "n_calls": len(self.calls), "bytes_per_record": int(bytes_per_record),
            "drop_s": {"total": float(sum(drops)), "median": statistics.median(drops) if drops else None,
                       "max": max(drops) if drops else None},
            "reader_s_without_drop": {"median": statistics.median(reads) if reads else None, "max": max(reads) if reads else None,
                                      "total": float(sum(reads))},
            "reader_s_with_drop": {"median": statistics.median([a + b for a, b in zip(reads, drops)]) if reads else None},
            "throughput_bytes_per_s": {"median": statistics.median(thr) if thr else None, "min": min(thr) if thr else None},
            "calls": list(self.calls),
        }


@contextlib.contextmanager
def installed(paths):
    cr = ColdReader(paths).install()
    try:
        yield cr
    finally:
        cr.uninstall()


def cold_flag(cold_summary: dict, warm_median_s) -> dict:
    """DW2 (4): the run is flagged "cold read not achieved" if its median reader time (without the drop time) is not above the warm 2M
    run's median. Returns {"cold_read_not_achieved": bool, "cold_median_s", "warm_median_s"}."""
    cold = cold_summary["reader_s_without_drop"]["median"]
    flagged = cold is None or warm_median_s is None or not (cold > warm_median_s)
    return {"cold_read_not_achieved": bool(flagged), "cold_median_s": cold, "warm_median_s": warm_median_s}
