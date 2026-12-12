"""G4.3 source_scan (tolerances.yaml P4.G4.3 source_scan; MERGE_SPEC v1.48 FK8, FK11 (3), v1.55 SU2, WF1, v1.47 HD3). Exact: count of findings 0.

The modules of device_kernels() and, transitively, the parcels.gpu modules they import are parsed (ast): every cuda.jit has literal fastmath=False, lto=False,
cache=True and no ** / opt= (every njit has cache=True, SU2); no float atomics (cuda.atomic.* on an array that is not recognisably an integer counter or list);
no libdevice _rz / _ru / _rd / fast call; no float32 cast inside device code; no math.<f> (transcendental) or numpy call in device code outside `_mathfn`.
WF1: no torch / cupy / other array library imported anywhere under src/ and none required by pixi.toml's default environment.
HD3: a scratch kernel launched with a NumPy argument fails (the conftest makes numba-cuda's implicit-copy warning an error) and the variable that turns the warning
off is not set. The scanner itself is exercised on scratch plantings (fastmath=True, lto missing, **opts, math.cos outside the wrapper module, import cupy).
Findings of the real source are asserted empty only after the kernels are listed, so the scan is applied to the build.
"""
import os

import numpy as np
import pytest

import parcels.gpu.cuda.interfaces as ci
import _g43lib as S


def _device_modules():
    mods = set()
    for k in ci.device_kernels():
        f = getattr(k.py_func, "py_func", k.py_func)
        mods.add(f.__module__)
    assert mods, "device_kernels() lists no kernel"
    return S.package_closure(sorted(mods))


def _scan_all():
    files = _device_modules()
    out = {}
    for name, path in sorted(files.items()):
        if name.endswith(".interfaces"):
            continue                                       # the contract stubs and bindings are host code, not device code
        f = S.source_findings(path.read_text(), name, is_math_wrapper=name.rsplit(".", 1)[-1] == "_mathfn")
        if f:
            out[name] = f
    return files, out


def test_fk11_3_every_cuda_jit_is_literal_fastmath_false_lto_false_cache_true_and_the_device_source_has_no_forbidden_form(record_property):
    files, findings = _scan_all()
    record_property("n_modules_scanned", len(files))
    record_property("modules", sorted(files))
    assert any(n.rsplit(".", 1)[-1] == "_mathfn" for n in files), "the transcendental wrapper module `_mathfn` must be among the scanned modules (FK8)"
    assert not findings, {k: v[:5] for k, v in findings.items()}


def test_fk8_transcendentals_are_called_only_in_the_wrapper_module():
    files = _device_modules()
    wrapper = [p for n, p in files.items() if n.rsplit(".", 1)[-1] == "_mathfn"]
    assert wrapper, "no `_mathfn` module (FK8: one module of named float64 wrappers)"
    text = wrapper[0].read_text()
    for fn in ("cos", "sin", "acos", "asin", "log"):
        assert f"math.{fn}(" in text, f"the wrapper module does not call math.{fn}"
    bad = []
    for n, p in files.items():
        if n.rsplit(".", 1)[-1] == "_mathfn" or n.endswith(".interfaces"):
            continue
        bad += [f for f in S.source_findings(p.read_text(), n) if "outside the" in f]
    assert not bad, bad


def test_su2_every_njit_and_cuda_jit_of_the_device_modules_has_cache_true():
    files = _device_modules()
    bad = []
    for n, p in files.items():
        if n.endswith(".interfaces"):
            continue
        bad += [f for f in S.source_findings(p.read_text(), n) if "cache=True" in f]
    assert not bad, bad


def test_wf1_no_foreign_array_library_under_src_and_none_in_pixi_default_environment():
    assert ci.device_kernels(), "scanned together with the build"
    bad = []
    for p in sorted((S.REPO / "src").rglob("*.py")):
        bad += S.import_findings(p.read_text(), str(p.relative_to(S.REPO)))
    assert not bad, bad
    deps = S.pixi_default_dependencies()
    assert deps, "pixi.toml's default environment lists no dependency (the parse found nothing)"
    foreign = sorted(deps & {"torch", "pytorch", "cupy", "cupy-cuda12x", "cupy-cuda11x", "jax", "tensorflow"})
    assert not foreign, f"pixi.toml requires {foreign} (WF1)"


def test_hd3_a_numpy_argument_to_a_kernel_is_an_error_in_this_suite_and_the_warning_switch_is_not_off():
    assert ci.device_kernels(), "the kernels under test are listed first"
    assert os.environ.get("NUMBA_CUDA_WARN_ON_IMPLICIT_COPY", "1") not in ("0", ""), "HD3: the implicit-copy warning must stay on"
    assert os.environ.get("NUMBA_DISABLE_PERFORMANCE_WARNINGS", "0") in ("0", "")
    from numba import cuda

    @cuda.jit
    def scratch(a):
        i = cuda.grid(1)
        if i < a.size:
            a[i] = a[i] + 1.0

    host = np.zeros(8, np.float64)
    with pytest.raises(Warning, match="Host array"):
        scratch[1, 8](host)


# ------------------------------------------------------------------------------------------------- the scanner can fail (plantings)
OK_KERNEL = '''
from numba import cuda
@cuda.jit("void(float64[:])", fastmath=False, lto=False, cache=True)
def k(a):
    a[0] = a[0]
'''


def test_the_scanner_reports_each_scratch_planting_and_passes_a_clean_module():
    assert ci.device_kernels()
    assert not S.source_findings(OK_KERNEL, "clean"), S.source_findings(OK_KERNEL, "clean")
    plants = {
        "fastmath=True": OK_KERNEL.replace("fastmath=False", "fastmath=True"),
        "lto missing": OK_KERNEL.replace(", lto=False", ""),
        "**opts": OK_KERNEL.replace("cache=True)", "cache=True, **opts)"),
        "cache missing": OK_KERNEL.replace(", cache=True", ""),
        "math.cos outside the wrapper": OK_KERNEL.replace("a[0] = a[0]", "a[0] = math.cos(a[0])").replace("from numba", "import math\nfrom numba"),
        "float32 cast": OK_KERNEL.replace("a[0] = a[0]", "a[0] = np.float32(a[0])").replace("from numba", "import numpy as np\nfrom numba"),
        "float atomic": OK_KERNEL.replace("a[0] = a[0]", "cuda.atomic.add(a, 0, 1.0)"),
        "libdevice _rz": OK_KERNEL.replace("a[0] = a[0]", "a[0] = libdevice.dadd_rz(a[0], a[0])"),
    }
    missed = [name for name, src in plants.items() if not S.source_findings(src, name)]
    assert not missed, f"plantings not reported: {missed}"
    assert S.import_findings("import cupy\n", "plant") and S.import_findings("from torch import nn\n", "plant")
    assert not S.import_findings("import numpy\nimport numba.cuda\n", "clean")


def test_the_closure_skips_a_from_import_attribute_but_fails_on_a_name_that_resolves_to_nothing(tmp_path, monkeypatch):
    """D-219: `from <module> import <name>` where <name> is an attribute of a module that imported fine is skipped; any other non-module name fails loudly."""
    import sys
    # the real case: a class of a plain module (parcels.gpu.interfaces is a module, not a package)
    assert S.module_file("parcels.gpu.interfaces") is not None
    assert S.module_file("parcels.gpu.interfaces.WSource") is None
    with pytest.raises(ModuleNotFoundError):
        S.module_file("parcels.gpu.interfaces.NoSuchNameAnywhere")
    with pytest.raises(ModuleNotFoundError):
        S.module_file("parcels.gpu.no_such_module_zz.Thing")
    # the closure over a scratch package: a real attribute is skipped, a bogus one fails, a parent that fails to import fails
    pkg = tmp_path / "zzscanpkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "helper.py").write_text("class Thing:\n    pass\n\nCONST = 1\n")
    (pkg / "broken.py").write_text("raise RuntimeError('does not import')\nThing = 1\n")
    (pkg / "good.py").write_text("from zzscanpkg.helper import Thing, CONST\nfrom zzscanpkg import helper\n")
    (pkg / "bogus.py").write_text("from zzscanpkg.helper import Missing\n")
    (pkg / "brokenparent.py").write_text("from zzscanpkg.broken import Thing\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    for m in [k for k in sys.modules if k.startswith("zzscanpkg")]:
        monkeypatch.delitem(sys.modules, m)
    got = S.package_closure(["zzscanpkg.good"], prefix="zzscanpkg")
    assert sorted(got) == ["zzscanpkg", "zzscanpkg.good", "zzscanpkg.helper"], sorted(got)
    with pytest.raises(ModuleNotFoundError):
        S.package_closure(["zzscanpkg.bogus"], prefix="zzscanpkg")
    with pytest.raises(ModuleNotFoundError):
        S.package_closure(["zzscanpkg.brokenparent"], prefix="zzscanpkg")
