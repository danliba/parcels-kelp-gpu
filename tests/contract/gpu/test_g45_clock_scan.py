"""G4.5 clock scan (tolerances.yaml P4.G4.5 clock_scan; MERGE_SPEC v1.55 TM1, v1.60 LT3, D-098 (2)). Exact: count of findings 0.

Source scan (ast) of src/parcels/gpu/**, src/parcels/kelp/** and bench/**: no subtraction one of whose operands is, directly or through a local name, the
result of time.time() / datetime.now() (the WSL wall clock steps back about 1.4 s every about 32 s, so a duration from it is wrong by design). The scanner is
exercised on scratch plantings that must be reported and on clean code that must not. The real-source tests call device_kernels() first so the scan is
applied together with the build (class "stub" on a build-less tree, as the G4.3 scans).
"""
import _g45lib as S
import _gpulib as G

T = G.tol("clock_scan", "G4.5")
ROOTS = ("src/parcels/gpu", "src/parcels/kelp", "bench")


def _build_listed():
    import parcels.gpu.cuda.interfaces as ci
    return ci.device_kernels()


def test_the_tolerance_entry_is_an_exact_zero_and_the_build_lists_its_kernels():
    assert _build_listed(), "device_kernels() lists no kernel"
    assert T["abs"] == 0 and T["rel"] == 0 and T["exact_expected"] is True


def test_tm1_lt3_no_wall_clock_difference_in_gpu_kelp_and_bench_sources(record_property):
    assert _build_listed()
    files, findings = S.scan_tree(*ROOTS)
    record_property("files_scanned", len(files))
    for root in ROOTS:
        assert any(root in str(f) for f in files), f"{root}: no Python file found (the scan would be vacuous)"
    assert not findings, findings[:10]


def test_tm1_the_build_modules_are_among_the_scanned_files():
    assert _build_listed()
    names = {f.name for f in S.python_files(*ROOTS)}
    assert {"_step.py", "_device.py", "worker.py", "bench.py"} <= names, f"missing from the scan: {sorted({'_step.py', '_device.py', 'worker.py', 'bench.py'} - names)}"


PLANTINGS = {
    "module level t1 - t0": "import time\nt0 = time.time()\nt1 = time.time()\nd = t1 - t0\n",
    "inline time.time() - t0": "import time\nt0 = time.time()\nd = time.time() - t0\n",
    "inside a function": "import time\ndef f():\n    a = time.time()\n    b = time.time()\n    return b - a\n",
    "attribute operand": "import time\nclass A:\n    def f(self):\n        self.t0 = time.time()\n        return time.time() - self.t0\n",
    "from time import time": "from time import time as now\ndef f():\n    s = now()\n    return now() - s\n",
    "import time as tm": "import time as tm\ndef f():\n    s = tm.time()\n    return tm.time() - s\n",
    "datetime.now difference": "import datetime\ndef f():\n    s = datetime.datetime.now()\n    return datetime.datetime.now() - s\n",
    "from datetime import datetime": "from datetime import datetime\ndef f():\n    s = datetime.now()\n    return datetime.now() - s\n",
    "alias of a tainted name": "import time\ndef f():\n    a = time.time()\n    b = a\n    return time.time() - b\n",
    "lambda": "import time\nt0 = time.time()\ng = lambda: time.time() - t0\n",
    "in-place": "import time\ndef f():\n    d = 10.0\n    d -= time.time()\n    return d\n",
}
CLEAN = {
    "perf_counter difference": "import time\nt0 = time.perf_counter()\nd = time.perf_counter() - t0\n",
    "monotonic difference": "import time\nt0 = time.monotonic()\nd = time.monotonic_ns() - time.monotonic_ns()\n",
    "time.time as a label": "import time\nname = f'run_{int(time.time())}'\nrec = {'created': time.time()}\n",
    "datetime.now as a label": "import datetime\nstamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d')\n",
    "a name reused for a perf_counter value in another function": "import time\ndef f():\n    t = time.time()\n    return t\ndef g():\n    t = time.perf_counter()\n    return time.perf_counter() - t\n",
}


def test_the_scanner_reports_every_scratch_planting():
    assert _build_listed()
    missed = [name for name, src in PLANTINGS.items() if not S.clock_findings(src, name)]
    assert not missed, f"plantings not reported: {missed}"


def test_the_scanner_passes_clean_code():
    assert _build_listed()
    noisy = {name: S.clock_findings(src, name) for name, src in CLEAN.items() if S.clock_findings(src, name)}
    assert not noisy, noisy


def test_a_planted_scratch_file_in_a_scanned_tree_would_be_found(tmp_path):
    assert _build_listed()
    planted = tmp_path / "planted.py"
    planted.write_text(PLANTINGS["module level t1 - t0"])
    assert S.clock_findings(planted.read_text(), str(planted)), "the planting must be reported with its file and line"
    assert S.clock_findings(planted.read_text(), "planted.py")[0].startswith("planted.py:4:")
