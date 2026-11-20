"""pytest plugin loaded by tests/check.py (`-p pytest_results`).

1. Import check: the fork must be imported from THIS checkout's src/, never from main or an
   installed copy. Otherwise a worktree would silently test someone else's code.
2. Writes one JSON record per test (node id, outcome, duration) to $ORCHESTRA_RESULTS_FILE.
"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path

import pytest

_records: list[dict] = []
FORK_PACKAGE = os.environ.get("ORCHESTRA_FORK_PACKAGE", "parcels")


def pytest_sessionstart(session):
    here = os.environ.get("ORCHESTRA_WORKTREE")
    if not here:
        pytest.exit("orchestra: run tests through orchestra/bin/run (ORCHESTRA_WORKTREE not set)", returncode=4)
    try:
        mod = importlib.import_module(FORK_PACKAGE)
    except ImportError:
        return                                     # package not there yet (early Phase 0)
    src = (Path(here) / "src").resolve()
    loc = Path(mod.__file__).resolve()
    if src not in loc.parents:
        pytest.exit(f"orchestra: {FORK_PACKAGE} imported from {loc}, not from {src}. "
                    "Remove any installed or editable copy of the fork from the environment.", returncode=4)


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        outcome = report.outcome
        if hasattr(report, "wasxfail"):
            outcome = "xfail" if report.skipped else "xpass"
        _records.append({"nodeid": report.nodeid, "outcome": outcome,
                         "duration": round(report.duration, 4)})


def pytest_sessionfinish(session, exitstatus):
    out = os.environ.get("ORCHESTRA_RESULTS_FILE")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps({"exitstatus": int(exitstatus), "tests": _records}, indent=1))
