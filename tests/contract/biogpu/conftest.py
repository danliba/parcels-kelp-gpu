"""Plumbing of the biogpu suite (tests/contract/biogpu; gates.yaml suites.biogpu, P6 G6.5 / G6.7 / G6.10). DRAFT (P6-T2c).
Owner: test-engineer. Same rules as tests/contract/gpu/conftest.py (MERGE_SPEC v1.53 CX4-CX6, v1.47 HD3):

1. CX4: importing this conftest FAILS (RuntimeError, so pytest reports a conftest import error at collection, never a skip)
   unless ORCHESTRA_GPU_LOCK == "held" (tests/check.py sets it only while it holds the gpu lock).
2. HD3: numba-cuda's implicit-copy warning is an ERROR in every test of this directory; NUMBA_CUDA_WARN_ON_IMPLICIT_COPY = 0
   and NUMBA_DISABLE_PERFORMANCE_WARNINGS are refused.
3. CX6: NUMBA_CACHE_DIR is a fresh per-session directory, removed at the end.
4. DM7: `import parcels.gpu.cuda` (the NumPy shim only; no context).
5. CX5: at the end of the session the context is closed if numba.cuda was imported.
6. sys.path: tests/contract (p0lib, p1lib, p2lib), tests/contract/bio (_biolib: read-only use of its builders) and
   tests/contract/gpu (_g43lib's PTX / IR scan helpers: read-only use).
Child processes (the G6.10 / G6.7 run children) run one after the other, never concurrently with a context of this
session's own that holds large allocations: the G6.10 module is collected first (test_g610 sorts before test_g65), and its
children are started by a module fixture before any test of this session creates a context (GS2's rule).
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

if os.environ.get("ORCHESTRA_GPU_LOCK") != "held":
    raise RuntimeError("ORCHESTRA_GPU_LOCK is not set to 'held': the biogpu suite creates CUDA contexts and must run through "
                       "tests/check.py suite biogpu --gpu (machine lock, then gpu lock; MERGE_SPEC v1.53 CX4)")

if os.environ.get("NUMBA_CUDA_WARN_ON_IMPLICIT_COPY", "1") in ("0", "") or os.environ.get("NUMBA_DISABLE_PERFORMANCE_WARNINGS", "0") not in ("0", ""):
    raise RuntimeError("HD3: NUMBA_CUDA_WARN_ON_IMPLICIT_COPY must not be 0 and NUMBA_DISABLE_PERFORMANCE_WARNINGS must not be "
                       "set in the biogpu suite (MERGE_SPEC v1.47 HD3)")

HERE = Path(__file__).resolve().parent
for _p in (HERE.parent / "gpu", HERE.parent / "bio", HERE.parent, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

_CACHE_DIR = Path(tempfile.mkdtemp(prefix="biogpu_suite_numba_cache_"))
os.environ["NUMBA_CACHE_DIR"] = str(_CACHE_DIR)
if "numba" in sys.modules:
    try:
        sys.modules["numba"].config.CACHE_DIR = str(_CACHE_DIR)
    except Exception:                               # pragma: no cover
        pass

import parcels.gpu.cuda  # noqa: E402,F401

HD3_FILTER = "error:.*Host array used in CUDA kernel:Warning"
NUMBA_CUDA_NUMPY25_NOISE = "ignore:The 'generic' unit for NumPy timedelta is deprecated:DeprecationWarning"


def pytest_configure(config):
    config.addinivalue_line("filterwarnings", NUMBA_CUDA_NUMPY25_NOISE)


def pytest_collection_modifyitems(config, items):
    mark = pytest.mark.filterwarnings(HD3_FILTER)
    for item in items:
        try:
            Path(str(item.fspath)).resolve().relative_to(HERE)
        except ValueError:
            continue
        item.add_marker(mark)


@pytest.fixture(scope="session", autouse=True)
def _gpu_session():
    yield
    gc.collect()
    if "numba.cuda" in sys.modules:
        import parcels.gpu.device.interfaces as _di
        getattr(_di, "ensure_reader_threads_stopped", lambda: None)()
        try:
            sys.modules["numba.cuda"].close()
        except Exception:
            pass
    shutil.rmtree(_CACHE_DIR, ignore_errors=True)


@pytest.fixture(scope="session")
def session_cache_dir() -> Path:
    return _CACHE_DIR
