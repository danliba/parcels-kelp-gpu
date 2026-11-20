#!/usr/bin/env python3
"""Machine-wide locks for the one GPU and for quiet benchmark runs.

Locks live in ~/.orchestra-locks/, outside the repository, so every worktree shares them.

  gpu      exclusive: one GPU suite or GPU run at a time (the 6 GB card is never shared)
  machine  check.py holds it SHARED for every test run; perf-runner holds it EXCLUSIVE,
           so a benchmark starts only when no test is running and blocks new ones meanwhile.

Command line:  lock.py gpu -- <command...>
               lock.py machine --exclusive -- <command...>
In Python:     from lock import held;  with held("gpu"): ...
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

LOCKDIR = Path(os.environ.get("ORCHESTRA_LOCKDIR", Path.home() / ".orchestra-locks"))


@contextlib.contextmanager
def held(name: str, exclusive: bool = True, announce: bool = True):
    LOCKDIR.mkdir(parents=True, exist_ok=True)
    path = LOCKDIR / f"{name}.lock"
    with open(path, "a+") as f:
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        try:
            fcntl.flock(f, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            if announce:
                print(f"[lock] waiting for {name} lock ({'exclusive' if exclusive else 'shared'})",
                      file=sys.stderr, flush=True)
            t0 = time.time()
            fcntl.flock(f, mode)
            if announce:
                print(f"[lock] got {name} after {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def main(argv: list[str]) -> int:
    if "--" not in argv or not argv:
        print(__doc__)
        return 2
    name = argv[0]
    exclusive = name == "gpu" or "--exclusive" in argv[: argv.index("--")]
    cmd = argv[argv.index("--") + 1:]
    with held(name, exclusive=exclusive):
        return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
