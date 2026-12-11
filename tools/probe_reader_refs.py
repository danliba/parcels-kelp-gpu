"""Read-only probe for P5-B4b (D-215, SK4): does anything of the reader-thread machinery (registry entries, the finalizer's box, the
threads) hold a strong reference to the GPU set, its buffers, or keep them after the set is dropped?

Runs one W10 10k GPU set as two execute calls (like tests/contract/gpu/_g42lib.run_set), then reports: (1) whether the set is reachable
from the registry / the finalizer box (breadth-first over gc.get_referents); (2) after ``del`` and gc.collect(): is the set dead, is the
thread gone, is the registry empty, are the staging buffers dead; (3) RSS before the run, after the run, after the drop.
No instrumentation of src or tests; run under the gpu lock:
    orchestra/bin/run python orchestra/bin/lock.py gpu --timeout 21600 -- orchestra/bin/run python tools/probe_reader_refs.py
"""
from __future__ import annotations

import contextlib
import gc
import os
import sys
import tempfile
import threading
import weakref
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tests/contract/gpu"), str(REPO / "tests/contract")]
os.environ.setdefault("NUMBA_CACHE_DIR", tempfile.mkdtemp(prefix="probe_numba_"))


def rss_mb() -> float:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024.0
    return float("nan")


def reachable(roots, target, limit=200000):
    """Breadth-first over gc.get_referents from roots; returns a path of type names to target, or None."""
    seen = {id(r) for r in roots}
    frontier = [(r, [type(r).__name__]) for r in roots]
    n = 0
    while frontier and n < limit:
        nxt = []
        for obj, path in frontier:
            for ref in gc.get_referents(obj):
                n += 1
                if ref is target:
                    return path + [type(ref).__name__]
                if id(ref) in seen or isinstance(ref, (type, type(os), type(len))):
                    continue
                seen.add(id(ref))
                nxt.append((ref, path + [type(ref).__name__]))
        frontier = nxt
    return None


def main() -> None:
    import p2lib
    import _gpulib as G
    import parcels.gpu.device._device as dev
    import parcels.kelp.run.interfaces as ri

    rel = p2lib.release_set()
    tmp = Path(tempfile.mkdtemp(prefix="probe_refs_"))
    print(f"rss start {rss_mb():.1f} MB")
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    with G.gpu_run_env(tmp):
        for n in (36, 72):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=float(n) * G.DT, verbose_progress=False)
            print(f"after execute({n}) rss {rss_mb():.1f} MB, reader threads alive: "
                  f"{[t.name for t in threading.enumerate() if t.name == dev.READER_THREAD]}")
    sets = [o for o in gc.get_objects() if type(o).__name__ == "_GpuSet"]
    print("GPU sets alive:", len(sets))
    gpu = sets[0]
    bufs = gpu.bufs
    set_ref, bufs_ref = weakref.ref(gpu), weakref.ref(bufs[0]["u"]) if hasattr(bufs[0]["u"], "__weakref__") else None
    thread_ref = weakref.ref(gpu._thread)
    entries = list(dev._READER_REGISTRY)
    roots = entries + [gpu._reader_box]
    print("registry entries:", len(entries), "box keys:", list(gpu._reader_box))
    print("set reachable from registry entries / box:", reachable(roots, gpu))
    print("staging buffers reachable from registry entries / box:", reachable(roots, bufs[0]))
    fin = [o for o in gc.get_objects() if isinstance(o, weakref.finalize)]
    print("finalize objects:", len(fin), "set reachable from them:", [reachable([f], gpu) for f in fin if f.alive][:2])
    del roots, entries, fin, sets, gpu, bufs
    rss_run = rss_mb()
    del pset
    gc.collect()
    print(f"after del+gc: set dead={set_ref() is None}, bufs dead={bufs_ref is None or bufs_ref() is None}, thread dead={thread_ref() is None}, "
          f"registry={len(dev._READER_REGISTRY)}, reader threads alive="
          f"{[t.name for t in threading.enumerate() if t.name == dev.READER_THREAD]}")
    print(f"rss run {rss_run:.1f} MB -> after drop {rss_mb():.1f} MB")
    G.release_parent_context() if hasattr(G, "release_parent_context") else None


if __name__ == "__main__":
    with contextlib.suppress(BrokenPipeError):
        main()
