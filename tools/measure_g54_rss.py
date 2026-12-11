"""P5-B4c (D-215, SK4): where does the host RSS of the G5.4 looped-run child grow? Read-only measurement; no instrumentation in src or tests.

Runs tests/contract/stream/scripts/g54_child.py (--mode run) as a child under the machine (shared) and gpu (exclusive) locks, and samples
/proc/<child>/ from this parent: every POLL_S seconds (RSS, threads), and at once when result.json shows a new day sample (RSS, smaps_rollup,
a per-mapping-class breakdown of /proc/<pid>/smaps, thread count / names, anon arena count). Writes DIR/measure.json (+ smaps_dayNN.json.gz
for a few days: every mapping with its Rss). Mapping classes (Rss in kB):
  heap          [heap] (the brk main arena)
  arena         anon rw-p mapping whose start is 64 MiB aligned and size <= 64 MiB (a glibc non-main malloc arena heap)
  thread_stack  anon rw-p mapping of 8 MiB (+- 16 kB) not 64 MiB aligned (a pthread stack, guard page split off)
  anon_other    other anonymous mappings (large malloc mmaps, numpy, CUDA host allocations without a path)
  device        /dev/nvidia*, /dev/dri*, /dev/dxg, anon_inode:*, /dev/shm and memfd (driver / device mappings)
  file          every other file-backed mapping (libraries, mmapped data, parquet, ...)
  stack         [stack]; vdso etc. are 'other'
Usage (label names the run; the control needs the _device.py of 5390f4d9 checked out first):
    python tools/measure_g54_rss.py --label fix1 [--env MALLOC_ARENA_MAX=2]
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "orchestra/bin"))
import lock  # noqa: E402

POLL_S = 2.0
MIB = 1 << 20
SAVE_DAYS = {2, 12, 20, 32}


def classify(start: int, end: int, perms: str, path: str) -> str:
    size = end - start
    if path == "[heap]":
        return "heap"
    if path == "[stack]":
        return "stack"
    if path.startswith("/dev/nvidia") or path.startswith("/dev/dri") or path.startswith("/dev/dxg") or path.startswith("anon_inode:") \
            or path.startswith("/dev/shm") or path.startswith("/memfd:") or path.startswith("/dev/zero"):
        return "device"
    if path.startswith("["):
        return "other"
    if path:
        return "file"
    if not perms.startswith("rw"):
        return "anon_other"
    if start % (64 * MIB) == 0 and size <= 64 * MIB:
        return "arena"
    if abs(size - 8 * MIB) <= 16 * 1024:
        return "thread_stack"
    return "anon_other"


def read_smaps(pid: int):
    maps = []
    cur = None
    with open(f"/proc/{pid}/smaps") as f:
        for line in f:
            head = line.split()
            if "-" in head[0] and len(head[0].split("-")) == 2 and not line.startswith(("Rss", "Pss", "Size")) and ":" not in head[0]:
                a, b = head[0].split("-")
                cur = dict(start=int(a, 16), end=int(b, 16), perms=head[1], path=head[5] if len(head) > 5 else "", rss=0, anon=0)
                maps.append(cur)
            elif cur is not None and head[0] == "Rss:":
                cur["rss"] = int(head[1])
            elif cur is not None and head[0] == "Anonymous:":
                cur["anon"] = int(head[1])
    return maps


def breakdown(maps):
    cls = collections.defaultdict(lambda: dict(rss_kb=0, anon_kb=0, n=0, n_resident=0))
    for m in maps:
        c = classify(m["start"], m["end"], m["perms"], m["path"])
        d = cls[c]
        d["rss_kb"] += m["rss"]
        d["anon_kb"] += m["anon"]
        d["n"] += 1
        d["n_resident"] += 1 if m["rss"] > 0 else 0
        m["cls"] = c
    return {k: dict(v) for k, v in cls.items()}


def status_fields(pid: int):
    out = {}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            k, _, v = line.partition(":")
            if k in ("VmRSS", "RssAnon", "RssFile", "RssShmem", "VmHWM", "Threads", "VmSize"):
                out[k] = int(v.split()[0])
    return out


def rollup(pid: int):
    out = {}
    try:
        with open(f"/proc/{pid}/smaps_rollup") as f:
            for line in f:
                p = line.split()
                if len(p) >= 2 and p[0].endswith(":") and p[1].isdigit():
                    out[p[0][:-1]] = int(p[1])
    except OSError:
        pass
    return out


def threads(pid: int):
    names = collections.Counter()
    try:
        for t in os.listdir(f"/proc/{pid}/task"):
            try:
                names[Path(f"/proc/{pid}/task/{t}/comm").read_text().strip()] += 1
            except OSError:
                pass
    except OSError:
        pass
    return dict(names)


def n_samples(result: Path) -> int:
    try:
        return len(json.loads(result.read_text()).get("samples", []))
    except (OSError, ValueError):
        return -1


def sample(pid: int, day, save_dir: Path | None):
    try:
        maps = read_smaps(pid)
        st = status_fields(pid)
        cls = breakdown(maps)
        rec = dict(t=time.time(), day=day, status=st, rollup=rollup(pid), classes=cls, threads=threads(pid),
                   n_arenas=cls.get("arena", {}).get("n", 0),
                   n_arenas_resident=cls.get("arena", {}).get("n_resident", 0))
        if day is not None and day in SAVE_DAYS and save_dir is not None:
            with gzip.open(save_dir / f"smaps_day{day:02d}.json.gz", "wt") as f:
                json.dump([m for m in maps if m["rss"] > 0 or m["cls"] in ("arena", "thread_stack")], f)
        return rec
    except (OSError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--env", action="append", default=[], help="KEY=VALUE for the child (e.g. MALLOC_ARENA_MAX=2)")
    ap.add_argument("--outroot", default=str(REPO / "tools" / "_measure_out"))
    a = ap.parse_args()
    out = Path(a.outroot) / a.label
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(kv.split("=", 1) for kv in a.env)
    cmd = [str(REPO / "orchestra/bin/run"), "python", str(REPO / "tests/contract/stream/scripts/g54_child.py"), "--mode", "run", "--out", str(out / "child")]
    with lock.held("machine", exclusive=False), lock.held("gpu"):
        dev = subprocess.run(["git", "-C", str(REPO), "hash-object", "src/parcels/gpu/device/_device.py"], capture_output=True, text=True).stdout.strip()
        proc = subprocess.Popen(cmd, env=env, stdout=open(out / "child.stdout", "w"), stderr=subprocess.STDOUT)
        pid = proc.pid                                   # orchestra/bin/run execs: the same pid is the python child
        result = out / "child" / "result.json"
        recs, seen, last = [], 0, 0.0
        t0 = time.time()
        while proc.poll() is None:
            n = n_samples(result)
            if n > seen:
                seen = n
                r = sample(pid, n, out)
                if r:
                    recs.append(r)
            elif time.time() - last >= POLL_S * 2:
                r = sample(pid, None, None)
                if r:
                    recs.append(r)
            else:
                time.sleep(0.25)
                continue
            last = time.time()
            time.sleep(0.25)
        rc = proc.returncode
        (out / "measure.json").write_text(json.dumps(dict(label=a.label, env=a.env, device_blob=dev, rc=rc, wall_s=time.time() - t0, records=recs)))
    print(f"{a.label}: rc={rc}, days sampled {seen}, device blob {dev}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
