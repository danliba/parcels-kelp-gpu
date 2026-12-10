#!/usr/bin/env python3
"""Machine-wide locks for the one GPU and for quiet benchmark runs.

Locks live in ~/.orchestra-locks/, outside the repository, so every worktree shares them.

  gpu      exclusive: one GPU suite or GPU run at a time (the 6 GB card is never shared)
  machine  check.py holds it SHARED for every test run; perf-runner holds it EXCLUSIVE,
           so a benchmark starts only when no test is running and blocks new ones meanwhile.

Waiting is bounded: after --timeout seconds (else $ORCHESTRA_LOCK_TIMEOUT, else 1800 s) the wait gives up with a
message naming the holder(s) from /proc/locks, and exits 75 on the command line (LockTimeout in Python). A held lock
is never taken by force.

Command line:  lock.py gpu [--timeout S] -- <command...>
               lock.py machine --exclusive [--timeout S] -- <command...>
               lock.py --selftest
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
DEFAULT_TIMEOUT_S = 1800.0
POLL_S = 0.2
EXIT_TIMEOUT = 75                                  # EX_TEMPFAIL


class LockTimeout(RuntimeError):
    """The lock stayed held by someone else for the whole timeout; it was not taken."""


def timeout_s(value=None) -> float:
    """The wait limit in seconds: `value` if given, else $ORCHESTRA_LOCK_TIMEOUT, else DEFAULT_TIMEOUT_S."""
    raw = value if value is not None else os.environ.get("ORCHESTRA_LOCK_TIMEOUT", DEFAULT_TIMEOUT_S)
    try:
        t = float(raw)
    except (TypeError, ValueError):
        t = float("nan")
    if not 0 < t < float("inf"):
        raise ValueError(f"lock timeout must be a positive number of seconds, got {raw!r}")
    return t


def holders(path: Path) -> list[str]:
    """Who holds the flock on `path`, from /proc/locks: 'pid N (exclusive|shared): <command line>'."""
    try:
        st = os.stat(path)
        lines = Path("/proc/locks").read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        f = line.split()                     # "1: FLOCK  ADVISORY  WRITE 1234 08:20:5678 0 EOF"; waiters have "->"
        if len(f) < 6 or f[1] != "FLOCK":
            continue
        try:
            major, minor, ino = f[5].split(":")
            if (int(major, 16), int(minor, 16), int(ino)) != (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino):
                continue
        except ValueError:
            continue
        pid = f[4]
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
        except OSError:
            cmd = "?"
        kind = "exclusive" if f[3] == "WRITE" else "shared"
        out.append(f"pid {pid} ({kind}): {cmd[:300]}")
    return out


@contextlib.contextmanager
def held(name: str, exclusive: bool = True, announce: bool = True, timeout: float | str | None = None):
    limit = timeout_s(timeout)
    LOCKDIR.mkdir(parents=True, exist_ok=True)
    path = LOCKDIR / f"{name}.lock"
    kind = "exclusive" if exclusive else "shared"
    with open(path, "a+") as f:
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        t0 = time.monotonic()
        waited = False
        while True:
            try:
                fcntl.flock(f, mode | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                pass
            if not waited:
                waited = True
                if announce:
                    print(f"[lock] waiting for {name} lock ({kind}, timeout {limit:.0f} s)",
                          file=sys.stderr, flush=True)
            left = limit - (time.monotonic() - t0)
            if left <= 0:
                who = holders(path)
                raise LockTimeout(
                    f"[lock] TIMEOUT: gave up after {limit:.0f} s waiting for the {name} lock ({kind}); held by: "
                    + ("; ".join(who) if who else f"unknown (no holder of {path} found in /proc/locks)")
                    + ". The lock was NOT taken. If the holder is this command's own parent, a lock is nested "
                    "(deadlock): do not wrap a command that takes the lock itself.")
            time.sleep(min(POLL_S, left))
        if waited and announce:
            print(f"[lock] got {name} after {time.monotonic() - t0:.0f} s", file=sys.stderr, flush=True)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if "--" not in argv or not argv or argv[0] == "--":
        print(__doc__)
        return 2
    name = argv[0]
    opts = argv[1: argv.index("--")]
    exclusive = name == "gpu" or "--exclusive" in opts
    timeout = None
    if "--timeout" in opts:
        i = opts.index("--timeout")
        timeout = opts[i + 1] if i + 1 < len(opts) else ""
    try:
        timeout_s(timeout)
    except ValueError as e:
        print(f"lock.py: {e}", file=sys.stderr)
        return 2
    cmd = argv[argv.index("--") + 1:]
    try:
        with held(name, exclusive=exclusive, timeout=timeout):
            return subprocess.call(cmd)
    except LockTimeout as e:
        print(e, file=sys.stderr, flush=True)
        return EXIT_TIMEOUT


# ---------------------------------------------------------------- self-test (scratch lock directory only)

HOLDER = ("import fcntl, sys, time; f = open(sys.argv[1], 'a+'); "
          "fcntl.flock(f, fcntl.LOCK_EX if sys.argv[2] == 'ex' else fcntl.LOCK_SH); "
          "print('ready', flush=True); time.sleep(float(sys.argv[3]))")


def selftest() -> int:
    import tempfile
    global LOCKDIR
    real = LOCKDIR
    LOCKDIR = Path(tempfile.mkdtemp(prefix="lock-selftest-"))
    saved_env = os.environ.pop("ORCHESTRA_LOCK_TIMEOUT", None)
    results: list[tuple[str, bool]] = []
    procs: list[subprocess.Popen] = []

    def hold(name, how, seconds):
        LOCKDIR.mkdir(parents=True, exist_ok=True)
        p = subprocess.Popen([sys.executable, "-I", "-c", HOLDER, str(LOCKDIR / f"{name}.lock"), how, str(seconds)],
                             stdout=subprocess.PIPE, text=True)
        procs.append(p)
        assert p.stdout.readline().strip() == "ready"
        return p

    def case(label, fn):
        try:
            ok = bool(fn())
        except Exception as e:                                       # noqa: BLE001 - reported as a FAIL
            print(f"     {label}: {type(e).__name__}: {e}")
            ok = False
        results.append((label, ok))
        print(f"{'ok  ' if ok else 'FAIL'} {label}")

    def times_out(name, exclusive, timeout, holder_pid):
        t0 = time.monotonic()
        try:
            with held(name, exclusive=exclusive, announce=False, timeout=timeout):
                return False                                         # got a held lock: wrong
        except LockTimeout as e:
            return (f"pid {holder_pid} " in str(e) and "NOT taken" in str(e)
                    and timeout <= time.monotonic() - t0 < timeout + 5)

    def still_held(name, holder):
        with open(LOCKDIR / f"{name}.lock", "a+") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return holder.poll() is None                         # held, holder alive: nothing was forced
            fcntl.flock(f, fcntl.LOCK_UN)
            return False

    def cli(args, env_extra=None):
        env = {**os.environ, "ORCHESTRA_LOCKDIR": str(LOCKDIR), **(env_extra or {})}
        return subprocess.run([sys.executable, "-I", __file__, *args], env=env, capture_output=True, text=True,
                              timeout=60)

    try:
        # allowed
        def free_lock():
            with held("a", announce=False, timeout=1):
                return True
        case("free lock: acquired at once", free_lock)

        def shared_with_shared():
            hold("b", "sh", 30)
            with held("b", exclusive=False, announce=False, timeout=1):
                return True
        case("shared lock while another shared holder runs: acquired", shared_with_shared)

        def wait_then_get():
            p = hold("c", "ex", 1)
            t0 = time.monotonic()
            with held("c", announce=False, timeout=20):
                return p.wait(10) == 0 and time.monotonic() - t0 >= 0.5
        case("lock released during the wait: acquired before the timeout", wait_then_get)

        def cli_runs_command():
            r = cli(["d", "--timeout", "2", "--", sys.executable, "-c", "raise SystemExit(3)"])
            return r.returncode == 3
        case("CLI on a free lock: runs the command, returns its exit code", cli_runs_command)

        # still refused: times out, names the holder, never forces
        def ex_vs_ex():
            p = hold("e", "ex", 30)
            return times_out("e", True, 0.5, p.pid) and still_held("e", p)
        case("exclusive held: exclusive wait times out naming the holder pid; lock still held", ex_vs_ex)

        def sh_vs_ex():
            p = hold("f", "sh", 30)
            return times_out("f", True, 0.5, p.pid) and still_held("f", p)
        case("shared held: exclusive wait times out naming the holder pid; lock still held", sh_vs_ex)

        def ex_vs_sh():
            p = hold("g", "ex", 30)
            return times_out("g", False, 0.5, p.pid) and still_held("g", p)
        case("exclusive held: shared wait times out naming the holder pid; lock still held", ex_vs_sh)

        def env_timeout():
            p = hold("h", "ex", 30)
            os.environ["ORCHESTRA_LOCK_TIMEOUT"] = "0.5"
            t0 = time.monotonic()
            try:
                with held("h", announce=False):
                    return False
            except LockTimeout as e:
                return f"pid {p.pid} " in str(e) and time.monotonic() - t0 < 5
            finally:
                os.environ.pop("ORCHESTRA_LOCK_TIMEOUT", None)
        case("$ORCHESTRA_LOCK_TIMEOUT sets the limit when no timeout is given", env_timeout)

        def cli_timeout():
            p = hold("i", "ex", 30)
            marker = LOCKDIR / "ran"
            r = cli(["i", "--exclusive", "--timeout", "0.5", "--", sys.executable, "-c",
                     f"open({str(marker)!r}, 'w').close()"])
            return (r.returncode == EXIT_TIMEOUT and "TIMEOUT" in r.stderr and f"pid {p.pid} " in r.stderr
                    and not marker.exists() and still_held("i", p))
        case("CLI on a held lock: exit 75, names the holder, command NOT run, lock still held", cli_timeout)

        def nested():
            r = cli(["j", "--exclusive", "--timeout", "5", "--", sys.executable, "-I", __file__, "j", "--exclusive",
                     "--timeout", "0.5", "--", "true"])
            return r.returncode == EXIT_TIMEOUT and "TIMEOUT" in r.stderr and "lock.py j" in r.stderr
        case("nested lock (the perf-runner deadlock): inner wait times out naming the outer lock.py", nested)

        def bad_timeouts():
            for v in ("0", "-1", "abc", "inf", ""):
                try:
                    timeout_s(v)
                    return False
                except ValueError:
                    pass
            r = cli(["k", "--timeout", "0", "--", "true"])
            r2 = cli(["k", "--", "true"], {"ORCHESTRA_LOCK_TIMEOUT": "never"})
            return r.returncode == 2 and r2.returncode == 2 and timeout_s(None) == DEFAULT_TIMEOUT_S
        case("invalid timeouts (0, negative, text, inf, missing) are refused; default 1800 s", bad_timeouts)
    finally:
        for p in procs:
            p.kill()
            p.wait()
        LOCKDIR = real
        if saved_env is not None:
            os.environ["ORCHESTRA_LOCK_TIMEOUT"] = saved_env
    fails = sum(not ok for _, ok in results)
    print(f"\n{len(results) - fails}/{len(results)} cases passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
