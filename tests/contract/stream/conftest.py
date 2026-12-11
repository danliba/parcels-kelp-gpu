"""Plumbing of the stream suite (tests/contract/stream; gates.yaml suites.stream; MERGE_SPEC v1.78 "suite stream", v1.53 CX4-CX6, v1.47 DM7 / HD3,
v1.60 GS2). Owner: test-engineer (P5-T4a). Written to the pattern of tests/contract/gpu/conftest.py (not imported from it: a conftest is a pytest
plugin of its own directory).

1. CX4 collection check: importing this conftest FAILS (RuntimeError naming ORCHESTRA_GPU_LOCK: a conftest import error at collection, never a skip)
   unless ORCHESTRA_GPU_LOCK == "held". tests/check.py sets it only while it holds the gpu lock (`suite stream --gpu`, `gates`, `freeze-ids`,
   `stub-failures`); a plain `pytest tests/contract/stream` fails here.
2. HD3: numba-cuda's implicit-copy warning is an ERROR in every test of this directory (a filterwarnings mark added at collection); the switches
   that turn it off are refused (NUMBA_CUDA_WARN_ON_IMPLICIT_COPY = 0, NUMBA_DISABLE_PERFORMANCE_WARNINGS set).
3. CX6: NUMBA_CACHE_DIR is a fresh per-session directory (set before any numba.cuda import; removed at the end of the session).
4. DM7: `import parcels.gpu.cuda` at module level (the NumPy-2.5 shim only: numpy, no context).
5. GS2: anything that needs its own context runs in a CHILD process (helpers: _streamlib.run_child), started after the parent's context is closed
   (_streamlib.release_parent_context). The session never holds a context while a child runs.
6. CX5: the session fixture closes the context (numba.cuda.close()) at the end of the session if numba.cuda was imported.

RULE (tests/contract/conftest.py classify_failure): nothing here asserts; a failure raised from this file is class "other".
"""
from __future__ import annotations

import gc
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

# ---- 1. CX4: fail at collection, never skip ---------------------------------------------------------------------------------------
if os.environ.get("ORCHESTRA_GPU_LOCK") != "held":
    raise RuntimeError("ORCHESTRA_GPU_LOCK is not set to 'held': the stream suite creates CUDA contexts and must run through "
                       "tests/check.py suite stream --gpu (machine lock, then gpu lock; MERGE_SPEC v1.53 CX4)")

# ---- 2. HD3 -----------------------------------------------------------------------------------------------------------------------
if os.environ.get("NUMBA_CUDA_WARN_ON_IMPLICIT_COPY", "1") in ("0", "") or os.environ.get("NUMBA_DISABLE_PERFORMANCE_WARNINGS", "0") not in ("0", ""):
    raise RuntimeError("HD3: NUMBA_CUDA_WARN_ON_IMPLICIT_COPY must not be 0 and NUMBA_DISABLE_PERFORMANCE_WARNINGS must not be set in the stream "
                       "suite (MERGE_SPEC v1.47 HD3)")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                              # _streamlib.py
sys.path.insert(0, str(HERE.parent / "gpu"))               # _gpulib, _g42lib (reused by import, never edited)
sys.path.insert(0, str(HERE.parent))                       # p0lib, p1lib, p2lib

# ---- 3. CX6 -----------------------------------------------------------------------------------------------------------------------
_CACHE_DIR = Path(tempfile.mkdtemp(prefix="stream_suite_numba_cache_"))
os.environ["NUMBA_CACHE_DIR"] = str(_CACHE_DIR)
if "numba" in sys.modules:
    try:
        sys.modules["numba"].config.CACHE_DIR = str(_CACHE_DIR)
    except Exception:                                      # pragma: no cover (the environment variable is the contract)
        pass

# ---- 4. DM7 -----------------------------------------------------------------------------------------------------------------------
import parcels.gpu.cuda  # noqa: E402,F401

HD3_FILTER = "error:.*Host array used in CUDA kernel:Warning"          # as tests/contract/gpu/conftest.py (OPEN-76, D-142)
# Third-party noise of numba-cuda 0.30.4 under NumPy 2.5 at `import numba.cuda` (found by P4-T4c; same line as the gpu suite): ignored in this suite only.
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


@pytest.fixture(scope="session", autouse=True)
def _stream_session():
    """CX5 / CX6: at the end of the session close the context (if numba.cuda was imported) and remove the cache directory."""
    yield
    try:
        import _streamlib
        _streamlib.drop_host_caches()
    except Exception:                                      # teardown must not turn a finished session into an error
        pass
    gc.collect()
    if "numba.cuda" in sys.modules:
        import parcels.gpu.device.interfaces as _di        # RL4 (v1.80, D-213): the check, outside any try; if it raises, no close
        getattr(_di, "ensure_reader_threads_stopped", lambda: None)()
        try:
            sys.modules["numba.cuda"].close()
        except Exception:
            pass
    shutil.rmtree(_CACHE_DIR, ignore_errors=True)


@pytest.fixture(scope="session")
def session_cache_dir() -> Path:
    """The CX6 per-session NUMBA_CACHE_DIR."""
    return _CACHE_DIR
