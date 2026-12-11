"""Plumbing of the gpu suite (tests/contract/gpu; MERGE_SPEC v1.66 "suite gpu", v1.53 CX4-CX6, v1.47 DM7 / HD3, v1.60 GS1 / GS2).
Owner: test-engineer (P4-T4c).

1. CX4 collection check: importing this conftest FAILS (RuntimeError naming ORCHESTRA_GPU_LOCK, so pytest reports a
   conftest import error at collection, never a skip) unless ORCHESTRA_GPU_LOCK == "held". tests/check.py sets it only while
   it holds the gpu lock (`suite gpu --gpu`, `gates`, `freeze-ids`); a plain `pytest tests/contract/gpu` fails here.
2. HD3: numba-cuda's implicit-copy warning ("Host array used in CUDA kernel will incur copy overhead to/from device.", class
   NumbaPerformanceWarning; the exact text is not contracted) is an ERROR in every test of this directory (a filterwarnings
   mark added at collection), and NUMBA_CUDA_WARN_ON_IMPLICIT_COPY = 0 / NUMBA_DISABLE_PERFORMANCE_WARNINGS set are refused.
3. CX6: NUMBA_CACHE_DIR is a fresh per-session directory (set before any numba.cuda import; removed at the end), so compiled
   kernels never land in the source tree.
4. DM7: `import parcels.gpu.cuda` at module level. That import runs only the NumPy-2.5 shim of src/parcels/gpu/cuda/__init__.py
   (numpy only, no numba.cuda, no context), so CX2 and CX4 hold, and every scratch-kernel compile of the suite relies on it.
5. GS1 / GS2: `gs1_result`, the one 2,000,000-particle scenario of v1.60 GS1, run once per session in a CHILD process
   (_gs1_child.py) before any other test of the session creates a context, but only if a collected test asks for the fixture.
   The fixture never raises: it returns a dict (ok, returncode, stderr tail, the child's JSON), the consuming tests assert.
6. CX5: the session fixture closes the context (numba.cuda.close()) at the end of the session, if numba.cuda was imported.

RULE (tests/contract/conftest.py classify_failure): nothing here asserts; a failure raised from this file is class "other".
"""
from __future__ import annotations

import gc
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

# ---- 1. CX4: fail at collection, never skip -----------------------------------------------------------------------------
if os.environ.get("ORCHESTRA_GPU_LOCK") != "held":
    raise RuntimeError("ORCHESTRA_GPU_LOCK is not set to 'held': the gpu suite creates CUDA contexts and must run through "
                       "tests/check.py suite gpu --gpu (machine lock, then gpu lock; MERGE_SPEC v1.53 CX4)")

# ---- 2. HD3: the implicit-copy warning stays on --------------------------------------------------------------------------
if os.environ.get("NUMBA_CUDA_WARN_ON_IMPLICIT_COPY", "1") in ("0", "") or os.environ.get("NUMBA_DISABLE_PERFORMANCE_WARNINGS", "0") not in ("0", ""):
    raise RuntimeError("HD3: NUMBA_CUDA_WARN_ON_IMPLICIT_COPY must not be 0 and NUMBA_DISABLE_PERFORMANCE_WARNINGS must not be "
                       "set in the gpu suite (MERGE_SPEC v1.47 HD3)")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                       # _gpulib.py lives next to this file
sys.path.insert(0, str(HERE.parent))                # tests/contract (p0lib, p1lib, p2lib)

# ---- 3. CX6: per-session JIT cache directory (before numba.cuda is imported anywhere) -----------------------------------
_CACHE_DIR = Path(tempfile.mkdtemp(prefix="gpu_suite_numba_cache_"))
os.environ["NUMBA_CACHE_DIR"] = str(_CACHE_DIR)
if "numba" in sys.modules:                          # numba read its config before this file ran: set the live value too
    try:
        sys.modules["numba"].config.CACHE_DIR = str(_CACHE_DIR)
    except Exception:                               # pragma: no cover  (best effort; the environment variable is the contract)
        pass

# ---- 4. DM7: the NumPy 2.5 shim (numpy only; no context, CX2) -----------------------------------------------------------
import parcels.gpu.cuda  # noqa: E402,F401

from p0lib import REPO  # noqa: E402

HD3_FILTER = "error:.*Host array used in CUDA kernel:Warning"   # numba prefixes the message with ESC[1m; filters use re.match (OPEN-76, D-142)
# Environment note (found by P4-T4c): with NumPy 2.5.4, `import numba.cuda` (numba-cuda 0.30.4, numba_cuda/numba/cuda/np/npdatetime_helpers.py:31,
# `np.timedelta64("nat")`) raises NumPy's DeprecationWarning "The 'generic' unit for NumPy timedelta is deprecated", which pyproject.toml's
# `error::DeprecationWarning` turns into an ImportError. It is third-party code and not an HD3 matter; exactly this message is ignored here, for the
# gpu suite only (collection and tests), so that `import numba.cuda` (the tests', and parcels.gpu.cuda._step's once it exists) works.
NUMBA_CUDA_NUMPY25_NOISE = "ignore:The 'generic' unit for NumPy timedelta is deprecated:DeprecationWarning"


def pytest_configure(config):
    config.addinivalue_line("filterwarnings", NUMBA_CUDA_NUMPY25_NOISE)


def pytest_collection_modifyitems(config, items):
    """HD3: the implicit-copy warning is an error in every test of this directory."""
    mark = pytest.mark.filterwarnings(HD3_FILTER)
    for item in items:
        try:
            Path(str(item.fspath)).resolve().relative_to(HERE)
        except ValueError:
            continue
        item.add_marker(mark)


# ---- 5. GS1 / GS2 ---------------------------------------------------------------------------------------------------------
_GS1: dict = {}
GS1_TIMEOUT_S = 5400.0


def _run_gs1_child(out_dir: Path) -> dict:
    """The scenario once, in a fresh interpreter (sys.executable through orchestra/bin/run's environment is already ours: the
    suite itself runs under orchestra/bin/run via check.py), environment of the suite plus PARCELS_KELP_DEVICE=cuda, no
    PARCELS_KELP_CAPACITY (the default plan, v1.60 GS1). Returns a dict; never raises."""
    result_json = out_dir / "gs1_result.json"
    env = {k: v for k, v in os.environ.items() if k not in ("PARCELS_KELP_CAPACITY", "PARCELS_KELP_CONFIG", "PARCELS_KELP_MESH")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    cmd = [sys.executable, str(HERE / "_gs1_child.py"), "--out", str(result_json), "--workdir", str(out_dir)]
    try:
        p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=GS1_TIMEOUT_S)
        rc, out, err = p.returncode, p.stdout[-3000:], p.stderr[-4000:]
    except subprocess.TimeoutExpired as e:
        rc, out, err = -9, "", f"timeout after {GS1_TIMEOUT_S} s: {str(e.stderr)[-2000:]}"
    data = None
    if result_json.exists():
        try:
            data = json.loads(result_json.read_text())
        except ValueError:
            data = None
    return {"ok": rc == 0 and data is not None, "returncode": rc, "stdout_tail": out, "stderr_tail": err, "json": data}


@pytest.fixture(scope="session", autouse=True)
def _gpu_session(request, tmp_path_factory):
    """Session start: run the GS1 child first if any collected test requests `gs1_result` (GS2: before any other test of the
    session creates a context, and the parent creates none meanwhile). Session end: CX5 (close the context), remove the cache."""
    wanted = any("gs1_result" in getattr(it, "fixturenames", ()) for it in request.session.items)
    if wanted:
        _GS1.update(_run_gs1_child(tmp_path_factory.mktemp("gs1")))
    yield
    gc.collect()
    if "numba.cuda" in sys.modules:
        import parcels.gpu.device.interfaces as _di        # RL4 (v1.80, D-213): the check, outside any try; if it raises, no close
        getattr(_di, "ensure_reader_threads_stopped", lambda: None)()
        try:
            sys.modules["numba.cuda"].close()
        except Exception:                           # teardown must not turn a finished session into an error
            pass
    shutil.rmtree(_CACHE_DIR, ignore_errors=True)


@pytest.fixture(scope="session")
def gs1_result() -> dict:
    """The GS1 child's outcome (v1.60 GS1, GS2): {"ok": bool, "returncode", "stdout_tail", "stderr_tail", "json": dict | None}.
    Never raises; the consuming test asserts `ok` and reads the JSON (plan, device_memory_usage, device-wide samples,
    launch stats, prefetch stats, JIT times, host peak RSS)."""
    return _GS1 or {"ok": False, "returncode": None, "stdout_tail": "", "stderr_tail": "gs1 child was not started", "json": None}


@pytest.fixture(scope="session")
def session_cache_dir() -> Path:
    """The CX6 per-session NUMBA_CACHE_DIR."""
    return _CACHE_DIR
