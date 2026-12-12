"""Helpers of the P5b G4.2d file (test_g42d_builtin_lifetime_gpu.py) and of its child process (scripts/g42d_child.py); MERGE_SPEC v1.79 BL5-BL7, BL10, BL11, v1.47 HD2 /
HD4, v1.63 SB1 / SB3, v1.60 GS2; tolerances.yaml P5b.G4.2d. Owner: test-engineer (P5-T4k). Written from the contract and the public interfaces only.

The scenarios, the comparison (BL10 (1)-(6)) and the driver process are the runloop suite's (tests/contract/runloop/_bl.py, scripts/bl_driver.py; reused by import
through the path, never edited here). This module adds the stream suite's child-process plumbing and the SB3-type recorder.

RULES (as _streamlib.py): no assert / pytest.fail here; helpers return data and lists of problems; the test file asserts.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUNLOOP = HERE.parent / "runloop"
if str(RUNLOOP) not in sys.path:
    sys.path.insert(0, str(RUNLOOP))

import _streamlib as S  # noqa: E402
from p0lib import REPO  # noqa: E402

BIG = 1_000_000
FUNCS = ("searchsorted", "isin", "sort", "argsort", "unique", "concatenate", "copy", "nonzero", "flatnonzero", "where")
METHODS = {"copy", "sort", "argsort", "searchsorted", "nonzero"}
PREFIXES = ("parcels.kelp", "parcels.gpu")


def run_python_child(script: Path, args, device: str, timeout=5400) -> dict:
    """`script` through orchestra/bin/run in a fresh interpreter, environment of the suite without PARCELS_KELP_* and PARCELS_KELP_DEVICE = `device` ("cuda" | "cpu");
    the parent's context is closed first (CX5 / GS2). Never started by check.py (MP3). -> {"rc", "tail", "stdout", "stderr"}."""
    import os
    S.release_parent_context()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = device
    cmd = [str(REPO / "orchestra" / "bin" / "run"), "python", str(script), *[str(a) for a in args]]
    try:
        p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    finally:
        restore_parent_context()
    return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "tail": f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"}


def restore_parent_context() -> None:
    """After a child process: re-activate this process's primary context (D-134, the library's own repair after a numba.cuda.close()), so that the tests that follow
    (G4.3a: numba.cuda.jit) find a live context as they do after the other tests of the suite."""
    from parcels.gpu.cuda._context import ensure_live_context
    ensure_live_context()


def _size(a) -> int:
    if isinstance(a, np.ndarray):
        return int(a.size)
    if isinstance(a, (list, tuple)):
        return int(sum(x.size if isinstance(x, np.ndarray) else 0 for x in a)) or len(a)
    return 0


class Recorder:
    """numpy's searchsorted, isin, sort, argsort, unique, concatenate, copy, nonzero, flatnonzero and where wrapped to record the largest argument length of each call made
    from a `parcels.kelp.*` or `parcels.gpu.*` module (the caller's module is read from the calling frame), and the ndarray methods copy / sort / argsort / searchsorted /
    nonzero through a `sys.setprofile` hook on `c_call` events. An array argument counts by its size, a list / tuple of arrays (concatenate) by the sum of the sizes."""

    def __init__(self):
        self.calls = []                                    # (function, largest argument length, caller "module:line") of the current step

    def wrap(self, name, fn):
        rec = self

        def wrapper(*args, **kw):
            f = sys._getframe(1)
            mod = f.f_globals.get("__name__", "")
            if mod.startswith(PREFIXES):
                n = max([_size(a) for a in args] + [_size(v) for v in kw.values()] + [0])
                rec.calls.append((f"np.{name}", n, f"{mod}:{f.f_lineno}"))
            return fn(*args, **kw)

        wrapper.__name__ = name
        return wrapper

    def profile(self, frame, event, arg):
        if event == "c_call":
            name = getattr(arg, "__name__", None)
            if name in METHODS:
                me = getattr(arg, "__self__", None)
                if isinstance(me, np.ndarray):
                    mod = frame.f_globals.get("__name__", "")
                    if mod.startswith(PREFIXES):
                        self.calls.append((f"ndarray.{name}", int(me.size), f"{mod}:{frame.f_lineno}"))


def recorder_problems() -> list[str]:
    """The test of the test: the recorder sees a 10^6-element call of each wrapped function and method made from a module named parcels.gpu.* / parcels.kelp.*, and none
    from elsewhere. Pure (no CUDA)."""
    out = []
    rec = Recorder()
    originals = {n: getattr(np, n) for n in FUNCS}
    try:
        for n in FUNCS:
            setattr(np, n, rec.wrap(n, originals[n]))
        a = np.arange(BIG)
        g = {"__name__": "parcels.gpu.device._fake", "np": np}
        exec("def f(a):\n    np.searchsorted(a, 5); np.isin(a, [1]); np.sort(a); np.argsort(a); np.unique(a); np.concatenate([a, a]); np.copy(a)\n"
             "    np.nonzero(a); np.flatnonzero(a); np.where(a > 3)\n", g)
        g["f"](a)
        seen = {c[0] for c in rec.calls if c[1] >= BIG}
        for n in FUNCS:
            if f"np.{n}" not in seen:
                out.append(f"the recorder does not see np.{n} called from parcels.gpu.*")
        rec.calls = []
        np.searchsorted(a, 5)                              # from this module: not recorded
        if rec.calls:
            out.append("a call from outside parcels.gpu / parcels.kelp is recorded")
        g2 = {"__name__": "parcels.kelp.run._fake"}
        exec("def h(a):\n    a.copy(); a.nonzero(); a.sort(); a.argsort(); a.searchsorted(1)\n", g2)
        sys.setprofile(rec.profile)
        try:
            g2["h"](np.arange(BIG))
        finally:
            sys.setprofile(None)
        seen = {c[0] for c in rec.calls if c[1] >= BIG}
        for n in sorted(METHODS):
            if f"ndarray.{n}" not in seen:
                out.append(f"the profile hook does not see ndarray.{n}")
    finally:
        for n, fn in originals.items():
            setattr(np, n, fn)
    return out
