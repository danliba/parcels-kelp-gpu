"""P5b G2.3c release_desync_warning, release_desync_speed (tolerances.yaml P5b.G2.3c; MERGE_SPEC v1.79 PW10, OPEN-114 (a); v1.24 K2). Written from the contract
(P5-T4k).

The release-desync warning of `ParticleSet.execute` (src/parcels/_core/particleset.py `_warn_outputdt_release_desync`, called once per execute call on the stock, CPU
KELP and GPU KELP paths). The OLD function is copied verbatim below as the reference (src/parcels/_core/particleset.py l. 528-537 at main, 2026-12-05); the new
one is the module's `_warn_outputdt_release_desync`.

  release_desync_warning  the input table of PW10 (iv): release times empty, a list, float64 / float32 / int64 arrays all on the outputdt grid, one off-grid value
                          at the end of 10^6, NaN, +inf, -inf, -0.0, 1e300 x outputdt {None, 0, 0.0, 3600.0, 14400.0, nan, inf} x starttime {0.0, 7200.0, -86400.0,
                          nan}: per case equal ParticleSetWarning emitted or not, message text, reported filename and lineno (stacklevel); under simplefilter
                          ("always") the new function records no warning the old did not; under np.errstate(all="raise") both raise or neither. One stock-path
                          ParticleSet.execute with an off-grid release warns once, at the line of the call in ParticleSet.execute.
  release_desync_speed    median of 3 calls of the new function / median of 3 calls of the old on the same 10^6 on-grid float64 release times, one process, <= rel
                          of tolerances.yaml (0.1; fails on the unchanged code, where the ratio is about 1); the 6.6 M-row times are reported (not gated).

The parity tests compare the module's function with the verbatim copy, so on the unchanged code (the function IS the copy) they pass by construction; the speed test
is the one the contract gates to fail there.
"""
import inspect
import re
import statistics
import time
import warnings
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pytest

import p2lib
import parcels
from parcels._core import particleset as _ps
from parcels._core.warnings import ParticleSetWarning

THIS = Path(__file__).resolve()


# ---- the reference: the old function, verbatim (renamed) ------------------------------------------------------------------------------
def _warn_outputdt_release_desync_old(outputdt: float, starttime: float, release_times: Iterable[float]):
    """Gives the user a warning if the release time isn't a multiple of outputdt."""
    if outputdt and any((np.isfinite(t) and (t - starttime) % outputdt != 0) for t in release_times):
        warnings.warn(
            "Some of the particles have a start time difference that is not a multiple of outputdt. "
            "This could cause the first output of some of the particles that start later "
            "in the simulation to be at a different time than expected.",
            ParticleSetWarning,
            stacklevel=2,
        )


def new_function():
    return _ps._warn_outputdt_release_desync


# ---- the input table (PW10 (iv)) -------------------------------------------------------------------------------------------------------
GRID = 14400.0                      # a multiple of every finite grid outputdt of the table (3600.0 and 14400.0)
BIG = 1_000_000


def _big_off_grid():
    a = np.arange(BIG, dtype=np.float64) * GRID
    a[-1] += 1.5                    # one off-grid value at the end
    return a


RELEASE_TIMES = {
    "empty-float64": lambda: np.array([], dtype=np.float64),
    "empty-list": lambda: [],
    "list": lambda: [0.0, 3600.0, 14400.0, 28800.0],
    "list-off-grid": lambda: [0.0, 3600.0, 14401.0],
    "float64-on-grid": lambda: np.arange(0, 50, dtype=np.float64) * GRID,
    "float32-on-grid": lambda: (np.arange(0, 50) * GRID).astype(np.float32),
    "int64-on-grid": lambda: (np.arange(0, 50) * int(GRID)).astype(np.int64),
    "float64-off-grid-last-of-1e6": _big_off_grid,
    "nan": lambda: np.array([0.0, np.nan, GRID]),
    "nan-only": lambda: np.array([np.nan, np.nan]),
    "inf": lambda: np.array([0.0, np.inf, GRID]),
    "-inf": lambda: np.array([0.0, -np.inf, GRID]),
    "inf-only": lambda: np.array([np.inf, -np.inf]),
    "-0.0": lambda: np.array([-0.0, 0.0, GRID]),
    "1e300": lambda: np.array([0.0, 1e300]),
    "negative-on-grid": lambda: -np.arange(0, 50, dtype=np.float64) * GRID,
}
OUTPUTDTS = [None, 0, 0.0, 3600.0, 14400.0, float("nan"), float("inf")]
STARTTIMES = [0.0, 7200.0, -86400.0, float("nan")]


def _outputdt_id(v):
    return repr(v)


def invoke(fn, outputdt, starttime, release_times):
    return fn(outputdt, starttime, release_times)      # LINE_OF_CALL: the reported filename / lineno of a warning is this line (stacklevel 2)


LINE_OF_CALL = next(i for i, ln in enumerate(THIS.read_text().splitlines(), 1) if "# LINE_OF_CALL" in ln and "return fn(" in ln)


def outcome(fn, outputdt, starttime, release_times, errstate=None):
    """-> {"raised": exception type name or None, "warnings": [(category, message, filename, lineno)]} of one call recorded under simplefilter("always")."""
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        try:
            if errstate:
                with np.errstate(all="raise"):
                    invoke(fn, outputdt, starttime, release_times)
            else:
                invoke(fn, outputdt, starttime, release_times)
            raised = None
        except BaseException as e:                  # noqa: BLE001 (compared, not handled)
            raised = type(e).__name__
    return {"raised": raised, "warnings": [(w.category.__name__, str(w.message), w.filename, w.lineno) for w in rec]}


def case_problems(old, new, outputdt, starttime, rt) -> list[str]:
    """PW10's comparison of the two functions on one case: warning emitted or not, category, message, filename, lineno (equal lists, so no extra warning of the
    new one either), and under np.errstate(all="raise") both raise or neither."""
    out = []
    a = outcome(old, outputdt, starttime, rt)
    b = outcome(new, outputdt, starttime, rt)
    if a["warnings"] != b["warnings"] or (a["raised"] is None) != (b["raised"] is None):
        out.append(f"always: old {a} vs new {b}")
    a = outcome(old, outputdt, starttime, rt, errstate=True)
    b = outcome(new, outputdt, starttime, rt, errstate=True)
    if (a["raised"] is None) != (b["raised"] is None):
        out.append(f"errstate(all='raise'): old raised {a['raised']}, new raised {b['raised']}")
    return out


def fresh(name):
    return RELEASE_TIMES[name]()


# ---- the test of the test: the comparison sees planted differences ------------------------------------------------------------------------
def _mutant_warns_on_nan(outputdt, starttime, release_times):
    if outputdt and any(((t - starttime) % outputdt != 0) for t in release_times):          # no isfinite: warns for NaN, inf
        warnings.warn("Some of the particles have a start time difference that is not a multiple of outputdt. "
                      "This could cause the first output of some of the particles that start later "
                      "in the simulation to be at a different time than expected.", ParticleSetWarning, stacklevel=2)


def _mutant_text(outputdt, starttime, release_times):
    if outputdt and any((np.isfinite(t) and (t - starttime) % outputdt != 0) for t in release_times):
        warnings.warn("different text", ParticleSetWarning, stacklevel=2)


def _mutant_stacklevel(outputdt, starttime, release_times):
    if outputdt and any((np.isfinite(t) and (t - starttime) % outputdt != 0) for t in release_times):
        warnings.warn("Some of the particles have a start time difference that is not a multiple of outputdt. "
                      "This could cause the first output of some of the particles that start later "
                      "in the simulation to be at a different time than expected.", ParticleSetWarning, stacklevel=1)


def _mutant_no_errstate_guard(outputdt, starttime, release_times):
    rt = np.asarray(release_times, dtype=np.float64)
    if outputdt and ((rt - starttime) % outputdt != 0).any():                                  # remainder of NaN / inf evaluated: raises under errstate
        warnings.warn("Some of the particles have a start time difference that is not a multiple of outputdt. "
                      "This could cause the first output of some of the particles that start later "
                      "in the simulation to be at a different time than expected.", ParticleSetWarning, stacklevel=2)


def harness_problems() -> list[str]:
    out = []
    if case_problems(_warn_outputdt_release_desync_old, _warn_outputdt_release_desync_old, 3600.0, 0.0, fresh("float64-off-grid-last-of-1e6")):
        out.append("the old function differs from itself")
    for name, mutant, case in (("warns on NaN", _mutant_warns_on_nan, (3600.0, 0.0, fresh("nan-only"))),
                               ("other text", _mutant_text, (3600.0, 0.0, fresh("list-off-grid"))),
                               ("stacklevel 1", _mutant_stacklevel, (3600.0, 0.0, fresh("list-off-grid"))),
                               ("no isfinite guard under errstate", _mutant_no_errstate_guard, (3600.0, 0.0, fresh("inf")))):
        if not case_problems(_warn_outputdt_release_desync_old, mutant, *case):
            out.append(f"the comparison does not see the planted difference '{name}'")
    return out


def test_the_comparison_sees_planted_differences_and_the_reference_is_the_old_text():
    assert not harness_problems(), harness_problems()
    src = (p2lib.REPO / "src" / "parcels" / "_core" / "particleset.py").read_text()
    assert "def _warn_outputdt_release_desync(" in src
    ref = inspect.getsource(_warn_outputdt_release_desync_old)
    for needle in ("outputdt and any((np.isfinite(t) and (t - starttime) % outputdt != 0) for t in release_times)", "stacklevel=2", "ParticleSetWarning"):
        assert needle in ref, needle


# ---- release_desync_warning: the table ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("starttime", STARTTIMES, ids=repr)
@pytest.mark.parametrize("outputdt", OUTPUTDTS, ids=_outputdt_id)
def test_the_new_function_agrees_with_the_old_on_the_input_table(outputdt, starttime, record_property):
    new = new_function()
    bad = []
    n_warn = 0
    for name in RELEASE_TIMES:
        old_o = outcome(_warn_outputdt_release_desync_old, outputdt, starttime, fresh(name))
        n_warn += bool(old_o["warnings"])
        for p in case_problems(_warn_outputdt_release_desync_old, new, outputdt, starttime, fresh(name)):
            bad.append(f"[{name}] {p}")
        for ww in old_o["warnings"]:
            assert ww[2] == str(THIS) and ww[3] == LINE_OF_CALL, f"the reference's warning is reported at {ww[2]}:{ww[3]}, the call is at {THIS}:{LINE_OF_CALL}"
    record_property("n_cases_with_a_warning", n_warn)
    assert not bad, f"outputdt {outputdt!r}, starttime {starttime!r}: " + " | ".join(bad[:4])


def test_the_table_has_warning_and_non_warning_cases():
    """The table itself: some cases warn and some do not (a table without both would test nothing)."""
    got = {(repr(o), repr(s), n): bool(outcome(_warn_outputdt_release_desync_old, o, s, fresh(n))["warnings"])
           for o in (3600.0, 14400.0) for s in (0.0, 7200.0) for n in ("float64-on-grid", "float64-off-grid-last-of-1e6", "nan-only", "inf-only", "1e300", "-0.0")}
    assert any(got.values()) and not all(got.values()), got


# ---- release_desync_warning: one stock-path execute --------------------------------------------------------------------------------------
def _call_line_in_execute() -> int:
    lines = (p2lib.REPO / "src" / "parcels" / "_core" / "particleset.py").read_text().splitlines()
    hits = [i for i, ln in enumerate(lines, 1) if re.search(r"^\s+_warn_outputdt_release_desync\(", ln)]
    assert len(hits) == 1, f"{len(hits)} calls of _warn_outputdt_release_desync in particleset.py (PW10: called once per execute call)"
    return hits[0]


def test_stock_path_execute_with_an_off_grid_release_warns_once_at_the_line_of_the_call():
    fs = p2lib.shared_fieldset()
    rel = p2lib.release_set()[:3]
    t = np.array([0, 600, 0], dtype=np.int64).astype("timedelta64[s]")           # one release 600 s after the start: off the outputdt = 1200 s grid
    pset = parcels.ParticleSet(fs, x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(), t=t)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pf = parcels.ParticleFile(Path(tmp) / "stock.parquet", outputdt=1200.0, mode="w")
        with warnings.catch_warnings(record=True) as rec:
            warnings.simplefilter("always")
            pset.execute([parcels.kernels.AdvectionRK4_3D], dt=1200.0, runtime=1200.0, output_file=pf, verbose_progress=False)
    desync = [w for w in rec if issubclass(w.category, ParticleSetWarning) and "start time difference that is not a multiple of outputdt" in str(w.message)]
    assert len(desync) == 1, f"{len(desync)} release-desync warnings in one execute call: {[str(w.message)[:60] for w in desync]}"
    w = desync[0]
    assert Path(w.filename).resolve() == (p2lib.REPO / "src" / "parcels" / "_core" / "particleset.py").resolve(), w.filename
    assert w.lineno == _call_line_in_execute(), f"reported at line {w.lineno}, the call in ParticleSet.execute is at line {_call_line_in_execute()}"
    new_text = str(w.message)
    old_text = outcome(_warn_outputdt_release_desync_old, 1200.0, 0.0, [0.0, 600.0])["warnings"][0][1]
    assert new_text == old_text


# ---- release_desync_warning: the fallback path (PW10: list inputs, float64 overflow) ----------------------------------------------------------
def _outcome_full(fn, outputdt, starttime, release_times, mode, with_numpy_lineno=True):
    """-> {"raised": (type name, message) or None, "warnings": [(category, message, filename, lineno or None)]} under simplefilter("always") and np.errstate mode
    "default" (no errstate context), "raise" or "ignore". With_numpy_lineno False: the lineno of a NumPy-issued RuntimeWarning is not recorded."""
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        try:
            if mode == "default":
                invoke(fn, outputdt, starttime, release_times)
            else:
                with np.errstate(all=mode):
                    invoke(fn, outputdt, starttime, release_times)
            raised = None
        except BaseException as e:                  # noqa: BLE001 (compared, not handled)
            raised = (type(e).__name__, str(e))
    ws = []
    for w in rec:
        numpy_own = issubclass(w.category, RuntimeWarning) and not issubclass(w.category, ParticleSetWarning)
        if numpy_own and not with_numpy_lineno:
            # NumPy reports its own warning in the file of the function that did the arithmetic: the file of fn itself (the reference's file is this test file, the
            # module's function is in particleset.py), so the filename is compared as "the file of the function under test"
            fname = "<file of the function>" if w.filename == fn.__code__.co_filename else w.filename
            ws.append((w.category.__name__, str(w.message), fname, None))
        else:
            ws.append((w.category.__name__, str(w.message), w.filename, w.lineno))
    return {"raised": raised, "warnings": ws}


FALLBACK_LISTS = {
    "list-on-grid": lambda: [0.0, 3600.0, 14400.0, 28800.0],
    "list-off-grid": lambda: [0.0, 3600.0, 14401.0],
    "list-nan": lambda: [0.0, float("nan"), 14400.0],
    "list-nan-off-grid": lambda: [float("nan"), 14401.5],
    "list-inf": lambda: [0.0, float("inf"), float("-inf"), 14400.0],
    "list-inf-off-grid": lambda: [float("inf"), 5.0, float("-inf")],
    "list-mixed-float32-float-on-grid": lambda: [np.float32(0.0), 3600.0, np.float32(14400.0), 28800.0],
    "list-mixed-float32-float-off-grid": lambda: [np.float32(0.5), 3600.0, np.float32(14400.0)],
    "list-empty": lambda: [],
}


@pytest.mark.parametrize("mode", ["default", "raise", "ignore"])
@pytest.mark.parametrize("starttime", [0.0, 7200.0], ids=repr)
@pytest.mark.parametrize("outputdt", [3600.0, 14400.0], ids=repr)
def test_the_fallback_path_list_inputs_equal_the_old_function(outputdt, starttime, mode, record_property):
    new = new_function()
    bad = []
    n_warn = 0
    for name, make in FALLBACK_LISTS.items():
        a = _outcome_full(_warn_outputdt_release_desync_old, outputdt, starttime, make(), mode)
        b = _outcome_full(new, outputdt, starttime, make(), mode)
        n_warn += bool(a["warnings"])
        if a != b:
            bad.append(f"[{name}] old {a} vs new {b}")
        for ww in a["warnings"]:
            if ww[0] == "ParticleSetWarning":
                assert ww[2] == str(THIS) and ww[3] == LINE_OF_CALL
    record_property("n_cases_with_a_warning", n_warn)
    assert not bad, f"outputdt {outputdt!r}, starttime {starttime!r}, errstate {mode}: " + " | ".join(bad[:3])


def test_the_fallback_list_table_has_warning_and_non_warning_cases():
    got = {name: bool(_outcome_full(_warn_outputdt_release_desync_old, 3600.0, 0.0, make(), "default")["warnings"]) for name, make in FALLBACK_LISTS.items()}
    assert any(got.values()) and not all(got.values()), got


@pytest.mark.parametrize("mode", ["default", "raise", "ignore"])
@pytest.mark.parametrize("starttime", [-1e308, 1e308], ids=repr)
def test_the_fallback_path_float64_overflow_equals_the_old_function_but_for_numpys_own_lineno(starttime, mode, record_property):
    """|t - starttime| overflows. Equal: raise / no raise with exception type and message, the ParticleSetWarning (message, filename, lineno), and for NumPy's own
    RuntimeWarning the category, text and filename (not lineno: D-211 accepted a different line in the same file)."""
    rt = lambda: np.array([1e308, -1e308])         # noqa: E731
    a = _outcome_full(_warn_outputdt_release_desync_old, 3600.0, starttime, rt(), mode, with_numpy_lineno=False)
    b = _outcome_full(new_function(), 3600.0, starttime, rt(), mode, with_numpy_lineno=False)
    record_property("old_outcome", repr(a))
    assert a == b, f"errstate {mode}: old {a} vs new {b}"
    full = _outcome_full(new_function(), 3600.0, starttime, rt(), mode)
    for ww in full["warnings"]:
        if ww[0] == "ParticleSetWarning":
            assert ww[2] == str(THIS) and ww[3] == LINE_OF_CALL, ww
        else:
            assert isinstance(ww[3], int)
    if mode == "raise":
        assert a["raised"] is not None and a["raised"][0] == "FloatingPointError", a
    else:
        assert a["raised"] is None, a


def test_the_overflow_comparison_sees_a_planted_difference():
    """The comparison without NumPy's lineno still sees a different text, a missing warning and a different exception."""
    def _quiet(outputdt, starttime, release_times):
        return None
    a = _outcome_full(_warn_outputdt_release_desync_old, 3600.0, -1e308, np.array([1e308, -1e308]), "default", with_numpy_lineno=False)
    b = _outcome_full(_quiet, 3600.0, -1e308, np.array([1e308, -1e308]), "default", with_numpy_lineno=False)
    assert a != b


# ---- release_desync_speed -----------------------------------------------------------------------------------------------------------------
def _rel_limit() -> float:
    import yaml
    t = yaml.safe_load((p2lib.REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text())["P5b"]["G2.3c"]["release_desync_speed"]
    assert t["rel"] is not None and t["rel"] > 0
    return float(t["rel"])


def _median_of_3(fn, rt) -> float:
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        fn(3600.0, 0.0, rt)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def test_the_new_function_is_at_least_ten_times_faster_than_the_old_on_1e6_on_grid_times(record_property):
    rel = _rel_limit()
    rt = np.arange(BIG, dtype=np.float64) * 3600.0                                    # 10^6 on-grid float64 release times: no warning
    with warnings.catch_warnings():
        warnings.simplefilter("error")                                                # an unexpected warning in the timed calls is a failure
        new_fn = new_function()
        old_fn = _warn_outputdt_release_desync_old
        new_fn(3600.0, 0.0, rt)                                                       # warm-up of both (imports, first-call costs)
        old_fn(3600.0, 0.0, rt)
        t_new = _median_of_3(new_fn, rt)
        t_old = _median_of_3(old_fn, rt)
    ratio = t_new / t_old
    record_property("median_old_s", t_old)
    record_property("median_new_s", t_new)
    record_property("ratio_new_over_old", ratio)
    record_property("rel_limit", rel)
    assert ratio <= rel, f"median(new) / median(old) = {t_new:.4g} s / {t_old:.4g} s = {ratio:.3g} > {rel} (PW10: vectorised, about two orders of magnitude faster)"


def test_the_6_6_million_row_times_are_reported(record_property):
    rt = np.arange(6_600_000, dtype=np.float64) * 3600.0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t0 = time.perf_counter()
        new_function()(3600.0, 0.0, rt)
        t_new = time.perf_counter() - t0
        t0 = time.perf_counter()
        _warn_outputdt_release_desync_old(3600.0, 0.0, rt)
        t_old = time.perf_counter() - t0
    record_property("rows", int(rt.size))
    record_property("old_s", t_old)
    record_property("new_s", t_new)
    record_property("ratio_new_over_old", t_new / t_old)
    assert t_new > 0.0 and t_old > 0.0
